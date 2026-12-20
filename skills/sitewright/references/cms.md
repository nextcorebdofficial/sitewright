# Working with any CMS or commerce platform

The same method covers every platform: find out what it is, learn its official extension points, change it there, and keep the owner able to update it.

## Before touching anything
1. Identify platform, version, theme, plugins or apps, and hosting.
2. Get access the owner grants themselves (staff or admin account, SFTP, API token typed into an env file).
3. Back up files and database, or duplicate the theme. Work on staging where one exists.
4. Read the current official docs for that version.

## Rules
- Never edit core files. Use themes, child themes, plugins, apps, hooks or the API.
- Do not install a plugin for what a few lines can do; check maintenance, reviews and licence before installing one.
- Changes to a live store or site, price changes and bulk edits need a clear yes.
- Keep URLs stable; redirect any that change.

## Platforms

| Platform | Where to work |
|---|---|
| WordPress | Child theme or block theme, custom plugin, hooks, REST API, WP-CLI |
| WooCommerce | Template overrides in the child theme, hooks, gateway and shipping plugins |
| Shopify | Theme (Liquid, sections), Shopify CLI, apps, Admin and Storefront APIs |
| Magento / Adobe Commerce | Modules and themes, never core |
| PrestaShop, OpenCart | Modules and theme overrides |
| Drupal | Custom modules and themes, configuration export |
| Joomla | Templates, template overrides, extensions |
| Ghost | Handlebars theme, Content and Admin APIs |
| Webflow, Wix, Squarespace | Editor in the owner's signed-in browser, custom code embeds, platform APIs |
| Blogger | Theme XML, keep a copy before editing |
| Moodle | Plugins and themes |
| Odoo, ERPNext | Custom modules or apps, website builder |
| Headless (Strapi, Sanity, Contentful, Payload, Directus) | Content models, webhooks, frontend of choice |
| Static generators (Astro, Hugo, Jekyll, Eleventy) | Templates and content files |
| Custom or unknown | Read the code; follow `any-stack.md` |

## WordPress: try it before it touches a real site

No install is needed, only Node. Write a `blueprint.json` that activates the theme, then:

```
npx @wp-playground/cli@latest server --port=9400 --mount-dir <full path to theme> /wordpress/wp-content/themes/<slug> --blueprint=blueprint.json
```

`{"steps":[{"step":"activateTheme","themeFolderName":"<slug>"}]}` is enough to start. Use `--mount-dir`, not `--mount`, on Windows: a drive letter breaks the other form. Then run `site_audit.py` and `browser_check.py` on the address, open a missing page, and stop the server.

A new block theme has gaps that are easy to miss:
- `style.css` is not loaded by itself: enqueue it, or put the styles in `theme.json`.
- Core prints no meta description, share tags or Organization data. Use one SEO plugin or a few lines on `wp_head`, never both.
- Without a site icon there is no favicon; without a font in `theme.json` the browser's default serif shows.
- `front-page.html` overrides the page the owner edits. If they should edit the home page, keep the words in the page content or patterns, not in the template.
- Escape every output (`esc_html`, `esc_attr`, `esc_url`), check nonce and capability on every form and admin action, and use `$wpdb->prepare`.

## Shopify: check a theme without a store

The linter needs only Node, no account:

```
npx @shopify/cli@latest theme check --path <theme folder>
```

Start from Shopify's own skeleton theme (`npx @shopify/cli@latest theme init`) when there is no theme yet. Fix every error before showing the owner.

- Build sections with a `{% schema %}`: settings for each text and picture, blocks for repeated items, and a preset so the owner can add it in the editor. Put `{{ block.shopify_attributes }}` on each block.
- Escape settings and customer text (`| escape`); use `image_url` with a width and `image_tag`, never a fixed image address.
- The linter does not show the page. `theme dev` with the owner's store, or a free development store, does; work on an unpublished copy of the theme and let the owner publish.
- Prices, stock and checkout belong to Shopify. Do not rebuild them in the theme.

## Migration between platforms
Inventory URLs, content, media, users, orders and SEO data; run a trial import; map redirects; compare counts; keep the old site available until the owner accepts the new one. Passwords usually cannot be moved: plan a reset.

## Handover
Show the owner how to add and edit content in the platform's own screens, and list paid themes, plugins and renewals.
