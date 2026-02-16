# Database Setup Design

## Purpose

Self-contained database provisioning for the PII Agent demo. This lives in `data/` and is separate from the agent itself — it only establishes the Postgres database, schema, and loads sample data.

## Decisions

- **Postgres provisioning**: Docker Compose (Postgres 16)
- **Schema**: Single flat `persons` table mirroring the CSV
- **Python DB layer**: SQLAlchemy ORM with psycopg v3 driver
- **All dates kept as strings** — no parsing complexity for a demo

## Folder Structure

```
data/
├── docker-compose.yml      # Postgres 16 container
├── model.py                # SQLAlchemy ORM model (Person table)
├── load_csv.py             # Script to read CSV and insert into DB
├── sample-pii-data.csv     # Existing sample data (30 rows)
└── requirements.txt        # sqlalchemy, psycopg[binary]
```

## Docker Compose

Single `postgres:16` service:
- Port 5432 exposed
- Credentials: `pii_user` / `pii_password` / `pii_demo` database
- Named volume for persistence

## Data Model

One `persons` table with columns matching CSV fields:
- `id` (string, primary key) — SSN-like identifier
- `gender`, `birthdate`, `maiden_name`, `lname`, `fname` — personal info
- `address`, `city`, `state`, `zip` — location
- `phone`, `email` — contact
- `cc_type`, `cc_number`, `cc_cvc`, `cc_expiredate` — payment

All columns are strings.

## Load Script

`load_csv.py` — CLI script that:
1. Reads `sample-pii-data.csv` via Python csv module
2. Connects to Postgres via SQLAlchemy (`postgresql+psycopg://`)
3. Creates table if not exists (`create_all`)
4. Inserts rows, skipping duplicates on re-run (idempotent)
5. Prints summary (row count)

Connection string from env var `DATABASE_URL` with sensible default for Docker setup.

## Dependencies

- `sqlalchemy` — ORM and table creation
- `psycopg[binary]` — Postgres v3 driver
