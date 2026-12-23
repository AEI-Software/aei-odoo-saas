# Auditoría Completa del Proyecto y Backlog de Historias de Usuario (`HU-01` a `HU-27`)

- **Proyecto:** AEI Software — Plataforma Odoo 18 SaaS Multi-Tenant + Pasarela QR Banco Ganadero v1.17.4 + MCP Claude (K3s)
- **Fecha de actualización:** 22/12/2026 — **cierre completo `[x]` de `HU-09` y `HU-10`** (certificación en vivo contra Producción del Banco Ganadero `bgprod/empresas` en `www.aeisoftware.com`: cobro real de `Bs 1,00` en `PEDIDO S00260`, notificación entrante real del banco `POST /payment/qr_ganadero/login` + `POST /payment/qr_ganadero/payments` `HTTP 200` a las `20:15:36 UTC`, avance automático a `step=done`, suscripción activa, aprovisionamiento y correos reales por Brevo; `17` historias / `119 h` cerradas), 21/12/2026 — **cierre completo `[x]` de `HU-20`** (simulador de QR vencido en `SimulatedBank` con calendario de Bolivia + `expire()` + rechazo de `pay()` sobre QR vencido/anulado + escenario `expired` en el proveedor y `117/117` pruebas en verde en `payment_qr_ganadero`), **avance de código y pruebas en `HU-19` `[~]`** (`/privacy`, condiciones de soporte en `/terms#soporte`, títulos en español en acceso y redirección de `/shop` → `175/175` en `aei_website`; resta solo aprobación legal externa de `/terms` y `/privacy`), **avance de código y pruebas en `HU-18` `[~]`** (`TestPricingPage` corregido → **`406/406` en verde**, `db_maxconn` + límites de memoria/tiempo + `CONNECTION LIMIT` en PG + tests `DELETE /gc/dbs` → **`62/62` en `portal/`**, `ci-cd.yml` con pruebas bloqueantes y sin `continue-on-error`, `ci.yaml` encadenado con `trivy image`; pendiente confirmar primera corrida real en GitHub Actions), **avance de código y pruebas en `HU-17` `[~]`** (ruta real `/var/lib/odoo/filestore`, `set -euo pipefail`, `pg_dumpall --globals-only`, respaldo de clientes suspendidos con pod auxiliar `readOnly` y RBAC por namespace, cifrado cliente AES-256 + TLS verificado, `restore-drill.sh` y `18/18` pruebas; pendiente bucket S3 externo y Simulacro #1 en vivo en `HU-24`), **avance de código y pruebas en `HU-16` `[~]`** (listas blancas, auth fail-closed, `Secret/odoo-conf`, ACLs en Odoo, aislamiento portal/tickets, bloqueo `AEI_BANK_SIMULATION=0`, retiro de `payment_qr_mercantil`, K8s/NetworkPolicy/rate-limit, depuración de secretos y `gitleaks`; pendientes solo rotación viva de claves PG/Grafana y separación física de Producción en `HU-24`), **cierre completo `[x]` de `HU-15`** (mora sobre facturas vencidas, reactivación al pagar, cancelación al fin del período pagado y plazos iguales en correos y términos), y 19/12/2026 — **de `HU-14`** (tarjetas del portal con la marca AEI) y **de `HU-13`** (Staging apuntado a `main`, 5 módulos migrados, cola de correo a 5 min, Brevo SMTP activo y verificado en vivo en `https://www.aeisoftware.com` con entrega real de correos y enlace de contraseña de un solo uso; avance de Brevo registrado en `HU-08`) y alcance de `v1.0` recortado y aprobado (lo que salió está en `BACKLOG_V1_1_FUTURO`). Antes, 18/12/2026 (las 29 historias primordiales de `v1.0` están en lenguaje natural de negocio con notas técnicas en bloques plegables; incluye cierre completo `[x]` de `HU-11A`, `HU-11B`, `HU-12`, auditoría y cierres verificados de `HU-02B`, `HU-05`, `HU-07`, `HU-08`, `HU-09`, `HU-10`, `HU-20`, `HU-14`/`HU-19`, `HU-27` MCP Opción A y calendario objetivo de lanzamiento 08/01/2027)
- **Leyenda de estado para tu Backlog:**
  - `[x]` = **Completado, implementado y verificado en código**
  - `[~]` = **Parcial: hay una base funcional, pero la auditoría encontró huecos verificados (se listan como criterios pendientes)**
  - `[ ]` = **Pendiente (sin iniciar, o a la espera de un dato externo como la respuesta del Banco Ganadero)**

---

## PARTE 1 — REVISIÓN TÉCNICA SEPARADA POR CAPAS Y MÓDULOS

### 1.1. Desarrollo Frontend (`addons/aei_website` — Separación de Vistas, Estilos, JS y Lógica)

El módulo `addons/aei_website` (`v18.0.1.12.0`) está estructurado separando estrictamente la presentación (QWeb/CSS/JS) de la lógica de negocio (modelos Python en subcarpetas):

| Capa / Submódulo | Archivos Principales | Qué hace exactamente | Estado |
| :--- | :--- | :--- | :---: |
| **Catálogo y Planes (`models/plans/` y `models/catalog/`)** | [product_template.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/plans/product_template.py), [plan_pricing.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/plans/plan_pricing.py), [website_catalog.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/catalog/website_catalog.py), [modules.json](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/catalog/modules.json) | Lee precios en `Bs`, usuarios, GB y horas de soporte desde `sale.subscription.template`; calcula en servidor el descuento anual (-20 %) y el ahorro en Bolivianos; sirve la matriz de módulos y reportes por plan. | `[x]` |
| **Portada Principal (`/`) (`views/home/`)** | [homepage.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/homepage.xml), [hero.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/hero.xml), [clients.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/clients.xml), [processes.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/processes.xml), [profiles.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/profiles.xml), [plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/plans.xml), [faq.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/faq.xml), [cta.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/cta.xml) | Reemplaza el cromo nativo de Odoo (`no_header`/`no_footer`), muestra el Hero interactivo, clientes, procesos, selector de perfiles empresariales, tarjetas de planes, modales de detalle y 8 preguntas frecuentes. | `[x]` |
| **Página Dedicada de Planes y Precios (`/pricing`) (`views/pricing/`)** | [pricing_page.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/pricing/pricing_page.xml), [pricing_comparison.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/pricing/pricing_comparison.xml) | Vista dedicada `/pricing` con las 3 tarjetas de planes, los 4 checks inferiores, notas legales, tabla comparativa interactiva de módulos (`#modulos`) con filtros por grupo (`Todos los módulos`, `Finanzas`, `Operación`, `Plataforma`) y sección de reportes (`#reportes`). | `[x]` |
| **Autenticación y Botón "Ojito" (`/account`, `/web/login`, `/web/signup`, `/web/reset_password`) (`views/account/`)** | [login_layout.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/account/login_layout.xml), [login_forms.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/account/login_forms.xml), [public_pages.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/controllers/public_pages.py) | Viste el motor real `auth_signup` de Odoo 18 con estética AEI, ordena los campos (`Tu nombre`, `Correo electrónico`, `Contraseña`, `Confirmar contraseña`) e incorpora el botón de visualización de contraseña ("ojito" `.fa-eye` / `.fa-eye-slash`). | `[x]` |
| **Contacto Institucional (`/contactus` y `/contactus-thank-you`) (`models/contact/`, `views/contact/`)** | [website_contact.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/contact/website_contact.py), [contact_rate_limit.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/contact/contact_rate_limit.py), [contact_recaptcha.js](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/static/src/js/contact_recaptcha.js), [contactus.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/contact/contactus.xml) | Selector `rubro` obligatorio (cliente y servidor, con campo obligatorio al elegir `Otro`), `asunto` opcional con valor automático, rechazo de `\r\n`, escape HTML, remitente corporativo (`Reply-To` visitante), anti-spam en 3 capas y entrega SMTP inmediata con aviso honesto HTTP `503` si falla. Brevo SMTP ya está activo y entregando correos reales en Staging con cron de correo cada 5 min (`19/12/2026`). **Pendiente de pase a Producción:** restaurar destinatario comercial oficial y aplicar las reglas perimetrales en el entorno productivo. | `[~]` |
| **Wizard de Contratación en 3 Pasos (`/checkout`) (`controllers/checkout.py`, `models/checkout/`, `views/checkout/`)** | [checkout.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/controllers/checkout.py), [website_checkout.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout.py), [website_checkout_qr.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_qr.py), [website_checkout_order.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_order.py), [checkout_pricing_config.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/checkout_pricing_config.py), [checkout_page.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_page.xml), [checkout_steps.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_steps.xml), [checkout_payment.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_payment.xml), [checkout_done.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_done.xml) | Intercepta `/shop/cart` para llevar al cliente al flujo guiado de 3 pasos (**1. Tu cuenta**, **2. Tu empresa**, **3. Activación de prueba 15 días o Pago QR Banco Ganadero**) con resumen lateral en `Bs`, cupón y descuento anual configurables desde Ajustes → Sitio web (con vencimiento opcional), `GET /checkout` 100% de solo lectura, pedido borrador aislado por sesión, generación/reintento de QR vía `POST /checkout/prepare-qr` con `csrf_token` y estado vacío seguro sin planes publicados (`HU-05` cerrada el 10/12/2026). *(Pendientes de `HU-12`/`HU-13`: limitar pruebas gratuitas por cuenta y construir `step=done` desde el pedido real.)* | `[x]` |
| **Interactividad Cliente y Animaciones Bidireccionales (`static/src/js/landing.js`, `static/src/css/`)** | [landing.js](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/static/src/js/landing.js), `foundation/` y `refinements/` | Controla en cliente: conmutador Mensual/Anual, pestañas de Hero/Perfiles, filtros de tabla comparativa, modales `<dialog>`, botón "ojito" de contraseña y animaciones de entrada/salida al hacer scroll hacia abajo y hacia arriba (sin usar Bootstrap ni `innerHTML`). | `[x]` |
| **Estética AEI en el Portal de Clientes (`/my`)** | [portal_layout.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/portal/portal_layout.xml), [portal_aei.css](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/odoo_k8s_saas_subscription/static/src/css/portal_aei.css) | `/my` y sus sub-rutas ya usan el encabezado y pie de AEI (con enlace Cerrar sesión) en lugar de la barra nativa, sin Google Fonts y sin la palabra Odoo (11/12/2026). Las tarjetas de `/my` (Pedidos, Facturas, Suscripciones, Tickets) ya usan la paleta y las tipografías de AEI (`19/12/2026`); el orden interno del CSS pasa a `v1.1`. | `[x]` |
| **Marca blanca y SEO (`views/white_label.xml`, `models/pages/page_seo.py`, `models/pages/website_social_accounts.py`)** | [white_label.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/white_label.xml), [page_seo.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/pages/page_seo.py), [website_social_accounts.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/pages/website_social_accounts.py), [privacy_page.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/white_label/privacy_page.xml), [shop_redirect.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/controllers/shop_redirect.py) | Título, descripción y palabras clave de `/`, `/pricing` y `/contactus` sin «Odoo», `generator` neutro, badge oculto, redes limpias, páginas de error 400/403/404, correos del sistema y transaccionales con colores AEI, `/terms#soporte`, `/privacy`, títulos en español en `/web/login`/`/signup`/`/reset_password` y redirección de `/shop` (`21/12/2026`). **Pendiente externo:** aprobación legal formal del texto de `/terms` y `/privacy`. | `[~]` |

---

### 1.2. Integración con Banco Ganadero QR Empresarial v1.17.4 (`addons/payment_qr_ganadero`)

| Punto de la Especificación v1.17.4 | Archivos en `addons/payment_qr_ganadero` | Lo que ya está programado | Qué falta | Estado |
| :--- | :--- | :--- | :--- | :---: |
| **Punto 2 — Autenticación Saliente (`/qrcode/access`)** | [token_auth.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/token_auth.py), [bank_transport.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/bank_transport.py) | Envía cabecera `X-Api-Key`, valida `COD000`, cachea el JWT usando su `exp` real (~5 min) con margen de 30 s, renueva + reintenta una vez ante `401`/`500` (`15/12/2026`) y conectado en vivo contra Producción `https://api.bg.com.bo/bgprod/empresas` (`22/12/2026`). | Replicar credenciales en el servidor dedicado de Producción (`HU-24`) y confirmar con el banco la vigencia definitiva de los 4 dígitos del cobrador. | `[x]` |
| **Punto 3 — Generación de Orden QR (`/qrcode/collections`)** | [qr_requests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/qr_requests.py), [payment_transaction.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/payment_transaction.py) | Valida moneda (`BOB`/`USD`), monto `> 0`, tope **69.000,00 Bs**, `gloss` saneado a `[A-Za-z0-9 ]`, `expirationDate` en hora de Bolivia, imagen sin prefijo duplicado y `qrId` único; verificado en vivo en Paso 3 contra Producción (`bgprod/empresas`) generando QR real escaneable de `Bs 1,00` (`PEDIDO S00260`, `22/12/2026`). | Ninguno (`HU-09` cerrada `[x]`). | `[x]` |
| **Punto 4 — Lista de Órdenes Diarias (`/qrcode/transactions`)** | [qr_requests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/qr_requests.py) | Consulta por `startDate` y `endDate` (`ddmmyyyy`) el arreglo `orders`. | **El método existe, pero nadie lo invoca:** no hay pantalla, cron ni pruebas, y no valida el formato de fechas. Fuera del alcance de `v1.0`. | `[ ]` |
| **Punto 5 — Consulta de Estado (`/qrcode/status`) y Cron** | [status_sync.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/status_sync.py), [transaction_cron.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/transaction_cron.py), [status_polling.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/status_polling.py), [access.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/access.py) | Cron «QR Banco Ganadero: verificar pagos pendientes» cada 2 min (solo `enabled`, lote 50, aislamiento por transacción, post-proceso inmediato, bloqueo liberado antes de HTTP, throttle 10 s UTC, `transactionId` protegido, renovación reactiva `401` y preventiva >5 min probadas en `test_status_sync_session_expiry.py` el `18/12/2026`, `HU-11A` cerrada `[x]`); rutas QR protegidas por dueño o `access_token` firmado con respuesta uniforme, renovación de QR, pausa inmediata en pestaña oculta, backoff, tope de 30 min (`data-aei-expires-in="0"` corregido en QWeb) y redirección local estricta probados con `node --test` (9/9) y Odoo (124/124) el `18/12/2026` (`HU-11B` cerrada `[x]`). | Solo verificación visual opcional en navegador Windows (checklist de 3 min en `docs/specs/hu11b-payment-wait-privacy.md`). | `[x]` |
| **Punto 6 — Login Entrante del Banco (`/payment/qr_ganadero/login`)** | [bank_webhook.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/bank_webhook.py), [inbound_jwt.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/inbound_jwt.py), [bank_rate_limit.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/bank_rate_limit.py) | Valida `userName` y `password` en tiempo constante (`hmac.compare_digest`), exige formato alfanumérico al guardar y al autenticar, emite JWT `HS256` (1 h), limita intentos por IP y solo responde en modo `enabled` (`15/12/2026`); verificado en vivo recibiendo login real de Producción del Banco Ganadero (`22/12/2026 20:15:36 UTC`, `HTTP 200`). | Replicar credenciales en el servidor dedicado de Producción (`HU-24`). | `[x]` |
| **Punto 7 — Webhook Entrante de Pago (`/payment/qr_ganadero/payments`)** | [bank_webhook.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/bank_webhook.py), [payment_transaction.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/payment_transaction.py) | Verifica `Authorization: Bearer <jwt>` estricto (`HS256`, `exp`/`iat` numéricos), bloquea la fila antes de confirmar, ignora transacciones canceladas/en error, garantiza idempotencia y cuenta con pruebas HTTP (`15/12/2026`); verificado en vivo recibiendo pago real de `Bs 1,00` (`PEDIDO S00260`, `22/12/2026 20:15:36 UTC`, `HTTP 200`). | Ninguno (`HU-10` cerrada `[x]`). | `[x]` |
| **Punto 8 — Reglas de Formato y Seguridad** | [provider_fields.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/provider_fields.py), [website_checkout_order.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_order.py) | Restricción `@api.constrains` alfanumérica al guardar credenciales entrantes (`15/12/2026`), bloqueo de simulación manual cuando el proveedor está en `enabled` y candado `AEI_BANK_SIMULATION=0` para Producción (`16/12/2026`). | Confirmar con el banco el prefijo `/payment/qr_ganadero/` y configurar `AEI_BANK_SIMULATION=0` en `odoo-admin` (`HU-22`). | `[~]` |

---

### 1.3. Automatización Post-Pago y Aprovisionamiento Kubernetes (`odoo_k8s_saas_subscription`, `odoo_k8s_saas`, `portal/`)

| Componente | Archivos | Qué hace | Estado |
| :--- | :--- | :--- | :---: |
| **Facturación y Suscripción Automática** | `odoo_k8s_saas/models/naming/`, `odoo_k8s_saas/models/provisioning/`, `odoo_k8s_saas/models/saas_sale.py`, `odoo_k8s_saas_subscription/models/sale_subscription.py` | Punto único de arranque tras commit (`cr.postcommit`) con correo una sola vez; subdominio desde el nombre de empresa con nombres reservados; sin ambiente antes de factura pagada (salvo prueba gratuita); una prueba gratuita por empresa (NIT o dominio corporativo); un ambiente por línea con índice único (`16/12/2026`). Facturación anual, estados reales, factura PDF desacoplada y «Advanced» cerrados en `HU-12`; mora sobre facturas vencidas, reactivación al pagar y cancelación al fin del período pagado cerrados en `HU-15` (`21/12/2026`). | `[x]` |
| **Orquestador FastAPI y Manifiestos K8s** | [instances.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/routers/instances.py), [validators.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/validators.py), [reserved.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/reserved.py), [status.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/status.py), [tenant_lock.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/tenant_lock.py), [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py) | Crea rol/BD en PostgreSQL (`REVOKE ALL ... FROM PUBLIC`) y despliega en K3s namespace, `Secret` (`odoo-secret` y `odoo-conf` `0440`), `ResourceQuota`, `NetworkPolicy` (egress `:443` bloqueando privados/metadata y portal acotado por `PORTAL_NAMESPACE`), `PVC`, `Deployment` non-root (`alpine/git:2.47.2` + `GIT_ASKPASS`) e `Ingress`. Rechaza reservados y slugs inválidos en las 12 rutas y `gc.py`, valida por lista blanca `install_modules`/`custom_image`/`odoo_version`/`addons_repos`/`storage_gi`/`plan`/`odoo_conf`, `API_KEY` fail-closed + `compare_digest`, `/docs` cerrado y `/metrics` protegido (`49/49` pruebas en verde, `21/12/2026`). Pendiente despliegue en clúster y separación física de BD en `HU-24`. | `[x]` |
| **Servidor SMTP en Producción** | Configuraciones de Odoo (`ir.mail_server`) | Brevo SMTP (`smtp-relay.brevo.com:587`, cuenta `10755126`) ya está activo y verificado en Staging (`19/12/2026`): entrega real desde `info@aeisoftware.com` para `/contactus`, `mail_template_instance_provisioned` y `email_template_saas_credentials` (con enlace de un solo uso y `auto_delete=True`) y cron de cola cada 5 minutos. Pendiente replicar la misma configuración en el servidor exclusivo de Producción (`HU-24`/`HU-22`). | `[~]` |
| **Paquete del Tenant (Módulos por Plan)** | [saas_plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/saas_plans.xml), [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py) | **Hueco crítico:** en código, `Starter`, `Pro` y `Advanced` tienen vacíos `install_modules`, `addons_repos_json` y `custom_image`. Salvo carga manual en la base de datos, cada cliente nuevo se inicializa solo con `--init=base` sobre `odoo:18.0` (sin Ventas, Contabilidad ni los módulos de su plan). `v1.0` instala `aei-l10n-bo` pero con la emisión SIAT inactiva, por decisión del dueño del 09/12/2026, porque requiere trámites fiscales de AEI y de cada cliente. Ver `HU-21` y `HU-26`. | `[ ]` |
| **Documentación de Despliegue (`DEPLOY.md`)** | [DEPLOY.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/DEPLOY.md), [Branch-Strategy-and-Promotion.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Branch-Strategy-and-Promotion.md) | `DEPLOY.md` está desactualizado: todavía lista `portal:latest` y comandos `odoo -u payment_qr_mercantil,...` **omitiendo `payment_qr_ganadero`**. Ver `HU-22`. | `[~]` |
| **Entorno de Producción y ramas de código** | `docs/wiki/Environment-Status.md` *(rama `feat/cloud-portability`)*, [Branch-Strategy-and-Promotion.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Branch-Strategy-and-Promotion.md), [Production-Cloud-Environment.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Production-Cloud-Environment.md) | **Hueco crítico:** la documentación de `main` describe un entorno de producción en `10.40.2.x` que, según la de la rama `feat/cloud-portability`, fue desmantelado el 28/07/2026 («no hay entorno productivo activo»). `www.aeisoftware.com` se sirve hoy desde el laboratorio `cruzoil`. Además `main` y `18.0` divergieron (12 y 6 commits propios) y `feat/cloud-portability` tiene 42 commits que `main` no tiene. Ver `HU-23` y `HU-24`. | `[ ]` |
| **Servidor MCP de Claude con Restricción de Roles por Tenant en K3s (Opción A)** | `external_addons/muk_mcp` (`18.0.3.2.11`), `muk_mcp_access`, `aei_mcp_roles` *(por crear)*, [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py), [saas_plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/saas_plans.xml) | Por decisión del dueño (11/12/2026), `v1.0` adopta la **Opción A (`HU-27`, 6 h)**: cada instancia nueva (incluida prueba de 15 días) nace mono-BD (`dbfilter = ^<db>$`, sin requerir `dbfilter_from_header`) con `muk_mcp` + `muk_mcp_access` + `aei_mcp_roles` (roles opt-in, default `Read Only`, whitelist de modelos y guardrail ORM para `admin`), con **0 MB extra de RAM por cliente** y rate-limit en Traefik sobre `/mcp`. El pod `agent/` dedicado en Discuss (`AEI Assistant` de `feat/cloud-portability`) queda fuera de `v1.0`. | `[ ]` |

---

## PARTE 2 — BACKLOG COMPLETO DE HISTORIAS DE USUARIO (`HU-01` A `HU-27`)

> **Cómo leer esta tabla.** El estado refleja lo que se verificó leyendo el código (auditorías del 08–09/12/2026), no lo que se declaró en revisiones anteriores. Las historias con `[~]` ya tienen una base funcional, pero la auditoría encontró huecos que se listan como criterios pendientes dentro de cada historia. Las horas reflejan el **esfuerzo técnico estimado con apoyo de IA** (recalibradas al 50% el 09/12/2026); los tiempos de espera de terceros (banco, trámites fiscales, proveedor de infraestructura y aprobación legal) corren aparte.
>
> **Prioridad:** `P0` = bloquea el pase a producción (`18.0`) · `P1` = necesaria para operar con clientes reales · `P2` = mejora de experiencia o rendimiento · `Post` = siguiente sprint, después de producción.
>
> **Versión:** `v1.0` = obligatoria para salir a producción (primera versión). Todo lo demás está en `BACKLOG_V1_1_FUTURO`.
>
> **Formato de las historias `v1.0`:** lenguaje de negocio (historia, criterios y escenarios); los detalles de código, endpoints y archivos van en la nota plegable **Notas técnicas de implementación**.
>
> **Numeración (`21/12/2026`):** la `v1.0` va seguida, sin huecos (`HU-01` a `HU-27`). Las historias que pasaron a `v1.1` llevan el número de la historia de la que salen más una letra (`HU-01B`, `HU-06B`, `HU-11C`, `HU-18B`, `HU-21B`), como `HU-11A` y `HU-11B`. Están en `BACKLOG_V1_1_FUTURO`.
>
> **Etiqueta `(Técnico)`:** historias de infraestructura, seguridad, integraciones servidor-a-servidor o pruebas internas; QA funcional puede omitirlas porque se cierran desde desarrollo e infraestructura.

| Código | Historia de Usuario | Horas Estimadas | Prioridad | Versión | Estado |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **HU-01** | Presentación comercial e identidad visual en la página de inicio | **8 h** | — | `v1.0` | `[x]` |
| **HU-02** | Comparación transparente de planes de suscripción y capacidades incluidas | **4 h** | — | `v1.0` | `[x]` |
| **HU-02B** | **NUEVA** — Anuncio visible de integración MCP con Claude en cada plan y comparativa *(subhistoria de HU-02)* | **2 h** | P1 | `v1.0` | `[x]` |
| **HU-03** | Selector de pago Mensual vs. Anual con cálculo automático de descuento (-20%) | **3 h** | — | `v1.0` | `[x]` |
| **HU-04** | Consulta detallada de módulos, procesos operativos y matriz comparativa | **7 h** | — | `v1.0` | `[x]` |
| **HU-05** | Selección de plan y asistente de contratación en 3 pasos | **13 h** | — | `v1.0` | `[x]` |
| **HU-06** | Administración centralizada del catálogo de planes y precios desde el panel interno | **4 h** | — | `v1.0` | `[x]` |
| **HU-07** | Registro, inicio de sesión y recuperación segura de contraseña con vista opcional | **7 h** | — | `v1.0` | `[x]` |
| **HU-08** | Formulario de contacto comercial y solicitud de asesoría | **5 h** | P1 | `v1.0` | `[~]` |
| **HU-09** | Generación automática del código QR de cobro con Banco Ganadero | **10 h** | P0 | `v1.0` | `[x]` |
| **HU-10** (Técnico) | Confirmación automática de pago notificada por el Banco Ganadero | **11 h** | P0 | `v1.0` | `[x]` |
| **HU-11A** (Técnico) | Verificación periódica automática de pagos QR pendientes con el Banco Ganadero *(antes parte de HU-11)* | **6 h** | P0 | `v1.0` | `[x]` |
| **HU-11B** | Pantalla de espera de pago con avance automático y protección de privacidad *(antes parte de HU-11)* | **3 h** | P1 | `v1.0` | `[x]` |
| **HU-12** | Facturación automática, activación de suscripción y creación del ambiente privado del cliente | **10 h** | P0 | `v1.0` | `[x]` |
| **HU-13** | Pantalla de confirmación con acceso real al ambiente y entrega segura de credenciales | **7 h** | P1 | `v1.0` | `[x]` |
| **HU-14** | Diseño de marca AEI Software en el Portal de Clientes | **8 h** | P1 | `v1.0` | `[x]` |
| **HU-15** | Ciclo de vida de suscripciones: renovación, suspensión por mora y reactivación automática | **9 h** | P0 | `v1.0` | `[x]` |
| **HU-16** (Técnico) | **NUEVA** — Protección de la plataforma y aislamiento entre ambientes de prueba, producción y clientes | **16 h** | P0 | `v1.0` | `[~]` |
| **HU-17** (Técnico) | **NUEVA** — Respaldos verificables de cada cliente y simulacro de restauración | **8 h** | P0 | `v1.0` | `[~]` |
| **HU-18** (Técnico) | **NUEVA** — Pruebas automáticas continuas y estabilidad del servicio ante alta demanda | **7 h** | P1 | `v1.0` | `[~]` |
| **HU-19** | **NUEVA** — Marca blanca total (sin menciones a terceros) y términos legales propios | **10 h** | P1 | `v1.0` | `[~]` |
| **HU-20** (Técnico) | **NUEVA** — Banco Ganadero simulado para pruebas completas sin depender del banco | **7 h** | P1 | `v1.0` | `[x]` |
| **HU-21** | **NUEVA** — Ambiente del cliente listo en español de Bolivia con los módulos de su plan y SIAT preinstalado | **10 h** | P0 | `v1.0` | `[ ]` |
| **HU-22** | **NUEVA** — Certificación integral previa al lanzamiento y pase oficial a Producción (`v1.0`) | **6 h** | P0 | `v1.0` | `[ ]` |
| **HU-23** (Técnico) | **NUEVA** — Definición de una única versión oficial de lanzamiento (`v1.0`) entre pruebas y producción | **4 h** | P0 | `v1.0` | `[~]` |
| **HU-24** (Técnico) | **NUEVA** — Entorno de producción real, independiente del laboratorio y dimensionado para clientes | **10 h** | P0 | `v1.0` | `[ ]` |
| **HU-25** (Técnico) | **NUEVA** — Operación y soporte del lanzamiento: alertas, verificación por alta, canal de incidentes y guía operativa | **5 h** | P1 | `v1.0` | `[ ]` |
| **HU-26** | **NUEVA** — Promesa comercial transparente sobre la facturación SIAT en `v1.0` | **3 h** | P0 | `v1.0` | `[ ]` |
| **HU-27** | **NUEVA** — Conexión segura del asistente de inteligencia artificial (Claude) con permisos por rol | **6 h** | P1 | `v1.0` | `[ ]` |
| **TOTAL `v1.0`** | **29 historias para la 1ra versión oficial (119 h cerradas · 50 h parciales · 40 h sin iniciar)** | **209 h** | — | `v1.0` | — |

---

### HU-01: Presentación comercial e identidad visual en la página de inicio — (8 horas)

**Como** Cliente que ingresa por primera vez al sitio web de AEI Software,  
**Quiero** ver una página de inicio clara, moderna y confiable que me muestre la propuesta de valor del sistema, las empresas bolivianas que ya confían en la plataforma, un recorrido por rubros de negocio, animaciones fluidas al desplazarme y las respuestas a las preguntas más frecuentes,  
**Para** entender rápidamente cómo el sistema se adapta a mi empresa y tomar confianza antes de contratar.

**Criterios de Aceptación:**
- [x] La página de inicio presenta un encabezado propio de la marca con acceso rápido a Inicio, Planes y precios, Módulos, Nosotros, Contáctanos, Iniciar sesión y botón destacado «Pruébalo gratis ↗».
- [x] La portada principal comunica de forma directa el beneficio del sistema ERP en la nube con facturación SIAT e incluye una vista previa interactiva con 3 pestañas (Ventas y facturación, Flujo de caja e Inventario y compras).
- [x] Se muestra la franja de respaldo comercial con las empresas clientes que ya operan con la plataforma.
- [x] El visitante puede cambiar entre los distintos perfiles de empresa (Comercializadora, Importadora, Servicios e Industrial) para ver cómo se adapta el sistema a su rubro.
- [x] La página incluye una sección desplegable con las 8 preguntas frecuentes comerciales y operativas más comunes, un pie de página institucional completo y animaciones suaves al subir y bajar por la página.

**Escenario Gherkin:**
```gherkin
Escenario: Visitante recorre la página de inicio y consulta cómo aplica el sistema a su rubro
  Dado que el Cliente ingresa a la página principal de AEI Software
  Cuando recorre la portada y llega a la sección de perfiles empresariales
  Y selecciona el rubro "Importadora y distribuidora"
  Entonces la pantalla actualiza la recomendación mostrando el enfoque operativo para importaciones y distribución
  Y al desplazarse hacia el final puede abrir cualquiera de las 8 preguntas frecuentes para despejar sus dudas comerciales
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Módulo `addons/aei_website` (`views/homepage.xml` y `views/home/*.xml`): oculta la barra superior nativa (`no_header`/`no_footer`) y renderiza hero, clientes, procesos, perfiles, planes, FAQ y CTA.
> - Interactividad y animaciones bidireccionales en `static/src/js/landing.js` sin Bootstrap ni `innerHTML`.
> - Nota: el criterio sobre el texto de facturación SIAT se ajusta al cerrar `HU-26`.

---

### HU-02: Comparación transparente de planes de suscripción y capacidades incluidas — (4 horas)

**Como** Cliente que busca contratar el sistema,  
**Quiero** comparar en una misma vista los tres planes disponibles (Starter, Pro y Advanced) con su precio en Bolivianos, cantidad de usuarios permitidos, espacio de almacenamiento, horas de soporte mensual y cantidad de reportes incluidos,  
**Para** identificar qué plan se ajusta al tamaño actual de mi empresa y a mi presupuesto.

**Criterios de Aceptación:**
- [x] Se muestran los tres planes ordenados de menor a mayor precio: Starter (Bs 349/mes), Pro (Bs 649/mes) y Advanced (Bs 1.290/mes).
- [x] Cada tarjeta de plan detalla claramente los recursos incluidos: cantidad de usuarios, almacenamiento en gigabytes, horas de soporte al mes y cantidad de reportes operativos.
- [x] El plan Pro se resalta visualmente con el distintivo «Más elegido» para guiar la decisión del cliente hacia la opción más equilibrada.
- [x] Todos los precios se muestran expresados en Bolivianos (Bs) con el formato numérico estándar del país.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente compara las capacidades y precios de los tres planes disponibles
  Dado que el Cliente se ubica en la sección de Planes de la página principal o en la página de precios
  Cuando revisa las tarjetas de suscripción disponibles
  Entonces visualiza el plan "Starter" a Bs 349 al mes con 3 usuarios, 10 GB de espacio y 2 horas de soporte
  Y visualiza el plan "Pro" destacado como "Más elegido" a Bs 649 al mes con 10 usuarios, 25 GB de espacio y 5 horas de soporte
  Y visualiza el plan "Advanced" a Bs 1.290 al mes con 50 usuarios, 50 GB de espacio y 10 horas de soporte mensual
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Rutas `/` y `/pricing`; datos dinámicos servidos desde `addons/aei_website/models/plans/product_template.py` y `plan_pricing.py` vinculados a `sale.subscription.template`.

---

### HU-02B: Anuncio visible de integración MCP con Claude en cada plan y comparativa — (2 horas) *(subhistoria de HU-02)*

**Como** Cliente que evalúa los planes de AEI Software en la página principal o en la página de precios,  
**Quiero** ver destacado en cada servicio (Starter, Pro y Advanced) que incluye la conexión segura por MCP con Claude y control de permisos por rol,  
**Para** reconocer de inmediato el diferencial de inteligencia artificial incluido en todos los planes y revisar su alcance detallado antes de contratar.

**Criterios de Aceptación:**
- [x] Cada tarjeta de plan (Starter, Pro y Advanced) en la página principal y en la página de precios muestra el distintivo de integración MCP con Claude indicando que funciona desde celular o laptop con permisos por rol (`17/12/2026`).
- [x] El equipo comercial puede activar, ocultar o personalizar el título y subtítulo del anuncio MCP en cada plan desde la ficha interna de productos sin tocar código ni alterar la lista editable de características del plan (`16/12/2026`).
- [x] La ventana «Ver módulos y procesos» de cada plan, la matriz comparativa de la página de precios y la franja de beneficios comunes muestran la conexión IA con Claude (MCP) desde celular o laptop incluida en los tres planes (`17/12/2026`).
- [x] El anuncio mantiene la marca blanca de AEI Software, contrasta correctamente tanto en tarjetas claras como en la tarjeta oscura de Advanced, y cuenta con pruebas automatizadas TDD (`16/12/2026`).
- [x] Verificación visual en navegador (escritorio y móvil) del distintivo en tarjetas claras, tarjeta oscura y tabla comparativa.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente visualiza el anuncio de MCP con Claude en todos los planes y en la comparativa
  Dado que el Cliente ingresa a la página principal o a la página de Planes y Precios
  Cuando revisa las tarjetas de los planes Starter, Pro y Advanced
  Entonces cada tarjeta muestra el distintivo "MCP con Claude incluido" con "Desde tu celular o laptop · Permisos por rol"
  Y al abrir "Ver módulos y procesos" o filtrar por "Plataforma" en la comparativa ve el detalle de la conexión IA con Claude desde celular o laptop incluida en los tres planes
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - SDD en `docs/specs/aei-website-mcp-claude-announcement.md`; entregado en `addons/aei_website` `18.0.1.11.0` (`16/12/2026`).
> - Campos editables por producto en `models/plans/plan_fields.py` (`aei_plan_mcp_enabled`, `aei_plan_mcp_title`, `aei_plan_mcp_subtitle`), defaults en `plan_copy.py`, seed no destructivo en `plan_seed.py`, proyección en `product_template.py` y pestaña `SaaS Plan` en `views/plans/product_plan_form.xml`.
> - Plantilla compartida `aei_website.mcp_badge` (`views/layout.xml`) usada en `views/home/plan_card.xml` y `views/home/plan_dialogs.xml`; entrada `mcp_claude` (`group: platform`, `level: 0`) en `data/catalog/modules.json` (16 módulos, 17 filas en `/pricing#modulos`); check en `views/pricing/pricing_page.xml`; tokens `--aei-mcp-*` en `tokens.css` y estilos en `foundation/components/badges.css`, `refinements/components/badges.css` y `dialog.css`.
> - Suite TDD `tests/test_plan_mcp_announcement.py` (5/5 en verde) + `test_static_rules.py` y `test_branding_guard.py` en verde (139/140 en `/aei_website`, única falla preexistente en encabezado de `/pricing`); `structure_gate.py` con 0 violaciones nuevas.

---

### HU-03: Selector de pago Mensual vs. Anual con cálculo automático de descuento (-20%) — (3 horas)

**Como** Cliente que evalúa el costo de la suscripción a mediano plazo,  
**Quiero** alternar entre la modalidad de pago Mensual y la modalidad Anual (-20%) y ver al instante cuánto pagaría por mes en promedio, cuál es el monto total anual y cuánto dinero ahorro al año en cada plan,  
**Para** decidir si me conviene aprovechar el descuento por pago anual.

**Criterios de Aceptación:**
- [x] Sobre las tarjetas de planes se muestra un selector visible con las opciones Mensual y Anual (-20%).
- [x] Por defecto, la página inicia mostrando los precios de facturación mensual flexible.
- [x] Al seleccionar Anual (-20%), las tres tarjetas actualizan automáticamente su valor al precio mensual equivalente con el 20% de descuento aplicado.
- [x] En modalidad anual, cada tarjeta muestra el monto total a facturar en el año y una etiqueta destacada con el ahorro exacto en Bolivianos (por ejemplo, en el plan Starter: equivalente a Bs 279,20/mes, Bs 3.350,40 facturados al año y ahorro de Bs 837,60 al año).
- [x] Al volver a presionar Mensual, las tarjetas regresan de inmediato a los valores mensuales originales sin recargar la página.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente activa la modalidad anual para conocer su ahorro en Bolivianos
  Dado que el Cliente está viendo la sección de planes en modalidad "Mensual"
  Y el plan "Starter" muestra un valor de Bs 349 al mes
  Cuando el Cliente selecciona la opción "Anual (-20%)" en la barra de facturación
  Entonces la tarjeta del plan "Starter" actualiza su precio a Bs 279,20 por mes
  Y muestra la leyenda "Bs 3.350,40 facturados al año" junto con el beneficio "Ahorras Bs 837,60 al año"
  Y la tarjeta del plan "Pro" actualiza su precio a Bs 519,20 por mes indicando "Ahorras Bs 1.557,60 al año"
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Cálculo en servidor en `addons/aei_website/models/plans/plan_pricing.py` usando el porcentaje configurado (`aei_website.annual_discount_percent`), con conmutación en cliente en `static/src/js/landing.js`.

---

### HU-04: Consulta detallada de módulos, procesos operativos y matriz comparativa — (7 horas)

**Como** Cliente que necesita confirmar si el sistema cubre las áreas operativas de mi negocio,  
**Quiero** abrir una ventana de detalle desde cada módulo o plan, y además contar con una página dedicada de Planes y Precios con una tabla comparativa filtrable por área empresarial,  
**Para** saber exactamente qué procesos y reportes vienen incluidos en Starter, Pro y Advanced antes de contratar.

**Criterios de Aceptación:**
- [x] En la sección de módulos de inicio, cada área operativa cuenta con un botón «Explorar procesos» que abre una ventana emergente con todos los flujos que resuelve ese módulo y desde qué plan está disponible.
- [x] En cada tarjeta de plan, el botón «Ver módulos y procesos» abre una ventana emergente con el resumen completo del plan, sus capacidades y el listado exacto de módulos y procesos que incluye.
- [x] La página dedicada de Planes y Precios presenta las 3 tarjetas de planes, los 4 distintivos de garantía («Instancia privada», «Facturación SIAT*», «Roles y contador», «Respaldos y exportación») y las notas aclaratorias legales.
- [x] La matriz comparativa permite filtrar por grupo («Todos los módulos», «Finanzas», «Operación», «Plataforma») y detalla los 7 reportes base de Starter y los 15 reportes de Pro y Advanced.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente filtra la matriz comparativa de módulos en la página de precios
  Dado que el Cliente ingresa a la página dedicada de Planes y Precios
  Cuando se desplaza hasta la tabla comparativa de módulos y selecciona el filtro "Operación"
  Entonces la tabla muestra únicamente los módulos del grupo Operación indicando con íconos qué plan incluye cada uno
  Y al bajar a la sección de reportes visualiza los 7 reportes financieros de Starter y los 8 reportes adicionales de Pro y Advanced
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Página `/pricing` (`#modulos`, `#reportes`), vistas en `addons/aei_website/views/pricing/pricing_page.xml` y `pricing_comparison.xml`, catálogo en `data/catalog/modules.json` y `models/catalog/website_catalog.py`.
> - Modales `<dialog>` y filtros gestionados en `static/src/js/landing.js`.
> - Nota: las referencias comerciales a SIAT se alinean al cerrar `HU-26`.

---

### HU-05: Selección de plan y asistente de contratación en 3 pasos — (13 horas)

**Como** Cliente que ya eligió el plan adecuado para su empresa,  
**Quiero** presionar el botón de contratación («Elegir Starter / Pro / Advanced» o «Probar 15 días gratis») y ser llevado a un asistente guiado de 3 pasos con diseño AEI Software («1. Tu cuenta», «2. Tu empresa», «3. Activación / Pago QR») sin pasar por un carrito genérico,  
**Para** completar mi registro, cargar los datos de mi negocio y activar mi suscripción o prueba gratuita en una sola experiencia clara y en Bolivianos.

**Criterios de Aceptación:**
- [x] Cada tarjeta de plan presenta dos botones de acción claros: «Probar 15 días gratis ↗» y «Elegir `<Nombre del Plan>`».
- [x] Al presionar cualquiera de los botones (o al intentar abrir el carrito de tienda), el sistema lleva directamente al asistente de 3 pasos con el plan, ciclo y modalidad elegidos, manteniendo únicamente el encabezado propio de AEI Software.
- [x] El panel derecho «TU SELECCIÓN» muestra en todo momento el plan elegido, permite alternar en vivo entre Mensual y Anual (-20%) o entre Prueba gratuita y Comprar ahora, calcula el total en Bolivianos (Bs) y permite aplicar cupones promocionales vigentes.
- [x] El Paso 1 («01 / TU CUENTA») permite crear una cuenta nueva o iniciar sesión; el Paso 2 («02 / TU EMPRESA») registra el tipo de cuenta, rubro, nombre de la empresa, NIT, teléfono y ciudad en la ficha del cliente; y el Paso 3 («03 / PAGO POR QR» o «03 / TU PRUEBA GRATUITA») presenta el código QR de pago o la activación directa de los 15 días sin tarjeta.
- [x] Visitar o recargar el asistente de contratación nunca crea pedidos ni cobros por accidente: el pedido y el código QR solo se generan cuando el cliente confirma explícitamente su empresa o solicita preparar el pago, sin interferir con otros pedidos pendientes de la misma cuenta (`10/12/2026`).
- [x] Si en algún momento no existieran planes publicados en el sitio, el asistente muestra un mensaje claro e invita a comunicarse por la página de contacto en lugar de mostrar un error (`10/12/2026`).
- [x] El equipo comercial puede configurar desde los ajustes del sitio el código del cupón, su porcentaje de descuento, su fecha de vencimiento (en hora de Bolivia) y el porcentaje de descuento anual; si no hay cupón activo, el campo de cupón se oculta automáticamente (`10/12/2026`).
- [x] El flujo completo de contratación (recarga segura, registro de empresa, cupones, prueba gratuita con vencimiento exacto a 15 días y preparación de pago QR) cuenta con verificación automatizada (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente selecciona el plan Pro y avanza por los 3 pasos del asistente de contratación
  Dado que el Cliente revisó los planes en la página de precios y decidió contratar el plan "Pro"
  Cuando presiona el botón "Elegir Pro"
  Entonces el sistema abre el asistente de contratación con el título "Ya casi es tuyo." y el resumen lateral por Bs 649,00
  Y una vez que completa el Paso 1 (Cuenta) y el Paso 2 (Datos de su empresa), avanza al Paso 3 donde visualiza el código QR de pago listo para escanear
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado en `aei_website` `18.0.1.8.0` (`10/12/2026`) y completado en `18.0.1.12.0` (`17/12/2026`): `controllers/checkout.py`, `models/checkout/website_checkout.py`, `website_checkout_qr.py`, `website_checkout_order.py`, `checkout_pricing_config.py`, `partner_checkout_fields.py` (`aei_account_kind` y `aei_business_industry` en `res.partner`), `views/checkout/*.xml`.
> - Redirección desde `/shop/cart` hacia `/checkout?plan=<plan>&cycle=<ciclo>&mode=<modo>`; oculta la barra nativa (`YourLogo`).
> - `GET /checkout` es estrictamente de solo lectura; el pedido del checkout queda aislado en sesión sin tocar otros borradores; la creación/reintento del QR corre en `POST /checkout/company` y `POST /checkout/prepare-qr` con `csrf_token`.
> - Sin planes publicados responde HTTP 200 con bloque `.aei-checkout-empty` y enlace a `/contactus`.
> - Parámetros en `ir.config_parameter` editables en **Ajustes → Sitio web**: `aei_website.coupon_code`, `coupon_discount_percent`, `coupon_expires_at` (evaluado en `America/La_Paz`) y `annual_discount_percent`. Datos de empresa guardados en `res.partner`.
> - Suite TDD: `test_checkout_flow.py`, `test_checkout_confirm_and_cart.py`, `test_checkout_pricing_settings.py`, `test_checkout_qr_payment.py` (incluye corrección de prueba gratuita a +15 días en `/checkout/confirm`).

---

### HU-06: Administración centralizada del catálogo de planes y precios desde el panel interno — (4 horas)

**Como** Administrador comercial de AEI Software,  
**Quiero** gestionar los nombres, precios, recursos incluidos (usuarios, almacenamiento y horas de soporte) y la visibilidad pública de cada plan directamente desde el panel administrativo, sin depender de cambios manuales en el diseño de la página,  
**Para** actualizar tarifas o pausar planes de forma inmediata y sin riesgo de mostrar información contradictoria a los clientes.

**Criterios de Aceptación:**
- [x] Si el Administrador modifica el precio de venta de un plan en el panel administrativo, la portada, la página de precios y el asistente de contratación actualizan automáticamente el precio mensual, el precio anual con descuento y el monto de ahorro anual.
- [x] Si el Administrador modifica la cantidad de usuarios, los gigabytes de almacenamiento o las horas de soporte del plan, el nuevo valor se refleja automáticamente en las tarjetas, en el asistente de contratación y en las ventanas de detalle.
- [x] Si el Administrador desactiva la publicación web de un plan, esa tarjeta deja de mostrarse al público de inmediato sin afectar la visualización de los demás planes.
- [x] Al actualizar el sistema en un entorno existente, los precios y nombres oficiales (Starter, Pro y Advanced) se mantienen coherentes sin perder la configuración comercial previa.
- [x] Desde la pestaña **SaaS Plan** de **Ventas → Productos**, el Administrador edita textos comerciales, orden, estilo visual, capacidades y publica planes nuevos sin tocar código, con una columna y filtro dedicados («Landing plans») para identificar qué productos aparecen en el sitio.

**Escenario Gherkin:**
```gherkin
Escenario: Administrador actualiza el precio de un plan y oculta temporalmente otro
  Dado que los planes "Starter", "Pro" y "Advanced" se encuentran publicados en el sitio web
  Cuando el Administrador ingresa al panel de gestión y cambia el precio del plan "Pro" a Bs 700
  Y desmarca la opción de publicación web del plan "Advanced"
  Entonces un Cliente que visite el sitio verá únicamente los planes "Starter" y "Pro"
  Y el plan "Pro" mostrará automáticamente el nuevo precio de Bs 700 al mes y su nuevo cálculo anual con descuento
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado en `aei_website` `18.0.1.6.0`: pestaña **SaaS Plan** en `product.template`, recursos leídos de `sale.subscription.template` y visibilidad controlada por `is_published`.
> - Filtro y columna «Landing plans» en la vista lista de productos; sincronización idempotente de precios/nombres base al actualizar el módulo.

---

### HU-07: Registro, inicio de sesión y recuperación segura de contraseña con vista opcional — (7 horas)

**Como** Cliente que crea su cuenta, inicia sesión o recupera su contraseña en AEI Software,  
**Quiero** contar con formularios de acceso claros y seguros que incluyan un botón de "ojito" dentro del campo de contraseña y me permitan restablecer mi clave sin errores desde el enlace recibido por correo,  
**Para** verificar lo que escribo y gestionar mi acceso sin bloqueos ni riesgos para mi cuenta.

**Criterios de Aceptación:**
- [x] Al elegir registrarse o iniciar sesión desde el sitio, el cliente ve formularios claros con la identidad visual dividida de AEI Software (beneficios a la izquierda y formulario a la derecha).
- [x] En el formulario de registro (tanto independiente como en el Paso 1 del asistente de contratación), los campos aparecen en orden natural: «Tu nombre», «Correo electrónico», «Contraseña» y «Confirmar contraseña».
- [x] Todos los campos de contraseña incluyen a la derecha el botón interactivo del "ojito" para mostrar u ocultar los caracteres escritos, actualizando tanto el ícono como la etiqueta de accesibilidad («Mostrar contraseña» / «Ocultar contraseña»).
- [x] Todos los formularios de acceso protegen las sesiones contra envíos falsificados y guardan las contraseñas cifradas.
- [x] Cuando un cliente solicita recuperar su contraseña y abre el enlace recibido por correo, puede guardar su nueva contraseña e iniciar sesión inmediatamente con ella (`10/12/2026`).
- [x] La pantalla de recuperación muestra siempre el mismo mensaje genérico sin revelar si un correo está registrado o no, evita el uso abusivo del formulario, protege la página contra incrustación maliciosa y nunca registra contraseñas ni enlaces secretos en los registros del sistema (`10/12/2026`).
- [x] Las sesiones del navegador viajan siempre cifradas y protegidas contra robo o envío cruzado desde sitios externos (`10/12/2026`).
- [x] Todo el ciclo de recuperación de contraseña y la protección de sesiones están respaldados por pruebas automatizadas (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente verifica su contraseña usando el botón del ojito antes de registrarse
  Dado que el Cliente se encuentra creando su cuenta en el registro o en el Paso 1 del asistente de contratación
  Cuando escribe su clave en el campo "Contraseña" y presiona el ícono del ojito situado a la derecha del campo
  Entonces el campo muestra los caracteres reales de la contraseña y el ícono cambia al ojo tachado
  Y cuando vuelve a presionar el ícono, la contraseña vuelve a ocultarse con puntos de seguridad

Escenario: Cliente recupera su contraseña desde el enlace de su correo
  Dado que el Cliente olvidó su clave y solicitó restablecerla
  Cuando abre el enlace recibido en su correo e ingresa su nueva contraseña
  Entonces el sistema guarda la nueva clave correctamente y le permite iniciar sesión con ella
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado en `aei_website` (`views/account/login_layout.xml`, `login_forms.xml`, `controllers/public_pages.py`) y `saas_security_hardening` `18.0.1.1.0` (`10/12/2026`).
> - Rutas `/account` → `/web/signup`, `/account?mode=login` → `/web/login`, `/web/reset_password`; botón `.aei-password-toggle` con `.fa-eye` / `.fa-eye-slash` alternando `type="password"` / `type="text"`; protección `csrf_token`.
> - Corrección de restablecimiento: `saas_security_hardening` solo intercepta `POST` sin `token` ni `error` previo, permitiendo delegar el cambio con `token` a `super()` (`do_signup()`); ejecuta `reset_password()` dentro de `cr.savepoint()`, conserva `reset_password_enabled` y `_verify_request_recaptcha_token('password_reset')`, y oculta el botón de envío ante token inválido.
> - Cabeceras `X-Frame-Options: SAMEORIGIN` y `CSP frame-ancestors 'self'`; cookies `session_id` y `frontend_lang` siempre con `Secure`, `HttpOnly` y `SameSite` distinto de `None` (`Lax`/`Strict`) en `FutureResponse` y `Response` (normalizado con `inspect.signature`).
> - Suite TDD (`10/10` en `saas_security_hardening` el `17/12/2026`): `addons/saas_security_hardening/tests/test_password_reset.py` y `test_cookie_hardening.py`. Mensajes anti-enumeración y error reCaptcha localizados al español neutro en `controllers/auth_reset.py` (`17/12/2026`).

---

### HU-08: Formulario de contacto comercial y solicitud de asesoría — (5 horas)

**Como** Visitante o empresa que desea recibir asesoría antes de contratar un plan,  
**Quiero** completar el formulario de contacto indicando mi nombre, empresa, correo, teléfono, rubro y mensaje,  
**Para** que el equipo comercial de AEI Software reciba mi consulta por correo y se comunique conmigo.

**Criterios de Aceptación:**
- [x] La página de contacto presenta los canales directos de atención (WhatsApp, correo electrónico, horario y ubicación en Santa Cruz de la Sierra) junto al formulario de consulta con estética AEI Software.
- [x] El sistema valida que el nombre, el correo electrónico válido y el mensaje estén completos antes de aceptar el envío.
- [x] Al enviar una consulta válida, el sistema registra el mensaje dirigido al equipo comercial y muestra una pantalla de confirmación de recepción.
- [x] El formulario exige elegir un rubro de negocio de una lista cerrada de 6 opciones (y al elegir **Otro**, abre un campo obligatorio para especificarlo) e incluye el resultado claramente en el correo que recibe el equipo comercial (`10/12/2026`, `18/12/2026`).
- [x] El campo «Asunto» es opcional; si el visitante lo deja vacío, el sistema asigna automáticamente un asunto claro con el rubro seleccionado (`10/12/2026`).
- [x] El formulario cuenta con protección contra envíos automáticos y spam (límite de envíos repetidos, verificación humana y trampa invisible para bots) (`10/12/2026`).
- [x] Los campos de texto rechazan manipulaciones de encabezados de correo, y cada consulta sale siempre desde un remitente oficial de AEI Software dejando el correo del visitante listo para responder directamente (`10/12/2026`).
- [x] Si el servicio de correo falla al intentar entregar la consulta, el sistema conserva el mensaje en cola para reintentarlo después y muestra al visitante un aviso honesto con alternativa por WhatsApp, en lugar de fingir que el envío fue exitoso (`10/12/2026`).
- [ ] **Pendiente de pase a Producción:** Brevo SMTP ya quedó activo y entregando correos reales en Staging con revisión de cola cada 5 minutos (`19/12/2026`). Falta solo restaurar el destinatario comercial oficial y aplicar las reglas perimetrales (y la misma configuración de correo) al habilitar el entorno productivo (`HU-24`/`HU-22`).
- [x] Todas las validaciones, defensas contra spam y el aviso honesto ante fallo de correo cuentan con verificación automatizada (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Visitante envía una consulta comercial desde la página de contacto
  Dado que el Visitante ingresa a la página de contacto
  Cuando completa su nombre, correo "gerencia@empresa.bo", selecciona el rubro "Comercial" y escribe su consulta
  Y presiona el botón de envío
  Entonces el sistema registra y envía la consulta al equipo comercial y muestra la pantalla confirmando la recepción
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado en `aei_website` `18.0.1.9.0` (`10/12/2026`), reforzado el `17/12/2026` (`b75817e`) y completado el `18/12/2026` con `rubro_other` («Especifica tu rubro» obligatorio y saneado al elegir `Otro` vía `static/src/js/contact_rubro.js` + `models/contact/website_contact.py` + `views/contact/contactus.xml`): `contact_rate_limit.py`, `static/src/js/contact_recaptcha.js` (widget `AeiContactCaptcha` para `#contactus_form`), `controllers/public_pages.py` (captura segura de `UserError`/`ValidationError` en reCAPTCHA), especificación en `docs/specs/hu08-contact-form.md`.
> - Rutas `/contactus`, `/contactus/submit` (con `csrf_token`) y `/contactus-thank-you`; asunto automático `Consulta comercial — <Rubro>`.
> - Anti-spam en 3 capas: regla Cloudflare (`infra/apply-cf-security-rules.sh`), middleware Traefik `contact-ratelimit` (`k8s/03-traefik-middleware.yaml`), más `_verify_request_recaptcha_token('contactus')`, límite deslizante por IP (HTTP `429`) y campo honeypot.
> - Rechazo de `\r`/`\n` en campos de una línea, escape HTML, `email_from` corporativo y correo del visitante solo en `Reply-To`.
> - `mail.mail` guardado con `auto_delete=False`; intento de entrega SMTP inmediato con respuesta HTTP `503` y log `ERROR` si termina en `state='exception'`.
> - Estado SMTP (`19/12/2026`): Brevo SMTP (`smtp-relay.brevo.com:587` STARTTLS, cuenta `10755126`, dominio `aeisoftware.com`) ya está activo y verificado entregando correos reales en Staging con cron de cola cada 5 min. Al habilitar Producción (`HU-24`/`HU-22`), restaurar `aei_website.contact_recipient` al buzón comercial oficial (`ebendek@ribentek.com`), correr `infra/apply-cf-security-rules.sh` incluyendo `www.aeisoftware.com` y asociar `contact-ratelimit` en el Ingress productivo.
> - Suite TDD (`39/39` en verde el `17/12/2026`): `addons/aei_website/tests/test_contact_hardening.py`, `test_contact_recaptcha_and_rubro.py`, `test_contact_recipient.py` y `test_account_and_contact.py`.

---

### HU-09: Generación automática del código QR de cobro con Banco Ganadero — (10 horas)

**Como** Cliente que llega al Paso 3 de pago en el asistente de contratación,  
**Quiero** que el sistema genere automáticamente un código QR por el importe exacto de mi suscripción en Bolivianos (Bs),  
**Para** escanearlo desde GanaMóvil o cualquier aplicación bancaria habilitada con QR Simple y pagar sin cargar datos de tarjeta.

**Criterios de Aceptación:**
- [x] El sistema se autentica de forma segura con el Banco Ganadero antes de solicitar la generación de cada cobro.
- [x] El sistema genera la orden de cobro QR por el importe exacto, en Bolivianos o dólares, de un solo uso y con fecha de vencimiento válida.
- [x] El sistema impide generar órdenes en Bolivianos que superen el tope máximo permitido por el banco (**Bs 69.000,00**).
- [x] La sesión temporal con el banco se renueva automáticamente antes de vencer (dura 5 minutos) y, si el banco rechaza una solicitud por sesión expirada o falla momentánea, el sistema renueva credenciales y reintenta automáticamente una vez (`15/12/2026`).
- [x] La descripción del cobro se depura automáticamente para eliminar símbolos que el banco rechaza, evitando fallos inesperados al emitir el QR (`15/12/2026`).
- [x] El sistema rechaza montos iguales o menores a cero, valida la fecha de vencimiento y calcula dicha fecha usando siempre la hora oficial de Bolivia (`15/12/2026`).
- [x] La imagen del QR se guarda lista para mostrarse sin errores de formato, cada código QR generado queda registrado como único, y si el banco responde de forma incompleta (sin identificador o sin imagen) la transacción pasa a error claro en lugar de mostrar un cuadro vacío (`15/12/2026`).
- [x] Las comunicaciones hacia el banco tienen tiempos de espera acotados para evitar que la pantalla de pago se quede colgada indefinidamente (`15/12/2026`).
- [x] Mientras el medio de pago esté en modo de demostración, el sistema genera un código QR de prueba para validar todo el flujo sin mover dinero real ni depender de la conexión bancaria.
- [x] Credenciales oficiales de Producción del Banco Ganadero (`https://api.bg.com.bo/bgprod/empresas`, usuario cobrador GanaNet y referencia `COBROS QR`) cargadas y verificadas en vivo generando QR real escaneable en el Paso 3 del checkout (`22/12/2026`, `PEDIDO S00260`, `Bs 1,00`). *(Replicar en el servidor dedicado de Producción al ejecutar `HU-24`.)*

**Escenario Gherkin:**
```gherkin
Escenario: Generación de código QR en el Paso 3 del checkout para el plan Starter
  Dado que el Cliente completó los datos de su empresa y avanzó al Paso 3 en modalidad de compra
  Cuando el sistema prepara la transacción de pago con "QR Banco Ganadero"
  Entonces se registra el cobro por Bs 349,00 con su identificador único de QR y se muestra en pantalla la imagen lista para escanear junto a la referencia del pedido
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Módulo `addons/payment_qr_ganadero` (`18.0.1.2.0`, `107/107` pruebas en verde y `Bandit B324` limpio tras migrar `demo_qr_id` a `sha256` el `17/12/2026`).
> - Punto 2 (`/ws-servicio-codigo-qr-empresas/service/v1/qrcode/access`): cabecera `X-Api-Key` (el gateway rechaza `XApi--Key` del PDF); lectura del `exp` real del JWT (5 min) en `models/provider/token_auth.py` con renovación 30 s antes y reintento único ante `401`/`500` en `bank_transport.py`.
> - Punto 3 (`/ws-servicio-codigo-qr-empresas/service/v1/qrcode/collections`): envía `accountReference`, `amount`, `currency` (`BOB`/`USD`), `gloss` saneado a `[A-Za-z0-9 ]` (`sanitize_gloss`, evita `HTTP 500` por guiones), `expirationDate` en `ddmmyyyy` con hora de Bolivia (`America/La_Paz`), `singleUse` (`0`/`1`), `userName` y `apiKey` (`models/provider/qr_requests.py`, `bank_formats.py`).
> - Imagen QR sin prefijo duplicado `data:image/png;base64,`, error si `COD000` llega sin `qrId` o `qrImage`, e índice único parcial sobre `qr_ganadero_qr_id` (`models/transaction/qr_id_uniqueness.py`).
> - Cliente HTTP compartido con timeouts `(3, 8)` en `models/provider/bank_http_client.py`. Modo `state='test'` devuelve SVG demo `TEST-<referencia>`.
> - Pendiente externo: credenciales oficiales (`URL`, `XApi--Key`, `userName`, `password`, `accountReference`) y pasar `state` a `enabled`.
> - **Cerrada en vivo el `22/12/2026`:** conexión confirmada contra `https://api.bg.com.bo/bgprod/empresas` con `X-Api-Key`, usuario cobrador dedicado dado de alta en GanaNet con perfil `COBROS QR` y `accountReference = COBROS QR`. Generado QR real escaneable desde app bancaria en Paso 3 (`/checkout?plan=starter&cycle=monthly&mode=paid&step=3`, `PEDIDO S00260`, `1.00 BOB`, `VCTO. 2026-12-23`) y verificado el cron `HU-11A` consultando estado sin errores. Replicar credenciales en `HU-24` y confirmar con soporte del Banco Ganadero la vigencia definitiva de la clave del cobrador.
> - Pruebas TDD: `tests/test_outbound_token_ttl.py` y `tests/test_outbound_qr_payload.py`.

---

### HU-10 (Técnico): Confirmación automática de pago notificada por el Banco Ganadero — (11 horas)

**Como** Sistema de cobros de AEI Software,  
**Quiero** recibir de forma segura las notificaciones instantáneas que envía el Banco Ganadero cuando un cliente paga su código QR,  
**Para** confirmar el cobro, facturar y activar la suscripción del cliente al instante sin intervención manual.

**Criterios de Aceptación:**
- [x] El sistema ofrece un acceso exclusivo y autenticado para que el Banco Ganadero inicie sesión con sus credenciales dedicadas y obtenga una autorización temporal de una hora.
- [x] El sistema recibe el aviso de pago del banco únicamente cuando viene autorizado, verifica los datos obligatorios del cobro y localiza la transacción pendiente correspondiente.
- [x] El registro de pago es tolerante a reintentos: si el banco envía dos veces la confirmación del mismo cobro por un fallo de red, el sistema responde correctamente sin duplicar pagos, facturas ni ambientes.
- [x] Cuando el cobro bancario real está habilitado, nadie puede simular o confirmar pagos manualmente desde el navegador: únicamente se acepta la confirmación autenticada del banco.
- [x] Si llega un aviso sobre un cobro ya cancelado o con error, el sistema no lo confirma y deja constancia en el registro; si un pago ya cerrado recibe un reintento con un comprobante bancario distinto, queda registrada una advertencia (`15/12/2026`).
- [x] Si el banco envía dos avisos idénticos exactamente al mismo instante, se procesan en orden y nunca en paralelo para evitar cobros o activaciones duplicadas (`15/12/2026`).
- [x] Los accesos reservados para el banco tienen límite de intentos para frenar abusos y registran cada intento fallido sin exponer contraseñas ni claves temporales (`15/12/2026`).
- [x] Toda autorización entrante vencida, mal formada o manipulada se rechaza de forma controlada sin provocar errores internos del servidor (`15/12/2026`).
- [x] Al configurar las credenciales de acceso para el banco desde el panel administrativo, el sistema exige que cumplan el formato permitido desde el momento de guardarlas (`15/12/2026`).
- [x] Mientras el medio de pago esté en modo de prueba, el sistema no acepta notificaciones entrantes externas como si fueran pagos reales (`15/12/2026`).
- [x] Todo el flujo de autenticación y notificación bancaria, incluidos intentos con autorizaciones vencidas o alteradas, está verificado con pruebas automatizadas (`15/12/2026`).
- [x] Endpoints oficiales de Producción (`https://www.aeisoftware.com/payment/qr_ganadero/login` y `/payments`) verificados en vivo recibiendo autenticación y confirmación real de pago desde Producción del Banco Ganadero (`22/12/2026 20:15:36 UTC`, `PEDIDO S00260`, `Bs 1,00`, `HTTP 200`, disparando avance automático a `step=done`, facturación, suscripción activa y correos reales por Brevo). *(Replicar en el servidor dedicado de Producción al ejecutar `HU-24`.)*

**Escenario Gherkin:**
```gherkin
Escenario: Banco Ganadero autentica su sesión y notifica el pago de un código QR
  Dado que existe un cobro QR pendiente de confirmación
  Cuando el Banco Ganadero autentica su acceso con sus credenciales válidas
  Y envía el aviso de pago correspondiente a ese código QR
  Entonces el sistema confirma la transacción, responde satisfactoriamente al banco y dispara la facturación y activación del ambiente del cliente
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado en `payment_qr_ganadero` `18.0.1.2.0` (`9fa56d0`) e infraestructura (`f3eceea`) el `15/12/2026`.
> - Punto 6 (`POST /payment/qr_ganadero/login`): `controllers/bank_webhook.py` + `models/provider/inbound_jwt.py`; validación en tiempo constante (`hmac.compare_digest`), credenciales estrictamente alfanuméricas (también al guardar vía `_check_qr_ganadero_inbound_credentials` en `provider_fields.py`), emisión JWT `HS256` (1 h) con códigos `COD000`/`COD001`/`COD002`.
> - Punto 7 (`POST /payment/qr_ganadero/payments`): cabecera `Authorization: Bearer <jwt>` (esquema case-insensitive), validación estricta de cabecera/cuerpo objeto, `exp`/`iat` numéricos (no booleanos), `iat` no futuro, `qrId`/`transactionId`/`payDate`.
> - Concurrencia e idempotencia (`models/provider/inbound_payments.py`): `SELECT ... FOR UPDATE` antes de confirmar; transacciones `cancel`/`error` responden `COD002` y se registran; `transactionId` distinto sobre pago cerrado genera `WARNING`; modo `test` rechazado (solo `state == 'enabled'`).
> - Rate-limit en 3 capas: `controllers/bank_rate_limit.py` (HTTP `429`), middleware Traefik `qr-bank-ratelimit` en `k8s/03-traefik-middleware.yaml` *(pendiente conectar al ingress al desplegar)* y regla en `infra/apply-cf-security-rules.sh`. Logs sin claves ni tokens.
> - Host oficial de Producción (`17/12/2026`, `515277a`): `https://www.aeisoftware.com/payment/qr_ganadero/{login,payments}` registrado en `docs/INTEGRACION_QR_BANCO_GANADERO.md` (con credenciales alfanuméricas exclusivas de Producción fuera del repositorio).
> - **Cerrada en vivo el `22/12/2026`:** pago real de `Bs 1,00` en `PEDIDO S00260` confirmado en tiempo real por el servidor productivo del Banco Ganadero (`20:15:36.271 UTC POST /payment/qr_ganadero/login 200` y `20:15:36.773 UTC POST /payment/qr_ganadero/payments 200`), disparando avance automático a `step=done` (`20:15:49`), suscripción activa hasta `22 Jan 2027`, aprovisionamiento y correos reales desde `info@aeisoftware.com` (`20:18:13`).
> - Pruebas TDD: `tests/test_inbound_http.py` y `tests/test_inbound_hardening.py` (incluye `alg: none`, firma alterada y token vencido).

---

### HU-11A (Técnico): Verificación periódica automática de pagos QR pendientes con el Banco Ganadero — (6 horas) *(antes parte de HU-11)*

**Como** Administrador financiero,  
**Quiero** que el sistema consulte periódicamente al Banco Ganadero el estado de los códigos QR pendientes y confirme o cancele cada cobro según la respuesta del banco,  
**Para** activar los pagos de los clientes incluso si hubo una demora o falla en el aviso instantáneo del banco.

**Criterios de Aceptación:**
- [x] El sistema puede consultar el estado individual de un código QR en el Banco Ganadero e interpretar si sigue pendiente, si ya fue pagado (confirmando el cobro y guardando el comprobante bancario) o si fue anulado (cancelando la transacción).
- [x] Existe una revisión automática cada 2 minutos para los cobros QR pendientes generados en las últimas 24 horas.
- [x] La tarea automática tiene un nombre claro en español («QR Banco Ganadero: verificar pagos pendientes»), revisa solo medios de pago activos en producción, procesa un lote acotado por turno empezando por los cobros más antiguos sin revisar y aísla los errores para que una falla individual nunca revierta pagos ya confirmados.
- [x] Al confirmar un pago mediante esta consulta periódica, se completan de inmediato el pedido, la factura y la activación de la suscripción del cliente, igual que cuando llega el aviso instantáneo del banco.
- [x] Si el banco devuelve un estado inesperado o un error de comunicación, el evento queda visible en el historial de la transacción en lugar de ignorarse en silencio.
- [x] Consultar al banco no bloquea la atención de otros clientes ni depende de la zona horaria del servidor para respetar el intervalo mínimo de 10 segundos entre consultas de un mismo cobro.
- [x] Si más tarde llega una confirmación duplicada o tardía, nunca borra ni sobrescribe el número real de comprobante bancario ya guardado.
- [x] Todos los escenarios de verificación (pagado, pendiente, anulado, estado desconocido, sesión vencida, respuesta lenta, límite de 24 horas, proveedor deshabilitado y fallos aislados) se validan de extremo a extremo contra el banco simulado (`HU-20`, `18/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: La revisión automática detecta un QR pagado en el Banco Ganadero
  Dado que existe un cobro QR pendiente cuya notificación instantánea no llegó
  Cuando el sistema consulta el estado al Banco Ganadero y el banco informa que fue pagado
  Entonces el cobro pasa a confirmado, se guarda el comprobante bancario y se activa la suscripción del cliente

Escenario: El banco informa que el QR fue anulado
  Dado que existe un cobro QR en estado pendiente
  Cuando la verificación de estado informa que el QR fue anulado
  Entonces el cobro pasa a cancelado y el cliente puede generar un QR nuevo

Escenario: El banco no responde durante la verificación
  Dado que existen varios cobros QR pendientes por revisar
  Cuando la consulta de uno de ellos falla o no recibe respuesta del banco
  Entonces ese cobro sigue pendiente, el fallo queda registrado para revisión y los demás cobros continúan verificándose con normalidad
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Punto 5 v1.17.4 (`/ws-servicio-codigo-qr-empresas/service/v1/qrcode/status`): `orderState = 1` (Registrado), `2` (Pagado), `3` (Anulado); cualquier otro estado (ej. `5`) o código distinto de `COD000` debe registrarse sin tragarse en silencio.
> - Archivos a intervenir en `addons/payment_qr_ganadero/`: `data/ir_cron_poll.xml` (renombrar de «poll pending payments» a «QR Banco Ganadero: verificar pagos pendientes»), `models/transaction/transaction_cron.py` (filtrar `provider_id.state == 'enabled'`, lote acotado ordenado por `qr_ganadero_last_polled ASC NULLS FIRST`, aislamiento por transacción con `savepoint`/`commit`), `controllers/status_polling.py` y `models/transaction/payment_transaction.py`.
> - Ejecutar `tx._post_process()` inmediatamente al confirmar tanto en cron como en `_poll_bank_if_due`.
> - Liberar el bloqueo `FOR UPDATE SKIP LOCKED` y no retener transacción DB durante la llamada HTTP a `_qr_ganadero_get_status`; comparar `qr_ganadero_last_polled` en UTC (evitar `.timestamp()` sobre `datetime` naive en hora local).
> - Proteger `qr_ganadero_transaction_id` en `_process_notification_data` para no sobrescribir un comprobante real con `'POLL'` ni con otro valor tardío.
> - Depende de `HU-09` (renovación de JWT de 5 min, ya cerrada) y se prueba con `HU-20`.
> - Cerrada el `18/12/2026`: 19 pruebas de sincronización (`test_status_sync.py` + `test_status_sync_session_expiry.py`; `109/109` en verde en `/payment_qr_ganadero`) cubriendo todos los escenarios contra `SimulatedBank`: pagado, pendiente, anulado, estado desconocido (`5`), respuesta lenta (`timeout`), renovación de sesión vencida (`HTTP 401` reactiva y >5 min preventiva), límite de 24 h, proveedor deshabilitado/test, lote de 50, aislamiento por transacción, post-proceso inmediato, bloqueo liberado antes de HTTP, límite de 10 s en UTC y protección de `transactionId`.

---

### HU-11B: Pantalla de espera de pago con avance automático y protección de privacidad — (3 horas) *(antes parte de HU-11)*

**Como** Cliente en el Paso 3 del asistente de contratación,  
**Quiero** que la pantalla avance sola a la confirmación cuando pague mi QR, me avise claramente si venció o fue anulado, y proteja la información de mi pedido frente a terceros,  
**Para** no tener que recargar la página ni exponer mis datos de pago a otras personas.

**Criterios de Aceptación:**
- [x] Mientras el cliente está en el Paso 3 con el QR en pantalla, el sistema verifica el pago automáticamente cada pocos segundos y abre la pantalla de confirmación en cuanto el cobro se acredita.
- [x] Si el cobro se cancela o falla, la pantalla se actualiza automáticamente para ofrecer un QR nuevo o permitir reintentar.
- [x] La verificación automática desde el navegador se detiene al vencer la vigencia del QR, espacia los intentos progresivamente y se pausa si el cliente cambia de pestaña (evitando consumo innecesario en pestañas olvidadas) (`18/12/2026`).
- [x] Si el código QR vence sin pagarse, el cliente ve un mensaje claro en español junto a un botón directo para generar un QR nuevo (`18/12/2026`).
- [x] Solo el cliente dueño del pedido (con su sesión activa o un enlace autorizado) puede ver su código QR, consultar el estado de su pago o usar la simulación en modo prueba: ningún tercero puede consultar montos ni estados probando números de pedido ajenos.
- [x] Ante intentos inválidos o sin permiso, el sistema responde con un mensaje uniforme que no revela si una referencia de pedido existe o no.
- [x] Al terminar el pago, la redirección automática únicamente lleva a páginas propias del sitio, nunca a enlaces externos (`18/12/2026`).
- [x] El control de acceso con y sin autorización y el tope de consultas automáticas están respaldados por pruebas automatizadas (`18/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: La pantalla de espera avanza sola cuando el cliente paga
  Dado que el Cliente está en el Paso 3 del asistente de contratación con el QR del Banco Ganadero a la vista
  Cuando paga el QR desde su aplicación bancaria y el cobro queda confirmado
  Entonces la pantalla abre automáticamente la vista de éxito sin que el Cliente recargue la página

Escenario: Un tercero no puede consultar un pago ajeno
  Dado que existe un cobro QR pendiente de otro cliente
  Cuando una persona sin sesión ni autorización intenta consultar el estado de ese pedido usando su referencia
  Entonces el sistema responde con un mensaje genérico sin revelar monto, imagen del QR ni estado del pago
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Scripts cliente: `addons/aei_website/static/src/js/checkout_payment_poll.js` (agregar tope por vigencia del QR, backoff y pausa con `document.visibilityState`, más UI de QR vencido con botón de reintento) y `addons/payment_qr_ganadero/static/src/js/qr_ganadero_form.js` (validar redirección solo a rutas locales empezando por `/` y no `//`).
> - Brecha IDOR en controladores públicos (`auth='public'`): `/payment/qr_ganadero/display` (`controllers/display_qr.py`), `/payment/qr_ganadero/status` (`controllers/status_polling.py`) y `/payment/qr_ganadero/simulate` (`controllers/simulate_payment.py`) deben exigir `access_token` firmado de la transacción o sesión del dueño (`partner_id` / orden en sesión).
> - Unificar errores (no distinguir `missing reference` de `transaction not found`).
> - Pruebas `HttpCase` cubriendo acceso con/sin token y detención de polling al cumplir tope.
> - Cerrada el `18/12/2026` (`docs/specs/hu11b-payment-wait-privacy.md`): rutas `/display`, `/status` y `/simulate` protegidas con `access_token` firmado o sesión del dueño (respuesta uniforme), pausa inmediata en `visibilityState === "hidden"` y chequeo de vencimiento al regresar en `checkout_payment_poll.js`, guardia local contra `//` y `/\` en ambos JS, pausa en pestaña oculta en `qr_ganadero_form.js` y corrección QWeb `str(aei_qr.get('expires_in', 0))` en `checkout_payment.xml`. Verificado con `node --test` (`9/9` en `checkout_payment_poll.test.mjs` y `qr_ganadero_form.test.mjs`) y Odoo (`124/124` en `aei_test`); checklist visual opcional de 3 min en Windows Chrome documentado en el SDD.

---

### HU-12: Facturación automática, activación de suscripción y creación del ambiente privado del cliente — (10 horas)

**Como** Cliente que acaba de confirmar su pago por QR o activar su prueba gratuita de 15 días,  
**Quiero** que el sistema confirme mi pedido, registre mi factura como pagada, active mi suscripción y cree automáticamente mi propio ambiente privado listo para trabajar,  
**Para** comenzar a operar en la nube con el nombre de mi empresa y los recursos contratados en mi plan.

**Criterios de Aceptación:**
- [x] Al confirmarse el pago por QR, el sistema confirma automáticamente el pedido, genera y concilia la factura en estado pagado y activa la suscripción.
- [x] La plataforma crea de forma automática un ambiente privado y aislado para el cliente, con su propia base de datos, contraseña de administrador única, límites de capacidad y dirección web exclusiva.
- [x] El registro del ambiente del cliente nace vinculado con los recursos del plan contratado.
- [x] La dirección web asignada al cliente se genera a partir del **nombre de su empresa** (no del nombre personal), soporta acentos o caracteres especiales limpiándolos correctamente y respeta la longitud máxima permitida.
- [x] Cada compra dispara una única creación controlada del ambiente (sin duplicados si el pedido tiene varios productos), y siempre envía el correo de «Ambiente en preparación» en todos los flujos.
- [x] Ningún ambiente se crea antes de que exista un pago confirmado: confirmar un pedido manualmente sin factura pagada no levanta ningún ambiente (la prueba gratuita de 15 días es la única excepción).
- [x] Cada empresa o cuenta puede activar una sola prueba gratuita de 15 días; un segundo intento se rechaza invitando a contratar un plan.
- [x] Los planes anuales se facturan con su monto y vigencia anual exactos, sin distorsionar el precio mensual del catálogo (`18/12/2026`).
- [x] Los nombres reservados del sistema (como `admin` o `stg`) no pueden ser asignados como subdominio de ningún cliente.
- [x] El estado visible del ambiente refleja siempre su situación real («en preparación», «listo», «detenido» o «con errores») y nunca informa como «en preparación» un ambiente que ya no existe (`18/12/2026`).
- [x] Si ocurre un fallo a mitad de la creación del ambiente, todo recurso creado a medias se limpia automáticamente y dos solicitudes simultáneas con el mismo nombre no interfieren entre sí.
- [x] El envío de la factura en PDF, los correos y la creación del ambiente ocurren de forma desacoplada para no bloquear ni fallar junto con la confirmación contable del pago (`18/12/2026`).
- [x] El nombre de cada plan es idéntico en toda la experiencia del cliente: sitio web, portal, correos y contratos (sin mezclar «Advanced» con «Enterprise») (`18/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Pago confirmado dispara la creación automática del ambiente privado del cliente
  Dado que el Cliente "Constructora Andina" confirma el pago de su plan "Starter"
  Cuando el pago pasa a estado confirmado
  Entonces el pedido se confirma, la factura queda pagada y la suscripción pasa a activa
  Y la plataforma crea el ambiente privado "constructora-andina" hasta dejarlo listo para operar

Escenario: Un pedido confirmado sin pago no crea un ambiente
  Dado que un pedido del plan "Starter" se confirma manualmente sin factura pagada
  Cuando finaliza la confirmación
  Entonces no se crea ningún ambiente privado hasta que la factura quede pagada

Escenario: Un cliente intenta activar una segunda prueba gratuita
  Dado que la empresa "Constructora Andina" ya activó una prueba gratuita anteriormente
  Cuando intenta activar otra prueba gratuita de 15 días
  Entonces el sistema rechaza la solicitud y la invita a contratar un plan pago
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Módulos `odoo_k8s_saas`, `odoo_k8s_saas_subscription` (`models/sale_subscription.py`, `saas_sale.py`) y orquestador `portal/` (`routers/instances.py`, `k8s_utils/manifests.py`).
> - Aprovisionamiento en K3s: base de datos y rol exclusivos en PostgreSQL, namespace `odoo-<subdominio>`, `Secret` con `APP_ADMIN_PASSWORD` de 16 caracteres (`secrets`), `ResourceQuota`, `LimitRange`, `NetworkPolicy`, `PVC`, `Deployment` Odoo 18 e `Ingress`.
> - Bugs verificados a resolver: hoy el subdominio usa el nombre de la persona (`saas_instance_name` enviado por el sitio no existe en el modelo), hay dos rutas de aprovisionamiento que pueden duplicar instancias u omitir el correo «Instancia en Preparación», falta límite de 1 prueba gratuita por cuenta/empresa, el plan `Advanced` usa código interno `enterprise` visible en backend/plantillas, faltan reversión ante fallos parciales y bloqueo contra condiciones de carrera en nombres repetidos, y las llamadas HTTP/correos ocurren dentro de la transacción contable en vez de diferirse tras commit.
> - Lista de subdominios reservados coordinada con `HU-16`; estado `ready` real verificado contra los pods del namespace.
> - Avance `16/12/2026` (pruebas en verde; `saas_naming`, `saas_provision` y `portal/tests`): subdominio desde la empresa con nombres reservados (modelo y API, HTTP 422), punto único de arranque con correo una sola vez y después del commit, sin ambiente antes del pago, una prueba gratuita por empresa (NIT, o dominio de correo), un ambiente por línea con índice único, estado real del portal (`ready`/`provisioning`/`stopped`/`error`, 404), bloqueo por nombre (HTTP 409) y limpieza ante fallos.
> - Cerrada el `18/12/2026`: facturación anual = 12 mensualidades al precio de catálogo con el descuento anual en la línea (`checkout_order_line.py`; la suscripción dura 12 meses y el catálogo no cambia), estados `En preparación` / `Listo` / `Detenido` / `Con errores` alineados con el portal (`environment_status.py`, `/list` ya informa `stopped` y `error`), factura PDF enviada por la cola nativa (`sale.async_emails`) y nombre «Advanced» en correos, portal y contrato (`plan_label` + migraciones `18.0.3.5.0` y `18.0.1.15.0`). Pruebas: `22` nuevas en Odoo y `1` nueva en el portal.
> - Activada en Staging el `21/12/2026`: `portal-stg` pasó de la imagen experimental `portal:feat-cloud-portability` (135 días) a `portal:39b6a93` (`main`), sin caída (`RollingUpdate`). Verificado en vivo: `/list` informa los 6 ambientes en `ready`, `admin` y `stg` responden `422`, un ambiente inexistente `404`, sin clave `401`, y la conciliación de Odoo cada 2 minutos no cambió ningún estado. Queda un aviso previo: el namespace `odoo-demo1` no tiene registro en Odoo (revisión manual, no se borró).

---

### HU-13: Pantalla de confirmación con acceso real al ambiente y entrega segura de credenciales — (7 horas)

**Como** Cliente que finalizó su compra o activó su prueba gratuita,  
**Quiero** ver una pantalla de confirmación veraz con el enlace real de mi ambiente, mi usuario de acceso y recibir mis credenciales de forma segura en mi correo electrónico,  
**Para** ingresar de inmediato a mi nuevo sistema con total seguridad.

**Criterios de Aceptación:**
- [x] Al terminar el Paso 3, el asistente muestra la pantalla de confirmación con el plan contratado, el estado («Activa» o «En prueba»), la fecha de vigencia y el bloque «Tu ambiente AEI ya está listo».
- [x] El resumen muestra el enlace directo al ambiente asignado, el usuario administrador y el botón «Abrir mi ambiente ↗».
- [x] En modo de demostración la pantalla muestra la contraseña temporal para pruebas, mientras que en producción la oculta por seguridad.
- [x] Existen las plantillas de correo automáticas para avisar cuando el ambiente está en preparación y cuando ya está listo con los datos de acceso.
- [x] El plan, el estado y la fecha de vigencia que se muestran en la pantalla salen exclusivamente del pedido y suscripción reales del cliente; abrir el enlace de confirmación sin una compra o prueba activa nunca muestra «Pago confirmado» (`18/12/2026`).
- [x] La contraseña de demostración se muestra una sola vez y nunca aparece por error si falta configurar el medio de pago; en entornos reales el botón siempre abre la dirección web segura del cliente (HTTPS) y nunca una dirección local de pruebas (`18/12/2026`).
- [x] La plantilla de correo «Ambiente en preparación» queda registrada automáticamente tanto en instalaciones nuevas como al actualizar ambientes existentes (`11/12/2026`).
- [x] Las credenciales entregadas por correo no dejan contraseñas definitivas expuestas en texto plano: el correo trae un enlace de un solo uso (vence en 7 días y exige iniciar sesión con la cuenta dueña) y el correo se elimina de los registros tras entregarse (`18/12/2026`).
- [x] Todos los correos de bienvenida y acceso usan únicamente la identidad visual y los colores de AEI Software, con enlaces completos y sin mencionar a terceros (`HU-19`, `18/12/2026`).
- [x] El servidor de correo corporativo (Brevo SMTP) quedó activo y verificado entregando en bandeja real tanto el aviso de preparación como el correo de credenciales con enlace de un solo uso desde `info@aeisoftware.com` (`19/12/2026` en Staging; se replicará la misma configuración en Producción al ejecutar `HU-24`/`HU-22`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente visualiza los datos reales de acceso a su nuevo ambiente al terminar la contratación
  Dado que el Cliente acaba de confirmar su compra o prueba gratuita en el Paso 3
  Cuando se carga la pantalla de confirmación
  Entonces visualiza el plan real contratado, la dirección segura de su empresa, el usuario administrador y el botón "Abrir mi ambiente ↗"
  Y al presionar el botón accede a la pantalla de inicio de sesión de su propio ambiente

Escenario: Un usuario sin compra intenta abrir directamente la pantalla de éxito
  Dado que un usuario con sesión iniciada no tiene ningún pedido confirmado ni prueba activa
  Cuando intenta acceder directamente a la pantalla de confirmación final
  Entonces el sistema no muestra "Pago confirmado" ni datos de ningún ambiente y lo devuelve al Paso 1
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Vistas y lógica en `addons/aei_website/views/checkout/checkout_done.xml`, `controllers/checkout.py`, `addons/odoo_k8s_saas` (`18.0.3.4.0`, `mail_template_instance_provisioned` registrada en `__manifest__.py` el `11/12/2026`, `email_template_saas_credentials`).
> - Cerrada en código el `18/12/2026`: la pantalla final se arma solo con el pedido, la suscripción y el ambiente reales (`aei_website/models/checkout/checkout_done.py`); sin compra vuelve al Paso 1. Con el medio de pago en `enabled` o sin configurar usa siempre `https://` y nunca muestra la contraseña; en `test` la muestra una sola vez (`demo_password_shown`). El correo ya no imprime la contraseña: lleva un enlace de un solo uso (`/my/environment/credentials/<token>`, token guardado como hash, vence en 7 días, exige sesión de la cuenta dueña y pide confirmar con POST + CSRF para que un escáner de correo no lo consuma). Los correos de mora y renovación dejaron el morado de la plataforma (`#875A7B`) por el acento AEI (`#6C63FF`). Migraciones `odoo_k8s_saas` `18.0.3.6.0` y `odoo_k8s_saas_subscription` `18.0.1.16.0` para bases existentes.
> - La contraseña sigue guardada en el ambiente para que soporte pueda ayudar al cliente; solo deja de viajar por correo.
> - Verificación en vivo en Staging (`19/12/2026`, especificación en `docs/specs/hu13-confirmation-and-credentials-delivery.md`): se corrigió el ConfigMap `odoo-stg-conf` de `feat/cloud-portability` a `main`, se actualizaron los 5 módulos con migraciones (`odoo_k8s_saas` `18.0.3.6.0`, `odoo_k8s_saas_subscription` `18.0.1.16.0`, `payment_qr_ganadero` `18.0.1.2.0`, `saas_security_hardening` `18.0.1.1.0`, `aei_website` `18.0.1.13.0`), se fijó la cola de correo cada 5 min y se verificó en vivo contra `https://www.aeisoftware.com` y Brevo SMTP real (7/7 pruebas en verde: rechazo sin compra, pantalla real con HTTPS y sin contraseña con proveedor `enabled`, enlace protegido por sesión + confirmación `POST`/CSRF + `Cache-Control: no-store` + invalidación al primer uso, y entrega real por Brevo de ambos correos con `auto_delete=True`). Replicar configuración SMTP equivalente en Producción durante `HU-24`/`HU-22`.

---

### HU-14: Diseño de marca AEI Software en el Portal de Clientes — (8 horas)

**Como** Cliente con suscripción activa que ingresa a «Mi cuenta»,  
**Quiero** que el portal donde consulto mis pedidos, facturas, suscripciones y tickets de soporte mantenga en todo momento el diseño, los colores y el encabezado de AEI Software,  
**Para** disfrutar una experiencia visual coherente y profesional en toda la plataforma.

**Criterios de Aceptación:**
- [x] El portal del cliente permite consultar sus pedidos, facturas, suscripciones y tickets de soporte desde su cuenta.
- [x] El portal y sus subsecciones muestran el encabezado y el pie de página de AEI Software —incluyendo el enlace «Cerrar sesión»— en lugar del encabezado genérico del sistema base (`11/12/2026`).
- [x] Los estilos del portal respetan la paleta de colores oficial de AEI Software sin alterar el diseño del resto del sitio (`11/12/2026`).
- [x] El portal utiliza exclusivamente las tipografías locales de AEI Software sin descargas externas desde terceros (`11/12/2026`).
- [x] Todos los textos visibles del portal hablan exclusivamente de AEI Software sin mencionar al motor subyacente (`11/12/2026`).
- [x] La presencia de la identidad visual de AEI, el cierre de sesión y la ausencia de marcas externas en pedidos, facturas y suscripciones del portal están cubiertas por pruebas automatizadas (`11/12/2026`).
- [x] Las tarjetas del portal (Pedidos, Facturas, Suscripciones, Tickets y Mi sistema) usan los mismos colores y la misma letra del sitio de AEI Software (`19/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente ingresa a su portal y visualiza su cuenta con la identidad visual de AEI Software
  Dado que el Cliente inició sesión y abre su portal "Mi cuenta"
  Cuando se carga la página de su cuenta
  Entonces visualiza el encabezado y pie de página de AEI Software con acceso a cerrar sesión y sin logotipos genéricos
  Y puede consultar sus Suscripciones, Pedidos, Facturas y Tickets de soporte
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado parcialmente el `11/12/2026` en `aei_website` `18.0.1.10.0` (`views/portal/portal_layout.xml`) y `odoo_k8s_saas_subscription` `18.0.1.14.0` (`static/src/css/portal_aei.css`).
> - Hereda `portal.portal_layout` conservando `#wrap.o_portal_wrap` y reemplazando `YourLogo` por `aei_website.header` / `aei_website.footer`; `portal_aei.css` usa variables de `aei_website/tokens.css` con `h1..h6` acotados a `.o_portal_wrap`; eliminada la carga de Google Fonts en `web.layout`.
> - Cerrado el `19/12/2026` y rediseñado visualmente el `21/12/2026` (`odoo_k8s_saas_subscription` `18.0.1.17.0` + `odoo_k8s_saas_support` `18.0.1.1.0`): `views/portal/portal_home_cards.xml` reemplaza los dibujos lineales de Odoo por cápsulas de íconos AEI, agrega el encabezado propio «Portal de clientes · AEI Software», envuelve los datos del usuario en una tarjeta blanca AEI con el botón «Editar información» y unifica las categorías en una grilla pareja de 2 columnas (`display: contents`, destacando «Suscripciones» primero); `odoo_k8s_saas_support/views/portal_templates.xml` pasa a español la tarjeta «Soporte técnico» y el botón «+ Nuevo»; `subscription_icon.svg` adopta `#3978f3` con dimensiones explícitas; `static/src/css/portal_cards.css` alinea la paleta con `tokens.css` y vence las utilidades `!important` de Bootstrap. Pruebas: `test_portal_cards.py` (7/7) + `test_portal_tickets_card.py` (1/1); regresión 37/37 con `TestPortalChrome`, `TestStaticRules` y `TestBrandingGuard`. Mover `portal_aei.css` a `aei_website` queda en `BACKLOG_V1_1_FUTURO`.
> - Pruebas `HttpCase`: `addons/aei_website/tests/test_portal_and_errors.py` cubre `/my`, `/my/subscriptions`, `/my/orders`, `/my/invoices` (`/my/tickets` se verifica manualmente en Staging).


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Ordenar y centralizar los estilos del portal (es orden interno, el cliente no lo ve).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-15: Ciclo de vida de suscripciones: renovación, suspensión por mora y reactivación automática — (9 horas)

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que el sistema controle automáticamente los pagos de renovación, envíe recordatorios ante facturas vencidas, suspenda los ambientes morosos tras el período de gracia y los reactive automáticamente cuando el cliente pague,  
**Para** operar el negocio de forma automatizada y evitar costos de infraestructura por cuentas impagas.

**Criterios de Aceptación:**
- [x] La plataforma cuenta con controles periódicos automáticos para medir usuarios activos, facturar usuarios adicionales, suspender ambientes vencidos y limpiar cuentas cerradas tras el período de gracia.
- [x] Si una factura de renovación vence y no se paga, el cliente recibe recordatorios (día +1 y día +3) y, el día +5, su sistema se suspende. Los avisos se calculan sobre la factura vencida e impaga y no se reinician hasta que se confirme un pago (`21/12/2026`).
- [x] El plazo de gracia antes de eliminar un sistema cancelado se puede cambiar desde Odoo (parámetro `saas.grace_period_days`, 7 días por defecto); si se escribe mal, el control automático sigue funcionando con el último valor válido (`21/12/2026`).
- [x] Cuando el cliente paga la factura vencida, su sistema se enciende solo, se detienen los avisos y recibe un correo de confirmación; no se reactiva si queda otra factura vencida ni si la suscripción ya está cerrada (`21/12/2026`).
- [x] Si el cliente cancela, su sistema sigue activo hasta el final del período que ya pagó, sin nuevas facturas; después se suspende, queda registrada la fecha de cierre y, pasado el plazo de gracia, se elimina. Funciona aunque la suscripción tenga más de un sistema o alguno esté en preparación (`21/12/2026`).
- [x] Los plazos que dicen los correos son exactamente los que aplica el sistema y los que dicen los términos del servicio y de cada plan (`21/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Suscripción vencida se suspende automáticamente y se reactiva al registrar el pago de renovación
  Dado que un Cliente tiene una factura de renovación vencida y superó el período de gracia sin pagarla
  Cuando se ejecuta el control automático de vencimientos
  Entonces el ambiente del Cliente queda suspendido
  Y cuando el Cliente paga su factura de renovación, su ambiente vuelve a activarse automáticamente y recibe confirmación

Escenario: Emitir la factura de renovación no cancela los recordatorios de cobro
  Dado que se emitió la factura de renovación de un Cliente y todavía está impaga
  Cuando pasan los días del período de gracia sin recibir pago
  Entonces el sistema envía los recordatorios correspondientes y luego suspende el ambiente
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Módulo `addons/odoo_k8s_saas_subscription`: tareas `ir.cron` (`_cron_suspend_overdue`, `_cron_sync_closed_subscriptions`, sincronización de usuarios y cobro de usuarios extra).
> - Causas raíz verificadas (`BUG-09` en `Auditoria-Produccion.md`):
>   - Hoy la mora consulta la fecha de próxima renovación (que se adelanta al emitir la factura antes de cobrarla) y reinicia el nivel de recordatorio sin pago; debe evaluarse sobre facturas vencidas e impagas (`account.move`).
>   - Al pagar facturas de renovación emitidas por correo, la factura no enlaza con `sale.order`; debe resolverse por `account.move.subscription_id` para reactivar el ambiente K8s.
>   - Cierre/cancelación falla con >=2 instancias o instancias en borrador/aprovisionamiento y no purga datos ni registra fecha de cierre.
> - Optimización: evitar N+1 por registro, limitar lote por ejecución, hacer commit/aislamiento al invocar `portal/`, y agregar índices en `saas.instance` (`state`, `subscription_id`, `sale_order_id`, `partner_id`).
> - Certificación previa a `18.0`: validar con `HU-20` y luego con QR real del Banco Ganadero.
> - Cerrada en código el `21/12/2026` (`odoo_k8s_saas_subscription` `18.0.1.18.0`, `aei_website` `18.0.1.15.0`; especificación en `docs/specs/hu15-subscription-lifecycle.md`): `models/subscription/dunning.py` calcula la mora desde el vencimiento de la factura de renovación impaga (`account.move.subscription_id`) con las constantes `+1/+3/+5` y `7`; `models/billing/renewal_payment.py` reactiva (`action_resume`) solo los sistemas suspendidos por mora cuando se paga y no queda otra factura vencida, limpia los avisos y envía `email_template_saas_reactivated`; `models/subscription/closed_sync.py` cancela al fin del período (`cancel_at_period_end`), cierra cada sistema por separado y elimina tras `saas.grace_period_days` (`grace_config.py`, con último valor válido); `renewal_cron.py` no factura si el cliente canceló. `sale_subscription.py` bajó de 886 a 621 líneas. Plantillas de mora y renovación, `/terms` y migración `18.0.1.18.0` alineados. Pruebas: 34 nuevas (`saas_lifecycle`, `test_terms_deadlines`); regresión 388 pruebas con 1 falla previa (`TestPricingPage`, `HU-18`). La prueba con pagos QR reales sigue en `HU-22`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Cobro de usuarios adicionales (en `v1.0` no se vende usuario extra: si necesita más, el cliente sube de plan) y que los procesos automáticos escalen con muchos clientes. La prueba completa de mora pasa a `HU-22`.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

## HISTORIAS NUEVAS (`HU-16` a `HU-27`) — surgidas de las auditorías del 08–10/12/2026

### HU-16 (Técnico): Protección de la plataforma y aislamiento entre ambientes de prueba, producción y clientes — (16 horas)

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que los ambientes de prueba, el ambiente de producción y cada cliente estén estrictamente aislados entre sí y que toda operación administrativa valide permisos y datos de entrada,  
**Para** que un error humano o un intento de ataque nunca pueda afectar la operación de producción ni exponer información de otros clientes.

**Criterios de Aceptación:**
- [x] Nadie puede modificar, detener ni borrar el sistema principal de AEI ni los nombres reservados; todo dato que entra se valida contra listas permitidas (`21/12/2026`).
- [x] Las claves internas del servicio que crea los sistemas son robustas y sus pantallas de diagnóstico no son públicas. Los mensajes de error y los registros nunca muestran contraseñas ni datos internos (`21/12/2026`).
- [ ] Pruebas y producción están separadas (permisos, bases de datos y claves): nada de pruebas puede tocar producción. En producción no se pueden activar los modos de prueba o simulación de pago y se retira el banco antiguo (Banco Mercantil). *(En código ya quedó listo el RBAC separado, el candado `AEI_BANK_SIMULATION=0` y el retiro de `payment_qr_mercantil`, `21/12/2026`; resta la separación física de la base de datos en `HU-24` y desinstalar el módulo antiguo en bases existentes donde estuviera cargado.)*
- [x] Cada cliente trabaja aislado: no puede comunicarse con otros clientes ni con los servicios internos de AEI (`21/12/2026` en manifiestos y scripts; se aplica al desplegar en `HU-24`).
- [x] En el panel de administración solo el personal autorizado ve contraseñas, llaves del banco y registros internos; las acciones críticas sobre sistemas de clientes piden permiso real. Un cliente del portal solo ve sus propias suscripciones y tickets (`21/12/2026`).
- [x] Los formularios públicos sensibles (contacto, inicio de sesión y pagos) tienen límite de intentos para frenar ataques automáticos (`21/12/2026` en Traefik, Cloudflare y aplicación).
- [ ] Se cambian todas las claves que quedaron en documentos históricos del repositorio público, se limpian archivos sensibles y se activa un control automático para evitar nuevas filtraciones. *(En código ya quedó limpio `.secrets.env` `0600`, los 6 documentos/scripts depurados y `gitleaks` sobre historial sin excluir `docs/` ni `infra/`, `21/12/2026`; resta rotar las claves de PostgreSQL y Grafana en los servidores vivos y confirmar que las anteriores dejaron de funcionar.)*
- [x] Hay pruebas automáticas que confirman que un cliente no puede leer datos de otro, que un usuario interno sin permiso no lee secretos y que los nombres reservados siempre se rechazan (`21/12/2026`: `49/49` en `portal/` y `18/18` nuevas en Odoo).

**Escenario Gherkin:**
```gherkin
Escenario: La plataforma rechaza cualquier intento de operar sobre el ambiente principal de Producción
  Dado que "admin" es un nombre reservado del sistema principal
  Cuando alguien intenta crear, detener o eliminar un ambiente con el nombre "admin"
  Entonces la plataforma rechaza la operación con un error controlado y no modifica ningún recurso

Escenario: Un cliente no puede leer los datos de otro cliente
  Dado que dos empresas distintas tienen suscripciones activas en la plataforma
  Cuando la primera intenta consultar información de suscripciones o soporte de la segunda
  Entonces el sistema bloquea el acceso y no devuelve ningún registro ajeno
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - **Aprovisionador (`portal/`):** rechazar nombres reservados (`admin`, `stg`, `kube-*`) en todas las rutas (hoy `DELETE /api/v1/instances/admin` eliminaría Producción); listas blancas estrictas para `install_modules` (evitar inyección shell), `custom_image` (sin `:latest`), `odoo_version`, `addons_repos`, `storage_gi` y `plan`; comparación de API key en tiempo constante sin valor por defecto; cerrar `/docs`, `/redoc`, `/openapi.json` y `/metrics`; guardar contraseñas en `Secret` (no `ConfigMap` ni respuestas API).
> - **Clúster K3s y PostgreSQL:** RBAC limitado por namespace y entorno (sin `pods/exec` global en respaldos); credenciales y clúster PostgreSQL separados para Staging; `REVOKE ALL ON DATABASE … FROM PUBLIC`; `pg_hba` con TLS y rangos mínimos; `NetworkPolicy` saliente bloqueando rangos privados y Kubernetes API + `podSelector` entrante y etiqueta correcta `app: odoo-admin`; contenedores non-root sin `allowPrivilegeEscalation`; versiones de imagen fijas; `GIT_TOKEN` de mínimo alcance nunca impreso en logs ni `odoo.conf` en stdout; Patroni API, HAProxy stats y etcd autenticados o solo red interna.
> - **Odoo:** restringir lectura a grupo admin en el modelo para `admin_password`, `odoo_conf`, `pod_logs`, claves del banco y secreto JWT; agregar `ir.rule` de portal en `sale.subscription.line` y registros de soporte; verificar permisos de escritura antes de llamar a `portal/`; retirar/desinstalar `payment_qr_mercantil`; bloquear modo `test` y simulación por env var en Producción; rate-limit perimetral en Cloudflare/Traefik para `/contactus/submit`, `/web/session/authenticate` y pagos.
> - **Higiene del repositorio público:** `.secrets.env` con `chmod 600`, excluir `manualBanco.md` y `_debug_user_sync.py` de imagen; rotar la clave PostgreSQL expuesta en `docs/wiki/Roadmap-Audit-v3-P0.md` y 3 commits del historial, validar que la anterior dejó de funcionar, depurar docs y habilitar `gitleaks` sobre historial sin excluir `docs/` ni `infra/`.
> - **Inventario de terceros:** auditar `subscription_oca`, `helpdesk_mgmt`, `muk_*`, `auth_signup_verify_email`.
> - **Avance `21/12/2026` (`docs/specs/hu16-platform-security-isolation.md`):** cerradas en código y pruebas las 4 fases técnicas: (1) `portal/` con `validators.py`, 12 rutas + `gc.py` protegidos, `API_KEY` fail-closed + `compare_digest`, `/docs` cerrado, `/metrics` protegido, `Secret/odoo-conf` `0440`, `clone-addons` `alpine/git:2.47.2` non-root + `GIT_ASKPASS`, `REVOKE ALL ON DATABASE ... FROM PUBLIC`, `NetworkPolicy` con `except:` privados y `PORTAL_NAMESPACE`, `.dockerignore` y retiro de `_debug_user_sync.py` (`49/49` pruebas); (2) Odoo con `instance_security.py` (`groups='base.group_system'` + 12 guardias + `support_password` fuera del chatter), 8 campos `payment_qr_ganadero` protegidos + bloqueo `state='test'` con `AEI_BANK_SIMULATION=0` (+ `checkout_done.py`), `ir.rule` portal en `sale.subscription.line`, `/ticket/close` POST+CSRF+propiedad y revocación de `perm_write` público en `helpdesk.ticket.stage`, y eliminación de `addons/payment_qr_mercantil/` (`18/18` nuevas pruebas en verde; `405/406` regresión; `structure_gate.py` `0` nuevas violaciones, línea base `76` → `63`; `flake8` y `bandit` limpios); (3) `k8s/` e `infra/postgres-ha/` con RBAC separado, `AEI_BANK_SIMULATION=0` en Prod, `app: odoo-admin` corregido en `06b-odoo-admin-netpol.yaml`, rate-limits Traefik/Cloudflare conectados y scripts PG HA endurecidos (`29/29` YAML válidos, `7/7` bash OK); (4) `.secrets.env` `0600`, 6 docs/scripts depurados, `.gitleaks.toml` sin excluir `docs/` ni `infra/` y `ci-cd.yml` sin `--no-git` + `trivy:0.58.1`. **Pendiente operativo en servidores vivos:** rotar contraseñas expuestas de PostgreSQL y Grafana, confirmar `gitleaks` en CI, desinstalar `payment_qr_mercantil` en BDs existentes y aplicar separación física en `HU-24`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Inventario de complementos externos instalados (es un documento; el riesgo real lo cubren las otras pruebas).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-17 (Técnico): Respaldos verificables de cada cliente y simulacro de restauración — (8 horas)

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que los respaldos diarios de la base de datos y de los archivos adjuntos de cada cliente se generen completos, viajen cifrados hacia un almacenamiento externo independiente y hayan sido probados con una restauración real,  
**Para** garantizar que podemos recuperar a cualquier cliente tras un incidente y cumplir lo prometido comercialmente.

**Criterios de Aceptación:**
- [x] El respaldo de archivos adjuntos usa la ubicación real de cada sistema. Si algo falla (datos, archivos o subida), el respaldo se marca como fallido y nunca se registra uno vacío o incompleto como válido (`21/12/2026`).
- [x] Los respaldos incluyen también a los clientes suspendidos y los permisos de la base de datos, y se conservan el tiempo acordado (`21/12/2026`).
- [ ] Los respaldos viajan por conexión cifrada y se guardan cifrados fuera del servidor principal: perder el servidor no significa perder las copias. *(En código ya quedó TLS verificado por defecto sin `--no-verify-ssl` y cifrado cliente AES-256 en CronJobs y `05-setup-pgbackrest.sh`, `21/12/2026`; resta configurar el bucket S3 externo independiente y `BACKUP_ENCRYPTION_KEY` en `HU-24`.)*
- [ ] Se hace y se documenta el primer simulacro de restauración con un cliente de prueba, midiendo cuánto tarda y cuánta información podría perderse. *(En código ya quedó listo `infra/backup/restore-drill.sh`, probado con stubs y documentado en `Runbook-Backup-and-Restore.md`, `21/12/2026`; resta ejecutar el Simulacro #1 en vivo contra S3 externo en Staging / `HU-24`.)*

**Escenario Gherkin:**
```gherkin
Escenario: El respaldo nocturno falla de forma visible cuando no encuentra los archivos del cliente
  Dado que los archivos adjuntos de un cliente no se encuentran en la ruta esperada
  Cuando se ejecuta el respaldo nocturno automático
  Entonces el proceso termina con error visible, el equipo recibe una alerta y no se registra el respaldo como exitoso

Escenario: Restauración de un cliente desde su respaldo
  Dado que existe el respaldo del día anterior de la empresa "Constructora Andina"
  Cuando el administrador lo restaura en un ambiente de pruebas
  Entonces la empresa puede iniciar sesión y consultar normalmente tanto sus registros como sus archivos adjuntos
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Corregir ruta real de `filestore` (`/var/lib/odoo/filestore`), activar `set -euo pipefail` y validar tamaño no vacío en cada paso (dump, copia, upload).
> - Incluir tenants suspendidos, `pg_dumpall --globals-only` y política de retención.
> - Subida a almacenamiento S3/externo fuera del mismo Ceph/MinIO del clúster, con TLS verificado y cifrado en reposo/tránsito.
> - Documentar Restore Drill #1 (RTO y RPO medidos).
> - Descarga desde el portal del cliente vía `POST` con `csrf_token` (no `GET`), streaming sin cargar en RAM y límite de descargas concurrentes.
> - **Avance `21/12/2026` (`docs/specs/hu17-verifiable-backups.md`):** scripts versionados en `infra/backup/` (`pg-dump-all.sh`, `filestore-dump-all.sh`, `prune-s3.sh`, `restore-drill.sh`) y sincronizados byte a byte en `k8s/backup/20-configmap-scripts.yaml`: `bash` + `set -euo pipefail`, ruta real `/var/lib/odoo/filestore`, soporte de slugs con guiones (`odoo_<slug>`), `pg_dumpall --globals-only`, respaldo de clientes suspendidos con pod auxiliar `readOnly` non-root (`kubectl create -f -`) y `Role`/`RoleBinding` acotado por namespace (`odoo-admin` y `portal/k8s_utils/manifests.py`, reduciendo `ClusterRole/backup-runner` solo a listar namespaces), validación `pg_restore --list`/`gzip -t`/`head-object`, cifrado cliente AES-256-CBC PBKDF2 SHA-256 (`.enc`) y TLS verificado por defecto (también en `05-setup-pgbackrest.sh`). Verificado con `18/18` pruebas en `infra/backup/tests/test_backup_scripts.py`, `51/51` en `portal/tests/`, `flake8`/`bandit`/`bash -n` limpios y `29` YAML (`111` documentos, `0` claves duplicadas). **Pendiente operativo externo (`HU-24`):** bucket S3 externo independiente y ejecución en vivo del Simulacro #1 registrando RTO/RPO reales en `docs/wiki/Runbook-Backup-and-Restore.md`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Botón para que el cliente descargue su respaldo desde el portal (lo pide a soporte). La alerta de respaldo fallido pasa a `HU-25`.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-18 (Técnico): Pruebas automáticas continuas y estabilidad del servicio ante alta demanda — (7 horas)

**Como** Equipo de desarrollo de AEI Software,  
**Quiero** que cada cambio pase pruebas automáticas reales antes de publicarse y que los ambientes cuenten con límites equilibrados de memoria, conexiones y salud del servicio,  
**Para** evitar que código con errores llegue a producción y prevenir caídas cuando varios clientes trabajen en simultáneo.

**Criterios de Aceptación:**
- [ ] Cada cambio al código ejecuta automáticamente las pruebas de los módulos propios y del servicio que crea los sistemas; si una prueba falla, el cambio no se aprueba. *(Ya configurado en `.github/workflows/ci-cd.yml` y `ci.yaml` el `21/12/2026`; resta confirmar la primera corrida real en verde en GitHub Actions al subir el PR.)*
- [ ] Las revisiones automáticas de seguridad y de claves filtradas bloquean cambios inseguros antes de integrarlos. *(Ya quitado `continue-on-error: true` de `pip-audit`, `semgrep` y `trivy`, más `gitleaks` sobre historial y `trivy image` antes de publicar el `21/12/2026`; resta confirmar la corrida real en GitHub Actions.)*
- [x] Todas las pruebas del sitio público, incluida la página de precios, pasan en verde (`21/12/2026`: `TestPricingPage` corregido → **`406/406`** en los 6 módulos de Odoo, `0` fallas y `0` errores).
- [x] Cada cliente tiene un límite de conexiones a la base de datos, para que uno solo no sature a los demás (`21/12/2026`: `db_maxconn`, límites de memoria/tiempo y `CONNECTION LIMIT` en PostgreSQL por plan en alta y cambio de plan, más `db_maxconn` en `odoo-admin`/`odoo-stg`, cubierto por `62/62` pruebas en `portal/tests/`).
- [x] La limpieza automática de bases sin uso nunca toca las bases del sistema (`21/12/2026`: `_PROTECTED_DBS`, `is_reserved()`, `LIKE 'odoo\_%' ESCAPE '\'` y pruebas de `GET`/`DELETE /api/v1/gc/dbs`).

**Escenario Gherkin:**
```gherkin
Escenario: Un cambio con una prueba rota no puede publicarse
  Dado que se propone una modificación que rompe una prueba del módulo de suscripciones
  Cuando se ejecutan los controles automáticos de calidad
  Entonces la verificación falla e impide integrar el cambio en la rama principal
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - CI (`.github/workflows/ci-cd.yml` y `ci.yaml`): ejecutar tests Odoo de todos los módulos propios (`aei_website`, `odoo_k8s_saas`, `odoo_k8s_saas_subscription`, `odoo_k8s_saas_support`, `saas_security_hardening`, `payment_qr_ganadero`) y tests de `portal/` en BD descartable; quitar `continue-on-error` de `pip-audit`, `semgrep` y `trivy`; activar `gitleaks` sobre historial; fijar GitHub Actions por SHA; escanear imágenes antes de publicar; hacer que `ci.yaml` espere a `ci-cd.yml`.
> - Corregir test preexistente `TestPricingPage.test_pricing_page_uses_own_chrome_and_renders_heading` (espera `<header id="top">`, ausente con `no_header=True`).
> - Definir `db_maxconn` y límites de memoria/tiempo por tenant coherentes con HAProxy (200 conexiones) y PostgreSQL (hoy un Starter sin `db_maxconn` puede abrir hasta 256).
> - Sondas `liveness`/`startup` en `odoo-admin` y `cloudflared`; `PodDisruptionBudget` compatibles con drenado de nodos.
> - Unificar manifiestos (`k8s/`, `k8s/prod/`, `07-staging.yaml`) y corregir `apply-manifests.sh`.
> - Extender `.github/scripts/structure_gate.py` a `portal/`; escapar `_` en `LIKE 'odoo\_%'` dentro del script de limpieza de bases huérfanas (`gc.py`) y validar lista de bases protegidas.
> - **Avance `21/12/2026` (`docs/specs/hu18-ci-and-stability.md`):** corregido `TestPricingPage.test_pricing_page_uses_own_chrome_and_renders_heading` (`no_header=True` omite `<header id="top">`) → suite completa de 6 módulos en **`406/406` en verde (0 fallas, 0 errores)**; configurados `db_maxconn`, `limit_memory_soft/hard`, `limit_time_cpu/real` y PostgreSQL `CONNECTION LIMIT` por plan (`starter` 8/16, `pro` 12/32, `enterprise` 16/48) en `portal/k8s_utils/manifests.py` y `portal/routers/instances.py` (alta + `PATCH /upgrade`), `db_maxconn` en `06-odoo-admin*.yaml` (`32`) y `07-staging.yaml` (`16`), más pruebas `DELETE /api/v1/gc/dbs` en `test_resource_limits_and_gc.py` (**`62/62` en `portal/tests/`**, **`18/18` en `infra/backup/tests/`**, **`11/11` JS** = **`497/497`** pruebas locales en verde); `.github/workflows/ci-cd.yml` suma `unit-tests` y `odoo-tests` bloqueantes y elimina `continue-on-error: true` de `pip-audit`/`semgrep`/`trivy config`; `.github/workflows/ci.yaml` se encadena vía `workflow_run` y escanea con `trivy image` antes de publicar; `.github/scripts/security_gate.sh` audita archivos rastreados con `git ls-files` a toda profundidad. **Pendiente:** confirmar la primera corrida real en verde en GitHub Actions al subir el PR.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Pruebas base de todos los módulos propios, chequeos de salud de los servicios y una sola fuente de configuración por entorno (esto último se cubre con la lista Go / No-Go de `HU-22`).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-19: Marca blanca total (sin menciones a terceros) y términos legales propios — (10 horas)

**Como** Dueño del negocio AEI Software,  
**Quiero** que ninguna página, vista previa al compartir enlaces, pantalla de error, correo ni documento legal que ve el cliente mencione marcas de terceros,  
**Para** presentar AEI Software como una plataforma propia, seria y coherente.

**Criterios de Aceptación:**
- [x] Al compartir los enlaces principales del sitio (portada, precios y contacto) por WhatsApp, redes sociales o buscadores, el título y la descripción hablan exclusivamente de AEI Software y respetan las ediciones del equipo de marketing (`07/12/2026`).
- [x] El sitio oculta avisos o firmas del motor subyacente, elimina enlaces sociales genéricos y mantiene textos propios en los planes.
- [x] La página de Términos y Condiciones es propia de AEI Software, está en español con la estética oficial e incluye los 10 puntos base del servicio (`11/12/2026`).
- [x] Las páginas de error (enlace no encontrado, acceso restringido o error inesperado) muestran mensajes claros en español con la imagen de AEI Software, botones útiles para volver y sin detalles técnicos expuestos (`11/12/2026`).
- [x] Todos los correos automáticos al cliente, el portal, la categoría de planes y los contratos de suscripción están libres de menciones a Odoo y a la antigua pasarela del Banco Mercantil (`11/12/2026`).
- [x] El enlace «Elige tu plan» del pie de página lleva directamente a la sección de planes en lugar de la tienda genérica (`11/12/2026`).
- [x] La categoría interna de los planes refleja el nombre comercial «AEI Software SaaS».
- [x] Una prueba automática vigila el código y falla de inmediato si vuelve a aparecer alguna mención indebida en correos, contratos, portal o páginas públicas (`11/12/2026`).
- [x] Los correos automáticos al cliente usan los colores corporativos de AEI Software (`18/12/2026`).
- [x] Los correos que envía el sistema por su cuenta (recuperar contraseña, invitación de usuario, bienvenida del portal, aviso de ingreso desde un dispositivo nuevo y el pie «Powered by» de todas las notificaciones) hablan español, firman como AEI Software y no mencionan a Odoo ni enlazan a odoo.com (`21/12/2026`).
- [ ] El texto legal de Términos y Condiciones está aprobado por el negocio o su asesor legal, y se enlaza una Política de Privacidad propia. *(La Política de Privacidad propia en `/privacy` ya quedó publicada y enlazada desde el pie y `/terms` el `21/12/2026`; resta únicamente la aprobación legal formal del negocio o su asesor sobre `/terms` y `/privacy`.)*
- [x] Cualquier pantalla residual de la tienda o del inicio de sesión muestra solo textos en español y sin marcas de terceros (`21/12/2026`: títulos en español en `/web/login`/`/web/signup`/`/web/reset_password`, redirección de `/shop` a `/pricing#planes` y `/shop/<plan>` a `/checkout`, y limpieza del fallback `"Odoo-SaaS"`).
- [x] Las condiciones de soporte (horarios, tiempos de respuesta y alcance) están publicadas junto con los términos (`21/12/2026`: sección `/terms#soporte` y cláusula 5 alineada a respaldos a pedido en `v1.0`).

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente comparte el enlace del sitio y lee los términos antes de pagar
  Dado que un visitante comparte la dirección oficial de AEI Software en WhatsApp
  Cuando el chat muestra la vista previa del enlace
  Entonces el título y la descripción presentan a AEI Software sin mencionar marcas de terceros
  Y al abrir "Términos y condiciones" desde la contratación lee el documento legal propio de AEI Software en español
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Entregado parcialmente el `07–11/12/2026` en `aei_website` `18.0.1.10.0`, `odoo_k8s_saas` `18.0.3.4.0` y `odoo_k8s_saas_subscription` `18.0.1.14.0`.
> - Correos del sistema (`21/12/2026`, `aei_website` `18.0.1.14.0`): el correo «Cambiar contraseña» de Odoo decía «cuenta de Odoo» y todas las notificaciones cerraban con «Con la tecnología de Odoo» enlazando a odoo.com. `views/white_label/system_mails.xml` hereda `auth_signup.reset_password_email`, `auth_signup.alert_login_new_device`, `mail.mail_notification_layout` y `mail.mail_notification_light`. Las plantillas de otros módulos (en `noupdate`) se reescriben en código con `tools/system_mail_branding.py` para cada idioma instalado, desde `post_init_hook` (instalación nueva) y `migrations/18.0.1.14.0` (bases existentes): la invitación (`auth_signup.set_password_email`) pasa a un texto propio en español; bienvenida, portal, 2FA, validación de perfil e insignias solo cambian marca, enlace y color. Pruebas: `tests/test_system_mail_white_label.py` (4/4); regresión 245 pruebas con 1 falla previa (`TestPricingPage`, `HU-18`). Verificado en la base local: 0 plantillas con «Odoo». Pendiente: cargarlo en Staging y repetir la auditoría en `es_BO`.
> - SEO versionado en `models/pages/page_seo.py` (`/`, `/pricing`, `/contactus`), etiqueta `generator` neutra y ocultamiento de «Powered by Odoo» en `views/white_label.xml`, limpieza de redes en `website_social_accounts.py`.
> - Página `/terms` propia (`controllers/terms.py`, `views/white_label/terms_page.xml`); páginas de error `400`/`403`/`404` y genérica con cromo AEI ocultando trazas fuera de modo debug; pie «Elige tu plan» hacia `/pricing#planes`.
> - Migraciones `post-migrate` actualizando correos, términos de suscripción y categoría (`Odoo-SaaS` → `AEI Software SaaS`, conservando XML ID).
> - Pendiente: aprobación legal de `/terms` + Política de Privacidad, paleta AEI en correos, revisión de textos visibles en `/shop` y títulos en español de `/shop` y `/web/login`.
> - Avance `21/12/2026` (`aei_website` `18.0.1.16.0`, `docs/specs/hu19-whitelabel-and-legal.md`): publicada `/privacy` (`views/white_label/privacy_page.xml`, `controllers/terms.py`) enlazada desde el pie (`views/layout.xml`) y `/terms`; cláusula 5 alineada a `v1.0` (respaldos a pedido) y cláusula 6 (`/terms#soporte`) ampliada con horarios, tiempos de primera respuesta (`2 h` / `4 h` / `1 día hábil`) y alcance incluido/excluido; títulos en español en `login_layout.xml`; redirección de `GET /shop` → `/pricing#planes` y `/shop/<plan>` → `/checkout` en `controllers/shop_redirect.py` sin tocar `/shop/cart/update` ni `/shop/cart`; limpiado fallback `"Odoo-SaaS"` en `product_template.py`. Pruebas: `tests/test_whitelabel_legal_and_shop.py` (`5/5`), suite completa `/aei_website` en `175/175` (`0` fallas, `0` errores), `structure_gate.py`/`flake8`/`bandit` limpios. **Pendiente externo:** aprobación legal formal de `/terms` y `/privacy` (y auditoría de correos en `es_BO` al desplegar en Staging).
> - Pruebas: `tests/test_branding_guard.py` y `tests/test_portal_and_errors.py`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Nada sale. Se suman las condiciones de soporte que venían de `HU-25`; los plazos de mora de los correos se verifican en `HU-15`.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-20 (Técnico): Banco Ganadero simulado para pruebas completas sin depender del banco — (7 horas)

**Como** Equipo de desarrollo y calidad de AEI Software,  
**Quiero** contar con un modo de banco simulado que se comporte igual que el Banco Ganadero real (emisión de QR, consulta de estado, listado de pagos y aviso instantáneo),  
**Para** probar y cerrar todos los flujos de cobro y renovación sin quedar bloqueados esperando respuestas o habilitaciones del banco.

**Criterios de Aceptación:**
- [x] En modo de pruebas, la consulta de estado y el resumen de operaciones devuelven respuestas realistas según los cobros generados, en lugar de respuestas vacías o fijas.
- [x] El simulador lleva un registro de los códigos QR generados: al simular que un cliente pagó un QR, tanto la consulta de estado como el resumen diario lo reportan inmediatamente como pagado.
- [x] El modo simulado tiene candados de seguridad estrictos: solo funciona en ambientes de prueba, muestra un aviso visible de demostración y queda completamente bloqueado en Producción para evitar activar clientes sin pago real.
- [x] Las mismas pruebas automáticas de cobro corren contra el simulador hoy y podrán correrse contra el ambiente de pruebas real del banco apenas entregue sus credenciales.
- [x] Cada historia de cobro puede distinguirse claramente entre «verificada en simulación» y «certificada contra el banco real», evitando frenar el avance técnico.
- [x] Las pruebas con el banco simulado reproducen los fallos reales del banco (QR anulado, QR vencido, sesión que expira a los 5 minutos, errores y demoras) (`21/12/2026`: vencimiento automático por `expirationDate` en hora de Bolivia, `expire()`, escenario `expired` en el proveedor y timeout en `/collections` cubiertos; `117/117` en `payment_qr_ganadero`).

**Escenario Gherkin:**
```gherkin
Escenario: Probar la confirmación automática y activación sin conexión al banco real
  Dado que el cobro por Banco Ganadero está configurado en modo "Prueba" y se generó un QR de Bs 349,00
  Cuando el equipo simula el pago de ese QR
  Entonces la consulta de estado lo informa como pagado, el resumen del día lo incluye y la suscripción del cliente se activa automáticamente
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Implementar libro de pagos simulados cuando `provider.state == 'test'` respondiendo con el esquema v1.17.4 (`COD000`, `orderState`, `payday`, `transactionNumber`, `orders`) en `/qrcode/status` y `/qrcode/transactions`, además de disparar notificaciones webhook entrantes simuladas.
> - Reproducir fallos y peculiaridades del sandbox real del banco: `orderState` 1/2/3/5, expiración JWT a 5 min, `HTTP 500` ante guion en `gloss`, latencia alta.
> - Bloquear la simulación por variable de entorno en Producción (coordinado con `HU-16`) y mostrar rótulo de modo demo.
> - Avance `16/12/2026`: simulador `SimulatedBank` con libro de cobros, escenarios `ok`/`cancelled`/`unknown_state`/`bank_error`/`timeout`, candado `AEI_BANK_SIMULATION=0` y aviso en el formulario; etiquetas `bank_sim` y `bank_real`. **Pendiente:** simular un QR vencido.
> - Cerrada el `21/12/2026` (`docs/specs/hu20-bank-simulator.md`): `SimulatedBank` guarda `expirationDate`, evalúa vencimiento en calendario de Bolivia (`is_date_past` en `bank_wire.py`) devolviendo `orderState = 3` en `/status` y `/transactions`, agrega `expire(qr_id)` (sin alterar QRs pagados) y rechaza `pay()` sobre QRs vencidos o anulados; el proveedor agrega `expired` (`QR vencido`) en `qr_ganadero_sim_scenario`. Verificado de extremo a extremo con `tx._qr_ganadero_poll_one()` (renovación de JWT vencido + cancelación automática por QR vencido) y timeout en `/collections`: **`117/117`** pruebas en verde en `/payment_qr_ganadero`, `3/3` JS y `structure_gate.py`/`flake8`/`bandit`/`security_gate.sh` limpios.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Nada sale; se reduce a revisar y completar.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-21: Ambiente del cliente listo en español de Bolivia con los módulos de su plan y SIAT preinstalado — (10 horas)

**Como** Cliente que acaba de contratar el plan Starter, Pro o Advanced (o activar la prueba gratuita de 15 días),  
**Quiero** que mi ambiente nazca en español de Bolivia con los módulos operativos de mi plan ya listos para usar y el módulo de facturación SIAT preinstalado,  
**Para** empezar a trabajar desde el primer minuto y poder habilitar la facturación fiscal más adelante sin reinstalar mi sistema.

**Decisión del negocio (09/12/2026):** en la primera versión (`v1.0`) cada ambiente nace con la localización boliviana y el módulo SIAT **instalados pero inactivos**, ya que emitir facturas fiscales ante el SIN requiere trámites previos de AEI y de cada empresa cliente (se gestionan después de la salida de `v1.0`).

**Criterios de Aceptación:**
- [ ] Cada sistema nuevo nace en español de Bolivia con los módulos de su plan: **Starter** trae Ventas, Facturación, Contabilidad base y Contactos; **Pro** suma Inventario, Compras, Proyectos, multimoneda y contabilidad analítica; **Advanced** suma Fabricación. La localización boliviana se entrega sola en cada ambiente nuevo.
- [ ] Cada cliente solo puede usar los módulos de su plan (un Starter no puede instalarse módulos de Pro o Advanced).
- [ ] **Módulo SIAT instalado pero inactivo:** mientras el cliente no complete su habilitación fiscal, el sistema no se comunica con el SIN, no deja emitir facturas fiscales por error y muestra un aviso claro. *(Plazo: si el paquete no pasa la prueba antes del `30/12/2026`, el SIAT sale de `v1.0` y se ajustan los textos de `HU-26`.)*
- [ ] El paquete de localización boliviana y SIAT se prueba estable, sin conflictos de licencias ni complementos innecesarios.
- [ ] En una prueba real, el sistema arranca sin fallos, en español de Bolivia y en un tiempo razonable.
- [ ] El registro de un cliente nuevo no se bloquea si el correo de confirmación se demora.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente contrata el plan Starter y recibe su ambiente listo con SIAT preinstalado pero inactivo
  Dado que la empresa "Constructora Andina" completa la compra del plan "Starter"
  Cuando su ambiente privado termina de prepararse y el administrador inicia sesión
  Entonces el sistema abre en español de Bolivia con los módulos del plan Starter y el módulo SIAT preinstalado
  Y al intentar emitir una factura fiscal muestra un aviso claro indicando que la facturación SIAT aún requiere habilitación fiscal
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Evidencia verificada (`09/12/2026`):
>   - En `addons/aei_website/data/saas_plans.xml`, `Starter`, `Pro` y `Advanced` tienen vacíos `install_modules`, `addons_repos_json` y `custom_image`, por lo que `portal/k8s_utils/manifests.py` inicializa hoy solo con `--init=base` sobre `odoo:18.0`.
>   - La imagen oficial `odoo:18.0` incluye `l10n_bo` («Bolivia - Accounting» 2.0).
>   - `AEI-Software/aei-l10n-bo` tiene rama `18.0` (commit `eab3b4b`, 12/08/2026: 16 módulos en `addons/`, más `vendor/`, `vendor-overlay/` y `l10n_bo_accounting_kit_fixes`; auditar dependencias/licencias con Cybrosys).
>   - En `AEI-Software/aei-custom-odoo-images` (`main`, `cc7ef0c`), el horneado (`AEI_L10N_BO_MODULES`, `stage-addons.sh`, `stage-vendor.sh`) hoy solo está en `19.0/`; replicarlo en `18.0/` con tag inmutable GHCR `:18.0-<sha>` o vía `addons_repos_json` con `GIT_TOKEN` de solo lectura.
>   - `l10n_bo_core.service_url` queda vacío tras el primer arranque (base para estado «instalado pero inactivo»).
> - Idioma `es_BO`; incluir `mrp` en Advanced; revisar si `auth_signup_verify_email` está instalado y evitar que bloquee el Paso 1 de `/checkout` ante fallos SMTP.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Nada sale; se unen los criterios parecidos.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-22: Certificación integral previa al lanzamiento y pase oficial a Producción (`v1.0`) — (6 horas)

**Como** Administrador de la plataforma y Dueño del negocio AEI Software,  
**Quiero** completar una certificación formal de punta a punta en el ambiente de pruebas, actualizar la guía operativa de despliegue y firmar la lista de aprobación («Go / No-Go») antes de abrir Producción,  
**Para** lanzar oficialmente la primera versión (`v1.0`) de forma segura, controlada y con plan inmediato de reversión si algo fallara.

**Criterios de Aceptación:**
- [ ] La guía oficial de despliegue está actualizada con los pasos y módulos de la primera versión (sin referencias al banco antiguo ni pasos obsoletos). Incluye la documentación de la versión oficial de `HU-23`.
- [ ] Antes del lanzamiento se revisa el servidor de producción (`HU-24`): certificados, seguridad, respaldos, monitoreo y alertas.
- [ ] El lanzamiento ocurre solo después de unificar la versión de código (`HU-23`) y de tener listo el servidor de producción (`HU-24`).
- [ ] Aprueban en el ambiente de pruebas las **8 pruebas integrales obligatorias** sin intervención técnica manual:
  1. Registro y recuperación completa de contraseña (`HU-07`).
  2. Consulta comercial enviada desde contacto y recibida en el correo real, más bloqueo ante ráfagas de spam (`HU-08`).
  3. Prueba gratuita de 15 días con dirección de empresa, módulos del plan y SIAT inactivo en español de Bolivia, y rechazo de una segunda prueba gratuita (`HU-12`, `HU-21`).
  4. Compra paga con QR (primero simulado y luego con Banco Ganadero real), factura pagada, correo recibido y avance automático a la pantalla de éxito (`HU-09`, `HU-10`, `HU-11B`, `HU-13`).
  5. Confirmación automática de pago por revisión periódica sin aviso instantáneo tras más de 6 minutos (`HU-11A`).
  6. Ciclo completo de mora: factura vencida → recordatorios → suspensión automática → pago de renovación → reactivación automática (`HU-15`).
  7. Respaldo nocturno completo de datos y archivos más restauración exitosa de un cliente de prueba (`HU-17`).
  8. Conexión real desde Claude a un sistema de prueba, con permisos por rol (`HU-27`).
- [ ] Se firma la lista **Go / No-Go**: credenciales reales del Banco Ganadero verificadas, correo saliente corporativo autenticado, textos legales aprobados, respaldo completo previo, configuración igual entre pruebas y producción y autorización explícita del dueño.
- [ ] Se hace el despliegue oficial en producción con cobro real habilitado, simulador bloqueado y una compra real de verificación en los primeros 15 minutos.
- [ ] El lanzamiento arranca en **beta controlada** (primeros 3 a 5 clientes acompañados durante 1 a 2 semanas) con un procedimiento de reversión probado y documentado.

**Escenario Gherkin:**
```gherkin
Escenario: Aprobación del pase oficial a Producción v1.0
  Dado que todas las historias obligatorias de la primera versión están cerradas y las 8 pruebas integrales aprobaron en pruebas
  Cuando el dueño firma la lista Go/No-Go y se ejecuta el despliegue oficial en Producción
  Entonces la plataforma inicia saludable, sin menciones a marcas de terceros y con el cobro real del Banco Ganadero activo
  Y una compra real de control confirma el pago, emite la factura, envía el correo y entrega el ambiente privado del cliente por HTTPS
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Actualizar `DEPLOY.md`: reemplazar `payment_qr_mercantil` por `payment_qr_ganadero`, cambiar `portal:latest` por `portal:stable` y alinear con `docs/wiki/Branch-Strategy-and-Promotion.md`.
> - Promoción por Pull Request `main` → `18.0` con CI en verde; desplegar `portal:stable` y `odoo-admin` en el clúster de `HU-24` con `QR Banco Ganadero` en `state='enabled'` y simulación deshabilitada por entorno.
> - Verificar en vivo: secretos, certificados, Cloudflare, Grafana/Loki, alertas, SMTP con SPF/DKIM/DMARC y prueba de renovación JWT (>6 min) en punto 5 de la certificación.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Nada sale. Suma la prueba de Claude (`HU-27`), la prueba completa de mora que venía de `HU-15` y la revisión de configuración que venía de `HU-18`. Ahora son 8 pruebas integrales.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-23 (Técnico): Definición de una única versión oficial de lanzamiento (`v1.0`) entre pruebas y producción — (4 horas)

**Como** Dueño del negocio y equipo técnico de AEI Software,  
**Quiero** consolidar una única línea oficial de producto para la primera versión (Odoo 18 con conector MCP en Opción A) y ordenar las ramas de desarrollo divergentes,  
**Para** tener la certeza de que exactamente lo mismo que se prueba y aprueba es lo que se despliega a los clientes en Producción.

**Decisión del negocio (09–11/12/2026):** `v1.0` sale sobre **Odoo 18** incorporando la conexión MCP segura de Claude sin consumo extra de infraestructura (`HU-27`). Las iniciativas experimentales (Odoo 19, base de datos independiente por cliente y el asistente integrado en el chat interno) quedan oficialmente para versiones posteriores.

**Criterios de Aceptación:**
- [x] Queda aprobada la versión de plataforma para `v1.0` (Odoo 18, decisión del dueño del `09/12/2026`).
- [x] Queda definida la línea oficial de pruebas y su promoción directa hacia la línea de Producción.
- [ ] Las diferencias entre la línea de pruebas y la de producción se unen revisando los cambios históricos, sin perder ningún ajuste.
- [ ] La línea experimental (Odoo 19, base separada por cliente y asistente en el chat interno) se archiva ordenadamente; solo se rescata lo necesario para el servidor de producción.
- [ ] La versión unificada se despliega y se valida en pruebas antes de la certificación final (`HU-22`).

**Escenario Gherkin:**
```gherkin
Escenario: Una sola versión oficial define lo que se prueba y lo que se despliega en v1.0
  Dado que se acordó lanzar la primera versión sobre Odoo 18 con alcance cerrado
  Cuando se unifican las diferencias pendientes y se archivan las líneas experimentales
  Entonces existe una única versión oficial sin conflictos
  Y el equipo despliega exactamente esa misma versión en pruebas y luego en Producción
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Situación verificada: `main` (Odoo 18 + PostgreSQL compartido Patroni/HAProxy) y `18.0` divergieron (`12` commits en `main`, `6` propios en `18.0`, fusión limpia sin conflictos); `feat/cloud-portability` tiene `42` commits (Odoo 19, CloudNativePG, pod `agent/` de AEI Assistant) y fusionarla completa generaría conflictos en `CLAUDE.md`, `addons/odoo_k8s_saas/models/saas_sale.py` y `portal/k8s_utils/manifests.py`.
> - Acción: revisar los 6 commits de `18.0`, promover `main` → `18.0` por PR, etiquetar/archivar `feat/cloud-portability` portando selectivamente solo infraestructura útil para `HU-24` (inventario por entorno, Longhorn, S3 genérico).
> - Actualizar `docs/wiki/Branch-Strategy-and-Promotion.md`, `CLAUDE.md` y `DEPLOY.md`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Ratificación escrita del alcance (la cubre la aprobación de `SDD_RECORTE_ALCANCE_V1`) y la documentación de la línea oficial (pasa a la guía de `HU-22`).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-24 (Técnico): Entorno de producción real, independiente del laboratorio y dimensionado para clientes — (10 horas)

**Como** Dueño del negocio y equipo de infraestructura de AEI Software,  
**Quiero** contar con un entorno de producción propio, completamente separado del servidor de pruebas y dimensionado para los primeros clientes reales,  
**Para** cobrar y operar empresas reales con continuidad, respaldo y sin riesgo de interferir con otros proyectos.

**Situación verificada (09/12/2026):** el antiguo entorno productivo fue desmantelado el `28/07/2026`, por lo que hoy el sitio se atiende desde un laboratorio compartido con otros clientes y espacio en disco ajustado.

**Criterios de Aceptación:**
- [ ] Se elige dónde correrá producción (con análisis de costos) y el negocio aprueba el presupuesto mensual.
- [ ] Se instala un servidor de producción exclusivo, separado de pruebas y de otros proyectos, con red privada y acceso solo del personal autorizado.
- [ ] La capacidad (procesador, memoria y disco) tiene margen para los primeros clientes y avisa con tiempo si se está llenando.
- [ ] La base de datos de producción tiene sus propias claves y respaldos automáticos guardados fuera del servidor. *(En `v1.0` sin réplica ni alta disponibilidad.)*
- [ ] El dominio oficial apunta solo al entorno correcto, protegiendo el sitio público, la administración y los subdominios de cada cliente.
- [ ] Todas las claves de producción son nuevas y se guardan fuera del código.
- [ ] La documentación describe el entorno real y vigente, y el entorno supera la certificación completa (`HU-22`) antes de recibir al primer cliente.

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente nuevo se crea y opera en el entorno dedicado de Producción
  Dado que el entorno de Producción está instalado, aislado del laboratorio y con capacidad disponible
  Cuando un cliente confirma su pago
  Entonces su ambiente privado se crea en Producción, sus respaldos se guardan fuera del entorno y el equipo recibe alertas ante cualquier anomalía
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Evidencia (`docs/wiki/Environment-Status.md` en `feat/cloud-portability`, `08/08/2026`): producción anterior en `10.40.2.158` (`odoo-admin`, `aeisoftware`) desmantelada el `28/07/2026`. Hoy `www.aeisoftware.com` corre en laboratorio `cruzoil` (`10.9.13.x`, compartido con ~28 contenedores Odoo 17 de otros clientes y ~6 GB libres en Longhorn); en `cotas-staging` también había nodos con ~6 GB libres.
> - Base de datos: clúster PostgreSQL HA compartido (`infra/postgres-ha/` con Patroni + HAProxy) o servicio administrado equivalente (`main` no usa CloudNativePG, ver `HU-23`).
> - Red/Cloudflare: acceso VPN/SSH por clave; túnel dedicado de producción sin duplicar conectores (`*.aeisoftware.com` apunta a un único destino); reglas WAF/rate-limit en `www`, `admin`, `portal` y `*.aeisoftware.com`.
> - Actualizar `DEPLOY.md`, `docs/wiki/Production-Cloud-Environment.md` y `docs/wiki/Branch-Strategy-and-Promotion.md`.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Alta disponibilidad y réplica de la base de datos (pasan a `v1.1` cuando haya clientes que lo justifiquen).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-25 (Técnico): Operación y soporte del lanzamiento: alertas, verificación por alta, canal de incidentes y guía operativa — (5 horas)

**Como** Equipo operativo de AEI Software,  
**Quiero** contar con alertas tempranas ante fallos, una verificación automática después de cada alta de cliente, un canal para comunicar incidentes y una guía clara de respuesta,  
**Para** detectar y resolver problemas antes de que afecten o sean reportados por los clientes.

**Alcance mínimo para `v1.0`:** alertas de respaldo y procesos automáticos, verificación tras cada alta, canal de aviso de incidentes, guía operativa y condiciones de servicio.

**Criterios de Aceptación:**
- [ ] El equipo recibe alertas por correo si falla un respaldo o lleva más de 26 horas sin correr, si se detiene un proceso automático, si el sistema de un cliente da errores o si el disco o la base de datos se están llenando.
- [ ] Cada vez que se crea el sistema de un cliente nuevo, una verificación automática comprueba que la página responde, que el administrador puede entrar y que los módulos del plan quedaron instalados.
- [ ] Existe una guía corta de qué hacer si falla el banco, el correo, la base de datos o el sistema de un cliente, con responsables y contactos.

**Escenario Gherkin:**
```gherkin
Escenario: El equipo se entera de una falla de respaldo antes que el cliente
  Dado que el respaldo nocturno de una empresa cliente falló
  Cuando transcurren más de 26 horas sin un respaldo exitoso
  Entonces el equipo recibe una alerta por correo indicando el cliente afectado y la guía operativa explica cómo resolverlo
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Alertas por correo cubriendo: backups (>26 h o fallidos), `ir.cron` estancados, instancias K3s en error, espacio Longhorn/disco y conexiones PostgreSQL cerca del máximo.
> - Captura centralizada de excepciones (p. ej. Sentry) en `portal/` y Odoo.
> - Smoke test automático post-alta verificando HTTP 200, login `admin` y módulos del plan instalados.
> - Runbook de incidentes en `docs/wiki/` y publicación de SLA alineado con `/terms` (`HU-19`).


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Panel de seguimiento de errores y página de estado pública. Las condiciones de soporte pasan a `HU-19`.
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-26: Promesa comercial transparente sobre la facturación SIAT en `v1.0` — (3 horas)

**Como** Dueño del negocio AEI Software,  
**Quiero** que todo el sitio web, las vistas previas de enlaces, los contratos y los correos expliquen claramente que el módulo SIAT viene preinstalado y que su emisión fiscal se activa una vez completada la habilitación fiscal de AEI y del cliente,  
**Para** vender con total transparencia y nunca prometer una facturación electrónica operativa desde el primer minuto mientras estén pendientes los trámites fiscales.

**Criterios de Aceptación:**
- [ ] El dueño aprueba el mensaje oficial («Módulo de facturación SIAT incluido; se activa al completar la habilitación fiscal») y confirma que los precios no cambian.
- [ ] La portada, la página de precios, las tarjetas, la comparativa y las preguntas frecuentes explican ese mensaje, y los textos al compartir enlaces en WhatsApp o buscadores dejan de decir que SIAT funciona de inmediato.
- [ ] Los contratos, los Términos y Condiciones, la descripción de los planes y los correos comerciales aclaran que el módulo viene instalado pero requiere trámites fiscales de AEI y del cliente.
- [ ] Se actualizan las pruebas automáticas del sitio y los textos de referencia de `HU-01` y `HU-04`.

**Escenario Gherkin:**
```gherkin
Escenario: El visitante comprende claramente cómo se activa la facturación SIAT
  Dado que en la primera versión el módulo SIAT viene preinstalado pero requiere trámites fiscales previos
  Cuando un visitante comparte el enlace del sitio en WhatsApp y recorre la portada, los planes, las preguntas frecuentes y los términos
  Entonces ningún texto afirma que la emisión fiscal funciona desde el primer día sin habilitación
  Y encuentra una explicación clara de los pasos necesarios para activarla
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - Evidencia verificada (`09/12/2026`, ~15 archivos a actualizar):
>   - Sitio: `addons/aei_website/views/home/plans.xml`, `processes.xml`, `faq.xml`, `views/pricing/pricing_page.xml`, `views/layout.xml`, `views/checkout/checkout_page.xml`, `views/account/login_layout.xml`, `models/plans/plan_copy.py`, `plan_seed.py`, `views/product_plan_form.xml`, `data/catalog/modules.json`.
>   - SEO: `addons/aei_website/models/pages/page_seo.py` (`/`, `/pricing`, `/contactus`).
>   - Contratos y planes: `addons/odoo_k8s_saas_subscription/data/subscription_templates.xml`, `addons/aei_website/data/saas_plans.xml`, `/terms` (`HU-19`) y correos.
> - Actualizar pruebas: `test_pricing_page.py`, `test_plan_product_config.py`, `test_white_label.py`.
> - Nota fiscal: la factura generada internamente por Odoo no es una factura SIAT; definir el proceso fiscal de AEI mientras no se active la emisión SIAT.


> [!note]- Recorte de alcance de v1.0 (`19/12/2026`)
> - Sale de `v1.0` y queda en `BACKLOG_V1_1_FUTURO`: Guía de habilitación fiscal para el cliente y definir cómo factura AEI mientras no tiene SIAT (**sigue siendo una tarea de negocio y contabilidad, con fecha antes del lanzamiento**).
> - Detalle y motivo: `SDD_RECORTE_ALCANCE_V1`.

---

### HU-27: Conexión segura del asistente de inteligencia artificial (Claude) con permisos por rol — (6 horas) *(NUEVA — Prioridad P1 / `v1.0`)*

**Como** Cliente que activa su suscripción o prueba gratuita de 15 días en AEI Software,  
**Quiero** que mi ambiente privado nazca listo para conectarse de forma segura con Claude, con permisos claros por usuario (solo lectura, lectura y escritura, o administrador limitado),  
**Para** consultar y operar mi negocio asistido por inteligencia artificial sin configuraciones técnicas complejas y sin riesgo de que alguien modifique configuraciones críticas o instale módulos desde la IA.

**Decisión del negocio (11/12/2026):** para la primera versión (`v1.0`) cada ambiente incluye el conector directo seguro para Claude sin consumir servidores ni memoria adicional por cliente. El asistente conversacional integrado dentro del chat interno queda para la siguiente versión.

**Criterios de Aceptación:**
- [ ] Los complementos necesarios para la conexión con Claude se empaquetan de forma segura y controlada para entregarse en los ambientes de clientes sin exponer código interno de la plataforma.
- [ ] Todo ambiente nuevo —tanto de planes pagos (Starter, Pro y Advanced) como de pruebas gratuitas de 15 días— nace con la conexión para Claude ya instalada y lista para activar.
- [ ] Ningún usuario puede usar la conexión con Claude por defecto: el administrador de la empresa debe asignar explícitamente uno de los tres roles («Solo lectura», «Lectura y escritura» o «Administrador IA»); toda clave nueva nace en modo «Solo lectura» y un usuario de solo lectura nunca puede crear claves de escritura.
- [ ] El acceso por inteligencia artificial solo permite interactuar con datos operativos del negocio autorizados y bloquea automáticamente acciones críticas (crear usuarios, cambiar permisos, instalar o desinstalar módulos o alterar configuraciones sensibles), incluso cuando la clave pertenece al administrador de la empresa.
- [ ] El punto de conexión para Claude cuenta con límite de solicitudes para evitar sobrecargas, rechaza accesos sin clave válida y responde correctamente a clientes autorizados.
- [ ] Tanto las restricciones de permisos por rol como una prueba real completa (alta de prueba gratuita de 15 días y conexión en vivo desde Claude) quedan verificadas antes del lanzamiento.

**Escenario Gherkin:**
```gherkin
Escenario: Un ambiente nuevo nace listo para conectar Claude respetando los permisos de cada usuario
  Dado que una empresa activa su prueba gratuita de 15 días o contrata un plan en AEI Software
  Cuando su ambiente privado queda listo para operar
  Entonces un usuario sin permiso asignado no puede generar claves ni conectarse desde Claude
  Y un usuario con rol "Solo lectura" puede consultar datos de su negocio desde Claude sin poder modificarlos
  Y cualquier intento desde Claude —incluso usando la cuenta del administrador— de crear usuarios o instalar módulos es bloqueado automáticamente
```

> [!note]- Notas técnicas de implementación (referencia para desarrollo)
> - **Arquitectura Opción A (K3s mono-BD, 0 MB extra de RAM):** cada tenant corre en su propio namespace `odoo-<tenant>` con `dbfilter = ^<db>$`, `list_db = False`, `proxy_mode = True` (`portal/k8s_utils/manifests.py`), por lo que `https://<subdominio>.aeisoftware.com/mcp` funciona sin `dbfilter_from_header` (a diferencia del viejo despliegue Docker Multi-BD) y sin pod `agent/` dedicado (`AEI Assistant` en Discuss queda fuera de `v1.0`).
> - **Empaquetado seguro:** `muk_web_utils`, `muk_mcp` (`18.0.3.2.11`), `muk_mcp_access` (fijados por commit) y el módulo propio `aei_mcp_roles` entregados en la imagen cliente `18.0` (`HU-21`) o en `AEI-Software/aei-odoo-saas-agent@18.0` (compatible con whitelist de `HU-16`; nunca clonar el monorepo `aei-odoo-saas` en tenants).
> - **Preinstalación:** agregar `muk_mcp,muk_mcp_access,aei_mcp_roles` a `install_modules` en `addons/aei_website/data/saas_plans.xml` para los 3 planes y pruebas de 15 días.
> - **Control de roles (`aei_mcp_roles`):** revocar `perm_create=True` de `base.group_user` sobre `muk_mcp.key` y cambiar `default='write'` en `models/key.py` a `'read'`; crear 3 grupos opt-in (`MCP: Solo lectura`, `MCP: Lectura y escritura`, `MCP: Administrador`).
> - **Whitelist y guardrail ORM:** precargar modelos de negocio permitidos en `muk_mcp_access` (excluyendo `ir.module.module`, `ir.config_parameter`, `res.users`, `res.groups`, `ir.cron`, `ir.actions.server`, `ir.mail_server`) y guardrail gateado por `context.get('mcp_name')` bloqueando `res.users.create/write`, `ir.module.module.button_*` e `ir.config_parameter.set_param` incluso para `admin`.
> - **Borde K3s:** middleware Traefik de rate-limit para `/mcp` sin compresión gzip en `k8s/03-traefik-middleware.yaml`; verificar `POST /mcp` sin token → `401` y con `Authorization: Bearer <clave>` → `200`.
> - **Pruebas:** TDD `TransactionCase`/`HttpCase` de `aei_mcp_roles` + prueba en vivo en Staging K3s conectando Claude con `Authorization: Bearer <clave>`.
> - **Coordinación comercial (`HU-02B`):** antes de publicar el distintivo «MCP con Claude incluido» en Producción (`18.0`), confirmar que esta historia está cerrada (o cambiar el subtítulo del badge a «Próximamente» desde Productos mientras se termina).

---

## PARTE 3 — REGISTRO DE CAMBIOS Y HOJA DE RUTA OFICIAL `v1.0` (16/12/2026)

| Tipo | Historias | Qué cambió |
| :--- | :--- | :--- |
| **Cierre `HU-10` (`22/12/2026`)** | `HU-10` *(cerrada `[x]`)* | Certificación real en vivo contra Producción del Banco Ganadero: tras pagar `Bs 1,00` (`PEDIDO S00260`), el banco invocó `POST /payment/qr_ganadero/login` (`200`, 51 ms) y `POST /payment/qr_ganadero/payments` (`200`, 162 ms) a las `20:15:36 UTC`, confirmando el pago, avanzando la pantalla a `step=done`, activando la suscripción y enviando los correos reales por Brevo. Con esto `v1.0` suma `17` historias / `119 h` cerradas. |
| **Cierre `HU-09` (`22/12/2026`)** | `HU-09` *(cerrada `[x]`)* | Cargadas y verificadas en vivo las credenciales de Producción del Banco Ganadero (`https://api.bg.com.bo/bgprod/empresas`, `X-Api-Key`, cobrador dedicado de GanaNet, referencia `COBROS QR`): «Probar conexión» en verde y QR real de `Bs 1,00` (`PEDIDO S00260`, `VCTO. 2026-12-23`) generado en el Paso 3 y reconocido por app bancaria. Con esto `v1.0` suma `16` historias / `108 h` cerradas. |
| **Cierre `HU-20` (`21/12/2026`)** | `HU-20` *(cerrada `[x]`)* | Cerrado el último criterio del banco simulado (`docs/specs/hu20-bank-simulator.md`): `SimulatedBank` guarda `expirationDate` y vence QRs automáticamente según calendario de Bolivia (`orderState = 3`), agrega `expire(qr_id)` y rechaza `pay()` en QRs vencidos/anulados, y el proveedor suma el escenario `expired` (`QR vencido`). Suite `/payment_qr_ganadero` en **`117/117`** en verde (`0` fallas, `0` errores). Con esto `v1.0` suma `15` historias / `98 h` cerradas. |
| **Avance `HU-19` (`21/12/2026`)** | `HU-19` *(sigue `[~]`, 12/13 `[x]`)* | Cerrada toda la parte técnica restante (`aei_website` `18.0.1.16.0`, `docs/specs/hu19-whitelabel-and-legal.md`): `/privacy` propia enlazada en pie y `/terms`, condiciones de soporte en `/terms#soporte`, cláusula 5 alineada a `v1.0`, títulos en español en `/web/login`/`/signup`/`/reset_password`, redirección de `/shop` → `/pricing#planes` y `/shop/<plan>` → `/checkout`, y **`175/175`** en `aei_website`. Resta solo aprobación legal formal de `/terms` y `/privacy`. |
| **Avance `HU-18` (`21/12/2026`)** | `HU-18` *(pasa a `[~]`)* | Corregido `TestPricingPage` (**`406/406`** en Odoo), agregados `db_maxconn`, límites de memoria/tiempo y `CONNECTION LIMIT` en PostgreSQL por plan + pruebas `DELETE /gc/dbs` (**`62/62`** en `portal/`, **`18/18`** en respaldos, **`11/11`** JS = **`497/497`** en verde), y endurecidos `ci-cd.yml` (jobs `unit-tests` y `odoo-tests`, sin `continue-on-error`) y `ci.yaml` (`workflow_run` + `trivy image`). Queda en `[~]` únicamente hasta confirmar la primera corrida verde en GitHub Actions al abrir el PR. |
| **Avance `HU-17` (`21/12/2026`)** | `HU-17` *(pasa a `[~]`)* | Cerrados en código, manifiestos y pruebas (`docs/specs/hu17-verifiable-backups.md`): ruta real `/var/lib/odoo/filestore`, `pipefail`, validación de integridad, `pg_dumpall --globals-only`, respaldo de clientes suspendidos con pod auxiliar `readOnly` y RBAC por namespace (`portal/` + `odoo-admin`), cifrado cliente AES-256 + TLS verificado (`05-setup-pgbackrest.sh` y CronJobs), `restore-drill.sh`, runbook actualizado y `18/18` + `51/51` pruebas en verde. Quedan pendientes externos el bucket S3 independiente y ejecutar en vivo el Simulacro #1 (`HU-24`). |
| **Avance `HU-16` (`21/12/2026`)** | `HU-16` *(pasa a `[~]`)* | Cerradas en código y pruebas las 4 fases de seguridad (`docs/specs/hu16-platform-security-isolation.md`): listas blancas y `Secret/odoo-conf` en `portal/` (`49/49`), ACLs de secretos, guardias de acciones, aislamiento de `sale.subscription.line` y `/ticket/close`, candado `AEI_BANK_SIMULATION=0` y retiro de `payment_qr_mercantil` (`18/18` nuevas pruebas Odoo, `405/406` regresión), RBAC/`NetworkPolicy`/rate-limits en `k8s/` e `infra/postgres-ha/`, y depuración de secretos + `gitleaks` sobre historial. Quedan en `[~]` únicamente la rotación viva de claves PG/Grafana y la separación física de Producción (`HU-24`). |
| **Renumeración (`21/12/2026`)** | `HU-16` a `HU-27` y `v1.1` | Se cerraron los huecos de `v1.0`. **Antes → ahora (v1.0):** `HU-17`→`HU-16`, `HU-18`→`HU-17`, `HU-19`→`HU-18`, `HU-20`→`HU-19`, `HU-21`→`HU-20`, `HU-24`→`HU-21`, `HU-25`→`HU-22`, `HU-26`→`HU-23`, `HU-27`→`HU-24`, `HU-28`→`HU-25`, `HU-30`→`HU-26`, `HU-31`→`HU-27`. **Pasan a `v1.1` con letra:** `HU-16`→`HU-06B`, `HU-22`→`HU-01B`, `HU-23`→`HU-18B`, `HU-29`→`HU-21B`. Los commits, pruebas y notas anteriores a esta fecha usan los números viejos; esta tabla permite traducirlos. |
| **Cierre `HU-15` (`21/12/2026`)** | `HU-15` *(cerrada `[x]`)* | La mora se calcula sobre facturas de renovación vencidas e impagas (antes miraba la fecha de renovación, que se adelanta al facturar); pagar reactiva el sistema, apaga los avisos y confirma por correo; cancelar mantiene el servicio hasta el fin del período pagado; el plazo de gracia se cambia desde Odoo; correos, planes y `/terms` dicen los mismos días (`+1`, `+3`, `+5`, `7`). Con esto `v1.0` suma `14` historias / `91 h` cerradas. |
| **Cierre `HU-14` (`19/12/2026`)** | `HU-14` *(cerrada `[x]`)* | Las tarjetas de `/my` (Pedidos, Facturas, Suscripciones, Tickets) dejaron el diseño de fábrica y usan la paleta y las tipografías de AEI (`odoo_k8s_saas_subscription` `18.0.1.17.0`, 4 pruebas nuevas y regresión 33/33). Con esto `v1.0` suma `13` historias / `82 h` cerradas. |
| **Cierre `HU-13` y Brevo en Staging (`19/12/2026`)** | `HU-13` *(cerrada `[x]`)*, `HU-08` | Se detectó y corrigió que Staging (`odoo-stg-conf`) seguía clonando `feat/cloud-portability` en vez de `main`; se actualizaron los 5 módulos y migraciones (`18.0.3.6.0` / `18.0.1.16.0`), se ajustó la cola de correo cada 5 min y se verificó en vivo contra `https://www.aeisoftware.com` y Brevo SMTP real (7/7 pruebas en verde, entrega real desde `info@aeisoftware.com`, enlace de un solo uso y `auto_delete=True`). `HU-13` cierra en `[x]` (`12` historias / `74 h` cerradas); en `HU-08` solo resta restaurar el buzón comercial oficial y las reglas perimetrales en Producción (`HU-24`/`HU-22`). |
| **Recorte de alcance (`19/12/2026`)** | `HU-14`, `HU-15`, `HU-16` a `HU-20`, `HU-21` a `HU-25`, `HU-26` | Se aprobó `SDD_RECORTE_ALCANCE_V1`: 14 criterios salen de `v1.0` (quedan en `BACKLOG_V1_1_FUTURO`), se reescriben los criterios pendientes en lenguaje de negocio y desaparece la marca `v1.0*`. Decisiones: producción sin alta disponibilidad, SIAT inactivo con plazo `30/12/2026`, cancelación al fin del período pagado y sin usuarios adicionales. `HU-27` (MCP con Claude) no cambia. |
| **Divididas** | `HU-11` → `HU-11A`, `HU-11B`, `HU-11C` | La historia mezclaba tres necesidades (confirmación automática, pantalla de espera y conciliación diaria). `HU-11A` y `HU-11B` entran en `v1.0`; `HU-11C` se movió a `BACKLOG_V1_1_FUTURO`. |
| **Reabiertas o con criterios nuevos** | `HU-05`, `HU-07`, `HU-08`, `HU-09`, `HU-10`, `HU-12`, `HU-13` | Estaban marcadas como cerradas (`[x]`) y pasan a `[~]`: se agregaron los criterios que la auditoría demostró que faltaban o que estaban marcados como cumplidos sin estarlo. |
| **Ampliadas (ya estaban pendientes)** | `HU-14`, `HU-15` | `HU-14` incorpora las plantillas exactas por sobrescribir y el conflicto de estilos (promovida a `v1.0` el 11/12/2026); `HU-15` suma las dos fallas verificadas (la mora no se dispara —origen en `BUG-09` de `Auditoria-Produccion.md`— y la reactivación no funciona). |
| **Avanzadas (`11/12/2026`)** | `HU-14` *(promovida a `v1.0`, P1)*, `HU-19`, `HU-13` | Tras ver la interfaz nativa de Odoo en `/my` durante una prueba real en Staging, el dueño decidió que el cliente nunca debe verla. `HU-14` sube de `v1.1` a `v1.0` (y con el ajuste de `HU-27` a Opción A `6 h`, el subtotal de `v1.0` quedó en 209 h tras el recorte del `19/12/2026`). Se entregó (`aei_website` `18.0.1.10.0`, `odoo_k8s_saas` `18.0.3.4.0`, `odoo_k8s_saas_subscription` `18.0.1.14.0`): portal `/my` con encabezado y pie AEI, páginas de error 400/403/404 y genérica con cromo AEI, `/terms` propio en español, pie sin enlace a `/shop`, correos, términos de suscripción y categoría sin «Odoo» ni «Banco Mercantil», plantilla «Instancia en Preparación» registrada (`HU-13`), migraciones para bases existentes y 9 pruebas nuevas. Pendiente: aprobación legal de `/terms`, colores AEI en correos, textos de `/shop` y rehacer las tarjetas del portal con clases `aei-*`. |
| **Redacción natural (`16/12/2026`)** | Las 28 historias `v1.0` (`HU-01` a `HU-27`) | Se reescribieron en lenguaje natural de negocio (títulos, historia, criterios de aceptación y escenarios Gherkin) todas las historias primordiales para el despliegue de la primera versión (`v1.0`), separando los detalles técnicos (archivos, endpoints, SQL, infraestructura y pruebas) en bloques plegables `Notas técnicas de implementación` sin perder alcance ni trazabilidad. |
| **Avanzadas (`15/12/2026`)** | `HU-09`, `HU-10` | Se cerraron todos los criterios técnicos que no dependen del banco (`payment_qr_ganadero` `18.0.1.2.0`, 63 pruebas en verde): caché del JWT por su `exp` real con renovación ante `401`/`500`, `gloss` saneado, validación de monto, fechas y `singleUse`, hora de Bolivia, imagen sin prefijo duplicado, `qrId` único, timeouts y sesión compartida; webhooks con bloqueo de fila, rechazo de transacciones canceladas, límite de intentos, JWT estricto, credenciales alfanuméricas al guardar y modo `test` rechazado. Siguen abiertos solo los pendientes externos del banco. |
| **Avanzadas (`16/12/2026`)** | `HU-02B` *(nueva)*, `HU-20`, `HU-11A`, `HU-11B`, `HU-12` | Banco simulado, verificación periódica de pagos, rutas QR protegidas y arranque seguro de ambientes (nombres desde la empresa, reservados, una prueba por empresa, estado real del portal), más la subhistoria `HU-02B` (anuncio editable de MCP con Claude en cada plan y comparativa de `/pricing`, `aei_website` `18.0.1.11.0`). Cada historia queda en `[~]` con lo pendiente anotado en su bloque técnico. |
| **Corregidas** | `HU-04`, `HU-06`, tabla `1.2` (Puntos 4 y 5) y encabezados de `HU-01` a `HU-10` | `HU-04` listaba filtros inexistentes (`Comercial`, `RRHH`; los reales son `Finanzas`, `Operación` y `Plataforma`); `HU-06` ahora refleja la pestaña **SaaS Plan**; se corrigieron las columnas de la tabla `1.2` y se alinearon las horas de los encabezados con la tabla. |
| **Cerradas (`10/12/2026`)** | `HU-05`, `HU-07` *(y código de `HU-08`)* | `HU-05` (`aei_website` `18.0.1.8.0`): `GET /checkout` de solo lectura, pedido aislado por sesión, `POST /checkout/prepare-qr` con CSRF, estado vacío sin planes, descuento anual y cupón con vencimiento desde `ir.config_parameter`, corrección `+15 días` en prueba y suite TDD. `HU-07` (`saas_security_hardening` `18.0.1.1.0`): corrección del cambio de contraseña con token (`not token`), `cr.savepoint()`, reCAPTCHA, headers anti-clickjacking, cookies `Secure/HttpOnly/SameSite` normalizadas con `inspect.signature`, botón submit oculto en token inválido y suite TDD completa (`22/22`). `HU-08` (`aei_website` `18.0.1.9.0`): cerrados los 6 criterios técnicos (`rubro`, `asunto` opcional, anti-CRLF, remitente corporativo, entrega SMTP honesta `503`, anti-spam en 3 capas y TDD); solo resta el criterio externo de clave SMTP en Staging. |
| **Sin cambios** | `HU-01`, `HU-02`, `HU-03` | Verificadas como completas (`v1.0`). |
| **Decisión del dueño (09–11/12/2026)** | `HU-21`, `HU-23`, `HU-26`, `HU-27` | `v1.0` es **Odoo 18** sobre `main` con lanzamiento objetivo el **08/01/2027**. El módulo `aei-l10n-bo@18.0` (`eab3b4b`) **se instala en `v1.0` pero queda inactivo** hasta trámites fiscales (`HU-21` `10 h`, `HU-26` `3 h`). Además, el 11/12/2026 el dueño definió **MCP en Opción A para `v1.0`** como **`HU-27` (`6 h`)**: `muk_mcp` + `muk_mcp_access` + `aei_mcp_roles` preinstalados en cada instancia K3s mono-BD (incluida la prueba de 15 días, 0 MB extra de RAM), dejando el pod `agent/` de Discuss (`AEI Assistant`), Odoo 19 y CloudNativePG fuera de `v1.0` (`HU-23`). |
| **Recalibración de horas (09–11/12/2026)** | Todas (`HU-01` a `HU-27`) | Por decisión del dueño, todas las estimaciones de esfuerzo técnico se recalibraron al **50%** por desarrollo asistido con IA (con `HU-12` = `10 h`, `HU-14` subida a `v1.0` y `HU-27` en Opción A = `6 h`; total `v1.0` = `209 h` tras el recorte del `19/12/2026`). Los tiempos de espera de terceros no se ven afectados por esta reducción. |
| **Nuevas (`v1.0` obligatorias)** | `HU-16`, `HU-17`, `HU-18`, `HU-19`, `HU-20`, `HU-21`, `HU-22`, `HU-23`, `HU-24`, `HU-25`, `HU-26`, `HU-27` | Seguridad y aislamiento, respaldos verificables, pruebas/CI y `db_maxconn`, marca blanca y `/terms` legal, banco simulado, paquete del tenant con módulos estándar y SIAT inactivo, certificación/pase oficial a Producción (`18.0`), línea de producto, entorno de producción real, operación del lanzamiento, promesa comercial SIAT e integración MCP de Claude en Opción A con restricción de roles por instancia en K3s. |

### Hoja de ruta oficial de ejecución para salir con `v1.0` (`18.0`)

| Etapa | Historias | Objetivo clave |
| :---: | :--- | :--- |
| **A** | `HU-23`, `HU-24` | **Prerrequisito de todo lo demás:** la línea ya está decidida (Odoo 18 sobre `main`, 09/12/2026); promover `main` a `18.0`, ordenar `feat/cloud-portability` y elegir e instalar el entorno de producción real. |
| **0** | `HU-21`, `HU-26` | Versionar los módulos que recibe cada cliente (incluido el módulo SIAT instalado pero inactivo) y ajustar la promesa de SIAT en el sitio, el SEO, los términos y los correos. |
| **1** | `HU-16`, `HU-07` *(cerrada)* | Cerrar bloqueantes críticos de seguridad (`portal/`, K8s, ACLs, retiro de `payment_qr_mercantil`) y reparar el cambio de contraseña. |
| **2** | `HU-17`, `HU-27`, `HU-18` | Corregir ruta `filestore` + `pipefail` + Restore Drill #1, configurar MCP Opción A (`muk_mcp` + `muk_mcp_access` + `aei_mcp_roles`) por instancia en K3s (`HU-27`), fijar `db_maxconn` y corregir `gc.py`. |
| **3** | `HU-20`, `HU-09`, `HU-10`, `HU-11A`, `HU-11B` | Levantar banco simulado, arreglar JWT de 5 min y `gloss`, desacoplar polling HTTP del lock DB, proteger rutas QR con `access_token` y endurecer webhooks. |
| **4** | `HU-05` *(cerrada)*, `HU-12`, `HU-13`, `HU-15` | Quitar escrituras en `GET /checkout`, subdominio desde nombre de empresa, 1 prueba gratis por cuenta, pantalla `step=done` real, y reparar mora/reactivación. |
| **5** | `HU-08` *(código listo)*, `HU-14`, `HU-19`, `HU-25` | SMTP productivo operativo, portal `/my` con marca AEI *(cromo ya entregado)*, `/terms` con aprobación legal, correos/plantillas con colores AEI, más alertas y runbook. |
| **6** | `HU-22` *(Staging)* | Actualizar `DEPLOY.md`, activar tests críticos en CI y aprobar las 8 pruebas de punta a punta en Staging (incluido MCP Claude en K3s). |
| **7** | `HU-22` *(Producción — objetivo 08/01/2027)* | Firmar Go/No-Go, promover `main` → `18.0`, ejecutar compra real de control y abrir beta controlada (3–5 clientes). |

