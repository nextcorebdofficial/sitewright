---
description: Check a site and list what is wrong, worst first. Changes nothing.
argument-hint: "[address or folder]"
disable-model-invocation: true
---

Audit this website: $ARGUMENTS

Read `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/checks.md` and follow its "Audit" section. The guides it names are in `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/` and the scripts in `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/`. If nothing is named above, use the project in the current folder.
