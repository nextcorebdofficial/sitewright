from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import create_app

TODAY = date(2026, 12, 14)  # a Monday


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "test.db", admin_token="test-token", today=lambda: TODAY, order_limit=3))


def order(**changes):
    data = {"name": "Sam", "phone": "+1 555 010 0199", "pickup_date": str(TODAY + timedelta(days=1)),
            "slot": "08:00-10:00", "items": [{"id": "sourdough", "qty": 2}, {"id": "tart", "qty": 1}]}
    data.update(changes)
    return data


ADMIN = {"Authorization": "Bearer test-token"}


def test_menu_and_security_headers(client):
    res = client.get("/api/products")
    assert res.status_code == 200 and len(res.json()) == 6
    assert "default-src 'self'" in res.headers["content-security-policy"]


def test_total_comes_from_the_database(client):
    res = client.post("/api/orders", json=order())
    assert res.status_code == 201
    assert res.json()["total_cents"] == 2 * 750 + 550


@pytest.mark.parametrize("changes", [
    {"total_cents": 1},                                   # client-sent total
    {"items": [{"id": "tart", "qty": 1, "price_cents": 1}]},
    {"items": [{"id": "tart", "qty": 0}]},
    {"items": [{"id": "tart", "qty": -3}]},
    {"items": [{"id": "tart", "qty": "2"}]},
    {"items": [{"id": "cake", "qty": 1}]},
    {"items": [{"id": "tart", "qty": 1}, {"id": "tart", "qty": 1}]},
    {"items": []},
    {"pickup_date": str(TODAY)},                          # same day
    {"pickup_date": str(TODAY + timedelta(days=7))},      # Monday
    {"pickup_date": str(TODAY + timedelta(days=15))},
    {"slot": "22:00-23:00"},
    {"name": " "},
    {"phone": "call me"},
    {"phone": "------"},
])
def test_bad_orders_are_refused(client, changes):
    assert client.post("/api/orders", json=order(**changes)).status_code == 422


def test_honeypot_and_rate_limit(client):
    assert client.post("/api/orders", json=order(website="spam")).status_code == 400
    for _ in range(3):
        assert client.post("/api/orders", json=order()).status_code == 201
    assert client.post("/api/orders", json=order()).status_code == 429


def test_admin_needs_the_token(client):
    assert client.get("/api/admin/orders").status_code == 401
    assert client.get("/api/admin/orders", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_admin_is_off_without_a_token(tmp_path):
    off = TestClient(create_app(tmp_path / "off.db", admin_token=""))
    assert off.get("/api/admin/orders", headers={"Authorization": "Bearer "}).status_code == 503


def test_admin_sees_and_updates_orders(client):
    code = client.post("/api/orders", json=order(note="Slice it, please")).json()["code"]
    listed = client.get("/api/admin/orders", headers=ADMIN).json()
    assert listed[0]["code"] == code and {i["name"] for i in listed[0]["items"]} == {"Country sourdough", "Berry tart"}
    assert client.patch(f"/api/admin/orders/{code}", json={"status": "ready"}, headers=ADMIN).status_code == 200
    assert client.patch(f"/api/admin/orders/{code}", json={"status": "eaten"}, headers=ADMIN).status_code == 422
    assert client.patch("/api/admin/orders/MC-NONE", json={"status": "ready"}, headers=ADMIN).status_code == 404


def test_database_file_and_source_are_not_served(client):
    for path in ("/app.py", "/bakery.db", "/../app.py", "/.env"):
        assert client.get(path).status_code == 404
