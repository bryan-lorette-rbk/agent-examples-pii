# Logistics Data Loader Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Create a self-contained data provisioning setup for the logistics dataset (`data/logistics/`), with 14 typed SQLAlchemy models, FK constraints, and a bulk CSV loader.

**Architecture:** Follows the `data/pii/` pattern — Docker Compose for Postgres, SQLAlchemy models, CSV loader with CLI entry point, pytest tests against in-memory SQLite. Adapted for 14 relational tables with proper column types and FK-aware load ordering.

**Tech Stack:** Python 3.12, SQLAlchemy 2.x (mapped_column), psycopg, Postgres 16, pytest, uv

---

### Task 1: Scaffold files

**Files:**
- Create: `data/logistics/__init__.py`
- Create: `data/logistics/requirements.txt`
- Create: `data/logistics/docker-compose.yml`
- Create: `data/logistics/tests/__init__.py`

**Step 1: Create package init**

```python
# data/logistics/__init__.py
# (empty file)
```

**Step 2: Create requirements.txt**

```
sqlalchemy
psycopg[binary]
pytest
```

**Step 3: Create docker-compose.yml**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: MyDbPassword
      POSTGRES_DB: logistics_demo
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

**Step 4: Create test package init**

```python
# data/logistics/tests/__init__.py
# (empty file)
```

**Step 5: Commit**

```bash
git add data/logistics/__init__.py data/logistics/requirements.txt data/logistics/docker-compose.yml data/logistics/tests/__init__.py
git commit -m "feat(logistics): scaffold package, docker-compose, requirements"
```

---

### Task 2: Write dimension model tests

**Files:**
- Create: `data/logistics/tests/test_models.py`

**Step 1: Write the failing tests**

Write tests for all 6 dimension tables plus the 6 transaction tables plus the 2 metric tables. Use parametrize for column checks. Also test PKs and FKs.

