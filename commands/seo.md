---
description: Find and fix what keeps a site out of search results and AI answers.
argument-hint: "[address or folder]"
disable-model-invocation: true
---

Improve how this site is found in search engines and AI answers: $ARGUMENTS (or the project in the current folder).

Read `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/optimize-search.md` and `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/seo-content.md`. Measure first with `python "${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/site_audit.py" <target>`. List findings by impact. Fix what is in the project's code and was asked for; for a site you can only view, report. Write missing files with `python "${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/seo_files.py" <build folder> <address>`, and ask the owner which AI crawlers to allow. Measure again, show before and after, and promise no ranking.
