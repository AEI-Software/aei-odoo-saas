---
title: Backlog de la versión 1.1 (futuro) — AEI Software
tags:
  - aei-odoo-saas
  - backlog
  - v1-1
created: 2026-12-19
---

# Versión 1.1 — lo que viene después de salir a producción

> [!warning] Regla
> Nada de este archivo se trabaja hasta que la versión 1.0 esté en producción y con clientes reales. Si se te ocurre algo nuevo, se anota aquí, no en `v1.0`.

## A. Criterios que salieron de la v1.0 (recorte del `19/12/2026`)

| Historia de origen | Criterio | Cuándo conviene retomarlo |
|---|---|---|
| `HU-14` | Ordenar y centralizar los estilos del portal | Al tocar el diseño del portal por otra razón. |
| `HU-15` | Cobro de usuarios adicionales | Cuando haya clientes que pidan más usuarios que su plan. |
| `HU-15` | Que los procesos automáticos escalen con muchos clientes | Cuando pasen de unas decenas de clientes. |
| `HU-16` | Inventario de complementos externos instalados | Después del primer mes en producción. |
| `HU-17` | Botón para que el cliente descargue su respaldo desde el portal | Si soporte recibe muchos pedidos de respaldo. |
| `HU-18` | Pruebas base de todos los módulos propios | Poco a poco, junto con cada cambio. |
| `HU-18` | Chequeos de salud de los servicios | Con las primeras alertas reales. |
| `HU-18` | Una sola fuente de configuración por entorno | Cuando haya más de un entorno de producción. |
| `HU-23` | Documentación de la línea oficial | Ya cubierta por la guía de despliegue de `HU-22`. |
| `HU-24` | Alta disponibilidad y réplica de la base de datos de producción | Cuando haya clientes que lo justifiquen (costo mensual mayor). |
| `HU-25` | Panel de seguimiento de errores | Cuando los registros no alcancen. |
| `HU-25` | Página de estado pública para clientes | Cuando haya más de 10 clientes. |
| `HU-26` | Guía de habilitación fiscal para el cliente | Al activar la emisión SIAT. |
| `HU-26` | Definir cómo factura AEI mientras no tiene SIAT | **Tarea de negocio y contabilidad: debe resolverse antes del lanzamiento**, no después. |

## B. Ideas ya conversadas (sin historia todavía)

- Asistente de AEI dentro del chat interno de Odoo (servicio adicional por cliente: hay que medir la RAM antes).
- Odoo 19 y una base de datos separada por cliente.
- Perfiles de recursos (procesador y RAM) configurables desde Odoo por plan, y crear planes nuevos.
- Más servicios por cliente (cada uno suma RAM al servidor).

## C. Historias completas que ya estaban fuera de la v1.0

Cada historia de la `v1.1` lleva el número de la historia de `v1.0` de la que sale, más una letra (igual que `HU-11` se dividió en `HU-11A`, `HU-11B` y `HU-11C`). Así la `v1.0` queda sin huecos y se ve de dónde viene cada mejora. Las marcadas con **(Técnico)** son tareas internas de desarrollo o rendimiento que QA funcional puede omitir.

| Código | Historia | Extiende | Antes se llamaba |
|---|---|---|---|
| `HU-01B` (Técnico) | Rendimiento del sitio público | `HU-01` (página de inicio) | `HU-22` |
| `HU-06B` | Catálogo de módulos editable por plan | `HU-06` (catálogo de planes) | `HU-16` |
| `HU-11C` | Conciliación diaria de cobros con el Banco Ganadero | `HU-11A` y `HU-11B` | `HU-11C` |
| `HU-18B` (Técnico) | Deuda técnica y modularización | `HU-18` (pruebas y estabilidad) | `HU-23` |
| `HU-21B` | Habilitación fiscal SIAT completa | `HU-21` (ambiente con SIAT preinstalado) | `HU-29` |

---

### HU-01B (Técnico): Rendimiento del sitio público (fuentes, imágenes y consultas repetidas) — (5 horas) *(NUEVA — Prioridad P2)* *(antes `HU-22`; extiende `HU-01`)*

