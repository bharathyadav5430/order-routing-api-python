
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "UP"


def test_get_all_drivers():
    response = client.get("/drivers")

    assert response.status_code == 200
    assert response.json()["total"] == 30


def test_get_available_drivers():
    response = client.get("/drivers?available_only=true")

    assert response.status_code == 200
    assert response.json()["total"] == 28


def test_get_all_trucks():
    response = client.get("/trucks")

    assert response.status_code == 200
    assert response.json()["total"] == 32


def test_get_available_trucks():
    response = client.get("/trucks?available_only=true")

    assert response.status_code == 200
    assert response.json()["total"] == 30


def test_reject_zero_order_weight():
    response = client.post(
        "/orders/route",
        json={
            "order_id": "TEST001",
            "customer": "Test Customer",
            "pickup_lat": 19.0,
            "pickup_lon": 72.0,
            "drop_lat": 18.0,
            "drop_lon": 73.0,
            "weight_kg": 0,
            "volume_m3": 10,
            "temp_controlled": False,
            "hazmat": False,
            "priority": "standard"
        }
    )

    assert response.status_code == 422


def test_reject_invalid_priority():
    response = client.post(
        "/orders/route",
        json={
            "order_id": "TEST002",
            "customer": "Test Customer",
            "pickup_lat": 19.0,
            "pickup_lon": 72.0,
            "drop_lat": 18.0,
            "drop_lon": 73.0,
            "weight_kg": 1000,
            "volume_m3": 10,
            "temp_controlled": False,
            "hazmat": False,
            "priority": "urgent"
        }
    )

    assert response.status_code == 422


def test_reject_invalid_coordinates():
    response = client.post(
        "/orders/route",
        json={
            "order_id": "TEST003",
            "customer": "Test Customer",
            "pickup_lat": 999,
            "pickup_lon": 72.0,
            "drop_lat": 18.0,
            "drop_lon": 73.0,
            "weight_kg": 1000,
            "volume_m3": 10,
            "temp_controlled": False,
            "hazmat": False,
            "priority": "standard"
        }
    )

    assert response.status_code == 422


def test_reject_missing_required_field():
    response = client.post(
        "/orders/route",
        json={
            "order_id": "TEST004",
            "customer": "Test Customer",
            "pickup_lat": 19.0,
            "pickup_lon": 72.0,
            "drop_lat": 18.0,
            "drop_lon": 73.0,
            "weight_kg": 1000,
            "volume_m3": 10,
            "temp_controlled": False,
            "hazmat": False
        }
    )

    assert response.status_code == 422
