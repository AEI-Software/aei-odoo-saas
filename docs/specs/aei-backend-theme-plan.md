# SDD: Planificación de `aei_backend_theme` — Diseño propio y marca blanca del ERP

- **Estado:** Fase 1 implementada y verificada en local (`22/12/2026`, Propuesta A — Sidebar blanco, conservando íconos de módulos `app.webIconData`; `4/4` pruebas en `aei_test`, `structure_gate`/`flake8`/`bandit`/`security_gate` limpios)
- **Módulo propuesto:** `addons/aei_backend_theme` (independiente de `aei_website`)
- **Destino de despliegue:** `odoo-admin` y ambientes privados de clientes (`HU-21`, imagen cliente `18.0`)
- **Referencia auditada:** `rbtk_wb_theme` (`aei-wellnessbase`) y `external_addons/muk_web_*` (`18.0`)

## 1. Resumen ejecutivo (decisión recomendada)

Crear un módulo independiente **`aei_backend_theme`** para eliminar los rasgos reconocibles de Odoo en el panel interno y vestir el ERP con la identidad de **AEI Software** (`Plus Jakarta Sans` + `Inter`, paleta `#152A4B` / `#3978F3` / `#04B9EF` / `#F5F8FC`).

- **Por qué un módulo separado de `aei_website`:** el sitio público (`aei_website`) solo corre en `odoo-admin`. Los ambientes de cada cliente no instalan `aei_website`, por lo que el tema del ERP debe ser un módulo autónomo instalable en cualquier instancia (`HU-21`).
- **Estrategia de implementación recomendada:** construir `aei_backend_theme` sobre la mecánica estructural ligera de MuK (`muk_web_appsbar`, `muk_web_chatter`, `muk_web_dialog`), **retirando `muk_web_colors` y la capa visual oscura de `muk_web_theme`**, y sobrescribiendo variables SCSS nativas de Odoo 18 + la plantilla del sidebar + el de-branding del cliente web.
- **Protección de fecha `v1.0` (`08/01/2027`):** dividir en **Fase 1 (MVP visual y marca blanca, 6–8 h)** y **Fase 2 (íconos SVG a medida, tablero KPI propio y modo oscuro, `v1.1`)**.

---

## 2. Diagnóstico actual y lecciones de `rbtk_wb_theme`

### 2.1. Pistas visibles que hoy delatan a Odoo

| Pista detectada | Causa técnica exacta | Cómo la resuelve `aei_backend_theme` |
| :--- | :--- | :--- |
| Círculo morado de Odoo en la pestaña | `res.company.favicon` vacío (fallback en `muk_web_theme/templates/web_layout.xml`) | Fallback en `web.layout` hacia el hexágono AEI (`aei-favicon.png`) y carga inicial en `res.company` |
| Texto `"Your logo"` al pie del sidebar | `muk_web_appsbar.AppsBar` muestra `sidebarImageUrl` al final del menú lateral | Mover el logo oficial de AEI (o el de la empresa cliente) a la cabecera del sidebar y quitar el placeholder |
| Barra superior oscura `#243742` + botones `#5D8DA8` + grilla 9 puntos | `muk_web_colors/static/src/scss/colors_light.scss` y `muk_web_theme` | Topbar blanco `#FFFFFF`, variables SCSS nativas en `web._assets_primary_variables`, paleta AEI |
| `OdooBot` en Conversaciones | Registro `base.partner_root` con nombre y avatar de fábrica | Renombrar en `post_init_hook`/migración a `Asistente AEI` con avatar AEI (sin tocar XML ID) |
| Título `"Odoo"` en pestaña y enlaces a `odoo.com` en menú de usuario | `WebClient` title + `user_menuitems` (`documentation`, `support`, `odoo_account`) | Parche OWL mínimo: título `AEI Software` y limpieza del menú de usuario hacia soporte AEI |
| Íconos multicolor clásicos de apps en el menú lateral | `app.webIconData` de cada módulo estándar | Mapa de íconos lineales monocromáticos por `xmlid` con fallback uniforme |
| Prefijo de URL `/odoo/discuss` | Router core de Odoo 18 (`web/static/src/core/browser/router.js`) | **Decisión consciente:** NO modificar `/odoo` en `v1.0` (alto riesgo en enlaces internos y actualizaciones) |

### 2.2. Auditoría de la referencia `rbtk_wb_theme`