**Como** Visitante que entra desde un celular con conexión limitada,  
**Quiero** que las páginas de AEI Software carguen rápido,  
**Para** no abandonar el sitio antes de ver los planes.

**Criterios de Aceptación:**
- [ ] Las 10 fuentes `.ttf` (1,04 MB) se reemplazan por archivos WOFF2 con el subconjunto latino y se elimina la carga duplicada de fuentes desde Google. *Meta a validar: menos de 300 KB de fuentes.*
- [ ] El logotipo y las imágenes de clientes se optimizan y la franja de clientes carga las imágenes de forma diferida (hoy son 52 etiquetas de imagen por duplicar los logos en pantalla).
- [ ] Los planes se consultan una sola vez por página (hoy `/` y `/pricing` lo hacen dos veces) y el catálogo devuelve copias inmutables.
- [ ] Los observadores de cambios del DOM de `cart_warning.js` solo se activan en la página que los necesita.
- [ ] Se mide el peso y el tiempo de carga antes y después (por ejemplo con Lighthouse) y se documenta la mejora.

**Escenario Gherkin:**
```gherkin
Escenario: La portada carga con menos datos
  Dado que un visitante abre "/" por primera vez desde un celular
  Cuando la página termina de cargar
  Entonces las fuentes pesan menos de 300 KB y las imágenes fuera de pantalla no se descargan hasta que el visitante se acerca a ellas
```

---

### HU-06B: Catálogo de módulos editable y seleccionable por plan desde Odoo — (8 horas) *(Siguiente Sprint — Post-Producción)* *(antes `HU-16`; extiende `HU-06`)*

**Como** Administrador de la plataforma AEI Software,  
**Quiero** administrar el catálogo de módulos y procesos desde el backend de Odoo y seleccionar con casillas individuales qué módulos incluye cada plan SaaS (en lugar de elegir uno de los 3 paquetes fijos de `modules.json`),  
**Para** lanzar nuevos planes comerciales o ajustar ofertas a la carta sin depender de cambios de código ni afectar a clientes con suscripciones vigentes.

**Base ya implementada (`aei_website 18.0.1.6.0`):**
- La pestaña **SaaS Plan** en **Ventas → Productos** ya permite editar textos comerciales, insignia SIAT, `Highlights` 1:1, orden, estilo visual, capacidades (usuarios, GB, soporte) y publicar nuevos planes sin tocar código, seleccionando uno de los 3 niveles de alcance (`Starter / Pro / Advanced`).

**Criterios de Aceptación:**
- [ ] Migrar el catálogo estático `addons/aei_website/data/catalog/modules.json` a modelos persistentes de Odoo (catálogo de módulos y sus procesos/extras), precargando de forma idempotente los 15 módulos actuales sin pérdida de contenido.
- [ ] Agregar vistas y menú en el backend con permisos de acceso (`ir.model.access.csv`) para crear, editar, reordenar o archivar módulos, iconos y procesos desde la interfaz.
- [ ] Incorporar una relación `Many2many` en la pestaña **SaaS Plan** de `product.template` para seleccionar módulo por módulo qué incluye cada plan.
- [ ] Conectar todas las vistas públicas a los registros del catálogo: modales *"Ver módulos y procesos +"* en `/` y `/pricing`, sección `#procesos`, matriz comparativa `/pricing#modulos` y sección `/pricing#reportes`.
- [ ] Aplicar política de **versionado de planes (*grandfathering*)**: nunca desinstalar módulos en clientes existentes al quitar un módulo de una oferta; crear una nueva versión de plan para ventas nuevas y despublicar la versión anterior.
- [ ] *(Extensión opcional de infraestructura)* Permitir definir perfiles de recursos K8s (workers, CPU, RAM) desde la plantilla de suscripción y sincronizar los módulos seleccionados con `install_modules` al aprovisionar nuevos tenants.
- [ ] Invalidar la caché del catálogo al editar un módulo y calcular los planes una sola vez por página (hoy `/` y `/pricing` los consultan dos veces).
- [ ] Cubrir los flujos y reglas estáticas con pruebas automatizadas TDD (`TransactionCase` + `HttpCase`) y aprobar `structure_gate.py`, `flake8` y `bandit`.

