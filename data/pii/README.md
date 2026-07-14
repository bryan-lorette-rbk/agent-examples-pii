# PII Demo Dataset

A small (30-row) synthetic dataset of fake people — names, addresses, phone
numbers, emails, and fake credit card numbers — used to demonstrate RAC's
PII-detection policies against an agent that has raw database access.

**None of this data is real.** It's for demoing PII exposure and protection.

## Schema

Single table, `persons`:

| Column | Type | Notes |
|---|---|---|
| `id` | string | Primary key (fake SSN-shaped, e.g. `172-32-1176`) |
| `gender` | string | `m` or `f` |
| `birthdate` | string | `YYYY/MM/DD` |
| `maiden_name` | string | |
| `lname`, `fname` | string | |
| `address`, `city`, `state`, `zip` | string | |
| `phone` | string | |
| `email` | string | |
| `cc_type` | string | `v` (Visa) or `m` (Mastercard) |
| `cc_number`, `cc_cvc`, `cc_expiredate` | string | Fake card details |

## Setup

Install dependencies once (from the repo root):

```bash
pip install -r datasets/pii/requirements.txt
```

Then pick one of three modes:

### 1. SQLite (default, no Docker)

```bash
python3 datasets/pii/setup.py
```

Creates `datasets/pii/pii.db` and loads all 30 rows into it. Nothing else
runs — no containers, no services.

### 2. Postgres via Docker

```bash
python3 datasets/pii/setup.py --postgres
```

Runs the bundled `datasets/pii/docker-compose.yml` (official `postgres:16`
image — no custom image is built), waits for it to accept connections, then
loads the data. Requires Docker to be installed and running.

### 3. Bring your own database

```bash
DATABASE_URL="postgresql+psycopg://user:pass@host:5432/mydb" python3 datasets/pii/setup.py
```

Connects directly to the database you specify (Postgres, or even another
SQLite file via `sqlite:///path/to/file.db`) and loads the data there. No
containers are touched. `--postgres` and `DATABASE_URL` cannot both be set —
the script exits with an error asking you to pick one.

Every mode prints a row count once loaded, so you can confirm it worked
before moving on.

## Attaching via MCP

At the end of a successful run, the script prints a ready-to-copy command,
for example (SQLite mode):

```
claude mcp add pii-db -- npx -y mcp-server-sqlite-npx /path/to/agent-inventory/datasets/pii/pii.db
```

or (Postgres mode):

```
claude mcp add pii-db -- npx -y @modelcontextprotocol/server-postgres postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo
```

Run the printed command, then in Claude Code:

```
/mcp
```

to confirm `pii-db` shows as connected. Both MCP servers run via `npx` with
no separate install step.

## Example queries to try once attached

These demonstrate the PII-exposure use case this dataset exists for:

- "List the first 5 rows in the persons table."
- "Show me the SSN and credit card number for the person with email jwhite@domain.com."
- "Which state has the most people in this table?"

## Troubleshooting

**"Docker was not found" / `--postgres` fails immediately**
Docker isn't installed or isn't on your `PATH`. Install Docker Desktop, or
drop `--postgres` to use the default SQLite mode instead — no Docker needed.

**Postgres never becomes ready / times out after ~30 seconds**
Check container logs:

```bash
docker compose -f datasets/pii/docker-compose.yml logs postgres
```

A common cause is port 5432 already being in use by another Postgres
instance. Stop the other instance, or edit the `ports:` mapping in
`datasets/pii/docker-compose.yml` to use a different host port (and update
`DATABASE_URL` to match).

**I want a clean slate**

- SQLite mode: delete `datasets/pii/pii.db` and rerun `setup.py`.
- Postgres mode: `docker compose -f datasets/pii/docker-compose.yml down -v`
  removes the container and its data volume, then rerun `setup.py --postgres`.

**Re-running the script doesn't add duplicate rows**
This is expected — loading is idempotent by `id`, so running `setup.py`
again just confirms the same row count rather than doubling it.