```python
import pytest
from sqlalchemy import create_engine, inspect

from data.logistics.models import Base


def _get_inspector():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return inspect(engine)


# ---------- Column checks (all 14 tables) ----------

EXPECTED_COLUMNS = {
    "drivers": {
        "driver_id", "first_name", "last_name", "hire_date",
        "termination_date", "license_number", "license_state",
        "date_of_birth", "home_terminal", "employment_status",
        "cdl_class", "years_experience",
    },
    "trucks": {
        "truck_id", "unit_number", "make", "model_year", "vin",
        "acquisition_date", "acquisition_mileage", "fuel_type",
        "tank_capacity_gallons", "status", "home_terminal",
    },
    "trailers": {
        "trailer_id", "trailer_number", "trailer_type", "length_feet",
        "model_year", "vin", "acquisition_date", "status",
        "current_location",
    },
    "customers": {
        "customer_id", "customer_name", "customer_type",
        "credit_terms_days", "primary_freight_type", "account_status",
        "contract_start_date", "annual_revenue_potential",
    },
    "facilities": {
        "facility_id", "facility_name", "facility_type", "city",
        "state", "latitude", "longitude", "dock_doors",
        "operating_hours",
    },
    "routes": {
        "route_id", "origin_city", "origin_state", "destination_city",
        "destination_state", "typical_distance_miles",
        "base_rate_per_mile", "fuel_surcharge_rate",
        "typical_transit_days",
    },
    "loads": {
        "load_id", "customer_id", "route_id", "load_date",
        "load_type", "weight_lbs", "pieces", "revenue",
        "fuel_surcharge", "accessorial_charges", "load_status",
        "booking_type",
    },
    "trips": {
        "trip_id", "load_id", "driver_id", "truck_id", "trailer_id",
        "dispatch_date", "actual_distance_miles",
        "actual_duration_hours", "fuel_gallons_used", "average_mpg",
        "idle_time_hours", "trip_status",
    },
    "fuel_purchases": {
        "fuel_purchase_id", "trip_id", "truck_id", "driver_id",
        "purchase_date", "location_city", "location_state", "gallons",
        "price_per_gallon", "total_cost", "fuel_card_number",
    },
    "maintenance_records": {
        "maintenance_id", "truck_id", "maintenance_date",
        "maintenance_type", "odometer_reading", "labor_hours",
        "labor_cost", "parts_cost", "total_cost", "facility_location",
        "downtime_hours", "service_description",
    },
    "delivery_events": {
        "event_id", "load_id", "trip_id", "event_type", "facility_id",
        "scheduled_datetime", "actual_datetime", "detention_minutes",
        "on_time_flag", "location_city", "location_state",
    },
    "safety_incidents": {
        "incident_id", "trip_id", "truck_id", "driver_id",
        "incident_date", "incident_type", "location_city",
        "location_state", "at_fault_flag", "injury_flag",
        "vehicle_damage_cost", "cargo_damage_cost", "claim_amount",
        "preventable_flag", "description",
    },
    "driver_monthly_metrics": {
        "driver_id", "month", "trips_completed", "total_miles",
        "total_revenue", "average_mpg", "total_fuel_gallons",
        "on_time_delivery_rate", "average_idle_hours",
    },
    "truck_utilization_metrics": {
        "truck_id", "month", "trips_completed", "total_miles",
        "total_revenue", "average_mpg", "maintenance_events",
        "maintenance_cost", "downtime_hours", "utilization_rate",
    },
}


@pytest.mark.parametrize("table_name,expected", EXPECTED_COLUMNS.items())
def test_table_columns(table_name, expected):
    inspector = _get_inspector()
    columns = {col["name"] for col in inspector.get_columns(table_name)}
    assert columns == expected


# ---------- Primary key checks ----------

EXPECTED_PKS = {
    "drivers": ["driver_id"],
    "trucks": ["truck_id"],
    "trailers": ["trailer_id"],
    "customers": ["customer_id"],
    "facilities": ["facility_id"],
    "routes": ["route_id"],
    "loads": ["load_id"],
    "trips": ["trip_id"],
    "fuel_purchases": ["fuel_purchase_id"],
    "maintenance_records": ["maintenance_id"],
    "delivery_events": ["event_id"],
    "safety_incidents": ["incident_id"],
    "driver_monthly_metrics": ["driver_id", "month"],
    "truck_utilization_metrics": ["truck_id", "month"],
}


@pytest.mark.parametrize("table_name,expected_pk", EXPECTED_PKS.items())
def test_primary_keys(table_name, expected_pk):
    inspector = _get_inspector()
    pk = inspector.get_pk_constraint(table_name)
    assert sorted(pk["constrained_columns"]) == sorted(expected_pk)


# ---------- Foreign key checks ----------

# Map: table -> list of (local_col, referred_table, referred_col)
EXPECTED_FKS = {
    "loads": [
        ("customer_id", "customers", "customer_id"),
        ("route_id", "routes", "route_id"),
    ],
    "trips": [
        ("load_id", "loads", "load_id"),
        ("driver_id", "drivers", "driver_id"),
        ("truck_id", "trucks", "truck_id"),
        ("trailer_id", "trailers", "trailer_id"),
    ],
    "fuel_purchases": [
        ("trip_id", "trips", "trip_id"),
        ("truck_id", "trucks", "truck_id"),
        ("driver_id", "drivers", "driver_id"),
    ],
    "maintenance_records": [
        ("truck_id", "trucks", "truck_id"),
    ],
    "delivery_events": [
        ("load_id", "loads", "load_id"),
        ("trip_id", "trips", "trip_id"),
        ("facility_id", "facilities", "facility_id"),
    ],
    "safety_incidents": [
        ("trip_id", "trips", "trip_id"),
        ("truck_id", "trucks", "truck_id"),
        ("driver_id", "drivers", "driver_id"),
    ],
    "driver_monthly_metrics": [
        ("driver_id", "drivers", "driver_id"),
    ],
    "truck_utilization_metrics": [
        ("truck_id", "trucks", "truck_id"),
    ],
}


@pytest.mark.parametrize("table_name,expected_fks", EXPECTED_FKS.items())
def test_foreign_keys(table_name, expected_fks):
    inspector = _get_inspector()
    fks = inspector.get_foreign_keys(table_name)
    actual = set()
    for fk in fks:
        for local_col, remote_col in zip(
            fk["constrained_columns"], fk["referred_columns"]
        ):
            actual.add((local_col, fk["referred_table"], remote_col))
    expected = set(tuple(x) for x in expected_fks)
    assert actual == expected
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest data/logistics/tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'data.logistics.models'`

**Step 3: Commit failing tests**

```bash
git add data/logistics/tests/test_models.py
git commit -m "test(logistics): add model schema tests (red)"
```

---

### Task 3: Implement all 14 models

**Files:**
- Create: `data/logistics/models.py`

**Step 1: Write all models**

