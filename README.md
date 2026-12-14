# Sitewright

A Claude Code skill that works like a web team: it interviews you, recommends a stack, designs the architecture and UI, makes brand imagery in Google AI Studio through your own browser, builds the frontend and backend, checks security, tests, and helps you launch.

> **Status: beta.** The image processing scripts are tested. A complete end-to-end website run, including driving AI Studio through Chrome, has not been verified yet.

## Install

Copy the folders inside `skills/` into your Claude Code skills folder.

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null; Copy-Item -Recurse -Force .\skills\* "$HOME\.claude\skills\"
```

macOS / Linux:

```bash
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/
```

This overwrites skills with the same name that you already have. To install only the core, copy just `skills/sitewright`.

## Use

```
/sitewright I want an online shop for my handmade leather bags
```

Or simply describe the website you need, or ask which technology it should use.

## Requirements

- Claude Code
- Python 3 with Pillow (`pip install pillow`) for the image scripts
- Node.js for most web stacks
- For automatic images: the Claude in Chrome extension, `claude --chrome`, a direct Anthropic plan, and AI Studio access to a Nano Banana image model (paid API key or Google AI Pro/Ultra). Without these, Sitewright writes the prompts and you add the images yourself.

## What is inside

| Skill | Job |
|---|---|
| `sitewright` | The orchestrator: nine phases with approval gates |
| `unslop` | Removes the generic AI look from the UI |
| `scroll-craft` | Scroll-driven landing pages |
| `copywriting` | Page copy |
| `seo-audit`, `schema`, `ai-seo` | Search visibility |
| `analytics` | Measurement |

All but `sitewright` are other authors' work, included under their licences: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `scroll-craft` can use a paid third-party service (kie.ai); Sitewright is instructed not to without your approval.

## Safety

Sitewright is instructed to ask before spending money, creating accounts, entering credentials, deleting data or deploying. These are instructions to a model, not a sandbox: keep your permission prompts on and review what it does.

## বাংলায়

এটি Claude Code-এর একটি স্কিল, যা ওয়েবসাইট বানানোর পুরো কাজ করে: আপনার চাহিদা বোঝা, টেকনোলজি সাজেস্ট করা, আর্কিটেকচার ও ডিজাইন, Google AI Studio দিয়ে ছবি, ফ্রন্টএন্ড ও ব্যাকএন্ড, সিকিউরিটি, টেস্টিং এবং লঞ্চ। ইনস্টল করে `/sitewright` লিখে বলুন কী ধরনের ওয়েবসাইট চান।

## Credits

Created by NextCore BD.

Not affiliated with or endorsed by Anthropic or Google. Product names belong to their owners.

## Licence

MIT for the `sitewright` skill and this repository's own files. Bundled skills keep their own licences.
