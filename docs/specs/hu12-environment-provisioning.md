# SDD: HU-12 — Facturación, suscripción y ambiente privado del cliente

- **Módulos:** `odoo_k8s_saas`, `odoo_k8s_saas_subscription`, `aei_website` y `portal/`.
- **Depende de:** `HU-11A` (confirmación fiable del pago). La compartición de reglas con `HU-16` (nombres reservados) se resuelve aquí una sola vez.
- **Estado:** cerrada el 18/12/2026 (13/13 criterios). E1, E2 y E3 entregadas con pruebas; ver el backlog para el detalle.
- **Decisión E3:** la factura anual es una línea de 12 mensualidades al precio de catálogo con el descuento anual en la línea; el PDF de la factura sale por la cola nativa de Odoo (`sale.async_emails`); la plantilla de contrato y los correos usan `plan_label` («Advanced»).

## Entregas (de menos a más dependiente)

### E1 — Reglas de nombre (sin dependencias)
- **Subdominio desde la empresa:** `saas_instance_name` no existe en `sale.order.line`; se agrega el campo y `_generate_tenant_id` usa `company_name` → quita acentos (`unicodedata`), minúsculas, `[a-z0-9-]`, máximo 48 caracteres y sufijo corto si hay colisión.
- **Nombres reservados** (`admin`, `stg`, `portal`, `www`, `kube-*`…): una sola lista en `portal/k8s_utils/reserved.py` (la usa la API) y en `odoo_k8s_saas` (la usa Odoo); la API rechaza `create`, `stop`, `delete` y lectura con HTTP 422.
- **Nombre del plan:** `enterprise` se muestra como «Advanced» en backend, portal y correos (campo `plan_label`).

### E2 — Una sola ruta de aprovisionamiento (depende de E1)
- Se conserva la de `account.move` (pago confirmado) y la de la prueba gratuita; la de `sale.subscription.write` pasa a solo vincular, sin aprovisionar.
- Un pedido con varias líneas crea una instancia por línea, con `UNIQUE(sale_order_id, sale_line_id)`; cualquier camino envía el correo «Ambiente en preparación».
- Sin factura pagada no hay ambiente (excepción: prueba gratuita).
- **Una prueba gratuita por empresa:** se busca por `commercial_partner_id` o NIT en instancias con `trial = True`; el segundo intento responde «Contrata un plan» (mensaje en el Paso 3).

### E3 — Confiabilidad del ambiente (depende de E2)
- **Anual:** `price_unit` = precio mensual y cantidad = 12 (o descuento anual en la línea), sin inflar el precio de la plantilla.
- **Estado real:** `ready` solo con pods listos; un namespace inexistente devuelve `404`, no «provisioning»; estados `error` y `stopped`.
- **Reversión y concurrencia:** `pg_advisory_lock(hash(tenant_id))` en `create_instance`; si falla cualquier paso se elimina namespace, base y rol (ya existe parcialmente).
- **Desacople:** correo y llamada al aprovisionador pasan a `cr.postcommit` (`self.env.cr.postcommit.add`) para no fallar con la contabilidad.

## Escenarios de aceptación

1. Pago confirmado de «Constructora Andina» → ambiente `constructora-andina` y correo de preparación.
2. Pedido confirmado a mano sin factura pagada → no se crea ambiente.
3. Segunda prueba gratuita de la misma empresa → rechazada.
4. Nombre `admin` o `stg` → rechazado por Odoo y por la API.
5. Plan anual → factura por 12 meses al precio mensual con descuento, sin tocar la plantilla.
6. Falla a mitad del aprovisionamiento → no quedan namespace, base ni rol huérfanos.
7. Dos altas simultáneas con el mismo nombre → una se crea y la otra recibe `409`.

## Tareas (orden TDD)

1. Pruebas de E1 en `odoo_k8s_saas/tests` y `portal/tests` (hoy el módulo tiene 0 pruebas; se crea la base de `HU-18`). 2. E1. 3. Pruebas y código de E2. 4. Pruebas y código de E3. 5. Regresión y backlog.

## Decisiones necesarias del negocio

- **Identidad de «empresa»** para limitar la prueba gratuita: ¿por NIT, por correo del contacto o por `commercial_partner_id`? Recomendado: NIT cuando exista, y si no, dominio del correo corporativo.
- **Plan anual:** ¿se cobra el año completo por QR de una vez? Hoy el flujo ya lo asume así.
