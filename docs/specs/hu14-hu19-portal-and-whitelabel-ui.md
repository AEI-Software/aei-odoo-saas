# SDD: Portal de Clientes AEI (`/my`), Páginas de Error/Términos y Marca Blanca Total (`HU-14` + `HU-19`)

- **Estado:** Implementado el 11/12/2026 (ver «Ajustes de alcance» al final); pendientes la aprobación legal de `/terms`, los colores AEI de los correos y los textos de `/shop`
- **Historias de Usuario:**
  - `HU-14` — Diseño de marca AEI Software en el Portal de Clientes (`/my`) *(se promueve de `v1.1` a `v1.0` por regla estricta de cero UI nativa de Odoo)*
  - `HU-19` — Marca blanca total (sin menciones a Odoo ni Banco Mercantil) y términos legales propios (`/terms`)
- **Módulos afectados (respetando dirección de dependencias):**
  - `addons/aei_website` (`18.0.1.9.0` → `18.0.1.10.0`)
  - `addons/odoo_k8s_saas_subscription` (`18.0.1.13.0` → `18.0.1.14.0`, con migración para registros `noupdate="1"`)
  - `addons/odoo_k8s_saas` (`18.0.3.3.2` → `18.0.3.4.0`, con migración para registros `noupdate="1"`)

---

## 1. Objetivo

Eliminar por completo cualquier aparición visual o textual de Odoo nativo (encabezado con `Tienda`/carrito/lupa, pie oscuro genérico, mensajes en inglés, «sistema Odoo», «Odoo 18 Community», «Odoo-SaaS» y «Banco Mercantil») en todas las vistas orientadas al cliente:

1. **Portal del cliente (`/my` y sub-rutas `/my/*`) con cromo AEI (`HU-14`):**
   - Heredar `portal.portal_layout` desde `aei_website` activando `no_header=True` y `no_footer=True`, inyectando `aei_website.header` y `aei_website.footer`, y conservando `<div id="wrap" class="o_portal_wrap ...">` (sumando `aei-site aei-portal-shell`) para que continúen funcionando los contadores AJAX, barra de búsqueda, breadcrumbs, offcanvas móvil, chatter, pedidos, facturas, suscripciones y tickets.
   - Incorporar la acción visible **Cerrar sesión** (`/web/session/logout?redirect=/`) en `aei_website.header` para usuarios autenticados, evitando que el cliente pierda la opción de salir al ocultarse el menú desplegable nativo de Odoo.
   - Corregir el enlace «Elige tu plan» del pie de página (`views/layout.xml`) de `/shop` hacia `/pricing#planes`.

2. **Consolidación de estilos del portal y retiro de Google Fonts (`HU-14`):**
   - Eliminar la plantilla `portal_aei_fonts` (que inyecta Google Fonts en `web.layout` para todo el sitio) de `addons/odoo_k8s_saas_subscription/views/subscription_portal_templates.xml` (reduciendo el archivo legacy).
   - Desvincular y retirar `addons/odoo_k8s_saas_subscription/static/src/css/portal_aei.css` (722 líneas con paleta vieja `--aei-cyan: #00D2FF` y regla global `h1..h6`).
   - Migrar los estilos del portal `/my` y de las 47 clases `.aei-*` de suscripciones a hojas pequeñas (<= 200 líneas) en `addons/aei_website/static/src/css/` usando la paleta vigente de `tokens.css` (`#152a4b`, `#3978f3`, `#f1f7ff`) y cumpliendo estrictamente `test_static_rules.py` (prefijo `aei-`, sin Bootstrap nuevo en vistas de `aei_website`, sin reglas globales sobre etiquetas bare).

3. **Páginas de error HTTP (`400`, `403`, `404`, `http_error`) y `/terms` con cromo AEI (`HU-19`):**
   - Heredar `http_routing.http_error`, `http_routing.400`, `http_routing.403` y `http_routing.404` con `no_header=True` y `no_footer=True`, mostrando el encabezado y pie de AEI Software más una tarjeta de error limpia en español (botones a `/` y `/contactus`), reservando `http_routing.http_error_debug` únicamente para `editable or debug`.
   - Reemplazar la página `/terms` (`account.account_terms_conditions_page`) con cromo AEI y un documento base de Términos y Condiciones de AEI Software en español (sin `"Odoo S.A."` ni `"My Company"`), enlazado desde el pie y `/checkout`, listo para validación jurídica final.

