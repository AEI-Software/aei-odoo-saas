# Auditoría Completa del Proyecto y Backlog de Historias de Usuario (`HU-01` a `HU-31`)

- **Proyecto:** AEI Software — Plataforma Odoo 18 SaaS Multi-Tenant + Pasarela QR Banco Ganadero v1.17.4 + MCP Claude (K3s)
- **Fecha de actualización:** 11/12/2026 (con `HU-05` (`aei_website` `18.0.1.8.0`), `HU-07` (`saas_security_hardening` `18.0.1.1.0`), código de `HU-08` (`aei_website` `18.0.1.9.0`), portal `/my`, páginas de error, `/terms` y marca blanca de `HU-14` y `HU-20` (`aei_website` `18.0.1.10.0`), nueva `HU-31` de integración MCP Claude en Kubernetes K3s y calendario objetivo de lanzamiento 08/01/2027)
- **Leyenda de estado para tu Backlog:**
  - `[x]` = **Completado, implementado y verificado en código**
  - `[~]` = **Parcial: hay una base funcional, pero la auditoría encontró huecos verificados (se listan como criterios pendientes)**
  - `[ ]` = **Pendiente (sin iniciar, o a la espera de un dato externo como la respuesta del Banco Ganadero)**

---

## PARTE 1 — REVISIÓN TÉCNICA SEPARADA POR CAPAS Y MÓDULOS

### 1.1. Desarrollo Frontend (`addons/aei_website` — Separación de Vistas, Estilos, JS y Lógica)

El módulo `addons/aei_website` (`v18.0.1.7.0`) está estructurado separando estrictamente la presentación (QWeb/CSS/JS) de la lógica de negocio (modelos Python en subcarpetas):

| Capa / Submódulo | Archivos Principales | Qué hace exactamente | Estado |
| :--- | :--- | :--- | :---: |
| **Catálogo y Planes (`models/plans/` y `models/catalog/`)** | [product_template.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/plans/product_template.py), [plan_pricing.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/plans/plan_pricing.py), [website_catalog.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/catalog/website_catalog.py), [modules.json](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/catalog/modules.json) | Lee precios en `Bs`, usuarios, GB y horas de soporte desde `sale.subscription.template`; calcula en servidor el descuento anual (-20 %) y el ahorro en Bolivianos; sirve la matriz de módulos y reportes por plan. | `[x]` |
| **Portada Principal (`/`) (`views/home/`)** | [homepage.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/homepage.xml), [hero.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/hero.xml), [clients.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/clients.xml), [processes.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/processes.xml), [profiles.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/profiles.xml), [plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/plans.xml), [faq.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/faq.xml), [cta.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/home/cta.xml) | Reemplaza el cromo nativo de Odoo (`no_header`/`no_footer`), muestra el Hero interactivo, clientes, procesos, selector de perfiles empresariales, tarjetas de planes, modales de detalle y 8 preguntas frecuentes. | `[x]` |
| **Página Dedicada de Planes y Precios (`/pricing`) (`views/pricing/`)** | [pricing_page.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/pricing/pricing_page.xml), [pricing_comparison.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/pricing/pricing_comparison.xml) | Vista dedicada `/pricing` con las 3 tarjetas de planes, los 4 checks inferiores, notas legales, tabla comparativa interactiva de módulos (`#modulos`) con filtros por grupo (`Todos los módulos`, `Finanzas`, `Operación`, `Plataforma`) y sección de reportes (`#reportes`). | `[x]` |
| **Autenticación y Botón "Ojito" (`/account`, `/web/login`, `/web/signup`, `/web/reset_password`) (`views/account/`)** | [login_layout.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/account/login_layout.xml), [login_forms.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/account/login_forms.xml), [public_pages.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/controllers/public_pages.py) | Viste el motor real `auth_signup` de Odoo 18 con estética AEI, ordena los campos (`Tu nombre`, `Correo electrónico`, `Contraseña`, `Confirmar contraseña`) e incorpora el botón de visualización de contraseña ("ojito" `.fa-eye` / `.fa-eye-slash`). | `[x]` |
| **Contacto Institucional (`/contactus` y `/contactus-thank-you`) (`models/contact/`, `views/contact/`)** | [website_contact.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/contact/website_contact.py), [contact_rate_limit.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/contact/contact_rate_limit.py), [contactus.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/contact/contactus.xml) | Selector `rubro` obligatorio, `asunto` opcional con valor automático, rechazo de `\r\n`, escape HTML, remitente corporativo (`Reply-To` visitante), anti-spam en 3 capas (Cloudflare + Traefik + límite por IP/reCAPTCHA/honeypot) y entrega SMTP inmediata con aviso honesto HTTP `503` si falla (sin perder el correo en cola). **Pendiente externo:** contraseña vigente del buzón `info@aeisoftware.com` en Staging (`535`), cron de correo a 5 min y restaurar destinatario comercial. | `[~]` |
| **Wizard de Contratación en 3 Pasos (`/checkout`) (`controllers/checkout.py`, `models/checkout/`, `views/checkout/`)** | [checkout.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/controllers/checkout.py), [website_checkout.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout.py), [website_checkout_qr.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_qr.py), [website_checkout_order.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_order.py), [checkout_pricing_config.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/checkout_pricing_config.py), [checkout_page.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_page.xml), [checkout_steps.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_steps.xml), [checkout_payment.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_payment.xml), [checkout_done.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/checkout/checkout_done.xml) | Intercepta `/shop/cart` para llevar al cliente al flujo guiado de 3 pasos (**1. Tu cuenta**, **2. Tu empresa**, **3. Activación de prueba 15 días o Pago QR Banco Ganadero**) con resumen lateral en `Bs`, cupón y descuento anual configurables desde Ajustes → Sitio web (con vencimiento opcional), `GET /checkout` 100% de solo lectura, pedido borrador aislado por sesión, generación/reintento de QR vía `POST /checkout/prepare-qr` con `csrf_token` y estado vacío seguro sin planes publicados (`HU-05` cerrada el 10/12/2026). *(Pendientes de `HU-12`/`HU-13`: limitar pruebas gratuitas por cuenta y construir `step=done` desde el pedido real.)* | `[x]` |
| **Interactividad Cliente y Animaciones Bidireccionales (`static/src/js/landing.js`, `static/src/css/`)** | [landing.js](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/static/src/js/landing.js), `foundation/` y `refinements/` | Controla en cliente: conmutador Mensual/Anual, pestañas de Hero/Perfiles, filtros de tabla comparativa, modales `<dialog>`, botón "ojito" de contraseña y animaciones de entrada/salida al hacer scroll hacia abajo y hacia arriba (sin usar Bootstrap ni `innerHTML`). | `[x]` |
| **Estética AEI en el Portal de Clientes (`/my`)** | [portal_layout.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/portal/portal_layout.xml), [portal_aei.css](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/odoo_k8s_saas_subscription/static/src/css/portal_aei.css) | `/my` y sus sub-rutas ya usan el encabezado y pie de AEI (con enlace Cerrar sesión) en lugar de la barra nativa, sin Google Fonts y sin la palabra Odoo (11/12/2026). **Falta:** rehacer las tarjetas del portal con clases `aei-*` y mover `portal_aei.css` a `aei_website` (`HU-14`). | `[~]` |
| **Marca blanca y SEO (`views/white_label.xml`, `models/pages/page_seo.py`, `models/pages/website_social_accounts.py`)** | [white_label.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/views/white_label.xml), [page_seo.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/pages/page_seo.py), [website_social_accounts.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/pages/website_social_accounts.py) | Título, descripción y palabras clave de `/`, `/pricing` y `/contactus` versionados en código y sin la palabra Odoo (respetando ediciones de marketing), etiqueta `generator` neutra, badge «Powered by Odoo» oculto y cuentas sociales de Odoo eliminadas. Verificado en Staging el 07/12/2026. **Falta:** la aprobación legal del texto de `/terms` (ya es propio, en español y con el cromo AEI desde el 11/12/2026), los colores AEI de los correos y los textos de `/shop`. Las páginas de error 400, 403 y 404 también usan ya el cromo AEI. | `[~]` |

---

### 1.2. Integración con Banco Ganadero QR Empresarial v1.17.4 (`addons/payment_qr_ganadero`)

| Punto de la Especificación v1.17.4 | Archivos en `addons/payment_qr_ganadero` | Lo que ya está programado | Qué falta | Estado |
| :--- | :--- | :--- | :--- | :---: |
| **Punto 2 — Autenticación Saliente (`/qrcode/access`)** | [token_auth.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/token_auth.py), [provider_fields.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/provider_fields.py) | Envía cabecera `X-Api-Key` (el gateway rechaza la variante `XApi--Key` impresa en el PDF del banco) y cuerpo JSON `{"userName", "password"}`, valida `COD000` y guarda el token JWT en caché por 55 minutos (con margen de 5). | **El token real del banco vence a los 5 minutos:** leer el `exp` del JWT y renovarlo con margen de 30 s; reintentar una vez ante `401`/`500`. Cargar credenciales reales del banco cuando respondan la solicitud del 04/11/2026. | `[~]` |
| **Punto 3 — Generación de Orden QR (`/qrcode/collections`)** | [qr_requests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/qr_requests.py), [payment_transaction.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/payment_transaction.py) | Valida moneda (`BOB`/`USD`) y tope de **69.000,00 Bs**, formatea `expirationDate` como `ddmmyyyy`, envía `accountReference`, `amount`, `gloss`, `singleUse` y almacena `qrId` + `qrImage` (o genera SVG demo si `state == 'test'`). | Sanear `gloss` a `[A-Za-z0-9 ]` (un guion provoca `HTTP 500` en el banco), validar monto mayor a cero, usar la hora de Bolivia en `expirationDate` y certificar con el sandbox del banco cuando entreguen `accountReference` y `apiKey`. | `[~]` |
| **Punto 4 — Lista de Órdenes Diarias (`/qrcode/transactions`)** | [qr_requests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/qr_requests.py) | Consulta por `startDate` y `endDate` (`ddmmyyyy`) el arreglo `orders`. | **El método existe, pero nadie lo invoca:** no hay pantalla, cron ni pruebas, y no valida el formato de fechas. Ver `HU-11C`. | `[~]` |
| **Punto 5 — Consulta de Estado (`/qrcode/status`) y Cron** | [qr_requests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/qr_requests.py), [transaction_cron.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/transaction_cron.py), [status_polling.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/status_polling.py) | Consulta `orderState` (`1` Registrado, `2` Pagado, `3` Anulado) tanto por endpoint `/payment/qr_ganadero/status` como por tarea programada (`ir.cron` cada 2 minutos, últimas 24 h). El Paso 3 de `/checkout` consulta el estado cada 3 s y abre `step=done` al confirmarse el pago (20/11/2026). | Ejecutar el post-proceso (orden, factura, suscripción) al confirmar por consulta, aislar errores por transacción en el cron, registrar `orderState` inesperados, no retener el bloqueo de fila de la base durante la llamada HTTP al banco, tests de `orderState` 1, 3 y 5. Ver `HU-11A` y `HU-11B`. | `[~]` |
| **Punto 6 — Login Entrante del Banco (`/payment/qr_ganadero/login`)** | [bank_webhook.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/bank_webhook.py), [inbound_jwt.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/inbound_jwt.py) | Valida `userName` y `password` en tiempo constante (`hmac.compare_digest`), exige formato alfanumérico y emite un JWT firmado con `HS256` (validez 1 h). Devuelve `COD000`, `COD001` o `COD002`. | Entregar al banco el usuario/clave alfanuméricos una vez que confirmen las rutas de la Solicitud Técnica. **Falta:** límite de intentos y registro de intentos fallidos, y validar el formato de las credenciales al guardarlas. | `[~]` |
| **Punto 7 — Webhook Entrante de Pago (`/payment/qr_ganadero/payments`)** | [bank_webhook.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/controllers/bank_webhook.py), [payment_transaction.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/transaction/payment_transaction.py) | Verifica `Authorization: Bearer <jwt>`, valida `qrId`, `transactionId` y `payDate`, garantiza idempotencia (no duplica pagos si el banco reintenta) y dispara facturación + suscripción + K8s. | Recibir notificación real desde el servidor del Banco Ganadero. **Falta:** ignorar notificaciones sobre transacciones canceladas o en error, bloquear la fila para evitar carreras entre entregas duplicadas, validar `iat` y tipos del JWT, y pruebas de JWT manipulados. | `[~]` |
| **Punto 8 — Reglas de Formato y Seguridad** | [provider_fields.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/payment_qr_ganadero/models/provider/provider_fields.py), [website_checkout_order.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/models/checkout/website_checkout_order.py) | Restricción `@api.constrains` alfanumérica sobre credenciales entrantes y bloqueo de simulación manual cuando el proveedor está en `enabled`. | Confirmar con el banco la Consulta 1 (prefijo `/payment/qr_ganadero/`). **Nota de auditoría:** la restricción `@api.constrains` actual solo exige que las credenciales **salientes** existan cuando el proveedor está habilitado; el formato alfanumérico de las credenciales **entrantes** se valida únicamente al autenticar, no al guardarlas. | `[~]` |

---

### 1.3. Automatización Post-Pago y Aprovisionamiento Kubernetes (`odoo_k8s_saas_subscription`, `odoo_k8s_saas`, `portal/`)

