# SDD: HU-13 — Pantalla de confirmación real y entrega segura de credenciales

- **Objetivo:** cerrar el último criterio pendiente de `HU-13` (entrega real de correos por Brevo SMTP) y validar de punta a punta en Staging la pantalla de confirmación y el enlace de un solo uso para ver la contraseña. En la misma validación se cierra también el pendiente externo de `HU-08`.
- **Módulos involucrados:** `aei_website`, `odoo_k8s_saas`, `odoo_k8s_saas_subscription`.
- **Estado actual:** **cerrada el `19/12/2026` (10/10 criterios).** Código integrado en `main` (`39b6a93`), desplegado en Staging (`odoo-stg-conf` cambiado de `feat/cloud-portability` a `main`, 5 módulos actualizados con migraciones `18.0.3.6.0` y `18.0.1.16.0`, cola de correos a 5 minutos) y verificado en vivo contra `https://www.aeisoftware.com` y Brevo SMTP real (7/7 pruebas aprobadas).
- **Nota operativa:** replicar la misma configuración de Brevo SMTP en el servidor exclusivo de Producción cuando se ejecute `HU-24` / `HU-22` (Go/No-Go).

---

## 1. Qué ya está listo vs. qué falta para cerrar HU-13

| Componente | Estado | Evidencia |
| :--- | :---: | :--- |
| Pantalla de confirmación construida solo con el pedido, suscripción y ambiente reales (sin compra vuelve al Paso 1) | Listo en código | `addons/aei_website/models/checkout/checkout_done.py`, `test_checkout_done_real.py` |
| Contraseña demo mostrada una sola vez y únicamente en modo `test`; en modo real usa siempre `https://` y nunca muestra contraseña | Listo en código | `checkout_done.py`, `checkout_done.xml` |
| Enlace de un solo uso para entregar la contraseña (vigencia 7 días, token guardado como hash SHA-256, exige sesión de la cuenta dueña, confirmación en dos pasos con `POST` + CSRF y cabecera `Cache-Control: no-store`) | Listo en código | `addons/odoo_k8s_saas/models/provisioning/credentials_link.py`, `addons/odoo_k8s_saas_subscription/controllers/credentials.py`, `test_credentials_link.py`, `test_credentials_page.py` |
| Plantilla «Ambiente en preparación» registrada y plantilla de credenciales con `auto_delete=True` y colores AEI (`#1A2238` / `#6C63FF`) | Listo en código | `mail_template.xml`, `mail_template_data.xml`, migraciones `18.0.3.6.0` y `18.0.1.16.0`, `test_email_branding.py` |
| Activación definitiva de Brevo SMTP y prueba real en bandeja de entrada (Staging) | **Verificado (`19/12/2026`)** | Brevo activo (`test_smtp_connection: OK`), envío real desde `info@aeisoftware.com` de ambos correos (`Instancia en Preparación` y `Credenciales de Acceso` con `auto_delete=True`) y prueba HTTP en vivo de `/checkout?step=done` y `/my/environment/credentials/<token>` en `https://www.aeisoftware.com` |

---

## 2. Plan de ejecución (4 pasos)

### Paso 1 — Completar perfil y activar envío en Brevo
1. Ingresar al panel de Brevo de la cuenta `10755126` y completar los campos pendientes del perfil (solicitados por soporte de Brevo el `18/12/2026`).
2. Confirmar que el correo remitente del dominio autenticado (`aeisoftware.com`) figura habilitado para envío transaccional.

### Paso 2 — Desplegar el código de HU-13 en Staging (`main`)
1. Integrar el Pull Request de `ronald` hacia `main` (contiene `HU-11B`, `HU-12`, `HU-13` y el ajuste de rubro «Otro» de `HU-08`).
2. Actualizar la instancia de Staging (`https://www.aeisoftware.com`) y ejecutar la actualización de módulos (`odoo_k8s_saas`, `odoo_k8s_saas_subscription`, `aei_website`) para aplicar las migraciones `18.0.3.6.0` y `18.0.1.16.0`.
3. Verificar en la configuración de Staging:
   - El servidor de correo saliente (Brevo) responde con conexión exitosa al probarlo (sin error `502 5.7.0`).
   - La dirección pública configurada (`web.base.url`) es `https://www.aeisoftware.com` para que los enlaces del correo apunten al dominio oficial.
   - La tarea programada de envío de correos corre cada 5 minutos.

### Paso 3 — Verificación manual de punta a punta en Staging
Ejecutar la siguiente lista en navegador real y bandeja de correo real:

1. **Verificación de correo comercial (cierra `HU-08`):**
   - Enviar una consulta desde `/contactus` eligiendo un rubro (y opcionalmente probar el campo «Otro»).
   - Confirmar que aparece la pantalla de confirmación y que el correo llega a la bandeja destinataria real.
2. **Acceso directo sin compra (`HU-13`):**
   - Con un usuario autenticado que no tenga compras ni pruebas activas, intentar abrir la pantalla final de confirmación del asistente.
   - Confirmar que el sistema no muestra «Pago confirmado» y redirige al Paso 1.