4. **Eliminación de menciones residuales a «Odoo» y «Banco Mercantil» (`HU-19`):**
   - **Portal de suscripciones (`subscription_portal_templates.xml`):** cambiar «Gestiona tu plan, sistema Odoo y horas de soporte» → «Gestiona tu plan, tu espacio AEI y horas de soporte» y «Tu Sistema Odoo» → «Tu Espacio AEI».
   - **Plantillas de correo (`odoo_k8s_saas` y `odoo_k8s_saas_subscription`):** registrar `mail_template.xml` en `odoo_k8s_saas/__manifest__.py`, eliminar toda mención a «Odoo» en asunto y cuerpo de `mail_template.xml`, `mail_template_data.xml`, `mail_template_dunning.xml` y `mail_template_renewal.xml`, y unificar colores con la paleta AEI (`#152a4b` / `#3978f3`).
   - **Términos de suscripción (`subscription_templates.xml`):** reemplazar «Odoo 18 Community» por «plataforma AEI Software» y «QR (Banco Mercantil)» por «QR Empresarial (Banco Ganadero)».
   - **Categoría de producto (`product_category.xml`):** cambiar el nombre visible de «Odoo-SaaS» a «AEI Software SaaS» conservando intacto el XML ID `odoo_k8s_saas.product_category_odoo_saas`.
   - **Migraciones para bases existentes (`Staging` / `Producción`):** agregar scripts `migrations/` idempotentes en `odoo_k8s_saas` y `odoo_k8s_saas_subscription` para actualizar los registros `noupdate="1"` ya existentes al ejecutar `-u`.
   - **Títulos de autenticación en español:** asegurar que `/web/login`, `/web/signup` y `/web/reset_password` muestren títulos en español con «AEI Software».

---

## 2. Alcance y Límites

### Incluye
- **`addons/aei_website/`:**
  - `views/layout.xml`: enlace `Cerrar sesión` para usuarios autenticados y pie «Elige tu plan» → `/pricing#planes`.
  - `views/portal/portal_layout.xml`: herencia de `portal.portal_layout` con cromo AEI y contenedor `.aei-portal-shell`.
  - `views/white_label/error_pages.xml`: herencia de `http_routing.{http_error,400,403,404}` con cromo AEI en español.
  - `views/white_label/terms_page.xml`: página `/terms` con cromo AEI y borrador legal propio en español (sin menciones a Odoo).
  - `views/account/login_layout.xml`: títulos en español para `/web/login`, `/web/signup` y `/web/reset_password`.
  - `static/src/css/foundation/sections/portal.css`, `static/src/css/foundation/sections/portal_subscription.css`, `static/src/css/refinements/sections/portal.css`: estilos del portal migrados y unificados (<= 200 líneas por archivo, prefijo `aei-`).
  - `tests/test_portal_and_errors.py`: pruebas `HttpCase` + `TransactionCase` de `/my`, `/my/*`, `/terms`, `404` y guardián anti-Odoo/anti-Mercantil sobre páginas y correos.
  - `__manifest__.py`: registrar nuevas vistas y hojas CSS, subir a `18.0.1.10.0`.
- **`addons/odoo_k8s_saas_subscription/`:**
  - `views/subscription_portal_templates.xml`: quitar `portal_aei_fonts` (Google Fonts) y reemplazar los 2 textos «sistema Odoo» / «Tu Sistema Odoo» (reduce líneas del archivo congelado).
  - `__manifest__.py`: retirar `portal_aei.css` de `web.assets_frontend` y subir a `18.0.1.14.0`.
  - `static/src/css/portal_aei.css`: eliminar archivo legacy (migrado a `aei_website`).
  - `data/mail_template_dunning.xml`, `data/mail_template_renewal.xml`, `data/subscription_templates.xml`: textos sin «Odoo» ni «Banco Mercantil», paleta AEI.
  - `migrations/18.0.1.14.0/post-migrate.py`: actualización idempotente de correos y términos en bases existentes.
