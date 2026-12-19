# Backend and data

Build from the architecture notes. Use maintained libraries and the provider's official SDK; check current docs before writing integration code.

## Database

- Migrations from the first table. Constraints in the database (not null, unique, foreign keys, checks), not only in code.
- Transactions where several writes must succeed together (order, items, stock).
- Prevent overselling and double booking with an atomic update or unique constraint, not "read then write".
- Seed script with obviously fake data for development.
- Paginate lists; index what you filter and sort by.

## API

- Validate every input with a schema on the server. Return consistent errors with correct status codes.
- Check authentication and ownership inside each handler. Hiding a button is not protection.
- Rate-limit sign-in, forms, OTP and anything that costs money per call.

## Authentication

Use an established provider or library; do not write password hashing or sessions yourself. Cover sign up, sign in, sign out, reset and roles. With Supabase, enable row level security on every exposed table and test that one user cannot read another's rows. How the first admin is created must be documented and must not be a public route.

## Payments

Call order, bKash, SSLCommerz, Stripe and cash on delivery: `payments.md`.

1. The server computes the amount from its own prices.
2. Create the session with the provider; never touch raw card data.
3. Mark an order paid only after verifying with the provider (signed webhook or validation API), never from the success redirect.
4. Check amount, currency and order id match; handle repeats, failures, cancellations and refunds.
5. Test mode until the user deliberately switches to live keys.

## Email, SMS, files

Send after the database commit, make failures retryable, and use test sinks in development. For uploads, check type and size on the server, generate file names, store outside the code folder, and keep private files behind signed URLs.

## Admin panel

The owner's daily jobs: add and edit products or content, see orders or enquiries, change status. A CMS or the platform's admin beats a hand-built one when it fits.

## Without credentials

Keep building behind the provider interface with a clearly labelled mock, list the exact variables needed in `.env.example`, and report the feature as not yet verified against the real service.
