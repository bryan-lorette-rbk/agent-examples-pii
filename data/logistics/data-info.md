Logistics Operations Database
Data Overview: This database tracks logistics operations from 2022-2024, encompassing drivers, equipment, shipments, and performance data.

Core Tables:

drivers.csv: Driver details (150 records).
trucks.csv: Fleet inventory (120 records).
trailers.csv: Trailer inventory (180 records).
customers.csv: Customer information (200 records).
facilities.csv: Location details (50 records).
routes.csv: Route definitions (57 records).
Transaction Tables:

loads.csv: Shipment bookings (57,096 records).
trips.csv: Shipment execution records (57,096 records).
fuel_purchases.csv: Fuel transactions (131,120 records).
maintenance_records.csv: Equipment maintenance (6,533 records).
delivery_events.csv: Pickup/delivery timestamps (114,192 records).
safety_incidents.csv: Safety records (114 records).
Aggregated Metrics:

driver_monthly_metrics.csv: Monthly driver performance (4,914 records).
truck_utilization_metrics.csv: Monthly equipment utilization (4,213 records).
Data Relationships:

Fact Tables: loads -> trips -> delivery_events
Cost Tables: fuel_purchases, maintenance_records, safety_incidents
Dimension Tables: drivers, trucks, trailers, customers, facilities, routes
Record Counts:

Total Records: 361,799
Date Range: 2022-2024
Database Size: ~85,000+ unique operational records
Column Descriptions:
drivers.csv: Driver details (unique ID, name, hire/termination dates, license info, home terminal, experience).

trucks.csv: Truck details (unique ID, unit number, make, model year, VIN, acquisition info, fuel/capacity, status, home terminal).

trailers.csv: Trailer details (unique ID, trailer number, type, length, model year, VIN, acquisition info, status, current location).

customers.csv: Customer details (unique ID, name, type, payment terms, primary freight, status, contract info, revenue potential).

facilities.csv: Facility details (unique ID, name, type, city, state, location coordinates, dock doors, operating hours).

routes.csv: Route details (unique ID, origin/destination cities, typical distance, base rate, fuel surcharge, transit days).

loads.csv: Shipment details (unique ID, customer, route, booking date, load type, weight, pieces, revenue, fuel surcharge, accessorial charges, status).

trips.csv: Trip execution details (unique ID, load, trip, dispatch/actual dates, driver/truck/trailer info, downtime).

fuel_purchases.csv: Fuel purchase details (unique ID, trip, truck, purchase date, location, gallons, price, total cost).

maintenance_records.csv: Maintenance record details (unique ID, trip, truck, maintenance date, type, odometer, labor/parts costs, downtime).

delivery_events.csv: Pickup/delivery event details (unique ID, load, trip, event type, facility info, scheduled/actual times, detention, at-fault, injury).

safety_incidents.csv: Safety incident details (unique ID, trip, truck, driver, incident date, type, location, at-fault, injury, costs, prevention, description).

driver_monthly_metrics.csv: Monthly driver performance metrics (driver ID, month, trips, miles, revenue, MPG, fuel, on-time rate, idle hours).

truck_utilization_metrics.csv: Monthly truck performance metrics (truck ID, month, trips, miles, revenue, MPG, maintenance events/costs, downtime, utilization rate).

Data Types Summary:

String: IDs, names, locations, status codes, descriptions
Integer: Counts, whole numbers (miles, pieces, ages)
Float: Money amounts, rates, percentages, measurements with decimals
Date: Calendar dates (YYYY-MM-DD)
DateTime: Timestamps with date and time
Boolean: True/False flags
NULL: Missing or not applicable values