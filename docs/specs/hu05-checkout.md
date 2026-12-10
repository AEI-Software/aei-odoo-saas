# SDD: Endurecimiento y Parametrización del Asistente de Contratación `/checkout` (`HU-05`)

- **Estado:** Completado (10/12/2026)
- **Historia de Usuario:** `HU-05` — Selección de plan y asistente de contratación en 3 pasos (`/checkout`)
- **Módulo:** `addons/aei_website` (sube versión a `18.0.1.8.0`)

## 1. Objetivo

Cerrar los 4 criterios pendientes de `HU-05` en el asistente de 3 pasos (`/checkout`):

1. **Separación estricta `GET` / `POST`:** `GET /checkout` debe ser completamente de solo lectura. La creación o actualización del pedido borrador y de la transacción QR del Banco Ganadero debe ejecutarse únicamente en peticiones `POST` protegidas con `csrf_token`, aislando el pedido del checkout en la sesión del usuario para nunca borrar ni alterar líneas de otros pedidos borrador del cliente.
2. **Degradación segura sin planes publicados:** Cuando no existan planes SaaS publicados (`website_saas_plans() == []`), `GET /checkout` debe responder HTTP `200` con un mensaje claro en español y un enlace directo a `/contactus`, sin errores 500.
3. **Descuento anual y cupón parametrizables:** Reemplazar las constantes fijas (`ANNUAL_DISCOUNT = 0.20`, `COUPON_CODE = "AEI10"`, `COUPON_RATE = 0.10`) por parámetros del sistema (`ir.config_parameter`) editables en **Ajustes → Sitio web**, incluyendo una fecha opcional de vencimiento del cupón (`YYYY-MM-DD`, evaluada en hora local de Bolivia `UTC-4`).
4. **Cobertura automatizada TDD:** Incorporar pruebas automatizadas (`TransactionCase` + `HttpCase`) que cubran `GET /checkout` de solo lectura, `POST /checkout/company`, `POST /checkout/prepare-qr`, `POST /checkout/coupon`, `POST /checkout/confirm` (prueba gratuita y pago QR), estado sin planes y redirecciones desde `/shop/cart` y `/shop/cart/update`.

## 2. Alcance y Límites

### Incluye
- Nuevos parámetros `ir.config_parameter` (`noupdate="1"`) en `data/checkout_settings.xml`:
  - `aei_website.annual_discount_percent` (por defecto `20`)
  - `aei_website.coupon_code` (por defecto `AEI10`)
  - `aei_website.coupon_discount_percent` (por defecto `10`)
  - `aei_website.coupon_expires_at` (por defecto vacío = sin vencimiento; formato `YYYY-MM-DD`)
- Campos de configuración en `res.config.settings` y vista heredada de **Ajustes → Sitio web**.
- Nueva ruta `POST /checkout/prepare-qr` (`auth="user"`, CSRF activo) para generar o reintentar la transacción QR.
- Preparación automática del QR al avanzar de Paso 2 a Paso 3 mediante `POST /checkout/company` cuando `mode == "paid"`.
- Aislamiento del pedido del checkout mediante `session["aei_checkout_order_id"]`.
- Estado vacío `.aei-checkout-empty` cuando no haya planes publicados.
- División de `views/checkout/checkout_payment.xml` extrayendo `checkout_step_done` a `views/checkout/checkout_done.xml` para mantener todos los archivos por debajo de 200 líneas.
- Pruebas automatizadas en `tests/test_checkout_flow.py`, `tests/test_checkout_pricing_settings.py` y actualización de `tests/test_checkout_qr_payment.py`.

### Fuera de alcance
- Derivación del subdominio desde nombre de empresa, deduplicación de rutas de aprovisionamiento y límite de pruebas gratuitas por cuenta (`HU-12`).
- Construcción de la pantalla `step=done` a partir del pedido real y registro de plantillas de correo (`HU-13`).
- `access_token` en rutas públicas de `payment_qr_ganadero` y `MAX_ATTEMPTS` en `checkout_payment_poll.js` (`HU-11B`).
- Cambios de texto sobre la promesa comercial de facturación SIAT (`HU-30`).

## 3. Escenarios (Dado / Cuando / Entonces)

