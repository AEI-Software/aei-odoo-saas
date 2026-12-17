"""Seed the product fields of the three launch plans (install and upgrade).

Idempotent and non-destructive: structural fields are set once, while the plan code is
still empty, and text fields are filled only when empty. Edits made from the product
form are never overwritten.
"""
from .plan_copy import (
    DEFAULT_BADGE_SUBTITLE,
    DEFAULT_BADGE_TITLE,
    DEFAULT_MCP_SUBTITLE,
    DEFAULT_MCP_TITLE,
    PLAN_COPY,
    STYLE_BY_CSS,
)

# xmlid suffix -> (plan code, display order, module level)
LAUNCH_PLANS = {
    "starter": ("starter", 10, "0"),
    "pro": ("pro", 20, "1"),
    "enterprise": ("enterprise", 30, "2"),
}
TEXT_FIELDS = {
    "ribbon": "aei_plan_ribbon",
    "symbol": "aei_plan_symbol",
    "scope": "aei_plan_scope",
    "headline": "aei_plan_headline",
    "description": "aei_plan_description",
}


# Sales description without the Odoo name, for databases that still carry the old text.
BRANDLESS_SALES_DESCRIPTION = {
    "starter": (
        "ERP en la nube con facturación electrónica SIAT incluida. "
        "Para ordenar finanzas y prestar servicios a precio fijo."
    ),
}


# Previous default subtitle replaced in 18.0.1.11.0; only this exact default is migrated.
LEGACY_MCP_SUBTITLE = "IA conectada · Permisos por rol"


def seed_plan_fields(env):
    """Fill the plan configuration of the launch plans without overwriting edits."""
    for key, (code, sequence, level) in LAUNCH_PLANS.items():
        product = env.ref("aei_website.product_saas_plan_" + key, raise_if_not_found=False)
        if not product:
            continue
        content = PLAN_COPY[code]
        values = {}
        if not product.aei_plan_code:
            values.update(
                aei_plan_public=True,
                aei_plan_code=code,
                aei_plan_sequence=sequence,
                aei_plan_module_level=level,
                aei_plan_style=STYLE_BY_CSS[content["css"]],
            )
        for source, field_name in TEXT_FIELDS.items():
            if not product[field_name]:
                values[field_name] = content[source]
        if not product.aei_plan_badge_title:
            values["aei_plan_badge_title"] = DEFAULT_BADGE_TITLE
        if not product.aei_plan_badge_subtitle:
            values["aei_plan_badge_subtitle"] = DEFAULT_BADGE_SUBTITLE
        if not product.aei_plan_mcp_title:
            values["aei_plan_mcp_title"] = DEFAULT_MCP_TITLE
        if not product.aei_plan_mcp_subtitle or product.aei_plan_mcp_subtitle == LEGACY_MCP_SUBTITLE:
            values["aei_plan_mcp_subtitle"] = DEFAULT_MCP_SUBTITLE
        legacy_four = "\n".join(content["highlights"][:-1])
        current_highlights = (product.aei_plan_highlights or "").strip()
        if not current_highlights or current_highlights == legacy_four:
            values["aei_plan_highlights"] = "\n".join(content["highlights"])
        brandless = BRANDLESS_SALES_DESCRIPTION.get(key)
        if brandless and "odoo" in (product.description_sale or "").lower():
            values["description_sale"] = brandless
        if values:
            product.write(values)
