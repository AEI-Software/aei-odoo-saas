# SDD: HU-19 — Marca blanca total, Política de Privacidad, condiciones de soporte y pantallas residuales

- **Objetivo:** cerrar los 3 criterios restantes de `HU-19` en código y pruebas TDD: publicar una Política de Privacidad propia (`/privacy`), detallar las condiciones de soporte junto con `/terms`, pasar a español los títulos de `/web/login`, `/web/signup` y `/web/reset_password`, y eliminar el acceso a la tienda genérica `/shop`.
- **Módulo involucrado:** `addons/aei_website` (`18.0.1.15.0` → `18.0.1.16.0`). Respeta estrictamente la dirección de dependencias (`aei_website` → `odoo_k8s_saas_subscription` → `odoo_k8s_saas`) y la regla de solo clases `aei-*` (sin Bootstrap).
- **Estado:** código y pruebas cerrados (`21/12/2026`, `175/175` pruebas en `aei_website` en verde); pendiente únicamente la aprobación legal formal de `/terms` y `/privacy` (y repetir auditoría de correos del sistema en `es_BO` al desplegar en Staging).
- **Pendiente externo:** aprobación legal formal del texto de `/terms` y `/privacy` por el negocio o su asesor legal (y repetir la auditoría de correos del sistema en `es_BO` al desplegar en Staging).

---

## 1. Diagnóstico verificado en código (qué falta hoy)

De los 13 criterios de `HU-19`, **10 ya están cerrados `[x]`** (SEO, `generator`, badge oculto, páginas de error, `/terms` base, correos del sistema y transaccionales sin «Odoo» ni «Mercantil», colores AEI y `test_branding_guard.py`). Quedan 3 brechas concretas verificadas hoy:

| Brecha verificada | Dónde ocurre hoy | Solución |
| :--- | :--- | :--- |
| **Sin Política de Privacidad (`/privacy`)** | No existe ruta `/privacy` ni enlace en `views/layout.xml` ni en `views/white_label/terms_page.xml`. Además la cláusula 5 de `/terms` aún promete «descargar un respaldo completo desde tu cuenta» (que pasó a `v1.1`). | Crear `/privacy` (`controllers/terms.py` + `views/white_label/privacy_page.xml`) con estética AEI en español neutro, enlazarlo en el pie de página y en `/terms`, y corregir la cláusula 5 a «solicitar un respaldo completo a nuestro equipo de soporte». |
| **Condiciones de soporte incompletas** | La cláusula 6 de `terms_page.xml` solo menciona «horario hábil» y «99% mensual», sin publicar horarios concretos, tiempos de respuesta por prioridad ni alcance incluido/excluido. | Ampliar la cláusula 6 (`#soporte`) en `terms_page.xml` con el horario oficial desde `aei_public_contact_info()`, tabla de prioridades y tiempos de primera respuesta (Crítico 2 h hábiles, Alto 4 h hábiles, Normal 1 día hábil) y alcance incluido/excluido. |
| **Pantallas residuales de `/shop` y títulos en inglés en acceso** | `views/account/login_layout.xml` no fija `additional_title`, por lo que `<title>` muestra en inglés «Login», «Sign up» o «Reset Password». Además `GET /shop` expone la tienda genérica `website_sale` en inglés (`Shop`, `YourLogo`, `Add to Cart`). Y `product_template.py:55` tiene fallback `"Odoo-SaaS"`. | Fijar `additional_title` en español en `login_layout.xml` (`Iniciar sesión`, `Crear cuenta`, `Recuperar contraseña`); crear `controllers/shop_redirect.py` redirigiendo `GET /shop` (y categorías/páginas) a `/pricing#planes` y `/shop/<plan>` a `/checkout?plan=<key>` (sin tocar `POST /shop/cart/update` ni `GET /shop/cart`); reemplazar fallback `"Odoo-SaaS"` por `"AEI Software SaaS"`. |

---

## 2. Diseño modular (cumplimiento de `structure_gate.py` y `test_static_rules.py`)

