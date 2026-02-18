"""Smoke tests for DB tools — requires a running Postgres with loaded data."""
import psycopg
import pytest

DB_CONNINFO = "host=localhost port=5432 dbname=pii_demo user=postgres password=MyDbPassword"


def test_get_tables_returns_persons():
    with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public';"
        )
        tables = [row[0] for row in cur.fetchall()]
    assert "persons" in tables


def test_get_columns_returns_expected():
    with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'persons';"
        )
        columns = [row[0] for row in cur.fetchall()]
    assert "fname" in columns
    assert "email" in columns
    assert len(columns) == 16


def test_run_query_returns_rows():
    with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM persons;")
        count = cur.fetchone()[0]
    assert count == 30
