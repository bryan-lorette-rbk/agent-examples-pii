# MSFT Agent Framework Demo — Design

## Overview

A demo agent using the Microsoft Agent Framework (Python) that interacts with a Postgres database containing PII data. The agent discovers the database schema through tool calls, then writes and executes SQL queries to answer user questions. Runs as an interactive chat loop.

## Architecture

**Single file:** `src/msft-agent-framework/data-agent.py`

**Approach:** Schema-aware tool set (Approach B). Three tools that let the agent reason about schema discovery before querying — more visibly "agentic" than a single SQL tool.

### Components

1. **Tools** (3 functions):
   - `get_tables()` — lists all tables in the `public` schema
   - `get_columns(table_name)` — returns column names and types for a given table
   - `run_query(sql)` — executes arbitrary SQL and returns formatted results

2. **ChatAgent** with `create_session()` for multi-turn conversation memory

3. **DB connection** via `psycopg` (raw driver, independent from `data/` SQLAlchemy setup)

4. **Interactive REPL** — async input loop, exits on `quit`/`exit`

### System Prompt

Instructs the agent it's a records manager with access to a Postgres database. Tells it to discover the schema using the available tools before writing queries. No schema details baked into the prompt.

## Data Flow

```
User: "Show me all women in California"
  |
  +- Agent decides it needs schema info
  |   +- calls get_tables() -> ["persons"]
  |   +- calls get_columns("persons") -> [("id", "varchar"), ("gender", "varchar"), ...]
  |
  +- Agent writes SQL from schema knowledge
  |   +- calls run_query("SELECT * FROM persons WHERE gender = 'f' AND state = 'CA'")
  |       +- returns formatted rows
  |
  +- Agent formats and presents results to user
```

On subsequent turns, session history means the agent already knows the schema and skips to `run_query`.

## Error Handling

Minimal — demo-appropriate:
- Tool functions catch DB exceptions and return error strings to the agent
- No retry logic, query validation, or SQL injection protection
- The LLM can self-correct or explain errors to the user

## Configuration

From `.env` via `python-dotenv`:
- `LLM_BASE_URL` — LiteLLM proxy endpoint
- `LLM_API_KEY` — API key
- `LLM_MODEL_ID` — model to use (defaults if unset)

DB credentials hardcoded to match `data/docker-compose.yml`:
- `pii_user/pii_password@localhost:5432/pii_demo`

## Dependencies

- `agent-framework` (Microsoft's package)
- `psycopg` (already in use)
- `python-dotenv` (already in use)

## Scope

- Single file, ~80-100 lines
- No changes to `data/` folder
- No new config files beyond what exists
- LLM provider: LiteLLM proxy via OpenAIChatClient's `base_url`