| Archivo | Cambio | Responsabilidad |
| :--- | :--- | :--- |
| `addons/aei_website/views/white_label/privacy_page.xml` *(nuevo)* | Crear plantilla `aei_website.privacy_page` | Política de Privacidad propia en español (datos recolectados, finalidad, aislamiento/seguridad, respaldos, cookies, derechos y contacto), usando clases `aei-*` y el mismo cromo que `/terms`. |
| `addons/aei_website/views/white_label/terms_page.xml` | Actualizar cláusulas 5, 6 y fecha | Cláusula 5 alineada a `v1.0` (respaldos a pedido con enlace a `/privacy`); cláusula 6 (`#soporte`) con horario, tabla de tiempos de respuesta y alcance incluido/excluido; fecha `21 de diciembre de 2026`. |
| `addons/aei_website/controllers/terms.py` | Añadir ruta `GET /privacy` | Sirve `aei_website.privacy_page` (`auth="public"`, `website=True`, `sitemap=True`). |
| `addons/aei_website/views/layout.xml` | Añadir enlace en pie de página | Agregar `<a href="/privacy">Política de privacidad</a>` junto a `/terms` en `.aei-footer-bottom`. |
| `addons/aei_website/views/account/login_layout.xml` | Fijar `<t t-set="additional_title">` | Títulos en español para `/web/login`, `/web/signup` y `/web/reset_password`. |
| `addons/aei_website/controllers/shop_redirect.py` *(nuevo)* | Redirigir catálogo `/shop` | Intercepta `GET /shop`, `/shop/page/*`, `/shop/category/*` → `302 /pricing#planes` y `/shop/<product>` → `/checkout?plan=<key>` (o `/pricing#planes`), preservando `POST /shop/cart/update` y `GET /shop/cart`. |
| `addons/aei_website/controllers/__init__.py` & `__manifest__.py` | Registrar archivos y versión | Importar `shop_redirect`, registrar `privacy_page.xml` y subir versión a `18.0.1.16.0`. |
| `addons/aei_website/models/plans/product_template.py` | Limpiar fallback de texto | Reemplazar fallback `"Odoo-SaaS"` por `"AEI Software SaaS"`. |
| `addons/aei_website/static/src/css/refinements/pages/terms.css` *(si requiere ajuste)* | Estilo de tabla SLA y enlaces en footer | Solo estilos con prefijo `.aei-*` (verificado por `test_static_rules.py`). |
| `addons/aei_website/tests/test_whitelabel_legal_and_shop.py` *(nuevo)* | Pruebas TDD `HttpCase` + `TransactionCase` | Verifica `/privacy`, `/terms#soporte`, pie de página, títulos en español de `/web/login`/`/web/signup`/`/web/reset_password`, redirección de `/shop` y `/shop/<plan>`, y ausencia de `"Odoo"` en `description_sale` de los planes. |

---

## 3. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: Un visitante consulta la Política de Privacidad y las condiciones de soporte
  Dado que un visitante recorre el sitio de AEI Software
  Cuando abre "Política de privacidad" desde el pie de página o desde /terms
  Entonces visualiza el documento propio de AEI Software en español, con encabezado y pie propios y sin menciones a terceros
  Y al abrir /terms encuentra la sección de soporte con horarios, tiempos de respuesta por prioridad y alcance

Escenario: Las pantallas de acceso y la ruta /shop no muestran inglés ni marcas de terceros
  Dado que un visitante abre /web/login, /web/signup o /web/reset_password
  Cuando revisa el título de la pestaña y el contenido de la página
  Entonces todos los títulos y textos están en español y hablan exclusivamente de AEI Software
  Y si intenta abrir /shop directamente es redirigido a /pricing#planes sin ver la tienda genérica
```

---

## 4. Plan de Verificación (Verification Plan)

1. **TDD Red → Green → Refactor:**
   - Escribir `addons/aei_website/tests/test_whitelabel_legal_and_shop.py` primero, confirmar fallo (Red), implementar cambios y confirmar verde (Green).
2. **Regresión completa:**
   - Correr suite completa `/aei_website` (incluyendo `TestStaticRules`, `TestBrandingGuard`, `TestPortalAndErrors`, `TestCheckoutConfirmAndCart`, `TestPricingPage` y `TestSystemMailWhiteLabel`) en `aei_test` confirmando `0` fallas y `0` errores.
3. **Calidad y seguridad:**
   - `python3 .github/scripts/structure_gate.py` (`0` violaciones nuevas).
   - `flake8` y `bandit` limpios en `addons/aei_website/`.
   - Verificar que todas las reglas de `test_static_rules.py` (cero Bootstrap, solo clases `aei-*`, cero `innerHTML`) pasen en verde.

---

## 5. Criterios de aceptación (trazables a HU-19)

- [x] `/privacy` publicada en español con estética AEI (`views/white_label/privacy_page.xml`, `controllers/terms.py`) y enlazada desde el pie de página (`views/layout.xml`) y `/terms`; cláusula 5 de `/terms` alineada a `v1.0` (respaldos a pedido) (`21/12/2026`).
- [x] Condiciones de soporte (horarios, tiempos de primera respuesta por prioridad y alcance incluido/excluido) publicadas en `/terms#soporte` (`21/12/2026`).
- [x] Títulos en español en `/web/login`, `/web/signup` y `/web/reset_password`; `GET /shop`, `/shop/page/*`, `/shop/category/*` → `/pricing#planes` y `/shop/<plan>` → `/checkout?plan=<key>` sin romper `/shop/cart/update` ni `/shop/cart`; fallback `"Odoo-SaaS"` limpiado en `product_template.py` (`21/12/2026`).
- [x] Suite completa de `aei_website` (`175/175`, `0` fallas, `0` errores, incluidas `5/5` pruebas nuevas `TestWhiteLabelLegalAndShop` + `TestStaticRules` + `TestBrandingGuard` + `TestTermsDeadlines` + `TestPricingPage`), `structure_gate.py` (`0` violaciones nuevas), `flake8` y `bandit` en verde (`21/12/2026`).
- [ ] **Pendiente externo (negocio/legal):** aprobación legal formal del texto de `/terms` y `/privacy` (y auditoría de correos del sistema en `es_BO` al desplegar en Staging). *(Por este punto legal externo, `HU-19` queda en `[~]` hasta tu visto bueno legal.)*
