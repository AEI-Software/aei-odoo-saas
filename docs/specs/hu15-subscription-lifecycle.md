# SDD: HU-15 — Ciclo de vida de suscripciones (renovación, mora, reactivación y cancelación)

- **Objetivo:** lograr que el cobro recurrente, los recordatorios de mora, la suspensión, la reactivación automática al pagar y la cancelación al fin del período pagado funcionen de manera real, consistente y verificada con pruebas TDD.
- **Módulos involucrados:** `odoo_k8s_saas_subscription` (principal), `aei_website` (alineación de texto en `/terms`). Se respeta la dirección de dependencias (`aei_website` → `odoo_k8s_saas_subscription` → `odoo_k8s_saas`).
- **Estado:** en planificación (`21/12/2026`).
- **Base de alcance (`v1.0`):** solo lo aprobado en `docs/specs/v1-recorte-de-alcance.md`. Quedan fuera de esta historia el cobro de usuarios extra y el escalado masivo de crons (`BACKLOG_V1_1_FUTURO`).

---

## 1. Diagnóstico verificado en código (qué falla hoy)

| Área | Fallo actual verificado | Impacto real |
| :--- | :--- | :--- |
| **Mora (`_cron_suspend_overdue`)** | Evalúa `recurring_next_date < hoy`, pero OCA adelanta esa fecha apenas emite la factura (antes del cobro). Además `write()` reinicia `dunning_level = 0` al avanzar esa fecha sin pago. | Un cliente con factura impaga nunca recibe recordatorios ni se suspende. |
| **Reactivación al pagar (`saas_sale.py`)** | `_saas_check_and_provision()` solo busca `line_ids.sale_line_ids.order_id`, que viene vacío en facturas de renovación de OCA (se enlazan por `account.move.subscription_id`). | Pagar una factura vencida nunca enciende el ambiente suspendido, ni corta avisos ni envía correo de confirmación. |
| **Plazo de gracia** | Lee `int(os.getenv("SAAS_GRACE_PERIOD_DAYS", "7"))`. | No se puede cambiar desde Odoo y un valor mal escrito rompe el cron con `ValueError`. |
| **Cancelación y cierre** | `action_portal_cancel()` cierra y suspende en el acto (contradice la cláusula 9); `write()` llama `needs_stop.action_stop()` sobre múltiples registros (`ensure_one()` falla con ≥ 2 ambientes); `_cron_sync_closed_subscriptions` llama `action_stop()` sobre `draft`/`provisioning` (`UserError`). | El cliente pierde días ya pagados y el cierre falla si hay más de un ambiente o uno en preparación. |
| **Textos y plazos** | Aviso 1 dice «3 días», Aviso 2 dice «mañana» (+3 + 1 ≠ +5), factura de renovación dice «5 días hábiles» y `/terms` no detalla los días `+1 / +3 / +5`. | Contradicción entre lo que prometen los correos, los términos y lo que ejecuta el sistema. |

---

## 2. Reglas definitivas de negocio (`v1.0`)

### 2.1. Línea de tiempo única (código = correos = términos)

| Hito | Disparador real | Acción automática |
| :--- | :--- | :--- |
| **Factura de renovación emitida** | Factura publicada con `subscription_id` y `invoice_date_due` | Se envía el correo de renovación indicando que el plazo de gracia ante vencimiento es de **5 días calendario**. No reinicia avisos de facturas anteriores impagas. |
| **Día +1 tras vencimiento** | Factura publicada impaga (`not_paid` o `partial`) con `hoy - invoice_date_due >= 1` | Envía **Aviso 1** (`dunning_level = 1`): recuerda que quedan 4 días hasta la suspensión (día +5). |
| **Día +3 tras vencimiento** | Misma factura impaga con `hoy - invoice_date_due >= 3` | Envía **Aviso Final / Nivel 2** (`dunning_level = 2`): advierte suspensión en 48 horas (día +5). |
| **Día +5 tras vencimiento** | Misma factura impaga con `hoy - invoice_date_due >= 5` | Suspende cada ambiente `ready` de la suscripción (`action_stop()`, uno por uno con errores aislados) y envía **Aviso de Suspensión / Nivel 3** (`dunning_level = 3`). |
| **Pago de factura vencida** | Factura con `subscription_id` pasa a `paid` o `in_payment` y la suscripción ya no tiene otras facturas vencidas impagas | Reactiva cada ambiente `suspended` (`action_resume()`), reinicia `dunning_level = 0` y `dunning_last_sent = False`, y envía correo de **confirmación de reactivación** (`email_template_saas_reactivated`). |
| **Cancelación voluntaria del cliente** | Cliente cancela desde portal (`action_portal_cancel()`) | Si el período pagado sigue vigente (`recurring_next_date > hoy`), se programa el cierre para esa fecha (`date = recurring_next_date`, `cancel_at_period_end = True`) y **no se emiten nuevas facturas**; el ambiente sigue activo hasta ese día. Al llegar la fecha (o si ya estaba vencida), se cierra la suscripción. |
| **Cierre y eliminación tras plazo de gracia** | Suscripción pasa a etapa `Closed` | Cada ambiente vinculado (`ready`) se suspende individualmente; ambientes `draft`/`provisioning` pasan a cierre sin lanzar error; se registra `closed_date` en todos. Tras `saas.grace_period_days` días (default **7**, configurable en Odoo), cada ambiente se marca para eliminación definitiva (`action_request_delete()`). |

