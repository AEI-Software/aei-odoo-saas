# Manual Funcional de Configuración en Odoo (`HU-01` a `HU-05` y `HU-02B`)

Guía práctica por pantallas del panel interno de Odoo para dejar operativa toda la experiencia comercial de AEI Software: página de inicio (`/`), página de planes y precios (`/pricing`), modales y comparativa de módulos, anuncio de MCP con Claude y asistente de contratación en 3 pasos (`/checkout`).

> [!note]- Alcance de este manual
> - Cubre todas las configuraciones funcionales necesarias para **`HU-01`**, **`HU-02`**, **`HU-02B`**, **`HU-03`**, **`HU-04`** y **`HU-05`**.
> - Corresponde a `aei_website` `18.0.1.12.0` y `payment_qr_ganadero`.
> - No requiere terminal ni edición de código: todo se administra desde el navegador con usuario administrador de Odoo.

---

## Ruta rápida de puesta a punto (10 minutos)

Antes de abrir el sitio al público o iniciar pruebas, confirma estos 7 puntos en orden:

- [ ] **1. Canales públicos:** *Ajustes → Sitio web* — WhatsApp, horario, ubicación y correo de consultas configurados.
- [ ] **2. Planes publicados:** *Ventas → Productos* (filtro **Landing plans**) — Starter, Pro y Advanced con estado *Shown on the landing page and /pricing*.
- [ ] **3. Distintivo MCP con Claude (`HU-02B`):** en la pestaña *SaaS Plan* de cada producto — texto y encendido/apagado según estado de `HU-31`.
- [ ] **4. Descuento anual y cupón (`HU-03` / `HU-05`):** *Ajustes → Sitio web* — porcentaje anual (`20`), código de cupón (`AEI10`), porcentaje (`10`) y fecha límite opcional.
- [ ] **5. Moneda Bolivianos (`BOB`):** *Contabilidad → Configuración → Monedas* — moneda `BOB` activa y una lista de precios en `BOB`.
- [ ] **6. Registro libre y facturación automática:** activos por defecto al instalar `aei_website` (verificar si alguien los desactivó).
- [ ] **7. Proveedor QR Banco Ganadero (`HU-05` Paso 3):** *Proveedores de pago* — en **Prueba** (para QA/demo) o **Habilitado** (producción con credenciales reales).

---

## 1. Identidad del sitio, pie de página y registro público (`HU-01`, `HU-05`)

**Ruta en Odoo:** *Ajustes → Sitio web → bloque Información del sitio web*.

| Campo en pantalla | Valor por defecto | Dónde se refleja |
|---|---|---|
| **Contact form recipient** | `ebendek@ribentek.com` | Buzón que recibe consultas (admite varios correos separados por coma). |
| **WhatsApp number** | `+591 78081947` | Pie de página de todo el sitio y enlace automático `wa.me`. |
| **Google Maps URL** | Enlace oficina Santa Cruz | Enlace *Ver ubicación* del pie de página. |
| **Business days** | `Lunes a viernes` | Horario visible en el pie de página. |
| **Business hours** | `08:30 a 18:00` | Horario visible en el pie de página. |

> [!warning] Regla crítica sobre la página de inicio (`/`)
> **Nunca edites la portada ni `/pricing` usando el botón «Editar» del constructor visual de Odoo.** El diseño, los estilos y las animaciones viven versionados en el módulo; editar la portada desde el navegador guarda una copia en la base de datos que puede romper el diseño en futuras actualizaciones.

**Registro público (Paso 1 de `/checkout`):** al instalar o actualizar `aei_website`, el sistema habilita automáticamente el registro libre de clientes (*Cuenta de cliente: Registro libre / B2C*) para que cualquier visitante pueda crear su cuenta en el Paso 1 sin invitación previa.

---

## 2. Planes, capacidades, comparativa y distintivo MCP (`HU-02`, `HU-02B`, `HU-04`)

**Ruta en Odoo:** *Ventas → Productos → Productos*.
Usa el filtro de búsqueda **«Landing plans»** (o activa la columna opcional **Landing plan**) para listar únicamente los planes del sitio web.

### 2.1. Condiciones para que un plan aparezca en `/` y `/pricing`

En la pestaña **«SaaS Plan»** de cada producto existe el campo automático **Landing status**. Si dice *Shown on the landing page and /pricing*, el plan está visible; si dice *Hidden: ...*, te indica exactamente cuál de estas 7 condiciones falta:

1. Producto activo (no archivado).
2. Casilla **Puede ser vendido** activada.
3. Casilla **Suscribible** activada.
4. Categoría del producto igual a **AEI Software SaaS** (`Odoo-SaaS`).
5. **Plantilla de suscripción** asignada (define usuarios, GB y horas de soporte).
6. **Publicado en el sitio web** activado.
7. Casilla **Show on website plans** activada dentro de la pestaña *SaaS Plan*.

