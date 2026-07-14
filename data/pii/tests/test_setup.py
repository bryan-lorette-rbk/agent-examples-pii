import pytest

from data.pii.setup import (
    SetupError,
    build_mcp_command,
    resolve_database_url,
    POSTGRES_DEFAULT_URL,
    SQLITE_DB_PATH,
)


def test_resolve_database_url_defaults_to_sqlite():
    url = resolve_database_url(use_postgres=False, env={})
    assert url == f"sqlite:///{SQLITE_DB_PATH}"


def test_resolve_database_url_postgres_flag():
    url = resolve_database_url(use_postgres=True, env={})
    assert url == POSTGRES_DEFAULT_URL


def test_resolve_database_url_bring_your_own():
    url = resolve_database_url(
        use_postgres=False, env={"DATABASE_URL": "postgresql://custom/db"}
    )
    assert url == "postgresql://custom/db"


def test_resolve_database_url_conflict_raises():
    with pytest.raises(SetupError):
        resolve_database_url(
            use_postgres=True, env={"DATABASE_URL": "postgresql://custom/db"}
        )


def test_build_mcp_command_sqlite():
    cmd = build_mcp_command(f"sqlite:///{SQLITE_DB_PATH}")
    assert cmd == (
        f"claude mcp add pii-db -- npx -y mcp-server-sqlite-npx {SQLITE_DB_PATH}"
    )


def test_build_mcp_command_postgres():
    cmd = build_mcp_command(
        "postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo"
    )
    assert cmd == (
        "claude mcp add pii-db -- npx -y @modelcontextprotocol/server-postgres "
        "postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo"
    )


import subprocess
from pathlib import Path

from sqlalchemy.exc import OperationalError

from datasets.pii.setup import start_postgres_container, wait_for_postgres


class _FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


class _FlakyEngine:
    """Fakes an engine whose connect() fails a fixed number of times."""

    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    def connect(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise OperationalError("SELECT 1", {}, Exception("not ready"))
        return _FakeConnection()


def test_wait_for_postgres_succeeds_after_retries():
    engine = _FlakyEngine(fail_times=2)
    sleeps = []
    wait_for_postgres(engine, max_attempts=5, sleep_fn=sleeps.append)
    assert engine.calls == 3
    assert sleeps == [1, 1]


def test_wait_for_postgres_times_out():
    engine = _FlakyEngine(fail_times=10)
    with pytest.raises(SetupError):
        wait_for_postgres(engine, max_attempts=3, sleep_fn=lambda seconds: None)


def test_start_postgres_container_invokes_docker_compose():
    calls = []

    def fake_run(cmd, check):
        calls.append(cmd)

    start_postgres_container(Path("/fake/docker-compose.yml"), run_fn=fake_run)
    assert calls == [["docker", "compose", "-f", "/fake/docker-compose.yml", "up", "-d"]]


def test_start_postgres_container_missing_docker():
    def fake_run(cmd, check):
        raise FileNotFoundError()

    with pytest.raises(SetupError):
        start_postgres_container(Path("/fake/docker-compose.yml"), run_fn=fake_run)


def test_start_postgres_container_compose_failure():
    def fake_run(cmd, check):
        raise subprocess.CalledProcessError(1, cmd)

    with pytest.raises(SetupError):
        start_postgres_container(Path("/fake/docker-compose.yml"), run_fn=fake_run)


from sqlalchemy import create_engine

import datasets.pii.setup as pii_setup
from datasets.pii.setup import run_setup, verify_data

SAMPLE_ROW_CSV = (
    "id,gender,birthdate,maiden_name,lname,fname,address,city,state,zip,"
    "phone,email,cc_type,cc_number,cc_cvc,cc_expiredate\n"
    "1,f,2000/01/01,Doe,Doe,Jane,1 Main St,Metropolis,CA,90210,"
    "555-0100,jane@example.com,v,4111 1111 1111 1111,123,2030/01/01\n"
)


def test_run_setup_sqlite_end_to_end(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(SAMPLE_ROW_CSV)
    monkeypatch.setattr(pii_setup, "CSV_PATH", csv_path)

    db_path = tmp_path / "test.db"
    db_url = run_setup(use_postgres=False, env={"DATABASE_URL": f"sqlite:///{db_path}"})

    assert db_url == f"sqlite:///{db_path}"
    engine = create_engine(db_url)
    assert verify_data(engine) == 1

    captured = capsys.readouterr()
    assert "Loaded 1 new rows into persons table." in captured.out
    assert "Verified: 1 rows in persons table." in captured.out
    assert "mcp-server-sqlite-npx" in captured.out


def test_main_returns_error_code_on_conflict(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://custom/db")
    exit_code = pii_setup.main(["--postgres"])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "Pick one" in captured.err