| Componente | Archivos | Qué hace | Estado |
| :--- | :--- | :--- | :---: |
| **Facturación y Suscripción Automática** | `odoo_k8s_saas_subscription/models/sale_subscription.py`, `odoo_k8s_saas/models/saas_sale.py` | Con `sale.automatic_invoice=True`, al confirmarse la transacción QR emite la factura en estado `Pagado`, pasa la suscripción a `En progreso` y crea el registro `saas.instance`. **Falta:** el subdominio hoy se deriva del nombre de la persona y no de la empresa, existen dos rutas de aprovisionamiento que pueden provisionar dos veces, y la reactivación al pagar una renovación no funciona (ver HU-12 y HU-15). | `[~]` |
| **Orquestador FastAPI y Manifiestos K8s** | [instances.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/routers/instances.py), [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py) | Crea rol y base de datos en PostgreSQL y despliega en K3s el namespace `odoo-<tenant>`, `Secret` (con `APP_ADMIN_PASSWORD` de 16 caracteres), `ResourceQuota`, `NetworkPolicy` (puertos `5000`/`5432` y `53`), `PVC`, `Deployment` e `Ingress` (`.aeisoftware.com` y `.localhost`). **Falta (seguridad y confiabilidad):** lista de nombres reservados (`admin`, `stg`), validación de `install_modules`, `custom_image` y `addons_repos`, `NetworkPolicy` más estricta, estado `ready` real y reversión ante fallos parciales. Ver HU-12 y HU-17. | `[~]` |
| **Servidor SMTP en Producción** | Configuraciones de Odoo (`ir.mail_server`) | Las plantillas `mail_template_instance_provisioned` (registrada en `__manifest__.py` en `18.0.3.4.0`) y `email_template_saas_credentials` están listas y se disparan automáticamente, pero falta configurar las credenciales SMTP reales en el servidor para que el correo llegue a la bandeja externa del cliente (el 04/12/2026 el servidor `info-aei` de Staging rechazó el envío con `535 Incorrect authentication data`). | `[ ]` |
| **Paquete del Tenant (Módulos por Plan)** | [saas_plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/saas_plans.xml), [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py) | **Hueco crítico:** en código, `Starter`, `Pro` y `Advanced` tienen vacíos `install_modules`, `addons_repos_json` y `custom_image`. Salvo carga manual en la base de datos, cada cliente nuevo se inicializa solo con `--init=base` sobre `odoo:18.0` (sin Ventas, Contabilidad ni los módulos de su plan). `v1.0` instala `aei-l10n-bo` pero con la emisión SIAT inactiva, por decisión del dueño del 09/12/2026, porque requiere trámites fiscales de AEI y de cada cliente. Ver `HU-24`, `HU-29` y `HU-30`. | `[ ]` |
| **Documentación de Despliegue (`DEPLOY.md`)** | [DEPLOY.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/DEPLOY.md), [Branch-Strategy-and-Promotion.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Branch-Strategy-and-Promotion.md) | `DEPLOY.md` está desactualizado: todavía lista `portal:latest` y comandos `odoo -u payment_qr_mercantil,...` **omitiendo `payment_qr_ganadero`**. Ver `HU-25`. | `[~]` |
| **Entorno de Producción y ramas de código** | `docs/wiki/Environment-Status.md` *(rama `feat/cloud-portability`)*, [Branch-Strategy-and-Promotion.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Branch-Strategy-and-Promotion.md), [Production-Cloud-Environment.md](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/docs/wiki/Production-Cloud-Environment.md) | **Hueco crítico:** la documentación de `main` describe un entorno de producción en `10.40.2.x` que, según la de la rama `feat/cloud-portability`, fue desmantelado el 28/07/2026 («no hay entorno productivo activo»). `www.aeisoftware.com` se sirve hoy desde el laboratorio `cruzoil`. Además `main` y `18.0` divergieron (12 y 6 commits propios) y `feat/cloud-portability` tiene 42 commits que `main` no tiene. Ver `HU-26` y `HU-27`. | `[ ]` |
| **Servidor MCP de Claude con Restricción de Roles por Tenant en K3s (Opción A)** | `external_addons/muk_mcp` (`18.0.3.2.11`), `muk_mcp_access`, `aei_mcp_roles` *(por crear)*, [manifests.py](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/portal/k8s_utils/manifests.py), [saas_plans.xml](file:///home/ronald/proyectos/odoo-lab/aeiSoftware/aei-odoo-saas/addons/aei_website/data/saas_plans.xml) | Por decisión del dueño (11/12/2026), `v1.0` adopta la **Opción A (`HU-31`, 6 h)**: cada instancia nueva (incluida prueba de 15 días) nace mono-BD (`dbfilter = ^<db>$`, sin requerir `dbfilter_from_header`) con `muk_mcp` + `muk_mcp_access` + `aei_mcp_roles` (roles opt-in, default `Read Only`, whitelist de modelos y guardrail ORM para `admin`), con **0 MB extra de RAM por cliente** y rate-limit en Traefik sobre `/mcp`. El pod `agent/` dedicado en Discuss (`AEI Assistant` de `feat/cloud-portability`) queda para `v1.1`. | `[ ]` |

---

## PARTE 2 — BACKLOG COMPLETO DE HISTORIAS DE USUARIO (`HU-01` A `HU-31`)

> **Cómo leer esta tabla.** El estado refleja lo que se verificó leyendo el código (auditorías del 08–09/12/2026), no lo que se declaró en revisiones anteriores. Las historias con `[~]` ya tienen una base funcional, pero la auditoría encontró huecos que se listan como criterios pendientes dentro de cada historia. Las horas reflejan el **esfuerzo técnico estimado con apoyo de IA** (recalibradas al 50% el 09/12/2026); los tiempos de espera de terceros (banco, trámites fiscales, proveedor de infraestructura y aprobación legal) corren aparte.
>
> **Prioridad:** `P0` = bloquea el pase a producción (`18.0`) · `P1` = necesaria para operar con clientes reales · `P2` = mejora de experiencia o rendimiento · `Post` = siguiente sprint, después de producción.
>
> **Versión:** `v1.0` = obligatoria para salir oficialmente a producción (1ra versión) · `v1.0*` = entra su alcance mínimo obligatorio en `v1.0` y el resto se completa en `v1.1` · `v1.1` = mejora post-lanzamiento (no bloquea `v1.0`).

| Código | Historia de Usuario | Horas Estimadas | Prioridad | Versión | Estado |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **HU-01** | Presentación comercial e identidad visual en la página de inicio (`/`) | **8 h** | — | `v1.0` | `[x]` |
| **HU-02** | Comparación transparente de planes de suscripción y capacidades incluidas | **4 h** | — | `v1.0` | `[x]` |
| **HU-03** | Selector de pago Mensual vs. Anual con cálculo automático de descuento (-20%) | **3 h** | — | `v1.0` | `[x]` |
| **HU-04** | Consulta detallada de módulos, procesos operativos y matriz comparativa (`/pricing`) | **7 h** | — | `v1.0` | `[x]` |
| **HU-05** | Selección de plan y asistente de contratación en 3 pasos (`/checkout`) | **13 h** | — | `v1.0` | `[x]` |
| **HU-06** | Administración centralizada del catálogo de planes y precios desde el panel interno | **4 h** | — | `v1.0` | `[x]` |
| **HU-07** | Registro, inicio de sesión y recuperación de clave con botón de visualización de contraseña ("Ojito") | **7 h** | — | `v1.0` | `[x]` |
| **HU-08** | Formulario de contacto comercial y solicitud de asesoría (`/contactus`) | **5 h** | P1 | `v1.0` | `[~]` |
| **HU-09** | Generación de orden de cobro QR Empresarial con Banco Ganadero (Puntos 2 y 3 v1.17.4) | **10 h** | P0 | `v1.0` | `[~]` |
| **HU-10** | Recepción de confirmación de pago del Banco Ganadero vía Webhook JWT (Puntos 6, 7 y 8 v1.17.4) | **11 h** | P0 | `v1.0` | `[~]` |
| **HU-11A** | Confirmación automática del pago por consulta de estado (Punto 5 v1.17.4) *(antes parte de HU-11)* | **6 h** | P0 | `v1.0` | `[~]` |
| **HU-11B** | Pantalla de espera de pago con avance automático en `/checkout` *(antes parte de HU-11)* | **3 h** | P1 | `v1.0` | `[~]` |
| **HU-11C** | Conciliación diaria de cobros con el Banco Ganadero (Punto 4 v1.17.4) *(antes parte de HU-11)* | **7 h** | P1 | `v1.1` | `[~]` |
| **HU-12** | Facturación automática, activación de suscripción y aprovisionamiento de instancia Odoo 18 en Kubernetes | **10 h** | P0 | `v1.0` | `[~]` |
| **HU-13** | Pantalla de confirmación con resumen de acceso y entrega de credenciales al cliente | **7 h** | P1 | `v1.0` | `[~]` |
| **HU-14** | Diseño de marca AEI Software en el Portal de Clientes (`/my`) | **8 h** | P1 | `v1.0` | `[~]` |
| **HU-15** | Ciclo de vida de suscripciones (renovación, suspensión por mora y reactivación en K8s) | **14 h** | P0 | `v1.0` | `[~]` |
| **HU-16** | Catálogo de módulos editable y seleccionable por plan desde Odoo *(Siguiente Sprint)* | **8 h** | Post | `v1.1` | `[ ]` |
| **HU-17** | **NUEVA** — Endurecimiento de seguridad y aislamiento entre Staging y Producción | **20 h** | P0 | `v1.0` | `[ ]` |
| **HU-18** | **NUEVA** — Respaldos verificables y simulacro de restauración | **10 h** | P0 | `v1.0` | `[ ]` |
| **HU-19** | **NUEVA** — Pruebas automatizadas, integración continua y estabilidad de la base de datos | **14 h** | P1 | `v1.0*` | `[ ]` |
| **HU-20** | **NUEVA** — Marca blanca total (sin menciones a Odoo) y términos legales propios | **10 h** | P1 | `v1.0*` | `[~]` |
| **HU-21** | **NUEVA** — Banco Ganadero simulado para pruebas de extremo a extremo sin depender del banco | **7 h** | P1 | `v1.0` | `[ ]` |
| **HU-22** | **NUEVA** — Rendimiento del sitio público (fuentes, imágenes y consultas repetidas) | **5 h** | P2 | `v1.1` | `[ ]` |
| **HU-23** | **NUEVA** — Deuda técnica: modularización de los módulos heredados y corrección de dependencias entre capas | **20 h** | Post | `v1.1` | `[ ]` |
| **HU-24** | **NUEVA** — Paquete real del ambiente del cliente (Odoo 18): módulos estándar por plan y módulo SIAT instalado pero inactivo | **10 h** | P0 | `v1.0` | `[ ]` |
| **HU-25** | **NUEVA** — Certificación integral en Staging, actualización de `DEPLOY.md` y pase oficial a Producción (`v1.0` / `18.0`) | **6 h** | P0 | `v1.0` | `[ ]` |
| **HU-26** | **NUEVA** — Línea de producto y rama de lanzamiento de `v1.0`: Odoo 18 sobre `main` | **6 h** | P0 | `v1.0` | `[~]` |
| **HU-27** | **NUEVA** — Entorno de producción real: elegir proveedor, instalar y dimensionar el clúster | **20 h** | P0 | `v1.0` | `[ ]` |
| **HU-28** | **NUEVA** — Operación y soporte del lanzamiento: alertas, prueba tras cada alta, página de estado, runbook y condiciones de servicio | **12 h** | P1 | `v1.0*` | `[ ]` |
| **HU-29** | **NUEVA** — Habilitación fiscal SIAT: trámites de AEI y del cliente, servicio SBA y activación de la emisión *(después de `v1.0`)* | **12 h** | Post | `v1.1` | `[ ]` |
| **HU-30** | **NUEVA** — Promesa comercial de `v1.0`: SIAT instalado pero sujeto a la habilitación fiscal (sitio, SEO, términos y correos) | **4 h** | P0 | `v1.0` | `[ ]` |
| **HU-31** | **NUEVA** — Integración MCP de Claude con restricción de roles (`muk_mcp` + `muk_mcp_access` + `aei_mcp_roles`) en cada instancia K3s (Opción A) | **6 h** | P1 | `v1.0` | `[ ]` |
| **SUBTOTAL `v1.0`** | **28 historias para la 1ra versión oficial (46 h cerradas · 90 h parciales · 109 h sin iniciar)** | **245 h** | — | `v1.0` | — |
| **SUBTOTAL `v1.1`** | **5 historias post-producción (0 h cerradas · 7 h parciales · 45 h sin iniciar)** | **52 h** | — | `v1.1` | — |
| **TOTAL** | **33 historias (HU-11 dividida en 3 y 15 historias nuevas) — 46 h cerradas · 97 h parciales · 154 h sin iniciar** | **297 h** | — | — | — |

---

### HU-01: Presentación comercial e identidad visual en la página de inicio (`/`) — (8 horas)

**Como** Cliente que ingresa por primera vez al sitio web de AEI Software,  
**Quiero** ver una página de inicio clara, moderna y confiable que me muestre la propuesta de valor del sistema, las empresas bolivianas que ya confían en la plataforma, un recorrido por rubros de negocio, animaciones fluidas al desplazarme y las respuestas a las preguntas más frecuentes,  
**Para** entender rápidamente cómo el sistema se adapta a mi empresa y tomar confianza antes de contratar.

**Criterios de Aceptación:**
- [x] La página de inicio presenta un encabezado propio de la marca (ocultando la barra superior nativa de Odoo) con acceso rápido a Inicio, Planes y precios, Módulos, Nosotros, Contáctanos, Iniciar sesión y botón destacado «Pruébalo gratis ↗».
- [x] La portada principal comunica de forma directa el beneficio del sistema ERP en la nube con facturación SIAT e incluye una vista previa interactiva con 3 pestañas (Ventas y facturación, Flujo de caja e Inventario y compras).
- [x] Se muestra la franja de respaldo comercial con las empresas clientes que ya operan con la plataforma.
- [x] El visitante puede cambiar entre los distintos perfiles de empresa (Comercializadora, Importadora, Servicios e Industrial) para ver cómo se adapta el sistema a su rubro.
- [x] La página incluye una sección desplegable con las 8 preguntas frecuentes comerciales y operativas más comunes, un pie de página institucional completo y animaciones bidireccionales suaves al subir y bajar por la página.

**Escenario Gherkin:**
```gherkin
Escenario: Visitante recorre la página de inicio y consulta cómo aplica el sistema a su rubro
  Dado que el Cliente ingresa a la página principal de AEI Software ("/")
  Cuando recorre la portada y llega a la sección de perfiles empresariales
  Y selecciona el rubro "Importadora y distribuidora"
  Entonces la pantalla actualiza la recomendación mostrando el enfoque operativo para importaciones y distribución
  Y al desplazarse hacia el final puede abrir cualquiera de las 8 preguntas frecuentes para despejar sus dudas comerciales
```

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
  Dado que el Cliente se ubica en la sección de Planes de la página principal o en "/pricing"
  Cuando revisa las tarjetas de suscripción disponibles
  Entonces visualiza el plan "Starter" a Bs 349 al mes con 3 usuarios, 10 GB de espacio y 2 horas de soporte
  Y visualiza el plan "Pro" destacado como "Más elegido" a Bs 649 al mes con 10 usuarios, 25 GB de espacio y 5 horas de soporte
  Y visualiza el plan "Advanced" a Bs 1.290 al mes con 50 usuarios, 50 GB de espacio y 10 horas de soporte mensual
```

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

---

### HU-04: Consulta detallada de módulos, procesos operativos y matriz comparativa (`/pricing`) — (7 horas)

**Como** Cliente que necesita confirmar si el sistema cubre las áreas operativas de mi negocio,  
**Quiero** abrir una ventana de detalle desde cada módulo o plan, y además contar con una página dedicada de Planes y Precios (`/pricing`) con una tabla comparativa filtrable por área empresarial,  
**Para** saber exactamente qué procesos y reportes vienen incluidos en Starter, Pro y Advanced antes de contratar.

**Criterios de Aceptación:**
- [x] En la sección de módulos de inicio, cada área operativa cuenta con un botón «Explorar procesos» que abre una ventana emergente con todos los flujos que resuelve ese módulo y desde qué plan está disponible.
- [x] En cada tarjeta de plan, el botón «Ver módulos y procesos» abre una ventana emergente con el resumen completo del plan, sus capacidades técnicas y el listado exacto de módulos y procesos que incluye.
- [x] La página dedicada `/pricing` presenta las 3 tarjetas de planes, los 4 distintivos de garantía («Instancia privada», «Facturación SIAT*», «Roles y contador», «Respaldos y exportación») y las notas aclaratorias legales.
- [x] En `/pricing#modulos` se muestra la matriz comparativa completa con filtros interactivos por grupo (`Todos los módulos`, `Finanzas`, `Operación`, `Plataforma`) y en `/pricing#reportes` el desglose de los 7 reportes base de Starter y los 15 reportes de Pro y Advanced.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente filtra la matriz comparativa de módulos en la página de precios
  Dado que el Cliente ingresa a la página dedicada "/pricing"
  Cuando se desplaza hasta la tabla comparativa "#modulos" y selecciona el filtro "Operación"
  Entonces la tabla muestra únicamente los módulos del grupo Operación indicando con íconos qué plan incluye cada uno
  Y al bajar a la sección "#reportes" visualiza los 7 reportes financieros de Starter y los 8 reportes adicionales de Pro y Advanced
```

---

### HU-05: Selección de plan y asistente de contratación en 3 pasos (`/checkout`) — (13 horas)

**Como** Cliente que ya eligió el plan adecuado para su empresa,  
**Quiero** presionar el botón de contratación («Elegir Starter / Pro / Advanced» o «Probar 15 días gratis») y ser llevado a un asistente guiado de 3 pasos con diseño AEI Software («1. Tu cuenta», «2. Tu empresa», «3. Activación / Pago QR») sin pasar por el carrito genérico de Odoo,  
**Para** completar mi registro, cargar los datos de mi negocio y activar mi suscripción o prueba gratuita en una sola experiencia clara y en Bolivianos.

**Criterios de Aceptación:**
- [x] Cada tarjeta de plan presenta dos botones de acción claros: «Probar 15 días gratis ↗» y «Elegir `<Nombre del Plan>`».
- [x] Al presionar cualquiera de los botones (o al intentar abrir `/shop/cart`), el sistema redirige automáticamente al asistente `/checkout?plan=<plan>&cycle=<ciclo>&mode=<modo>` ocultando la barra superior nativa de Odoo (`YourLogo`).
- [x] El panel derecho «TU SELECCIÓN» muestra en todo momento el plan elegido, permite alternar en vivo entre Mensual y Anual (-20%) o entre Prueba gratuita y Comprar ahora, calcula el total en Bolivianos (`Bs`) y permite aplicar el cupón de descuento `AEI10` (10 % adicional).
- [x] El Paso 1 («01 / TU CUENTA») permite crear una cuenta nueva o iniciar sesión; el Paso 2 («02 / TU EMPRESA») registra el tipo de cuenta, rubro, nombre de la empresa, NIT, teléfono y ciudad directamente en la ficha del cliente (`res.partner`); y el Paso 3 («03 / PAGO POR QR» o «03 / TU PRUEBA GRATUITA») presenta el código QR del Banco Ganadero o la activación directa de los 15 días sin tarjeta.
- [x] La creación del pedido y de la transacción QR no ocurre en una petición `GET`: `GET /checkout` es de solo lectura, el pedido del checkout queda aislado en sesión sin tocar otros borradores del cliente y la creación/reintento del QR corre en `POST /checkout/company` y `POST /checkout/prepare-qr` con `csrf_token` (`10/12/2026`).
- [x] El asistente no falla cuando no hay planes publicados: responde HTTP 200 con estado vacío claro (`.aei-checkout-empty`) y enlace a `/contactus` (`10/12/2026`).
- [x] El cupón (`aei_website.coupon_code`, `coupon_discount_percent`, `coupon_expires_at`) y el descuento anual (`annual_discount_percent`) se leen de parámetros del sistema editables en **Ajustes → Sitio web**, con fecha de vencimiento opcional evaluada en hora de Bolivia; si el cupón se deja vacío o en `0%`, la caja de cupón se oculta en `/checkout` (`10/12/2026`).
- [x] Pruebas automatizadas TDD (`test_checkout_flow.py`, `test_checkout_confirm_and_cart.py`, `test_checkout_pricing_settings.py`, `test_checkout_qr_payment.py`) cubriendo `GET` de solo lectura, `POST /checkout/company`, `/checkout/prepare-qr`, `/checkout/coupon`, `/checkout/confirm` (prueba con arreglo de fecha a +15 días y pago) y redirección desde `/shop/cart` (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente selecciona el plan Pro y avanza por los 3 pasos del asistente de contratación
  Dado que el Cliente revisó los planes en "/pricing" y decidió contratar el plan "Pro"
  Cuando presiona el botón "Elegir Pro"
  Entonces el sistema lo dirige a "/checkout?plan=pro&cycle=monthly&mode=paid" mostrando el título "Ya casi es tuyo." y el resumen lateral por Bs 649,00
  Y una vez que completa el Paso 1 (Cuenta) y el Paso 2 (Datos de su empresa), avanza al Paso 3 donde visualiza el código QR de pago listo para escanear
```

---

### HU-06: Administración centralizada del catálogo de planes y precios desde el panel interno — (4 horas)

**Como** Administrador comercial de AEI Software,  
**Quiero** gestionar los nombres, precios, recursos incluidos (usuarios, almacenamiento y horas de soporte) y la visibilidad pública de cada plan directamente desde el panel administrativo de Odoo, sin depender de cambios manuales en el diseño de la página,  
**Para** actualizar tarifas o pausar planes de forma inmediata y sin riesgo de mostrar información contradictoria a los clientes.

**Criterios de Aceptación:**
- [x] Si el Administrador modifica el precio de venta de un plan en el panel administrativo, la página pública (`/`, `/pricing` y `/checkout`) actualiza automáticamente el precio mensual, el precio anual con descuento y el monto de ahorro anual.
- [x] Si el Administrador modifica la cantidad de usuarios, los gigabytes de almacenamiento o las horas de soporte en la plantilla del plan (`sale.subscription.template`), el nuevo valor se refleja automáticamente en las tarjetas, en `/checkout` y en las ventanas de detalle.
- [x] Si el Administrador desactiva la publicación de un plan en el sitio web (`is_published = False`), esa tarjeta deja de mostrarse al público de inmediato sin afectar la visualización de los demás planes.
- [x] Al actualizar el sistema en un entorno existente, los precios y nombres oficiales (Starter, Pro y Advanced) se actualizan automáticamente sin perder la configuración previa.
- [x] Desde la pestaña **SaaS Plan** de **Ventas → Productos** (`aei_website 18.0.1.6.0`) el Administrador edita textos comerciales, orden, estilo, capacidades y publica planes nuevos sin tocar código; la columna y el filtro «Landing plans» indican qué productos aparecen en el sitio.

**Escenario Gherkin:**
```gherkin
Escenario: Administrador actualiza el precio de un plan y oculta temporalmente otro
  Dado que los planes "Starter", "Pro" y "Advanced" se encuentran publicados en el sitio web
  Cuando el Administrador ingresa al panel de gestión y cambia el precio del plan "Pro" a Bs 700
  Y desmarca la opción de publicación web del plan "Advanced"
  Entonces un Cliente que visite "/" o "/pricing" verá únicamente los planes "Starter" y "Pro"
  Y el plan "Pro" mostrará automáticamente el nuevo precio de Bs 700 al mes y su nuevo cálculo anual con descuento
```

---

### HU-07: Registro, inicio de sesión y recuperación de clave con botón de visualización de contraseña ("Ojito") — (7 horas)

**Como** Cliente que crea su cuenta o inicia sesión en AEI Software,  
**Quiero** contar con formularios de acceso claros en `/account` (`/web/signup`, `/web/login`, `/web/reset_password`) y en el Paso 1 de `/checkout`, que incluyan un botón de "ojito" dentro del campo de contraseña,  
**Para** verificar visualmente lo que estoy escribiendo y evitar bloquear mi acceso por errores de tipeo.

**Criterios de Aceptación:**
- [x] La ruta `/account` redirige automáticamente a `/web/signup` (y `/account?mode=login` redirige a `/web/login`), manteniendo la estética dividida de AEI Software con lista de beneficios a la izquierda y formulario a la derecha.
- [x] En el formulario de registro (`/web/signup` y Paso 1 de `/checkout`), los campos se presentan en orden natural: «Tu nombre», «Correo electrónico», «Contraseña» y «Confirmar contraseña».
- [x] Todos los campos de contraseña incluyen a la derecha el botón interactivo del "ojito" (`.aei-password-toggle` con ícono `.fa-eye`).
- [x] Al presionar el botón del "ojito", el campo alterna entre texto oculto (`type="password"`) y texto visible (`type="text"`), cambiando el ícono a `.fa-eye-slash` y actualizando la etiqueta de accesibilidad (`Mostrar contraseña` / `Ocultar contraseña`).
- [x] Todos los envíos de autenticación validan el token de seguridad `csrf_token` y almacenan la clave cifrada en el motor nativo de Odoo 18.
- [x] **Corrección urgente:** al guardar la nueva contraseña desde el enlace del correo de recuperación, `saas_security_hardening` solo intercepta `POST` sin `token` ni `error` previo, permitiendo que el envío con `token` delegue a `super()` (`do_signup()`) y cambie la clave correctamente (`10/12/2026`).
- [x] La recuperación responde siempre con el mismo mensaje sin revelar si el correo existe ni hacer eco de `login`, ejecuta `reset_password()` dentro de `cr.savepoint()`, conserva `reset_password_enabled` y `_verify_request_recaptcha_token('password_reset')`, omite datos sensibles en logs y mantiene los encabezados `X-Frame-Options: SAMEORIGIN` y `CSP frame-ancestors 'self'` (`10/12/2026`).
- [x] Las cookies `session_id` y `frontend_lang` siempre se emiten con `Secure`, `HttpOnly` y `SameSite` distinto de `None` (`Lax` o `Strict`) en `FutureResponse` y `Response`, incluso con `samesite=None`/`"None"` o argumentos posicionales (`10/12/2026`).
- [x] Pruebas automatizadas TDD en `addons/saas_security_hardening/tests/` (`test_password_reset.py` y `test_cookie_hardening.py`) cubriendo solicitar enlace → abrir enlace con token → fijar nueva contraseña → iniciar sesión con ella, anti-enumeración, `savepoint`, reCAPTCHA, token inválido y flags de cookies (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Cliente verifica su contraseña usando el botón del ojito antes de registrarse
  Dado que el Cliente se encuentra creando su cuenta en "/web/signup" o en el Paso 1 de "/checkout"
  Cuando escribe su clave en el campo "Contraseña" y presiona el ícono del ojito situado a la derecha del campo
  Entonces el campo muestra los caracteres reales de la contraseña y el ícono cambia al ojo tachado
  Y cuando vuelve a presionar el ícono, la contraseña vuelve a ocultarse con puntos de seguridad
```

---

### HU-08: Formulario de contacto comercial y solicitud de asesoría (`/contactus`) — (5 horas)

**Como** Visitante o empresa que desea recibir asesoría antes de contratar un plan,  
**Quiero** completar el formulario de contacto en `/contactus` indicando mi nombre, empresa, correo, teléfono, rubro y mensaje,  
**Para** que el equipo comercial de AEI Software reciba mi consulta por correo y se comunique conmigo.

**Criterios de Aceptación:**
- [x] La página `/contactus` presenta los canales directos de atención (WhatsApp, correo electrónico, horario y ubicación en Santa Cruz de la Sierra) junto al formulario de consulta con estética AEI Software.
- [x] El servidor valida que el nombre, el correo electrónico (con formato válido) y el mensaje estén presentes antes de aceptar el envío, protegiendo la petición con `csrf_token`.
- [x] Al enviarse un formulario válido, el sistema registra el correo saliente en `mail.mail` dirigido a la casilla comercial de AEI Software y redirige al visitante a la pantalla de confirmación `/contactus-thank-you`.
- [x] El formulario incluye el campo `rubro` (selector con lista cerrada de 6 rubros en `/contactus`) y lo envía validado en el correo al equipo comercial (`10/12/2026`).
- [x] Regla del campo `asunto` definida y documentada (`docs/specs/hu08-contact-form.md`): es opcional y, si el visitante lo deja vacío, el servidor genera automáticamente `Consulta comercial — <Rubro>` (`10/12/2026`).
- [x] Protección contra spam en 3 capas: `/contactus/submit` agregado al rate-limit de Cloudflare (`infra/apply-cf-security-rules.sh`), middleware `contact-ratelimit` en Traefik (`k8s/03-traefik-middleware.yaml`), más verificación `_verify_request_recaptcha_token('contactus')`, límite deslizante por IP (`contact_rate_limit.py`, HTTP `429`) y campo trampa (`10/12/2026`).
- [x] El asunto y campos de una línea rechazan saltos de línea (`\r`/`\n`); el remitente (`email_from`) es siempre corporativo (nunca el correo del visitante), y el correo del visitante va únicamente en `Reply-To` (`10/12/2026`).
- [x] `mail.mail` se guarda con `auto_delete=False`; cuando existe un servidor SMTP activo intenta entrega inmediata y, si falla (`state='exception'`), registra alerta `ERROR` en logs, conserva el correo fallido en cola y responde HTTP `503` honesto sin redirigir a `/contactus-thank-you` (`10/12/2026`).
- [ ] **Pendiente externo:** obtener la contraseña vigente del buzón `info@aeisoftware.com` y corregir el servidor `info-aei` en Staging (hoy responde `535 Incorrect authentication data`); bajar la frecuencia del cron `Mail: Email Queue Manager` de 1 hora a 5 minutos; restaurar el destinatario comercial (`aei_website.contact_recipient`) a `ebendek@ribentek.com` y ejecutar `infra/apply-cf-security-rules.sh`.
- [x] Pruebas automatizadas TDD en `tests/test_contact_hardening.py` cubriendo `rubro`, asunto opcional, campo trampa, longitudes máximas, rechazo `\r\n`, escape HTML, remitente corporativo, reCAPTCHA, límite por IP (`429`) y fallo SMTP (`503`) (`10/12/2026`).

**Escenario Gherkin:**
```gherkin
Escenario: Visitante envía una consulta comercial desde la página de contacto
  Dado que el Visitante ingresa a "/contactus"
  Cuando completa su nombre, correo "gerencia@empresa.bo", selecciona el rubro "Comercial" y escribe su consulta
  Y presiona el botón de envío
  Entonces el sistema registra el mensaje de contacto y muestra la pantalla "/contactus-thank-you" confirmando la recepción
```

---

### HU-09: Generación de orden de cobro QR Empresarial con Banco Ganadero (Puntos 2 y 3 v1.17.4) — (10 horas)

**Como** Cliente que llega al Paso 3 de pago en `/checkout`,  
**Quiero** que el sistema genere automáticamente un código QR por el importe exacto de mi suscripción en Bolivianos (`Bs`),  
**Para** escanearlo desde GanaMóvil o cualquier aplicación bancaria habilitada con QR Simple y pagar sin cargar datos de tarjeta.

**Criterios de Aceptación:**
- [x] El módulo `payment_qr_ganadero` implementa la autenticación saliente hacia `/ws-servicio-codigo-qr-empresas/service/v1/qrcode/access` (Punto 2) enviando la cabecera `X-Api-Key` (el gateway del banco rechaza la variante `XApi--Key` impresa en el PDF).
- [x] Implementa la generación de orden de cobro hacia `/ws-servicio-codigo-qr-empresas/service/v1/qrcode/collections` (Punto 3) enviando `accountReference`, `amount`, `currency` (`BOB` o `USD`), `gloss`, `expirationDate` en formato `ddmmyyyy`, `singleUse=1`, `userName` y `apiKey`.
- [x] El sistema valida automáticamente que ninguna orden en Bolivianos supere el tope máximo permitido por el banco de **Bs 69.000,00**.
- [x] El token JWT del banco se conserva en caché solo hasta poco antes de su vencimiento real (el del banco dura **5 minutos**; hoy se guarda 55) y ante un `401` se renueva y se reintenta una vez. Hoy, pasados unos 5 minutos, las consultas de estado fallan sin avisar. Se lee el `exp` real del JWT y se renueva 30 s antes; ante `401`/`500` se renueva el token y se reintenta una vez (`payment_qr_ganadero` `18.0.1.2.0`, `15/12/2026`).
- [x] El texto de `gloss` se limpia a letras, números y espacios (un guion provoca `HTTP 500` en `/qrcode/collections`) y se reintenta una vez ante `401` o `500` con un token nuevo. `sanitize_gloss` deja solo letras, números y espacios (`15/12/2026`).
- [x] Se rechaza un monto menor o igual a cero, se valida el formato de `expirationDate` y `singleUse`, y la fecha de vencimiento usa la hora de Bolivia (hoy usa la del contenedor, que va 4 horas adelantada). Validado antes de llamar al banco y con fecha de Bolivia (`America/La_Paz`) (`15/12/2026`).
- [x] La imagen del QR se guarda sin prefijo duplicado `data:image/png;base64,`; si el banco responde `COD000` sin `qrId` o sin imagen, la transacción pasa a error en vez de quedar pendiente con un QR vacío; el `qrId` es único. Índice único parcial sobre `qr_ganadero_qr_id` (`15/12/2026`).
- [x] Las llamadas al banco separan el tiempo de conexión del de lectura (por ejemplo 3 s y 8 s) y reutilizan la conexión. `bank_http_client.py` usa una sesión compartida con timeouts `(3, 8)` (`15/12/2026`).
- [x] Mientras el proveedor se encuentra en estado *Prueba* (`state = 'test'`), el sistema genera un QR de demostración (`TEST-<referencia>`) para pruebas de extremo a extremo sin requerir conexión al banco.
- [ ] **Pendiente externo:** Cargar las credenciales oficiales del Banco Ganadero (`URL`, `XApi--Key`, `userName`, `password`, `accountReference` solicitadas el `04/11/2026`) y pasar el proveedor a *Habilitado* (`enabled`) para emitir el QR bancario real.

**Escenario Gherkin:**
```gherkin
Escenario: Generación de código QR en el Paso 3 del checkout para el plan Starter
  Dado que el Cliente completó los datos de su empresa y avanzó al Paso 3 en modalidad de compra ("mode=paid")
  Cuando el sistema prepara la transacción de pago con el proveedor "QR Banco Ganadero"
  Entonces se registra la transacción por Bs 349,00 con su identificador "qrId" y se muestra en pantalla la imagen del código QR junto a la referencia del pedido
```

---

### HU-10: Recepción de confirmación de pago del Banco Ganadero vía Webhook JWT (Puntos 6, 7 y 8 v1.17.4) — (11 horas)

**Como** Sistema de cobros de AEI Software,  
**Quiero** exponer los servicios seguros de autenticación (`/payment/qr_ganadero/login`) y notificación de pago (`/payment/qr_ganadero/payments`) exigidos por el Banco Ganadero en su especificación v1.17.4,  
**Para** recibir la confirmación instantánea cuando el cliente paga el QR desde su celular y activar su suscripción sin intervención humana.

**Criterios de Aceptación:**
- [x] El servicio `POST /payment/qr_ganadero/login` (Punto 6) valida `userName` y `password` en tiempo constante (`hmac.compare_digest`), exige que sean estrictamente alfanuméricos sin caracteres especiales (Punto 8) y devuelve `COD000` con un token JWT firmado en `HS256` válido por 1 hora (o `COD001` / `COD002` si faltan datos o tienen formato inválido).
- [x] El servicio `POST /payment/qr_ganadero/payments` (Punto 7) exige la cabecera `Authorization: Bearer <token>`, valida la presencia de `qrId`, `transactionId` y `payDate`, y localiza la transacción pendiente en Odoo.
- [x] El registro de pago es **idempotente**: si el Banco Ganadero envía dos veces la confirmación del mismo `qrId` por un reintento de red, el sistema responde `COD000` sin duplicar pagos, facturas ni contenedores.
- [x] Cuando el proveedor está en modo producción (`enabled`), el sistema bloquea cualquier intento de confirmar el pago manualmente desde el navegador, aceptando únicamente la confirmación autenticada del banco.
- [x] Una notificación sobre una transacción cancelada o en error no la confirma y queda registrada; un reintento con otro `transactionId` genera una advertencia. La transacción cancelada o en error devuelve `COD002` y queda en el log; un `transactionId` distinto sobre un pago cerrado solo registra una advertencia (`15/12/2026`).
- [x] Dos notificaciones simultáneas del mismo pago no se procesan en paralelo (bloqueo de fila antes de confirmar). `SELECT ... FOR UPDATE` antes de confirmar (`15/12/2026`).
- [x] `login` y `payments` tienen límite de intentos y registran los intentos fallidos (sin guardar claves ni tokens), tanto en Odoo como en Cloudflare o Traefik. Límite por dirección en Odoo (`controllers/bank_rate_limit.py`, HTTP `429`), middleware Traefik `qr-bank-ratelimit` y regla de Cloudflare; los rechazos se registran sin claves ni tokens (`15/12/2026`). *Falta conectar el middleware al ingress al desplegar.*
- [x] El JWT entrante valida `iat` y los tipos de sus campos (`exp` numérico, no booleano); una cabecera o cuerpo que no sea un objeto devuelve un error controlado y no un `HTTP 500`; el esquema `Bearer` se acepta sin distinguir mayúsculas. Rechaza cabecera o cuerpo que no sea objeto, `exp`/`iat` booleanos o no numéricos y `iat` futuro (`15/12/2026`).
- [x] El usuario y la clave entrantes se validan como alfanuméricos al guardarlos (hoy solo al autenticar). Restricción `_check_qr_ganadero_inbound_credentials` (`15/12/2026`).
- [x] Con el proveedor en modo `test` no se aceptan notificaciones entrantes del banco (hoy se aceptan con estado `enabled` o `test`). Solo responde con el proveedor `enabled` (`15/12/2026`).
- [x] Pruebas HTTP de `login` y `payments`, incluyendo JWT con `alg: none`, firma alterada y token vencido. `tests/test_inbound_http.py` y `tests/test_inbound_hardening.py` (`15/12/2026`).
- [ ] **Pendiente externo:** Confirmación del Banco Ganadero sobre las rutas enviadas en la Solicitud Técnica del `04/11/2026` y prueba de notificación desde el servidor del banco.

**Escenario Gherkin:**
```gherkin
Escenario: Banco Ganadero autentica su sesión y notifica el pago de un código QR
  Dado que existe una transacción pendiente con qrId "QR01202611130001"
  Cuando el Banco Ganadero solicita un token en "/payment/qr_ganadero/login" con sus credenciales alfanuméricas válidas
  Y envía la notificación de pago a "/payment/qr_ganadero/payments" con el token Bearer y el qrId "QR01202611130001"
  Entonces el sistema marca la transacción como pagada, responde con código "COD000" ("Resultado satisfactorio") y dispara la facturación y el aprovisionamiento del cliente
```

---

### HU-11A: Confirmación automática del pago por consulta de estado (Punto 5 v1.17.4) — (6 horas) *(antes parte de HU-11)*

**Como** Administrador financiero,  
**Quiero** que el sistema consulte periódicamente al Banco Ganadero el estado de los QR pendientes (`/qrcode/status`) y confirme o cancele la transacción según la respuesta,  
**Para** confirmar pagos incluso si hubo una demora o una falla en la notificación entrante del banco.

**Criterios de Aceptación:**
- [x] El módulo consulta el estado individual de un QR (`/ws-servicio-codigo-qr-empresas/service/v1/qrcode/status`) e interpreta `orderState = 1` (Registrado), `2` (Pagado → confirma la transacción y guarda el número de transacción bancaria) y `3` (Anulado → cancela la transacción).
- [x] Existe una tarea programada (`ir.cron`, cada 2 minutos) que revisa las transacciones pendientes de las últimas 24 horas.
- [ ] La tarea se llama «QR Banco Ganadero: verificar pagos pendientes» (hoy: «poll pending payments»), revisa solo proveedores habilitados (`enabled`), procesa un máximo de transacciones por ejecución empezando por las consultadas hace más tiempo y aísla los errores por transacción (un fallo no revierte las confirmaciones anteriores).
- [ ] Al confirmar por consulta se ejecuta el post-proceso completo (pedido, factura, suscripción) igual que con el aviso del banco, sin esperar al cron de Odoo. Hoy ni la tarea ni la consulta del navegador lo hacen.
- [ ] Un estado desconocido (por ejemplo `orderState = 5`) o una respuesta distinta de `COD000` se registra en el historial de la transacción; los errores de comunicación dejan de tragarse en silencio.
- [ ] Ni la tarea ni la consulta del navegador retienen un bloqueo de fila ni una conexión de base de datos mientras esperan la respuesta del banco; el control de frecuencia (una consulta cada 10 s por transacción) usa hora UTC y no se desactiva según la zona horaria del servidor.
- [ ] Una confirmación tardía no sobrescribe el `transactionId` real ya guardado.
- [ ] Depende de HU-09 (token que se renueva) y se prueba con el banco simulado de HU-21: `orderState` 1, 2, 3 y 5, token vencido, respuesta lenta, límite de 24 horas, proveedor deshabilitado y aislamiento de errores.

**Escenario Gherkin:**
```gherkin
Escenario: Tarea programada detecta un QR pagado en el Banco Ganadero
  Dado que existe una transacción QR en estado "Pendiente"
  Cuando se ejecuta la verificación de estado contra el servicio "/qrcode/status" del Banco Ganadero y éste retorna "orderState: 2" (Pagado)
  Entonces el sistema actualiza la transacción a estado "Confirmado", guarda el número de transacción bancaria y activa la suscripción del cliente

Escenario: El banco informa que el QR fue anulado
  Dado que existe una transacción QR en estado "Pendiente"
  Cuando la verificación de estado retorna "orderState: 3" (Anulado)
  Entonces la transacción pasa a "Cancelado" y el cliente puede generar un QR nuevo

Escenario: El banco no responde durante la verificación
  Dado que existe una transacción QR en estado "Pendiente"
  Cuando el servicio "/qrcode/status" no responde o devuelve un error
  Entonces la transacción conserva su estado, el fallo queda registrado y se vuelve a consultar en la siguiente ejecución sin afectar a las demás transacciones
```

---

### HU-11B: Pantalla de espera de pago con avance automático en `/checkout` — (3 horas) *(antes parte de HU-11)*

**Como** Cliente en el Paso 3 del asistente de contratación,  
**Quiero** que la pantalla avance sola a la vista de éxito cuando se confirme mi pago y que me avise si el QR venció o fue anulado,  
**Para** no tener que recargar la página ni quedarme esperando sin saber qué ocurre.

**Criterios de Aceptación:**
- [x] El Paso 3 consulta el estado de la transacción cada 3 segundos (`checkout_payment_poll.js`) y, cuando el pago queda confirmado, abre la pantalla de éxito (`step=done`) sin recargar manualmente.
- [x] Si la transacción pasa a cancelada o con error, la página se recarga y muestra un QR nuevo o el mensaje de reintento.
- [ ] La consulta tiene un tope (la vigencia del QR), espacia sus intentos y se pausa cuando la pestaña no está visible. Hoy continúa sin fin: una pestaña olvidada envía unas 1.200 consultas por hora.
- [ ] Si el QR venció, el cliente ve un mensaje claro y un botón para generar uno nuevo.
- [ ] Las rutas públicas `/payment/qr_ganadero/display`, `/payment/qr_ganadero/status` y `/payment/qr_ganadero/simulate` exigen el token de acceso firmado de la transacción (o la sesión de su dueño). Hoy cualquier persona puede consultar el monto, la imagen del QR, el `qrId` y el estado de otros pedidos probando referencias consecutivas, y puede forzar consultas al banco.
- [ ] Las respuestas de error son uniformes (no distinguen «falta referencia» de «transacción inexistente»).
- [ ] El módulo de pago redirige únicamente a rutas locales (el asistente de `/checkout` ya lo hace; el script del módulo de pago no).
- [ ] Pruebas HTTP de acceso con y sin token, y de que la consulta se detiene al cumplirse el tope.

**Escenario Gherkin:**
```gherkin
Escenario: La pantalla de espera avanza sola cuando el cliente paga
  Dado que el Cliente está en el Paso 3 de "/checkout" con el QR del Banco Ganadero a la vista
  Cuando paga el QR desde su aplicación bancaria y la transacción pasa a "Confirmado"
  Entonces la pantalla abre sola la vista de éxito sin que el Cliente recargue la página

Escenario: Un tercero no puede consultar un pago ajeno
  Dado que existe una transacción QR con referencia "S00123" de otro cliente
  Cuando una persona sin sesión ni token consulta "/payment/qr_ganadero/status" con esa referencia
  Entonces el sistema responde con un mensaje genérico sin revelar monto, QR ni estado
```

---

### HU-11C: Conciliación diaria de cobros con el Banco Ganadero (Punto 4 v1.17.4) — (7 horas) *(antes parte de HU-11)*

**Como** Administrador financiero,  
**Quiero** consultar y conciliar desde Odoo el resumen de órdenes del día que informa el Banco Ganadero (`/qrcode/transactions`),  
**Para** detectar pagos que el sistema no registró y cuadrar los cobros diarios contra el banco.

**Criterios de Aceptación:**
- [x] Existe el método de consulta de órdenes diarias hacia `/ws-servicio-codigo-qr-empresas/service/v1/qrcode/transactions` (Punto 4) por rango de fechas `startDate` y `endDate` (`ddmmyyyy`). **Hoy ninguna pantalla, tarea ni prueba lo utiliza.**
- [ ] El rango de fechas se valida (formato `ddmmyyyy` y fecha inicial no posterior a la final) antes de llamar al banco.
- [ ] Una acción «Conciliar cobros» en el proveedor de pago (asistente, solo para administración financiera) propone el día de hoy y permite elegir un rango.
- [ ] El resultado se muestra en tres grupos: **coinciden**; **pagados en el banco y pendientes en Odoo** (con acción «Confirmar»); **confirmados en Odoo y ausentes en el banco**. También compara el monto cobrado con el esperado.
- [ ] La conciliación es repetible: confirmar por esta vía es idempotente, deja constancia de su origen y no duplica pedidos, facturas ni instancias.
- [ ] Cubre los pagos que llegan después de la ventana de 24 horas de la tarea programada.
- [ ] Cuando hay diferencias, se avisa al equipo financiero (actividad o correo).
- [ ] Se prueba de extremo a extremo con el banco simulado de HU-21. **Pendiente externo:** certificación contra el ambiente de pruebas del banco cuando entreguen el dato faltante.

**Escenario Gherkin:**
```gherkin
Escenario: El administrador financiero concilia los cobros del día
  Dado que el banco registró 5 pagos hoy y Odoo confirmó 4 de ellos
  Cuando el administrador ejecuta "Conciliar cobros" para el día de hoy
  Entonces ve 4 cobros que coinciden y 1 pagado en el banco y pendiente en Odoo
  Y al presionar "Confirmar" ese cobro queda registrado una sola vez y activa la suscripción del cliente
```

---

### HU-12: Facturación automática, activación de suscripción y aprovisionamiento de instancia Odoo 18 en Kubernetes — (10 horas)

**Como** Cliente que acaba de confirmar su pago por QR o su prueba gratuita de 15 días,  
**Quiero** que el sistema confirme mi pedido, emita mi factura como pagada, active mi suscripción y cree automáticamente mi propio ambiente Odoo 18 aislado en la nube,  
**Para** recibir mi sistema listo para operar con los recursos contratados en mi plan.

**Criterios de Aceptación:**
- [x] Al confirmarse el pago QR, Odoo confirma automáticamente el pedido de venta (`sale.order`), genera y concilia la factura (`account.move` en estado `Pagado`) y pasa la suscripción (`sale.subscription`) a estado `En progreso`.
- [x] El servicio aprovisionador (`portal/` en FastAPI) crea una base de datos y un rol exclusivos en PostgreSQL y despliega en el clúster Kubernetes (K3s) un Namespace propio (`odoo-<subdominio>`), `Secret` con contraseña de administrador de 16 caracteres generada con `secrets`, `ResourceQuota`, `LimitRange`, `NetworkPolicy` de aislamiento entre clientes, volumen persistente (`PVC`), `Deployment` de Odoo 18 e `Ingress` de acceso web.
- [x] El registro de instancia SaaS (`saas.instance`) se crea automáticamente con los recursos del plan contratado (el nombre técnico interno del plan Advanced es `enterprise`).
- [ ] El subdominio se deriva del **nombre de la empresa** indicado en el Paso 2 (hoy se deriva del nombre de la persona y el campo `saas_instance_name` que envía el sitio no existe). Admite nombres con acentos o caracteres no latinos y respeta el máximo de 48 caracteres.
- [ ] Existe una sola ruta de aprovisionamiento: un pedido con varias líneas crea una instancia por línea con sus módulos, nunca se aprovisiona dos veces y el correo «Instancia en Preparación» se envía en todos los caminos (hoy una de las dos rutas intenta aprovisionar dos veces y la otra no envía el correo).
- [ ] No se aprovisiona antes del pago: confirmar un pedido a mano, sin factura pagada, no crea un ambiente (la prueba gratuita es la única excepción).
- [ ] La prueba gratuita se limita a una por empresa o cuenta (hoy un usuario autenticado puede activar pruebas ilimitadas).
- [ ] Los pedidos anuales se facturan correctamente (cantidad y ciclo) sin inflar el precio unitario de la plantilla mensual.
- [ ] Los nombres reservados (`admin`, `stg` y similares) no pueden usarse como subdominio de un cliente (ver HU-17).
- [ ] El estado de la instancia refleja la realidad: distingue «provisionando», «listo», «detenido» y «con errores», y una instancia inexistente no se informa como «provisionando».
- [ ] Si el aprovisionamiento falla a mitad de camino se revierte todo (no quedan bases de datos, roles ni namespaces huérfanos) y dos solicitudes simultáneas con el mismo nombre no se pisan.
- [ ] La factura en PDF y los correos se envían de forma realmente diferida (en segundo plano) cuando la confirmación ocurre desde el sitio web. Hoy solo se captura el error y se confía en el cron de Odoo; además los correos y las llamadas al aprovisionador ocurren dentro de la transacción contable.
- [ ] El plan se llama igual para el cliente en el sitio, el portal, los correos y las plantillas (hoy el backend muestra «Enterprise» y el sitio «Advanced»).

**Escenario Gherkin:**
```gherkin
Escenario: Pago confirmado dispara la creación automática del ambiente del cliente en Kubernetes
  Dado que el Cliente "Constructora Andina" confirma el pago de su plan "Starter" en "/checkout"
  Cuando la transacción de pago pasa a estado "Confirmado"
  Entonces el pedido de venta pasa a confirmado, su factura queda en estado "Pagado" y la suscripción pasa a "En progreso"
  Y el aprovisionador de Kubernetes crea el namespace aislado "odoo-constructora-andina" y levanta el contenedor Odoo 18 del cliente hasta quedar en estado "Listo" ("ready")

Escenario: Un pedido confirmado sin pago no crea un ambiente
  Dado que un pedido de venta del plan "Starter" se confirma manualmente y su factura no está pagada
  Cuando termina la confirmación
  Entonces no se crea ninguna instancia ni namespace hasta que la factura quede pagada

Escenario: Un cliente intenta activar una segunda prueba gratuita
  Dado que la empresa "Constructora Andina" ya activó una prueba gratuita
  Cuando intenta activar otra prueba gratuita
  Entonces el sistema la rechaza e invita a contratar un plan
```

---

### HU-13: Pantalla de confirmación con resumen de acceso y entrega de credenciales al cliente — (7 horas)

**Como** Cliente que finalizó su compra o activó su prueba gratuita en `/checkout`,  
**Quiero** ver una pantalla de confirmación clara con el subdominio asignado a mi empresa, mi usuario de administración (`admin`), el enlace directo para abrir mi ambiente y recibir mis credenciales por correo electrónico,  
**Para** ingresar de inmediato a mi nuevo sistema Odoo 18.

**Criterios de Aceptación:**
- [x] Al completar el Paso 3, el asistente muestra la pantalla de éxito (`.aei-success`) con el plan contratado, estado (`Activa` o `En prueba`), fecha de vigencia y el bloque «Tu ambiente AEI ya está listo».
- [x] El resumen de acceso muestra el enlace clicable al ambiente asignado, el usuario real del sistema (`admin`) y el botón «Abrir mi ambiente ↗».
- [x] En entorno de demostración (`state == 'test'`), la pantalla muestra además la contraseña autogenerada de 16 caracteres; en producción (`state == 'enabled'`), la contraseña se oculta de la pantalla por seguridad.
- [x] El módulo `odoo_k8s_saas` cuenta con las 2 plantillas de correo automáticas («Instancia en Preparación» y «¡Tu sistema Odoo está listo! — Credenciales de acceso»).
- [ ] El plan, el estado y la vigencia de la pantalla se toman del pedido y de la suscripción reales (hoy salen de los parámetros de la URL y de la fecha actual), y la pantalla solo se muestra si existe un pedido confirmado o una prueba activada: abrir `/checkout?step=done` a mano no debe mostrar «PAGO CONFIRMADO».
- [ ] La contraseña de demostración se muestra una sola vez y nunca si falta el proveedor de pago (hoy, sin proveedor, se considera demostración y se muestra en cada visita); fuera de la demostración el botón usa el dominio real con HTTPS (hoy en Staging apunta a `<subdominio>.localhost:8080`).
- [x] La plantilla «Instancia en Preparación» está registrada en el `__manifest__.py` de `odoo_k8s_saas` y se carga en una instalación nueva; las bases existentes la reciben al actualizar el módulo (`odoo_k8s_saas` `18.0.3.4.0`, 11/12/2026).
- [ ] Las credenciales llegan por correo sin contraseña en texto plano: enlace de un solo uso o contraseña temporal con cambio obligatorio *(decisión pendiente del negocio)*; el correo se elimina tras el envío.
- [ ] Los correos no mencionan Odoo ni Banco Mercantil, usan enlaces absolutos y los colores de AEI Software (ver HU-20).
- [ ] **Pendiente externo:** configurar las credenciales del servidor de correo saliente (SMTP) en Staging y Producción para que el correo llegue a la bandeja real del cliente.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente visualiza los datos de acceso a su nuevo ambiente al terminar el checkout
  Dado que el Cliente acaba de confirmar el Paso 3 en "/checkout"
  Cuando se carga la pantalla de confirmación "step=done"
  Entonces visualiza el subdominio asignado a su empresa, el usuario "admin" y el botón "Abrir mi ambiente ↗"
  Y al presionar "Abrir mi ambiente ↗" accede a la pantalla de inicio de sesión de su propia instancia Odoo 18

Escenario: Un usuario sin compra intenta abrir la pantalla de éxito
  Dado que un usuario con sesión iniciada no tiene ningún pedido confirmado ni prueba activa
  Cuando abre "/checkout?plan=advanced&mode=paid&step=done"
  Entonces el sistema no muestra «Pago confirmado» ni datos de ningún ambiente y lo devuelve al Paso 1
```

---

### HU-14: Diseño de marca AEI Software en el Portal de Clientes (`/my`) — (8 horas) *(Prioridad P1 — promovida a `v1.0` el 11/12/2026: el cliente nunca debe ver la interfaz nativa de Odoo)*

**Como** Cliente con suscripción activa que ingresa a «Mi cuenta» (`/my`),  
**Quiero** que el portal donde consulto mis pedidos, mis facturas, mis suscripciones y mis tickets de soporte conserve el encabezado, pie de página y estilo visual de AEI Software (sin mostrar el encabezado genérico `YourLogo` de Odoo),  
**Para** tener una experiencia visual coherente en toda la plataforma.

**Criterios de Aceptación:**
- [x] El portal `/my` ya permite al cliente autenticado consultar sus pedidos (`Your Orders`), sus facturas (`Your Invoices`), sus suscripciones (`Suscripciones`) y sus tickets de soporte (`Tickets`).
- [x] Reemplazar en `/my` y sus sub-rutas el encabezado y pie de página nativos de Odoo (`YourLogo`) por el encabezado y pie de página de AEI Software (`aei_website.header` y `aei_website.footer`), heredando la plantilla base del portal (`portal.portal_layout`) y conservando `#wrap.o_portal_wrap` para que sigan funcionando los scripts del portal. El encabezado suma el enlace **Cerrar sesión** (`aei_website` `18.0.1.10.0`, `views/portal/portal_layout.xml`, 11/12/2026).
- [ ] Unificar la estética de las tarjetas de acceso del portal del cliente con la paleta y tipografía de AEI Software (plantillas `portal.portal_my_home` y `portal.portal_docs_entry`, que hoy también modifican `odoo_k8s_saas_subscription` y `helpdesk_mgmt`).
- [x] Resuelto el choque de paleta: `portal_aei.css` ya no redefine los colores del sitio (usa los de `aei_website/tokens.css`) y su regla global sobre `h1` a `h6` quedó acotada a `.o_portal_wrap` (`odoo_k8s_saas_subscription` `18.0.1.14.0`, 11/12/2026).
- [ ] Mover los estilos del portal (`portal_aei.css`, 722 líneas) a `aei_website` con prefijo `aei-` y cargados solo en las rutas del portal. Hoy sigue en `odoo_k8s_saas_subscription`: `TestStaticRules` impide que `aei_website` estilice clases propias de Odoo, así que primero hay que rehacer las tarjetas con clases `aei-*`.
- [x] Se elimina la carga de fuentes desde Google en todas las páginas (`web.layout`) y se usan las fuentes locales del sitio (`18.0.1.14.0`, 11/12/2026).
- [x] Los textos del portal no mencionan Odoo: «Gestiona tu plan, sistema AEI y horas de soporte» y «Tu Sistema AEI» (ver HU-20).
- [x] Pruebas `HttpCase` (`tests/test_portal_and_errors.py`) de `/my`, `/my/subscriptions`, `/my/orders` y `/my/invoices` que verifican encabezado y pie de AEI, el enlace Cerrar sesión, `#wrap.o_portal_wrap`, la ausencia de la barra nativa y de Google Fonts, y que el texto visible no diga «Odoo». `/my/tickets` queda sin prueba automática y se revisa en Staging.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente ingresa a su portal y visualiza su cuenta con la identidad visual de AEI Software
  Dado que el Cliente inició sesión y presiona "Ir a mi portal" ("/my")
  Cuando se carga la página de su cuenta
  Entonces visualiza el encabezado y pie de página de AEI Software sin el logotipo genérico "YourLogo"
  Y puede acceder a sus Suscripciones, Facturas y Tickets de soporte
```

---

### HU-15: Ciclo de vida de suscripciones (renovación, suspensión por mora y reactivación en K8s) — (14 horas) *(Prioridad P0 — certificación previa al pase a producción)*

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que el sistema controle automáticamente el vencimiento de las suscripciones, suspenda los contenedores cuyos pagos estén vencidos tras el periodo de gracia y los reactive cuando el cliente renueve su pago por QR,  
**Para** operar el SaaS de forma automatizada sin costos de infraestructura por cuentas inactivas.

**Criterios de Aceptación:**
- [x] El módulo `odoo_k8s_saas_subscription` cuenta con las tareas programadas (`ir.cron`) para sincronizar cantidad de usuarios activos, facturar usuarios adicionales, suspender instancias vencidas (`_cron_suspend_overdue`) y limpiar instancias cerradas tras el periodo de gracia (`_cron_sync_closed_subscriptions`).
- [ ] **Mora basada en facturas:** la suspensión y los recordatorios de cobro se calculan a partir de las facturas de renovación impagas y vencidas. Hoy se calculan con la fecha de la próxima renovación, que la suscripción adelanta al emitir la factura (antes de cobrarla), y además se reinicia el nivel de recordatorio sin que haya un pago. Por eso la suspensión por mora no se dispara.
- [ ] El período de gracia es un parámetro validado (un valor inválido no detiene la tarea) y solo se aplica a suscripciones en progreso.
- [ ] **Reactivación automática:** al pagarse la factura de renovación se identifica la suscripción por la propia factura (`account.move.subscription_id`), la instancia suspendida vuelve a activarse, se reinicia el nivel de recordatorio y se avisa al cliente. Hoy, con facturación por correo, la factura no enlaza con ningún pedido y la instancia nunca se reactiva.
- [ ] El cierre o la cancelación funcionan con una suscripción que tiene dos o más instancias y con instancias en borrador o aprovisionamiento (hoy fallan o registran el mismo error cada hora); la eliminación de datos tras el período de gracia ocurre de verdad y la fecha de cierre se registra.
- [ ] Los textos de los recordatorios coinciden con el comportamiento real (días hasta la suspensión y días de conservación de datos) y con los términos y condiciones *(decisión pendiente del negocio: la cancelación suspende de inmediato o mantiene el servicio hasta el fin del período pagado)*.
- [ ] La facturación de usuarios adicionales corre después de la sincronización de usuarios y antes de la facturación recurrente, no se suma dos veces en el portal y respeta la moneda de la suscripción.
- [ ] Las tareas son eficientes: sin consultas repetidas por registro, con límite por ejecución, confirmación por registro cuando llaman al aprovisionador, y con índices en `saas.instance` (estado, suscripción, pedido, cliente).
- [ ] Ejecutar y certificar la prueba integral de renovación y reactivación de un contenedor suspendido: primero con el banco simulado (HU-21) y luego con QR del Banco Ganadero, **antes del pase a producción (`18.0`)**.

**Escenario Gherkin:**
```gherkin
Escenario: Suscripción vencida se suspende automáticamente y se reactiva al registrar el pago de renovación
  Dado que la suscripción de un Cliente superó su fecha de vencimiento y el periodo de gracia sin pago registrado
  Cuando se ejecuta la tarea programada de control de vencimientos
  Entonces la instancia del cliente en Kubernetes pasa a estado suspendido
  Y cuando el Cliente realiza el pago de su factura de renovación, la instancia vuelve a activarse automáticamente

Escenario: Emitir la factura de renovación no cancela los recordatorios de cobro
  Dado que se emitió la factura de renovación de un Cliente y todavía no está pagada
  Cuando pasan los días de gracia sin pago
  Entonces el sistema envía los recordatorios en los días indicados y luego suspende la instancia
```

---

### HU-16: Catálogo de módulos editable y seleccionable por plan desde Odoo — (8 horas) *(Siguiente Sprint — Post-Producción)*

**Como** Administrador de la plataforma AEI Software,  
**Quiero** administrar el catálogo de módulos y procesos desde el backend de Odoo y seleccionar con casillas individuales qué módulos incluye cada plan SaaS (en lugar de elegir uno de los 3 paquetes fijos de `modules.json`),  
**Para** lanzar nuevos planes comerciales o ajustar ofertas a la carta sin depender de cambios de código ni afectar a clientes con suscripciones vigentes.

**Base ya implementada (`aei_website 18.0.1.6.0`):**
- La pestaña **SaaS Plan** en **Ventas → Productos** ya permite editar textos comerciales, insignia SIAT, `Highlights` 1:1, orden, estilo visual, capacidades (usuarios, GB, soporte) y publicar nuevos planes sin tocar código, seleccionando uno de los 3 niveles de alcance (`Starter / Pro / Advanced`).

**Criterios de Aceptación:**
- [ ] Migrar el catálogo estático `addons/aei_website/data/catalog/modules.json` a modelos persistentes de Odoo (catálogo de módulos y sus procesos/extras), precargando de forma idempotente los 15 módulos actuales sin pérdida de contenido.
- [ ] Agregar vistas y menú en el backend con permisos de acceso (`ir.model.access.csv`) para crear, editar, reordenar o archivar módulos, iconos y procesos desde la interfaz.
- [ ] Incorporar una relación `Many2many` en la pestaña **SaaS Plan** de `product.template` para seleccionar módulo por módulo qué incluye cada plan.
- [ ] Conectar todas las vistas públicas a los registros del catálogo: modales *"Ver módulos y procesos +"* en `/` y `/pricing`, sección `#procesos`, matriz comparativa `/pricing#modulos` y sección `/pricing#reportes`.
- [ ] Aplicar política de **versionado de planes (*grandfathering*)**: nunca desinstalar módulos en clientes existentes al quitar un módulo de una oferta; crear una nueva versión de plan para ventas nuevas y despublicar la versión anterior.
- [ ] *(Extensión opcional de infraestructura)* Permitir definir perfiles de recursos K8s (workers, CPU, RAM) desde la plantilla de suscripción y sincronizar los módulos seleccionados con `install_modules` al aprovisionar nuevos tenants.
- [ ] Invalidar la caché del catálogo al editar un módulo y calcular los planes una sola vez por página (hoy `/` y `/pricing` los consultan dos veces).
- [ ] Cubrir los flujos y reglas estáticas con pruebas automatizadas TDD (`TransactionCase` + `HttpCase`) y aprobar `structure_gate.py`, `flake8` y `bandit`.

**Escenario Gherkin:**
```gherkin
Escenario: Administrador arma un plan nuevo seleccionando módulos individuales desde Odoo
  Dado que el Administrador ingresa a "Ventas > Productos" y crea un nuevo plan SaaS publicado
  Cuando abre la pestaña "SaaS Plan" y selecciona individualmente 6 módulos del catálogo de Odoo
  Y guarda los cambios
  Entonces la portada ("/") y "/pricing" muestran el nuevo plan
  Y al presionar "Ver módulos y procesos +" el modal lista exactamente esos 6 módulos con sus procesos
  Y los clientes con planes anteriores conservan intactos sus módulos y datos sin alteraciones
```

---

## HISTORIAS NUEVAS (`HU-17` a `HU-31`) — surgidas de las auditorías del 08–10/12/2026

### HU-17: Endurecimiento de seguridad y aislamiento entre Staging y Producción — (20 horas) *(NUEVA — Prioridad P0)*

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que el aprovisionador, el clúster y los permisos de Odoo estén aislados y validen todo lo que reciben,  
**Para** que un error o un ataque en Staging, en el ambiente de un cliente o en un usuario interno no pueda afectar a Producción ni a otros clientes.

**Criterios de Aceptación:**

*Aprovisionador (`portal/`):*
- [ ] Una lista de nombres reservados (`admin`, `stg`, `kube-*` y similares) se rechaza al crear, detener, eliminar o leer la configuración de un cliente. Hoy `DELETE /api/v1/instances/admin` eliminaría el Odoo de Producción. El nombre se valida en todas las rutas, no solo al crear.
- [ ] `install_modules`, `custom_image`, `odoo_version`, `addons_repos`, `storage_gi` y `plan` se validan con listas permitidas (hoy `install_modules` se inserta sin comillas en un comando de shell y `custom_image` admite cualquier imagen o etiqueta flotante).
- [ ] La clave de la API se compara en tiempo constante y no existe un valor por defecto; `/docs`, `/redoc`, `/openapi.json` y `/metrics` no son públicos.
- [ ] Los errores no exponen detalles internos y las contraseñas de cada cliente viven en `Secret`, no en `ConfigMap` ni se devuelven por la API.

*Clúster y base de datos:*
- [ ] Los permisos de Kubernetes se limitan por namespace y por entorno: Staging no puede operar sobre Producción y el rol de respaldos no tiene `pods/exec` en todo el clúster.
- [ ] Staging usa sus propias credenciales y, preferiblemente, su propio clúster de PostgreSQL; cada base revoca el acceso público (`REVOKE ALL ON DATABASE … FROM PUBLIC`) y `pg_hba` exige TLS con rangos mínimos.
- [ ] La `NetworkPolicy` de los clientes restringe la salida (sin rangos privados ni el API de Kubernetes) y limita la entrada con `podSelector`; la política de `odoo-admin` usa la etiqueta correcta (`app: odoo-admin`).
- [ ] Los contenedores no corren como administrador ni escalan privilegios, y todas las imágenes tienen versión fija (sin `:latest`); el `GIT_TOKEN` tiene el alcance mínimo y no se imprime.
- [ ] Contraseñas, `admin_passwd` y tokens no aparecen en los registros de los pods (hoy se imprime `odoo.conf` completo y la URL de clonado con token).
- [ ] La API de Patroni, las estadísticas de HAProxy y etcd tienen autenticación o quedan solo en red interna.

*Odoo:*
- [ ] Los campos secretos (`admin_password`, `odoo_conf`, `pod_logs`, claves del banco y secreto JWT) restringen su lectura al grupo de administración **en el modelo** (hoy cualquier usuario interno puede leerlos por RPC); se agrega la regla de registro de `sale.subscription.line` para el portal (hoy un cliente puede leer las líneas de otros) y de los registros de soporte.
- [ ] Los métodos que cambian el clúster (provisionar, detener, eliminar, guardar configuración) comprueban permisos de escritura **antes** de llamar al aprovisionador.
- [ ] `payment_qr_mercantil` se retira o se desinstala: no tiene uso, ni pruebas, registra el token en los logs y su webhook ignora el monto.
- [ ] Los proveedores QR no se publican en modo `test` en Producción y la simulación de pagos se bloquea por configuración de entorno.
- [ ] `/contactus/submit`, `/web/session/authenticate` y los accesos de pago tienen límite de intentos en el borde (Cloudflare o Traefik).
- [ ] Higiene del repositorio: `.secrets.env` con permisos `600`, `manualBanco.md` fuera de la raíz o ignorado, y `_debug_user_sync.py` fuera de la imagen de producción.
- [ ] **El repositorio es público:** se rota la contraseña del rol de PostgreSQL que aparece escrita en `docs/wiki/Roadmap-Audit-v3-P0.md` y en 3 commits del historial (el propio documento indica que la rotación no se había ejecutado), se confirma que la clave anterior ya no funciona, se quita el valor del documento y se revisa que los documentos no expongan credenciales ni direcciones internas. `gitleaks` queda configurado para revisar el historial y no excluir `docs/` ni `infra/`.
- [ ] Se hace un inventario de los módulos de terceros que corren en Producción (`subscription_oca`, `helpdesk_mgmt`, `muk_*`, `auth_signup_verify_email`), con su versión y su responsable, y se retiran los que no se usen. Esta auditoría no los revisó.
- [ ] Pruebas automatizadas que demuestren que un cliente no lee datos de otro, que un usuario interno sin permiso no lee secretos y que los nombres reservados se rechazan.

**Escenario Gherkin:**
```gherkin
Escenario: El aprovisionador rechaza operar sobre el ambiente de Producción
  Dado que "admin" es el nombre del Odoo de Producción
  Cuando alguien envía una solicitud para eliminar o detener la instancia "admin"
  Entonces el aprovisionador responde con un error de validación y no modifica ningún recurso

Escenario: Un cliente no puede leer los datos de otro cliente
  Dado que dos clientes tienen suscripciones activas
  Cuando el primero consulta por la API las líneas de suscripción del segundo
  Entonces el sistema no devuelve ningún registro
```

---

### HU-18: Respaldos verificables y simulacro de restauración — (10 horas) *(NUEVA — Prioridad P0)*

**Como** Administrador de la plataforma AEI Software,  
**Quiero** que los respaldos de las bases de datos y de los archivos de cada cliente se generen, se almacenen cifrados y se hayan probado restaurando,  
**Para** poder recuperar a un cliente después de un incidente y cumplir lo prometido en «Respaldos y exportación».

**Criterios de Aceptación:**
- [ ] El respaldo de archivos (`filestore`) usa la ruta real del servidor (`/var/lib/odoo/filestore`); si no la encuentra, el respaldo falla de forma visible en lugar de omitirse en silencio (hoy busca otra ruta y termina sin error).
- [ ] Los respaldos fallan cuando falla cualquier paso de la cadena (volcado, copia o subida) y nunca se registran como correctos con objetos vacíos o truncados.
- [ ] Incluyen a los clientes suspendidos, los roles globales de PostgreSQL y la retención definida.
- [ ] El almacenamiento externo usa TLS con verificación de certificado y los volcados van cifrados (hoy se sube sin cifrar y sin verificar el certificado).
- [ ] Se realiza y documenta el simulacro de restauración n.º 1 (base de datos y archivos de un cliente) midiendo el tiempo de recuperación y la pérdida máxima aceptable (hoy figura como pendiente).
- [ ] Un respaldo fallido genera una alerta al equipo.
- [ ] Los respaldos se replican fuera del mismo almacenamiento del clúster (hoy el bucket vive en el mismo Ceph/MinIO que los datos), de modo que perder el clúster no implique perder también los respaldos.
- [ ] La descarga de respaldo desde el portal del cliente usa `POST` con `csrf_token` (no `GET`), transmite el archivo sin cargarlo completo en memoria y limita las descargas simultáneas.

**Escenario Gherkin:**
```gherkin
Escenario: El respaldo nocturno falla de forma visible cuando no encuentra los archivos del cliente
  Dado que el directorio de archivos de un cliente no existe en la ruta esperada
  Cuando se ejecuta el respaldo nocturno
  Entonces el trabajo termina con error, el equipo recibe una alerta y no se registra ningún respaldo como correcto

Escenario: Restauración de un cliente desde su respaldo
  Dado que existe el respaldo de ayer del cliente "Constructora Andina"
  Cuando el administrador lo restaura en un ambiente de pruebas
  Entonces el cliente puede iniciar sesión y ver sus datos y sus archivos adjuntos
```

---

### HU-19: Pruebas automatizadas, integración continua y estabilidad de la base de datos — (14 horas) *(NUEVA — Prioridad P1)*

**Como** Equipo de desarrollo de AEI Software,  
**Quiero** que cada cambio ejecute pruebas reales y que los ambientes tengan límites de recursos coherentes,  
**Para** que ningún cambio roto llegue a Producción y una carga alta no agote las conexiones de la base de datos.

**Criterios de Aceptación:**
- [ ] La integración continua ejecuta las pruebas de todos los módulos propios de Odoo y las de `portal/` sobre una base descartable. Hoy no ejecuta ninguna.
- [ ] Se agregan pruebas mínimas a `odoo_k8s_saas`, `odoo_k8s_saas_subscription`, `odoo_k8s_saas_support`, `saas_security_hardening` y `portal/` (hoy tienen cero).
- [ ] Los análisis de seguridad bloquean la fusión (se quita `continue-on-error` de `pip-audit`, `semgrep` y `trivy`); `gitleaks` revisa el historial; las acciones de GitHub se fijan por SHA; las imágenes se escanean antes de publicarse y `ci.yaml` espera a `ci-cd.yml`.
- [ ] Se corrige la prueba de `/pricing` que espera `<header id="top">` (con `no_header=True` Odoo omite ese encabezado).
- [ ] Cada Odoo define `db_maxconn` y límites de memoria y de tiempo coherentes con el máximo de conexiones de HAProxy (200) y de PostgreSQL (hoy no hay `db_maxconn` y un solo cliente Starter podría abrir hasta 256 conexiones).
- [ ] `odoo-admin` tiene sondas de vida y de arranque; las políticas de disrupción permiten drenar nodos; `cloudflared` tiene sondas.
- [ ] Los manifiestos de Kubernetes tienen una sola fuente por entorno (hoy `k8s/`, `k8s/prod/` y `07-staging.yaml` difieren) y `apply-manifests.sh` aplica los archivos correctos y los valida.
- [ ] `structure_gate.py` también revisa `portal/`.
- [ ] Se corrige la limpieza de bases huérfanas (`LIKE 'odoo_%'` sin escapar el guion bajo) y la lista de bases protegidas.

**Escenario Gherkin:**
```gherkin
Escenario: Un cambio con una prueba rota no puede fusionarse
  Dado que un Pull Request rompe una prueba de "odoo_k8s_saas_subscription"
  Cuando se ejecuta la integración continua
  Entonces el chequeo falla y GitHub impide fusionar el cambio a "main"
```

---

### HU-20: Marca blanca total (sin menciones a Odoo) y términos legales propios — (10 horas) *(NUEVA — Prioridad P1; ~8 h ya entregadas)*

**Como** Dueño del negocio AEI Software,  
**Quiero** que ninguna página, vista previa de enlace, correo ni documento que ve el cliente mencione la marca Odoo ni a otro proveedor,  
**Para** presentar AEI Software como una plataforma propia y coherente.

**Criterios de Aceptación:**
- [x] El título, la descripción y las palabras clave de `/`, `/pricing` y `/contactus` (vista previa al compartir en WhatsApp, redes y buscadores) están versionados en código, sin la palabra Odoo, y respetan las ediciones de marketing que no la mencionan. Verificado en Staging el 07/12/2026.
- [x] La etiqueta `generator` es neutra, el aviso «Powered by Odoo» está oculto, las cuentas sociales por defecto de Odoo se eliminan y la descripción de venta del plan Starter no menciona Odoo.
- [x] La página `/terms` es propia, en español y vive dentro del encabezado y pie de AEI (`aei_website` `18.0.1.10.0`, `controllers/terms.py` y `views/white_label/terms_page.xml`): sin «Odoo S.A.» ni «My Company», con los 10 puntos base (servicio, planes y pagos, prueba gratuita, mora, datos, soporte, facturación electrónica, uso responsable, cancelación y contacto) (11/12/2026).
- [ ] El texto legal de `/terms` lo aprueba el negocio o su abogado y se enlaza una política de privacidad propia.
- [x] Las páginas de error `400`, `403`, `404` y la genérica usan el encabezado y pie de AEI en español, con botones a `/` y `/contactus`, y ocultan trazas técnicas salvo en modo debug (11/12/2026).
- [x] Las plantillas de correo al cliente («Instancia en Preparación», credenciales, recordatorios de cobro, suspensión y renovación), el portal y los términos de las 3 plantillas de suscripción ya no mencionan «Odoo», «Odoo 18 Community» ni «Banco Mercantil». Las bases existentes se corrigen con migraciones `post-migrate` (`odoo_k8s_saas` `18.0.3.4.0`, `odoo_k8s_saas_subscription` `18.0.1.14.0`) (11/12/2026).
- [ ] Los correos al cliente usan los colores de AEI y su contenido coincide con el comportamiento real del sistema (días de mora, retención de datos).
- [x] El enlace «Elige tu plan» del pie apunta a `/pricing#planes` y no a `/shop` (11/12/2026).
- [x] La categoría de producto pasó de «Odoo-SaaS» a «AEI Software SaaS» (el XML ID no cambia).
- [ ] Los textos visibles de la tienda y del carrito (`/shop`) no mencionan Odoo y los títulos de `/shop` y `/web/login` están en español.
- [x] Una prueba automatizada (`tests/test_branding_guard.py`) falla si los correos al cliente, los términos de suscripción, la categoría o los textos visibles de las vistas del portal, soporte y sitio mencionan «Odoo» o «Banco Mercantil»; `tests/test_portal_and_errors.py` cubre `/my`, `/terms` y las páginas de error (11/12/2026).

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente comparte el enlace del sitio y lee los términos antes de pagar
  Dado que un visitante comparte "https://www.aeisoftware.com/" en WhatsApp
  Cuando el chat muestra la vista previa del enlace
  Entonces el título y la descripción hablan de AEI Software y no mencionan Odoo
  Y al abrir "Términos y condiciones" desde el checkout lee el documento legal propio de AEI Software
```

---

### HU-21: Banco Ganadero simulado para pruebas de extremo a extremo sin depender del banco — (7 horas) *(NUEVA — Prioridad P1)*

**Como** Equipo de desarrollo de AEI Software,  
**Quiero** un modo de banco simulado que responda con el mismo formato que el Banco Ganadero (generar QR, estado, órdenes del día y notificación entrante),  
**Para** probar y cerrar las historias de cobro sin esperar el dato que el banco todavía debe entregar.

**Criterios de Aceptación:**
- [ ] Con el proveedor en modo prueba, `/qrcode/status` y `/qrcode/transactions` responden con el formato del banco (`COD000`, `orderState`, `payday`, `transactionNumber`, `orders`) en lugar de valores fijos.
- [ ] Un libro de pagos simulados registra los QR generados: al simular el pago de un QR, el banco simulado lo informa como pagado en el estado y en las órdenes del día.
- [ ] El simulador reproduce fallas: QR anulado, QR vencido, token vencido a los 5 minutos, `HTTP 500` y respuestas lentas, además de las rarezas ya conocidas del ambiente de pruebas del banco (por ejemplo, el guion en `gloss`).
- [ ] Candados de seguridad: funciona solo con el proveedor en modo `test`, muestra un rótulo visible de prueba y nunca activa clientes reales; la simulación se bloquea por configuración de entorno en Producción.
- [ ] Las mismas pruebas de contrato se ejecutan contra el simulador y, cuando existan los datos, contra el ambiente de pruebas del banco.
- [ ] Cada historia de cobro se marca «verificada en simulación» y, más adelante, «certificada contra el banco», para que lo que depende del banco sea una tarea pequeña y no bloquee la historia completa.

**Escenario Gherkin:**
```gherkin
Escenario: Probar la conciliación y la confirmación sin conexión al banco real
  Dado que el proveedor "QR Banco Ganadero" está en modo "Prueba" y se generó un QR de Bs 349,00
  Cuando el desarrollador simula el pago de ese QR
  Entonces la consulta de estado informa "orderState: 2", la conciliación diaria lo lista como pagado y la suscripción del cliente se activa
```

---

### HU-22: Rendimiento del sitio público (fuentes, imágenes y consultas repetidas) — (5 horas) *(NUEVA — Prioridad P2)*

**Como** Visitante que entra desde un celular con conexión limitada,  
**Quiero** que las páginas de AEI Software carguen rápido,  
**Para** no abandonar el sitio antes de ver los planes.

**Criterios de Aceptación:**
- [ ] Las 10 fuentes `.ttf` (1,04 MB) se reemplazan por archivos WOFF2 con el subconjunto latino y se elimina la carga duplicada de fuentes desde Google. *Meta a validar: menos de 300 KB de fuentes.*
- [ ] El logotipo y las imágenes de clientes se optimizan y la franja de clientes carga las imágenes de forma diferida (hoy son 52 etiquetas de imagen por duplicar los logos en pantalla).
- [ ] Los planes se consultan una sola vez por página (hoy `/` y `/pricing` lo hacen dos veces) y el catálogo devuelve copias inmutables.
- [ ] Los observadores de cambios del DOM de `cart_warning.js` solo se activan en la página que los necesita.
- [ ] Se mide el peso y el tiempo de carga antes y después (por ejemplo con Lighthouse) y se documenta la mejora.

**Escenario Gherkin:**
```gherkin
Escenario: La portada carga con menos datos
  Dado que un visitante abre "/" por primera vez desde un celular
  Cuando la página termina de cargar
  Entonces las fuentes pesan menos de 300 KB y las imágenes fuera de pantalla no se descargan hasta que el visitante se acerca a ellas
```

---

### HU-23: Deuda técnica — modularización de los módulos heredados y corrección de dependencias entre capas — (20 horas) *(NUEVA — Post-Producción / `v1.1`)*

**Como** Equipo de desarrollo de AEI Software,  
**Quiero** que los módulos heredados cumplan las reglas de estructura (archivos pequeños, `models/` en subcarpetas) y respeten la dirección de dependencias,  
**Para** poder mantenerlos sin miedo a romper el cobro, el aprovisionamiento o el ciclo de vida de los clientes.

**Criterios de Aceptación:**
- [ ] `odoo_k8s_saas` deja de usar `sale.subscription` y `subscription_oca` (hoy los referencia sin declararlos como dependencia y falla si se instala solo); ese enlace pasa a `odoo_k8s_saas_subscription`, y la tarea de eliminación de instancias vive en el módulo que la define.
- [ ] Se dividen en archivos de 200 líneas o menos: `saas_instance.py` (644), `sale_subscription.py` (893), `saas_sale.py` (265), `portal.py` (363), `subscription_portal_templates.xml` (681) y `portal_aei.css` (722).
- [ ] Todos los archivos de `models/` pasan a subcarpetas por responsabilidad y la línea base de `structure_gate.py` baja de 76 violaciones a 0.
- [ ] Un único cliente HTTP hacia el aprovisionador (clave obligatoria y comunicación interna cifrada) reemplaza las 18 llamadas dispersas.
- [ ] `portal/` se divide en esquemas, servicios y utilidades (`routers/instances.py` tiene 779 líneas y `manifests.py` 741).
- [ ] Se elimina o activa el código sin uso (`website_sale_guard.py`, vistas vacías, tarea heredada inactiva) y se actualizan `CLAUDE.md`, `AGENTS.md` y las referencias a archivos que ya no existen (`docker-compose.dev.yml`).
- [ ] Cada división se hace con pruebas escritas antes (HU-19) para demostrar que no cambia el comportamiento.

**Escenario Gherkin:**
```gherkin
Escenario: La línea base de estructura queda vacía
  Dado que los módulos heredados fueron divididos en archivos pequeños
  Cuando se ejecuta "python3 .github/scripts/structure_gate.py"
  Entonces no informa violaciones congeladas y todas las pruebas de los módulos siguen en verde
```

---

### HU-24: Paquete real del ambiente del cliente (Odoo 18): módulos estándar por plan y módulo SIAT instalado pero inactivo — (10 horas) *(NUEVA — Prioridad P0 / `v1.0`)*

**Como** Cliente que acaba de contratar el plan Starter, Pro o Advanced (o activar la prueba gratuita de 15 días),  
**Quiero** que mi ambiente Odoo 18 nazca en español de Bolivia con los módulos de mi plan y con el módulo de facturación SIAT ya instalado,  
**Para** poder activar la facturación fiscal cuando mi empresa complete su habilitación, sin reinstalar nada.

**Decisión del dueño (09/12/2026):** `v1.0` instala `aei-l10n-bo` en cada ambiente, pero la emisión de facturas SIAT **no estará operativa en el lanzamiento**, porque requiere trámites de gestión fiscal en Bolivia, tanto de AEI como de cada cliente. La activación se cubre en `HU-29` (`v1.1`).

**Evidencia verificada (09/12/2026):**
- Los tres planes de `addons/aei_website/data/saas_plans.xml` dejan vacíos `install_modules`, `addons_repos_json` y `custom_image`. El aprovisionador (`portal/k8s_utils/manifests.py`) inicializa entonces cada cliente solo con `--init=base` sobre `odoo:18.0`.
- La imagen oficial de Odoo 18 ya incluye el módulo `l10n_bo` («Bolivia - Accounting», versión 2.0).
- La localización boliviana y la Facturación SIAT (`l10n_bo_core`, `l10n_bo_bolivian_invoice`, punto de venta y reportes) viven en el repositorio `AEI-Software/aei-l10n-bo`. **Verificado en GitHub el 09/12/2026:** sí existe la rama `18.0` (último commit `eab3b4b`, 12/08/2026, con 16 módulos en `addons/`, además de carpetas `vendor/` y `vendor-overlay/` y `l10n_bo_accounting_kit_fixes`).
- En `AEI-Software/aei-custom-odoo-images` (`main`, commit `cc7ef0c`), el empaquetado horneado de `aei-l10n-bo` (`AEI_L10N_BO_MODULES`, `stage-addons.sh`, `stage-vendor.sh`) hoy solo está armado en `19.0/`; la carpeta `18.0/` únicamente contiene `Dockerfile`, `entrypoint-custom.sh` y `odoo_setup_wizard`. En `main` de `aei-odoo-saas` todavía no se referencia ninguna imagen con `aei-l10n-bo@18.0`.
- La documentación de `feat/cloud-portability` indica que `l10n_bo_core.service_url` **queda vacío** tras el primer arranque (lo configura el operador). Ese comportamiento sirve para dejar el módulo instalado pero inactivo.

**Criterios de Aceptación:**
- [ ] Se audita `AEI-Software/aei-l10n-bo@18.0` (rama ya confirmada en `eab3b4b`): estado funcional, pruebas y licencias/dependencias de terceros (tiene `vendor/`, `vendor-overlay/` y `l10n_bo_accounting_kit_fixes`, por lo que hay que validar la dependencia con Cybrosys y excluir lo que no corresponda a la versión vendible).
- [ ] Se define e implementa cómo llega `aei-l10n-bo@18.0` al ambiente del cliente: replicando el horneado de `19.0/` dentro de `AEI-Software/aei-custom-odoo-images/18.0/` (imagen en GHCR con tag inmutable `:18.0-<sha>`) o mediante `addons_repos_json` con un `GIT_TOKEN` de solo lectura.
- [ ] Los tres planes (`Starter`, `Pro` y `Advanced`) en `saas_plans.xml` (y su semilla idempotente) versionan `install_modules`, incluyendo los módulos de `aei-l10n-bo` necesarios para el plan.
- [ ] Un ambiente `Starter` nace con Ventas, Facturación y Contabilidad base, Contactos y el módulo SIAT instalado; `Pro` suma Inventario, Compras, Proyectos, multimoneda y contabilidad analítica; `Advanced` suma Fabricación (`mrp`). Se decide si también se instala por defecto el `l10n_bo` oficial (plan de cuentas e impuestos).
- [ ] **Estado «instalado pero inactivo»:** mientras el cliente no tenga su habilitación fiscal, el módulo no intenta emitir ante el SIN, no se publican facturas como si fueran fiscales por error, el usuario ve un aviso claro y queda documentado qué hace y qué no hace el módulo en ese estado.
- [ ] Una prueba confirma que instalar el módulo no rompe el aprovisionamiento ni el primer arranque (dependencias, tiempo de arranque, idioma `es_BO`).
- [ ] Se define e implementa el control de alcance del plan dentro del ambiente del cliente (evitar que un cliente `Starter` instale desde Aplicaciones módulos de `Pro` o `Advanced`).
- [ ] Se verifica si `auth_signup_verify_email` está instalado en Staging y Producción y que no bloquee el registro del Paso 1 de `/checkout` cuando el servidor SMTP falle.

**Escenario Gherkin:**
```gherkin
Escenario: Cliente contrata el plan Starter y recibe su ambiente con el módulo SIAT instalado pero inactivo
  Dado que el Cliente "Constructora Andina" completa la compra del plan "Starter"
  Cuando el aprovisionador inicializa el ambiente "odoo-constructora-andina" y queda en estado "Listo"
  Y el Cliente inicia sesión como "admin"
  Entonces el sistema se muestra en español de Bolivia ("es_BO") con los módulos del plan Starter y el módulo SIAT instalado
  Y al intentar emitir una factura fiscal ve un aviso de que la facturación SIAT todavía no está habilitada para su empresa
```

---

### HU-25: Certificación integral en Staging, actualización de `DEPLOY.md` y pase oficial a Producción (`v1.0` / `18.0`) — (6 horas) *(NUEVA — Prioridad P0 / `v1.0`)*

**Como** Administrador de la plataforma y Dueño del negocio AEI Software,  
**Quiero** ejecutar una batería formal de certificación de punta a punta en Staging, actualizar los comandos de despliegue y verificar la lista «Go / No-Go» antes de promover `main` a `18.0`,  
**Para** lanzar oficialmente la primera versión (`v1.0`) de forma controlada, medible y con plan de reversión inmediato.

**Criterios de Aceptación:**
- [ ] Se actualiza `DEPLOY.md`: se reemplaza `payment_qr_mercantil` por `payment_qr_ganadero` en todos los comandos `odoo -u`, se cambia `portal:latest` por `portal:stable` y se alinea con `Branch-Strategy-and-Promotion.md`.
- [ ] Se inspecciona el estado vivo del entorno de Producción definido en `HU-27` (secretos, certificados, reglas de Cloudflare, Grafana/Loki y alertas) antes del pase. La documentación de la rama `feat/cloud-portability` indica que el entorno de `18.0` / `odoo-admin` en `10.40.2.x` fue desmantelado el 28/07/2026.
- [ ] El pase se hace después de reconciliar las ramas (`HU-26`) y de instalar el entorno de Producción (`HU-27`).
- [ ] Pasan en Staging (`www.aeisoftware.com`) las **7 pruebas integrales obligatorias** sin intervención manual en la base de datos ni `kubectl`:
  1. Registro y recuperación completa de contraseña (`HU-07`).
  2. Envío de `/contactus` con `rubro` recibido en bandeja real + bloqueo por ráfaga anti-spam (`HU-08`).
  3. Prueba gratuita de 15 días con subdominio de empresa, módulos del plan y módulo SIAT instalado pero inactivo, en `es_BO`, y rechazo de segunda prueba gratuita (`HU-12`, `HU-24`).
  4. Compra pagada con QR (simulado y luego QA/real del Banco Ganadero), factura pagada, correo recibido y avance automático a `step=done` (`HU-09`, `HU-10`, `HU-11B`, `HU-13`).
  5. Confirmación automática por cron sin webhook tras más de 6 minutos, validando renovación del token JWT de 5 minutos (`HU-11A`).
  6. Ciclo completo de mora: factura de renovación impaga vencida → recordatorios → suspensión (`replicas=0`) → pago de factura → reactivación automática (`HU-15`).
  7. Respaldo nocturno de base de datos y `filestore` + restauración exitosa del cliente de prueba (`HU-18`).
- [ ] Se firma la lista **Go / No-Go**: credenciales reales del Banco Ganadero verificadas, SMTP productivo con SPF/DKIM/DMARC, `/terms` y Política de Privacidad aprobados por el negocio, respaldo completo previo al pase y confirmación explícita del dueño para tocar `18.0`.
- [ ] Promoción por Pull Request hacia la rama de producción definida en `HU-26` (hoy `main` → `18.0`) con CI en verde, despliegue de `portal:stable` y `odoo-admin` (sin `payment_qr_mercantil`) en el entorno de `HU-27`, verificación de `QR Banco Ganadero` en estado `enabled` (simulación bloqueada por entorno) y *smoke test* con 1 compra real de control en los primeros 15 minutos.
- [ ] Estrategia de lanzamiento en **beta controlada** (primeros 3 a 5 clientes acompañados durante 1–2 semanas) y procedimiento de reversión (`rollback`) documentado y verificado.

**Escenario Gherkin:**
```gherkin
Escenario: Aprobación del pase a Producción v1.0
  Dado que todas las historias marcadas como "v1.0" están cerradas y las 7 pruebas integrales aprobaron en Staging
  Cuando se confirma la lista Go/No-Go y se promueve la rama "main" hacia "18.0"
  Entonces "portal" y "odoo-admin" arrancan saludables, sin menciones públicas a Odoo y con "payment_qr_ganadero" habilitado
  Y una compra real de control confirma el pago, emite la factura pagada, envía el correo y levanta el ambiente del cliente en HTTPS
```

---

### HU-26: Línea de producto y rama de lanzamiento de `v1.0`: Odoo 18 sobre `main` — (6 horas) *(NUEVA — Prioridad P0 / `v1.0`)*

**Como** Dueño del negocio y equipo técnico de AEI Software,  
**Quiero** dejar por escrito y aplicar la decisión de lanzar `v1.0` con Odoo 18 sobre la rama `main`, y ordenar las demás ramas,  
**Para** que lo que se prueba en Staging sea exactamente lo que se despliega en Producción.

**Decisión del dueño (09–11/12/2026):** `v1.0` es **Odoo 18**, línea `main`, e **incorpora MCP de Claude en Opción A** (`muk_mcp` + `muk_mcp_access` + `aei_mcp_roles` por instancia en K3s, `HU-31`, 0 MB extra de RAM). El pod `agent/` dedicado en Discuss (`AEI Assistant`), CloudNativePG y Odoo 19 quedan fuera de `v1.0`.

**Consecuencias verificadas:**
- `main` no incluye hoy el pod `agent/` de AEI Assistant, PostgreSQL por cliente (CloudNativePG) ni la imagen de producto Odoo 19. Esas piezas viven en la rama `feat/cloud-portability` (42 commits que `main` no tiene) y **quedan fuera de `v1.0`** (AEI Assistant en Discuss pasa a `v1.1`). En `v1.0`, cada instancia K3s nace con MCP en Opción A (`HU-31`).
- `main` solo soporta un clúster de PostgreSQL compartido (Patroni y HAProxy), que es lo que `HU-27` debe proveer.
- `main` y `18.0` divergieron: `main` tiene 12 commits que `18.0` no tiene y `18.0` tiene 6 que `main` no tiene (casi todos de promoción). La fusión de prueba de `main` hacia `18.0` no da conflictos.
- Fusionar `feat/cloud-portability` completo con `main` daría conflictos en `CLAUDE.md`, `addons/odoo_k8s_saas/models/saas_sale.py` y `portal/k8s_utils/manifests.py`; por eso solo se portan selectivamente las piezas de infraestructura necesarias para `HU-27`.

**Criterios de Aceptación:**
- [x] La versión de Odoo del producto `v1.0` es la 18 (decisión del dueño, 09/12/2026).
- [x] La rama base de lanzamiento es `main` (Odoo 18) y `18.0` sigue siendo la rama de Producción.
- [ ] El dueño confirma por escrito que PostgreSQL por cliente (CloudNativePG), Odoo 19 y el pod `agent/` en Discuss (AEI Assistant) quedan fuera de `v1.0`, y que MCP entra en `v1.0` en Opción A (`HU-31`).
- [ ] Se promueve `main` a `18.0` por Pull Request, revisando antes los 6 commits propios de `18.0` para no perder cambios hechos directamente en Producción.
- [ ] `feat/cloud-portability` se conserva sin fusionar completa (etiqueta o archivo) y se portan selectivamente a `main` solo las piezas de infraestructura necesarias para `HU-27` (inventario por entorno, Longhorn, almacenamiento S3 genérico), sin traer Odoo 19, CloudNativePG ni el pod `agent/`.
- [ ] `Branch-Strategy-and-Promotion.md`, `CLAUDE.md` y `DEPLOY.md` describen el flujo real y la versión de Odoo del lanzamiento.
- [ ] La rama definitiva se despliega y prueba en Staging antes de continuar con `HU-25`.

**Escenario Gherkin:**
```gherkin
Escenario: Una sola rama define lo que se lanza en v1.0
  Dado que el dueño decidió lanzar v1.0 con Odoo 18 sobre la rama "main"
  Cuando el equipo promueve "main" hacia "18.0" y ordena "feat/cloud-portability"
  Entonces existe una única rama de lanzamiento sin conflictos pendientes
  Y esa rama es la que se despliega en Staging y la que se promueve a Producción
```

---

### HU-27: Entorno de producción real: elegir proveedor, instalar y dimensionar el clúster — (20 horas) *(NUEVA — Prioridad P0 / `v1.0`)*

**Como** Dueño del negocio y equipo de infraestructura de AEI Software,  
**Quiero** contar con un entorno de producción propio, separado de Staging y dimensionado para los primeros clientes,  
**Para** poder cobrar y aprovisionar clientes reales sin depender de un laboratorio.

**Evidencia verificada (09/12/2026):**
- Según `docs/wiki/Environment-Status.md` de la rama `feat/cloud-portability` (08/08/2026), el entorno de producción de `10.40.2.158` (`odoo-admin`, `aeisoftware`) **fue desmantelado el 28/07/2026** y «no hay entorno productivo activo». La documentación de `main` (`DEPLOY.md`, `Production-Cloud-Environment.md`, `Branch-Strategy-and-Promotion.md`) todavía describe ese entorno.
- `www.aeisoftware.com` se sirve hoy desde el laboratorio `cruzoil`, un servidor compartido con otros contenedores de clientes. En `cotas-staging` la misma documentación advierte que algunos nodos tenían solo unos 6 GB libres de almacenamiento.

**Criterios de Aceptación:**
- [ ] Se elige el destino de producción (proveedor o nube, apoyándose en el análisis de costos existente) y se aprueba su costo mensual.
- [ ] Se instala un clúster de producción separado de Staging y de otros proyectos, con la alta disponibilidad mínima acordada, red privada y acceso restringido (VPN o SSH con claves).
- [ ] La capacidad (CPU, memoria y almacenamiento con margen) se dimensiona para el número inicial de clientes y hay alertas de capacidad.
- [ ] PostgreSQL de producción es un clúster compartido con alta disponibilidad (Patroni y HAProxy, con los scripts de `infra/postgres-ha/`) o un servicio administrado equivalente, porque `main` no soporta PostgreSQL por cliente (`HU-26`); con respaldo, réplica y credenciales propias.
- [ ] El dominio y el túnel de Cloudflare de producción quedan configurados sin conectores duplicados entre entornos (el comodín `*.aeisoftware.com` solo puede apuntar a un lugar) y las reglas de seguridad cubren `www`, `admin`, `portal` y los subdominios de clientes.
- [ ] Los secretos de producción se generan nuevos y se guardan fuera del repositorio.
- [ ] `DEPLOY.md`, `Production-Cloud-Environment.md` y `Branch-Strategy-and-Promotion.md` describen el entorno real.
- [ ] El entorno nuevo pasa la certificación de `HU-25` antes de abrirse a clientes.

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente nuevo se aprovisiona en el clúster de producción
  Dado que el clúster de producción está instalado, separado de Staging y con capacidad libre
  Cuando un cliente confirma su pago
  Entonces su ambiente se crea en el clúster de producción, sus respaldos se guardan fuera de ese clúster y el equipo recibe alertas si algo falla
```

---

### HU-28: Operación y soporte del lanzamiento: alertas, prueba tras cada alta, página de estado, runbook y condiciones de servicio — (12 horas) *(NUEVA — Prioridad P1 / `v1.0*`)*

**Como** Equipo de AEI Software,  
**Quiero** monitoreo con alertas, una prueba automática después de cada alta, un canal de estado y un plan de respuesta ante incidentes,  
**Para** detectar y resolver los problemas antes de que los clientes los reporten.

**Alcance mínimo para `v1.0`:** alertas de respaldo y de tareas programadas, prueba tras cada alta, canal de aviso de incidentes, runbook y condiciones de servicio. El resto pasa a `v1.1`.

**Criterios de Aceptación:**
- [ ] Alertas por correo ante: respaldo fallido o con más de 26 horas, tareas programadas (`ir.cron`) estancadas, ambientes de clientes en error, poco espacio de almacenamiento y conexiones de base de datos cerca del límite.
- [ ] Captura de errores de la aplicación (por ejemplo Sentry) en `portal/` y en Odoo, con aviso por correo.
- [ ] Prueba automática después de cada alta de cliente: el ambiente responde, el usuario `admin` inicia sesión y los módulos del plan están instalados.
- [ ] Hay una página de estado pública o un canal definido para avisar incidentes a los clientes.
- [ ] Existe un runbook de incidentes (qué hacer si falla el banco, el correo, la base de datos o el ambiente de un cliente) con responsables y contactos.
- [ ] Las condiciones de servicio (horario, tiempos de respuesta, límites) están publicadas y alineadas con `/terms` (`HU-20`).
- [ ] *(`v1.1`)* El ambiente del cliente avisa o bloquea al superar los usuarios de su plan (hoy solo se factura por conteo).
- [ ] *(`v1.1`)* El plan de actualización de versiones de Odoo (ruta de migración) queda documentado en el contrato.

**Escenario Gherkin:**
```gherkin
Escenario: El equipo se entera de una falla antes que el cliente
  Dado que el respaldo nocturno de un cliente falló
  Cuando pasan más de 26 horas sin un respaldo correcto
  Entonces el equipo recibe una alerta por correo con el cliente afectado y el runbook indica cómo corregirlo
```

---

### HU-29: Habilitación fiscal SIAT: trámites de AEI y del cliente, servicio SBA y activación de la emisión — (12 horas) *(NUEVA — Post-Producción / `v1.1`)*

**Como** Cliente boliviano que necesita emitir facturas fiscales desde su ambiente,  
**Quiero** completar mi habilitación fiscal con el acompañamiento de AEI y activar la emisión de facturas SIAT en el módulo que ya tengo instalado,  
**Para** facturar legalmente desde mi Odoo sin contratar otro sistema.

**Contexto:** `v1.0` instala el módulo `aei-l10n-bo` en cada ambiente pero queda inactivo (`HU-24`). Activarlo requiere **trámites de gestión fiscal en Bolivia, tanto de AEI como de cada cliente**, y un servicio de facturación (SBA) que debe correr en el clúster.

**Evidencia verificada (09/12/2026):** según la documentación de la rama `feat/cloud-portability`, la emisión se delega en un servicio **SBA** (en esa rama: `infra/sba-piloto`); cada ambiente necesita `l10n_bo_core.service_url` y parámetros SIAT, **no se automatizan en el primer arranque** y cada cliente requiere un alta de emisor.

**Criterios de Aceptación:**
- [ ] Con el contador o gestor fiscal de AEI se identifican los trámites ante el SIN que debe hacer AEI (como proveedor del sistema) y los que debe hacer cada cliente (como emisor), con documentos, plazos y costos, y se publican en una guía simple para el cliente.
- [ ] AEI completa los trámites que le corresponden y deja constancia de su estado.
- [ ] El servicio SBA corre en producción con su propia base de datos, respaldo y una red accesible solo desde los ambientes de clientes.
- [ ] Existe un procedimiento de activación por cliente, automatizado o documentado para el operador: alta del emisor, `l10n_bo_core.service_url`, parámetros SIAT y verificación en el ambiente de pruebas del SIN antes de pasar a producción.
- [ ] Cada ambiente muestra su estado de habilitación («inactivo», «en trámite» o «activo») y el equipo puede consultarlo.
- [ ] Cuando un cliente queda activo, el sitio y los términos pueden afirmar la facturación incluida con ese alcance (`HU-30`).
- [ ] Prueba de extremo a extremo: un cliente habilitado emite una factura desde su ambiente y queda registrada con su código de autorización.

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente con su habilitación fiscal completa emite su primera factura SIAT
  Dado que el servicio SBA de producción está en marcha y el emisor del cliente fue dado de alta
  Cuando el operador activa la emisión en el ambiente del cliente y el cliente emite su primera factura
  Entonces la factura se envía al SBA con la configuración fiscal del cliente y queda registrada con su código de autorización
```

---

### HU-30: Promesa comercial de `v1.0`: SIAT instalado pero sujeto a la habilitación fiscal — (4 horas) *(NUEVA — Prioridad P0 / `v1.0`)*

**Como** Dueño del negocio AEI Software,  
**Quiero** que el sitio, los términos, los correos y las vistas previas de los enlaces expliquen que el módulo de facturación SIAT viene instalado y que su emisión se activa cuando AEI y el cliente completan la habilitación fiscal,  
**Para** no prometer una factura electrónica operativa desde el primer día.

**Evidencia verificada (09/12/2026):** la promesa aparece en unos 15 archivos y casi siempre sin condición:
- **Sitio:** portada y precios (`plans.xml`, `pricing_page.xml`, `processes.xml`), preguntas frecuentes (`faq.xml`), insignia «Facturación electrónica incluida» (`layout.xml`, `checkout_page.xml`, `login_layout.xml`), textos por defecto de los planes (`plan_copy.py`, `plan_seed.py`, `product_plan_form.xml`) y el catálogo de módulos (`modules.json`). La nota al pie de la portada ya dice «según la habilitación fiscal del emisor», pero los títulos, la insignia y las preguntas frecuentes no.
- **SEO:** título, descripción y palabras clave de `/`, `/pricing` y `/contactus` (`page_seo.py`, que dice «facturación electrónica SIAT incluida»). Es el texto que ven WhatsApp y Google.
- **Contratos:** los términos de las tres plantillas de suscripción (`subscription_templates.xml`) y la descripción de venta del plan Starter (`saas_plans.xml`).

**Criterios de Aceptación:**
- [ ] El dueño aprueba la redacción (por ejemplo, «Módulo de facturación SIAT incluido; se activa al completar la habilitación fiscal») y confirma que los precios de los planes se mantienen.
- [ ] El sitio reemplaza «incluida» e «integrada» por la redacción condicionada: portada, `/pricing`, insignia, textos por defecto de los planes, `modules.json` y matriz comparativa. La pregunta frecuente «¿la facturación electrónica está incluida?» explica los trámites.
- [ ] El título, la descripción y las palabras clave de `/`, `/pricing` y `/contactus` dejan de afirmar que la facturación SIAT está lista, y se revisa la vista previa de WhatsApp.
- [ ] Los términos de las plantillas de suscripción, la descripción de venta, `/terms` (`HU-20`) y los correos aclaran que el módulo viene instalado y que la emisión depende de los trámites de AEI y del cliente. El texto legal lo aprueba el negocio o su abogado.
- [ ] Existe una guía corta de los pasos que debe hacer el cliente (enlazada desde las preguntas frecuentes), que se completa con `HU-29`.
- [ ] Se define cómo AEI emite su propia factura fiscal por la suscripción mientras su habilitación esté en trámite (la factura que genera Odoo no es una factura SIAT) y cómo factura el cliente mientras tanto.
- [ ] Se actualizan las pruebas que hoy esperan el texto actual (`test_pricing_page.py`, `test_plan_product_config.py`, `test_white_label.py`).
- [ ] Al cerrarla se actualizan los criterios cerrados de `HU-01` y `HU-04` que mencionan SIAT.

**Escenario Gherkin:**
```gherkin
Escenario: El visitante entiende que la facturación SIAT se activa con la habilitación fiscal
  Dado que v1.0 instala el módulo SIAT pero su emisión requiere trámites fiscales
  Cuando un visitante comparte el enlace del sitio, abre la portada, los planes y los términos
  Entonces ninguna de esas vistas afirma que la factura electrónica está operativa desde el primer día
  Y los términos y las preguntas frecuentes explican los trámites de AEI y del cliente
```

---

### HU-31: Integración MCP de Claude con restricción de roles (`muk_mcp` + `muk_mcp_access` + `aei_mcp_roles`) en cada instancia K3s (Opción A) — (6 horas) *(NUEVA — Prioridad P1 / `v1.0`)*

**Como** Cliente que activa su suscripción o prueba gratuita de 15 días en AEI Software,  
**Quiero** que mi instancia Odoo 18 aprovisionada automáticamente en Kubernetes (K3s) nazca con el servidor MCP (`muk_mcp`) y sus controles de acceso por rol ya instalados y configurados (`https://<subdominio>.aeisoftware.com/mcp`),  
**Para** conectar mi cliente de Claude de forma segura sin configuraciones de infraestructura, garantizando que cada usuario solo acceda a los modelos permitidos por su rol y que ni siquiera el administrador pueda alterar módulos o configuración crítica vía MCP.

**Decisión del dueño (11/12/2026):** para `v1.0` se adopta la **Opción A** (conector MCP HTTPS con `0 MB` extra de RAM por cliente, evolucionando el estándar del manual de Obsidian a K3s mono-BD). El asistente integrado dentro de Discuss con pod `agent/` dedicado por tenant (`AEI Assistant` de `feat/cloud-portability`) pasa a `v1.1`.

**Diferencia clave frente al despliegue clásico en Docker Multi-BD (2 contenedores y 1 URL):**

| Aspecto | Despliegue clásico Docker Multi-BD (manual anterior) | Arquitectura SaaS en Kubernetes K3s — Opción A (`HU-31`) |
| :--- | :--- | :--- |
| **Aislamiento de BD** | Varias BDs en 1 contenedor Odoo; exige `dbfilter_from_header` (OCA) + labels `X-Odoo-dbfilter` en Traefik | 1 **Namespace dedicado** por cliente (`odoo-<tenant>`) y **1 sola BD** (`dbfilter = ^<db>$`, `list_db = False`, `proxy_mode = True`): `/mcp` funciona de forma nativa **sin `dbfilter_from_header`** |
| **RAM extra por cliente** | `0 MB` | **`0 MB` extra** (corre dentro del pod `odoo` del tenant; sin pod `agent` adicional en `v1.0`) |
| **Instalación de módulos** | Clon manual de `muk-it/odoo-modules` e instalación manual por cliente | Empaquetado en la imagen de cliente `18.0` (`HU-24`) o repo limpio `AEI-Software/aei-odoo-saas-agent@18.0` (fijado por commit, nunca el monorepo) y preinstalado vía `install_modules` en toda compra o prueba de 15 días |
| **Control de roles MCP** | Por defecto `muk_mcp` deja a cualquier `base.group_user` crear claves con `scope = 'write'` | Módulo propio **`aei_mcp_roles`**: 3 grupos opt-in (`MCP: Solo lectura`, `MCP: Lectura y escritura`, `MCP: Administrador`), default `scope = 'read'`, whitelist inicial en `muk_mcp_access` y guardrail ORM bajo `context.get('mcp_name')` que frena incluso al `admin` |
| **Borde y tráfico `/mcp`** | Labels Traefik en `docker-compose.yml` + compresión desactivada en `/mcp` | Middleware Traefik de **rate-limit dedicado para `/mcp`** (sin compresión gzip en `/mcp`) + `Ingress` HTTPS del tenant (`https://<subdominio>.aeisoftware.com/mcp`) |

**Evidencia verificada (11/12/2026):**
- En `main` no hay todavía ningún módulo MCP cableado al aprovisionamiento (`install_modules` y `addons_repos_json` vacíos en `saas_plans.xml`).
- `portal/k8s_utils/manifests.py` ya genera cada tenant mono-BD (`dbfilter = ^{db_name}$`, `list_db = False`, `proxy_mode = True`), eliminando la necesidad de `dbfilter_from_header`.
- Verificado en `external_addons/muk_mcp` (`18.0.3.2.11`): `security/security.xml` otorga `perm_create=True` a `base.group_user` sobre `muk_mcp.key` y `models/key.py` define `default='write'`; además falta incorporar `muk_mcp_access`.

**Criterios de Aceptación:**
- [ ] **Empaquetado seguro de addons del tenant:** `muk_web_utils`, `muk_mcp`, `muk_mcp_access` (fijados a commit exacto) y `aei_mcp_roles` se entregan en la imagen de cliente `18.0` (`HU-24`) o en `AEI-Software/aei-odoo-saas-agent@18.0` (compatible con la lista blanca de `HU-17`; nunca clonar `aei-odoo-saas` en tenants).
- [ ] **Preinstalación automática en compras y pruebas gratuitas:** los 3 planes (`Starter`, `Pro` y `Advanced`) en `saas_plans.xml` y el flujo de aprovisionamiento incluyen `muk_mcp,muk_mcp_access,aei_mcp_roles` en `install_modules`, de modo que cada instancia nueva (incluida la prueba de 15 días) nace con `/mcp` operativo.
- [ ] **Roles MCP opt-in (`aei_mcp_roles`):** se crean 3 grupos dedicados (`MCP: Solo lectura`, `MCP: Lectura y escritura`, `MCP: Administrador`) y se retira el permiso de creación/uso de claves a `base.group_user` sin rol MCP; el `scope` por defecto de toda clave nueva pasa a `'read'` (`Read Only`) y un usuario con `MCP: Solo lectura` no puede crear claves `'write'`.
- [ ] **Whitelist de modelos y guardrail ORM para `admin`:** se precarga en `muk_mcp_access` la lista blanca de modelos de negocio permitidos (excluyendo `ir.module.module`, `ir.config_parameter`, `res.users`, `res.groups`, `ir.cron`, `ir.actions.server` e `ir.mail_server`) y se agrega un guardrail ORM gateado por `context.get('mcp_name')` que bloquea `res.users.create/write`, `ir.module.module.button_*` e `ir.config_parameter.set_param` incluso cuando la clave pertenece a `admin`.
- [ ] **Protección de borde en K3s:** se agrega rate-limit dedicado para `/mcp` en `k8s/03-traefik-middleware.yaml` (sin compresión gzip sobre `/mcp`) y se verifica `POST https://<tenant>.aeisoftware.com/mcp` sin token → HTTP `401` y con `Authorization: Bearer <clave>` → HTTP `200`.
- [ ] **Pruebas TDD y validación en Staging K3s:** pruebas `TransactionCase`/`HttpCase` de `aei_mcp_roles` (usuario sin rol bloqueado, usuario solo lectura bloqueado para `write`, `admin` bloqueado para instalar módulos o crear usuarios bajo `mcp_name`) más 1 prueba en vivo en Staging K3s: alta de prueba gratuita de 15 días → instancia `ready` → conexión desde Claude con `Authorization: Bearer <clave>` respetando restricciones de rol.

**Escenario Gherkin:**
```gherkin
Escenario: Nueva instancia en K3s (prueba gratuita o plan pago) nace con MCP restringido por rol
  Dado que un Cliente activa su prueba gratuita de 15 días o contrata un plan en "/checkout"
  Cuando el aprovisionador despliega su namespace mono-BD "odoo-<subdominio>" en K3s y queda en estado "ready"
  Entonces la instancia tiene preinstalados "muk_mcp", "muk_mcp_access" y "aei_mcp_roles" con 0 MB extra de pods
  Y un usuario sin rol MCP no puede generar claves ni consultar "/mcp"
  Y un usuario con rol "MCP: Solo lectura" puede consultar datos de negocio desde Claude con "Authorization: Bearer <clave>"
  Y cualquier intento por MCP (incluso como "admin") de crear usuarios o instalar módulos es bloqueado automáticamente
```

---

## PARTE 3 — REGISTRO DE CAMBIOS Y HOJA DE RUTA OFICIAL `v1.0` (11/12/2026)

| Tipo | Historias | Qué cambió |
| :--- | :--- | :--- |
| **Divididas** | `HU-11` → `HU-11A`, `HU-11B`, `HU-11C` | La historia mezclaba tres necesidades (confirmación automática, pantalla de espera y conciliación diaria). `HU-11A` y `HU-11B` entran en `v1.0`; `HU-11C` pasa a `v1.1`. |
| **Reabiertas o con criterios nuevos** | `HU-05`, `HU-07`, `HU-08`, `HU-09`, `HU-10`, `HU-12`, `HU-13` | Estaban marcadas como cerradas (`[x]`) y pasan a `[~]`: se agregaron los criterios que la auditoría demostró que faltaban o que estaban marcados como cumplidos sin estarlo. |
| **Ampliadas (ya estaban pendientes)** | `HU-14`, `HU-15`, `HU-16` | `HU-14` incorpora las plantillas exactas por sobrescribir y el conflicto de estilos (promovida a `v1.0` el 11/12/2026); `HU-15` suma las dos fallas verificadas (la mora no se dispara —origen en `BUG-09` de `Auditoria-Produccion.md`— y la reactivación no funciona); `HU-16` suma la invalidación de caché y el cálculo único de planes (`v1.1`). |
| **Avanzadas (`11/12/2026`)** | `HU-14` *(promovida a `v1.0`, P1)*, `HU-20`, `HU-13` | Tras ver la interfaz nativa de Odoo en `/my` durante una prueba real en Staging, el dueño decidió que el cliente nunca debe verla. `HU-14` sube de `v1.1` a `v1.0` (y con el ajuste de `HU-31` a Opción A `6 h`, los subtotales quedan en `v1.0` = 28 historias / 245 h, `v1.1` = 5 historias / 52 h; total 33 historias / 297 h). Se entregó (`aei_website` `18.0.1.10.0`, `odoo_k8s_saas` `18.0.3.4.0`, `odoo_k8s_saas_subscription` `18.0.1.14.0`): portal `/my` con encabezado y pie AEI, páginas de error 400/403/404 y genérica con cromo AEI, `/terms` propio en español, pie sin enlace a `/shop`, correos, términos de suscripción y categoría sin «Odoo» ni «Banco Mercantil», plantilla «Instancia en Preparación» registrada (`HU-13`), migraciones para bases existentes y 9 pruebas nuevas. Pendiente: aprobación legal de `/terms`, colores AEI en correos, textos de `/shop` y rehacer las tarjetas del portal con clases `aei-*`. |
| **Avanzadas (`15/12/2026`)** | `HU-09`, `HU-10` | Se cerraron todos los criterios técnicos que no dependen del banco (`payment_qr_ganadero` `18.0.1.2.0`, 63 pruebas en verde): caché del JWT por su `exp` real con renovación ante `401`/`500`, `gloss` saneado, validación de monto, fechas y `singleUse`, hora de Bolivia, imagen sin prefijo duplicado, `qrId` único, timeouts y sesión compartida; webhooks con bloqueo de fila, rechazo de transacciones canceladas, límite de intentos, JWT estricto, credenciales alfanuméricas al guardar y modo `test` rechazado. Siguen abiertos solo los pendientes externos del banco. |
| **Corregidas** | `HU-04`, `HU-06`, tabla `1.2` (Puntos 4 y 5) y encabezados de `HU-01` a `HU-10` | `HU-04` listaba filtros inexistentes (`Comercial`, `RRHH`; los reales son `Finanzas`, `Operación` y `Plataforma`); `HU-06` ahora refleja la pestaña **SaaS Plan**; se corrigieron las columnas de la tabla `1.2` y se alinearon las horas de los encabezados con la tabla. |
| **Cerradas (`10/12/2026`)** | `HU-05`, `HU-07` *(y código de `HU-08`)* | `HU-05` (`aei_website` `18.0.1.8.0`): `GET /checkout` de solo lectura, pedido aislado por sesión, `POST /checkout/prepare-qr` con CSRF, estado vacío sin planes, descuento anual y cupón con vencimiento desde `ir.config_parameter`, corrección `+15 días` en prueba y suite TDD. `HU-07` (`saas_security_hardening` `18.0.1.1.0`): corrección del cambio de contraseña con token (`not token`), `cr.savepoint()`, reCAPTCHA, headers anti-clickjacking, cookies `Secure/HttpOnly/SameSite` normalizadas con `inspect.signature`, botón submit oculto en token inválido y suite TDD completa (`22/22`). `HU-08` (`aei_website` `18.0.1.9.0`): cerrados los 6 criterios técnicos (`rubro`, `asunto` opcional, anti-CRLF, remitente corporativo, entrega SMTP honesta `503`, anti-spam en 3 capas y TDD); solo resta el criterio externo de clave SMTP en Staging. |
| **Sin cambios** | `HU-01`, `HU-02`, `HU-03` | Verificadas como completas (`v1.0`). |
| **Decisión del dueño (09–11/12/2026)** | `HU-24`, `HU-26`, `HU-29`, `HU-30`, `HU-31` | `v1.0` es **Odoo 18** sobre `main` con lanzamiento objetivo el **08/01/2027**. El módulo `aei-l10n-bo@18.0` (`eab3b4b`) **se instala en `v1.0` pero queda inactivo** hasta trámites fiscales (`HU-24` `10 h`, `HU-29` `v1.1` `12 h`, `HU-30` `4 h`). Además, el 11/12/2026 el dueño definió **MCP en Opción A para `v1.0`** como **`HU-31` (`6 h`)**: `muk_mcp` + `muk_mcp_access` + `aei_mcp_roles` preinstalados en cada instancia K3s mono-BD (incluida la prueba de 15 días, 0 MB extra de RAM), dejando el pod `agent/` de Discuss (`AEI Assistant`), Odoo 19 y CloudNativePG fuera de `v1.0` (`HU-26`). |
| **Recalibración de horas (09–11/12/2026)** | Todas (`HU-01` a `HU-31`) | Por decisión del dueño, todas las estimaciones de esfuerzo técnico se recalibraron al **50%** por desarrollo asistido con IA (con `HU-12` = `10 h`, `HU-14` subida a `v1.0` y `HU-31` en Opción A = `6 h`; total `297 h`: `v1.0` = `245 h`, `v1.1` = `52 h`). Los tiempos de espera de terceros no se ven afectados por esta reducción. |
| **Nuevas (`v1.0` obligatorias)** | `HU-17`, `HU-18`, `HU-19*`, `HU-20*`, `HU-21`, `HU-24`, `HU-25`, `HU-26`, `HU-27`, `HU-28*`, `HU-30`, `HU-31` | Seguridad y aislamiento, respaldos verificables, pruebas/CI y `db_maxconn`, marca blanca y `/terms` legal, banco simulado, paquete del tenant con módulos estándar y SIAT inactivo, certificación/pase oficial a Producción (`18.0`), línea de producto, entorno de producción real, operación del lanzamiento, promesa comercial SIAT e integración MCP de Claude en Opción A con restricción de roles por instancia en K3s. |
| **Nuevas (`v1.1` post-producción)** | `HU-22`, `HU-23`, `HU-29` | Rendimiento del sitio público (fuentes WOFF2/imágenes), refactor de deuda técnica heredada (76 ítems congelados) y habilitación fiscal SIAT (trámites de AEI y del cliente, servicio SBA y activación de la emisión). |

### Hoja de ruta oficial de ejecución para salir con `v1.0` (`18.0`)

| Etapa | Historias | Objetivo clave |
| :---: | :--- | :--- |
| **A** | `HU-26`, `HU-27` | **Prerrequisito de todo lo demás:** la línea ya está decidida (Odoo 18 sobre `main`, 09/12/2026); promover `main` a `18.0`, ordenar `feat/cloud-portability` y elegir e instalar el entorno de producción real. |
| **0** | `HU-24`, `HU-30` | Versionar los módulos que recibe cada cliente (incluido el módulo SIAT instalado pero inactivo) y ajustar la promesa de SIAT en el sitio, el SEO, los términos y los correos. |
| **1** | `HU-17`, `HU-07` *(cerrada)* | Cerrar bloqueantes críticos de seguridad (`portal/`, K8s, ACLs, retiro de `payment_qr_mercantil`) y reparar el cambio de contraseña. |
| **2** | `HU-18`, `HU-31`, `HU-19*` | Corregir ruta `filestore` + `pipefail` + Restore Drill #1, configurar MCP Opción A (`muk_mcp` + `muk_mcp_access` + `aei_mcp_roles`) por instancia en K3s (`HU-31`), fijar `db_maxconn` y corregir `gc.py`. |
| **3** | `HU-21`, `HU-09`, `HU-10`, `HU-11A`, `HU-11B` | Levantar banco simulado, arreglar JWT de 5 min y `gloss`, desacoplar polling HTTP del lock DB, proteger rutas QR con `access_token` y endurecer webhooks. |
| **4** | `HU-05` *(cerrada)*, `HU-12`, `HU-13`, `HU-15` | Quitar escrituras en `GET /checkout`, subdominio desde nombre de empresa, 1 prueba gratis por cuenta, pantalla `step=done` real, y reparar mora/reactivación. |
| **5** | `HU-08` *(código listo)*, `HU-14`, `HU-20*`, `HU-28*` | SMTP productivo operativo, portal `/my` con marca AEI *(cromo ya entregado)*, `/terms` con aprobación legal, correos/plantillas con colores AEI, más alertas y runbook. |
| **6** | `HU-25` *(Staging)* | Actualizar `DEPLOY.md`, activar tests críticos en CI y aprobar las 7 pruebas de punta a punta en Staging (incluido MCP Claude en K3s). |
| **7** | `HU-25` *(Producción — objetivo 08/01/2027)* | Firmar Go/No-Go, promover `main` → `18.0`, ejecutar compra real de control y abrir beta controlada (3–5 clientes). |

> **Después de `v1.0` (paquete `v1.1` — 52 h):** `HU-29` (trámites fiscales, servicio SBA y activación de la emisión SIAT), `HU-11C` (conciliación diaria en pantalla), `HU-22` (fuentes WOFF2 e imágenes), `HU-16` (catálogo editable módulo por módulo), `HU-23` (refactorización completa de módulos heredados) y la evolución opcional a `AEI Assistant` dentro de Discuss (pod `agent/` dedicado de `feat/cloud-portability`).
