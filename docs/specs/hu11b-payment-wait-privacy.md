# SDD: HU-11B — Cierre de pantalla de espera de pago, control de sondeo y privacidad de rutas QR

- **Historia de Usuario:** `HU-11B` — Pantalla de espera de pago con avance automático y protección de privacidad (`v1.0`, P1).
- **Módulos:** `addons/aei_website` (Paso 3 de `/checkout`) y `addons/payment_qr_ganadero` (rutas públicas y flujo nativo).
- **Depende de:** `HU-05` (`[x]`) y `HU-11A` (`[x]`, cerrada el `18/12/2026`).
- **Estado:** completada en código y pruebas automatizadas (`18/12/2026`) — resta únicamente la verificación visual opcional de 3 minutos en Windows Chrome.

---

## 1. Diagnóstico del estado actual

| Componente | Estado actual | Evidencia verificada |
| :--- | :--- | :--- |
| Privacidad de rutas `/display`, `/status` y `/simulate` (dueño o `access_token` HMAC) + error uniforme | **Hecho y probado** | `addons/payment_qr_ganadero/models/transaction/access.py`, `controllers/*.py`, `tests/test_route_access.py` (7 pruebas). |
| Entrega de `access_token`, vigencia de pantalla (`1800 s` = 30 min) y renovación de QR (`POST /checkout/prepare-qr` con `csrf_token`) | **Hecho y probado** | `addons/aei_website/models/checkout/website_checkout_qr_wait.py`, `views/checkout/checkout_payment.xml`, `tests/test_checkout_qr_wait.py` (3 pruebas). |
| Validación de ruta local en redirección | **Parcial (brecha menor)** | `qr_ganadero_form.js` (`safeLocalPath`) bloquea `//` y `/\`; `checkout_payment_poll.js` (`_isLocalPath`) no bloquea `/\`. |
| Pausa por pestaña oculta y vencimiento en `checkout_payment_poll.js` | **Parcial (2 defectos reales)** | (1) Al cambiar a `visibilityState === "hidden"`, `_handleVisibility()` no cancela el `setTimeout` en curso, por lo que dispara 1 consulta extra oculta. (2) Al volver a `visible` tras vencer `_deadline`, llama a `_poll()` en lugar de mostrar `.aei-qr-expired` directamente. |
| Pausa por pestaña oculta en `qr_ganadero_form.js` | **Pendiente** | El `setInterval` cada 3 s no omite consultas mientras la pestaña está oculta. |
| Pruebas automatizadas del comportamiento JS (backoff, pausa, tope, QR vencido y redirección local) | **Pendiente** | Hoy no existe ninguna prueba que ejecute la lógica de polling ni de validación de redirección en JS. |

---

## 2. Alcance y límites

### Incluye
1. Corregir los 2 defectos detectados en `addons/aei_website/static/src/js/checkout_payment_poll.js` (`_handleVisibility` y `_isLocalPath`).
2. Pausar el sondeo en pestaña oculta (`document.visibilityState === "hidden"`) en `addons/payment_qr_ganadero/static/src/js/qr_ganadero_form.js`.
3. Agregar pruebas automatizadas ejecutables con Node.js (`node --test`, sin dependencias externas) que ejerciten el comportamiento real de ambos scripts:
   - `addons/aei_website/static/tests/checkout_payment_poll.test.mjs`
   - `addons/payment_qr_ganadero/static/tests/qr_ganadero_form.test.mjs`
4. Agregar prueba `HttpCase` en `addons/aei_website/tests/test_checkout_qr_wait.py` cubriendo un QR ya vencido en servidor (`expires_in == 0`) y validación de contrato seguro (sin `innerHTML`, `data-aei-done-url` local).
5. Definir el checklist manual de 3 minutos en navegador (Windows Chrome) para validación visual del estado vencido y pausa en pestaña oculta.

### Fuera de alcance
- **`HU-11C` (Conciliación diaria `/qrcode/transactions`):** pertenece a `v1.1` (post-lanzamiento) y no bloquea `v1.0`.
- Cambio en el tiempo de vigencia del Paso 3: se mantiene la decisión ya implementada de **30 minutos** (`QR_UI_VALIDITY_S = 1800`) con renovación a un clic, manteniendo el cron de respaldo (`HU-11A`) para pagos tardíos.
- Cambios en `portal/`, manifiestos K8s o reglas de producción.

---

## 3. Escenarios (Dado / Cuando / Entonces)

| # | Escenario | Resultado esperado |
| :--- | :--- | :--- |
| **B1** | **Pausa inmediata al ocultar pestaña** | Dado un sondeo activo con un temporizador pendiente, cuando `document.visibilityState` cambia a `"hidden"`, entonces el temporizador pendiente se cancela de inmediato y no se envía ninguna consulta mientras permanezca oculta. |
| **B2** | **Reanudación al volver a la pestaña** | Dado un sondeo pausado en pestaña oculta con vigencia activa, cuando `document.visibilityState` vuelve a `"visible"`, entonces se ejecuta una consulta inmediata y se reprograma el siguiente ciclo. |
| **B3** | **Espaciado progresivo (backoff)** | Dado un intervalo base de `3000 ms`, el siguiente intento corre a `3000 ms` durante el primer minuto, a `6000 ms` (`×2`) tras 1 minuto y a `12000 ms` (`×4`) tras 5 minutos. |
| **B4** | **Tope por vigencia del QR y aviso claro** | Dado que se alcanza `_deadline` (durante el sondeo, al cargar con `expires_in = 0`, o al volver a la pestaña ya vencida), entonces no se realizan más consultas, se oculta el estado de espera y se muestra `.aei-qr-expired` con el botón «Generar un QR nuevo» (`POST /checkout/prepare-qr` con `csrf_token`). |
| **B5** | **Avance automático y recarga ante fallo** | Cuando `/payment/qr_ganadero/status` responde `state: "done"`, se redirige a `_doneUrl` local; si responde `cancel` o `error`, recarga para regenerar; si responde `message` de rechazo de acceso, muestra `.aei-qr-expired` sin bucle infinito. |
| **B6** | **Redirección estrictamente local** | Tanto `_isLocalPath` (`checkout_payment_poll.js`) como `safeLocalPath` (`qr_ganadero_form.js`) aceptan únicamente rutas locales (`/checkout?step=done`, `/payment/status`) y rechazan `https://evil.test`, `http://evil.test`, `//evil.test`, `/\evil.test`, `javascript:alert(1)` y valores vacíos. |
| **B7** | **Pausa en flujo nativo** | En `qr_ganadero_form.js`, mientras `document.visibilityState === "hidden"` no dispara `fetch` ni consume intentos de `MAX_ATTEMPTS`. |
| **B8** | **Privacidad y error uniforme (regresión)** | Se mantienen en verde las 7 pruebas `HttpCase` de `test_route_access.py` y las pruebas ampliadas de `test_checkout_qr_wait.py` (incluyendo `expires_in == 0` para un QR de más de 30 minutos). |

