# Sub-agent: aei_backend_theme

Follow the root [AGENTS.md](../../AGENTS.md) workflow (SDD, TDD, quality gate, structure rules).
This file defines boundaries specific to the standalone AEI Software backend theme.

## Owns
- White-label backend identity (`views/web_layout_branding.xml`, `models/branding/backend_branding.py`,
  `static/src/webclient/branding/aei_webclient_branding.js`): AEI favicon fallback, browser tab title
  `"AEI Software"`, system assistant rename (`OdooBot` -> `Asistente AEI`), and removal of external
  third-party links from the user menu.
- AEI Light SaaS backend shell and component styling (`static/src/scss/`, `static/src/webclient/sidebar/`):
  white sidebar with brand header at the top (no bottom `"Your logo"` placeholder), preserved module
  app icons (`app.webIconData`), white topbar, local `Plus Jakarta Sans` + `Inter` fonts, and rounded
  Kanban/Form/List/Modal components.

## Boundaries & Invariants
- **Standalone from `aei_website`:** this module must install cleanly both on `odoo-admin` and on
  isolated customer tenant instances (`HU-21`) without requiring `website` or `aei_website`.
- **No external CDNs:** fonts and icons are served strictly from `static/src/`.
- **Safe coexistence with MuK:** SCSS variables are appended at the end of
  `web._assets_primary_variables` and `web.layout` uses `priority="99"` so AEI Light styling wins
  whether `muk_web_theme` is installed or only `muk_web_appsbar`/`muk_web_chatter`/`muk_web_dialog`.
- **Do not rewrite `/odoo/*` URL routes:** leave Odoo 18 core webclient routing untouched.
- **No unsafe DOM APIs:** never use `innerHTML`, `outerHTML`, or `document.write` in OWL/JS patches.
- Every `.py` and `.xml` file stays at 200 lines or fewer (250 hard max) with models inside sub-folders.

## Memory (Engram)
Follow the root `AGENTS.md` memory rules. Topic key prefix: `theme/aei_backend_theme-`.