- **`addons/odoo_k8s_saas/`:**
  - `__manifest__.py`: registrar `data/mail_template.xml` y subir a `18.0.3.4.0`.
  - `data/mail_template.xml`, `data/mail_template_data.xml`, `data/product_category.xml`: textos sin «Odoo» y paleta AEI.
  - `migrations/18.0.3.4.0/post-migrate.py`: actualización idempotente de correos y nombre de categoría en bases existentes.
- **Backlog oficial (`docs/wiki/HU-OFICIALES/BACKLOG_HISTORIAS_DE_USUARIO_Y_ESTADO_PROYECTO.md`):** promover `HU-14` de `v1.1` a `v1.0` y reflejar los criterios cerrados de `HU-14` y `HU-19`.

### Fuera de alcance
- Corrección funcional del error `sale.subscription.pricelist_id` (`HU-12` — siguiente SDD/entrega).
- Aprobación jurídica definitiva por abogado del texto de `/terms` y Política de Privacidad (en esta entrega queda publicado el documento base propio de AEI en español sin referencias a Odoo).
- Configuración de credenciales SMTP `info-aei` en Staging (pendiente externo).
- Plantilla `http_routing.500` dinámica (Odoo documenta explícitamente no acceder a BD, CSRF ni assets en `500` por posible cursor roto).
- Refactorización de deuda técnica completa de `subscription_portal_templates.xml` (`HU-18B`, 681 líneas).
- Textos sobre alcance de facturación SIAT inactiva en `v1.0` (`HU-26`, historia dedicada).

---

## 3. Escenarios (Dado / Cuando / Entonces)

### E1. Portal del cliente (`/my` y sub-rutas) con cromo AEI y sin barra nativa de Odoo
- **Dado** un cliente autenticado (usuario del portal),
- **Cuando** navega a `/my`, `/my/orders`, `/my/invoices`, `/my/subscriptions`, `/my/tickets` y `/my/security`,
- **Entonces** cada página responde HTTP `200`, renderiza `header.aei-site-header` (con enlace visible a `Mi cuenta` y `Cerrar sesión`) y `footer.aei-footer`, conserva `#wrap.o_portal_wrap`, y **no** contiene `<header id="top">`, `YourLogo`, enlaces a `fonts.googleapis.com` ni el menú nativo con carrito/lupa.

### E2. Estética unificada en `/my` y `/my/subscriptions` sin menciones a «Odoo»
- **Dado** un cliente autenticado con o sin suscripción activa,
- **Cuando** abre `/my` y `/my/subscriptions`,
- **Entonces** la tarjeta de suscripciones muestra «Gestiona tu plan, tu espacio AEI y horas de soporte», el detalle muestra «Tu Espacio AEI», las tablas y tarjetas usan la paleta vigente (`#152a4b` / `#3978f3`) sin cargar `portal_aei.css` ni Google Fonts, y el texto visible no contiene la palabra `odoo`.

### E3. Páginas de error HTTP con cromo AEI en español
- **Dado** un visitante no autenticado (sin modo debug),
- **Cuando** solicita una URL inexistente (`/esta-pagina-no-existe-aei`) o recibe una página de error `400`/`403`/`404`,
- **Entonces** la respuesta usa `header.aei-site-header` y `footer.aei-footer`, muestra un mensaje claro en español con enlaces a `/` y `/contactus`, y **no** expone el encabezado nativo de Odoo ni trazas técnicas (`Rastreo` / `Traceback`).

### E4. Página `/terms` propia en español y pie sin `/shop`
- **Dado** un visitante público,
- **Cuando** abre `/terms` y revisa el pie de página de `/`, `/pricing` y `/my`,
- **Entonces** `/terms` responde HTTP `200` con encabezado y pie de AEI Software, contenido legal base en español de AEI Software sin «Odoo S.A.» ni «My Company», y el enlace «Elige tu plan» del pie apunta a `/pricing#planes` (nunca a `/shop`).

### E5. Guardián automatizado de marca blanca en páginas, correos y suscripciones
- **Dado** el conjunto de páginas públicas (`/`, `/pricing`, `/contactus`, `/checkout`, `/web/login`, `/web/signup`, `/terms`), rutas del portal (`/my`, `/my/subscriptions`, `/my/tickets`), las 4 plantillas de correo al cliente (`mail_template_instance_provisioned`, `email_template_saas_credentials`, dunning y renovación), los términos de las 3 plantillas de suscripción y la categoría de producto SaaS,
- **Cuando** se ejecuta la suite automatizada de marca blanca,
- **Entonces** ninguna vista visible, asunto/cuerpo de correo ni término de suscripción contiene las cadenas «odoo» ni «banco mercantil» (insensible a mayúsculas).