**Escenario Gherkin:**
```gherkin
Escenario: Administrador arma un plan nuevo seleccionando módulos individuales desde Odoo
  Dado que el Administrador ingresa a "Ventas > Productos" y crea un nuevo plan SaaS publicado
  Cuando abre la pestaña "SaaS Plan" y selecciona individualmente 6 módulos del catálogo de Odoo
  Y guarda los cambios
  Entonces la portada ("/") y "/pricing" muestran el nuevo plan
  Y al presionar "Ver módulos y procesos +" el modal lista exactamente esos 6 módulos con sus procesos
  Y los clientes con planes anteriores conservan intactos sus módulos y datos sin alteraciones
```

---

### HU-11C: Conciliación diaria de cobros con el Banco Ganadero (Punto 4 v1.17.4) — (7 horas) *(antes parte de HU-11)*

**Como** Administrador financiero,  
**Quiero** consultar y conciliar desde Odoo el resumen de órdenes del día que informa el Banco Ganadero (`/qrcode/transactions`),  
**Para** detectar pagos que el sistema no registró y cuadrar los cobros diarios contra el banco.

**Criterios de Aceptación:**
- [x] Existe el método de consulta de órdenes diarias hacia `/ws-servicio-codigo-qr-empresas/service/v1/qrcode/transactions` (Punto 4) por rango de fechas `startDate` y `endDate` (`ddmmyyyy`). **Hoy ninguna pantalla, tarea ni prueba lo utiliza.**
- [ ] El rango de fechas se valida (formato `ddmmyyyy` y fecha inicial no posterior a la final) antes de llamar al banco.
- [ ] Una acción «Conciliar cobros» en el proveedor de pago (asistente, solo para administración financiera) propone el día de hoy y permite elegir un rango.
- [ ] El resultado se muestra en tres grupos: **coinciden**; **pagados en el banco y pendientes en Odoo** (con acción «Confirmar»); **confirmados en Odoo y ausentes en el banco**. También compara el monto cobrado con el esperado.
- [ ] La conciliación es repetible: confirmar por esta vía es idempotente, deja constancia de su origen y no duplica pedidos, facturas ni instancias.
- [ ] Cubre los pagos que llegan después de la ventana de 24 horas de la tarea programada.
- [ ] Cuando hay diferencias, se avisa al equipo financiero (actividad o correo).
- [ ] Se prueba de extremo a extremo con el banco simulado de HU-20. **Pendiente externo:** certificación contra el ambiente de pruebas del banco cuando entreguen el dato faltante.

**Escenario Gherkin:**
```gherkin
Escenario: El administrador financiero concilia los cobros del día
  Dado que el banco registró 5 pagos hoy y Odoo confirmó 4 de ellos
  Cuando el administrador ejecuta "Conciliar cobros" para el día de hoy
  Entonces ve 4 cobros que coinciden y 1 pagado en el banco y pendiente en Odoo
  Y al presionar "Confirmar" ese cobro queda registrado una sola vez y activa la suscripción del cliente
```

---

### HU-18B (Técnico): Deuda técnica — modularización de los módulos heredados y corrección de dependencias entre capas — (20 horas) *(NUEVA — Post-Producción / `v1.1`)* *(antes `HU-23`; extiende `HU-18`)*

**Como** Equipo de desarrollo de AEI Software,  
**Quiero** que los módulos heredados cumplan las reglas de estructura (archivos pequeños, `models/` en subcarpetas) y respeten la dirección de dependencias,  
**Para** poder mantenerlos sin miedo a romper el cobro, el aprovisionamiento o el ciclo de vida de los clientes.

