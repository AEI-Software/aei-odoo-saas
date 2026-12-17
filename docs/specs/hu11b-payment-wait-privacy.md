# SDD: HU-11B — Pantalla de espera de pago y privacidad de las rutas QR

- **Módulos:** `addons/payment_qr_ganadero` (rutas públicas) y `addons/aei_website` (Paso 3 de `/checkout`).
- **Depende de:** `HU-11A` (consulta segura de estado) y `HU-05` (asistente de contratación, cerrada).
- **Estado:** planificada; sin código ni pruebas todavía.

## Objetivo

Que la pantalla de pago avance sola sin desperdiciar consultas, avise si el QR venció y que ningún tercero pueda ver el pago de otro cliente.

## Escenarios

| # | Escenario | Resultado esperado |
|---|---|---|
| B1 | Pestaña oculta | El sondeo se pausa (`document.visibilityState`) y se reanuda al volver |
| B2 | Intervalo | Crece progresivamente (3 s → 5 s → 10 s) |
| B3 | Tope | Se detiene al vencer la vigencia del QR; el valor lo entrega el servidor (`data-aei-qr-expires-at`) |
| B4 | QR vencido | Mensaje claro en español y botón «Generar un QR nuevo» (`POST /checkout/prepare-qr` con CSRF) |
| B5 | Dueño del pedido | `/display`, `/status` y `/simulate` aceptan la sesión de su dueño (`tx.partner_id == user.partner_id`) o un `access_token` firmado de la transacción |
| B6 | Tercero sin permiso | Respuesta uniforme `{'state': 'error', 'message': 'not available'}`; no distingue entre «falta referencia» y «no existe» |
| B7 | Redirección | `qr_ganadero_form.js` solo sigue rutas locales (`/…`, nunca `//…` ni `http…`) |
| B8 | Pruebas | `HttpCase` con y sin token/sesión, y prueba JS-less del tope de sondeo (atributos renderizados) |

## Diseño

- `access_token`: `payment.utils.generate_access_token(reference, amount, partner_id)` de Odoo, que ya existe y valida con HMAC; se agrega a `status_url` y `display` desde `_get_specific_rendering_values` y `aei_prepare_checkout_qr`.
- Un único guardián `controllers/tx_access.py::get_authorized_tx(reference, token)` usado por las tres rutas.
- La vigencia del QR sale de `expirationDate` (hoy `default_expiration_date`, mañana en hora de Bolivia); el cliente recibe segundos restantes calculados en servidor para no depender del reloj del navegador.

## Tareas (orden TDD)

1. `tests/test_route_access.py` (B5–B8) en rojo. 2. Guardián + token en las tres rutas. 3. Ajustes de `checkout_payment_poll.js` y `qr_ganadero_form.js` (B1–B4, B7). 4. Plantillas del Paso 3 con `data-aei-qr-expires-at` y bloque de QR vencido. 5. Regresión de `aei_website` y `payment_qr_ganadero`.

## Decisión necesaria del negocio

- Vigencia mostrada al cliente: hoy el banco vence el QR al día siguiente. ¿Se muestra «vence hoy a las 23:59» o se acorta a 30 minutos por pedido? Recomendado: 30 minutos para el Paso 3 (el QR se regenera con un clic).
