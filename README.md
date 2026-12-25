<div align="center">

<img src="assets/banner.webp" alt="Sitewright by NextCore BD: three demo websites it built, and the checks they passed" width="100%">

# Sitewright: website builder skill for Claude Code

**Describe the website you need. Sitewright plans it, designs it, builds it and checks it.**

[![Checks](https://github.com/nextcorebdofficial/sitewright/actions/workflows/checks.yml/badge.svg)](https://github.com/nextcorebdofficial/sitewright/actions/workflows/checks.yml)
[![Latest release](https://img.shields.io/github/v/release/nextcorebdofficial/sitewright)](https://github.com/nextcorebdofficial/sitewright/releases/latest)
[![Live demo](https://img.shields.io/badge/live-demo-ff6b3d.svg)](https://nextcorebdofficial.github.io/sitewright/demo/)
[![Free to use, not for sale](https://img.shields.io/badge/License-Free_to_use%2C_not_for_sale-green.svg)](LICENSE)
[![Status: beta](https://img.shields.io/badge/status-beta-orange.svg)](#project-status)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![GitHub stars](https://img.shields.io/github/stars/nextcorebdofficial/sitewright?style=social)](https://github.com/nextcorebdofficial/sitewright/stargazers)

[**Live demo**](https://nextcorebdofficial.github.io/sitewright/demo/) · [Install](#install) · [What it does](#what-it-does) · [Website](https://nextcorebdofficial.github.io/sitewright/) · [FAQ](#faq) · [nextcorebd.com](https://nextcorebd.com)

</div>

## Install

One line inside Claude Code (2.1.275 or later):

```
/plugin install sitewright --marketplace nextcorebdofficial/sitewright
```

Then say what you want, in your own words and your own language:

> I want an online shop for my handmade leather bags

There is nothing to memorise. If it does not start by itself, begin with `/sitewright:sitewright`.

For Cursor, Codex and other agents that read skills:

```
npx skills add nextcorebdofficial/sitewright
```

## Just say it

| You say | What happens |
|---|---|
| "Make a website for my clinic, patients should book online" | A short brief for you to approve, then design, build, tests |
| "Check my site: https://..." | What is wrong, worst first. Nothing is changed |
| "Does my site look good?" | A score out of 40 from real screenshots, with the weakest points |
| "Why are we not on Google?" | What keeps the site out of search and AI answers, and the fixes |
| "Can I publish it now?" | Go or no-go, with what is missing |
| "My site is down" or "someone hacked it" | Which step fails, what to do first, and what not to touch |
| "It is slow" | Measured load time, the biggest cause fixed first, the numbers before and after |
| "Our phone number changed" | Every place it appears is found and updated |
| "Continue" | Picks up where the last session stopped |

Prefer commands? The plugin has shortcuts for the same jobs: `/sitewright:audit`, `/sitewright:review-design`, `/sitewright:seo`, `/sitewright:launch` and `/sitewright:resume`.

## See sites made this way

| [![Bakery pre-order demo](assets/demo-bakery.webp)](https://nextcorebdofficial.github.io/sitewright/demo/) | [![Pottery shop demo](assets/demo-shop.webp)](https://nextcorebdofficial.github.io/sitewright/shop/) | [![Dental booking demo](assets/demo-clinic.webp)](https://nextcorebdofficial.github.io/sitewright/clinic/) |
|---|---|---|
| **Morning Crust**, bakery pre-orders. Prices set on the server, pickup slots, baker's order list. [Open](https://nextcorebdofficial.github.io/sitewright/demo/) · [Code](examples/bakery-demo) | **Fern & Kiln**, pottery shop. Stock held at checkout, signed test payments, no card data. [Open](https://nextcorebdofficial.github.io/sitewright/shop/) · [Code](examples/shop-demo) | **Brightwell Dental**, appointments. Real free times, no double booking, cancel by code. [Open](https://nextcorebdofficial.github.io/sitewright/clinic/) · [Code](examples/clinic-demo) |

All three businesses are made up. Each has a FastAPI and SQLite backend with tests. The hosted copies have no server, so they run in demo mode and send nothing.

## The launch checks

Before calling a site finished, Sitewright checks it with its own scripts. They work on any stack, and one command runs them all:

```bash
python skills/sitewright/scripts/check_site.py https://your-site.example
```

It saves a report and compares it with the last run, so you see what is fixed and what is new. If the site does not open, it says whether the name, the connection, the certificate or the server is at fault. These are the parts:

**`site_audit.py`** reads the files and needs only Python. It fails on broken links and files, secret keys left in public code, private files about to be published, buttons and fields without a name, images without alt text, phone links without a number, forms that send without encryption, invalid structured data and leftover placeholder text. It warns about missing search and sharing tags, repeated titles, heavy files, missing security headers and stock phrases.

**`browser_check.py`** opens the pages in your installed Chrome or Edge at phone, tablet and desktop width and saves screenshots. It finds sideways scroll, stretched or broken images, faint text, tiny tap targets, keyboard focus you cannot see, console errors, content that jumps while loading, and pages that are empty without JavaScript. When we first ran it on our own demos it found a layout jump and form text that made iPhones zoom; both are fixed.

**`site_sweep.py`** reads every page in the sitemap of a live site. It finds repeated titles, wrong canonical links, broken links inside and outside, share images of the wrong size, and lists claims such as "500+ clients" for you to verify.

**`use_check.py`** uses a live site like a visitor: seven screen widths, landscape, 200% zoom, the phone menu, a missing page, buttons that do nothing when pressed, and the real press area of small buttons. It blocks everything that would send data, so no form is submitted. On our own agency site it found a cookie banner cut off on small phones.

Firefox and Safari's engine are tried too once you run `python -m playwright install firefox webkit`. Our three demos pass in Chrome, Edge, Firefox and that engine on every push. A real iPhone is still worth a look by hand.

**Your own rules.** Tell it your right phone number, email or things the site must never say. Sitewright keeps them in `.sitewright/facts.json` and the checks hold every page to them.

## Tools you can run on their own

All are in `skills/sitewright/scripts/`.

| Script | What it does | Needs |
|---|---|---|
| `check_site.py <folder or URL>` | All the checks above in one go, compared with the last run | Python; Playwright and Chrome or Edge for the browser parts |
| `site_audit.py <folder or URL>` | The file check above | Python |
| `browser_check.py <folder or URL>` | The browser check above | Python, Playwright, Chrome or Edge |
| `site_sweep.py <URL>` | The check of every page above | Python |
| `use_check.py <URL>` | The visitor check above | Python, Playwright, Chrome or Edge |
| `seo_files.py <folder> <address>` | Writes `sitemap.xml`, `robots.txt` and `llms.txt` | Python |
| `extract_tokens.py <URL>` | Lists the colours, fonts and corner radii a page uses | Python |
| `slice_sheet.py`, `process_images.py`, `check_images.py` | Cut product sheets, remove backgrounds, make WebP, check files | Python, Pillow |

No brand yet? Sitewright starts from [eight design directions](skills/sitewright/references/design-directions.md) whose text and button colours pass WCAG AA.

## Works with

Claude Code (as a plugin or a skill), the Claude apps (upload the release file), and agents that read `SKILL.md` such as Cursor and Codex through `npx skills add`. We build and check it in Claude Code; the other agents are not yet tested by us.

## Things you can ask

- A booking website for my dental clinic
- Which technology should I use for a news portal?
- Redesign this site without breaking its URLs
- Our phone number changed, find every place it is wrong
- My WooCommerce store is slow, find out why
- Move this WordPress blog to a static site
- Audit my store for security problems
- Write a proposal and estimate for a client's website

## Why we made it

Ask for "a website" in one line and you usually get one generic page with no database, no payment checks and no tests. We build websites at [NextCore BD](https://nextcorebd.com), so we wrote down the order a web team works in and turned it into a skill.

| One-line request | With Sitewright |
|---|---|
| Code starts immediately | You approve a short brief first |
| Any stack will do | Options compared, with monthly cost |
| Gradient-and-glow design | Design tokens and a real preview you approve |
| Stock or invented images | A brand kit and product images made for you |
| "Done!" | Build, tests, browser checks and a list of what is missing |

## How it works

```mermaid
flowchart LR
  A[Discovery] --> B[Stack and architecture] --> C[UX and UI] --> D[Brand and images]
  D --> E[Frontend] --> F[Backend and data] --> G[Security] --> H[Testing] --> I[Launch]
```

It stops for your approval at the brief, the stack, the design, the brand kit and the deployment, and before anything that involves money, passwords, deleted data or publishing.

## What it does

| Area | Work |
|---|---|
| Planning | Discovery, scope, stack advice, architecture, data model |
| Design | Sitemap, user flows, UI states, design tokens, accessibility |
| Images | Made in your own browser with Google AI Studio, ChatGPT or Gemini; brand board, product shots, background removal, layered animation |
| Frontend | Responsive layouts, motion, performance, multilingual text |
| Backend | Database, APIs, login and roles, payments, email and SMS, admin panel |
| CMS | WordPress, WooCommerce, Shopify, Magento, Drupal, Joomla, Ghost, Webflow, Wix, headless CMSs, migrations |
| Existing sites | Fixes, redesigns, upgrades, reverse engineering |
| Quality | Security checklist, unit and end-to-end tests, browser checks, a final completeness pass |
| Launch | CI/CD, domain, DNS, SSL, email delivery, backups, monitoring, handover |
| Low budget | A guide to free tiers for hosting, database, email, analytics and more |
| Business | Legal page drafts, client proposals, estimates, maintenance plans |

### Any language, any stack

Sitewright reads what your project already uses and works in it: JavaScript, TypeScript, Python, PHP, Ruby, Java, C#, Go, Rust and others. That includes React, Next.js, Vue, Svelte, Angular, Laravel, Django, FastAPI, Rails, Spring and ASP.NET, along with Docker, Kubernetes, Terraform, Ansible, GitHub Actions and GitLab CI on AWS, Google Cloud, Azure, Cloudflare, Vercel or your own server.

### 18 kinds of optimization

| Search and AI answers | Visitors and sales | Speed |
|---|---|---|
| SEO | UX | Page speed and Core Web Vitals |
| Technical SEO | Conversion rate (CRO) | Code and database |
| AEO (answer engines) | Landing pages | |
| GEO (generative engines) | A/B testing | |
| AIO (Google AI summaries) | Mobile | |
| LLMO (what AI knows about your brand) | Accessibility | |
| Voice search | | |
| Image and video SEO | | |
| Entity optimization | | |
| Link building | | |

It does the work on your site and measures it. Rankings and AI citations also depend on search engines and competitors, so nobody can promise them.

Separate playbooks cover online shops, restaurants, bookings, SaaS, marketplaces, news sites, courses, real estate, clinics, NGOs, company sites and CRM or ERP portals.

## Use it in the Claude apps

On claude.ai or the Claude desktop app, download `sitewright.skill` from the [latest release](https://github.com/nextcorebdofficial/sitewright/releases/latest) and upload it where you manage your skills. Skills need code execution turned on. Browser image generation and running your project locally need Claude Code.

## Install without the plugin

Windows (PowerShell):

```powershell
git clone https://github.com/nextcorebdofficial/sitewright; New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null; Copy-Item -Recurse -Force .\sitewright\skills\* "$HOME\.claude\skills\"
```

macOS or Linux:

```bash
git clone https://github.com/nextcorebdofficial/sitewright && mkdir -p ~/.claude/skills && cp -r sitewright/skills/* ~/.claude/skills/
```

Installed this way, the command is `/sitewright`. Copying replaces skills that have the same name. For the core only, copy `skills/sitewright`.

## Requirements

- Claude Code
- Python 3 with Pillow (`pip install pillow`) for the image scripts and Playwright (`pip install playwright`) for the browser check
- Node.js for most web stacks
- For automatic images: the Chrome extension for Claude Code (`claude --chrome`) and a Google AI Studio, ChatGPT or Gemini account that can make images. Without them you get the prompts and add the images yourself.

## Project status

**Beta.** The scripts and the three demos are tested on every push and the plugin installs. The demos were built by following the skill's phases, with images generated in ChatGPT through the browser. Google AI Studio and Gemini each made a test image the same way, but no whole site yet. Please [tell us what breaks](https://github.com/nextcorebdofficial/sitewright/issues).

- [x] A finished example site with screenshots
- [x] More example sites (shop with test payments, clinic booking)
- [ ] A recorded run of the browser image workflow
- [x] Payment guides for Stripe, bKash, SSLCommerz and cash on delivery
- [ ] More stack playbooks
- [ ] Published test results for the skill itself

## FAQ

**Is it free?** Yes. You pay for your own Claude plan, image tool and hosting.

**Can I sell it?** No. You can use, study and change it, but you cannot sell Sitewright or a paid service that is mainly Sitewright. Websites you build with it are yours, and you can charge clients for them.

**Do I need to code or learn commands?** No. Say what you want in plain words. It explains decisions and you approve them.

**Which languages does it work in?** It replies in the language you write in.

**Can it replace a developer?** It does a lot of a web team's work. Legal review, audits of sensitive data and responsibility for the result still need people.

**Is my data safe?** It is told to ask before risky actions. Those are instructions to a model and not a sandbox, so keep permission prompts on.

## What it runs and sends

- Sitewright's scripts run on your computer and have no telemetry. `site_audit.py`, `browser_check.py`, `use_check.py` and `extract_tokens.py` open only the address you give, pages on the same site and the files those pages load. `site_sweep.py` also asks each outside link on those pages whether it still works. `site_audit.py --own-site` also asks for a few files that should not be public; use it on your own site only.
- For images it works in your own browser, so your prompts go to the image tool you choose, under your account. It asks before the first one.
- It does not sign in, pay, accept terms or deploy without your yes.
- `npx skills add` is a third-party installer with its own telemetry. Set `DISABLE_TELEMETRY=1` to turn that off.
- Some helper skills have their own scripts and services; read them before use.

## What is in the box

`sitewright` is our skill and runs the project. We added some good open-source skills as helpers, unchanged, under their own licences:

| Helper | Used for | By |
|---|---|---|
| [unslop](https://heydamir.design/unslop) | Removing the generic AI look | Damir Sokolovsky |
| [scroll-craft](https://github.com/nateherkai/scroll-craft) | Scroll-driven landing pages | Nate Herk |
| [copywriting, seo-audit, schema, ai-seo, link-building, analytics](https://github.com/coreyhaines31/marketingskills) | Copy, search, measurement | Corey Haines |
| [replica pack](https://github.com/Jakeschincariol/replica-skill) | Rebuilding an existing product with new code | Jake Schincariol |
| [humanizer](https://github.com/blader/humanizer) | Plain, natural writing | Siqi Chen |

Details are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `scroll-craft` can call a paid service (kie.ai); Sitewright is told not to without your approval.

## Tools that pair well with it

Not bundled, installed separately, and none of them are needed. Each is a different kind of tool with its own licence.

| Tool | What it does |
|---|---|
| [claude-mem](https://github.com/thedotmack/claude-mem) | Keeps context between sessions, useful on long projects |
| [Headroom](https://github.com/chopratejas/headroom) | Compresses tool output to save tokens |
| [OmniRoute](https://github.com/diegosouzapw/OmniRoute) | One endpoint in front of many model providers |
| [task-observer](https://github.com/rebelytics/one-skill-to-rule-them-all) | Suggests improvements to your skills from how you use them |
| [Graphify](https://github.com/Graphify-Labs/graphify), [Understand-Anything](https://github.com/KnowifyLab/Understand-Anything) | Turn a large inherited codebase into a map before changing it |

## About NextCore BD

[NextCore BD](https://nextcorebd.com) is an AI automation and software agency. We make AI agents, workflow automation, websites, apps and custom software. If you want this done for you, [contact us](https://nextcorebd.com/contact) or write to info@nextcorebd.com.

## Licence

[MIT with the Commons Clause](LICENSE), © NextCore BD: free to use, not for sale. Helper skills keep their own licences. Product names belong to their owners.

---

If Sitewright saves you time, **[give it a star](https://github.com/nextcorebdofficial/sitewright)** so others can find it.
