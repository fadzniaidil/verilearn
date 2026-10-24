"""Run the Second Brain vault's own CLI from VERILEARN, and record every run.

VERILEARN never writes vault files itself. What it may do is run the vault's
`vault_manager.py` - the same tool an operator runs by hand - so the vault's
conversion, ingestion and validation stay the only path into it. This module
is that bridge: a fixed allow-list of commands, the vault's own interpreter,
a timeout, and a `vault_tool_runs` row per run.

Runs execute as background tasks (an import converts PDFs for minutes) on
their own database connection, and only one may be active at a time.
"""

import json
import logging
import os
import re
import subprocess
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import Connection
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from app.core.config import settings
from app.services.second_brain.staging import sync_import_results
from app.services.second_brain.vault import reload_vault, vault_root

logger = logging.getLogger("verilearn.vault_cli")

# Commands VERILEARN may start, and who may start them. Import only adds papers
# that already passed a human review in staging; the others act on the whole
# vault, so they are admin-only.
COMMAND_ROLES: dict[str, frozenset[str]] = {
    "import-staged": frozenset({"admin", "supervisor"}),
    "audit": frozenset({"admin"}),
    "validate": frozenset({"admin"}),
    "sync": frozenset({"admin"}),
}
OUTPUT_TAIL_LINES = 200
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class VaultRunError(Exception):
    """The run could not be started; the message is safe to show."""


class VaultRunBusy(VaultRunError):
    """Another vault run is queued or running."""


def vault_python(root: Path) -> Path:
    configured = settings.second_brain_python.strip()
    return Path(configured).expanduser() if configured else root / ".venv" / "bin" / "python"


def build_command(command: str, root: Path) -> list[str]:
    """The exact argv for a command. No user text reaches it."""
    if command not in COMMAND_ROLES:
        raise VaultRunError(f"Unknown vault command: {command}")
    argv = [str(vault_python(root)), str(root / "paper_process" / "vault_manager.py"), command]
    if command == "import-staged":
        argv.append(str(Path(settings.second_brain_staging_dir).resolve()))
    return argv


def queue_run(connection: Connection, *, command: str, user_id: str, role: str) -> dict:
    """Record a queued run, or refuse it. The caller schedules `execute_run`."""
    if command not in COMMAND_ROLES:
        raise VaultRunError(f"Unknown vault command: {command}")
    if role not in COMMAND_ROLES[command]:
        raise PermissionError(f"Only {' or '.join(sorted(COMMAND_ROLES[command]))} can run {command}.")
    root = vault_root()
    if root is None:
        raise VaultRunError("The Second Brain vault is not attached (SECOND_BRAIN_VAULT_DIR).")
    if not (root / "paper_process" / "vault_manager.py").exists():
        raise VaultRunError("vault_manager.py was not found in the attached vault.")
    if not vault_python(root).exists():
        raise VaultRunError(f"The vault's Python interpreter was not found at {vault_python(root)}.")
    run_id = str(uuid4())
    try:
        connection.execute(
            "INSERT INTO vault_tool_runs (id, command, requested_by_user_id) VALUES (%s, %s, %s)",
            (run_id, command, user_id),
        )
    except UniqueViolation as exc:
        connection.rollback()
        raise VaultRunBusy("Another vault run is already in progress. Wait for it to finish.") from exc
    connection.execute(
        """
        INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
        VALUES (%s, %s, 'vault_tool_run', %s, 'vault_run_requested', %s::jsonb)
        """,
        (str(uuid4()), user_id, run_id, json.dumps({"command": command})),
    )
    return get_run(connection, run_id)