### 2.2. Parámetro configurable en Odoo (`saas.grace_period_days`)
- Parámetro en `ir.config_parameter`: `saas.grace_period_days` (valor por defecto `7`, creado con `noupdate="1"`).
- Si falta el parámetro, usa `SAAS_GRACE_PERIOD_DAYS` (si es válido) o `7`.
- **Resiliencia:** si alguien escribe un valor inválido (texto, vacío, negativo o `0`), el lector registra una advertencia en logs y conserva el último valor válido guardado (o `7` por defecto) sin detener el cron.

---

## 3. Diseño modular (cumplimiento de `structure_gate.py`)

`addons/odoo_k8s_saas_subscription/models/sale_subscription.py` es un archivo heredado congelado (886 líneas). Para no hacerlo crecer y comenzar su saneamiento según `addons/odoo_k8s_saas_subscription/AGENTS.md`:

| Archivo nuevo / modificado | Responsabilidad |
| :--- | :--- |
| `models/subscription/grace_config.py` | Lectura segura de `saas.grace_period_days` desde `ir.config_parameter` con respaldo del último valor válido. |
| `models/subscription/dunning.py` | `_cron_suspend_overdue()` basado en facturas vencidas e impagas (`account.move`), envío de avisos y aislamiento de errores por ambiente. |
| `models/subscription/closed_sync.py` | Cancelación al fin del período pagado (`cancel_at_period_end`, `action_portal_cancel`), cierre seguro con ≥ 2 ambientes y estados `draft`/`provisioning`, y `_cron_sync_closed_subscriptions()`. |
| `models/billing/renewal_payment.py` | Extensión de `account.move._saas_check_and_provision()` para detectar pagos de facturas de renovación por `subscription_id`, reactivar ambientes suspendidos, reiniciar mora y enviar correo de confirmación. |
| `models/sale_subscription.py` | Se retiran los métodos migrados a `models/subscription/` y se elimina el reinicio erróneo de `dunning_level` al mover `recurring_next_date`. |
| `data/mail_template_reactivated.xml` | Plantilla de correo de confirmación de reactivación (identidad AEI, español, sin menciones a terceros). |
| `data/mail_template_dunning.xml` y `mail_template_renewal.xml` | Plazos corregidos (`+1 / +3 / +5 días calendario`, retención de 7 días tras cierre) + migración `18.0.1.18.0` para bases existentes. |
| `data/grace_period_config.xml` | Registro inicial de `saas.grace_period_days = 7` (`noupdate="1"`). |
| `views/subscription_portal_templates.xml` (o vista heredada en `views/portal/`) | Mostrar aviso de «Cancelación programada hasta `<fecha>`» cuando `cancel_at_period_end` es verdadero (sin engordar el archivo heredado). |
| `addons/aei_website/views/white_label/terms_page.xml` | Alinear la cláusula 4 de `/terms` con los plazos exactos (`+1`, `+3`, `+5` días calendario y 7 días de retención). |

---

## 4. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: Emitir una factura de renovación no reinicia avisos de mora
  Dado que una suscripción tiene una factura vencida con aviso Nivel 1 ya enviado
  Cuando se adelanta su fecha de próxima renovación al emitir una nueva factura
  Entonces el nivel de aviso no vuelve a cero y el control de mora sigue avanzando hasta suspender el ambiente al día +5

