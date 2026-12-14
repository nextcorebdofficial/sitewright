<div align="center">

<img src="assets/banner.webp" alt="Sitewright, the website builder skill for Claude Code by NextCore BD" width="100%">

# Sitewright: website builder skill for Claude Code

**Describe the website you need. Sitewright plans it, designs it, builds it and checks it.**

[![Free to use, not for sale](https://img.shields.io/badge/License-Free_to_use%2C_not_for_sale-green.svg)](LICENSE)
[![Status: beta](https://img.shields.io/badge/status-beta-orange.svg)](#project-status)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![GitHub stars](https://img.shields.io/github/stars/nextcorebdofficial/sitewright?style=social)](https://github.com/nextcorebdofficial/sitewright/stargazers)

[Install](#install) · [What it does](#what-it-does) · [FAQ](#faq) · [nextcorebd.com](https://nextcorebd.com)

</div>

## Install

One line inside Claude Code (2.1.275 or later):

```
/plugin install sitewright --marketplace nextcorebdofficial/sitewright
```

Then, in an empty folder:

```
/sitewright:sitewright I want an online shop for my handmade leather bags
```

## Things you can ask

- A booking website for my dental clinic
- Which technology should I use for a news portal?
- Redesign this site without breaking its URLs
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
- Python 3 with Pillow (`pip install pillow`) for the image scripts
- Node.js for most web stacks
- For automatic images: the Chrome extension for Claude Code (`claude --chrome`) and a Google AI Studio, ChatGPT or Gemini account that can make images. Without them you get the prompts and add the images yourself.

## Project status

**Beta.** The image scripts are tested and the plugin installs. We have not yet run a full website build from start to finish with it, including image generation in the browser. Please [tell us what breaks](https://github.com/nextcorebdofficial/sitewright/issues).

- [ ] A finished example site with screenshots
- [ ] A recorded run of the browser image workflow
- [ ] More stack playbooks and regional payment guides
- [ ] Published test results

## FAQ

**Is it free?** Yes. You pay for your own Claude plan, image tool and hosting.

**Can I sell it?** No. You can use, study and change it, but you cannot sell Sitewright or a paid service that is mainly Sitewright. Websites you build with it are yours, and you can charge clients for them.

**Do I need to code?** No. It explains decisions in plain language and you approve them.

**Which languages does it work in?** It replies in the language you write in.

**Can it replace a developer?** It does a lot of a web team's work. Legal review, audits of sensitive data and responsibility for the result still need people.

**Is my data safe?** It is told to ask before risky actions. Those are instructions to a model and not a sandbox, so keep permission prompts on.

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

## About NextCore BD

[NextCore BD](https://nextcorebd.com) is an AI automation and software agency. We make AI agents, workflow automation, websites, apps and custom software. If you want this done for you, [contact us](https://nextcorebd.com/contact) or write to info@nextcorebd.com.

## Licence

[MIT with the Commons Clause](LICENSE), © NextCore BD: free to use, not for sale. Helper skills keep their own licences. Product names belong to their owners.

---

If Sitewright saves you time, **[give it a star](https://github.com/nextcorebdofficial/sitewright)** so others can find it.
