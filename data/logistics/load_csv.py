import csv
import os
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import Session

from data.logistics.models import (
    Base,
    Customer,
    DeliveryEvent,
    Driver,
    DriverMonthlyMetric,
    Facility,
    FuelPurchase,
    Load,
    MaintenanceRecord,
    Route,
    SafetyIncident,
    Trailer,
    Trip,
    Truck,
    TruckUtilizationMetric,
)

load_dotenv()  # Load environment variables from .env file
DEFAULT_DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg://postgres:MyDbPassword@localhost:5432/logistics")
CSV_DIR = Path(__file__).parent / "csv-raw"
BATCH_SIZE = 5000

# Load order respects foreign key dependencies:
# Tier 1: dimension tables (no FKs)
# Tier 2: loads (depends on customers, routes)
# Tier 3: trips (depends on loads, drivers, trucks, trailers)
# Tier 4: detail tables (depend on trips + dimensions)
# Tier 5: aggregated metrics (depend on dimensions)
TABLE_LOAD_ORDER = [
    (Driver, "drivers.csv"),
    (Truck, "trucks.csv"),
    (Trailer, "trailers.csv"),
    (Customer, "customers.csv"),
    (Facility, "facilities.csv"),
    (Route, "routes.csv"),
    (Load, "loads.csv"),
    (Trip, "trips.csv"),
    (FuelPurchase, "fuel_purchases.csv"),
    (MaintenanceRecord, "maintenance_records.csv"),
    (DeliveryEvent, "delivery_events.csv"),
    (SafetyIncident, "safety_incidents.csv"),
    (DriverMonthlyMetric, "driver_monthly_metrics.csv"),
    (TruckUtilizationMetric, "truck_utilization_metrics.csv"),
]


def coerce_value(col_type, value):
    """Convert a CSV string value to the appropriate Python type."""
    if value is None or value == "":
        return None
    if isinstance(col_type, String):
        return value
    if isinstance(col_type, Boolean):
        return value.strip().lower() in ("true", "1", "yes")
    if isinstance(col_type, Integer):
        return int(value)
    if isinstance(col_type, Float):
        return float(value)
    if isinstance(col_type, DateTime):
        for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        raise ValueError(f"Cannot parse datetime: {value}")
    if isinstance(col_type, Date):
        return datetime.strptime(value, "%Y-%m-%d").date()
    return value


def coerce_row(model_class, row):
    """Convert all values in a CSV row dict to match the model's column types."""
    result = {}
    for col in model_class.__table__.columns:
        value = row.get(col.name)
        result[col.name] = coerce_value(col.type, value)
    return result


def _load_table(engine, model_class, csv_path: Path) -> int:
    """Bulk-load a single CSV into its table."""
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        rows = [coerce_row(model_class, row) for row in reader]

    inserted = 0
    with Session(engine) as session:
        for i in range(0, len(rows), BATCH_SIZE):
            batch = [model_class(**r) for r in rows[i : i + BATCH_SIZE]]
            session.add_all(batch)
            inserted += len(batch)
        session.commit()

    return inserted


def load_all(engine, csv_dir: Path) -> dict[str, int]:
    """Drop all tables, recreate, and bulk-load CSVs in FK order.

    Returns a dict of {table_name: rows_inserted}.
    """
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    counts = {}
    for model_class, csv_filename in TABLE_LOAD_ORDER:
        csv_path = csv_dir / csv_filename
        count = _load_table(engine, model_class, csv_path)
        table_name = model_class.__tablename__
        counts[table_name] = count
        print(f"  {table_name}: {count:,} rows")

    return counts


def main():
    database_url = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    engine = create_engine(database_url)
    counts = load_all(engine, CSV_DIR)
    total = sum(counts.values())
    print(f"\nLoaded {total:,} total rows across {len(counts)} tables.")


if __name__ == "__main__":
    main()