Escenario: Mora basada en facturas vencidas suspende al día +5
  Dado que una suscripción activa tiene una factura de renovación publicada e impaga
  Cuando pasan 1, 3 y 5 días desde la fecha de vencimiento de esa factura
  Entonces envía el Aviso 1 al día +1, el Aviso Final al día +3 y suspende el ambiente con Aviso Nivel 3 al día +5

Escenario: Pago de factura de renovación vencida reactiva el ambiente automáticamente
  Dado que una suscripción tiene su ambiente suspendido por mora y una factura de renovación impaga
  Cuando esa factura pasa a estado pagada (vinculada por subscription_id, sin sale.order)
  Entonces el sistema llama a reactivar el ambiente, reinicia el nivel de mora a 0 y envía el correo de confirmación

Escenario: Plazo de gracia mal configurado no rompe el control automático
  Dado que el parámetro saas.grace_period_days en Odoo se edita con un valor inválido ("abc" o "-2")
  Cuando corre el control automático de suscripciones cerradas
  Entonces el proceso no falla y continúa usando el último valor válido conocido (7 días por defecto)

Escenario: Cancelación voluntaria mantiene el ambiente activo hasta el fin del período pagado
  Dado que un cliente cancela su suscripción el día 10 cuando tiene pagado hasta el día 30
  Cuando solicita la cancelación desde el portal
  Entonces su ambiente sigue activo hasta el día 30 y no se genera una nueva factura de renovación
  Y al llegar el día 30 la suscripción se cierra, se registra la fecha de cierre en todos sus ambientes (incluidos múltiples o en preparación) y tras el plazo de gracia se marcan para eliminación

Escenario: Plazos consistentes en correos, términos y código
  Dado que se inspeccionan los correos de renovación, mora, reactivación y /terms
  Cuando se comparan los días informados al cliente
  Entonces todos indican exactamente recordatorios al día +1 y +3, suspensión al día +5 calendario y 7 días de retención tras el cierre
```

---

## 5. Criterios de aceptación (trazables al backlog de HU-15)

- [ ] Mora evaluada exclusivamente sobre facturas de renovación vencidas e impagas (`account.move`); los avisos no se reinician sin pago confirmado.
- [ ] `saas.grace_period_days` editable desde Odoo con respaldo seguro ante valores inválidos.
- [ ] Pago de factura de renovación (por `subscription_id`) reactiva ambientes suspendidos, limpia `dunning_level` y envía correo AEI de confirmación.
- [ ] Cancelación voluntaria mantiene el servicio activo hasta el fin del período pagado, evita nuevas facturas, soporta ≥ 2 ambientes y estados `draft`/`provisioning`, registra `closed_date` y elimina tras el plazo de gracia.
- [ ] Plazos alineados en correos (`dunning`, `renewal`, `reactivated`), `/terms` y contratos, con migración `18.0.1.18.0` para bases existentes.
- [ ] Pruebas TDD en verde (`odoo_k8s_saas_subscription` + regresión de marca blanca `aei_website`), `structure_gate.py` (0 nuevas violaciones), `flake8` y `bandit` limpios.

---

## 6. Orden de ejecución TDD

1. **Red:** crear pruebas `TransactionCase` en `addons/odoo_k8s_saas_subscription/tests/` (`test_dunning_and_reactivation.py` y `test_cancellation_and_grace.py`) cubriendo los 6 escenarios con `unittest.mock.patch` sobre `action_stop` / `action_resume` / `action_request_delete` (sin red real). Confirmar que fallan por la causa exacta.
2. **Green:** implementar los módulos en `models/subscription/` y `models/billing/`, limpiar los métodos desplazados de `sale_subscription.py`, crear `email_template_saas_reactivated`, corregir plazos en correos + `/terms` y agregar migración `18.0.1.18.0`.
3. **Refactor & Quality Gate:** correr suite completa del módulo + `TestBrandingGuard`, verificar `structure_gate.py`, `flake8` y `bandit`, actualizar local K3s y documentar en backlog / Obsidian / Engram.

---

## 7. Fuera de alcance (`v1.1`)

- Cobro automático de usuarios adicionales (en `v1.0` el cliente sube de plan).
- Optimización de lotes e índices para miles de suscripciones concurrentes.
- Prueba real de extremo a extremo contra pagos QR del Banco Ganadero (`HU-22`).
