# Frontend

## Before UI code

Inventory local assets (`python <skill>/scripts/check_images.py public/assets`) and map each to a section. Use supplied assets over placeholders or stock.

## Structure

- Semantic HTML: one `h1` per page, ordered headings, landmarks, real `button` and `a` elements.
- Components small and reusable; data separate from presentation; animation logic separate from layout.
- Tokens as CSS variables or theme config. No stray hex values.
- Server-render or pre-render public content; add client JavaScript only where interaction needs it.

## Responsive and accessible

- Design at about 360px first, then 768 and 1280. No horizontal scroll.
- Everything works by keyboard with a visible focus ring. Dialogs and drawers trap focus, close on Escape and return focus.
- Labels on fields, alt text on meaningful images, empty alt on decoration, errors announced.
- Honour `prefers-reduced-motion` with a complete static alternative.

## Motion

Animate `transform` and `opacity`. Use it to explain or give feedback. Scroll-driven sections must reverse on scroll back, not trap scrolling, and degrade to a static layout on small or slow devices. Prefer CSS scroll-driven animation or one small library over a 3D engine when layered images are enough.

## Content that arrives late

Put the main text and products in the HTML the server sends; many AI crawlers run no scripts. When a list must load in the browser, reserve its space before the data comes (a minimum height or a skeleton of the same size), or everything below it jumps.

## Performance

Targets on a mid-range phone: LCP under 2.5s, CLS under 0.1, INP under 200ms. Responsive `srcset`, WebP or AVIF, explicit dimensions or aspect ratio, lazy-load below the fold but not the hero, self-host fonts with subsets, and question every dependency.

## Common features

- **Variant selector**: one source of truth; image, name, price, stock and selection change together with no layout jump.
- **Cart**: survives reload, quantity limits, empty state; the server recalculates totals.
- **Forms**: field text at least 16px (iPhones zoom in on smaller), the right `type`, `inputmode` and `autocomplete`, validate on client and server, prevent double submit, show success, keep input on failure.
- **Languages**: keep strings in files, set `lang`, format dates and currency by locale.

## Copy

Say what it is, for whom and what to do next. Buttons name the action ("Book a table", not "Submit"). No lorem ipsum at the end of a phase.

## SEO basics while building

Unique title and description per page, Open Graph image, canonical URL, sitemap, robots file, descriptive URLs, structured data that matches visible content.

## Images in layouts

Keep `width` and `height` on every image, and set `height: auto` wherever CSS sets its width or aspect ratio; otherwise the attribute wins and the picture is stretched tall and cropped. Look at cards with their real images at phone width.
