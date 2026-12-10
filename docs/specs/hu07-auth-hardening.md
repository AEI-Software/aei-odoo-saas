# SDD: Reparación del Flujo de Recuperación de Contraseña y Endurecimiento de Cookies (`HU-07`)

- **Estado:** Completado (10/12/2026)
- **Historia de Usuario:** `HU-07` — Registro, inicio de sesión y recuperación de clave con botón de visualización de contraseña ("Ojito")
- **Módulos:** `addons/saas_security_hardening` (sube a `18.0.1.1.0`), ajuste UX puntual en `addons/aei_website`

## 1. Objetivo

Cerrar los 4 criterios pendientes de `HU-07` sin relajar ninguna defensa del pentest 2026-07 (`VULN-0005`, `VULN-0006`, `VULN-0008`, `VULN-0011`):

1. **Reparar el cambio de contraseña con token:** `SaasAuthSignupHome.web_auth_reset_password` solo debe interceptar la solicitud inicial de envío de enlace (`POST` con `login`, sin `token` y sin `error` previo). Cuando llega un `token`, debe delegar al controlador nativo de Odoo (`super()`) para que `do_signup()` cambie la contraseña e inicie sesión.
2. **Preservar defensas de Odoo y salud transaccional:** Antes de ejecutar `reset_password()`, verificar `reset_password_enabled` (devolviendo `404` si está apagado y no hay token) y `_verify_request_recaptcha_token('password_reset')`; ejecutar `reset_password()` dentro de `with request.env.cr.savepoint():` para que un fallo nunca deje la transacción PostgreSQL abortada; nunca registrar correos ni tokens en logs; y devolver siempre `X-Frame-Options: SAMEORIGIN` y `Content-Security-Policy: frame-ancestors 'self'`.
3. **Endurecer cookies en todos los caminos de llamada:** Normalizar argumentos posicionales y nombrados mediante `inspect.signature` en `FutureResponse.set_cookie` y `Response.set_cookie` para garantizar `Secure=True`, `HttpOnly=True` y `SameSite` distinto de `None` (`Lax` por defecto, conservando `Strict` si ya es más estricto) en `session_id` y `frontend_lang`, incluso cuando otro componente pase `samesite=None`, `samesite="None"` o argumentos posicionales, y sin depender de `X-Forwarded-Proto`.
4. **Cobertura TDD de extremo a extremo:** Crear la suite automatizada de `addons/saas_security_hardening/tests/` cubriendo el flujo completo (solicitar enlace → abrir enlace con token → guardar nueva contraseña → iniciar sesión con la nueva contraseña), anti-enumeración idéntica, savepoint/reCAPTCHA/headers y flags de cookies.

## 2. Alcance y Límites

### Incluye
- Corrección de `addons/saas_security_hardening/controllers/auth_reset.py`.
- Corrección de `addons/saas_security_hardening/__init__.py` (normalización de `set_cookie` con `inspect.signature`).
- Ajuste UX menor en `addons/aei_website/views/account/login_forms.xml`: ocultar el botón submit cuando `invalid_token` es verdadero.
- Suite TDD nueva en `addons/saas_security_hardening/tests/` (`test_password_reset.py` y `test_cookie_hardening.py`).
- Bump de versión de `addons/saas_security_hardening/__manifest__.py` a `18.0.1.1.0`.

### Fuera de alcance
- Bloqueo de rutas en borde (`/web/database/*`, `/xmlrpc`, `/website/info`) y rate-limit en Cloudflare/Traefik (`HU-17`).
- Configuración SMTP de Staging/Producción (`HU-08`, `HU-13`).

## 3. Escenarios (Dado / Cuando / Entonces)

### E1. Ciclo completo de recuperación de contraseña (solicitar → abrir enlace → cambiar clave → iniciar sesión)
- **Dado** un usuario portal activo con correo registrado y `auth_signup.reset_password = True`,
- **Cuando** envía `POST /web/reset_password` con `csrf_token` y su correo (sin `token`),
- **Entonces** el sistema genera un token de recuperación válido en `res.partner` y responde HTTP `200` con el mensaje genérico y los encabezados `X-Frame-Options: SAMEORIGIN` y `Content-Security-Policy: frame-ancestors 'self'`.
- **Y cuando** abre `GET /web/reset_password?token=<token>`, visualiza el formulario de nueva contraseña con `csrf_token`.
- **Y cuando** envía `POST /web/reset_password` con `csrf_token`, `token=<token>`, `login=<correo>`, `password=<nueva_clave>` y `confirm_password=<nueva_clave>`,
- **Entonces** la contraseña se actualiza efectivamente en Odoo (no se reenvía otro correo de recuperación), la contraseña anterior deja de funcionar y el usuario puede iniciar sesión en `/web/login` con la nueva contraseña.

