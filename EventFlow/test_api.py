"""Exercise the real ASGI app against a dedicated PostgreSQL database."""
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

load_dotenv()
if not os.environ.get("TEST_DATABASE_URL", "").endswith("/eventflow_test"):
    raise RuntimeError("Set TEST_DATABASE_URL to a dedicated eventflow_test database")
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
from main import app  # noqa: E402

EVENT = dict(title="Python Studio", description="Practice APIs", location="Lahore",
             event_date="2027-01-15", max_capacity=1)


@pytest.fixture
def client():
    """Run lifespan once per test."""
    with TestClient(app) as api:
        yield api


def employee(client):
    """Create a unique employee and issue their authorization header."""
    data = dict(email=f"{uuid4().hex}@example.com", password="demo-long-password")
    response = client.post("/auth/signup", json=dict(data, name="Tester"))
    assert response.status_code == 201
    assert "password_hash" not in response.json()
    result = client.post("/auth/login", json=data)
    assert result.status_code == 200
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def create(client, headers):
    """Schedule an isolated event."""
    result = client.post("/events", json=EVENT, headers=headers)
    assert result.status_code == 201
    return "/events/" + str(result.json()["id"])


def test_events(client):
    """Verify CRUD, permissions, filtering and pagination."""
    owner = employee(client)
    url = create(client, owner)
    assert client.get(url).json()["location"] == "Lahore"
    assert client.get("/events").status_code == 200
    assert client.put(url, json=EVENT).status_code == 401
    assert client.delete(url).status_code == 401
    assert client.delete(url, headers=employee(client)).status_code == 403
    title = "Studio " + uuid4().hex
    updated = dict(EVENT, title=title)
    assert client.put(url, headers=owner, json=updated).status_code == 200
    query = dict(title=title[2:].upper(), date=EVENT["event_date"], limit=1)
    assert client.get("/events", params=query).json()[0]["title"] == title
    for change in (dict(skip=1), dict(date="2027-01-16")):
        assert client.get("/events", params=query | change).json() == []
    response = client.delete(url, headers=owner)
    assert response.status_code == 204 and not response.content
    assert client.get(url).status_code == 404
    assert client.post(url + "/registrations", headers=owner,
                       json={"attending": True}).status_code == 404


def test_validation(client):
    """Invalid inputs and credentials must fail clearly."""
    assert client.post("/events", json=EVENT).status_code == 401
    assert client.get("/events?limit=101").status_code == 422
    assert client.post("/auth/login", json={
        "email": "missing@example.com", "password": "incorrect"
    }).status_code == 401
    h = employee(client)
    for data in [{}, dict(EVENT, title="  "), dict(EVENT, max_capacity=0),
                 dict(EVENT, event_date="2027-02-30")]:
        assert client.post("/events", headers=h, json=data).status_code == 422


def test_seats(client):
    """Distinguish duplicate and capacity failures and verify seat reuse."""
    a, b = employee(client), employee(client)
    url = create(client, a)
    path = url + "/registrations"
    data = {"attending": True}
    assert client.post(path, headers=a, json={"user_id": 2}).status_code == 422
    booking = client.post(path, headers=a, json=data)
    assert booking.status_code == 201
    assert client.get(path, headers=a).json() == [booking.json()]
    assert client.get(path + "?skip=1&limit=1", headers=a).json() == []
    for h, message in [(a, "already"), (b, "full")]:
        result = client.post(path, headers=h, json=data)
        assert result.status_code == 409 and message in result.json()["detail"]
    seat = "/registrations/" + str(booking.json()["id"])
    assert client.delete(seat, headers=b).status_code == 403
    assert client.delete(seat, headers=a).status_code == 204
    assert client.delete(seat, headers=a).status_code == 404
    assert client.post(path, headers=b, json=data).status_code == 201
    assert client.delete(url, headers=a).status_code == 204


def test_last_seat(client):
    """Race two employees against a single remaining seat."""
    a, b = employee(client), employee(client)
    url = create(client, a)

    def reserve(headers):
        """Submit one independent booking request."""
        return client.post(url + "/registrations", headers=headers,
                           json={"attending": True}).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(reserve, [a, b])) == [201, 409]
    assert client.delete(url, headers=a).status_code == 204
