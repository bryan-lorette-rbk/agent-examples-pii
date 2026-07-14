import tempfile
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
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
        _write_full_mini_set(csv_dir)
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
