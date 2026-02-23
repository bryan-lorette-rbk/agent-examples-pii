# Logistics Data Loader Design

**Date:** 2026-02-23
**Status:** Approved

## Goal

Create a self-contained data provisioning setup for the logistics dataset in `data/logistics/`, following the same pattern as `data/pii/` but adapted for a larger, relational dataset with proper types.

## Decisions

- **Column types:** Proper typed columns (Integer, Float, Date, DateTime, Boolean) with foreign key constraints
- **Database:** Separate `logistics_demo` database on the same Postgres image, port 5433
- **Load strategy:** Truncate + bulk insert (drop/recreate tables each run)
- **Model organization:** Single `models.py` file for all 14 tables (~300 lines)

## File Structure

```
data/logistics/
├── __init__.py
├── csv-raw/              # existing CSV files + schema doc
├── docker-compose.yml    # Postgres 16, logistics_demo database, port 5433
├── models.py             # 14 SQLAlchemy models with typed columns + FKs
├── load_csv.py           # Bulk loader with FK-aware table ordering
├── requirements.txt      # sqlalchemy, psycopg[binary], pytest
└── tests/
    ├── __init__.py
    ├── test_models.py    # Column checks, PK/FK validation (in-memory SQLite)
    └── test_load_csv.py  # Bulk load, field mapping, FK ordering (in-memory SQLite)
```

## Database

- **Image:** Postgres 16
- **Port:** 5433 (avoids conflict with PII on 5432)
- **Database:** `logistics_demo`
- **Credentials:** `postgres / MyDbPassword`
- **Connection string:** `postgresql+psycopg://postgres:MyDbPassword@localhost:5433/logistics_demo`

## Tables (14 total)

### Dimension Tables (6)
| Table | PK | Rows | Key Columns |
|-------|-----|------|-------------|
| drivers | driver_id | 150 | name, hire/term dates, license, terminal |
| trucks | truck_id | 120 | unit number, make, VIN, status |
| trailers | trailer_id | 180 | type, length, VIN, status |
| customers | customer_id | 200 | name, type, terms, status |
| facilities | facility_id | 50 | name, type, city, lat/lon |
| routes | route_id | 57 | origin/dest, distance, rates |

### Transaction Tables (6)
| Table | PK | FKs | Rows |
|-------|-----|-----|------|
| loads | load_id | customer_id, route_id | 57,096 |
| trips | trip_id | load_id, driver_id, truck_id, trailer_id | 57,096 |
| fuel_purchases | fuel_purchase_id | trip_id, truck_id, driver_id | 131,120 |
| maintenance_records | maintenance_id | truck_id | 6,533 |
| delivery_events | event_id | load_id, trip_id, facility_id | 114,192 |
| safety_incidents | incident_id | trip_id, truck_id, driver_id | 114 |

### Aggregated Metrics (2)
| Table | Composite PK | Rows |
|-------|-------------|------|
| driver_monthly_metrics | (driver_id, month) | 4,914 |
| truck_utilization_metrics | (truck_id, month) | 4,213 |

## Load Order (FK-aware)

1. drivers, trucks, trailers, customers, facilities, routes (no deps)
2. loads (depends on customers, routes)
3. trips (depends on loads, drivers, trucks, trailers)
4. fuel_purchases, maintenance_records, delivery_events, safety_incidents (depend on trips, trucks, drivers, facilities)
5. driver_monthly_metrics, truck_utilization_metrics (depend on drivers, trucks)

## Loader Design

- `load_all(engine, csv_dir)` drops all tables via `Base.metadata.drop_all()`, recreates with `create_all()`, then bulk-inserts each CSV in order
- Type coercion: parse dates with `datetime.strptime`, cast numeric strings to int/float, handle empty strings as NULL
- Uses `session.add_all()` with batches for memory efficiency on large tables
- CLI: `python -m data.logistics.load_csv`
- `DATABASE_URL` env var override

## Testing

- In-memory SQLite for all tests (same as PII)
- `test_models.py`: column names, primary keys, foreign keys per model
- `test_load_csv.py`: small inline CSVs, verify row counts, field types, FK ordering