### E1. `GET /checkout?step=3&mode=paid` no muta la base ni llama al banco
- **Dado** un usuario autenticado que ya tiene un pedido borrador previo con una línea ajena (p. ej., un servicio o producto distinto) y ningún QR preparado en su sesión de checkout,
- **Cuando** abre `GET /checkout?plan=starter&cycle=monthly&mode=paid&step=3`,
- **Entonces** la respuesta es HTTP `200`, no se crea ningún `sale.order` ni `payment.transaction`, el pedido borrador previo conserva intactas sus líneas, no se realiza ninguna llamada HTTP al Banco Ganadero, y el Paso 3 presenta un formulario `POST /checkout/prepare-qr` con `csrf_token` para generar el QR.

### E2. Generación y reintento de QR mediante `POST` con `csrf_token`
- **Dado** un usuario autenticado con un pedido borrador previo ajeno,
- **Cuando** envía `POST /checkout/company` con datos válidos (`name`, `city`, `nit`, `phone`, `kind`, `industry`) en `mode=paid` (o envía `POST /checkout/prepare-qr`),
- **Entonces** recibe redirección `303` hacia `/checkout?...&step=3`, el pedido del checkout se crea aparte y se vincula a la sesión sin modificar el borrador ajeno, se genera la transacción QR y `GET /checkout?...&step=3` muestra el QR listo y el bloque `data-aei-qr-poll`.
- **Y cuando** el banco rechaza `/collections` (`COD002`), `GET /checkout?...&step=3` muestra el aviso de error sin `data-aei-qr-poll` y ofrece un botón de reintento dentro de un formulario `POST /checkout/prepare-qr` con `csrf_token`.
- **Y cuando** falta `csrf_token` en `POST /checkout/company`, `POST /checkout/prepare-qr`, `POST /checkout/coupon` o `POST /checkout/confirm`, Odoo rechaza la petición (`400`/`403`).

### E3. Flujo completo de `POST /checkout/company` (validación y persistencia)
- **Dado** un usuario autenticado en el Paso 2,
- **Cuando** envía `POST /checkout/company` con datos válidos,
- **Entonces** actualiza `company_name`, `city`, `vat`, `phone` y `country_id` (`BO`) en su `res.partner`, guarda los datos en sesión y redirige `303` a `step=3`.
- **Y cuando** falta `name` o `city`, no avanza y redirige `303` a `step=2`.

### E4. Estado seguro cuando no hay planes publicados
- **Dado** que todos los planes SaaS están despublicados (`website_saas_plans() == []`),
- **Cuando** un visitante (público o autenticado) abre `GET /checkout`,
- **Entonces** la página responde HTTP `200`, no arroja error de plantilla, muestra un aviso claro de que no hay planes publicados y ofrece un enlace hacia `/contactus`.

### E5. Cupón y descuento anual leídos desde `ir.config_parameter` con vencimiento
- **Dado** que un administrador configura `aei_website.annual_discount_percent = "15"`, `aei_website.coupon_code = "PROMO20"`, `aei_website.coupon_discount_percent = "20"` y `aei_website.coupon_expires_at` en una fecha futura (o vacío),
- **Cuando** el cliente abre `/checkout?plan=starter&cycle=annual&mode=paid` y envía `POST /checkout/coupon` con `coupon=promo20`,
- **Entonces** el cálculo anual aplica `15%` (y las etiquetas muestran `−15%` / `15%`), el cupón aplica `20%` sobre el subtotal anual y `POST /checkout/coupon` con `coupon_action=clear` lo quita.
- **Y cuando** `aei_website.coupon_expires_at` tiene una fecha pasada (según hora de Bolivia `UTC-4`) o un formato inválido, el cupón es rechazado con aviso visible de vencimiento y el descuento aplicado es `Bs 0,00`.
- **Y cuando** el código ingresado no coincide con el configurado, el descuento es `Bs 0,00` y se muestra un aviso de cupón inválido.
- **Y cuando** los porcentajes configurados son inválidos (negativos, >90 o texto no numérico), el sistema cae de forma segura a los valores por defecto (`20%` anual, `10%` cupón).

