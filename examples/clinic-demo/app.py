"""Brightwell Dental: demo appointment booking (fictional clinic). FastAPI + SQLite.

Collects a name, a phone number, a service and a time. No health details, on purpose.
"""
import hmac
import json
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
OPEN, CLOSE, STEP = 9 * 60, 17 * 60, 30  # minutes after midnight
CLOSED_WEEKDAY = 6  # Sunday
MAX_DAYS_AHEAD = 30
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


class Booking(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    service: str = Field(max_length=40)
    day: date
    time: str = Field(pattern=r"^\d\d:\d\d$")
    name: str = Field(min_length=2, max_length=60)
    phone: str = Field(max_length=24)


class Cancel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    code: str = Field(max_length=20)
    phone: str = Field(max_length=24)


def digits(phone):
    return "".join(c for c in phone if c.isdigit())


def label(minute):
    return f"{minute // 60:02d}:{minute % 60:02d}"


def create_app(db_path=None, admin_token=None, now=datetime.now):
    db_path = str(db_path or os.environ.get("CLINIC_DB", ROOT / "clinic.db"))
    admin_token = os.environ.get("ADMIN_TOKEN", "") if admin_token is None else admin_token
    services = {s["id"]: s for s in json.loads((STATIC / "services.json").read_text(encoding="utf-8"))}
    app = FastAPI(title="Brightwell Dental demo", docs_url=None, redoc_url=None, openapi_url=None)

    def connect():
        con = sqlite3.connect(db_path, isolation_level=None, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    with closing(connect()) as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS bookings (code TEXT PRIMARY KEY, service TEXT NOT NULL, day TEXT NOT NULL,
                time TEXT NOT NULL, name TEXT NOT NULL, phone TEXT NOT NULL);
            -- one row for every half hour in use; the primary key makes double booking impossible
            CREATE TABLE IF NOT EXISTS slots (day TEXT NOT NULL, minute INTEGER NOT NULL, code TEXT NOT NULL,
                PRIMARY KEY (day, minute));
        """)

    def check_day(day):
        today = now().date()
        if not today <= day <= today + timedelta(days=MAX_DAYS_AHEAD):
            raise HTTPException(422, f"Pick a date from today up to {MAX_DAYS_AHEAD} days ahead.")
        if day.weekday() == CLOSED_WEEKDAY:
            raise HTTPException(422, "We are closed on Sundays.")

    def free_times(con, service, day):
        taken = {r["minute"] for r in con.execute("SELECT minute FROM slots WHERE day = ?", (day.isoformat(),))}
        current = now()
        earliest = current.hour * 60 + current.minute + 60 if day == current.date() else 0
        length = services[service]["minutes"]
        return [start for start in range(OPEN, CLOSE - length + 1, STEP)
                if start >= earliest and not taken.intersection(range(start, start + length, STEP))]

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    @app.get("/api/services")
    def list_services():
        return list(services.values())

    @app.get("/api/times")
    def times(service: str, day: date):
        if service not in services:
            raise HTTPException(422, "Unknown service.")
        check_day(day)
        with closing(connect()) as con:
            return [label(m) for m in free_times(con, service, day)]

    @app.post("/api/bookings", status_code=201)
    def book(booking: Booking):
        if booking.service not in services:
            raise HTTPException(422, "Unknown service.")
        phone = digits(booking.phone)
        if not re.fullmatch(r"\+?[0-9 ()-]{6,24}", booking.phone) or len(phone) < 6:
            raise HTTPException(422, "Enter a phone number we can call.")
        check_day(booking.day)
        with closing(connect()) as con:
            con.execute("BEGIN IMMEDIATE")
            try:
                start = next((m for m in free_times(con, booking.service, booking.day) if label(m) == booking.time), None)
                if start is None:
                    raise HTTPException(409, "That time is no longer free. Please pick another.")
                upcoming = con.execute("SELECT COUNT(*) FROM bookings WHERE phone = ? AND day >= ?",
                                       (phone, now().date().isoformat())).fetchone()[0]
                if upcoming >= 2:
                    raise HTTPException(429, "This number already has two upcoming visits. Please call us.")
                code = "BD-" + secrets.token_hex(4).upper()
                day = booking.day.isoformat()
                con.execute("INSERT INTO bookings VALUES (?,?,?,?,?,?)",
                            (code, booking.service, day, booking.time, booking.name, phone))
                con.executemany("INSERT INTO slots VALUES (?,?,?)",
                                [(day, m, code) for m in range(start, start + services[booking.service]["minutes"], STEP)])
                con.execute("COMMIT")
            except BaseException:
                con.execute("ROLLBACK")
                raise
        return {"code": code, "day": day, "time": booking.time}

    @app.post("/api/bookings/cancel")
    def cancel(request: Cancel):
        with closing(connect()) as con:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT phone FROM bookings WHERE code = ?", (request.code.upper(),)).fetchone()
            if row is None or not hmac.compare_digest(row["phone"], digits(request.phone)):
                con.execute("ROLLBACK")
                raise HTTPException(404, "No booking matches that code and phone number.")
            con.execute("DELETE FROM bookings WHERE code = ?", (request.code.upper(),))
            con.execute("DELETE FROM slots WHERE code = ?", (request.code.upper(),))
            con.execute("COMMIT")
        return {"cancelled": request.code.upper()}

    @app.get("/api/admin/bookings")
    def admin(authorization: str | None = Header(default=None)):
        if not admin_token:
            raise HTTPException(503, "Admin is off. Set ADMIN_TOKEN and restart.")
        if not hmac.compare_digest((authorization or "").removeprefix("Bearer ").encode(), admin_token.encode()):
            raise HTTPException(401, "Wrong admin token.")
        with closing(connect()) as con:
            return [dict(r) for r in con.execute(
                "SELECT * FROM bookings WHERE day >= ? ORDER BY day, time LIMIT 200", (now().date().isoformat(),))]

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


app = create_app()
