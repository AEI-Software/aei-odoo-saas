# SDD: Recorte de alcance para salir con la primera versión (v1.0)

- **Objetivo:** salir a producción el `08/01/2027` con lo mínimo que permite vender, cobrar, entregar el sistema al cliente y operarlo con seguridad. **El conector MCP con Claude (`HU-27`) entra completo.**
- **Estado:** **aprobado y aplicado el `19/12/2026`.** Las 4 decisiones quedaron con la recomendación: producción sin alta disponibilidad, SIAT inactivo con plazo `30/12`, cancelación al fin del período pagado y sin usuarios adicionales.
- **Regla de este recorte:** si algo se puede hacer después de tener clientes reales, sale de `v1.0` y se guarda en `BACKLOG_V1_1_FUTURO`. No se borra nada, y no se agrega nada nuevo.
- **Numeración:** los números de historia de este documento ya están actualizados a la numeración del `21/12/2026` (`v1.0` sin huecos; las de `v1.1` con letra). La tabla «antes → ahora» está en la Parte 3 del backlog oficial.

---

## 1. Qué incluye la primera versión (en una frase)

> Un cliente entra al sitio, elige un plan, paga por QR (o prueba 15 días), recibe su sistema propio con Claude conectado, y si no paga la renovación se le suspende y se le reactiva al pagar. Sus datos tienen respaldo, la plataforma está protegida y el equipo se entera si algo falla.

## 2. Estado actual

| | Historias | Horas |
|---|---:|---:|
| Cerradas | 10 (`HU-01` a `HU-07`, `HU-11A`, `HU-11B`, `HU-12`) | 65 h |
| Con trabajo pendiente | 19 (5 de ellas solo esperan a terceros: `HU-02B`, `HU-08`, `HU-09`, `HU-10`, `HU-13`) | 182 h |
| **Total `v1.0`** | **29** | **247 h** |

**Esperan a terceros, no a nosotros:** Brevo (prueba real de correo) para `HU-08` y `HU-13`; datos de GanaNet del Gerente (3 valores) para `HU-09` y `HU-10`; tu revisión visual en Chrome para `HU-02B`.

## 3. Propuesta historia por historia

| Historia | Hoy | Propuesta | Horas |
|---|---|---|---|
| **`HU-14`** Portal con marca AEI | 2 pendientes | Dejar solo «tarjetas del portal con los colores de AEI». Mover «ordenar y centralizar estilos» a después (es orden interno, el cliente no lo ve). | 8 → 8 |
| **`HU-15`** Mora, suspensión y reactivación | 8 pendientes | **Se queda lo esencial (4):** control real de mora, plazo de gracia, reactivar al pagar, cierre/cancelación correcto. **Sale:** cobro de usuarios adicionales, escala con muchos clientes. La prueba completa se junta con `HU-22`. | 14 → 9 |
| **`HU-16`** Protección de la plataforma | 12 pendientes | **Se queda casi todo.** Se fusionan los criterios parecidos (claves y errores en uno, permisos del panel y acciones críticas en otro): de 12 pasan a 8. Incluye nombres reservados, separar pruebas de producción, aislamiento entre clientes, retirar el banco viejo (Mercantil), **cambiar las claves que quedaron expuestas en el repositorio público**, límite de intentos y la prueba de que un cliente no ve datos de otro. **Sale solo:** el inventario de complementos externos. | 20 → 16 |
| **`HU-17`** Respaldos | 7 pendientes | **Se queda (5):** respaldo real de archivos, fallas visibles, incluye suspendidos, copia fuera del servidor y cifrada, primer simulacro de restauración. **Sale:** botón para que el cliente descargue su respaldo (la alerta de falla pasa a `HU-25`). | 10 → 8 |
| **`HU-18`** Pruebas automáticas y estabilidad | 8 pendientes | **Se queda (5):** pruebas automáticas en cada cambio, chequeos de seguridad, la prueba de precios que hoy falla debe pasar, límite de conexiones a la base de datos por cliente (para que uno no sature a los demás), la limpieza de bases nunca toca las del sistema. **Sale:** pruebas base para todos los módulos propios, chequeos de salud de los servicios y una sola fuente de configuración por entorno. | 14 → 7 |
| **`HU-19`** Marca blanca y términos legales | 3 pendientes | Los correos con colores AEI ya están. Quedan: **texto legal aprobado por ti o tu asesor** y revisar pantallas residuales en español. | 10 → 10 |
| **`HU-20`** Banco simulado | 1 pendiente | Revisar si las pruebas de `HU-11A` ya cubren «QR anulado» y «sesión vencida». Si sí, se cierra sin trabajo nuevo. | 7 → 7 |
| **`HU-21`** Ambiente listo con módulos del plan | 8 pendientes | **Ver decisión 2.** Se mantienen los módulos por plan y el idioma español de Bolivia. | 10 → 10 (o 4) |
| **`HU-22`** Certificación y pase a producción | 7 pendientes | Se queda igual. Incluye la prueba real de mora y la conexión real con Claude. | 6 → 6 |
| **`HU-23`** Una sola versión oficial | 5 pendientes | **Se queda (3):** unir las ramas sin perder cambios, archivar la rama experimental, probar en pruebas. Su ratificación del alcance queda cubierta por este SDD. | 6 → 4 |
| **`HU-24`** Entorno de producción | 8 pendientes | **Ver decisión 1.** | 20 → 10 |
| **`HU-25`** Operación del lanzamiento | 6 pendientes | **Se queda (3):** alertas por correo (respaldo, ambiente con errores, disco), verificación automática al crear un ambiente, guía corta de incidentes. **Sale:** página de estado pública, panel de errores. Las condiciones de soporte se publican junto a los términos de `HU-19`. | 12 → 5 |
| **`HU-26`** Promesa comercial sobre SIAT | 8 pendientes | **Se queda (4):** mensaje oficial aprobado, textos del sitio y de WhatsApp, contratos y términos, ajuste de las pruebas. **Sale:** guía de habilitación para el cliente y definir cómo factura AEI mientras tanto. | 4 → 3 |
| **`HU-27`** MCP con Claude | 6 pendientes | **Se queda completa.** Es la única historia que no se toca. | 6 → 6 |

