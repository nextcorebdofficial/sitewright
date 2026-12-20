# Design review and polish

Use this after the design preview is approved and again before launch. The aim is a site that looks chosen, not generated, and that holds up for real visitors. Look at rendered pages at 360, 768 and 1280px; reading the CSS is not a review. `scripts/browser_check.py <folder or address>` takes the screenshots and measures contrast, overflow, tap targets and focus; the score below needs your eyes.

## Pick the mode first

The surface decides how bold to be. Write the mode in `brief.md`.

| Mode | The visitor is | Lead with | Ambition shows as |
|---|---|---|---|
| Persuade | deciding whether to act (landing page, pricing, campaign) | one clear promise, proof, real imagery | a point of view, one memorable element |
| Operate | finishing a task (dashboard, admin, booking, checkout) | scanability, consistency, speed | restraint and familiar patterns |
| Read | understanding something (docs, articles, help) | structure, line length, headings | typography and calm |
| Experience | inside the work (portfolio, gallery, showcase) | the artifact itself | chrome that stays out of the way |

A dashboard that tries to be a landing page fails its users. A landing page that behaves like a dashboard fails its owner.

## Critique: score what you see

Score each line 0 to 4 (0 broken, 2 acceptable, 4 strong) and write one sentence of evidence from the screenshot. Anything under 2 is fixed before showing the user.

1. **Purpose in five seconds**: what this is, who it is for, what to do next.
2. **Hierarchy**: one clear first read, then second, then third. Squint test: the structure survives blur.
3. **Layout and rhythm**: spacing varies with meaning; alignment is consistent; nothing floats.
4. **Type**: at most two families, a real scale, line length under about 75 characters, enough line height for the script (more for Bangla and other non-Latin scripts).
5. **Colour**: one accent with a job; text contrast at least 4.5:1; colour never the only signal.
6. **Imagery**: real or specific, sized correctly, with alt text; no stock filler that could belong to any business.
7. **Copy**: specific and short; buttons say what happens; errors say how to fix it.
8. **States**: loading, empty, error, success, long text, and no JavaScript for content pages.
9. **Interaction**: visible focus, hover and active feedback, targets about 44px, forms keep input after an error. Every press answers where the finger is: an "Add" button that only changes a basket further down the page looks broken on a phone.
10. **Distinctness**: cover the logo; could this belong to a competitor? If yes, change one thing that comes from this business's own world (a material, a place, a product).

Report the total out of 40 and the three weakest lines. Do not hide a low score: fix it or tell the user.

## Quality floor (nothing ships below this)

- Works at 360px with no sideways scroll; zoom to 200% is usable; the viewport never disables zoom.
- Keyboard reaches everything, focus is always visible, order follows the page.
- Text contrast 4.5:1 (3:1 for large text); links distinguishable without colour.
- Images have width and height, a real `alt`, and modern formats; nothing jumps while loading.
- Motion respects `prefers-reduced-motion`; nothing auto-plays sound.
- Forms have visible labels, the right input types and autocomplete values; errors sit next to the field.
- No placeholder text, no emoji standing in for icons, no dead links.

`scripts/browser_check.py` and `scripts/site_audit.py` check the machine-readable part of this list.

## Passes (run only the ones that apply)

- **Polish**: spacing, alignment, radius and shadow consistency, icon weight, hover states, favicon, page titles. One careful sweep, not new ideas.
- **Distill**: remove a section, a card, a badge or a line of copy that does no work. If removal changes nothing, keep it removed.
- **Harden**: long names, very long words, zero and huge numbers, empty lists, slow network, failed requests, double submit, back button, right-to-left text, another language. Real error pages (404 and 500) in the site's own style.
- **Adapt**: check 360, 768, 1024, 1440 and a wide 1920 screen; landscape phone; print stylesheet for pages people print (receipts, bookings).
- **Quieter**: when the page shouts, cut effects until one thing leads.
- **Bolder**: when the page is bland, change one decision (scale, crop, colour field, type), not ten.

## Motion

Motion explains a change or confirms an action: opening, expanding, saving, moving. Decoration that plays on every section as you scroll reads as templated. Use one orchestrated moment per page at most. Animate `transform` and `opacity`, keep most durations between 150 and 400 ms, and give users who ask for less motion a complete still version.

## The brief wins

If the client's brand, colours, fonts or style are pinned, follow them even where they clash with the advice above. Refinement keeps the existing identity, copy and behaviour and changes only what was asked. A redesign keeps the product's facts and features, treats the old look as something to move away from, and does not end up as a lightly polished copy of it.

Ideas in this file are adapted from the open design guides credited in `THIRD_PARTY_NOTICES.md`.
