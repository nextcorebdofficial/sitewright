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

## Migration between platforms
Inventory URLs, content, media, users, orders and SEO data; run a trial import; map redirects; compare counts; keep the old site available until the owner accepts the new one. Passwords usually cannot be moved: plan a reset.

## Handover
Show the owner how to add and edit content in the platform's own screens, and list paid themes, plugins and renewals.
