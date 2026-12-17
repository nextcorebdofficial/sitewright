# Existing projects

The site already works for someone. Change what was asked and keep the rest working.

1. Read the README, package files, folder tree, env example and git log. Identify stack, run command and tests.
2. Run it before changing anything and note what already fails, so old and new problems stay separate.
3. Follow the existing framework and conventions. Propose a migration only with a concrete reason, cost and rollback, and only do it when approved.
4. Work on a branch. Commit only when asked.
5. Back up or migrate reversibly before any data change. Never run destructive commands against a production database.

## Very large or unfamiliar codebases

When the project is too big to read in one go, build a map first: entry points, routes, data models, where money and permissions are decided. Tools that turn a repository into a queryable graph (for example Graphify or Understand-Anything) can help if the user already has them; do not install them without asking. Write the map into `.sitewright/notes.md` so the next session starts from it.

## By request type

- **Bug**: reproduce it, find the cause, fix the cause, add a test that would have caught it.
- **Feature**: short brief (phase 1), design within the existing UI language, build, test the neighbours.
- **Redesign**: screenshot the current site, keep URLs, content and working features, redirect any URL that must change.
- **Speed or SEO**: measure first, change, measure again, report both numbers.
- **Audit**: findings ordered by severity with file and line, what breaks and the fix. Change nothing unasked.
