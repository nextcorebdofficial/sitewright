# DevOps: repository, delivery, domain, operations

Use the parts the project's size justifies. A one-page site needs git, a host, a domain and HTTPS.

## Repository
- Git from the first commit; `.gitignore` before the first secret exists.
- Short-lived branches, readable commit messages, lock file committed, runtime version pinned.
- Commit and push when the user asks or has agreed to it.

## Environments
Local, preview or staging, production: separate databases, keys and payment modes. Staging is not indexed by search engines. Production data is not copied to development without removing personal details.

## CI/CD
On each pull request run install from the lock file, type check, lint, test and build. Deploy production only from the main branch after checks pass. CI secrets live in the CI secret store; workflows from forks must not receive them.

## Domain, DNS and HTTPS
- The owner registers the domain in their own name and keeps the login.
- Give exact DNS records; lower TTL before a move; pick one of www or apex and redirect the other.
- HTTPS everywhere with automatic renewal.

## Email deliverability
Send from the business domain through a transactional email service. Add SPF, DKIM and DMARC records, or order emails land in spam. Test delivery to more than one mail provider. Keep existing mail (MX) records when changing DNS.

## Speed at scale
CDN for static files, long cache lifetime for fingerprinted assets, explicit revalidation for content, database indexes and connection pooling, background jobs for slow work, pagination. Measure before adding caches or servers.

## Observability
Error tracking, server logs without passwords, tokens or personal data, uptime check on the main page and the critical flow, alerts that reach a named person.

## Backups and recovery
Automatic database and upload backups kept away from the server, retention written down, a restore actually tried. Record how to roll back a deploy and a migration.

## Incidents
1. Stop the harm (roll back, disable the feature).
2. Tell the owner what is affected, in plain words.
3. Find the cause, fix it, add a test.
4. If credentials or personal data were exposed: rotate keys at once and tell the owner about notification duties.

## Maintenance
Monthly: dependency and security updates, backup restore spot check, certificate and domain expiry, broken links, form and payment test. Write what it costs and who does it.
