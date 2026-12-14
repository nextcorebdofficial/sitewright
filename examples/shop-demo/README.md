# Fern & Kiln: a shop demo with test payments

A pottery shop for a fictional studio. It shows stock reservation, server-side totals, a payment step that reports back with a signed message, and protection against paying twice. No card data exists anywhere and no money moves.

## Run it

```bash
pip install -r requirements.txt
ADMIN_TOKEN=choose-a-long-token uvicorn app:app --port 8000
```

On Windows PowerShell:

```powershell
pip install -r requirements.txt; $env:ADMIN_TOKEN="choose-a-long-token"; uvicorn app:app --port 8000
```

Open http://localhost:8000. Orders: `GET /api/admin/orders` with `Authorization: Bearer <token>`.

## Test

```bash
pytest test_app.py
```

## Before using it for real

Replace `test_provider` with your gateway's hosted checkout and delete that route, keep the signature check, add HTTPS, rate limiting at the proxy, order emails, tax, returns, legal pages and backups. The hosted copy has no server, so it runs in demo mode.
