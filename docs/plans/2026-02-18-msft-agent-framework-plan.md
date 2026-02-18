# MSFT Agent Framework Demo — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a demo agent using Microsoft Agent Framework that discovers a Postgres schema and runs dynamic SQL queries via an interactive chat loop.

**Architecture:** Single-file agent (`src/msft-agent-framework/data-agent.py`) with three tools (`get_tables`, `get_columns`, `run_query`), a `ChatAgent` with session-based conversation memory, and an async REPL. DB access via raw `psycopg`, LLM via `OpenAIChatClient` pointed at a LiteLLM proxy.

**Tech Stack:** Python 3.12, Microsoft Agent Framework (`agent-framework-core`), `psycopg`, `python-dotenv`

---

### Task 1: Install dependencies

**Files:**
- Modify: `src/msft-agent-framework/requirements.txt` (create if needed)

**Step 1: Install the packages**

```bash
uv pip install agent-framework-core --pre psycopg python-dotenv
```

**Step 2: Verify the import works**

```bash
python -c "from agent_framework import ChatAgent; print('OK')"
```

Expected: `OK`

**Step 3: Commit**

```bash
git add src/msft-agent-framework/
git commit -m "chore: install msft agent-framework dependencies"
```

---

### Task 2: Write the three database tools

**Files:**
- Modify: `src/msft-agent-framework/data-agent.py`

**Step 1: Write a basic test for the tools**

Create `src/msft-agent-framework/test_tools.py`:

```python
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
```

**Step 2: Run tests to verify DB is accessible**

```bash
python -m pytest src/msft-agent-framework/test_tools.py -v
```

Expected: 3 PASS (assumes Postgres is running with loaded data)

**Step 3: Replace data-agent.py with the three tool functions**

Write the DB connection config and three tool functions:

```python
import os
from typing import Annotated

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_CONNINFO = "host=localhost port=5432 dbname=pii_demo user=postgres password=MyDbPassword"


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
```

**Step 4: Commit**

```bash
git add src/msft-agent-framework/data-agent.py src/msft-agent-framework/test_tools.py
git commit -m "feat: add schema-aware DB tools for msft agent"
```

---

### Task 3: Wire up the ChatAgent and interactive REPL

**Files:**
- Modify: `src/msft-agent-framework/data-agent.py`

**Step 1: Add the agent setup and REPL below the tool functions**

Append to `data-agent.py`:

```python
import asyncio
from agent_framework import ChatAgent
from agent_framework.openai import OpenAIChatClient

SYSTEM_PROMPT = (
    "You are a records manager with access to a Postgres database. "
    "Before answering questions about the data, use get_tables and get_columns "
    "to discover the schema. Then use run_query to execute SQL queries. "
    "Present results clearly to the user."
)

client = OpenAIChatClient(
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    model_id=os.getenv("LLM_MODEL_ID", "gpt-4o"),
)

agent = ChatAgent(
    chat_client=client,
    instructions=SYSTEM_PROMPT,
    tools=[get_tables, get_columns, run_query],
)


async def main():
    session = agent.create_session()
    print("PII Agent (MSFT Agent Framework) — type 'quit' to exit\n")
    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in ("quit", "exit", ""):
            break
        response = await agent.run(user_input, session=session)
        print(f"\nAgent: {response}\n")


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 2: Smoke-test the agent manually**

```bash
# Make sure Postgres is running and .env is configured
python src/msft-agent-framework/data-agent.py
```

Type: `How many people are in the database?`
Expected: Agent calls `get_tables`, then `get_columns`, then `run_query("SELECT COUNT(*) FROM persons")`, returns "30" or similar.

**Step 3: Commit**

```bash
git add src/msft-agent-framework/data-agent.py
git commit -m "feat: add ChatAgent REPL for interactive PII queries"
```

---

### Task 4: Update .env.sample and clean up

**Files:**
- Modify: `.env.sample`

**Step 1: Add LLM_MODEL_ID to .env.sample**

```
# air-demo
LLM_API_KEY=<API_KEY>
LLM_BASE_URL=<GATEWAY_URL>
LLM_MODEL_ID=<MODEL_ID>
```

**Step 2: Commit**

```bash
git add .env.sample
git commit -m "chore: add LLM_MODEL_ID to .env.sample"
```
