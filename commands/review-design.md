---
description: Score the design of a site from real screenshots and name the weakest points.
argument-hint: "[address or folder]"
disable-model-invocation: true
---

Review the design of: $ARGUMENTS (or the project in the current folder).

Read `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/design-review.md`. Take screenshots with `python "${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/browser_check.py" <target>`, or the browser tools you have, and look at every one.

Name the mode, score the ten lines with one sentence of evidence each, give the total out of 40 and the three weakest lines with a concrete fix. Be honest about a low score. Change nothing until the user agrees.
