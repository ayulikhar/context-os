"""Checks that the configured PostgreSQL server has the pgvector extension and that it works.

Run from the project root:  python -m scripts.check_pgvector
Exit codes: 0 ok, 1 extension not installed on the server, 2 could not connect or run the check.
"""
import sys

from sqlalchemy import create_engine, text

from app.config import get_settings


def main() -> int:
    try:
        engine = create_engine(get_settings().database_url)
        with engine.begin() as conn:
            version = conn.execute(text("SHOW server_version")).scalar()
            available = conn.execute(
                text("SELECT default_version FROM pg_available_extensions WHERE name = 'vector'")
            ).scalar()
            if available is None:
                print(f"PostgreSQL {version}: the 'vector' extension is NOT installed on this server.")
                return 1
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))  # needs a role allowed to create it
            installed = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).scalar()
            conn.execute(text("SELECT '[1,2,3]'::vector <=> '[1,2,4]'::vector"))  # exercises the type and operator
        print(f"PostgreSQL {version}: pgvector {installed} is installed and working.")
        return 0
    except Exception as exc:  # report instead of crashing with a traceback
        first_line = (str(exc).splitlines() or [""])[0]
        print(f"Could not check pgvector: {type(exc).__name__}: {first_line}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
