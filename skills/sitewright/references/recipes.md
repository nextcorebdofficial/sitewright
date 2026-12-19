# Recipes: the parts that are often built wrong

Adapt names and syntax to the project's stack; keep the idea. The SQLite and Python blocks here run in this repository's tests. Check host-specific files against the host's current docs.

## Contents
Sell the last item once · No double booking · Same event twice · Verify a signed webhook · Limit how often someone can submit · Catch bots without a puzzle · Security headers · Each customer sees only their own rows

## Sell the last item once

Reading the stock, checking it in code and then writing it sells the same item twice when two people click together. Let one statement decide, inside the transaction that creates the order. No row changed means sold out.

```sql
UPDATE products SET stock = stock - :qty WHERE id = :id AND stock >= :qty;
```

Give held stock back when payment fails or the hold runs out, in the same transaction that changes the order state, so it happens once.

## No double booking

Fixed slots: a unique rule in the database, not a check in code.

```sql
CREATE UNIQUE INDEX one_booking_per_slot ON bookings (staff_id, starts_at) WHERE status <> 'cancelled';
```

Visits of different lengths, on PostgreSQL:

```
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE bookings ADD CONSTRAINT no_overlap
  EXCLUDE USING gist (staff_id WITH =, tstzrange(starts_at, ends_at) WITH &&) WHERE (status <> 'cancelled');
```

Catch the constraint error and tell the visitor the time was just taken, with the next free times.

## Same event twice

Payment providers repeat webhooks. Store the event id in the same transaction as its effect; if the insert changes no row, answer 200 and do nothing more.

```sql
INSERT INTO webhook_events (id) VALUES (:id) ON CONFLICT (id) DO NOTHING;
```

## Verify a signed webhook

Use the provider's SDK when it has one. Otherwise sign the raw body, before any JSON parsing, and compare in constant time. The header name and what is signed differ per provider.

```python
import hashlib, hmac

def is_genuine(raw_body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
```

Reject old timestamps when the provider signs one.

## Limit how often someone can submit

A counter in memory resets on restart and is separate on every server or function copy. Keep it in the database or Redis. Read the visitor's address from the header your own proxy sets; a header the visitor can send is not evidence.

```sql
SELECT COUNT(*) FROM attempts WHERE who = :who AND at > :since;
```

Answer 429 with a plain message. Limit sign-in by account as well as by address. Delete old rows.

## Catch bots without a puzzle

Add a field people cannot see (moved off screen with CSS, `tabindex="-1"`, `autocomplete="off"`, inside `aria-hidden="true"`). If it arrives filled, answer as if it worked and store nothing. Add Turnstile or similar only when this is not enough.

## Security headers

Start from this policy, then allow only what the site really loads. Try it as `Content-Security-Policy-Report-Only` first on an existing site. `'unsafe-inline'` for scripts removes most of the protection: use files, or a nonce from the framework.

```
Content-Security-Policy: default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Strict-Transport-Security: max-age=31536000
```

Turn on the last line only when every page works over HTTPS; browsers remember it.

| Host | Where |
|---|---|
| Netlify, Cloudflare Pages | a `_headers` file in the published folder: a path line (`/*`), then indented headers |
| Vercel | `headers` in `vercel.json` |
| Nginx | `add_header Name "value" always;` in the server block (a block with its own `add_header` does not inherit these) |
| Apache, shared hosting | `Header always set Name "value"` in `.htaccess` with mod_headers |
| Caddy | a `header` block |
| Next.js, Django, Laravel, Rails | the framework's config or middleware |
| GitHub Pages | not possible; say so in the report |

Then run `scripts/site_audit.py <address>` and open the site with the console visible: a blocked script shows there.

## Each customer sees only their own rows

Put the owner in the query, from the session and never from the request: `WHERE id = :id AND user_id = :session_user`. Answer 404, not 403, so ids cannot be tested for existence. On Supabase or PostgreSQL with row level security:

```
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_orders ON orders FOR SELECT TO authenticated USING ((SELECT auth.uid()) = user_id);
```

Write one test that signs in as a second user and fails to read, change and delete the first user's row.