| Aspecto | Lo que hizo bien `rbtk_wb_theme` (se rescata) | Mejora arquitectónica para `aei_backend_theme` |
| :--- | :--- | :--- |
| **Estética de vistas** | Tarjetas Kanban (`16px`) con elevación, hojas `o_form_sheet` flotantes, inputs y `o_searchview` redondeados, modales `18px`, scrollbars delgados | Reemplazar el archivo único de `309` líneas lleno de `!important` por parciales SCSS (`≤ 200` líneas) y variables SCSS de Odoo 18 |
| **Prevención de bugs UI** | `z-index` en `oe_button_box` (el chatter no tapa dropdowns), sin `transform` en `oe_stat_button` ni dropdowns (evita parpadeo al hacer clic), responsive móvil/tablet/2K-4K | Conservar exactamente esas protecciones y cubrirlas en pruebas visuales y de compilación |
| **Shell y marca blanca** | No intervenía topbar, sidebar, favicon, título ni `OdooBot` | Cubrir shell completo + de-branding en este módulo |
| **Tipografía** | `system-ui` | `Plus Jakarta Sans` + `Inter` locales (cero CDN externo, alineado a `HU-14`/`HU-19`) |
| **Responsabilidad única** | Incluía diálogo de borrado con temporizador (`delete_confirmation`) | **Dejar fuera** de `aei_backend_theme` (YAGNI; si se necesita, va en módulo aparte) |

---

## 3. Opciones arquitectónicas y tradeoffs

| Criterio | Opción 1 (Recomendada): Sobre mecánica MuK (`appsbar`, `chatter`, `dialog`) sin `muk_web_colors`/`muk_web_theme` | Opción 2: 100 % independiente (`depends: ['web', 'mail']`) |
| :--- | :--- | :--- |
| **Qué reutiliza** | Sidebar colapsable responsive, chatter lateral, diálogos redimensionables | Nada de MuK (o solo `muk_web_chatter` opcional) |
| **Control visual** | Total (sobrescribe plantilla `AppsBar`, variables SCSS, topbar y de-branding) | Total (componente OWL `AeiSidebar` propio desde cero) |
| **Dependencias en imagen cliente (`HU-21`)** | Empaquetar `muk_web_appsbar`, `muk_web_chatter`, `muk_web_dialog` + `aei_backend_theme` | Solo `aei_backend_theme` |
| **Esfuerzo Fase 1** | **6 a 8 horas** | **12 a 16 horas** |
| **Mantenimiento al subir a Odoo 19** | Menor (MuK absorbe cambios del webclient) | Mayor (hay que mantener el sidebar OWL propio) |

---

## 4. Propuestas visuales (2 bocetos)

Ambas propuestas comparten la misma base técnica (los cambios son 100 % tokens SCSS, por lo que cuestan exactamente lo mismo implementar):

| Dimensión | Propuesta A — «AEI Light SaaS» | Propuesta B — «AEI Executive Dual-Tone» |
| :--- | :--- | :--- |
| **Referencia** | Fiel al ejemplo `FlowTask` (todo luminoso y aéreo) | Estética ejecutiva tipo Stripe / Linear con identidad AEI |
| **Sidebar izquierdo** | Blanco puro `#FFFFFF`, borde derecho `#DCE7F5`, ítem activo en píldora `#EEF4FF` con texto/ícono `#3978F3` | Azul tinta AEI `#152A4B` (`--aei-ink`), ítem activo en píldora `#3978F3` con texto blanco y acento `#04B9EF` |
| **Topbar superior** | Blanco puro `#FFFFFF` con buscador redondeado y perfil | Blanco puro `#FFFFFF` con breadcrumb, buscador `Ctrl+K` y perfil |
| **Lienzo y tarjetas** | `#F5F8FC` + tarjetas blancas `16px` + bordes `#DCE7F5` | `#F4F7FB` + tarjetas blancas `16px` + bordes `#DCE7F5` |
| **Ventaja principal** | Máxima ruptura visual con Odoo (no recuerda a un ERP clásico) | Contraste más descansado en jornadas largas de 8 h y coherencia directa con la marca AEI |

---

## 5. Estructura modular propuesta (cumple `structure_gate.py`, ≤ 200 líneas/archivo)

```text
addons/aei_backend_theme/
├── __init__.py                         # post_init_hook (branding inicial)
├── __manifest__.py                     # depends: ['web', 'mail', 'muk_web_appsbar', 'muk_web_chatter', 'muk_web_dialog']
├── AGENTS.md                           # límites y reglas del sub-agente
├── models/
│   ├── __init__.py
│   └── branding/
│       ├── __init__.py
│       └── backend_branding.py         # favicon default, OdooBot -> Asistente AEI, limpieza segura
├── views/
│   └── web_layout_branding.xml         # favicon AEI fallback + meta generator neutro
├── static/src/
│   ├── fonts/                          # Plus Jakarta Sans + Inter locales (sin Google Fonts)
│   ├── img/                            # aei-favicon.png, aei-logo.png, aei-logo-white.png, aei-bot-avatar.png
│   ├── scss/
│   │   ├── _tokens.scss                # paleta AEI (variante A o B elegida) y radios/sombras
│   │   ├── _primary_variables.scss     # web._assets_primary_variables ($o-brand-odoo, $o-brand-primary, $o-navbar-*)
│   │   ├── shell/
│   │   │   ├── navbar.scss             # topbar blanco, buscador, controles de usuario
│   │   │   └── sidebar.scss            # sidebar moderno, logo arriba, píldora activa, colapsable
│   │   └── components/
│   │       ├── cards_kanban.scss       # tarjetas Kanban 16px y hover limpio
│   │       ├── forms_inputs.scss       # o_form_sheet, inputs, tabs, button box z-index
│   │       ├── lists_badges.scss       # o_list_view, filas hover, badges pill
│   │       ├── modals_dropdowns.scss   # modales 18px, dropdowns 12px, notificaciones, scrollbars
│   │       └── responsive.scss         # breakpoints móvil, tablet, 2K y 4K
│   └── webclient/
│       ├── branding/
│       │   └── title_and_menu.js       # título "AEI Software" + quitar enlaces a odoo.com del menú usuario
│       └── sidebar/
│           ├── aei_appsbar.xml         # hereda muk_web_appsbar.AppsBar: logo arriba, sin "Your logo"
│           └── aei_app_icons.js        # mapa de íconos lineales por xmlid (Fase 2 o básico en Fase 1)
└── tests/
    ├── __init__.py
    └── test_backend_branding.py        # HttpCase + TransactionCase (assets, favicon, Asistente AEI, sin "Odoo")
```