### E2. Anti-enumeración (VULN-0005), `savepoint`, `reset_password_enabled` y reCAPTCHA
- **Dado** un correo existente y un correo inexistente,
- **Cuando** ambos se envían vía `POST /web/reset_password` con `csrf_token`,
- **Entonces** ambas respuestas tienen el mismo código HTTP (`200`) y el mismo cuerpo HTML (mensaje genérico idéntico sin eco del correo), y los logs no contienen el correo ni el token.
- **Y cuando** `reset_password()` lanza un error de base de datos o `UserError` interno, el `savepoint()` revierte solo esa subtransacción sin abortar la transacción HTTP y responde `200` con el mensaje genérico.
- **Y cuando** `_verify_request_recaptcha_token('password_reset')` devuelve `False`, no se llama a `reset_password()` y se informa el error anti-robot.
- **Y cuando** `auth_signup.reset_password` está deshabilitado (`False`) y no hay `token`, `POST /web/reset_password` responde `404` y no llama a `reset_password()`.

### E3. Endurecimiento estricto de cookies `session_id` y `frontend_lang` (VULN-0006/0008/0011)
- **Dado** `FutureResponse.set_cookie` y `Response.set_cookie` parcheados por `saas_security_hardening`,
- **Cuando** se emiten `session_id` o `frontend_lang` con `samesite=None`, `samesite="None"`, `samesite="none"`, sin `secure`/`httponly`, o mediante argumentos posicionales, incluso sin cabecera `X-Forwarded-Proto`,
- **Entonces** las cabeceras `Set-Cookie` incluyen siempre `Secure`, `HttpOnly` y `SameSite=Lax` (nunca `SameSite=None` ni ausente).
- **Y cuando** un llamador pasa `samesite="Strict"`, se conserva `SameSite=Strict` junto con `Secure` y `HttpOnly`.
- **Y cuando** se emite una cookie ajena (fuera de `{session_id, frontend_lang}`), sus banderas originales no son alteradas.

### E4. Token inválido en `/web/reset_password`
- **Dado** un visitante que abre `GET /web/reset_password?token=token-invalido`,
- **Cuando** se renderiza la página,
- **Entonces** muestra el error de token inválido, un enlace para volver a iniciar sesión y no muestra el botón submit sin campos.

## 4. Plan de Verificación de Seguridad (DevSecOps)

- **Anti-enumeración (CWE-204 / VULN-0005):** Respuesta HTTP y cuerpo idénticos para cuentas existentes e inexistentes; sin fuga de `login`, `token` ni contraseñas en logs (`_logger.info` solo registra `type(exc).__name__`).
- **CSRF obligatorio:** `POST /web/reset_password` y `POST /web/login` mantienen la protección CSRF nativa de Odoo (sin `csrf=False`).
- **Anti-clickjacking:** Todas las respuestas de `/web/reset_password` incluyen `X-Frame-Options: SAMEORIGIN` y `Content-Security-Policy: frame-ancestors 'self'`.
- **Anti-bot preservado:** Se invoca `_verify_request_recaptcha_token('password_reset')` antes de `reset_password()`.
- **Cookies seguras (VULN-0006/0008/0011):** `Secure`, `HttpOnly` y `SameSite in {'Lax', 'Strict'}` aplicados determinísticamente independientemente de `X-Forwarded-Proto` o de valores explícitos relajados (`None`/`"None"`).
- **Entorno aislado:** Pruebas sobre `127.0.0.1:8099` contra `aei_test`, sin envíos SMTP externos.

## 5. Criterios de Aceptación

- [x] Pruebas nuevas en `addons/saas_security_hardening/tests/` fallan antes de corregir (Red: 4 failed, 5 error(s)) y pasan al 100% después (Green: 22/22 en verde).
- [x] Suite completa de `saas_security_hardening` y `aei_website` (`TestAccountAndContact` y `TestStaticRules`) sin regresiones.
- [x] `python3 .github/scripts/structure_gate.py` reporta `0 new violation(s)`.
- [x] `addons/saas_security_hardening/__manifest__.py` actualizado a `18.0.1.1.0`.
- [x] `HU-07` marcada `[x]` en `docs/wiki/HU-OFICIALES/BACKLOG_HISTORIAS_DE_USUARIO_Y_ESTADO_PROYECTO.md` y documentación actualizada.
