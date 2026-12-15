# Optimization: found on Google and AI

Ten areas. They share one base: crawlable pages with clear, true, useful content. Fix the base before the specialities.

## Trust signals (E-E-A-T), the base under every area
Search engines and AI answers favour pages from a source they can check. Build it into the site, not as an afterthought:
- A named author with a short, true bio on every article, and a visible published and updated date.
- An About page with who runs the business, where, since when, and how to reach them. A real address and phone for local businesses.
- First-hand proof: own photos, real prices, real cases, sources linked for outside facts. Never invent reviews, awards, staff or credentials.
- Policies a buyer looks for: returns, privacy, terms, shipping, how complaints are handled.
- Verify: `site_audit.py` warns when article data has no author or date and when the home page has no Organization data.

**Method for every area:** measure the current state, list findings by impact, change, verify, and record before and after in `.sitewright/progress.md`. You control what is on the site. Rankings, citations and other people's links are outcomes you can influence but never promise.

## 1. SEO
- Do: map one main query and intent to each page; write titles, descriptions, headings and body for that intent; internal links from strong pages; remove or merge thin and duplicate pages.
- Verify: Search Console (and Bing Webmaster Tools) coverage and queries; indexed pages match the sitemap.

## 2. Technical SEO
- Do: server-rendered content, correct status codes, one canonical per page (a full address), redirects without chains, `robots.txt`, XML sitemap with real last-modified dates, `hreflang` for languages, structured data, no orphan pages.
- Do: tell Bing and other IndexNow engines about new and changed pages with `seo_files.py ./dist https://example.com --indexnow`. It writes the key file and prints the request; send it only after the site is live and the owner agrees.
- Verify: crawl the built site and check status, title, canonical and `noindex` per URL; validate structured data; URL inspection in Search Console.

## 3. AEO (answer engine optimization)
- Do: question-shaped headings from real customer questions, a direct answer of about 40 to 60 words straight under the heading, then detail; numbered lists for steps, tables for comparisons; visible author and update date.
- FAQ markup: write the questions and answers as visible text first. Google now shows FAQ rich results only for a few well-known government and health sites, so add `FAQPage` data only when it matches visible text word for word, and never promise a rich result. `site_audit.py` warns when a marked-up question is not on the page.
- Verify: each target question has one page that answers it without scrolling through filler. Rich result types change and some are restricted, so check current eligibility before relying on any.

## 4. GEO (generative engine optimization)
- Do: state facts plainly with numbers and sources, publish original information (prices, specs, own data, comparisons), keep name and claims consistent, earn mentions on sites those engines cite.
- Do: decide with the owner which AI crawlers `robots.txt` allows. Two groups: crawlers that collect training data (GPTBot, ClaudeBot, Google-Extended, CCBot, Applebot-Extended) and crawlers that fetch pages to answer a user (OAI-SearchBot, Claude-SearchBot, PerplexityBot and their user-triggered versions). Blocking the first group keeps content out of training but still lets answer engines cite the site; blocking both hides the site from AI answers. `seo_files.py ... --ai-crawlers allow|block-training|block-all` writes the choice. Check current names and what each controls before launch, and note that `robots.txt` is a request, not a lock.
- Verify: keep a list of 10-20 buyer questions, ask ChatGPT, Gemini and Perplexity, record who is cited and repeat monthly. Answers vary between runs, so read the trend.

## 5. AIO (Google AI summaries)
- Do: everything in SEO and AEO; pages must be indexable and eligible to show a snippet. No special markup unlocks it.
- Verify: search the target queries and record whether a summary appears and which sources it uses.

## 6. LLMO (AI models knowing the brand)
- Do: a clear About page saying who, what, where and since when; the same description on profiles, directories and press; optional `llms.txt`, told to the owner as experimental with no promised effect.
- Verify: ask assistants who the company is and correct wrong facts at their public sources.

## 7. Voice search
- Do: natural-language questions, short spoken-length answers, local intent ("near me"), accurate business profile and hours, fast mobile pages.
- Verify: read the answer aloud: one breath or two, complete on its own.

## 8. Image and video SEO
- Do: descriptive file names and alt text, captions, correct dimensions, WebP or AVIF, images in real `img` elements, image and video sitemaps where useful, `VideoObject` data, thumbnails, transcripts, lazy loading that still lets crawlers see the media.
- Verify: media URLs return 200 and are not blocked by robots.

## 9. Entity optimization
- Do: `Organization` or `LocalBusiness` JSON-LD with name, URL, logo, address, contacts and `sameAs` profile links; identical name, address and phone everywhere; About and contact pages; Google Business Profile claimed by the owner; Wikidata only if the organisation meets its rules.
- Verify: structured data validator; brand-name search shows the right site and details.

## 10. Link building
- Do: create things worth linking to (data, guides, tools), reclaim unlinked mentions and broken links, list in real industry and local directories, partners and suppliers, digital PR. Draft outreach; the owner approves and sends it.
- Never: buy links that pass ranking, link farms, mass automated outreach or fake accounts. These break search engine rules and can remove a site from results.
- Verify: Search Console links report. Use the `link-building` skill when installed.
