# Changelog

## v0.12.0

- One command for everything: `check_site.py <address or folder>` runs all the checks, sorts the findings, saves a report and says what is gone and what is new since the last run
- When a site does not open, `check_site.py` names the step that fails: the name, the connection, the certificate or the server. It also warns before a certificate runs out
- New guides for "my site is down", "we were hacked", "it is slow" and small changes such as a new phone number
- `use_check.py` presses buttons and reports the ones that do nothing, picks the contact and order pages by itself, and also tries Firefox and Safari's engine when Playwright's copies are installed. It opens far fewer browsers, so it finishes sooner
- `site_audit.py` finds more: links that lead nowhere, phone and email links without an address, forms that send without encryption or to a developer's computer, password forms that can leak into the address bar, file names used as alt text, elements only a mouse can press, video that starts with sound
- `browser_check.py`: a problem that does not come back on a second try is now a warning. We found this when a site went live with a new version in the middle of our check and looked broken
- Links to parts of a page that scripts add are now one line per page, not one per link
- `browser_check.py`: checking a folder no longer drops connections, and shows the site's own 404 page
- Fewer questions at the start: when you already said what you need, Sitewright asks about three short things, not a dozen packed into five
- In an emergency the first reply fits on one phone screen, and it always warns that restoring a backup loses newer orders
- We planted known faults in a test page to find these gaps; the faults are now part of the tests

## v0.11.0

- No commands to remember. Say "check my site", "does it look good?" or "can I publish it?" in any language and Sitewright picks the right job. The five commands stay as shortcuts, and the same instructions now also work when the skill is installed without the plugin
- New `site_sweep.py`: reads every page in a site's sitemap for repeated titles, wrong canonicals, broken inside and outside links, share images of the wrong size, and claims such as "500+ clients" that someone should verify
- New `use_check.py`: uses a site like a visitor, at seven widths, in landscape, at 200% zoom, through the phone menu and on a missing page. It measures the real press area of small controls and waits for late cookie banners. It sends nothing
- Owner's facts: put the right phone, email and your own rules in `.sitewright/facts.json` and the checks enforce them
- Demos: the new checks found "Add" buttons under 44px and forms without a privacy note, which our own rules require. Both are fixed
- New guide `checks.md` for audits, design reviews, search, launch checks and resuming

## v0.10.2

- Every plugin command now has its own behaviour test. They run without a shell, so they check that a command loads, reads the right guides, finds planted faults in a page it is given, and says plainly when it could not measure something
- CMS guide: checking a Shopify theme with the official linter, no account needed. Tried on Shopify's skeleton theme with a working and a broken section
- Demos, found by running our own design review: the "Add" button now shows how many were added, the menu shows the count and screen readers hear it. On a phone the basket is far below, so a press looked as if nothing happened. The bakery also shows an address
- Design review guide: every press should answer where the finger is

## v0.10.1

- SSLCommerz guide completed from the provider's own code: endpoints, what to compare before marking an order paid, and two unsafe habits in the sample to avoid
- `site_audit.py`: a Git folder at the top of a deploy branch is now a warning, not a failure
- New test `resume-command` for the `/sitewright:resume` command
- New cover that shows the three demo sites

## v0.10.0

- New `browser_check.py`: opens the pages in Chrome or Edge at three widths, saves screenshots and finds sideways scroll, broken or stretched images, faint text, small tap targets, invisible keyboard focus, console errors, layout shift and pages that are empty without JavaScript
- `site_audit.py` finds more: secret keys in public files, private files in the publish folder, links and buttons without a name, duplicate ids, links to missing page sections, repeated titles, heavy scripts. `--own-site` also asks a site you run for leaked files and a correct 404
- `site_audit.py` fixes: one unreachable file no longer stops the audit, home page checks now run on live addresses, and the home page is counted once
- Five commands: `/sitewright:audit`, `review-design`, `seo`, `launch`, `resume`
- New guides: `recipes.md` (stock, double booking, webhooks, rate limits, security headers, row access), `payments.md` (Stripe, bKash, SSLCommerz, cash on delivery) and `localization.md` (several languages, Bangla and right-to-left scripts, phones, money)
- CMS guide: how to run a WordPress theme with WordPress Playground, and the gaps found while testing one that way
- Demos: form text no longer makes iPhones zoom, the product list no longer pushes the page down while it loads, and the hosted copies make no failing requests
- 21 tests (9 new). The SQL and Python in `recipes.md` run in the tests

