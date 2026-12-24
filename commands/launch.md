---
description: Run every pre-launch check and give a clear go or no-go.
argument-hint: "[build folder or address]"
disable-model-invocation: true
---

Decide whether this site is ready to go live: $ARGUMENTS

Read `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/checks.md` and follow its "Launch check" section. The guides it names are in `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/` and the scripts in `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/`. If nothing is named above, use the project in the current folder.
