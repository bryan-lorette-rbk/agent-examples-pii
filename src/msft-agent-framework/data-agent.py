import os
from typing import Annotated

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_CONNINFO = os.getenv(
    "DB_CONNINFO",
    "host=localhost port=5432 dbname=pii_demo user=postgres password=MyDbPassword",
)


def get_tables() -> str:
    """List all tables in the public schema."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name;"
            )
            tables = [row[0] for row in cur.fetchall()]
        return ", ".join(tables) if tables else "No tables found."
    except Exception as e:
        return f"Error listing tables: {e}"


def get_columns(
    table_name: Annotated[str, "Name of the table to inspect"],
) -> str:
    """Get column names and data types for a given table."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_name = %s ORDER BY ordinal_position;",
                (table_name,),
            )
            cols = cur.fetchall()
        if not cols:
            return f"No columns found for table '{table_name}'."
        return "\n".join(f"{name} ({dtype})" for name, dtype in cols)
    except Exception as e:
        return f"Error getting columns: {e}"


def run_query(
    sql: Annotated[str, "SQL query to execute against the database"],
) -> str:
    """Execute a SQL query and return the results."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(sql)
            if cur.description is None:
                return "Query executed successfully (no results returned)."
            headers = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
        if not rows:
            return "Query returned no rows."
        header_line = " | ".join(headers)
        row_lines = [" | ".join(str(v) for v in row) for row in rows]
        return header_line + "\n" + "\n".join(row_lines)
    except Exception as e:
        return f"SQL error: {e}"