---

## 6. Fases de entrega

### Fase 1 — MVP Marca Blanca y Tema AEI (6–8 horas)
1. **De-branding completo:** favicon AEI, título `AEI Software`, `OdooBot` → `Asistente AEI`, limpieza de `user_menuitems` (`documentation`, `support`, `odoo_account`), eliminación de `"Your logo"`.
2. **Shell AEI (Propuesta A o B):** variables SCSS nativas en `web._assets_primary_variables`, topbar blanco, sidebar con logo arriba y píldora activa, tipografías locales `Plus Jakarta Sans` + `Inter`.
3. **Componentes modernos:** Kanban, formularios, tablas, inputs, buscador, botones, modales, dropdowns y responsive (heredando correcciones probadas de `rbtk_wb_theme`).
4. **Pruebas automatizadas:** compilación limpia de `web.assets_backend` sin errores SCSS, favicon servido desde AEI, `Asistente AEI` sin `OdooBot`, ausencia de enlaces a `odoo.com` y `structure_gate.py`/`flake8`/`bandit` en verde.

### Fase 2 — Evolución visual (`v1.1`, después del lanzamiento)
1. Set completo de íconos SVG lineales monocromáticos por aplicación (`Ventas`, `Facturación`, `Inventario`, `Contabilidad`, `Conversaciones`, `Soporte`, `Ajustes`).
2. Pantalla de inicio / **Tablero KPI AEI** (resumen de ventas del mes, facturado, por cobrar y accesos rápidos) para no abrir directamente en `Conversaciones`.
3. Modo oscuro AEI sincronizado con el selector de tema del usuario.

---

## 7. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: Un usuario inicia sesión en el ERP y ve la identidad AEI sin rastros visuales de Odoo
  Dado que el módulo aei_backend_theme está instalado en la base
  Cuando un usuario interno abre el panel del sistema en su navegador
  Entonces la pestaña muestra el favicon hexagonal de AEI Software y el título "AEI Software"
  Y la barra superior es blanca con el logo de AEI en la cabecera del menú lateral sin el aviso "Your logo"
  Y el menú de usuario no contiene enlaces a odoo.com ni a documentación externa de terceros

Escenario: Las conversaciones internas no muestran OdooBot
  Dado que se instaló o actualizó aei_backend_theme
  Cuando un usuario abre Conversaciones
  Entonces el bot del sistema aparece como "Asistente AEI" con avatar de AEI Software

Escenario: Las vistas operativas mantienen funcionalidad completa en escritorio y móvil
  Dado que un usuario trabaja en vistas Kanban, Lista, Formulario y Modales
  Cuando abre dropdowns en el Button Box o edita líneas en una tabla
  Entonces los menús no quedan tapados por el Chatter ni sufren parpadeo de hover
  Y el paquete web.assets_backend compila sin errores SCSS ni llamadas a fuentes externas
```

## 8. Fuera de alcance explícito

- Reescribir el prefijo `/odoo/*` del router core de Odoo 18.
- Incorporar el diálogo de borrado con temporizador de 5 segundos de `rbtk_wb_theme`.
- Rediseñar reportes QWeb PDF o el editor de bloques del sitio web.
- Instalar automáticamente en ambientes productivos sin pasar por PR, Staging y actualización de imagen cliente (`HU-21`).

## 9. Decisiones abiertas antes de programar

1. **Estilo visual:** ¿Propuesta A («AEI Light SaaS») o Propuesta B («AEI Executive Dual-Tone»)?
2. **Base técnica:** ¿Opción 1 (sobre mecánica `muk_web_appsbar`/`muk_web_chatter`/`muk_web_dialog`, 6–8 h) u Opción 2 (100 % independiente sin MuK, 12–16 h)?
3. **Momento de ejecución:** ¿incluir Fase 1 ahora antes de `v1.0` (sumándolo a `HU-21` / `HU-19`) o dejarlo en `v1.1` para no mover el lanzamiento del `08/01/2027`?
