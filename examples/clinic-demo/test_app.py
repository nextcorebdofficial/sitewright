from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import create_app

NOW = datetime(2026, 12, 14, 8, 0)  # a Monday morning


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "t.db", admin_token="test-token", now=lambda: NOW))


def booking(**changes):
    data = {"service": "cleaning", "day": "2026-12-15", "time": "10:00", "name": "Sam", "phone": "+1 555 010 0199"}
    data.update(changes)
    return data


def times(client, service="checkup", day="2026-12-15"):
    return client.get("/api/times", params={"service": service, "day": day}).json()


def test_a_long_visit_blocks_every_half_hour_it_covers(client):
    assert client.post("/api/bookings", json=booking()).status_code == 201
    free = times(client)
    assert "10:00" not in free and "10:30" not in free and "09:30" in free and "11:00" in free
    assert "09:30" not in times(client, "cleaning")  # would run into the booked hour


def test_the_same_time_cannot_be_booked_twice(client):
    client.post("/api/bookings", json=booking())
    for clash in ("10:00", "10:30", "09:30"):
        assert client.post("/api/bookings", json=booking(time=clash, phone="555 010 0200")).status_code == 409


def test_today_needs_an_hour_of_notice(tmp_path):
    late = TestClient(create_app(tmp_path / "late.db", now=lambda: datetime(2026, 12, 14, 14, 10)))
    assert times(late, day="2026-12-14")[0] == "15:30"


@pytest.mark.parametrize("changes", [
    {"day": "2026-12-13"}, {"day": "2026-12-20"}, {"day": "2027-02-01"}, {"service": "x"},
    {"phone": "call me"}, {"name": " "}, {"health_notes": "private"}, {"time": "9"},
])
def test_bad_requests_are_refused(client, changes):
    assert client.post("/api/bookings", json=booking(**changes)).status_code == 422


@pytest.mark.parametrize("time", ["08:00", "16:30", "17:00", "10:15"])
def test_times_outside_opening_hours_are_not_bookable(client, time):
    assert client.post("/api/bookings", json=booking(time=time)).status_code == 409


def test_two_upcoming_visits_per_number(client):
    for t in ("09:00", "11:00"):
        assert client.post("/api/bookings", json=booking(time=t)).status_code == 201
    assert client.post("/api/bookings", json=booking(time="13:00")).status_code == 429


def test_cancel_needs_the_matching_phone_and_frees_the_time(client):
    code = client.post("/api/bookings", json=booking()).json()["code"]
    assert client.post("/api/bookings/cancel", json={"code": code, "phone": "000000"}).status_code == 404
    assert client.post("/api/bookings/cancel", json={"code": code, "phone": "15550100199"}).status_code == 200
    assert "10:00" in times(client)


def test_admin_needs_the_token(client):
    client.post("/api/bookings", json=booking())
    assert client.get("/api/admin/bookings").status_code == 401
    assert len(client.get("/api/admin/bookings", headers={"Authorization": "Bearer test-token"}).json()) == 1


def test_private_files_are_not_served(client):
    for path in ("/app.py", "/clinic.db", "/.env"):
        assert client.get(path).status_code == 404
