"""Single-entry-point setup for the PII demo database.

Supports three modes:
  - SQLite (default): creates datasets/pii/pii.db, no external services.
  - Postgres via Docker: --postgres runs the bundled docker-compose.yml.
  - Bring-your-own: set DATABASE_URL to point at any existing database.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from data.pii.model import Base, Person

PII_DIR = Path(__file__).parent
CSV_PATH = PII_DIR / "sample-pii-data.csv"
SQLITE_DB_PATH = PII_DIR / "pii.db"
COMPOSE_FILE = PII_DIR / "docker-compose.yml"
POSTGRES_DEFAULT_URL = (
    "postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo"
)


class SetupError(Exception):
    """Raised for any setup failure that should abort with a clear message."""


def resolve_database_url(use_postgres: bool, env: dict) -> str:
    """Pick the database URL from --postgres / DATABASE_URL / the SQLite default.

    Raises SetupError if both --postgres and DATABASE_URL are set, since the
    two are mutually exclusive ways of choosing a backend.
    """
    env_url = env.get("DATABASE_URL")
    if env_url and use_postgres:
        raise SetupError(
            "Both --postgres and DATABASE_URL are set. Pick one: use "
            "--postgres to spin up the bundled Postgres container, or "
            "unset --postgres and let DATABASE_URL point at your own database."
        )
    if env_url:
        return env_url
    if use_postgres:
        return POSTGRES_DEFAULT_URL
    return f"sqlite:///{SQLITE_DB_PATH}"


def build_mcp_command(database_url: str) -> str:
    """Build the `claude mcp add` command to attach this database via MCP."""
    if database_url.startswith("sqlite:///"):
        db_path = database_url[len("sqlite:///"):]
        return f"claude mcp add pii-db -- npx -y mcp-server-sqlite-npx {db_path}"
    return (
        "claude mcp add pii-db -- npx -y @modelcontextprotocol/server-postgres "
        f"{database_url}"
    )


def wait_for_postgres(engine, max_attempts: int = 30, sleep_fn=time.sleep) -> None:
    """Poll engine.connect() until it succeeds or max_attempts is exhausted."""
    last_error = None
    for _ in range(max_attempts):
        try:
            with engine.connect():
                return
        except OperationalError as exc:
            last_error = exc
            sleep_fn(1)
    raise SetupError(
        f"Postgres did not become ready after {max_attempts} attempts. Check "
        f"`docker compose -f {COMPOSE_FILE} logs postgres`. Last error: {last_error}"
    )


def start_postgres_container(
    compose_file: Path = COMPOSE_FILE, run_fn=subprocess.run
) -> None:
    """Run `docker compose up -d` for the bundled Postgres service."""
    try:
        run_fn(["docker", "compose", "-f", str(compose_file), "up", "-d"], check=True)
    except FileNotFoundError as exc:
        raise SetupError(
            "Docker was not found. Install Docker, or omit --postgres to use "
            "the default SQLite mode instead."
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise SetupError(f"`docker compose up` failed: {exc}") from exc


def verify_data(engine) -> int:
    """Return the current row count in the persons table."""
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(Person))


def run_setup(use_postgres: bool, env: dict) -> str:
    """Resolve the database, create tables, load the CSV, and verify it loaded.

    Returns the resolved database URL. Raises SetupError on any failure.
    """
    database_url = resolve_database_url(use_postgres, env)

    # Imported here, not at module level: load_csv.py calls load_dotenv() at
    # import time, which can overwrite DATABASE_URL from an unrelated .env
    # file found by searching upward from cwd. Deferring the import until
    # after the URL is already resolved avoids that ambient pollution.
    from datasets.pii.load_csv import load_csv

    if use_postgres:
        start_postgres_container()

    engine = create_engine(database_url)

    if use_postgres:
        wait_for_postgres(engine)

    Base.metadata.create_all(engine)
    inserted = load_csv(engine, CSV_PATH)
    print(f"Loaded {inserted} new rows into persons table.")

    count = verify_data(engine)
    print(f"Verified: {count} rows in persons table.")
    print(f"\nDatabase URL: {database_url}")
    print(
        "\nTo attach this database to Claude Code via MCP, run:\n  "
        f"{build_mcp_command(database_url)}"
    )

    return database_url


def main(argv=None) -> int:
    load_dotenv(PII_DIR / ".env")
    parser = argparse.ArgumentParser(description="Set up the PII demo database.")
    parser.add_argument(
        "--postgres",
        action="store_true",
        help="Run Postgres via the bundled docker-compose.yml instead of using SQLite.",
    )
    args = parser.parse_args(argv)

    try:
        run_setup(args.postgres, os.environ)
    except SetupError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
