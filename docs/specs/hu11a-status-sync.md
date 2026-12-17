# SDD: HU-11A — Verificación periódica de pagos QR pendientes

- **Módulo:** `addons/payment_qr_ganadero` · **Depende de:** `HU-09` (token de 5 min, cerrada) y `HU-21` (banco simulado, cerrada).
- **Estado:** pruebas escritas (`tests/test_status_sync.py`, 17 casos, tag `bank_sim`); código pendiente. Las pruebas aún no se corrieron (esperan aprobación para ejecutar en el pod `odoo-admin`).

## Objetivo

Que el cron y la consulta del navegador confirmen o cancelen cada QR pendiente de forma segura, aunque el aviso instantáneo del banco no llegue.

## Escenarios (Dado / Cuando / Entonces)

| # | Escenario | Resultado esperado |
|---|---|---|
| A1 | QR pagado (`orderState 2`) | Transacción `done`, guarda el número del banco y ejecuta `_post_process()` al instante |
| A2 | QR anulado (`3`) | Transacción `cancel` |
| A3 | QR registrado (`1`) | Sigue pendiente, sin escribir ruido en el historial |
| A4 | Estado desconocido (`5`) o `result != COD000` | Sigue pendiente y queda registrado en el historial de la transacción |
| A5 | Banco sin respuesta o error de comunicación | Sigue pendiente, queda registrado (`sin respuesta`) y las demás se siguen revisando |
| A6 | Una transacción falla al procesarse | Las confirmaciones anteriores se conservan (un `savepoint` por transacción) |
| A7 | Proveedor `disabled` o `test` | El cron no lo consulta |
| A8 | Transacción de más de 24 h | No se consulta |
| A9 | Más pendientes que el lote | Máximo `POLL_BATCH_SIZE` (50) por corrida, empezando por la consultada hace más tiempo (`NULLS FIRST`) |
| A10 | Llamada al banco | Sin bloqueo de fila ni transacción abierta: `UPDATE ... RETURNING` + `commit` antes de la llamada HTTP |
| A11 | Frecuencia | Una consulta cada 10 s por transacción, calculada en SQL con `clock_timestamp() AT TIME ZONE 'UTC'` (no con `.timestamp()` sobre fechas naive) |
| A12 | Confirmación tardía o duplicada | Nunca sobrescribe `qr_ganadero_transaction_id` ni `qr_ganadero_pay_date`; sin número del banco no se inventa `'POLL'` |

## Diseño

- Nuevo `models/transaction/status_sync.py`: `_qr_ganadero_claim_poll()`, `_qr_ganadero_poll_one()`, `_qr_ganadero_apply_status(reply)` y `_qr_ganadero_log_event(msg)`. Un único camino que usan el cron y el controlador.
- Campo `qr_ganadero_event_log` (Text, últimas 20 líneas, sin repetir el último mensaje) y vista en el formulario de la transacción.
- `transaction_cron.py`: solo el cron (`POLL_BATCH_SIZE`, filtro `enabled`, orden por última consulta). `_qr_ganadero_is_status_paid` queda eliminado.
- `controllers/status_polling.py`: `_poll_bank_if_due` pasa a `tx._qr_ganadero_poll_one()`; se quita el `FOR UPDATE SKIP LOCKED`.
- `payment_transaction.py::_process_notification_data`: escribe `transactionId` y `payDate` solo si están vacíos.
- `data/ir_cron_poll.xml`: nombre «QR Banco Ganadero: verificar pagos pendientes».

## Tareas (orden TDD)

1. Correr `test_status_sync.py` en rojo. 2. Implementar `status_sync.py`. 3. Reescribir cron y controlador. 4. Proteger `_process_notification_data`. 5. Renombrar el cron y agregar la vista del historial. 6. Regresión completa del módulo y `structure_gate.py`. 7. Marcar los criterios en el backlog (repo y Obsidian).

## Riesgos

- `cr.commit()` dentro del cron y del controlador: correcto en producción; en pruebas el cursor de prueba lo simula (la prueba A10 lo verifica por orden de eventos).
- El esquema real de `/status` para QR vencidos no está confirmado; el simulador lo trata como anulado.
