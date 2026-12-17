# UX and UI design

## UX first

1. **Sitemap**: every page, one line on its job. A page with no job is removed.
2. **Key flows**: for the primary goal and each critical task, list the steps a visitor takes and count them. Cut steps and fields that can be cut.
3. **States**: each screen with data has loading, empty, error, success and long-content states. Forms keep input after an error and say how to fix it.
4. **Wireframe**: order of content on a phone first, as text or simple HTML. The primary action is visible without hunting.
5. **Admin**: if the owner manages content or orders, design those screens too, around their daily tasks.

## Then UI

- **Direction from the product**, not from a template: what does this business's world look like (materials, colours, photography, pace)? Write it in two sentences.
- **Tokens** before components: colour roles, type scale (two families at most), spacing scale, radius, shadow, motion duration. One source, used everywhere.
- **Components**: button, field, card, navigation, dialog, toast, table, each with hover, focus, disabled and error states.
- **One memorable element per page** (a product render, a photograph, a chart); keep everything around it quiet.
- Text contrast at least 4.5:1 (3:1 for large text). Touch targets about 44px. Bangla and other non-Latin scripts need a font that supports them and more line height.

## Design preview (the approval gate)

Build the home page or key screen as real HTML with the tokens, render it at phone and desktop widths, screenshot both and show them. A working preview is more honest than a generated mockup image, because it can actually be built. A generated mockup may be used as mood input.

After the preview is approved and before launch, run the critique and quality floor in `references/design-review.md`.

Avoid the generic AI look: purple gradients, glows, gradient headline text, emoji as icons, identical rounded cards in threes, filler badges. If the `unslop` skill is installed, run it on the preview before showing it.

## Supplied references

When the user gives a design, brand guide or reference site, it wins over your taste. Match structure and spirit, but do not copy another company's logo, photographs, text or trade dress.
