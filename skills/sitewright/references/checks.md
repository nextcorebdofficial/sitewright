# Checking, reviewing and continuing a site

People ask for these in their own words, in any language, and often vaguely: "look at my site", "is it ready?", "why does nobody find us on Google?". Pick the job from the meaning. Do not tell them to type a command, and do not ask which job they want unless two readings would lead to different work.

| They say something like | Job |
|---|---|
| "Check my site", "is everything OK?", "what is wrong with it?" | Audit |
| "Does it look good?", "it looks cheap", "rate the design" | Design review |
| "We are not on Google", "ChatGPT does not mention us" | Search |
| "Can I publish it?", "is it finished?" | Launch check |
| "My site is down", "it shows an error", "someone hacked it" | Emergency |
| "It is slow", "it takes ages to open" | Speed |
| "Change the phone number", "add a photo", "new opening hours" | Small change |
| "Continue", "where were we?", or a project that has `.sitewright/` | Resume |

**What to check.** Use the address or folder they gave. With none, use the project in the current folder: its build output, or its production build on a local address. If there is no project either, ask for the address, and nothing else.

**Look or change?** "Check", "review" and "what is wrong" mean report only. "Fix", "improve" and "make it better" mean do the work, then measure again. When it is unclear, report first and offer the fix.

**Whose site is it?** Only the owner's own site gets `--own-site`, security probing or fixes. For anyone else's site, look at what a visitor sees.

## The scripts

One command runs everything that fits the target and sorts the findings:

```
python <skill>/scripts/check_site.py <address or built folder> [--own-site] [--paths contact,pricing]
```

It saves `.sitewright/check.md` and compares with the last run, so after a fix it says what is gone and what is new. It uses `.sitewright/facts.json` when that exists. Allow a few minutes on a large site. If the site does not open at all, it says which step fails: name, connection, certificate or server.

The parts also run alone, which is quicker while fixing one thing:

| Script | Answers |
|---|---|
| `site_audit.py <folder or address> [--own-site]` | Are the pages built properly? Labels, alt text, dead links, unsafe forms, leaked keys, headers |
| `site_sweep.py <address> [--facts file]` | Is every page in the sitemap sound? Repeated titles, canonicals, share images, outside links, claims that need proof |
| `browser_check.py <folder or address>` | How does it look and load? Contrast, focus, layout jumps, screenshots |
| `use_check.py <address> [--paths contact,pricing] [--facts file]` | Can people use it? Seven widths, landscape, 200% zoom, phone menu, buttons that do nothing, tap areas, contact links, missing page, other browsers |

`FAIL` must be fixed. `WARN` is fixed or explained. `READ` is not an error: a person has to judge it, for example whether "500+ clients" is true.

Without a shell, Python or Playwright, say which checks could not run, use the browser or fetch tools you have, and never present a guess as a measurement. Ask before installing anything.

**Check the checker.** Look at the page before reporting a finding. Known false alarms: `site_audit.py` reads HTML without JavaScript, so on a React or Vue site it can miss a section that a link jumps to; a link that times out may only be unreachable from this network; a button reported as doing nothing may copy text or already be chosen, so press it yourself.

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

1. Run `check_site.py` and open the screenshots.
2. With source code at hand, go through `security.md`, and `existing-projects.md` for the code itself.
3. Change nothing. Report what stops or harms a visitor, then what costs sales or search traffic, then polish. For each finding: the place, why it matters in plain words, the fix.
4. End with the summary lines, what was not checked, and the one fix to do first.

## Design review

Read `design-review.md`. Look at every screenshot. Name the mode, score the ten lines with one sentence of evidence each, give the total out of 40 and the three weakest lines with a concrete fix. Be honest about a low score. Change nothing until the user agrees.

## Search

Read `optimize-search.md` and `seo-content.md`. Measure with `check_site.py`, list findings by impact, fix what is in the project's code if a fix was asked for, and write missing files with `seo_files.py`. Ask the owner which AI crawlers to allow. Measure again, show before and after, and promise no ranking.

## Launch check

Follow `launch.md`, `completeness.md` and `security.md`. Run the project's tests and production build, then `check_site.py` on the build. Answer **go** or **no-go** first. Then list blockers, what the owner still has to supply, and what can wait. Do not deploy: say what would become public, where and at what cost, and wait for a clear yes.

