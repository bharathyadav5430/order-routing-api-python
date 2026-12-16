
import math
import pandas as pd
from pathlib import Path
from threading import Lock


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DEPOT_COORDINATES = {
    "DEL": (28.6139, 77.2090),
    "BOM": (19.0760, 72.8777),
    "BLR": (12.9716, 77.5946),
    "HYD": (17.3850, 78.4867)
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# --------------------------------------------------
# 2. ASSIGNMENT TRACKING
# --------------------------------------------------

assigned_drivers = set()
assigned_trucks = set()
assignments = {}

assignment_lock = Lock()


# --------------------------------------------------
# 3. HELPER FUNCTIONS
# --------------------------------------------------

def to_bool(value):
    """Convert CSV values into boolean values."""

    if isinstance(value, bool):
        return value

    if pd.isna(value):
        return False

    return str(value).strip().lower() in (
        "true", "1", "yes", "y"
    )


def to_number(value):
    """Safely convert a value into a number."""

    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


# --------------------------------------------------
# 4. LOAD CSV DATA
# --------------------------------------------------

def load_data():

    drivers = pd.read_csv(DATA_DIR / "drivers.csv")
    trucks = pd.read_csv(DATA_DIR / "trucks.csv")
    orders = pd.read_csv(DATA_DIR / "orders.csv")

    return drivers, trucks, orders


# --------------------------------------------------
# 5. DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate straight-line distance using
    the Haversine formula.
    """

    earth_radius = 6371

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c


# --------------------------------------------------
# 6. TRIP DETAILS
# --------------------------------------------------

def calculate_trip_details(
    depot,
    pickup_lat,
    pickup_lon,
    drop_lat,
    drop_lon
):

    if depot not in DEPOT_COORDINATES:
        raise ValueError(f"Unknown depot: {depot}")

    depot_lat, depot_lon = DEPOT_COORDINATES[depot]

    depot_to_pickup = calculate_distance(
        depot_lat,
        depot_lon,
        pickup_lat,
        pickup_lon
    )

    pickup_to_drop = calculate_distance(
        pickup_lat,
        pickup_lon,
        drop_lat,
        drop_lon
    )

    total_distance = (
        depot_to_pickup + pickup_to_drop
    )

    estimated_hours = (
        total_distance / 40
    ) + 0.5

    return {
        "depot_to_pickup_km": round(
            depot_to_pickup, 2
        ),
        "pickup_to_drop_km": round(
            pickup_to_drop, 2
        ),
        "total_distance_km": round(
            total_distance, 2
        ),
        "estimated_hours": round(
            estimated_hours, 2
        )
    }


# --------------------------------------------------
# 7. AVAILABILITY CHECK
# --------------------------------------------------

def check_availability(driver, truck):

    if not to_bool(driver["on_duty"]):
        return False, "Driver is not on duty"

    if str(truck["status"]).strip().lower() != "available":
        return False, "Truck is not available"

    return True, "Driver and truck are available"


# --------------------------------------------------
# 8. CAPACITY CHECK
# --------------------------------------------------

def check_capacity(truck, order):

    if to_number(truck["capacity_kg"]) < to_number(order["weight_kg"]):
        return False, "Truck weight capacity is insufficient"

    if to_number(truck["capacity_m3"]) < to_number(order["volume_m3"]):
        return False, "Truck volume capacity is insufficient"

    return True, "Truck capacity is sufficient"


# --------------------------------------------------
# 9. REFRIGERATION CHECK
# --------------------------------------------------

def check_refrigeration(truck, order):

    if (
        to_bool(order["temp_controlled"])
        and not to_bool(truck["refrigerated"])
    ):
        return False, "Refrigerated truck is required"

    return True, "Refrigeration requirement satisfied"


# --------------------------------------------------
# 10. HAZMAT CHECK
# --------------------------------------------------

def check_hazmat(driver, truck, order):

    if to_bool(order["hazmat"]):

        if not to_bool(truck["hazmat_approved"]):
            return False, "Truck is not hazmat approved"

        if not to_bool(driver["hazmat_certified"]):
            return False, "Driver is not hazmat certified"

    return True, "Hazmat requirement satisfied"


# --------------------------------------------------
# 11. DRIVER LICENCE CHECK
# --------------------------------------------------

def check_licence(driver, truck):

    if to_number(truck["gvw_kg"]) > 7500:

        if str(driver["licence_class"]).strip().upper() != "HMV":
            return False, "HMV licence is required"

    return True, "Driver licence requirement satisfied"


# --------------------------------------------------
# 12. DEPOT CHECK
# --------------------------------------------------

def check_depot(driver, truck):

    driver_depot = str(driver["depot"]).strip().upper()
    truck_depot = str(truck["depot"]).strip().upper()

    if driver_depot != truck_depot:
        return False, "Driver and truck are at different depots"

    if driver_depot not in DEPOT_COORDINATES:
        return False, "Unknown depot location"

    return True, "Driver and truck are at the same depot"


# --------------------------------------------------
# 13. PICKUP DISTANCE CHECK
# --------------------------------------------------

def check_pickup_distance(depot, order):

    if depot not in DEPOT_COORDINATES:
        return False, "Unknown depot location"

    depot_lat, depot_lon = DEPOT_COORDINATES[depot]

    distance = calculate_distance(
        depot_lat,
        depot_lon,
        order["pickup_lat"],
        order["pickup_lon"]
    )

    if distance > 100:
        return False, (
            f"Pickup is {distance:.2f} km from depot; "
            "maximum allowed is 100 km"
        )

    return True, "Pickup is within 100 km of depot"


# --------------------------------------------------
# 14. DRIVING HOURS CHECK
# --------------------------------------------------

def check_driving_hours(driver, estimated_hours):

    current_hours = to_number(
        driver["hours_driven_today"]
    )

    total_hours = current_hours + estimated_hours

    if total_hours > 9:
        return False, (
            f"Driving hours would exceed 9 hours "
            f"({total_hours:.2f} hours)"
        )

    return True, "Driving hours are within the limit"


# --------------------------------------------------
# 15. VALIDATE DRIVER AND TRUCK
# --------------------------------------------------

def validate_pair(driver, truck, order):

    failures = []

    # Check location data
    try:
        coordinates = [
            order["pickup_lat"],
            order["pickup_lon"],
            order["drop_lat"],
            order["drop_lon"]
        ]

        if any(not math.isfinite(float(x)) for x in coordinates):
            raise ValueError("Invalid coordinates")

        if not (
            -90 <= float(order["pickup_lat"]) <= 90
            and -180 <= float(order["pickup_lon"]) <= 180
            and -90 <= float(order["drop_lat"]) <= 90
            and -180 <= float(order["drop_lon"]) <= 180
        ):
            raise ValueError("Coordinates out of range")

        depot = str(driver["depot"]).strip().upper()

        trip = calculate_trip_details(
            depot,
            order["pickup_lat"],
            order["pickup_lon"],
            order["drop_lat"],
            order["drop_lon"]
        )

    except (ValueError, TypeError, KeyError):
        return {
            "valid": False,
            "failures": ["Invalid order or depot location"],
            "trip": None
        }

    # Run all hard-rule checks
    checks = [
        check_availability(driver, truck),
        check_capacity(truck, order),
        check_refrigeration(truck, order),
        check_hazmat(driver, truck, order),
        check_licence(driver, truck),
        check_depot(driver, truck),
        check_pickup_distance(depot, order),
        check_driving_hours(
            driver,
            trip["estimated_hours"]
        )
    ]

    for valid, message in checks:
        if not valid:
            failures.append(message)

    return {
        "valid": len(failures) == 0,
        "failures": failures,
        "trip": trip
    }


# --------------------------------------------------
# 16. SCORING FUNCTION
# --------------------------------------------------

def calculate_score(driver, truck, order):

    score = 0

    # Prefer higher-rated drivers
    score += to_number(driver["rating"]) * 10

    # Prefer trucks with suitable weight utilization
    capacity = to_number(truck["capacity_kg"])

    if capacity > 0:
        utilization = (
            to_number(order["weight_kg"]) / capacity
        )
        score += utilization * 20

    # Avoid unnecessary hazmat-certified driver allocation
    if (
        not to_bool(order["hazmat"])
        and to_bool(driver["hazmat_certified"])
    ):
        score -= 5

    return round(float(score), 2)


# --------------------------------------------------
# 17. FIND BEST DRIVER AND TRUCK
# --------------------------------------------------

def find_best_pair(order, drivers, trucks):

    candidates = []
    rejected_reasons = []

    for _, driver in drivers.iterrows():

        if driver["driver_id"] in assigned_drivers:
            continue

        for _, truck in trucks.iterrows():

            if truck["truck_id"] in assigned_trucks:
                continue

            result = validate_pair(
                driver,
                truck,
                order
            )

            if result["valid"]:

                score = calculate_score(
                    driver,
                    truck,
                    order
                )

                candidates.append({
                    "driver": str(driver["name"]),
                    "driver_id": str(driver["driver_id"]),
                    "truck_id": str(truck["truck_id"]),
                    "score": score,
                    "trip": result["trip"]
                })

            else:
                rejected_reasons.extend(
                    result["failures"]
                )

    if not candidates:
        return {
            "success": False,
            "message": "No suitable driver and truck found",
            "reasons": sorted(set(rejected_reasons))
        }

    best_candidate = max(
        candidates,
        key=lambda candidate: candidate["score"]
    )

    return {
        "success": True,
        "driver": best_candidate["driver"],
        "driver_id": best_candidate["driver_id"],
        "truck_id": best_candidate["truck_id"],
        "score": best_candidate["score"],
        "trip": best_candidate["trip"],
        "reason": (
            "Selected based on driver rating "
            "and truck capacity suitability"
        )
    }


# --------------------------------------------------
# 18. ROUTE ONE ORDER AND RESERVE RESOURCES
# --------------------------------------------------

def route_order(order, drivers, trucks):

    order_id = str(order["order_id"])

    with assignment_lock:

        # Idempotency: return existing assignment
        if order_id in assignments:

            existing = assignments[order_id]

            if existing["status"] == "open":
                response = existing["response"].copy()
                response["already_assigned"] = True
                return response

            return {
                "success": False,
                "message": (
                    f"Order {order_id} already has status "
                    f"{existing['status']}. Cancel or review it "
                    "before routing again."
                )
            }

        # Find best available pair
        result = find_best_pair(
            order,
            drivers,
            trucks
        )

        if not result["success"]:
            return result

        driver_id = result["driver_id"]
        truck_id = result["truck_id"]

        # Reserve the selected resources
        assigned_drivers.add(driver_id)
        assigned_trucks.add(truck_id)

        response = {
            "success": True,
            "order_id": order_id,
            "driver": result["driver"],
            "driver_id": driver_id,
            "truck_id": truck_id,
            "score": result["score"],
            "distance_km": result["trip"]["total_distance_km"],
            "estimated_hours": result["trip"]["estimated_hours"],
            "trip": result["trip"],
            "reason": result["reason"],
            "already_assigned": False
        }

        # Store assignment details
        assignments[order_id] = {
            "order_id": order_id,
            "driver_id": driver_id,
            "truck_id": truck_id,
            "estimated_hours": result["trip"]["estimated_hours"],
            "trip": result["trip"],
            "status": "open",
            "response": response
        }

        return response


# --------------------------------------------------
# 19. CANCEL AN ASSIGNMENT
# --------------------------------------------------

def cancel_assignment(order_id):

    order_id = str(order_id)

    with assignment_lock:

        if order_id not in assignments:
            return {
                "success": False,
                "message": "Assignment not found"
            }

        assignment = assignments[order_id]

        if assignment["status"] != "open":
            return {
                "success": False,
                "message": (
                    "Only open assignments can be cancelled"
                )
            }

        # Free driver and truck
        assigned_drivers.discard(
            assignment["driver_id"]
        )

        assigned_trucks.discard(
            assignment["truck_id"]
        )

        assignment["status"] = "cancelled"

        return {
            "success": True,
            "message": f"Order {order_id} cancelled",
            "order_id": order_id,
            "driver_id": assignment["driver_id"],
            "truck_id": assignment["truck_id"]
        }


# --------------------------------------------------
# 20. COMPLETE AN ASSIGNMENT
# --------------------------------------------------

def complete_assignment(order_id, drivers):

    order_id = str(order_id)

    with assignment_lock:

        if order_id not in assignments:
            return {
                "success": False,
                "message": "Assignment not found"
            }

        assignment = assignments[order_id]

        if assignment["status"] != "open":
            return {
                "success": False,
                "message": (
                    "Only open assignments can be completed"
                )
            }

        driver_id = assignment["driver_id"]

        # Find the assigned driver
        driver_rows = drivers.index[
            drivers["driver_id"].astype(str) == driver_id
        ].tolist()

        if not driver_rows:
            return {
                "success": False,
                "message": "Assigned driver not found"
            }

        driver_index = driver_rows[0]

        # Add trip hours to driver's daily hours
        current_hours = to_number(
            drivers.at[driver_index, "hours_driven_today"]
        )

        trip_hours = assignment["estimated_hours"]

        drivers.at[
            driver_index,
            "hours_driven_today"
        ] = current_hours + trip_hours

        # Free driver and truck
        assigned_drivers.discard(driver_id)
        assigned_trucks.discard(assignment["truck_id"])

        assignment["status"] = "completed"

        return {
            "success": True,
            "message": f"Order {order_id} completed",
            "order_id": order_id,
            "driver_id": driver_id,
            "truck_id": assignment["truck_id"],
            "trip_hours_added": trip_hours,
            "new_daily_driving_hours": round(
                current_hours + trip_hours, 2
            )
        }


# --------------------------------------------------
# 21. GET ASSIGNMENT DETAILS
# --------------------------------------------------

def get_assignment(order_id):

    order_id = str(order_id)

    if order_id not in assignments:
        return None

    return assignments[order_id]


# --------------------------------------------------
# 22. GET ALL ASSIGNMENTS
# --------------------------------------------------

def get_all_assignments():

    return list(assignments.values())