**Resultado:** las historias pendientes pasan de **122 h a ~84 h (−38 h)**. El total de `v1.0` pasa de **247 h a ~209 h**. Con la opción B de la decisión 2, ~203 h.

## 3.1 Lista exacta de lo que sale (y qué se pierde)

**Ninguna historia se descarta completa.** Las 14 siguen en `v1.0`. Lo que sale son criterios sueltos. (Las 5 historias que ya salieron antes — `HU-11C`, `HU-06B`, `HU-01B`, `HU-18B`, `HU-21B` — no cuentan aquí.)

| Historia | Criterio que sale | Qué se pierde en `v1.0` |
|---|---|---|
| `HU-14` | Ordenar y centralizar los estilos del portal | Nada visible: es orden interno. |
| `HU-15` | Cobro de usuarios adicionales | Nadie paga por usuario extra. **Ojo:** nada impide que un cliente cree más usuarios de los de su plan; se controla a mano. |
| `HU-15` | Que los procesos automáticos escalen con muchos clientes | Con pocos clientes no se nota; se mide después. |
| `HU-16` | Inventario de complementos externos | Un documento. El riesgo real está cubierto por las otras pruebas. |
| `HU-17` | Botón para que el cliente descargue su respaldo | El cliente pide el respaldo a soporte. Los respaldos sí existen. |
| `HU-18` | Pruebas base de todos los módulos propios | Menos red de seguridad en módulos con pocas pruebas. |
| `HU-18` | Chequeos de salud de los servicios | Sin reinicio automático fino; se vigila con las alertas de `HU-25`. |
| `HU-18` | Una sola fuente de configuración por entorno | Riesgo de diferencias entre pruebas y producción; se cubre con la lista Go / No-Go de `HU-22`. |
| `HU-23` | Ratificación por escrito del alcance | Queda cubierta al aprobar este SDD. |
| `HU-23` | Documentación de la línea oficial | Se une a la guía de despliegue de `HU-22`. |
| `HU-25` | Panel de seguimiento de errores | Los errores se ven en los registros. |
| `HU-25` | Página de estado pública | Los avisos a clientes van por correo o WhatsApp. |
| `HU-26` | Guía de habilitación fiscal para el cliente | Se explica por soporte. |
| `HU-26` | Definir cómo factura AEI mientras no tiene SIAT | **No desaparece:** sigue siendo una tarea de negocio y contable fuera del sistema, con fecha antes del lanzamiento. |

**Se mueven, no se pierden:** la alerta de respaldo fallido (de `HU-17` a `HU-25`), la prueba completa de mora (de `HU-15` a `HU-22`) y las condiciones de soporte (de `HU-25` a los términos de `HU-19`).

**Se debilitan según decisión:** con la opción A de producción, `HU-24` ya no pide réplica de la base de datos ni alta disponibilidad. Con la opción B de SIAT, `HU-21` deja de pedir el módulo SIAT instalado.

