---
description: Pick up a website project where the last session stopped.
argument-hint: ""
disable-model-invocation: true
---

Continue the website project in the current folder.

Read `.sitewright/brief.md`, `decisions.md`, `progress.md` and `assets.json`, then `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/SKILL.md`. If `.sitewright/` does not exist, read the project itself and say so. Check that the project still runs before trusting the notes.

Tell the user in a few lines: what is finished, what is next, what waits on them. Then do the next step, stopping at the approval gates in the skill. $ARGUMENTS
