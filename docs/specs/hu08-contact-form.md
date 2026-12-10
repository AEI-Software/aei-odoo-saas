# SDD: Formulario Comercial `/contactus` con Rubro, Saneamiento Estricto, Anti-Spam y Entrega Honesta (`HU-08`)

- **Estado:** Completado en código e infraestructura (10/12/2026; resta solo operación SMTP en Staging)
- **Historia de Usuario:** `HU-08` — Formulario de contacto comercial y solicitud de asesoría (`/contactus`)
- **Módulos / Infra:** `addons/aei_website` (sube a `18.0.1.9.0`), `infra/apply-cf-security-rules.sh`, `k8s/03-traefik-middleware.yaml`

## 1. Objetivo

Cerrar los 6 criterios técnicos pendientes de `HU-08` (dejando documentado aparte el único pendiente externo de credenciales SMTP en Staging):

1. **Campo `rubro` obligatorio (lista permitida):** Agregar el selector de rubro empresarial en `/contactus`, validarlo en servidor contra lista cerrada y mostrarlo en el correo al equipo comercial.
2. **Regla explícita de `asunto` (`subject`):** Hacer `subject` opcional en `/contactus` para alinearlo con el escenario Gherkin. Cuando llega vacío, el servidor genera automáticamente `"Consulta comercial — <Rubro>"`.
3. **Saneamiento estricto y remitente SPF/DMARC seguro:** Rechazar saltos de línea (`\r`/`\n`) en `subject` y campos de una línea (fail-closed contra inyección de cabeceras); usar siempre el remitente de la empresa (nunca el correo del visitante como `email_from`), colocando el correo del visitante únicamente en `reply_to`; escapar HTML en todo el cuerpo del correo.
4. **Protección anti-spam en 3 capas:**
   - **Borde Cloudflare (`infra/apply-cf-security-rules.sh`):** incorporar `/contactus/submit` a la regla `http_ratelimit`.
   - **Borde Traefik (`k8s/03-traefik-middleware.yaml`):** definir middleware `contact-ratelimit` para `/contactus/submit`.
   - **Aplicación (`addons/aei_website`):** verificación anti-robot `_verify_request_recaptcha_token('contactus')` + límite deslizante por IP (`contact_rate_limit.py`, por defecto 5 envíos / 10 min, HTTP `429`), además del campo trampa (`website_url`) y `csrf_token`.
5. **Entrega honesta y visibilidad de fallos:** Crear `mail.mail` con `auto_delete=False` para conservar visibilidad en la cola ante fallos. Cuando existe un servidor SMTP activo (`ir.mail_server`), intentar el envío inmediato (`mail.send(raise_exception=False)`): si queda en `state == 'exception'`, registrar alerta `ERROR` en logs, conservar el correo fallido en cola y mostrar un mensaje honesto al visitante (sin redirigir a `/contactus-thank-you`).
6. **Suite TDD completa:** Cubrir `rubro`, `subject` opcional y por defecto, campo trampa, longitudes máximas, rechazo de `\r`/`\n` en `subject`, escape HTML, remitente de empresa vs `reply_to`, rate-limit por IP, reCAPTCHA y manejo de fallo SMTP.

## 2. Alcance y Límites

### Incluye
- `addons/aei_website/views/contact/contactus.xml`: selector `rubro`, `subject` opcional (`Asunto (opcional)`).
- `addons/aei_website/models/contact/website_contact.py`: validación de `rubro`, `subject` opcional con fallback, rechazo de `\r\n`, remitente de empresa, `auto_delete=False`, envío inmediato con detección de fallo SMTP.
- `addons/aei_website/models/contact/contact_rate_limit.py`: limitador por IP en ventana deslizante (configurable mediante `ir.config_parameter`).
- `addons/aei_website/controllers/public_pages.py`: verificación anti-robot (`_verify_request_recaptcha_token('contactus')`), límite por IP (`429`) y mensaje específico ante fallo de entrega (`503`).
- `infra/apply-cf-security-rules.sh` y `k8s/03-traefik-middleware.yaml`: reglas de rate-limit para `/contactus/submit`.
- `addons/aei_website/tests/test_contact_hardening.py`: pruebas TDD completas.

### Fuera de alcance (pendiente externo de operación en Staging)
- Obtener la contraseña vigente del buzón `info@aeisoftware.com` y actualizar `ir.mail_server` (`info-aei`) en Staging.
- Ajustar la frecuencia del cron `Mail: Email Queue Manager` a 5 minutos y restaurar `aei_website.contact_recipient` a `ebendek@ribentek.com` en Staging.

## 3. Escenarios (Dado / Cuando / Entonces)

