# Reverse engineering a website or web app

Use this to understand how something works: the owner's old site with no source or no documentation, a system to migrate away from, a competitor's public behaviour, or an integration with poor docs.

## Limits
- The user's own system, or one they have written permission to study: inspect freely.
- Anyone else's: only what an ordinary visitor sees, within the site's terms. No bypassing logins, paywalls or rate limits, no probing for weaknesses, no collecting personal data.
- Learn structure and behaviour. Write new code and make new artwork; never copy their source, text, images or brand.

## Method
1. **Questions first.** Write down what you need to know, so inspection has an end.
2. **Map the surface.** Pages, forms, roles, states, emails sent. Use `sitemap.xml`, `robots.txt`, navigation and the footer.
3. **Fingerprint the stack.** Response headers, cookie names, script paths, meta tags, CMS folders. Record how sure you are.
4. **Watch it work.** Browser developer tools: network requests, payload shapes, status codes, redirects, storage, console errors.
5. **Infer the model.** Entities, fields and rules, each marked observed or guessed.
6. **Design tokens.** Spacing, type scale and breakpoints, as a reference for your own system.
7. **Verify.** Test each guess with a second observation before building on it.

With source or server access, read routes, database schema, scheduled jobs and environment variables before trusting any document about them.

## Output
A short map in `.sitewright/`: screens, flows, data model, integrations, unknowns.

## Deeper tools
- The `replica-*` companion skills run the whole path from recon to a new build.
- For minified bundles, desktop apps or binaries, the REA toolkit (github.com/morluto/rea) provides an MCP server and skill. Install it only if the user agrees.
