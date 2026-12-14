"""Morning Crust Bakery: demo pre-order site (fictional business). FastAPI + SQLite."""
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
SLOTS = ("08:00-10:00", "10:00-12:00", "12:00-14:00", "14:00-16:00")
CLOSED_WEEKDAY = 0  # Monday
MAX_DAYS_AHEAD = 14
STATUSES = ("new", "baking", "ready", "collected", "cancelled")
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(max_length=40)
    qty: int = Field(ge=1, le=20, strict=True)


class Order(BaseModel):
    # extra="forbid" rejects client-sent prices and totals outright.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=6, max_length=24)
    pickup_date: date
    slot: str
    note: str = Field(default="", max_length=300)
    items: list[Line] = Field(min_length=1, max_length=10)
    website: str = Field(default="", max_length=100)  # honeypot: people never see it


class StatusChange(BaseModel):
    status: str


def create_app(db_path=None, admin_token=None, today=date.today, order_limit=10):
    db_path = str(db_path or os.environ.get("BAKERY_DB", ROOT / "bakery.db"))
    admin_token = os.environ.get("ADMIN_TOKEN", "") if admin_token is None else admin_token
    hits = defaultdict(deque)
    app = FastAPI(title="Morning Crust Bakery demo", docs_url=None, redoc_url=None, openapi_url=None)

    def connect():
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    with closing(connect()) as con, con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS products (id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                price_cents INTEGER NOT NULL CHECK (price_cents > 0), image TEXT NOT NULL, position INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS orders (code TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
                pickup_date TEXT NOT NULL, slot TEXT NOT NULL, note TEXT NOT NULL, total_cents INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'new', created_at INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS order_items (order_code TEXT NOT NULL REFERENCES orders(code) ON DELETE CASCADE,
                product_id TEXT NOT NULL REFERENCES products(id), qty INTEGER NOT NULL, price_cents INTEGER NOT NULL);
        """)
        seed = json.loads((STATIC / "products.json").read_text(encoding="utf-8"))
        con.executemany(
            "INSERT INTO products VALUES (:id, :name, :description, :price_cents, :image, :position) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, description=excluded.description, "
            "price_cents=excluded.price_cents, image=excluded.image, position=excluded.position",
            [{**p, "position": i} for i, p in enumerate(seed)])

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    def require_admin(authorization):
        if not admin_token:
            raise HTTPException(503, "Admin is off. Set ADMIN_TOKEN and restart.")
        sent = (authorization or "").removeprefix("Bearer ")
        if not hmac.compare_digest(sent.encode(), admin_token.encode()):
            raise HTTPException(401, "Wrong admin token.")

    @app.get("/api/products")
    def products():
        with closing(connect()) as con:
            rows = con.execute("SELECT id, name, description, price_cents, image FROM products ORDER BY position")
            return [dict(r) for r in rows]

    @app.post("/api/orders", status_code=201)
    def create_order(order: Order, request: Request):
        ip = request.client.host if request.client else "unknown"
        recent = hits[ip]
        while recent and recent[0] < time.monotonic() - 600:
            recent.popleft()
        if len(recent) >= order_limit:
            raise HTTPException(429, "Too many orders from this connection. Please call us instead.")
        if order.website:
            raise HTTPException(400, "Order rejected.")
        if not re.fullmatch(r"\+?[0-9 ()-]{6,24}", order.phone) or sum(c.isdigit() for c in order.phone) < 6:
            raise HTTPException(422, "Enter a phone number we can call.")
        first = today() + timedelta(days=1)
        if not first <= order.pickup_date <= today() + timedelta(days=MAX_DAYS_AHEAD):
            raise HTTPException(422, f"Pick a date from tomorrow up to {MAX_DAYS_AHEAD} days ahead.")
        if order.pickup_date.weekday() == CLOSED_WEEKDAY:
            raise HTTPException(422, "We are closed on Mondays.")
        if order.slot not in SLOTS:
            raise HTTPException(422, "Choose one of the pickup times.")
        if len({line.id for line in order.items}) != len(order.items):
            raise HTTPException(422, "Each product may appear once.")
        with closing(connect()) as con, con:
            prices = {r["id"]: r["price_cents"] for r in con.execute("SELECT id, price_cents FROM products")}
            if any(line.id not in prices for line in order.items):
                raise HTTPException(422, "A product in your basket is no longer sold.")
            total = sum(prices[line.id] * line.qty for line in order.items)
            code = "MC-" + secrets.token_hex(4).upper()
            con.execute("INSERT INTO orders (code, name, phone, pickup_date, slot, note, total_cents, created_at) "
                        "VALUES (?,?,?,?,?,?,?,?)",
                        (code, order.name, order.phone, order.pickup_date.isoformat(), order.slot, order.note,
                         total, int(time.time())))
            con.executemany("INSERT INTO order_items VALUES (?,?,?,?)",
                            [(code, l.id, l.qty, prices[l.id]) for l in order.items])
        recent.append(time.monotonic())
        return {"code": code, "total_cents": total}

    @app.get("/api/admin/orders")
    def list_orders(authorization: str | None = Header(default=None)):
        require_admin(authorization)
        with closing(connect()) as con:
            orders = [dict(r) for r in con.execute("SELECT * FROM orders ORDER BY pickup_date, slot, created_at LIMIT 200")]
            for o in orders:
                o["items"] = [dict(r) for r in con.execute(
                    "SELECT p.name, i.qty FROM order_items i JOIN products p ON p.id = i.product_id "
                    "WHERE i.order_code = ?", (o["code"],))]
        return orders

    @app.patch("/api/admin/orders/{code}")
    def set_status(code: str, change: StatusChange, authorization: str | None = Header(default=None)):
        require_admin(authorization)
        if change.status not in STATUSES:
            raise HTTPException(422, "Unknown status.")
        with closing(connect()) as con, con:
            done = con.execute("UPDATE orders SET status = ? WHERE code = ?", (change.status, code)).rowcount
        if not done:
            raise HTTPException(404, "No such order.")
        return {"code": code, "status": change.status}

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


app = create_app()
