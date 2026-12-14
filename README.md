<div align="center">

<img src="assets/social-preview.png" alt="Sitewright: full-stack website builder skill for Claude Code, by NextCore BD" width="100%">

# Sitewright: AI Website Builder Skill for Claude Code

**From a one-line idea to a designed, tested, deployable full-stack website.**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Status: beta](https://img.shields.io/badge/status-beta-orange.svg)](#project-status)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![GitHub stars](https://img.shields.io/github/stars/nextcorebdofficial/sitewright?style=social)](https://github.com/nextcorebdofficial/sitewright/stargazers)

[বাংলা](README.bn.md) · [Quick start](#quick-start) · [What it covers](#what-it-covers) · [FAQ](#faq) · [nextcorebd.com](https://nextcorebd.com)

</div>

Sitewright is an open-source Claude Code skill that works like a whole web team. It interviews you about your business, recommends a tech stack with running costs, designs the architecture and UI/UX, creates brand imagery in Google AI Studio (Nano Banana) through your own browser, builds the frontend and backend, reviews security, tests in a real browser and walks you through launch. Built by [NextCore BD](https://nextcorebd.com).

If it helps you, **[star the repository](https://github.com/nextcorebdofficial/sitewright)** so other people can find it.

## Why Sitewright

Asking an AI for "a website" usually gets you one page that looks like every other page, with no database, no payment checks and no tests. Sitewright makes it work the way a team would:

| Without a process | With Sitewright |
|---|---|
| Starts coding immediately | Writes a brief you approve first |
| Picks whatever stack it likes | Compares options with monthly cost |
| Generic gradient-and-glow design | Design tokens, real preview, `unslop` pass |
| Stock or invented images | A consistent brand kit and product imagery |
| "Done!" | Evidence: build, tests, browser checks, list of gaps |

## Quick start

One line inside Claude Code (2.1.275 or later):

```
/plugin install sitewright --marketplace nextcorebdofficial/sitewright
```

Or copy the skills manually.

Windows (PowerShell):

```powershell
git clone https://github.com/nextcorebdofficial/sitewright; New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null; Copy-Item -Recurse -Force .\sitewright\skills\* "$HOME\.claude\skills\"
```

macOS / Linux:

```bash
git clone https://github.com/nextcorebdofficial/sitewright && mkdir -p ~/.claude/skills && cp -r sitewright/skills/* ~/.claude/skills/
```

This overwrites skills with the same name. For the core only, copy just `skills/sitewright`.

Then, in an empty project folder:

```
/sitewright I want an online shop for my handmade leather bags
```

### Example requests

- `/sitewright A booking website for my dental clinic`
- `/sitewright Which technology should I use for a news portal?`
- `/sitewright Redesign this existing site without breaking its URLs`
- `/sitewright Audit my store for security and speed`
- `/sitewright Write a proposal and estimate for a client's website`

## How it works

```mermaid
flowchart LR
  A[Discovery] --> B[Stack and architecture] --> C[UX and UI] --> D[Brand kit and images]
  D --> E[Frontend] --> F[Backend and data] --> G[Security] --> H[Testing] --> I[Launch]
```

You approve the brief, the stack, the design, the brand kit and the deployment. It stops for anything involving money, passwords, deleting data or publishing.

## What it covers

- **Planning:** discovery, scope, success criteria, stack advice, architecture, data model
- **Design:** sitemap, user flows, UI states, design tokens, accessibility, anti-generic pass
- **Images:** brand board, logo draft, product shots, colour variants, layers, background removal, WebP optimization
- **Frontend:** responsive layouts, motion, performance, multilingual text
- **Backend:** database, APIs, authentication, roles, payments, email and SMS, admin panel
- **Integrations:** chat, maps, search, analytics, ad pixels, AI chatbots, automation, PWA
- **Quality:** security checklist, unit and end-to-end tests, browser checks, A to Z completeness sweep
- **Launch:** CI/CD, domain, DNS, SSL, email deliverability, SEO, backups, monitoring, handover
- **Business:** legal page drafts, client proposals, estimates, maintenance

### Any language, any stack

Sitewright is not tied to one framework. It detects what your project uses and works in it: JavaScript, TypeScript, Python, PHP, Ruby, Java, C#, Go, Rust and more; React, Next.js, Vue, Svelte, Angular, Laravel, Django, FastAPI, Rails, Spring, ASP.NET; WordPress and Shopify; Docker, Kubernetes, Terraform, Ansible, GitHub Actions, GitLab CI; AWS, Google Cloud, Azure, Cloudflare, Vercel or your own VPS.

### 18 kinds of optimization

| Found on Google and AI | Experience and sales | Speed |
|---|---|---|
| SEO | UX optimization | Page speed and Core Web Vitals |
| Technical SEO | Conversion rate optimization (CRO) | Code and database optimization |
| AEO (answer engines) | Landing page optimization | |
| GEO (generative engines) | A/B testing | |
| AIO (Google AI summaries) | Mobile optimization | |
| LLMO (AI brand knowledge) | Accessibility | |
| Voice search | | |
| Image and video SEO | | |
| Entity optimization | | |
| Link building | | |

Sitewright does the on-site work and measures it. Rankings and AI citations depend on search engines and competitors, so no tool can guarantee them.

### Site types with their own playbook

Online shop · restaurant · booking · SaaS · marketplace · news and blog · online courses · real estate · clinic · NGO · portfolio and company · client portal, CRM, ERP

## Included skills

| Skill | Job | Author |
|---|---|---|
| `sitewright` | Orchestrates the whole project | NextCore BD |
| `unslop` | Removes the generic AI look | Damir Sokolovsky |
| `scroll-craft` | Scroll-driven landing pages | Nate Herk |
| `copywriting`, `seo-audit`, `schema`, `ai-seo`, `link-building`, `analytics` | Copy, search and measurement | Corey Haines |

Licences and attribution: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `scroll-craft` can use a paid third-party service (kie.ai); Sitewright is instructed not to without your approval.

## Requirements

- Claude Code
- Python 3 with Pillow (`pip install pillow`) for the image scripts
- Node.js for most web stacks
- Automatic images only: the Chrome extension for Claude Code (`claude --chrome`, direct plan) and AI Studio access to a Nano Banana image model (paid API key or Google AI Pro/Ultra). Without them Sitewright writes the prompts and you add the images.

## Project status

**Beta.** The image scripts are tested. A complete end-to-end website build, including driving AI Studio through Chrome, has not been verified yet. Please [report what breaks](https://github.com/nextcorebdofficial/sitewright/issues).

## Roadmap

- [ ] Verified end-to-end example site with screenshots
- [ ] Verified AI Studio browser workflow
- [ ] More stack playbooks and regional payment guides
- [ ] Published eval results

## FAQ

**Is it free?** The skill is MIT licensed. You pay for your own Claude plan, image model access and hosting.

**Do I need to know how to code?** No. It explains decisions in plain language. You still review and approve them.

**Which stack does it use?** It recommends one for your project: Astro, Next.js, Supabase, PostgreSQL, Laravel, Django, WordPress, Shopify and others.

**Does it work in Bangla?** Yes, it replies in your language.

**Can it replace a developer?** It does much of a web team's work, but legal review, audits of sensitive data and accountability still need people.

**Is my data safe?** It is instructed to ask before risky actions. These are instructions to a model, not a sandbox, so keep permission prompts on.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## About NextCore BD

[NextCore BD](https://nextcorebd.com) is an AI automation and software development agency: AI agents, workflow automation, websites, apps and custom software. Need this done for you? [Contact us](https://nextcorebd.com/contact) or email info@nextcorebd.com.

## Licence

MIT, © NextCore BD. Bundled skills keep their own licences. Product names belong to their owners.
