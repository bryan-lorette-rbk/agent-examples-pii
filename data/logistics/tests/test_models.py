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
