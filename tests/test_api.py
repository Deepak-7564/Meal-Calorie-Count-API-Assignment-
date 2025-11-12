import os
# Basic happy-path tests to make sure the flow works end to end.
os.environ.setdefault("USE_FAKE_USDA", "1")
os.environ.setdefault("JWT_SECRET", "test-secret")

from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_register_and_login_and_get_calories():
    # Register
    r = client.post("/auth/register", json={
        "firstName": "John",
        "lastName": "Doe",
        "email": "john@example.com",
        "password": "Secure123!",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["email"] == "john@example.com"

    # Login
    r = client.post("/auth/login", json={
        "email": "john@example.com",
        "password": "Secure123!",
    })
    assert r.status_code == 200
    token = r.json()["accessToken"]
    assert token

    # Get calories
    r = client.post(
        "/get-calories",
        headers={"Authorization": f"Bearer {token}"},
        json={"dishName": "chicken biryani", "servings": 2},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["dishName"] == "chicken biryani"
    assert body["servings"] == 2
    assert body["totalCalories"] >= 1


def test_invalid_servings():
    r = client.post("/auth/register", json={
        "firstName": "Jane",
        "lastName": "Roe",
        "email": "jane@example.com",
        "password": "Secure123!",
    })
    assert r.status_code in (200, 409)

    r = client.post("/auth/login", json={
        "email": "jane@example.com",
        "password": "Secure123!",
    })
    assert r.status_code == 200
    token = r.json()["accessToken"]

    r = client.post(
        "/get-calories",
        headers={"Authorization": f"Bearer {token}"},
        json={"dishName": "chicken biryani", "servings": 0},
    )
    assert r.status_code == 422