def execute_run(run_id: str) -> None:
    """Run the queued command to completion. Never raises (background task)."""
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            run = get_run(connection, run_id)
            if run is None or run["status"] != "queued":
                return
            connection.execute(
                "UPDATE vault_tool_runs SET status = 'running', started_at = NOW() WHERE id = %s",
                (run_id,),
            )
            connection.commit()
            exit_code, output = _invoke(run["command"])
            summary: dict = {}
            if run["command"] == "import-staged":
                # Pick up the result files the import just wrote, so the
                # ledger is current the moment the run shows as finished.
                summary["ledger_rows_updated"] = sync_import_results(connection)
            reload_vault()
            connection.execute(
                """
                UPDATE vault_tool_runs
                SET status = %s, exit_code = %s, output_tail = %s, summary_json = %s::jsonb,
                    finished_at = NOW()
                WHERE id = %s
                """,
                ("succeeded" if exit_code == 0 else "failed", exit_code, output, json.dumps(summary), run_id),
            )
            connection.commit()
    except Exception:  # noqa: BLE001 - detached task; the row must not stay 'running'
        logger.exception("Vault run %s crashed", run_id)
        _mark_failed(run_id, "VERILEARN could not complete this run; see the server log.")


def _mark_failed(run_id: str, message: str) -> None:
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute(
                """
                UPDATE vault_tool_runs
                SET status = 'failed', finished_at = NOW(),
                    output_tail = COALESCE(output_tail || E'\\n', '') || %s
                WHERE id = %s AND status IN ('queued', 'running')
                """,
                (message, run_id),
            )
    except Exception:  # noqa: BLE001
        logger.exception("Could not mark vault run %s failed", run_id)


def _invoke(command: str) -> tuple[int, str]:
    root = vault_root()
    if root is None:
        return 1, "The Second Brain vault is no longer attached."
    timeout = (
        settings.vault_import_timeout_seconds if command == "import-staged" else settings.vault_tool_timeout_seconds
    )
    # A small, explicit environment: the vault needs PATH and HOME (Docling's
    # model cache) but none of this server's secrets or database URL.
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(Path.home()), "CUDA_VISIBLE_DEVICES": ""}
    try:
        completed = subprocess.run(  # noqa: S603 - fixed argv from build_command
            build_command(command, root),
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout if isinstance(exc.stdout, str) else ""
        return 124, _tail(f"{partial}\nStopped after {int(timeout)} s (timeout).")
    except OSError as exc:
        return 127, f"The vault command could not start: {exc}"
    stderr = f"\n{completed.stderr}" if completed.stderr else ""
    return completed.returncode, _tail(completed.stdout + stderr)


def _tail(text: str) -> str:
    lines = _ANSI.sub("", text).splitlines()
    return "\n".join(lines[-OUTPUT_TAIL_LINES:])


_RUN_COLUMNS = """
    r.id, r.command, r.status, r.exit_code, r.output_tail, r.summary_json,
    r.created_at, r.started_at, r.finished_at, u.name AS requested_by_name
"""


def get_run(connection: Connection, run_id: str) -> dict | None:
    return connection.execute(
        f"SELECT {_RUN_COLUMNS} FROM vault_tool_runs r JOIN users u ON u.id = r.requested_by_user_id WHERE r.id = %s",
        (run_id,),
    ).fetchone()


def list_runs(connection: Connection, limit: int = 20) -> list[dict]:
    return connection.execute(
        f"""
        SELECT {_RUN_COLUMNS} FROM vault_tool_runs r JOIN users u ON u.id = r.requested_by_user_id
        ORDER BY r.created_at DESC LIMIT %s
        """,
        (limit,),
    ).fetchall()


def recover_interrupted_vault_runs() -> None:
    """Fail runs a backend restart left queued or running (their process is gone)."""
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute(
                """
                UPDATE vault_tool_runs
                SET status = 'failed', finished_at = NOW(),
                    output_tail = COALESCE(output_tail || E'\\n', '') || 'Interrupted by a server restart. Run it again.'
                WHERE status IN ('queued', 'running')
                """
            )
    except Exception:  # noqa: BLE001
        logger.exception("Could not recover interrupted vault runs")
