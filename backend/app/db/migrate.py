from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.core.config import settings

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def ensure_database() -> None:
    parts = conninfo_to_dict(settings.database_url)
    dbname = parts.get("dbname")
    if not dbname:
        return

    maintenance_parts = {**parts, "dbname": "postgres"}
    maintenance_url = make_conninfo(**maintenance_parts)

    with psycopg.connect(maintenance_url, autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (dbname,),
        ).fetchone()
        if exists:
            return
        quoted_dbname = sql.Identifier(dbname)
        connection.execute(sql.SQL("CREATE DATABASE {}").format(quoted_dbname))


def run_migrations() -> None:
    ensure_database()

    with psycopg.connect(settings.database_url) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
              version TEXT PRIMARY KEY,
              applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )

        applied = {
            row[0]
            for row in connection.execute("SELECT version FROM schema_migrations").fetchall()
        }

        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in applied:
                continue
            sql = path.read_text(encoding="utf-8")
            with connection.transaction():
                connection.execute(sql)
                connection.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (path.name,),
                )


if __name__ == "__main__":
    run_migrations()
