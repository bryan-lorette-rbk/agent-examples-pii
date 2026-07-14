# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PII Agent — an AI agent demo that interacts with PII data through a Postgres database. The `data/` folder contains dataset-specific subfolders (e.g., `data/pii/`), each self-contained with its own schema, loader, and Docker setup. Agent implementations live in `src/`.

## Environment

- **Python**: 3.12 (managed via uv)
- **Package manager**: uv
- **Virtual environment**: `.venv/`

## Architecture

The project has two separate concerns:
- **`data/`** — Dataset provisioning: each subfolder (e.g., `data/pii/`) has its own Docker Compose, SQLAlchemy model, CSV loader, and tests.
- **`src/`** — Agent implementations that interact with the database through their own integration, not through `data/`.

## PII Database Setup (`data/pii/`)

- `data/pii/docker-compose.yml` — Postgres 16 container (postgres/MyDbPassword/pii_demo)
- `data/pii/model.py` — SQLAlchemy ORM model: `Base` and `Person` (flat table, 16 string columns matching CSV)
- `data/pii/load_csv.py` — Idempotent CSV loader with `load_csv(engine, csv_path)` function and CLI entry point
- `data/pii/sample-pii-data.csv` — 30 rows of sample PII data

## Commands

```bash
# Install dependencies
uv pip install -r data/pii/requirements.txt

# Start Postgres
docker compose -f data/pii/docker-compose.yml up -d

# Load sample data into Postgres
python -m data.pii.load_csv

# Run tests
python -m pytest data/pii/tests/ -v

# Run a single test
python -m pytest data/pii/tests/test_model.py::test_person_table_columns -v
```

## Key Details

- Connection string: `postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo`
- `DATABASE_URL` env var overrides the default connection string in load_csv.py
- All Person columns are strings (including dates) — intentional simplicity for the demo
- `load_csv()` is idempotent — skips rows whose `id` already exists

## Logistics Database Setup (`data/logistics/`)

- `data/logistics/docker-compose.yml` — Postgres 16 container on port 5433 (postgres/MyDbPassword/logistics_demo)
- `data/logistics/models.py` — 14 SQLAlchemy models with typed columns (Integer, Float, Date, DateTime, Boolean) and FK constraints
- `data/logistics/load_csv.py` — Bulk CSV loader with FK-aware table ordering, type coercion, batched inserts
- `data/logistics/csv-raw/` — 14 CSV files (~550K total rows of logistics operations data 2022-2024)

### Logistics Commands

```bash
# Start Postgres (port 5433)
docker compose -f data/logistics/docker-compose.yml up -d

# Load all 14 tables
python -m data.logistics.load_csv

# Run tests
python -m pytest data/logistics/tests/ -v
```

### Logistics Key Details

- Connection string: `postgresql+psycopg://postgres:MyDbPassword@localhost:5433/logistics_demo`
- `DATABASE_URL` env var overrides the default connection string
- 14 tables: 6 dimension, 6 transaction, 2 aggregated metrics
- Load order: dimensions → loads → trips → detail tables → metrics
- `load_all()` drops and recreates all tables each run (not idempotent — full reload)
- Some FK columns are nullable (trips.driver_id, trips.truck_id, trips.trailer_id, etc.) to match real data
