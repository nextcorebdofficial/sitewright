# Integrations and modern features

For every integration: check the official current docs, keep keys on the server, handle its downtime, note its cost, and say what visitor data it receives.

## Messaging and contact
WhatsApp and Messenger buttons or official APIs, live chat, click-to-call, contact forms with spam protection (honeypot, rate limit, Turnstile or similar), SMS and OTP with per-number and per-IP limits.

## Maps and location
Embedded map loaded on demand, restricted API key, delivery-area checks on the server.

## Search
Database full-text search first; a search service when catalogue size or typo tolerance demands it. Check non-Latin scripts such as Bangla.

## Analytics and advertising
Analytics, ad pixels and server-side conversion events, loaded after consent where required. Define events from the primary goal. Never send names, emails or phone numbers in plain form.

## Accounts and files
Social sign-in, passwordless links, object storage for uploads, image and video processing services.

## AI features (chatbot, search assistant, generation)
- Call models from the server only; set spending caps and per-user rate limits.
- Treat model output and retrieved text as untrusted: escape it, and never let it run actions with more rights than the user has.
- Ground answers in the business's own content, say when the answer is unknown, offer a human handoff.
- Tell visitors they are talking to an AI.

## Automation
Send events to workflow tools (n8n, Make, Zapier) or a CRM through signed webhooks, with retries and a record of failures.

## Installable and offline (PWA)
Web manifest and icons; a service worker only when offline use matters, with a clear update path so visitors are not stuck on an old version.

## Mobile apps
A responsive site or PWA covers most needs. Recommend a native or React Native app only for device features or heavy repeat use, and scope it as a separate project.
