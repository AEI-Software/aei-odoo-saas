"""Marketing copy for the public SaaS plan cards and detail modals.

Single source of truth shared by plan cards and plan dialogs so neither
template relies on QWeb caller-scope variables. Numeric data (prices, users,
storage, support hours, report counts) stays in Odoo records and the catalog.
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
        ],
    },
}


def get_plan_copy(plan_key):
    """Return a copy of the marketing dictionary for a plan key, or None."""
    entry = PLAN_COPY.get(plan_key)
    return dict(entry) if entry else None
