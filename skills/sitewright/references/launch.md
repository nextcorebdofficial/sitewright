# Launch, SEO, operations and handoff

## Before deploy (ask first)

- Phases 7 and 8 done; no placeholder assets or `[NEEDED]` text left, or the user accepts each.
- Production env variables entered by the user in the host's dashboard.
- Separate production database; migrations applied; test data absent.
- Payment keys: live only when the user says so.

State what will become public, where, and what it costs, then wait for yes.

## Deploy and verify

Deploy, then check the live address: pages load over HTTPS, forms and the primary flow work, emails arrive, webhooks point at production. Custom domain and DNS changes are the user's to make; give exact records. Know how to roll back.

## SEO and measurement

Details are in `seo-content.md`. Check for an accidental `noindex` or a canonical link that still points at staging. Guide the user to Search Console. Add analytics only if wanted, with consent where required, and record the primary goal as an event. Never promise rankings.

## Operations

Error tracking, uptime check, backups, dependency updates, and who is told when something breaks. Say which of these are set up and which are only recommended.

## Handoff

`README.md`: what the site is, run, test and deploy commands, environment variable names, folder map, asset map, known limitations. A short owner's guide in the user's language: how to change text, add a product, read orders, and what it costs each month.

## After it goes live

Run the same checks on the live address, not only on the local build: `scripts/site_audit.py https://example.com --own-site` `scripts/browser_check.py https://example.com`, `scripts/site_sweep.py https://example.com` and `scripts/use_check.py https://example.com --paths contact`, then walk the main flow once as a visitor (a real test order or booking, then cancel or refund it). Look at the console and network log, confirm HTTPS and redirects, and send one test email from each form. Keep the previous version ready so a rollback takes minutes. For the first week, check uptime and error reports daily and tell the owner what to watch.