### 2.2. Campos de la pestaña «SaaS Plan»

| Sección | Campo | Qué controla en el sitio público |
|---|---|---|
| **Website** | `Show on website plans` | Muestra u oculta el plan en `/` y `/pricing`. |
| | `Display order` | Orden de izquierda a derecha (`10` Starter, `20` Pro, `30` Advanced). |
| | `Card style` | Estilo visual: *Normal* (Starter), *Featured* (Pro) o *Star plan* (tarjeta oscura de Advanced). |
| | `Module scope` | Módulos que se listan dentro del modal «Ver módulos y procesos +» (`Starter`, `Pro` o `Advanced`). |
| **Capacities** | `Included users`, `Storage (GB)`, `Support hours / month`, `Price per extra user` | Se editan aquí y se guardan directo en la plantilla de suscripción vinculada; actualizan tarjetas, modales y `/checkout`. |
| **Plan card** | `Ribbon text`, `Symbol`, `Headline`, `Card description`, `Scope line` | Cabecera, subtítulo y descripción de la tarjeta del plan. |
| | `Invoicing badge title` / `subtitle` | Insignia de facturación electrónica en tarjeta y modal. |
| | `Show Claude MCP badge` (`HU-02B`) | Activa u oculta el distintivo **MCP con Claude** en la tarjeta y el modal de este plan. |
| | `Claude MCP badge title` / `subtitle` | Por defecto: *«MCP con Claude incluido»* / *«Desde tu celular o laptop · Permisos por rol»*. Editable sin código (por ejemplo, para cambiar a *«Próximamente»* antes de activar `HU-31`). |
| | `Highlights` | Lista de viñetas de la tarjeta: **una línea por viñeta**, renderizada 1:1 sin líneas ocultas. |

### 2.3. Valores iniciales de los 3 planes de lanzamiento

| Plan | Precio mensual | Usuarios | Almacenamiento | Soporte / mes | Reportes | Estilo |
|---|---:|---:|---:|---:|---:|---|
| **Starter** | Bs 349 | 3 | 10 GB | 2 h | 7 base | Normal |
| **Pro** | Bs 649 | 10 | 20 GB | 5 h | 15 (7 + 8) | Featured |
| **Advanced** | Bs 1.290 | 50 | 50 GB | 10 h | 15 (7 + 8) | Star plan (oscuro) |

> [!tip] Las ediciones manuales no se pierden al actualizar
> Al actualizar el módulo `aei_website`, los textos por defecto solo se rellenan si el campo está vacío. Cualquier precio, capacidad o texto que modifiques desde *Productos* se conserva.

---

## 3. Descuento anual y cupones promocionales (`HU-03`, `HU-05`)

**Ruta en Odoo:** *Ajustes → Sitio web → bloque Información del sitio web*.

| Campo en pantalla | Por defecto | Regla funcional |
|---|---|---|
| **Annual billing discount (%)** | `20` | Porcentaje entre `0` y `90`. Actualiza automáticamente la barra Mensual/Anual, los ahorros de `/` y `/pricing`, y el total anual de `/checkout`. |
| **Checkout coupon code** | `AEI10` | Código aceptado en `/checkout` (letras, números, `-` o `_`). **Déjalo vacío para ocultar completamente la caja de cupón en `/checkout`.** |
| **Checkout coupon discount (%)** | `10` | Descuento adicional sobre el primer periodo (`0` a `90`). Si se pone en `0`, también oculta la caja de cupón. |
| **Checkout coupon expiration date** | *(vacío)* | Fecha límite opcional en formato `AAAA-MM-DD` (ejemplo: `2026-12-31`), evaluada en **hora de Bolivia (UTC-4)**. Si la fecha ya pasó o tiene formato inválido, el cupón se rechaza como vencido. |

---

## 4. Moneda Bolivianos (`BOB`), lista de precios y facturación automática (`HU-02`, `HU-03`, `HU-05`)

1. **Activar moneda `BOB`:** ve a *Contabilidad → Configuración → Monedas*, busca **BOB** (Boliviano) y confirma que esté **Activa**. Sin `BOB` activa, Odoo bloquea la validación de pagos y facturas generados desde `/checkout`.
2. **Lista de precios en Bolivianos:** en *Ventas → Productos → Listas de precios*, confirma que exista al menos una lista de precios con moneda **BOB**. El asistente `/checkout` la asigna automáticamente al pedido borrador de cada cliente.
3. **Facturación automática:** en *Ajustes → Ventas → Facturación*, verifica que **Facturación automática** esté activada (el módulo la activa por defecto). Es necesaria para que los pagos confirmados emitan la factura automáticamente.

