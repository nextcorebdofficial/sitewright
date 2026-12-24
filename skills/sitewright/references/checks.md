# Checking, reviewing and continuing a site

People ask for these in their own words, in any language, and often vaguely: "look at my site", "is it ready?", "why does nobody find us on Google?". Pick the job from the meaning. Do not tell them to type a command, and do not ask which job they want unless two readings would lead to different work.

| They say something like | Job |
|---|---|
| "Check my site", "is everything OK?", "what is wrong with it?" | Audit |
| "Does it look good?", "it looks cheap", "rate the design" | Design review |
| "We are not on Google", "ChatGPT does not mention us" | Search |
| "Can I publish it?", "is it finished?" | Launch check |
| "Continue", "where were we?", or a project that has `.sitewright/` | Resume |

**What to check.** Use the address or folder they gave. With none, use the project in the current folder: its build output, or its production build on a local address. If there is no project either, ask for the address, and nothing else.

**Look or change?** "Check", "review" and "what is wrong" mean report only. "Fix", "improve" and "make it better" mean do the work, then measure again. When it is unclear, report first and offer the fix.

**Whose site is it?** Only the owner's own site gets `--own-site`, security probing or fixes. For anyone else's site, look at what a visitor sees.

## The scripts

All are in `scripts/` beside this skill. Start the first two together; run the browser ones after each other, because two browsers at once spoil the speed numbers.

| Script | Answers |
|---|---|
| `site_audit.py <folder or address> [--own-site]` | Are the pages built properly? Labels, alt text, broken links, leaked keys, headers |
| `site_sweep.py <address> [--facts file]` | Is every page in the sitemap sound? Repeated titles, canonicals, share images, outside links, claims that need proof |
| `browser_check.py <folder or address>` | How does it look and load? Contrast, focus, layout jumps, screenshots |
| `use_check.py <address> [--paths contact,pricing] [--facts file]` | Can people use it? Seven widths, landscape, 200% zoom, phone menu, tap areas, contact links, missing page |

`FAIL` must be fixed. `WARN` is fixed or explained. `READ` is not an error: a person has to judge it, for example whether "500+ clients" is true.

Without a shell, Python or Playwright, say which checks could not run, use the browser or fetch tools you have, and never present a guess as a measurement. Ask before installing anything.

**Check the checker.** Look at the page before reporting a finding. Known false alarms: `site_audit.py` reads HTML without JavaScript, so on a React or Vue site it can miss a section that a link jumps to; a link that times out may only be unreachable from this network.

## The owner's facts

When the owner has told you the right phone, email or a rule ("never mention prices", "we do not make apps"), save it as `.sitewright/facts.json` and pass it with `--facts`. Every key is optional.

```json
{
  "phones": ["15551234567"],
  "emails": ["hello@shop.example"],
  "never_link": ["old-shop.example"],
  "watch": { "a discount we no longer give": "\\b20% off\\b" }
}
```

A wrong phone, email or forbidden link becomes a FAIL. `watch` holds a label and a regular expression; matches are listed to read. Never put passwords or keys in this file.

## Audit

1. Run all four scripts and open the screenshots.
2. With source code at hand, go through `security.md`, and `existing-projects.md` for the code itself.
3. Change nothing. Report what stops or harms a visitor, then what costs sales or search traffic, then polish. For each finding: the place, why it matters in plain words, the fix.
4. End with the summary lines, what was not checked, and the one fix to do first.

## Design review

Read `design-review.md`. Look at every screenshot. Name the mode, score the ten lines with one sentence of evidence each, give the total out of 40 and the three weakest lines with a concrete fix. Be honest about a low score. Change nothing until the user agrees.

## Search

Read `optimize-search.md` and `seo-content.md`. Measure with `site_audit.py` and `site_sweep.py`, list findings by impact, fix what is in the project's code if a fix was asked for, and write missing files with `seo_files.py`. Ask the owner which AI crawlers to allow. Measure again, show before and after, and promise no ranking.

## Launch check

Follow `launch.md`, `completeness.md` and `security.md`. Run the project's tests and production build, then all four scripts. Answer **go** or **no-go** first. Then list blockers, what the owner still has to supply, and what can wait. Do not deploy: say what would become public, where and at what cost, and wait for a clear yes.

## Resume

Read `.sitewright/` (`brief.md`, `decisions.md`, `progress.md`, `assets.json`), or the project itself if that folder does not exist, and say which. Check that the project still runs before trusting the notes. Tell the user in a few lines what is finished, what is next and what waits on them. Then do the next step, stopping at the approval gates.
