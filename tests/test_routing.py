
from app import routing


def test_invalid_weight_capacity():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].copy()
    order["weight_kg"] = 999999

    result = routing.validate_pair(
        drivers.iloc[0], trucks.iloc[0], order
    )
    assert result["valid"] is False


def test_invalid_volume_capacity():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].copy()
    order["volume_m3"] = 999999

    result = routing.validate_pair(
        drivers.iloc[0], trucks.iloc[0], order
    )
    assert result["valid"] is False


def test_invalid_coordinates():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].copy()
    order["pickup_lat"] = 999

    result = routing.validate_pair(
        drivers.iloc[0], trucks.iloc[0], order
    )

    assert result["valid"] is False
    assert "Invalid order or depot location" in result["failures"]


def test_invalid_driving_hours():
    drivers, trucks, orders = routing.load_data()
    driver = drivers.iloc[0].copy()
    driver["hours_driven_today"] = 9

    result = routing.validate_pair(
        driver, trucks.iloc[0], orders.iloc[0].copy()
    )

    assert result["valid"] is False


def test_find_best_pair_returns_valid_assignment():
    drivers, trucks, orders = routing.load_data()
    result = routing.find_best_pair(
        orders.iloc[0], drivers, trucks
    )

    assert result["success"] is True
    assert result["driver_id"]
    assert result["truck_id"]
    assert result["score"] > 0


def test_same_order_is_not_assigned_twice():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].to_dict()

    routing.assignments.clear()
    routing.assigned_drivers.clear()
    routing.assigned_trucks.clear()

    first_result = routing.route_order(order, drivers, trucks)
    second_result = routing.route_order(order, drivers, trucks)

    assert first_result["success"] is True
    assert second_result["success"] is True
    assert second_result["already_assigned"] is True


def test_cancel_assignment_releases_resources():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].to_dict()

    routing.assignments.clear()
    routing.assigned_drivers.clear()
    routing.assigned_trucks.clear()

    result = routing.route_order(order, drivers, trucks)
    assert result["success"] is True

    driver_id = result["driver_id"]
    truck_id = result["truck_id"]

    cancel_result = routing.cancel_assignment(order["order_id"])

    assert cancel_result["success"] is True
    assert driver_id not in routing.assigned_drivers
    assert truck_id not in routing.assigned_trucks


def test_complete_assignment_updates_driver_hours():
    drivers, trucks, orders = routing.load_data()
    order = orders.iloc[0].to_dict()

    routing.assignments.clear()
    routing.assigned_drivers.clear()
    routing.assigned_trucks.clear()

    result = routing.route_order(order, drivers, trucks)
    assert result["success"] is True

    driver_id = result["driver_id"]
    truck_id = result["truck_id"]

    old_hours = float(
        drivers.loc[
            drivers["driver_id"] == driver_id,
            "hours_driven_today"
        ].iloc[0]
    )

    trip_hours = result["trip"]["estimated_hours"]

    complete_result = routing.complete_assignment(
        order["order_id"], drivers
    )

    assert complete_result["success"] is True

    new_hours = float(
        drivers.loc[
            drivers["driver_id"] == driver_id,
            "hours_driven_today"
        ].iloc[0]
    )

    assert abs(new_hours - (old_hours + trip_hours)) < 0.000001
    assert driver_id not in routing.assigned_drivers
    assert truck_id not in routing.assigned_trucks
