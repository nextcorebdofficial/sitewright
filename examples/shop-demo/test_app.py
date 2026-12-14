import json

import pytest
from fastapi.testclient import TestClient

from app import create_app, sign

SECRET = "test-webhook-secret"


class Clock:
    now = 1_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def client(tmp_path, clock):
    return TestClient(create_app(tmp_path / "t.db", admin_token="test-token", webhook_secret=SECRET, clock=clock))


def order(items=None, **changes):
    data = {"name": "Sam", "email": "sam@example.com", "address": "12 Test Street, Sample Town",
            "items": items or [{"id": "teapot", "qty": 1}]}
    data.update(changes)
    return data


def stock(client, pid="teapot"):
    return next(p["stock"] for p in client.get("/api/products").json() if p["id"] == pid)


def pay(client, made, outcome="paid"):
    return client.post("/api/payments/test", json={"order": made["code"], "token": made["token"], "outcome": outcome})


def test_totals_and_shipping_come_from_the_server(client):
    small = client.post("/api/checkout", json=order([{"id": "mug", "qty": 1}])).json()
    assert small["total_cents"] == 2400 + 700
    large = client.post("/api/checkout", json=order([{"id": "vase", "qty": 2}])).json()
    assert large["total_cents"] == 10800


@pytest.mark.parametrize("data", [
    order(total_cents=1),
    order([{"id": "teapot", "qty": 1, "price_cents": 1}]),
    order([{"id": "teapot", "qty": 0}]),
    order([{"id": "nothing", "qty": 1}]),
    order([{"id": "mug", "qty": 1}, {"id": "mug", "qty": 1}]),
    order(email="nope"),
    order(address="short"),
])
def test_bad_checkouts_are_refused(client, data):
    assert client.post("/api/checkout", json=data).status_code == 422


def test_stock_is_held_and_cannot_go_below_zero(client):
    assert client.post("/api/checkout", json=order([{"id": "teapot", "qty": 3}])).status_code == 201
    assert stock(client) == 0
    res = client.post("/api/checkout", json=order(email="other@example.com"))
    assert res.status_code == 409 and "0 of" in res.json()["detail"]


def test_paid_once_even_if_reported_twice(client):
    made = client.post("/api/checkout", json=order()).json()
    assert pay(client, made).json()["status"] == "paid"
    assert pay(client, made, "declined").json()["status"] == "paid"
    assert stock(client) == 2


def test_declined_payment_returns_stock(client):
    made = client.post("/api/checkout", json=order()).json()
    assert pay(client, made, "declined").json()["status"] == "cancelled"
    assert pay(client, made).json()["status"] == "cancelled"
    assert stock(client) == 3


def test_unpaid_order_expires(client, clock):
    made = client.post("/api/checkout", json=order()).json()
    assert stock(client) == 2
    clock.now += 16 * 60
    assert stock(client) == 3
    assert pay(client, made).json()["status"] == "expired"


def test_open_orders_are_limited(client):
    for _ in range(3):
        assert client.post("/api/checkout", json=order([{"id": "mug", "qty": 1}])).status_code == 201
    assert client.post("/api/checkout", json=order([{"id": "mug", "qty": 1}])).status_code == 429


def test_webhook_needs_a_valid_signature_and_the_right_amount(client):
    made = client.post("/api/checkout", json=order()).json()
    body = json.dumps({"order": made["code"], "amount_cents": made["total_cents"], "result": "paid"}).encode()
    assert client.post("/api/payments/webhook", content=body, headers={"X-Signature": "0" * 64}).status_code == 401
    cheap = body.replace(str(made["total_cents"]).encode(), b"1")
    assert client.post("/api/payments/webhook", content=cheap, headers={"X-Signature": sign(SECRET, cheap)}).status_code == 409
    assert client.post("/api/payments/webhook", content=body, headers={"X-Signature": sign(SECRET, body)}).json()["status"] == "paid"


def test_test_payment_needs_the_order_token(client):
    made = client.post("/api/checkout", json=order()).json()
    assert pay(client, {**made, "token": "guess"}).status_code == 404


def test_admin(client):
    client.post("/api/checkout", json=order())
    assert client.get("/api/admin/orders").status_code == 401
    listed = client.get("/api/admin/orders", headers={"Authorization": "Bearer test-token"}).json()
    assert listed[0]["status"] == "pending" and "token" not in listed[0]


def test_private_files_are_not_served(client):
    for path in ("/app.py", "/shop.db", "/.env"):
        assert client.get(path).status_code == 404
