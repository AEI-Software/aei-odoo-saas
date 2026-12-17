# SDD: Anuncio de integración MCP con Claude en cada plan del sitio público

- **Módulo:** `addons/aei_website` (versión `18.0.1.10.0` → `18.0.1.11.0`).
- **Relación con backlog:** acompaña la propuesta comercial de `HU-31` (Opción A: conexión MCP con Claude con permisos por rol incluida en los 3 planes y en la prueba de 15 días), respetando `HU-02`, `HU-06` (edición desde Productos) y `HU-20` (marca blanca).
- **Estado:** implementada en `aei_website` `18.0.1.11.0` (pendiente solo verificación visual en navegador y alinear despliegue con `HU-31`).

## Objetivo

Mostrar de forma clara y visible en cada servicio/plan publicado (`Starter`, `Pro` y `Advanced`) —tanto en la landing page (`/`) como en `/pricing`— que la suscripción incluye la conexión segura por MCP con Claude y control de permisos por rol, manteniendo la configuración editable desde Odoo (`Ventas → Productos`) y sin romper el contrato 1:1 de la lista de características (`aei_plan_highlights`).

## Superficies afectadas

| Superficie | Archivos | Cambio propuesto |
|---|---|---|
| Tarjeta de plan (`/` y `/pricing`) | `views/home/plan_card.xml`, `views/layout.xml` | Agregar badge compacto `aei-mcp-badge` debajo del badge de facturación en cada plan que tenga MCP habilitado. |
| Modal de detalle por plan | `views/home/plan_dialogs.xml` | Mostrar el mismo badge MCP y el bloque de procesos del módulo `mcp_claude` (nivel 0). |
| Matriz comparativa (`/pricing#modulos`) | `data/catalog/modules.json`, `models/catalog/website_catalog.py` | Agregar el módulo `mcp_claude` (grupo `platform`, nivel `0` = incluido en los 3 planes). La tabla pasa de 16 a 17 alcances. |
| Franja común en `/pricing#planes` | `views/pricing/pricing_page.xml` | Agregar el check «MCP con Claude» junto a «Instancia privada», «Facturación SIAT*», «Roles y contador» y «Respaldos y exportación». |
| Configuración editable por producto | `models/plans/plan_fields.py`, `plan_copy.py`, `plan_seed.py`, `product_template.py`, `views/plans/product_plan_form.xml` | Campos `aei_plan_mcp_enabled` (por defecto `True`), `aei_plan_mcp_title` y `aei_plan_mcp_subtitle`, con seed idempotente y no destructivo. |
| Estilos CSS | `static/src/css/tokens.css`, `foundation/components/badges.css`, `refinements/components/badges.css` | Estilos `.aei-mcp-badge` (versión clara para Starter/Pro y variante de alto contraste dentro de `.aei-plan-star` para Advanced, responsivo en móvil). |

## Escenarios (Given / When / Then)

### E1 — Anuncio visible en cada plan publicado (`/` y `/pricing`)
- **Dado** que los planes `Starter`, `Pro` y `Advanced` están publicados con la opción MCP habilitada,
- **Cuando** un visitante abre `/` o `/pricing`,
- **Entonces** cada tarjeta de plan (`[data-plan-card]`) muestra el badge de MCP con Claude con su título y subtítulo configurados (ej. «MCP con Claude incluido» / «Desde tu celular o laptop · Permisos por rol»),
- **Y** el bloque conserva contraste legible en tarjetas claras (`Starter`, `Pro`) y en la tarjeta oscura (`Advanced`, `.aei-plan-star`).

### E2 — Control y edición desde el formulario de producto (`HU-06`)
- **Dado** un administrador en `Ventas → Productos → pestaña SaaS Plan`,
- **Cuando** edita el título/subtítulo del anuncio MCP o desactiva `aei_plan_mcp_enabled` en un plan,
- **Entonces** la tarjeta y el modal de ese plan reflejan el cambio inmediatamente (o dejan de mostrar el badge si se desactivó),
- **Y** la lista `aei_plan_highlights` sigue renderizándose 1:1 sin líneas ocultas agregadas por código.

