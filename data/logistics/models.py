from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# -- Dimension Tables ---------------------------------------------------------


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


# -- Transaction Tables -------------------------------------------------------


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
    driver_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("drivers.driver_id"), nullable=True
    )
    truck_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("trucks.truck_id"), nullable=True
    )
    trailer_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("trailers.trailer_id"), nullable=True
    )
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
    truck_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("trucks.truck_id"), nullable=True
    )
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
    truck_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("trucks.truck_id"), nullable=True
    )
    driver_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("drivers.driver_id"), nullable=True
    )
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


# -- Aggregated Metric Tables -------------------------------------------------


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