---

## 4. Diseño técnico mínimo

- **Sin dependencias nuevas ni reescrituras innecesarias:**
  - En `checkout_payment_poll.js` y `qr_ganadero_form.js` se mantienen funciones puras claras (cálculo de intervalo, validación de ruta local, evaluación de estado/visibilidad) y compatibilidad 100% con el bundle `web.assets_frontend` de Odoo 18 (`/** @odoo-module **/`).
  - Para probar el código real sin mockear la lógica bajo prueba ni alterar la carga de Odoo, las pruebas `node --test` ejecutan los archivos reales con un stub mínimo de `@web/legacy/js/public/public_widget`, `@web/core/network/rpc`, `@web/core/browser/browser`, reloj falso y `document`/`window` en memoria.
  - Se respeta el límite estricto de ≤200 líneas por archivo (`structure_gate.py`) y la prohibición de `innerHTML` / clases Bootstrap (`TestStaticRules`).

---

## 5. Plan de implementación (orden TDD)

| Paso | Trabajo | Resultado esperado |
| :---: | :--- | :--- |
| **1 (Red)** | Crear las pruebas Node (`checkout_payment_poll.test.mjs` y `qr_ganadero_form.test.mjs`) para B1–B7 y la prueba `expires_in == 0` en `test_checkout_qr_wait.py` (B8). | Confirmar fallos esperados en B1 (timer en oculto), B4 (retorno a pestaña vencida), B6 (`/\evil.test`) y B7 (pausa en `qr_ganadero_form.js`). |
| **2 (Green)** | Aplicar los ajustes mínimos en `checkout_payment_poll.js` (`_handleVisibility`, `_isLocalPath`) y `qr_ganadero_form.js` (pausa por `visibilityState`). | `node --test` 100% en verde para B1–B7. |
| **3 (Verify)** | Correr suites Odoo (`TestCheckoutQrWait`, `TestStaticRules`, `TestBrandingGuard`, `TestQrRouteAccess`, `/payment_qr_ganadero`), `bandit`, `flake8` y `structure_gate.py`. | 0 fallos, 0 errores, 0 violaciones nuevas de estructura. |
| **4 (Sync)** | Actualizar `HU-11B` en backlog y Obsidian (marcando los criterios automatizados y dejando constancia de la validación visual manual en navegador si aún no se ejecutó). | Documentación sincronizada con evidencia real. |

---

## 6. Checklist manual en navegador (3 minutos — Windows Chrome)

1. Abrir Paso 3 de `/checkout?plan=starter&cycle=monthly&mode=paid` con un QR generado.
2. En DevTools → **Network**, cambiar de pestaña 20 segundos y confirmar que **no** salen nuevas llamadas a `/payment/qr_ganadero/status`; al volver, confirmar que dispara 1 consulta inmediata.
3. En DevTools → **Elements**, bajar `data-aei-expires-in` a `5` (o esperar vencimiento en un QR viejo), recargar o esperar 5 s y verificar que aparece el bloque `.aei-qr-expired` en español con el botón **«Generar un QR nuevo ↗»** y que al presionarlo emite un QR nuevo.

---

## 7. Criterios de aceptación para cerrar `HU-11B` en `[x]`

- [x] Escenarios B1–B7 confirmados en RED (4/9 fallos esperados) y pasando en GREEN (9/9 en verde) con `node --test` (`18/12/2026`).
- [x] Suites Odoo de `aei_website` (incluyendo corrección QWeb `data-aei-expires-in="0"` en `checkout_payment.xml`) y `payment_qr_ganadero` (`124/124` pruebas en verde sobre `aei_test`, `18/12/2026`).
- [x] `bandit`, `flake8` y `python3 .github/scripts/structure_gate.py` limpios (0 hallazgos / 0 violaciones nuevas, `18/12/2026`).
- [x] Sin secrets, sin `innerHTML`, sin clases Bootstrap y sin tocar producción (`18/12/2026`).
- [ ] Checklist manual de navegador ejecutado por Ronald en Windows Chrome (opcional visual; no ejecutado desde WSL).