### E6. Reglas de estructura y CSS estático
- **Dado** los archivos nuevos y modificados en los tres módulos,
- **Cuando** se ejecutan `TestStaticRules` y `python3 .github/scripts/structure_gate.py`,
- **Entonces** todas las pruebas estáticas pasan (`aei-` prefix, cero Bootstrap en vistas de `aei_website`, cero reglas bare `h1..h6`, CSS ordenado `foundation/` antes de `refinements/`) y `structure_gate.py` reporta `0 new violation(s)` sin aumentar ninguna entrada del baseline.

---

## 4. Plan de Verificación de Seguridad (DevSecOps)

- **Aislamiento de portal:** No se modifican record rules ni controladores de propiedad en `/my/*`; los clientes continúan viendo únicamente sus propios registros.
- **Anti-XSS:** Todas las plantillas QWeb nuevas usan exclusivamente `t-out` / `t-esc` (auto-escape activo) y ningún JS usa `innerHTML`/`outerHTML`/`document.write`.
- **Anti-filtración de errores:** En `error_pages.xml`, `http_routing.http_error_debug` solo se renderiza cuando `editable or debug` es verdadero; los usuarios finales nunca ven stack traces ni nombres internos de modelos.
- **Sin recursos externos no controlados:** Se elimina el `<link>` a `fonts.googleapis.com` de `web.layout`, usando únicamente las fuentes locales ya empaquetadas en `aei_website`.
- **Integridad de datos en actualización:** Las migraciones `post-migrate.py` actualizan solo registros identificados por XML ID conocido y únicamente cuando aún contienen referencias a «Odoo» / «Banco Mercantil», preservando ediciones personalizadas futuras.
- **Pruebas aisladas:** Toda la suite TDD corre sobre la base descartable `aei_test` en `127.0.0.1:8099`.

---

## 5. Criterios de Aceptación

- [x] Pruebas TDD escritas primero (`tests/test_portal_and_errors.py`, `tests/test_branding_guard.py`): Red `9 failed of 9` → Green `15/15` junto con `TestStaticRules`.
- [x] Suites de `aei_website`, `saas_security_hardening` y `payment_qr_ganadero` sin regresiones: `160` pruebas, la única falla es la ya conocida de `/pricing` y `#top` (`HU-18`).
- [x] `python3 .github/scripts/structure_gate.py` reporta `0 new violation(s)`.
- [x] Ni `/my/*`, `/terms`, los errores `400`/`404`, los correos al cliente, los términos de suscripción, la categoría ni los textos de las vistas contienen «Odoo» ni «Banco Mercantil».
- [x] Google Fonts eliminado y paleta del portal alineada con `tokens.css`.
- [x] Versiones de manifiesto actualizadas y migraciones `post-migrate.py` para bases existentes.
- [x] Backlog actualizado (`HU-14` promovida a `v1.0`).

## 6. Ajustes de alcance respecto al plan original

- **`portal_aei.css` no se movió a `aei_website`.** `TestStaticRules` prohíbe que `aei_website` estilice clases que no empiecen con `aei-`, y el portal usa clases propias de Odoo. Se dejó en `odoo_k8s_saas_subscription`, con la paleta unificada y sin reglas globales sobre `h1`–`h6`. Mudarlo exige rehacer las tarjetas con clases `aei-*` (queda pendiente en `HU-14`).
- **Colores de los correos:** no se tocaron; se corrigió solo el texto. Queda pendiente en `HU-19`.
- **Títulos de `/web/login` y `/shop` en español:** fuera de esta entrega; queda pendiente en `HU-19`.
- **`/my/tickets`:** sin prueba automática, porque `helpdesk_mgmt` no se verificó en la base de pruebas; se revisa en Staging.
- **Cuerpo de `/terms`:** texto base propio de AEI Software; el negocio o su abogado deben aprobarlo (pendiente en `HU-19`).
- Se agregó el enlace **Cerrar sesión** al encabezado de AEI, porque al ocultar la barra nativa el cliente perdía esa opción.
