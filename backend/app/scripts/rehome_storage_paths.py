"""Repoint absolute file paths left behind by a previous container deployment.

`thesis_versions.file_path` and `markdown_path` are stored absolute. A backend
that ran inside a container recorded them under that container's filesystem root
(typically `/app/storage/...`). After moving to a host-run backend those paths no
longer resolve, and every affected version silently parses to zero references —
the draft looks empty rather than broken, which is the worst way to fail.

This is a script rather than a SQL migration on purpose: only a database with
that history needs the rewrite, and the correct destination is a host path no
migration could know.

    uv run python -m app.scripts.rehome_storage_paths            # report only
    uv run python -m app.scripts.rehome_storage_paths --apply    # rewrite

Rows whose file is missing at the new location are reported and left untouched,
so a partial copy is never papered over with a path that also does not resolve.
"""

import argparse
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings

DEFAULT_OLD_ROOT = "/app/storage"
COLUMNS = ("file_path", "markdown_path")


def _new_path(value: str, old_root: str, new_root: Path) -> str | None:
    if not value or not value.startswith(old_root):
        return None
    relative = value[len(old_root) :].lstrip("/")
    return str((new_root / relative).resolve())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write the changes")
    parser.add_argument(
        "--old-root",
        default=DEFAULT_OLD_ROOT,
        help=f"absolute prefix recorded by the old deployment (default: {DEFAULT_OLD_ROOT})",
    )
    parser.add_argument(
        "--new-root",
        default=None,
        help="host storage directory (default: the parent of the configured upload dir)",
    )
    args = parser.parse_args()

    new_root = Path(args.new_root).resolve() if args.new_root else settings.upload_dir.resolve().parent
    if not new_root.is_dir():
        print(f"Storage directory does not exist: {new_root}", file=sys.stderr)
        return 1

    print(f"Rewriting {args.old_root!r} -> {new_root}")
    updated = missing = 0

    with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
        rows = connection.execute(
            f"""
            SELECT id, version_number, {", ".join(COLUMNS)}
            FROM thesis_versions
            WHERE {" OR ".join(f"{column} LIKE %s" for column in COLUMNS)}
            ORDER BY version_number
            """,
            tuple(f"{args.old_root}%" for _ in COLUMNS),
        ).fetchall()

        for row in rows:
            changes: dict[str, str] = {}
            for column in COLUMNS:
                candidate = _new_path(row[column] or "", args.old_root, new_root)
                if candidate is None:
                    continue
                if not Path(candidate).exists():
                    print(f"  v{row['version_number']} {column}: MISSING at {candidate}")
                    missing += 1
                    continue
                changes[column] = candidate

            if not changes:
                continue

            print(f"  v{row['version_number']}: {', '.join(sorted(changes))}")
            if args.apply:
                assignments = ", ".join(f"{column} = %s" for column in changes)
                connection.execute(
                    f"UPDATE thesis_versions SET {assignments} WHERE id = %s",
                    (*changes.values(), row["id"]),
                )
            updated += 1

        if args.apply:
            connection.commit()

    print(f"\n{updated} version(s) {'rewritten' if args.apply else 'would be rewritten'}.")
    if missing:
        print(f"{missing} path(s) had no file at the new location and were left unchanged.")
    if not args.apply and updated:
        print("Re-run with --apply to write the changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