---

## 5. Proveedor de pago QR para el Paso 3 de `/checkout` (`HU-05`)

**Ruta en Odoo:** *Sitio web (o Contabilidad) → Configuración → Proveedores de pago → QR Banco Ganadero*.

| Modo del proveedor | Cuándo usarlo | Comportamiento en `/checkout` Paso 3 |
|---|---|---|
| **Prueba (`test`)** | Desarrollo, QA y demostraciones | Muestra aviso **MODO SIMULADO**, emite QR de demostración y habilita el botón **Simular pago desde mi banco** sin mover dinero real. Permite elegir el escenario en el campo *Escenario* (`Simulador del banco`). |
| **Habilitado (`enabled`)** | Producción real | Exige completar *URL Base API*, *API Key*, *Cabecera API Key* (`X-Api-Key`), *Usuario API*, *Contraseña API* y *Referencia de Cuenta*. Bloquea cualquier simulación manual desde el navegador. |

> [!tip] Pruebas rápidas sin afectar pedidos de clientes
> Dentro del proveedor, el grupo **Diagnóstico con el Banco** incluye los botones **Probar conexión** y **Generar QR de prueba** para validar credenciales antes de pasar a producción.

---

## 6. Datos del cliente guardados desde el Paso 2 (`HU-05`)

**Ruta en Odoo:** *Contactos*.

Al completar el Paso 2 (*«02 / TU EMPRESA»*) en `/checkout`, Odoo guarda en la ficha del contacto:
- **Nombre de empresa**, **NIT / documento**, **Teléfono**, **Ciudad** y **País** (*Bolivia*).
- **Tipo de cuenta AEI** (*Empresa* o *Persona / profesional independiente*) y **Actividad comercial AEI** (*Comercial*, *Industrial* o *Servicios*), visibles justo debajo del campo NIT en la ficha del contacto y reutilizados automáticamente si el cliente regresa al asistente en otra sesión.

---

## Checklist de verificación rápida en el navegador

Después de ajustar la configuración, recorre estos 5 puntos en una ventana de incógnito:

- [ ] **`/` (Portada):** los 3 planes muestran precios en `Bs`, el distintivo **MCP con Claude** (si está activo) y el botón *Ver módulos y procesos +* abre el detalle de cada plan.
- [ ] **Selector Mensual / Anual:** al presionar *Anual (−20%)*, Starter muestra `279,20 / mes`, `Bs 3.350,40 facturados al año` y `Ahorras Bs 837,60 al año`, y al volver a *Mensual* regresa a `349` sin recargar.
- [ ] **`/pricing`:** los filtros (*Todos*, *Finanzas*, *Operación*, *Plataforma*) filtran la tabla de 17 alcances, y `#reportes` lista 7 reportes de Starter y 8 adicionales de Pro/Advanced.
- [ ] **Redirección desde `/shop/cart`:** elegir un plan lleva directo a `/checkout` con el encabezado propio de AEI (sin la barra genérica de Odoo).
- [ ] **`/checkout` (3 pasos):** recargar el Paso 3 no duplica pedidos; aplicar el cupón configurado descuenta el porcentaje esperado; en modo *Prueba*, tanto los 15 días gratis como el pago QR simulado completan hasta la pantalla de confirmación.

---

## Problemas frecuentes y solución rápida

| Síntoma | Causa más común | Cómo resolverlo |
|---|---|---|
| Un plan no aparece en `/` o `/pricing` | Falta alguna de las 7 condiciones del producto | Abre el producto → pestaña *SaaS Plan* → lee el campo **Landing status**; indica exactamente qué activar. |
| La caja de cupón no se muestra en `/checkout` | El código está vacío o el porcentaje está en `0` | *Ajustes → Sitio web* → carga *Checkout coupon code* y un porcentaje mayor a `0`. |
| Un cupón vigente dice que venció | Fecha mal escrita o vencida en hora Bolivia | Usa formato exacto `AAAA-MM-DD` (ejemplo `2026-12-31`) en *Checkout coupon expiration date*. |
| Error de moneda inactiva al confirmar pago | Moneda `BOB` desactivada | *Contabilidad → Configuración → Monedas* → activar **BOB**. |
| No aparece el botón *Simular pago* en Paso 3 | El proveedor `QR Banco Ganadero` no está en modo *Prueba* (o la variable de producción bloquea simulación) | Cambia el proveedor a estado **Prueba** en entornos de staging/local. |
| Quiero ocultar o cambiar el texto de MCP sin esperar un despliegue | Texto configurable por producto (`HU-02B`) | *Ventas → Productos → pestaña SaaS Plan* → desmarca *Show Claude MCP badge* o edita título/subtítulo. |