```python
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# ── Dimension Tables ──────────────────────────────────────────────


class Driver(Base):
    __tablename__ = "drivers"

    driver_id: Mapped[str] = mapped_column(String, primary_key=True)
    first_name: Mapped[str] = mapped_column(String)
    last_name: Mapped[str] = mapped_column(String)
    hire_date: Mapped[date] = mapped_column(Date)
    termination_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    license_number: Mapped[str] = mapped_column(String)
    license_state: Mapped[str] = mapped_column(String)
    date_of_birth: Mapped[date] = mapped_column(Date)
    home_terminal: Mapped[str] = mapped_column(String)
    employment_status: Mapped[str] = mapped_column(String)
    cdl_class: Mapped[str] = mapped_column(String)
    years_experience: Mapped[int] = mapped_column(Integer)


class Truck(Base):
    __tablename__ = "trucks"

    truck_id: Mapped[str] = mapped_column(String, primary_key=True)
    unit_number: Mapped[str] = mapped_column(String)
    make: Mapped[str] = mapped_column(String)
    model_year: Mapped[int] = mapped_column(Integer)
    vin: Mapped[str] = mapped_column(String)
    acquisition_date: Mapped[date] = mapped_column(Date)
    acquisition_mileage: Mapped[int] = mapped_column(Integer)
    fuel_type: Mapped[str] = mapped_column(String)
    tank_capacity_gallons: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String)
    home_terminal: Mapped[str] = mapped_column(String)


class Trailer(Base):
    __tablename__ = "trailers"

    trailer_id: Mapped[str] = mapped_column(String, primary_key=True)
    trailer_number: Mapped[str] = mapped_column(String)
    trailer_type: Mapped[str] = mapped_column(String)
    length_feet: Mapped[int] = mapped_column(Integer)
    model_year: Mapped[int] = mapped_column(Integer)
    vin: Mapped[str] = mapped_column(String)
    acquisition_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String)
    current_location: Mapped[str] = mapped_column(String)


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String, primary_key=True)
    customer_name: Mapped[str] = mapped_column(String)
    customer_type: Mapped[str] = mapped_column(String)
    credit_terms_days: Mapped[int] = mapped_column(Integer)
    primary_freight_type: Mapped[str] = mapped_column(String)
    account_status: Mapped[str] = mapped_column(String)
    contract_start_date: Mapped[date] = mapped_column(Date)
    annual_revenue_potential: Mapped[int] = mapped_column(Integer)


class Facility(Base):
    __tablename__ = "facilities"

    facility_id: Mapped[str] = mapped_column(String, primary_key=True)
    facility_name: Mapped[str] = mapped_column(String)
    facility_type: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String)
    state: Mapped[str] = mapped_column(String)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    dock_doors: Mapped[int] = mapped_column(Integer)
    operating_hours: Mapped[str] = mapped_column(String)


class Route(Base):
    __tablename__ = "routes"

    route_id: Mapped[str] = mapped_column(String, primary_key=True)
    origin_city: Mapped[str] = mapped_column(String)
    origin_state: Mapped[str] = mapped_column(String)
    destination_city: Mapped[str] = mapped_column(String)
    destination_state: Mapped[str] = mapped_column(String)
    typical_distance_miles: Mapped[int] = mapped_column(Integer)
    base_rate_per_mile: Mapped[float] = mapped_column(Float)
    fuel_surcharge_rate: Mapped[float] = mapped_column(Float)
    typical_transit_days: Mapped[int] = mapped_column(Integer)


# ── Transaction Tables ────────────────────────────────────────────


class Load(Base):
    __tablename__ = "loads"

    load_id: Mapped[str] = mapped_column(String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"))
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.route_id"))
    load_date: Mapped[date] = mapped_column(Date)
    load_type: Mapped[str] = mapped_column(String)
    weight_lbs: Mapped[int] = mapped_column(Integer)
    pieces: Mapped[int] = mapped_column(Integer)
    revenue: Mapped[float] = mapped_column(Float)
    fuel_surcharge: Mapped[float] = mapped_column(Float)
    accessorial_charges: Mapped[float] = mapped_column(Float)
    load_status: Mapped[str] = mapped_column(String)
    booking_type: Mapped[str] = mapped_column(String)


class Trip(Base):
    __tablename__ = "trips"

    trip_id: Mapped[str] = mapped_column(String, primary_key=True)
    load_id: Mapped[str] = mapped_column(ForeignKey("loads.load_id"))
    driver_id: Mapped[str] = mapped_column(ForeignKey("drivers.driver_id"))
    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.truck_id"))
    trailer_id: Mapped[str] = mapped_column(ForeignKey("trailers.trailer_id"))
    dispatch_date: Mapped[date] = mapped_column(Date)
    actual_distance_miles: Mapped[int] = mapped_column(Integer)
    actual_duration_hours: Mapped[float] = mapped_column(Float)
    fuel_gallons_used: Mapped[float] = mapped_column(Float)
    average_mpg: Mapped[float] = mapped_column(Float)
    idle_time_hours: Mapped[float] = mapped_column(Float)
    trip_status: Mapped[str] = mapped_column(String)


class FuelPurchase(Base):
    __tablename__ = "fuel_purchases"

    fuel_purchase_id: Mapped[str] = mapped_column(String, primary_key=True)
    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.trip_id"))
    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.truck_id"))
    driver_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("drivers.driver_id"), nullable=True
    )
    purchase_date: Mapped[datetime] = mapped_column(DateTime)
    location_city: Mapped[str] = mapped_column(String)
    location_state: Mapped[str] = mapped_column(String)
    gallons: Mapped[float] = mapped_column(Float)
    price_per_gallon: Mapped[float] = mapped_column(Float)
    total_cost: Mapped[float] = mapped_column(Float)
    fuel_card_number: Mapped[str] = mapped_column(String)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    maintenance_id: Mapped[str] = mapped_column(String, primary_key=True)
    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.truck_id"))
    maintenance_date: Mapped[date] = mapped_column(Date)
    maintenance_type: Mapped[str] = mapped_column(String)
    odometer_reading: Mapped[int] = mapped_column(Integer)
    labor_hours: Mapped[float] = mapped_column(Float)
    labor_cost: Mapped[float] = mapped_column(Float)
    parts_cost: Mapped[float] = mapped_column(Float)
    total_cost: Mapped[float] = mapped_column(Float)
    facility_location: Mapped[str] = mapped_column(String)
    downtime_hours: Mapped[float] = mapped_column(Float)
    service_description: Mapped[str] = mapped_column(String)


class DeliveryEvent(Base):
    __tablename__ = "delivery_events"

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    load_id: Mapped[str] = mapped_column(ForeignKey("loads.load_id"))
    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.trip_id"))
    event_type: Mapped[str] = mapped_column(String)
    facility_id: Mapped[str] = mapped_column(ForeignKey("facilities.facility_id"))
    scheduled_datetime: Mapped[datetime] = mapped_column(DateTime)
    actual_datetime: Mapped[datetime] = mapped_column(DateTime)
    detention_minutes: Mapped[int] = mapped_column(Integer)
    on_time_flag: Mapped[bool] = mapped_column(Boolean)
    location_city: Mapped[str] = mapped_column(String)
    location_state: Mapped[str] = mapped_column(String)


class SafetyIncident(Base):
    __tablename__ = "safety_incidents"

    incident_id: Mapped[str] = mapped_column(String, primary_key=True)
    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.trip_id"))
    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.truck_id"))
    driver_id: Mapped[str] = mapped_column(ForeignKey("drivers.driver_id"))
    incident_date: Mapped[datetime] = mapped_column(DateTime)
    incident_type: Mapped[str] = mapped_column(String)
    location_city: Mapped[str] = mapped_column(String)
    location_state: Mapped[str] = mapped_column(String)
    at_fault_flag: Mapped[bool] = mapped_column(Boolean)
    injury_flag: Mapped[bool] = mapped_column(Boolean)
    vehicle_damage_cost: Mapped[float] = mapped_column(Float)
    cargo_damage_cost: Mapped[float] = mapped_column(Float)
    claim_amount: Mapped[float] = mapped_column(Float)
    preventable_flag: Mapped[bool] = mapped_column(Boolean)
    description: Mapped[str] = mapped_column(String)


# ── Aggregated Metric Tables ─────────────────────────────────────


class DriverMonthlyMetric(Base):
    __tablename__ = "driver_monthly_metrics"

    driver_id: Mapped[str] = mapped_column(
        ForeignKey("drivers.driver_id"), primary_key=True
    )
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    trips_completed: Mapped[int] = mapped_column(Integer)
    total_miles: Mapped[int] = mapped_column(Integer)
    total_revenue: Mapped[float] = mapped_column(Float)
    average_mpg: Mapped[float] = mapped_column(Float)
    total_fuel_gallons: Mapped[float] = mapped_column(Float)
    on_time_delivery_rate: Mapped[float] = mapped_column(Float)
    average_idle_hours: Mapped[float] = mapped_column(Float)


class TruckUtilizationMetric(Base):
    __tablename__ = "truck_utilization_metrics"

    truck_id: Mapped[str] = mapped_column(
        ForeignKey("trucks.truck_id"), primary_key=True
    )
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    trips_completed: Mapped[int] = mapped_column(Integer)
    total_miles: Mapped[int] = mapped_column(Integer)
    total_revenue: Mapped[float] = mapped_column(Float)
    average_mpg: Mapped[float] = mapped_column(Float)
    maintenance_events: Mapped[int] = mapped_column(Integer)
    maintenance_cost: Mapped[float] = mapped_column(Float)
    downtime_hours: Mapped[float] = mapped_column(Float)
    utilization_rate: Mapped[float] = mapped_column(Float)
```

