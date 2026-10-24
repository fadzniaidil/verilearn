"""Vault CLI runs: allow-listed, role-gated, one at a time, always recorded."""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.config import settings
from app.db.connection import get_connection
from app.services.second_brain import vault_cli
from app.services.second_brain.vault_cli import VaultRunBusy, VaultRunError, build_command, queue_run

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")


@pytest.fixture()
def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "paper_process").mkdir()
    (tmp_path / "paper_process" / "vault_manager.py").write_text("# stub")
    (tmp_path / ".venv" / "bin").mkdir(parents=True)
    (tmp_path / ".venv" / "bin" / "python").write_text("")
    monkeypatch.setattr(vault_cli, "vault_root", lambda: tmp_path)
    monkeypatch.setattr(settings, "second_brain_python", "")
    monkeypatch.setattr(settings, "second_brain_staging_dir", tmp_path / "staging")
    return tmp_path


@pytest.fixture()
def connection() -> Iterator:
    original = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    for conn in get_connection():
        conn.execute("TRUNCATE vault_tool_runs, audit_events, users RESTART IDENTITY CASCADE")
        yield conn
    settings.database_url = original


def _user(conn, role: str) -> str:
    user_id = str(uuid4())
    conn.execute(
        "INSERT INTO users (id, username, name, email, role, password_hash) VALUES (%s, %s, 'U', %s, %s, 'x')",
        (user_id, f"u-{user_id[:8]}", f"{user_id[:8]}@example.com", role),
    )
    return user_id


def test_argv_is_fixed_and_import_gets_the_staging_dir(vault: Path) -> None:
    argv = build_command("import-staged", vault)
    assert argv == [
        str(vault / ".venv/bin/python"),
        str(vault / "paper_process/vault_manager.py"),
        "import-staged",
        str((vault / "staging").resolve()),
    ]
    assert build_command("audit", vault)[2:] == ["audit"]
    with pytest.raises(VaultRunError):
        build_command("ingest-all; rm -rf /", vault)


def test_supervisor_may_import_but_not_run_vault_wide_commands(vault, connection) -> None:
    supervisor = _user(connection, "supervisor")
    with pytest.raises(PermissionError):
        queue_run(connection, command="sync", user_id=supervisor, role="supervisor")
    run = queue_run(connection, command="import-staged", user_id=supervisor, role="supervisor")
    assert run["status"] == "queued"


def test_only_one_vault_run_at_a_time(vault, connection) -> None:
    admin = _user(connection, "admin")
    queue_run(connection, command="audit", user_id=admin, role="admin")
    connection.commit()
    with pytest.raises(VaultRunBusy):
        queue_run(connection, command="validate", user_id=admin, role="admin")


def test_execute_records_outcome_and_strips_ansi(vault, connection, monkeypatch) -> None:
    admin = _user(connection, "admin")
    run = queue_run(connection, command="validate", user_id=admin, role="admin")
    connection.commit()
    monkeypatch.setattr(
        vault_cli.subprocess, "run",
        lambda *a, **k: type("Done", (), {"returncode": 1, "stdout": "\x1b[32mErrors: 2\x1b[0m\n", "stderr": ""})(),
    )
    vault_cli.execute_run(run["id"])
    finished = vault_cli.get_run(connection, run["id"])
    assert finished["status"] == "failed"
    assert finished["exit_code"] == 1
    assert finished["output_tail"] == "Errors: 2"
    assert finished["finished_at"] is not None


def test_restart_fails_runs_left_in_flight(vault, connection) -> None:
    admin = _user(connection, "admin")
    run = queue_run(connection, command="audit", user_id=admin, role="admin")
    connection.commit()
    vault_cli.recover_interrupted_vault_runs()
    recovered = vault_cli.get_run(connection, run["id"])
    assert recovered["status"] == "failed"
    assert "server restart" in recovered["output_tail"]


def test_detached_vault_cannot_queue(connection, monkeypatch) -> None:
    monkeypatch.setattr(vault_cli, "vault_root", lambda: None)
    admin = _user(connection, "admin")
    with pytest.raises(VaultRunError, match="not attached"):
        queue_run(connection, command="audit", user_id=admin, role="admin")