### E3 — Alcance detallado en modales y comparativa de `/pricing`
- **Dado** que el catálogo incluye el módulo `mcp_claude` con `level: 0` y grupo `platform`,
- **Cuando** el visitante abre «Ver módulos y procesos +» de cualquier plan o filtra por «Plataforma» en `/pricing#modulos`,
- **Entonces** ve el alcance de conexión MCP con Claude (roles «Solo lectura», «Lectura y escritura» y «Administrador IA», y bloqueo automático de acciones críticas) marcado como incluido (`✓`) en Starter, Pro y Advanced.

### E4 — Seed idempotente en bases existentes
- **Dado** una base de datos donde el equipo comercial ya personalizó el texto MCP de un plan,
- **Cuando** se actualiza el módulo `aei_website`,
- **Entonces** el seed llena únicamente los campos vacíos y nunca sobrescribe textos ya editados.

### E5 — Marca blanca, reglas estáticas y estructura
- **Dado** el código y las vistas actualizadas de `aei_website`,
- **Cuando** se ejecutan `test_branding_guard.py`, `test_static_rules.py` y `python3 .github/scripts/structure_gate.py`,
- **Entonces** no aparece ninguna mención visible a `Odoo` ni `Mercantil`, todas las clases CSS nuevas usan prefijo `aei-` (sin Bootstrap), no hay uso de `innerHTML`/`outerHTML`, y el gate reporta 0 violaciones nuevas (todos los archivos ≤ 200 líneas).

## Criterios de aceptación

- [ ] Cada tarjeta de plan (`Starter`, `Pro`, `Advanced`) en `/` y `/pricing` muestra el anuncio de MCP con Claude mediante un componente reutilizable (`aei_website.mcp_badge`), editable por producto.
- [ ] El formulario de producto (`SaaS Plan`) expone `aei_plan_mcp_enabled`, `aei_plan_mcp_title` y `aei_plan_mcp_subtitle`, y `aei_plan_highlights` conserva su renderizado 1:1 sin líneas implícitas.
- [ ] El modal «Ver módulos y procesos +» de cada plan y la tabla comparativa de `/pricing#modulos` muestran la fila de integración MCP con Claude en los 3 planes.
- [ ] La franja común de `/pricing#planes` incluye el check de MCP con Claude.
- [ ] El copy público está en español neutro/Bolivia y nunca menciona marcas restringidas (`HU-20`).
- [ ] CSS 100% plano con prefijo `aei-` y soporte explícito para `.aei-plan-star` y pantallas móviles (`≤ 991px`, `≤ 767px`).
- [ ] Pruebas automatizadas TDD (`test_plan_mcp_announcement.py`) y suite de regresión de `aei_website` en verde, más `structure_gate.py` limpio.
- [ ] Versión de `__manifest__.py` incrementada a `18.0.1.11.0` y `addons/aei_website/AGENTS.md` actualizado.

## Diseño técnico

### Por qué un badge editable y no una línea fija en `aei_plan_highlights`
- `test_plan_product_config.py` garantiza que `aei_plan_highlights` se muestra 1:1 sin líneas ocultas, y en bases ya sembradas el seed no sobrescribe highlights editados manualmente.
- Un badge propio hermano de `aei_website.invoice_badge`:
  1. Da visibilidad inmediata al diferenciador de IA en cada tarjeta sin saturar el checklist.
  2. Permite apagar el anuncio o cambiarlo a «Próximamente» desde el producto sin desplegar código.
  3. Reutiliza exactamente el mismo patrón ya probado del badge de facturación (`aei_plan_badge_title` / `aei_plan_badge_subtitle`).

