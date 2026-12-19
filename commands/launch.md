---
description: Run every pre-launch check and give a clear go or no-go.
argument-hint: "[build folder or address]"
disable-model-invocation: true
---

Decide whether this site is ready to go live: $ARGUMENTS (or the project in the current folder).

Follow `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/launch.md`, `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/completeness.md` and `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/security.md`. Run the project's tests and production build, then `site_audit.py` and `browser_check.py` from `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/`.

Answer **go** or **no-go** first. Then list blockers, things the owner still has to supply, and things that can wait. Do not deploy: say what would become public, where and at what cost, and wait for a clear yes.
