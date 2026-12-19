# Security checklist

Test each item that applies; reading the code is not enough for access rules. Working patterns for stock, bookings, webhooks, limits, headers and row access are in `recipes.md`.

- [ ] No secrets in the repository, its history, the client bundle or logs (`scripts/site_audit.py` searches the built files; `--own-site` also asks a live site for `/.env` and `/.git`). Env files are git-ignored; `.env.example` has names only.
- [ ] Only variables meant to be public carry the framework's public prefix.
- [ ] Every protected route and action checks the user and their ownership. Try it signed out and as another user.
- [ ] All input validated on the server. Queries parameterised. No unsanitised HTML rendering.
- [ ] Prices, roles and payment status cannot be set by the client.
- [ ] Webhooks verify signatures and tolerate repeats.
- [ ] Sessions in HttpOnly, Secure cookies; state-changing requests protected against CSRF.
- [ ] Rate limits on sign-in, reset, forms and paid APIs.
- [ ] Uploads restricted by type (read from the content, not the file name) and size; stored under a generated name; SVG and HTML never served from the site's own address.
- [ ] The server never fetches an address a visitor supplied without an allow-list, and never redirects to one.
- [ ] Sign-in, reset and sign-up answer the same whether or not the account exists; reset links work once and expire.
- [ ] Security headers set (CSP, HSTS, nosniff, frame protection); CORS limited to known origins.
- [ ] Errors shown to visitors reveal no stack traces or internals.
- [ ] Dependency audit run and serious findings addressed.
- [ ] Personal data collected is the minimum needed; a way to delete it exists; a privacy page is planned.
- [ ] Database backups exist and the restore path is known.

Report every unchecked item with its risk. Test only the user's own project; never probe third-party systems.

## Risky commands

Stop and ask the owner first, naming the command and the target, before running anything that cannot be undone: deleting folders or databases, dropping or truncating tables, `git push --force`, `git reset --hard`, overwriting a production file, running a migration on live data, or sending email to real customers. Take a backup first when data is involved. A request like "clean up" does not cover these. Work on a copy or a branch while testing.
