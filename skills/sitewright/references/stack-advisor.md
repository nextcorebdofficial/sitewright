# Stack advisor

Recommend the simplest stack that meets the brief and that whoever maintains it can live with.

## Questions that decide it

1. Is content the same for every visitor? (static is enough, cheaper and faster)
2. Do people log in, or does data change because of visitors? (server and database)
3. Who edits content, and can they use code? (CMS or not)
4. Is money involved, and in which country is the merchant? (payment provider)
5. What monthly hosting budget is acceptable?
6. What does the user or their team already know or run?

An existing, working stack wins unless it blocks a requirement.

## Starting points

| Site type | First choice | Consider instead |
|---|---|---|
| Landing page, portfolio, brochure | Astro, or plain HTML/CSS/JS for one page | Next.js if it will grow into an app |
| Blog, docs, content | Astro with Markdown/MDX | Headless CMS (Sanity, Payload) or WordPress when non-developers publish often |
| Small shop, standard needs | Hosted platform (Shopify) or WooCommerce | Custom only if the platform cannot do what the business does |
| Custom shop or marketplace | Next.js + PostgreSQL + Prisma or Drizzle | Medusa as commerce backend |
| Booking, membership, client portal | Next.js + Supabase (Postgres, auth, storage) | Laravel where PHP hosting or skills exist |
| SaaS, dashboard, internal tool | Next.js + PostgreSQL + maintained auth library | React/Vite SPA with a separate API when other clients use the API |
| Python team, data or ML heavy | FastAPI or Django + React | Django alone for admin-heavy apps |
| Realtime (chat, live tracking) | Next.js + Supabase Realtime | Node service with WebSockets |

Default styling: Tailwind CSS with design tokens. TypeScript for anything beyond a single page.

## Payments and regional services

Confirm availability for the merchant's country before naming a provider. Candidates to verify: Stripe or Paddle where supported; SSLCommerz, bKash or Nagad for merchants in Bangladesh; Razorpay in India; cash on delivery where it is the norm. Verify SMS and email delivery the same way.

## Hosting

Vercel, Netlify or Cloudflare for frontends; Supabase, Neon or managed Postgres for data; Railway, Render, Fly.io or a VPS for long-running services; shared hosting for WordPress or Laravel on a tight budget. Read the current free-tier terms: some forbid commercial use and some pause idle projects, which matters for a real client. Named options by need are in `free-services.md`.

## How to present it

A short table of 2-3 options: stack, strength, monthly cost with the date checked, who can maintain it, main drawback. Then one recommendation with the reason in the user's terms ("you can add products yourself") and what would change your mind. Record it in `decisions.md`.