## 4. Decisiones que necesito de ti

| # | Decisión | Mi recomendación |
|---|---|---|
| **1** | **Entorno de producción.** (A) Un servidor propio solo para producción, sin alta disponibilidad, con respaldos fuera del servidor. (B) Completo, con réplica de base de datos y varios servidores. | **A.** Se puede crecer a B cuando haya clientes. Ahorra ~10 h y cuesta menos al mes. El riesgo es que si cae el servidor, el servicio se corta hasta restaurar: por eso los respaldos (`HU-17`) son obligatorios. |
| **2** | **Facturación SIAT.** (A) Instalar el módulo inactivo en cada ambiente (tu decisión del 09/12). (B) No instalarlo en `v1.0` y solo prometer «SIAT en habilitación». | **A con plazo:** si el paquete pasa la prueba antes del `30/12`, se queda; si no, se pasa a B sin atrasar el lanzamiento. Con B hay que ajustar los textos de `HU-26`. |
| **3** | **Cancelación.** ¿El servicio sigue hasta el fin del período pagado o se suspende de inmediato? | **Sigue hasta el fin del período pagado.** Es lo que ya dice el contrato (punto 9) y es lo más justo. |
| **4** | **Usuarios adicionales.** ¿Se vende «usuario extra» en `v1.0`? | **No.** Si el cliente necesita más usuarios, sube de plan. Sin cobro por usuario extra se evita la parte más compleja de `HU-15`. |

**Pendiente tuyo (no es una decisión, es una fecha):** el texto legal de Términos y Privacidad debe estar aprobado antes del `05/01`.

## 5. Qué se hace si apruebas

1. **Reescribir** las 14 historias pendientes en lenguaje de negocio: una oración por criterio, con la parte técnica solo en la nota plegable.
2. **Mover** lo que sale a `BACKLOG_V1_1_FUTURO` (sin borrarlo).
3. **Quitar** la marca `v1.0*`: queda `v1.0` con el alcance ya reducido.
4. **Recalcular** horas y subtotales, y dejar el repositorio y Obsidian idénticos.
5. **No tocar** las historias cerradas ni el código.

## 6. Orden de trabajo propuesto hasta el `08/01`

| Fechas | Qué se hace | Por qué primero |
|---|---|---|
| `20–23/12` | Aprobar este SDD. Pruebas reales de Brevo y GanaNet. Cerrar `HU-20`, `HU-14`, `HU-19`. Cambiar claves expuestas (`HU-16`). | Lo barato y lo que desbloquea a otros. |
| `26–31/12` | `HU-23` (unir ramas), `HU-24` (servidor de producción), `HU-17` (respaldos), **`HU-27` (MCP) y `HU-21` (paquete del cliente)**. | El servidor y el MCP son lo más incierto: si algo falla, hay que saberlo pronto. |
| `02–05/01` | `HU-15` (mora), `HU-16`, `HU-25`, `HU-18`, `HU-26`. | Lo que depende de que ya exista el servidor. |
| `06–07/01` | `HU-22`: las 7 pruebas integrales y la firma Go / No-Go. | Cierre. |
| `08/01` | Lanzamiento con 3 a 5 clientes acompañados. | |

> [!warning] Margen casi nulo
> Son ~84 h de trabajo en ~12 días hábiles, con feriados de fin de año. Si algo se atrasa, propongo **mover la fecha, no meter más alcance ni quitar seguridad**.

## 7. Cómo sabremos que esta actualización quedó bien

- [x] No queda ninguna historia con `v1.0*`.
- [x] Cada historia pendiente tiene como máximo 8 criterios, una oración cada uno y en lenguaje de negocio.
- [x] Todo lo que salió está en `BACKLOG_V1_1_FUTURO`, con su historia y su motivo.
- [x] Las horas y subtotales cuadran con la tabla de este documento.
- [x] El backlog del repositorio y el de Obsidian dicen lo mismo.
- [x] `HU-27` (MCP con Claude) sigue completa y sin cambios.

## 8. Cambios que se hicieron al aplicarlo

- La prueba de Claude (`HU-27`) se sumó a las pruebas integrales de `HU-22` (ahora son 8) y la prueba completa de mora quedó ahí.
- `HU-02B` pasa a cerrada: la revisión visual la marcaste tú en Obsidian.
- Resultado: **29 historias, 209 h** (67 h cerradas, 71 h parciales, 71 h sin iniciar).

## 9. Fuera de este SDD

Código, pruebas, servidores, y cualquier historia nueva. Si se te ocurre algo más para `v1.0`, se anota en `BACKLOG_V1_1_FUTURO`.
