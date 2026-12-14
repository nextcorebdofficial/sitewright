"""Fern & Kiln: demo pottery shop (fictional). FastAPI + SQLite.

Payment uses a built-in test provider. No card data exists anywhere. The provider reports results with a
signed message, the same way real gateways do, so swapping in a real one changes one function.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
SHIPPING_CENTS = 700
FREE_SHIPPING_FROM = 8000
HOLD_SECONDS = 15 * 60  # unpaid orders release their stock after this
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(max_length=40)
    qty: int = Field(ge=1, le=10, strict=True)


class Checkout(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=60)
    email: str = Field(max_length=120)
    address: str = Field(min_length=10, max_length=300)
    items: list[Line] = Field(min_length=1, max_length=10)


class TestPayment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: str = Field(max_length=20)
    token: str = Field(max_length=80)
    outcome: str


def sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def create_app(db_path=None, admin_token=None, webhook_secret=None, clock=time.time):
    db_path = str(db_path or os.environ.get("SHOP_DB", ROOT / "shop.db"))
    admin_token = os.environ.get("ADMIN_TOKEN", "") if admin_token is None else admin_token
    webhook_secret = webhook_secret or os.environ.get("PAYMENT_WEBHOOK_SECRET") or secrets.token_hex(32)
    app = FastAPI(title="Fern & Kiln demo", docs_url=None, redoc_url=None, openapi_url=None)

    def connect():
        con = sqlite3.connect(db_path, isolation_level=None, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    with closing(connect()) as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS products (id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                price_cents INTEGER NOT NULL CHECK (price_cents > 0), image TEXT NOT NULL, stock INTEGER NOT NULL CHECK (stock >= 0));
            CREATE TABLE IF NOT EXISTS orders (code TEXT PRIMARY KEY, token TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL,
                address TEXT NOT NULL, total_cents INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS order_items (order_code TEXT NOT NULL, product_id TEXT NOT NULL,
                qty INTEGER NOT NULL, price_cents INTEGER NOT NULL);
        """)
        # Stock is only set for new products, so a restart does not refill the shelves.
        con.executemany(
            "INSERT INTO products VALUES (:id, :name, :description, :price_cents, :image, :stock) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, description=excluded.description, "
            "price_cents=excluded.price_cents, image=excluded.image",
            json.loads((STATIC / "products.json").read_text(encoding="utf-8")))

    def release(con, code, status):
        """Cancel a pending order and put its stock back. Safe to call twice."""
        if con.execute("UPDATE orders SET status = ? WHERE code = ? AND status = 'pending'", (status, code)).rowcount:
            for row in con.execute("SELECT product_id, qty FROM order_items WHERE order_code = ?", (code,)).fetchall():
                con.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (row["qty"], row["product_id"]))

    def release_expired(con):
        old = con.execute("SELECT code FROM orders WHERE status = 'pending' AND created_at < ?",
                          (int(clock()) - HOLD_SECONDS,)).fetchall()
        for row in old:
            release(con, row["code"], "expired")

    def transaction(work):
        with closing(connect()) as con:
            con.execute("BEGIN IMMEDIATE")  # one writer at a time, so two buyers cannot take the last item
            try:
                release_expired(con)
                result = work(con)
                con.execute("COMMIT")
                return result
            except BaseException:
                con.execute("ROLLBACK")
                raise

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    @app.get("/api/products")
    def products():
        return transaction(lambda con: [dict(r) for r in con.execute(
            "SELECT id, name, description, price_cents, image, stock FROM products ORDER BY rowid")])

    @app.post("/api/checkout", status_code=201)
    def checkout(order: Checkout):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", order.email):
            raise HTTPException(422, "Enter a valid email address.")
        if len({line.id for line in order.items}) != len(order.items):
            raise HTTPException(422, "Each product may appear once.")

        def work(con):
            if con.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending' AND email = ?", (order.email,)).fetchone()[0] >= 3:
                raise HTTPException(429, "Finish or cancel your open orders first.")
            prices, subtotal = {}, 0
            for line in order.items:
                row = con.execute("SELECT name, price_cents, stock FROM products WHERE id = ?", (line.id,)).fetchone()
                if row is None:
                    raise HTTPException(422, "A product in your basket is no longer sold.")
                if row["stock"] < line.qty:
                    raise HTTPException(409, f"Only {row['stock']} of {row['name']} left.")
                prices[line.id] = row["price_cents"]
                subtotal += row["price_cents"] * line.qty
            total = subtotal + (0 if subtotal >= FREE_SHIPPING_FROM else SHIPPING_CENTS)
            code, token = "FK-" + secrets.token_hex(4).upper(), secrets.token_urlsafe(24)
            con.execute("INSERT INTO orders (code, token, name, email, address, total_cents, created_at) VALUES (?,?,?,?,?,?,?)",
                        (code, token, order.name, order.email, order.address, total, int(clock())))
            for line in order.items:
                con.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (line.qty, line.id))
                con.execute("INSERT INTO order_items VALUES (?,?,?,?)", (code, line.id, line.qty, prices[line.id]))
            return {"code": code, "token": token, "total_cents": total}

        return transaction(work)

    def apply_payment(body: bytes, signature: str):
        if not hmac.compare_digest(sign(webhook_secret, body), signature or ""):
            raise HTTPException(401, "Bad signature.")
        event = json.loads(body)

        def work(con):
            row = con.execute("SELECT status, total_cents FROM orders WHERE code = ?", (event["order"],)).fetchone()
            if row is None:
                raise HTTPException(404, "No such order.")
            if event["amount_cents"] != row["total_cents"]:
                raise HTTPException(409, "Amount does not match the order.")
            if row["status"] == "pending":  # repeated or late messages change nothing
                if event["result"] == "paid":
                    con.execute("UPDATE orders SET status = 'paid' WHERE code = ?", (event["order"],))
                else:
                    release(con, event["order"], "cancelled")
            return {"order": event["order"],
                    "status": con.execute("SELECT status FROM orders WHERE code = ?", (event["order"],)).fetchone()[0]}

        return transaction(work)

    @app.post("/api/payments/webhook")
    async def webhook(request: Request, x_signature: str | None = Header(default=None)):
        return apply_payment(await request.body(), x_signature)

    @app.post("/api/payments/test")
    def test_provider(payment: TestPayment):
        """Stands in for the gateway's hosted page: takes the buyer's choice and sends the signed result."""
        if payment.outcome not in ("paid", "declined"):
            raise HTTPException(422, "Unknown outcome.")
        with closing(connect()) as con:
            row = con.execute("SELECT token, total_cents FROM orders WHERE code = ?", (payment.order,)).fetchone()
        if row is None or not hmac.compare_digest(row["token"].encode(), payment.token.encode()):
            raise HTTPException(404, "No such order.")
        body = json.dumps({"order": payment.order, "amount_cents": row["total_cents"], "result": payment.outcome}).encode()
        return apply_payment(body, sign(webhook_secret, body))

    @app.get("/api/admin/orders")
    def admin_orders(authorization: str | None = Header(default=None)):
        if not admin_token:
            raise HTTPException(503, "Admin is off. Set ADMIN_TOKEN and restart.")
        if not hmac.compare_digest((authorization or "").removeprefix("Bearer ").encode(), admin_token.encode()):
            raise HTTPException(401, "Wrong admin token.")

        def work(con):
            return [dict(r) for r in con.execute(
                "SELECT code, name, email, address, total_cents, status FROM orders ORDER BY created_at DESC LIMIT 200")]

        return transaction(work)

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


app = create_app()