3. **Pantalla de confirmación tras activar prueba gratuita o compra de prueba (`HU-13`):**
   - Completar el asistente con una cuenta de prueba nueva.
   - Confirmar que la pantalla final muestra el plan real, estado («En prueba» o «Activa»), fecha de vigencia real y enlace al ambiente.
4. **Recepción y contenido de correos reales (`HU-13`):**
   - Confirmar en la bandeja real la llegada de **«Estamos preparando tu sistema AEI»** y **«¡Tu sistema AEI está listo!»**.
   - Verificar que ambos tienen colores y firma de AEI Software, sin menciones a terceros, sin enlaces locales (`localhost`) y sin la contraseña escrita en el cuerpo del correo.
5. **Enlace de un solo uso y borrado del correo (`HU-13`):**
   - Abrir el enlace «Ver mi contraseña» con la sesión del dueño iniciada: el primer paso solo pide confirmación.
   - Presionar «Mostrar mi contraseña»: se visualiza usuario `admin` y la contraseña una única vez.
   - Recargar o abrir nuevamente el mismo enlace: el sistema responde «Este enlace ya no está disponible».
   - Confirmar en el panel interno de Odoo (Correo electrónico → Correos) que el mensaje de credenciales no quedó almacenado tras enviarse.

### Paso 4 — Cierre en el backlog
- Marcar `HU-13` (y `HU-08` si pasó el punto 3.1) como `[x]` en `docs/wiki/HU-OFICIALES/BACKLOG_HISTORIAS_DE_USUARIO_Y_ESTADO_PROYECTO.md` y en Obsidian.
- Dejar registrado que la configuración SMTP equivalente deberá replicarse en el servidor exclusivo de Producción cuando se ejecute `HU-24` / `HU-22`.

---

## 3. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: Entrega real de correos de preparación y credenciales por Brevo en Staging
  Dado que el servidor de correo corporativo (Brevo) está activo en Staging
  Cuando un cliente completa una prueba gratuita de 15 días o una compra de prueba
  Entonces recibe en su bandeja real el correo de preparación y el correo de ambiente listo con identidad AEI
  Y el correo de acceso contiene únicamente un enlace de un solo uso, nunca la contraseña en texto plano
  Y el correo de credenciales se elimina automáticamente de los registros tras ser enviado

Escenario: Consumo único del enlace de credenciales por el dueño de la cuenta
  Dado que el cliente recibió el correo con su enlace de un solo uso
  Cuando abre el enlace con su sesión iniciada y presiona "Mostrar mi contraseña"
  Entonces ve su contraseña una sola vez
  Y si intenta abrir el mismo enlace nuevamente, el sistema le indica que ya no está disponible

Escenario: Acceso directo a la pantalla de confirmación sin compra previa
  Dado que un usuario con sesión iniciada no tiene compras ni pruebas activas
  Cuando intenta abrir directamente la pantalla de confirmación final
  Entonces el sistema no muestra "Pago confirmado" y lo devuelve al Paso 1

Escenario: Formulario de contacto entrega consulta real por correo (cierre conjunto de HU-08)
  Dado que el servidor de correo corporativo está activo en Staging
  Cuando un visitante completa y envía el formulario de contacto con su rubro
  Entonces recibe la confirmación en pantalla y el equipo comercial recibe el correo en su bandeja real
```

---

## 4. Criterios de aceptación para dar por cerrada HU-13

- [x] Perfil de Brevo completado y envío SMTP transaccional funcionando sin error `502 5.7.0` (`19/12/2026`, verificado en Staging).
- [x] Rama `ronald` integrada en `main` (`39b6a93`), Staging corregido de `feat/cloud-portability` a `main`, módulos actualizados (`odoo_k8s_saas` `18.0.3.6.0`, `odoo_k8s_saas_subscription` `18.0.1.16.0`, `payment_qr_ganadero` `18.0.1.2.0`, `saas_security_hardening` `18.0.1.1.0`, `aei_website` `18.0.1.13.0`) y cola de correos fijada cada 5 minutos (`19/12/2026`).
- [x] Prueba en vivo contra `https://www.aeisoftware.com` y Brevo SMTP real aprobada (7/7): sin compra vuelve al Paso 1; compra real muestra plan, HTTPS y oculta contraseña con proveedor `enabled`; enlace sin sesión redirige a login; dueño confirma con `POST` + CSRF y recibe contraseña una sola vez con `Cache-Control: no-store`; segundo acceso devuelve no disponible; ambos correos enviados desde `info@aeisoftware.com` y eliminados automáticamente de `mail.mail` (`19/12/2026`).
- [x] Backlog (`repo` y Obsidian) actualizado con `HU-13` en `[x]` y avance de Brevo reflejado en `HU-08` (`19/12/2026`).

---

## 5. Fuera de alcance

- Aprovisionamiento y configuración SMTP del servidor exclusivo de Producción (`HU-24` y `HU-22`).
- Pruebas reales de pago con el Banco Ganadero (`HU-09` y `HU-10`).
- Instalación de módulos por plan y SIAT dentro del ambiente del cliente (`HU-21`).
- Conexión del asistente Claude MCP (`HU-27`).
