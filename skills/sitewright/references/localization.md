# Languages, scripts and regions

Decide the languages in discovery. Adding one later costs far more than leaving room for it.

## Structure
- One address per language (`/bn/`, `/en/`), each with its own `lang`, title, description and canonical, plus `hreflang` pairs including itself and `x-default`.
- Do not redirect by location or browser language. Offer a visible switcher, written in each language's own name, that keeps the visitor on the same page.
- Text lives in files, not in components. Whole sentences with named slots; never build a sentence from pieces, because word order differs.
- Use the platform for plurals, numbers, dates and money: `Intl.PluralRules`, `Intl.NumberFormat`, `Intl.DateTimeFormat`, or the framework's equivalent.

## Scripts and fonts
- Check that the font really contains the script; a missing one falls back silently. Load only the subset used, by `unicode-range`.
- Bangla, Hindi, Thai, Arabic and similar need more line height (about 1.6 to 1.8 for body text) and must never get letter spacing: it breaks joined letters. They have no capitals or italics, so show emphasis by weight or colour.
- Try the longest real words in buttons and menus. German and Finnish run long; Chinese and Japanese run short and break anywhere.
- Right to left: set `dir="rtl"` and use logical CSS (`margin-inline-start`, `text-align: start`) so the layout mirrors by itself. Mirror arrows, not logos, phone numbers or media controls.

## People and places
- Names: one full-name field, any script, no minimum of two words. Addresses: ask in the local shape; not every country has postcodes or states.
- Phone: accept spaces, a leading zero or a country code; store E.164 (`+880...`, `+1...`).
- Accept the digits people type (০১২, ٠١٢) and convert them on the server before validating.
- Store time in UTC and show it in the business's time zone, with the zone named when visitors may be elsewhere. Check which days are the weekend.
- Money: show the local symbol and its usual grouping (৳1,25,000 in Bangladesh, $125,000 in the United States).

## Search and sorting
Test site search in every language, with spelling variants. Sort names with a locale collation, not by byte.

## Translation
Machine translation is a draft. A native speaker approves headlines, prices, legal text and errors. Translate alt text, emails, error messages, the 404 page and share images too. Mark unreviewed text in the report.

## Check before finishing
Every page in every language: no leftover strings from another language, nothing clipped at 360px, the form accepts a local name, phone and address, and emails arrive in the right language.