### E1. Envío válido con `rubro` y sin `subject` (Escenario Gherkin de HU-08)
- **Dado** un visitante en `/contactus`,
- **Cuando** completa nombre, correo `"gerencia@empresa.bo"`, selecciona el rubro `"Comercial"` y escribe su consulta (sin completar asunto) y envía con `csrf_token`,
- **Entonces** el sistema registra un `mail.mail` con asunto `"[Contacto AEI] Consulta comercial — Comercial"`, incluye `Rubro: Comercial` en el cuerpo y redirige `303` a `/contactus-thank-you`.

### E2. Campo trampa (`website_url`), longitudes máximas, saltos de línea y escape HTML
- **Dado** un bot que rellena `website_url`, el servidor responde con redirección silenciosa sin crear `mail.mail`.
- **Dado** un envío que supera `FIELD_MAX_LENGTHS` o incluye `\r` / `\n` en `subject` o `email_from`, el servidor lo rechaza (`ok=False`) y no crea `mail.mail`.
- **Dado** un envío con etiquetas `<script>alert(1)</script>` en nombre, empresa, asunto o mensaje, el cuerpo `body_html` escapa todo el HTML (`&lt;script&gt;`) y nunca contiene etiquetas ejecutables sin escapar.

### E3. Remitente de la empresa (SPF/DMARC) y `Reply-To` del visitante
- **Dado** que la empresa de Odoo no tiene correo configurado (`company_id.email = False`),
- **Cuando** un visitante envía una consulta con `email_from = "visitante@externo.bo"`,
- **Entonces** el `mail.mail` se crea con `email_from` corporativo (nunca `"visitante@externo.bo"`) y `reply_to == "visitante@externo.bo"`.

### E4. Anti-spam (límite por IP y verificación anti-robot)
- **Dado** un límite de 3 envíos en ventana configurado por parámetro,
- **Cuando** la misma IP realiza un cuarto envío válido a `POST /contactus/submit`,
- **Entonces** el servidor responde HTTP `429` sin crear un cuarto `mail.mail` y muestra aviso de exceso de intentos.
- **Y cuando** `_verify_request_recaptcha_token('contactus')` devuelve `False`, el servidor rechaza el envío sin crear `mail.mail`.

### E5. Fallo de entrega SMTP sin confirmación engañosa
- **Dado** un servidor `ir.mail_server` activo que falla al enviar (p. ej. `SMTPAuthenticationError`),
- **Cuando** un visitante envía una consulta válida en `/contactus`,
- **Entonces** el registro `mail.mail` permanece en la base con `auto_delete=False` y `state='exception'` para alerta del equipo (más log `ERROR`), y el visitante recibe HTTP `503` con un aviso honesto sin ser redirigido a `/contactus-thank-you`.

## 4. Plan de Verificación de Seguridad (DevSecOps)

- **CSRF estricto:** `POST /contactus/submit` mantiene CSRF nativo de Odoo y `<input name="csrf_token"/>` en `contactus.xml`.
- **Anti-CRLF / Header Injection:** Validación fail-closed contra `\r` y `\n` en `subject`, `email_from`, `name`, `phone`, `company`, `rubro`.
- **Anti-XSS:** Escape explícito con `markupsafe.escape` en todos los campos del cuerpo HTML del correo y auto-escape QWeb (`t-out` / `t-esc`) en vistas.
- **Anti-Spoofing (SPF/DMARC):** `email_from` siempre usa dominio propio de AEI; el correo del visitante únicamente se coloca en `reply_to`.
- **Defensa en profundidad contra bots/DoS:** Cloudflare `http_ratelimit` + Traefik `contact-ratelimit` + rate-limit por IP en Odoo + `_verify_request_recaptcha_token('contactus')` + honeypot `website_url`.
- **Pruebas aisladas:** Todas las pruebas corren contra `127.0.0.1:8099` sobre `aei_test` simulando SMTP con `unittest.mock.patch`.

## 5. Criterios de Aceptación

- [x] Pruebas nuevas en `tests/test_contact_hardening.py` fallan antes de implementar (Red: 4 failed, 2 error(s)) y pasan al 100% después (Green: 7/7 + 32/32 en suite de contacto y estáticas).
- [x] Pruebas existentes (`test_account_and_contact.py`, `test_contact_recipient.py`, `test_static_rules.py`) pasan sin regresiones.
- [x] `python3 .github/scripts/structure_gate.py` reporta `0 new violation(s)` y cero advertencias en archivos modificados.
- [x] `infra/apply-cf-security-rules.sh` pasa `bash -n` y `k8s/03-traefik-middleware.yaml` es YAML válido.
- [x] Versión de `addons/aei_website/__manifest__.py` actualizada a `18.0.1.9.0`.
- [x] Backlog (`HU-08`) actualizado con los 6 criterios técnicos en `[x]` y el único criterio externo claramente pendiente.