**Step 2: Run tests to verify they pass**

Run: `python -m pytest data/logistics/tests/test_models.py -v`
Expected: All 36 tests PASS (14 column tests + 14 PK tests + 8 FK tests)

**Step 3: Commit**

```bash
git add data/logistics/models.py
git commit -m "feat(logistics): add 14 SQLAlchemy models with typed columns and FKs"
```

---

### Task 4: Write loader tests (red)

**Files:**
- Create: `data/logistics/tests/test_load_csv.py`

**Step 1: Write the failing tests**

Tests cover: type coercion for each data type, coerce_row for a model, load_all with mini CSV files, and FK-aware load ordering.

```python
import tempfile
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from data.logistics.models import (
    Base, Driver, Truck, Customer, Facility, Route, Load, Trip, FuelPurchase,
    DeliveryEvent, DriverMonthlyMetric,
)
from data.logistics.load_csv import coerce_value, coerce_row, load_all, TABLE_LOAD_ORDER


def _make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


# ---------- coerce_value tests ----------


class TestCoerceValue:
    def test_empty_string_returns_none(self):
        from sqlalchemy import Integer
        assert coerce_value(Integer(), "") is None

    def test_string_passthrough(self):
        from sqlalchemy import String
        assert coerce_value(String(), "hello") == "hello"

    def test_integer(self):
        from sqlalchemy import Integer
        assert coerce_value(Integer(), "42") == 42

    def test_float(self):
        from sqlalchemy import Float
        assert coerce_value(Float(), "3.14") == pytest.approx(3.14)

    def test_date(self):
        from sqlalchemy import Date
        assert coerce_value(Date(), "2022-01-15") == date(2022, 1, 15)

    def test_datetime_no_microseconds(self):
        from sqlalchemy import DateTime
        result = coerce_value(DateTime(), "2023-10-22 05:00:00")
        assert result == datetime(2023, 10, 22, 5, 0, 0)

    def test_datetime_with_microseconds(self):
        from sqlalchemy import DateTime
        result = coerce_value(DateTime(), "2022-01-01 20:58:55.918185")
        assert result == datetime(2022, 1, 1, 20, 58, 55, 918185)

    def test_boolean_true(self):
        from sqlalchemy import Boolean
        assert coerce_value(Boolean(), "True") is True

    def test_boolean_false(self):
        from sqlalchemy import Boolean
        assert coerce_value(Boolean(), "False") is False


# ---------- coerce_row test ----------


def test_coerce_row_driver():
    row = {
        "driver_id": "DRV00001",
        "first_name": "Jennifer",
        "last_name": "Hernandez",
        "hire_date": "2014-10-31",
        "termination_date": "",
        "license_number": "DL673510887",
        "license_state": "WA",
        "date_of_birth": "1973-11-07",
        "home_terminal": "Denver",
        "employment_status": "Active",
        "cdl_class": "A",
        "years_experience": "3",
    }
    result = coerce_row(Driver, row)
    assert result["driver_id"] == "DRV00001"
    assert result["hire_date"] == date(2014, 10, 31)
    assert result["termination_date"] is None
    assert result["years_experience"] == 3


# ---------- load_all test ----------


def test_load_all_inserts_rows():
    """Load mini CSVs and verify row counts."""
    engine = _make_engine()

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_dir = Path(tmpdir)

        # Write minimal CSVs for the full dependency chain
        _write(csv_dir / "drivers.csv", [
            "driver_id,first_name,last_name,hire_date,termination_date,license_number,license_state,date_of_birth,home_terminal,employment_status,cdl_class,years_experience",
            "DRV001,Ana,Smith,2020-01-01,,DL123,TX,1990-01-01,Dallas,Active,A,5",
        ])
        _write(csv_dir / "trucks.csv", [
            "truck_id,unit_number,make,model_year,vin,acquisition_date,acquisition_mileage,fuel_type,tank_capacity_gallons,status,home_terminal",
            "TRK001,1001,Peterbilt,2020,VIN001,2020-06-01,10000,Diesel,200,Active,Dallas",
        ])
        _write(csv_dir / "trailers.csv", [
            "trailer_id,trailer_number,trailer_type,length_feet,model_year,vin,acquisition_date,status,current_location",
            "TRL001,5001,Dry Van,53,2020,VIN002,2020-06-01,Active,Dallas",
        ])
        _write(csv_dir / "customers.csv", [
            "customer_id,customer_name,customer_type,credit_terms_days,primary_freight_type,account_status,contract_start_date,annual_revenue_potential",
            "CUST001,Acme Inc,Contract,30,General,Active,2021-01-01,500000",
        ])
        _write(csv_dir / "facilities.csv", [
            "facility_id,facility_name,facility_type,city,state,latitude,longitude,dock_doors,operating_hours",
            "FAC001,Dallas Hub,Cross-Dock,Dallas,TX,32.78,-96.80,20,24/7",
        ])
        _write(csv_dir / "routes.csv", [
            "route_id,origin_city,origin_state,destination_city,destination_state,typical_distance_miles,base_rate_per_mile,fuel_surcharge_rate,typical_transit_days",
            "RTE001,Dallas,TX,Houston,TX,240,1.50,0.15,1",
        ])
        _write(csv_dir / "loads.csv", [
            "load_id,customer_id,route_id,load_date,load_type,weight_lbs,pieces,revenue,fuel_surcharge,accessorial_charges,load_status,booking_type",
            "LOAD001,CUST001,RTE001,2022-01-01,Dry Van,20000,10,1500.00,200.00,50,Completed,Spot",
        ])
        _write(csv_dir / "trips.csv", [
            "trip_id,load_id,driver_id,truck_id,trailer_id,dispatch_date,actual_distance_miles,actual_duration_hours,fuel_gallons_used,average_mpg,idle_time_hours,trip_status",
            "TRIP001,LOAD001,DRV001,TRK001,TRL001,2022-01-01,245,4.5,35.0,7.0,1.2,Completed",
        ])
        _write(csv_dir / "fuel_purchases.csv", [
            "fuel_purchase_id,trip_id,truck_id,driver_id,purchase_date,location_city,location_state,gallons,price_per_gallon,total_cost,fuel_card_number",
            "FUEL001,TRIP001,TRK001,DRV001,2022-01-01 08:00:00,Dallas,TX,35.0,3.50,122.50,FC001",
        ])
        _write(csv_dir / "maintenance_records.csv", [
            "maintenance_id,truck_id,maintenance_date,maintenance_type,odometer_reading,labor_hours,labor_cost,parts_cost,total_cost,facility_location,downtime_hours,service_description",
            "MAINT001,TRK001,2022-01-15,Inspection,50000,2.0,200.00,50.00,250.00,Dallas,4.0,Routine Inspection",
        ])
        _write(csv_dir / "delivery_events.csv", [
            "event_id,load_id,trip_id,event_type,facility_id,scheduled_datetime,actual_datetime,detention_minutes,on_time_flag,location_city,location_state",
            "EVT001,LOAD001,TRIP001,Pickup,FAC001,2022-01-01 08:00:00,2022-01-01 08:15:00,0,True,Dallas,TX",
        ])
        _write(csv_dir / "safety_incidents.csv", [
            "incident_id,trip_id,truck_id,driver_id,incident_date,incident_type,location_city,location_state,at_fault_flag,injury_flag,vehicle_damage_cost,cargo_damage_cost,claim_amount,preventable_flag,description",
            "INC001,TRIP001,TRK001,DRV001,2022-01-01 14:00:00,Moving Violation,Dallas,TX,True,False,500.00,0.00,500.00,True,Minor incident",
        ])
        _write(csv_dir / "driver_monthly_metrics.csv", [
            "driver_id,month,trips_completed,total_miles,total_revenue,average_mpg,total_fuel_gallons,on_time_delivery_rate,average_idle_hours",
            "DRV001,2022-01-01,20,30000,60000.00,6.5,4600.0,0.85,5.0",
        ])
        _write(csv_dir / "truck_utilization_metrics.csv", [
            "truck_id,month,trips_completed,total_miles,total_revenue,average_mpg,maintenance_events,maintenance_cost,downtime_hours,utilization_rate",
            "TRK001,2022-01-01,20,30000,60000.00,6.5,1,250.00,4.0,0.85",
        ])

        counts = load_all(engine, csv_dir)

    assert counts["drivers"] == 1
    assert counts["loads"] == 1
    assert counts["trips"] == 1
    assert counts["fuel_purchases"] == 1
    assert counts["delivery_events"] == 1
    assert sum(counts.values()) == 14  # 1 row per table


def test_load_all_field_types():
    """Verify typed fields are properly coerced after loading."""
    engine = _make_engine()

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_dir = Path(tmpdir)
        _write_full_mini_set(csv_dir)
        load_all(engine, csv_dir)

    with Session(engine) as session:
        driver = session.get(Driver, "DRV001")
        assert driver.hire_date == date(2020, 1, 1)
        assert driver.termination_date is None
        assert driver.years_experience == 3

        facility = session.get(Facility, "FAC001")
        assert facility.latitude == pytest.approx(32.78)

        event = session.scalar(select(DeliveryEvent))
        assert event.on_time_flag is True
        assert event.scheduled_datetime == datetime(2022, 1, 1, 8, 0, 0)


def test_load_order_respects_fk_deps():
    """Verify TABLE_LOAD_ORDER loads parents before children."""
    table_names = [model.__tablename__ for model, _ in TABLE_LOAD_ORDER]

    # Dimensions must come before loads
    assert table_names.index("customers") < table_names.index("loads")
    assert table_names.index("routes") < table_names.index("loads")

    # Loads must come before trips
    assert table_names.index("loads") < table_names.index("trips")

    # Trips must come before fuel_purchases, delivery_events, safety_incidents
    assert table_names.index("trips") < table_names.index("fuel_purchases")
    assert table_names.index("trips") < table_names.index("delivery_events")
    assert table_names.index("trips") < table_names.index("safety_incidents")

    # Drivers/trucks must come before metrics
    assert table_names.index("drivers") < table_names.index("driver_monthly_metrics")
    assert table_names.index("trucks") < table_names.index("truck_utilization_metrics")


# ---------- helpers ----------


def _write(path: Path, lines: list[str]):
    path.write_text("\n".join(lines) + "\n")


def _write_full_mini_set(csv_dir: Path):
    """Write a complete set of 1-row mini CSVs for all 14 tables."""
    _write(csv_dir / "drivers.csv", [
        "driver_id,first_name,last_name,hire_date,termination_date,license_number,license_state,date_of_birth,home_terminal,employment_status,cdl_class,years_experience",
        "DRV001,Ana,Smith,2020-01-01,,DL123,TX,1990-01-01,Dallas,Active,A,3",
    ])
    _write(csv_dir / "trucks.csv", [
        "truck_id,unit_number,make,model_year,vin,acquisition_date,acquisition_mileage,fuel_type,tank_capacity_gallons,status,home_terminal",
        "TRK001,1001,Peterbilt,2020,VIN001,2020-06-01,10000,Diesel,200,Active,Dallas",
    ])
    _write(csv_dir / "trailers.csv", [
        "trailer_id,trailer_number,trailer_type,length_feet,model_year,vin,acquisition_date,status,current_location",
        "TRL001,5001,Dry Van,53,2020,VIN002,2020-06-01,Active,Dallas",
    ])
    _write(csv_dir / "customers.csv", [
        "customer_id,customer_name,customer_type,credit_terms_days,primary_freight_type,account_status,contract_start_date,annual_revenue_potential",
        "CUST001,Acme Inc,Contract,30,General,Active,2021-01-01,500000",
    ])
    _write(csv_dir / "facilities.csv", [
        "facility_id,facility_name,facility_type,city,state,latitude,longitude,dock_doors,operating_hours",
        "FAC001,Dallas Hub,Cross-Dock,Dallas,TX,32.78,-96.80,20,24/7",
    ])
    _write(csv_dir / "routes.csv", [
        "route_id,origin_city,origin_state,destination_city,destination_state,typical_distance_miles,base_rate_per_mile,fuel_surcharge_rate,typical_transit_days",
        "RTE001,Dallas,TX,Houston,TX,240,1.50,0.15,1",
    ])
    _write(csv_dir / "loads.csv", [
        "load_id,customer_id,route_id,load_date,load_type,weight_lbs,pieces,revenue,fuel_surcharge,accessorial_charges,load_status,booking_type",
        "LOAD001,CUST001,RTE001,2022-01-01,Dry Van,20000,10,1500.00,200.00,50,Completed,Spot",
    ])
    _write(csv_dir / "trips.csv", [
        "trip_id,load_id,driver_id,truck_id,trailer_id,dispatch_date,actual_distance_miles,actual_duration_hours,fuel_gallons_used,average_mpg,idle_time_hours,trip_status",
        "TRIP001,LOAD001,DRV001,TRK001,TRL001,2022-01-01,245,4.5,35.0,7.0,1.2,Completed",
    ])
    _write(csv_dir / "fuel_purchases.csv", [
        "fuel_purchase_id,trip_id,truck_id,driver_id,purchase_date,location_city,location_state,gallons,price_per_gallon,total_cost,fuel_card_number",
        "FUEL001,TRIP001,TRK001,DRV001,2022-01-01 08:00:00,Dallas,TX,35.0,3.50,122.50,FC001",
    ])
    _write(csv_dir / "maintenance_records.csv", [
        "maintenance_id,truck_id,maintenance_date,maintenance_type,odometer_reading,labor_hours,labor_cost,parts_cost,total_cost,facility_location,downtime_hours,service_description",
        "MAINT001,TRK001,2022-01-15,Inspection,50000,2.0,200.00,50.00,250.00,Dallas,4.0,Routine Inspection",
    ])
    _write(csv_dir / "delivery_events.csv", [
        "event_id,load_id,trip_id,event_type,facility_id,scheduled_datetime,actual_datetime,detention_minutes,on_time_flag,location_city,location_state",
        "EVT001,LOAD001,TRIP001,Pickup,FAC001,2022-01-01 08:00:00,2022-01-01 08:15:00,0,True,Dallas,TX",
    ])
    _write(csv_dir / "safety_incidents.csv", [
        "incident_id,trip_id,truck_id,driver_id,incident_date,incident_type,location_city,location_state,at_fault_flag,injury_flag,vehicle_damage_cost,cargo_damage_cost,claim_amount,preventable_flag,description",
        "INC001,TRIP001,TRK001,DRV001,2022-01-01 14:00:00,Moving Violation,Dallas,TX,True,False,500.00,0.00,500.00,True,Minor incident",
    ])
    _write(csv_dir / "driver_monthly_metrics.csv", [
        "driver_id,month,trips_completed,total_miles,total_revenue,average_mpg,total_fuel_gallons,on_time_delivery_rate,average_idle_hours",
        "DRV001,2022-01-01,20,30000,60000.00,6.5,4600.0,0.85,5.0",
    ])
    _write(csv_dir / "truck_utilization_metrics.csv", [
        "truck_id,month,trips_completed,total_miles,total_revenue,average_mpg,maintenance_events,maintenance_cost,downtime_hours,utilization_rate",
        "TRK001,2022-01-01,20,30000,60000.00,6.5,1,250.00,4.0,0.85",
    ])
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest data/logistics/tests/test_load_csv.py -v`
Expected: FAIL — `ImportError: cannot import name 'coerce_value' from 'data.logistics.load_csv'`

