"""Default content of the three launch plans, used to seed the product fields.

After seeding, the product form is the source of truth: this file is only read when a
field is still empty, so edits made from Sales > Products are never overwritten.
"""

PLAN_COPY = {
    "starter": {
        "css": "",
        "ribbon": "Tu punto de partida",
        "symbol": "◌",
        "scope": "Núcleo financiero y comercial",
        "headline": "Una base completa para empezar.",
        "description": (
            "Para empresas que necesitan ordenar sus finanzas y prestar "
            "servicios a precio fijo."
        ),
        "highlights": [
            "Ventas, facturación y cobranza",
            "Compras, gastos y pagos",
            "Caja, bancos y contabilidad",
            "Impuestos y reportes financieros",
            "7 reportes financieros y fiscales",
        ],
    },
    "pro": {
        "css": "aei-plan-featured",
        "ribbon": "El impulso para crecer",
        "symbol": "↗",
        "scope": "Todo Starter, y más",
        "headline": "Tu operación, conectada.",
        "description": (
            "Para comercios con stock y equipos que trabajan por proyectos, "
            "horas o hitos."
        ),
        "highlights": [
            "Todo el alcance de Starter",
            "Inventario y entregas parciales",
            "Proyectos, horas y margen directo",
            "Centros de costos y multimoneda",
            "15 reportes financieros y fiscales",
        ],
    },
    "enterprise": {
        "css": "aei-plan-star",
        "ribbon": "★ Nuestro plan estrella",
        "symbol": "✦",
        "scope": "Todo Pro, y fabricación",
        "headline": "Del material al producto final.",
        "description": (
            "Para empresas que fabrican y necesitan conectar producción, "
            "costos y finanzas."
        ),
        "highlights": [
            "Todo el alcance de Pro",
            "Listas de materiales de un nivel",
            "Fabricación, consumos y mermas",
            "Costos y producción en curso",
            "15 reportes financieros y fiscales",
        ],
    },
}

# Invoicing badge shown on every plan card and detail window until a plan overrides it.
DEFAULT_BADGE_TITLE = "Facturación electrónica incluida"
DEFAULT_BADGE_SUBTITLE = "SIAT · Integrada con tus ventas"

# Claude MCP announcement badge shown on every plan card and detail window when enabled.
DEFAULT_MCP_TITLE = "MCP con Claude incluido"
DEFAULT_MCP_SUBTITLE = "Desde tu celular o laptop · Permisos por rol"

# Card style stored on the product for each legacy css class.
STYLE_BY_CSS = {"": "normal", "aei-plan-featured": "featured", "aei-plan-star": "star"}
CSS_BY_STYLE = {style: css for css, style in STYLE_BY_CSS.items()}