## v0.9.0

- New `design-review.md`: pick a mode (persuade, operate, read, experience), score a design on ten lines out of 40, a quality floor, and polish, distill, harden and adapt passes
- New `debugging.md`: reproduce first, shrink, test several causes, fix the cause, keep a regression test
- Security: stop and ask before irreversible commands (deleting data, force push, live migrations)
- Launch: checks on the live address and a one-week watch after going live
- Architecture: a "build less" rule; existing projects: mapping very large codebases
- `site_audit.py` now warns about viewports that block zoom, removed focus outlines and animation with no reduced-motion rule
- The skill now starts on bug reports too ("blank page after submit"). New test `bug-triggers`: 3 of 3 runs with the skill, 0 of 3 without
- 12 tests (1 new)

## v0.8.0

- Search guide gains a trust section (E-E-A-T): named authors, dates, About page, real proof, policies
- Answer-engine advice is more concrete: a 40 to 60 word direct answer under each question heading, and a note that FAQ markup must match visible text
- AI crawler choice in robots.txt: `seo_files.py --ai-crawlers allow|block-training|block-all`
- IndexNow: `seo_files.py --indexnow` writes the key file and prints the request; nothing is sent
- `site_audit.py` now warns about a missing or relative canonical link, a home page with no Organization, LocalBusiness or WebSite data, articles with no author or date, and FAQ markup for questions not on the page
- The demo pages on GitHub Pages carry a canonical link and site data
- 11 tests (2 new); a fresh cafe-site build passed the new audit with 0 failures and 0 warnings

## v0.7.0

- The skill now starts on small website requests too. A trigger test with a ready-made stack went from 0 of 4 runs to 4 of 4
- Small builds no longer drop the privacy note, submission limit, share image or a way to read submissions
- The opening discovery reply asks at most five questions
- Image guide: which AI Studio image model is paid
- New behaviour test `build-triggers`; all four cases passed 3 of 3 runs with Claude Sonnet

## v0.6.0

- Two more demos: a pottery shop with test payments and a dental appointment booking
- Product images in the demos no longer stretch to their full height
- `slice_sheet.py --contain` keeps tall items whole

## v0.5.0

- `seo_files.py`: sitemap, robots.txt and llms.txt for any built site
- `extract_tokens.py`: colours, fonts and radii used by a page
- Eight design directions with contrast checked
- Launch check now rejects invalid JSON-LD

## v0.4.0

- Launch check script (`site_audit.py`) for any built folder or URL
- Product sheet slicing script (`slice_sheet.py`)
- Bakery demo with backend and tests, live on GitHub Pages
- Project website, automated checks on every push
- Install for other agents with `npx skills add`

## v0.2.0 (beta)

- Site-type playbooks, DevOps, integrations, SEO, compliance and client-work guides.
- 18 kinds of optimization: search and AI visibility, experience and conversion, speed.
- Added the `link-building` companion skill.
- Stack-agnostic guide: any language, framework, cloud or DevOps tool.

## v0.3.0 (beta)

- Animated banner.
- Downloadable skill package for the Claude apps.
- Documentation is now English only.
- Reverse engineering guide.
- Guide to free and free-tier services.
- Added the Replica pack and Humanizer as companion skills.
- Licence changed to MIT with the Commons Clause: free to use, not for sale. Releases up to v0.2.0 stay MIT.
- CMS guide: WordPress, Shopify and other platforms, and migrations.
- Images through Google AI Studio, ChatGPT or Gemini, with a layered animation method.

## v0.1.0 (beta)

- First public release: nine-phase full-stack workflow with approval gates.
- References for UX/UI, backend, security, testing, DevOps, SEO, compliance, integrations, client work and site-type playbooks.
- Image scripts: background removal, WebP conversion, layer and transparency checks.
- Bundled companion skills (see THIRD_PARTY_NOTICES.md).
