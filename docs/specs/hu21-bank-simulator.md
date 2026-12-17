# SDD: HU-21 — Banco Ganadero simulado

- **Módulo:** `addons/payment_qr_ganadero`
- **Objetivo:** probar de punta a punta el cobro por QR (generar, consultar estado, listar órdenes, confirmar) sin depender del banco.
- **Fuera de alcance:** credenciales y certificación contra el ambiente QA del banco (pendiente externo de `HU-09`/`HU-10`).

## Decisión de diseño

Dos piezas que comparten el mismo formato de respuesta:

| Pieza | Dónde vive | Para qué sirve |
|---|---|---|
| `SimulatedBank` (Python puro) | `models/simulator/bank_simulator.py` | Reemplaza `requests.Session.post` en las pruebas con el proveedor `enabled`. Recorre el camino real: token de 5 min, renovación ante `401`/`500`, errores del banco. |
| Modo `test` del proveedor | `models/simulator/provider_simulation.py` | `/status` y `/transactions` responden desde las propias `payment.transaction` (el libro de pagos), con escenario elegible en el proveedor. |

## Escenarios (Dado / Cuando / Entonces)

- **S1 Estado realista.** Dado un QR generado, cuando se consulta el estado, entonces `orderState = 1`; tras simularse el pago `2` con `transactionNumber` y `payday`; tras anularse `3`.
- **S2 Libro de pagos.** Dado un QR pagado, cuando se listan las órdenes del día, entonces aparece con `orderState = 2` y su monto.
- **S3 Fallas.** El simulador reproduce: QR anulado, estado desconocido (`5`), código de error del banco (`COD002`), banco sin respuesta (timeout), `HTTP 500`, token vencido a los 5 minutos (`HTTP 401`) y el defecto conocido del guion en `gloss` (`HTTP 500`).
- **S4 Candados.** Solo con el proveedor en `test`; con `AEI_BANK_SIMULATION=0` se bloquea todo (producción); el formulario del proveedor muestra un aviso visible.
- **S5 Contrato único.** Las mismas pruebas de contrato corren contra el simulador y, cuando existan credenciales QA, contra el banco real (`bank_real`, hoy omitidas).
- **S6 Trazabilidad.** Etiquetas de prueba `bank_sim` (verificada en simulación) y `bank_real` (certificada contra el banco).

## Supuestos del simulador (no confirmados por el banco)

- Un `qrId` desconocido responde `COD002`.
- El esquema exacto de cada orden en `/transactions` (`qrId`, `orderState`, `amount`, `currency`, `gloss`, `payday`, `payHour`, `transactionNumber`) se asume; se ajusta cuando el banco entregue la especificación del Punto 4.
- Un QR vencido se representa como anulado (`orderState = 3`).

## Despliegue

Producción define `AEI_BANK_SIMULATION=0` en el `Deployment` de `odoo-admin` (se verifica en `HU-25`).
