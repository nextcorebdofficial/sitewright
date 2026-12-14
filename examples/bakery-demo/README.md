# Morning Crust: a Sitewright demo

A pre-order site for a fictional bakery, built by following the Sitewright phases: brief, stack choice, design, images, frontend, backend, security checks and tests. The planning notes are in [.sitewright/](.sitewright/), and the photos were generated with ChatGPT.

## Run it

```bash
pip install -r requirements.txt
ADMIN_TOKEN=choose-a-long-token uvicorn app:app --port 8000
```

On Windows PowerShell:

```powershell
pip install -r requirements.txt; $env:ADMIN_TOKEN="choose-a-long-token"; uvicorn app:app --port 8000
```

Open http://localhost:8000 for the shop and http://localhost:8000/admin.html for the orders.

## Test

```bash
pytest test_app.py
```

The tests cover server-side totals, bad and malicious orders, the rate limit, admin access and that source files are not served.

## Limits

The hosted copy has no server, so it runs in demo mode and sends nothing. A real shop would also need HTTPS, a proxy-aware rate limit, backups, a privacy notice and a decision on how long to keep customers' phone numbers.
