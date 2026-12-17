# Architecture

Write this into `decisions.md` before coding: enough for a new developer to understand the system in ten minutes. A static site needs only a sitemap and hosting note.

## Contents

1. **System sketch**: browser, app, database, external services and the arrows between them (Mermaid).
2. **Rendering per page**: static, server or client, and why. Pages that need search traffic are not client-only.
3. **Data model**: entities, fields, types, relations, unique constraints, indexes for the queries pages make.
4. **API or server actions**: each operation, who may call it, input, output, failure cases.
5. **Roles**: guest, customer, staff, admin, and a table of what each may do.
6. **Money flow** if any: order states, who sets each, how payment is confirmed.
7. **Files**: where uploads live, size and type limits, who reads them.
8. **Environment variables**: names and purpose, never values.
9. **Risks**: the two or three likeliest failures and the plan for each.

## Principles

- Build less. Use what the platform already does (HTML forms, CSS layout, the framework's own features) before adding a library, and delete code that nothing needs. Every dependency is a future update, a risk and a download.
- One deployable app until something concrete forces a split.
- The server is the only authority on price, stock, permissions and payment status. Anything from the browser is a request, not a fact.
- Money as integers in the smallest unit plus a currency code. Times in UTC.
- A thin interface around each external provider so it can be replaced without touching pages.
- Webhook and payment handlers are idempotent: the same event twice has one effect.
- Schema changes go through migrations, never hand edits in production.

## Folder shape

Follow the framework's conventions. Keep data access, business rules and UI apart; keep content and product data out of components.