### E6. Confirmación de Paso 3 (`POST /checkout/confirm`) en prueba gratuita y pago QR
- **Dado** un usuario autenticado con empresa cargada en sesión,
- **Cuando** envía `POST /checkout/confirm` sin `accept_terms`, redirige `303` a `step=3` sin confirmar ningún pedido.
- **Cuando** envía `POST /checkout/confirm` con `mode=trial` y `accept_terms=1`, confirma el pedido del checkout con total `0,00`, activa la suscripción con próxima fecha a +15 días y redirige `303` a `step=done`.
- **Cuando** envía `POST /checkout/confirm` con `mode=paid`, `accept_terms=1` y el proveedor `qr_ganadero` en `state='test'`, marca la transacción como `done` y redirige `303` a `step=done`.
- **Cuando** el proveedor `qr_ganadero` está en `state='enabled'`, `POST /checkout/confirm` en `mode=paid` rechaza la confirmación manual y mantiene al usuario en `step=3`.

### E7. Redirección desde `/shop/cart/update` y `/shop/cart`
- **Dado** un plan SaaS publicado (p. ej. `Pro`),
- **Cuando** el cliente envía `POST /shop/cart/update` con `product_id`, `aei_mode=trial` y `aei_cycle=annual`,
- **Entonces** recibe redirección `303` hacia `/checkout?plan=pro&cycle=annual&mode=trial`.
- **Y cuando** el carrito de `website_sale` contiene una línea con ese plan SaaS y el cliente abre `GET /shop/cart`,
- **Entonces** recibe redirección `303` hacia `/checkout?plan=pro&cycle=monthly&mode=paid`.

## 4. Plan de Verificación de Seguridad (DevSecOps)

- **CSRF estricto:** Ninguna ruta `POST` (`/checkout/company`, `/checkout/prepare-qr`, `/checkout/coupon`, `/checkout/confirm`, `/shop/cart/update`) deshabilita CSRF (`csrf=False` prohibido). Todos los formularios QWeb incluyen `<input type="hidden" name="csrf_token" t-att-value="request.csrf_token()"/>`.
- **Ausencia de efectos secundarios en `GET`:** `GET /checkout` jamás crea/modifica `sale.order` ni `payment.transaction` ni realiza llamadas salientes al banco, cerrando vectores de CSRF vía `GET`, consumo de cuota bancaria por prefetch/crawlers y corrupción de pedidos borrador.
- **Autorización y propiedad de recursos:** `POST /checkout/company`, `POST /checkout/prepare-qr` y `POST /checkout/confirm` exigen `auth="user"`. Al resolver `session["aei_checkout_order_id"]`, se valida en servidor que `order.partner_id == self.env.user.partner_id` y `order.state == "draft"`, impidiendo acceso o mutación sobre pedidos de otros clientes (IDOR).
- **Validación y fail-closed en parámetros:** Los porcentajes de descuento se acotan al rango `[0, 90]`, los códigos de cupón se sanean (`[A-Z0-9_-]`, máximo 30 caracteres) y se comparan en tiempo constante (`hmac.compare_digest`), y una fecha de vencimiento mal formada falla en modo cerrado (trata el cupón como vencido).
- **Prevención de XSS y reglas estáticas:** Todas las plantillas usan escape automático de QWeb (`t-out`), prefijo `aei-` obligatorio sin Bootstrap y cero uso de `innerHTML`/`outerHTML`/`document.write`.
- **Entorno de pruebas aislado:** Las pruebas HTTP de Odoo corren exclusivamente sobre `127.0.0.1:8099` contra la base descartable `aei_test` y con las llamadas de red al banco simuladas (`unittest.mock.patch`).

## 5. Criterios de Aceptación

- [x] Todas las pruebas nuevas fallan antes de implementar los cambios (fase Red) y pasan tras la implementación (fase Green).
- [x] Las pruebas existentes de `aei_website` (incluida `TestStaticRules`) pasan sin regresiones (110/111 en verde; el único fallo es el preexistente de `#top` en `test_pricing_page.py`).
- [x] `python3 .github/scripts/structure_gate.py` reporta `0 new violation(s)` y ningún archivo nuevo o modificado supera el límite de líneas.
- [ ] `flake8` y `bandit` pasan limpios en CI (no instalados localmente; sintaxis verificada con `py_compile` y sin patrones inseguros).
- [x] Versión de `addons/aei_website/__manifest__.py` actualizada a `18.0.1.8.0`.
- [x] `HU-05` marcada como `[x]` en `docs/wiki/HU-OFICIALES/BACKLOG_HISTORIAS_DE_USUARIO_Y_ESTADO_PROYECTO.md` y documentación del módulo actualizada.
