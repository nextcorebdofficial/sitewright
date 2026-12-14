# Testing and quality

## Automated

1. Type check, lint and production build with no errors.
2. Unit tests for business rules: prices, discounts, stock, permissions, order states.
3. Integration tests for API handlers, including refused and invalid requests.
4. End-to-end tests (Playwright) for each success criterion in the brief.

## In a real browser

Run the production build and, at 360, 768 and 1280px:

- walk every page and primary flow, clicking as a visitor would;
- read the console and network log: no errors, no 404s;
- tab through with the keyboard;
- force empty, error and slow states;
- try long names, Bangla or other scripts, zero and huge quantities, double clicks, back button, reload mid-flow;
- turn on reduced motion;
- screenshot and compare with the approved design.

Run Lighthouse or equivalent and report the real numbers.

## The gate

Each success criterion from `brief.md` gets pass, fail or not checked, with the evidence. Fix failures and rerun the affected checks. A test is never weakened or deleted to make it pass without telling the user.