## Emergency

The owner is losing customers and cannot read an essay now. The first reply fits on one phone screen, about 150 words: what is probably wrong in one or two plain sentences, the two or three things to do now in order, a message they can forward to their developer or host, and the one fact you need, usually the address. Keep everything else (causes, cleaning up, prevention) for the next reply, and say that it follows.

For example, to "customers land on a casino page, should I delete everything?":

> Please don't delete anything yet: the files show how they got in, and without that it happens again. This looks like a break-in, and it often shows only to visitors from Google or on phones.
>
> Now, in this order: 1. Ask your host for a full copy of the site and database, and for a maintenance page. 2. From a clean computer, change the passwords of hosting, WordPress, database and email.
>
> To your host: "Our site was hacked and redirects visitors. Please save a full copy with logs, put up a maintenance page, and tell me the date of your oldest backup."
>
> What is the address? I will look from outside. After that we find the way in and clean the site, step by step.

No menus to click through, file names or tables in this first reply; the host's support can do these steps for someone who cannot.

**Down or showing an error.** Run `check_site.py` on the address; its first lines name the step that fails.

| Step that fails | Look at, in this order |
|---|---|
| The name leads nowhere | Domain expired or unpaid, DNS records or name servers changed, spelling |
| Nothing answers | Hosting unpaid, suspended or over its limit; server off; DNS still points at the old server |
| Certificate refused | Renewal failed; the name is not on the certificate |
| 500, 502, blank page | The last deploy, a missing environment variable, the database. Read the server log before guessing |
| It opens for you | Ask what they see, on which device and network. It may be their connection, a cached page or one region |

Ask what changed last: most outages follow a deploy, a plugin update, a DNS edit or a missed payment. If a deploy caused it, going back to the previous version is usually the fastest cure; propose it and wait for a yes. Going back to older code keeps the data. Restoring a backup does not: every order, booking and message since that backup is lost, so say this each time you mention a backup, and save a copy of the current database first. Payments and logins at the registrar or host are the owner's to do: say exactly where to look.

**Hacked** (strange pages, redirects, ads, unknown users, a browser or Google warning). A redirect that only visitors from Google or on phones see is a common sign, so the owner may find nothing wrong. The first reply covers steps 1 to 3; the rest is your work, or their developer's, step by step after that.

1. Do not delete anything yet. Keep a copy of the files, database and logs, so the way in can be found.
2. Ask the owner's yes to put up a maintenance page if visitors are being harmed.
3. The owner changes the passwords of hosting, domain, CMS admins, database and email, from a clean device, and signs out all sessions. Replace every API key the site held.
4. Find the way in: outdated plugins or packages, unknown admin users, recently changed files, scheduled jobs, code in uploads or in the database.
5. Restore from a backup older than the break-in or reinstall core, theme and plugins from their official source, then update everything. Removing only the visible bad code usually brings it back.
6. Check with `check_site.py`, look at Security issues in Search Console, and ask for a review there if the site was flagged.
7. If customer data may have been read, say so plainly: the owner may have to inform people or an authority within days, and needs a professional's advice.

Afterwards write down the cause, and set up what would have caught it: an uptime check, automatic backups, updates.

## Speed

Measure before touching anything: `browser_check.py` gives load time and page weight per width. Read section 17 onwards in `optimize-experience.md`. The usual causes, most common first: huge images, too many third-party scripts, a slow server answer, heavy JavaScript, fonts. Fix the largest one, measure again, and give both numbers. Say these are numbers from this computer, not from real visitors.

## Small change

Do it without a plan or an interview. Find every place the old value appears, because a phone number is often in the header, footer, contact page, links, structured data and a translation. Change them all, update `facts.json`, check the page on a phone width, and say where it changed. If it goes live by a deploy, ask first.

## Resume

Read `.sitewright/` (`brief.md`, `decisions.md`, `progress.md`, `assets.json`), or the project itself if that folder does not exist, and say which. Check that the project still runs before trusting the notes. Tell the user in a few lines what is finished, what is next and what waits on them. Then do the next step, stopping at the approval gates.