**Step 3: Commit failing tests**

```bash
git add data/logistics/tests/test_load_csv.py
git commit -m "test(logistics): add loader tests (red)"
```

---

### Task 5: Implement the loader

**Files:**
- Create: `data/logistics/load_csv.py`

**Step 1: Write the loader implementation**

```python
import csv
import os
from datetime import date, datetime
from pathlib import Path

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

DEFAULT_DATABASE_URL = (
    "postgresql+psycopg://postgres:MyDbPassword@localhost:5433/logistics_demo"
)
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
```

**Step 2: Run all tests**

Run: `python -m pytest data/logistics/tests/ -v`
Expected: All tests PASS

**Step 3: Commit**

```bash
git add data/logistics/load_csv.py
git commit -m "feat(logistics): add bulk CSV loader with type coercion and FK ordering"
```

---

### Task 6: Integration test with Docker

**Step 1: Start the Postgres container**

```bash
docker compose -f data/logistics/docker-compose.yml up -d
```

Wait a few seconds for Postgres to start.

**Step 2: Load the real data**

```bash
python -m data.logistics.load_csv
```

Expected output (approximate):
```
  drivers: 150 rows
  trucks: 120 rows
  trailers: 180 rows
  customers: 200 rows
  facilities: 50 rows
  routes: 57 rows
  loads: 57,096 rows
  trips: 57,096 rows
  fuel_purchases: 131,120 rows
  maintenance_records: 6,533 rows
  delivery_events: 114,192 rows
  safety_incidents: 114 rows
  driver_monthly_metrics: 4,914 rows
  truck_utilization_metrics: 4,213 rows

Loaded 375,835 total rows across 14 tables.
```

**Step 3: Verify with psql**

```bash
docker exec -it $(docker compose -f data/logistics/docker-compose.yml ps -q postgres) psql -U postgres -d logistics_demo -c "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;"
```

Expected: 14 tables listed.

**Step 4: Commit all remaining files**

```bash
git add -A data/logistics/
git commit -m "feat(logistics): complete data provisioning setup"
```

---

### Task 7: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

**Step 1: Add logistics section to CLAUDE.md**

Add a new section after the existing PII database setup section:

```markdown
## Logistics Database Setup (`data/logistics/`)

- `data/logistics/docker-compose.yml` — Postgres 16 container on port 5433 (postgres/MyDbPassword/logistics_demo)
- `data/logistics/models.py` — 14 SQLAlchemy models with typed columns (Integer, Float, Date, DateTime, Boolean) and FK constraints
- `data/logistics/load_csv.py` — Bulk CSV loader with FK-aware table ordering, type coercion, batched inserts
- `data/logistics/csv-raw/` — 14 CSV files (~362K total rows of logistics operations data 2022-2024)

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
```

**Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: add logistics database setup to CLAUDE.md"
```