### Detalle de cambios previstos
1. **`models/plans/plan_copy.py`:** constantes `DEFAULT_MCP_TITLE = "MCP con Claude incluido"` y `DEFAULT_MCP_SUBTITLE = "Desde tu celular o laptop · Permisos por rol"` (ajustables según decisión comercial).
2. **`models/plans/plan_fields.py`:** agregar `aei_plan_mcp_enabled` (`Boolean`, default `True`), `aei_plan_mcp_title` (`Char`) y `aei_plan_mcp_subtitle` (`Char`).
3. **`models/plans/plan_seed.py`:** sembrar `aei_plan_mcp_title` y `aei_plan_mcp_subtitle` solo si están vacíos (no destructivo).
4. **`models/plans/product_template.py`:** exponer `mcp_enabled`, `mcp_title` y `mcp_subtitle` dentro de `_website_saas_plan_values()`.
5. **`views/layout.xml`:** definir `<template id="mcp_badge">` con estructura semántica equivalente a `invoice_badge` y clase `aei-mcp-badge`.
6. **`views/home/plan_card.xml` y `views/home/plan_dialogs.xml`:** renderizar `<t t-if="aei_plan.get('mcp_enabled')" t-call="aei_website.mcp_badge">`.
7. **`data/catalog/modules.json`:** añadir entrada `mcp_claude` (`group: "platform"`, `level: 0`) con los 3 procesos clave de `HU-31`.
8. **`tests/`:** crear `test_plan_mcp_announcement.py` (escenarios E1–E4) y actualizar la aserción de conteo en `test_pricing_page.py` (`16 alcances` → `17 alcances`, `len(rows) == 17`).

## Fuera de alcance

- Implementación técnica del endpoint `/mcp` en los tenants (`muk_mcp`, `muk_mcp_access`, `aei_mcp_roles` e `install_modules` en `saas_plans.xml`): corresponde a `HU-31`.
- Chat conversacional embebido dentro del ERP (`AEI Assistant`): corresponde a `v1.1`.
- Cambios en las 6 tarjetas de «Procesos conectados» (`views/home/processes.xml`) o en las 8 preguntas de `views/home/faq.xml` (si se agregan, requieren aprobar ajuste de grilla y de `test_landing_offers.py`).
- Cambios en el flujo de `/checkout` (Paso 3).

## Orden de ejecución (TDD)

1. Escribir `addons/aei_website/tests/test_plan_mcp_announcement.py` cubriendo E1–E4 y confirmar que falla en rojo.
2. Agregar campos, defaults, seed y proyección en `models/plans/` + pestaña `SaaS Plan` en `views/plans/product_plan_form.xml`.
3. Agregar `mcp_badge`, integrarlo en `plan_card.xml`, `plan_dialogs.xml`, `pricing_page.xml`, `data/catalog/modules.json` y añadir estilos en `badges.css` / `tokens.css`.
4. Actualizar la aserción de 17 filas en `test_pricing_page.py` y ejecutar la suite completa de `/aei_website` (verificando además `test_static_rules.py` y `test_branding_guard.py`).
5. Correr `python3 .github/scripts/structure_gate.py`, incrementar versión en `__manifest__.py` y actualizar `addons/aei_website/AGENTS.md`.
6. Verificar visualmente en escritorio y móvil (tarjetas claras y `.aei-plan-star`) antes de subir a producción.

## Decisiones necesarias antes de implementar

1. **Coherencia comercial con `HU-31` (importante):** `HU-31` todavía no está implementada en los ambientes nuevos de clientes (`[ ]` en el backlog). Conviene definir si el copy sale ya como **«MCP con Claude incluido»** (desplegado junto con `HU-31` en `v1.0`) o como **«Compatible con Claude (MCP) · Próximamente»** si se publica en la web antes de cerrar `HU-31`, para evitar una promesa comercial no entregada como ocurrió con SIAT (`HU-30`).
2. **Alcance visual en la landing:** confirmar si el anuncio va en **cada tarjeta de plan + modal + comparativa de `/pricing`** (propuesto arriba) o si también querés una tarjeta adicional en la sección «Procesos conectados» (`#procesos`) y una pregunta nueva en el FAQ.