**Criterios de Aceptación:**
- [ ] `odoo_k8s_saas` deja de usar `sale.subscription` y `subscription_oca` (hoy los referencia sin declararlos como dependencia y falla si se instala solo); ese enlace pasa a `odoo_k8s_saas_subscription`, y la tarea de eliminación de instancias vive en el módulo que la define.
- [ ] Se dividen en archivos de 200 líneas o menos: `saas_instance.py` (644), `sale_subscription.py` (893), `saas_sale.py` (265), `portal.py` (363), `subscription_portal_templates.xml` (681) y `portal_aei.css` (722).
- [ ] Todos los archivos de `models/` pasan a subcarpetas por responsabilidad y la línea base de `structure_gate.py` baja de 76 violaciones a 0.
- [ ] Un único cliente HTTP hacia el aprovisionador (clave obligatoria y comunicación interna cifrada) reemplaza las 18 llamadas dispersas.
- [ ] `portal/` se divide en esquemas, servicios y utilidades (`routers/instances.py` tiene 779 líneas y `manifests.py` 741).
- [ ] Se elimina o activa el código sin uso (`website_sale_guard.py`, vistas vacías, tarea heredada inactiva) y se actualizan `CLAUDE.md`, `AGENTS.md` y las referencias a archivos que ya no existen (`docker-compose.dev.yml`).
- [ ] Cada división se hace con pruebas escritas antes (HU-18) para demostrar que no cambia el comportamiento.

**Escenario Gherkin:**
```gherkin
Escenario: La línea base de estructura queda vacía
  Dado que los módulos heredados fueron divididos en archivos pequeños
  Cuando se ejecuta "python3 .github/scripts/structure_gate.py"
  Entonces no informa violaciones congeladas y todas las pruebas de los módulos siguen en verde
```

---

### HU-21B: Habilitación fiscal SIAT: trámites de AEI y del cliente, servicio SBA y activación de la emisión — (12 horas) *(NUEVA — Post-Producción / `v1.1`)* *(antes `HU-29`; extiende `HU-21`)*

**Como** Cliente boliviano que necesita emitir facturas fiscales desde su ambiente,  
**Quiero** completar mi habilitación fiscal con el acompañamiento de AEI y activar la emisión de facturas SIAT en el módulo que ya tengo instalado,  
**Para** facturar legalmente desde mi Odoo sin contratar otro sistema.

**Contexto:** `v1.0` instala el módulo `aei-l10n-bo` en cada ambiente pero queda inactivo (`HU-21`). Activarlo requiere **trámites de gestión fiscal en Bolivia, tanto de AEI como de cada cliente**, y un servicio de facturación (SBA) que debe correr en el clúster.

**Evidencia verificada (09/12/2026):** según la documentación de la rama `feat/cloud-portability`, la emisión se delega en un servicio **SBA** (en esa rama: `infra/sba-piloto`); cada ambiente necesita `l10n_bo_core.service_url` y parámetros SIAT, **no se automatizan en el primer arranque** y cada cliente requiere un alta de emisor.

**Criterios de Aceptación:**
- [ ] Con el contador o gestor fiscal de AEI se identifican los trámites ante el SIN que debe hacer AEI (como proveedor del sistema) y los que debe hacer cada cliente (como emisor), con documentos, plazos y costos, y se publican en una guía simple para el cliente.
- [ ] AEI completa los trámites que le corresponden y deja constancia de su estado.
- [ ] El servicio SBA corre en producción con su propia base de datos, respaldo y una red accesible solo desde los ambientes de clientes.
- [ ] Existe un procedimiento de activación por cliente, automatizado o documentado para el operador: alta del emisor, `l10n_bo_core.service_url`, parámetros SIAT y verificación en el ambiente de pruebas del SIN antes de pasar a producción.
- [ ] Cada ambiente muestra su estado de habilitación («inactivo», «en trámite» o «activo») y el equipo puede consultarlo.
- [ ] Cuando un cliente queda activo, el sitio y los términos pueden afirmar la facturación incluida con ese alcance (`HU-26`).
- [ ] Prueba de extremo a extremo: un cliente habilitado emite una factura desde su ambiente y queda registrada con su código de autorización.

**Escenario Gherkin:**
```gherkin
Escenario: Un cliente con su habilitación fiscal completa emite su primera factura SIAT
  Dado que el servicio SBA de producción está en marcha y el emisor del cliente fue dado de alta
  Cuando el operador activa la emisión en el ambiente del cliente y el cliente emite su primera factura
  Entonces la factura se envía al SBA con la configuración fiscal del cliente y queda registrada con su código de autorización
```
