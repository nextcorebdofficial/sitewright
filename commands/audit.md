---
description: Check a site and list what is wrong, worst first. Changes nothing.
argument-hint: "[address or folder]"
disable-model-invocation: true
---

Audit this website: $ARGUMENTS

If nothing is named, use the project in the current folder: find its build output, or start its production build and use the local address.

1. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/site_audit.py" <target>`. Add `--own-site` only if the user runs that site.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/sitewright/scripts/browser_check.py" <target>` and open the screenshots. If Playwright is missing, ask before installing it, or check the pages with the browser tools you have.
3. With source code at hand, go through `${CLAUDE_PLUGIN_ROOT}/skills/sitewright/references/security.md`. Never probe a site the user does not run.
4. Change nothing. Report in the user's language: what would stop or harm a visitor, then what costs sales or search traffic, then polish. For each finding give the place, why it matters in plain words and the fix. End with both summary lines, what was not checked, and the one fix to do first.
