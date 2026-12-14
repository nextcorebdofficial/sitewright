# Brightwell Dental: an appointment booking demo

Booking for a fictional clinic: services with different lengths, real free times, no double booking, cancelling with a code, and a list for the front desk.

## Run it

```bash
pip install -r requirements.txt
ADMIN_TOKEN=choose-a-long-token uvicorn app:app --port 8000
```

On Windows PowerShell:

```powershell
pip install -r requirements.txt; $env:ADMIN_TOKEN="choose-a-long-token"; uvicorn app:app --port 8000
```

Open http://localhost:8000. Bookings: `GET /api/admin/bookings` with `Authorization: Bearer <token>`.

## Test

```bash
pytest test_app.py
```

## Before using it for real

A clinic handles sensitive information. Check the health privacy law where you operate and get a security review. Add HTTPS, rate limiting, reminders, backups, a privacy notice and a retention period. Opening times use the server's clock. The hosted copy has no server, so it shows sample times and sends nothing.
