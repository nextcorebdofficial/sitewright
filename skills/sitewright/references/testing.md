# Testing and quality

## Automated

1. Type check, lint and production build with no errors.
2. Unit tests for business rules: prices, discounts, stock, permissions, order states.
3. Integration tests for API handlers, including refused and invalid requests.
4. End-to-end tests (Playwright) for each success criterion in the brief.

## In a real browser

Run the production build, then let the script measure what reading the code cannot show:

```
python <skill>/scripts/browser_check.py <build folder or http://localhost:port>
```

It needs `pip install playwright` and uses the installed Chrome or Edge. It reports sideways scroll, broken or stretched images, faint text, small tap targets, invisible focus, console errors, failed requests, layout shift and pages that are empty without JavaScript, and saves screenshots. `scripts/check_site.py` runs this together with the other checks and compares with the last run; use it before saying a phase is done. Fix every FAIL, explain or fix each WARN, and **open the screenshots and look at them**. It only opens pages; it does not submit anything. If Playwright cannot be installed, do the same checks with the browser tools you have.

Then by hand, at 360, 768 and 1280px:

- walk every page and primary flow, clicking as a visitor would;
- read the console and network log: no errors, no 404s;
- tab through with the keyboard;
- force empty, error and slow states;
- try long names, Bangla or other scripts, zero and huge quantities, double clicks, back button, reload mid-flow;
- turn on reduced motion;
- screenshot and compare with the approved design.

Run Lighthouse or equivalent on public pages and report the real numbers. A server-rendered app (Next.js, Laravel, Django, WordPress) has no folder of HTML: start the production build and give both scripts its local address.

## The gate

Each success criterion from `brief.md` gets pass, fail or not checked, with the evidence. Fix failures and rerun the affected checks. A test is never weakened or deleted to make it pass without telling the user.
