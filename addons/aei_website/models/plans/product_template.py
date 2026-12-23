"""Plan lookup for the public landing page.

The page never keeps its own copy of prices or capacities: it asks this model, which
reads them from the product, its subscription template and the module catalog.
"""
from odoo import _, api, fields, models

from .plan_copy import (
    CSS_BY_STYLE,
    DEFAULT_BADGE_SUBTITLE,
    DEFAULT_BADGE_TITLE,
    DEFAULT_MCP_SUBTITLE,
    DEFAULT_MCP_TITLE,
)
from .plan_pricing import annual_amounts, format_money, format_number

SAAS_CATEGORY_XMLID = "odoo_k8s_saas.product_category_odoo_saas"


class ProductTemplate(models.Model):
    """Adds the public plan lookup to product templates."""

    _inherit = "product.template"

    aei_plan_status = fields.Char(
        string="Landing status",
        compute="_compute_aei_plan_status",
        help="Tells whether this product is shown as a plan on the landing page and, if not, why.",
    )

    @api.depends(
        "aei_plan_public", "website_published", "sale_ok", "subscribable",
        "subscription_template_id", "categ_id", "active",
    )
    def _compute_aei_plan_status(self):
        """Explain in plain words whether the product appears on the landing page.

        Mirrors the conditions of `website_saas_plans()`, so the admin never has to
        guess why a plan is missing from the website.
        """
        category = self.env.ref(SAAS_CATEGORY_XMLID, raise_if_not_found=False)
        for product in self:
            issues = []
            if not product.aei_plan_public:
                issues.append(_("'Show on website plans' is off"))
            if not product.website_published:
                issues.append(_("the product is not published on the website"))
            if not product.sale_ok:
                issues.append(_("'Can be Sold' is off"))
            if not product.subscribable:
                issues.append(_("'Subscribable' is off"))
            if not product.subscription_template_id:
                issues.append(_("it has no subscription template"))
            if not category or product.categ_id != category:
                issues.append(_("its category is not '%s'", category.name if category else "AEI Software SaaS"))
            if not product.active:
                issues.append(_("the product is archived"))
            product.aei_plan_status = (
                _("Hidden: %s.", "; ".join(issues)) if issues
                else _("Shown on the landing page and /pricing.")
            )

    @api.model
    def website_saas_plans(self):
        """Return the published SaaS plans as plain, public-safe dictionaries.

        Prices come from the product and capacities from its subscription
        template, so the landing page never keeps its own copy of them. The
        lookup runs with sudo because a visitor cannot read subscription
        templates; only the fields below leave this method.
        """
        category = self.env.ref(SAAS_CATEGORY_XMLID, raise_if_not_found=False)
        if not category:
            return []
        domain = [
            ("categ_id", "=", category.id),
            ("subscribable", "=", True),
            ("sale_ok", "=", True),
            ("website_published", "=", True),
            ("subscription_template_id", "!=", False),
            ("aei_plan_public", "=", True),
        ]
        products = self.sudo().search(domain, order="aei_plan_sequence, list_price, id")
        return [self._website_saas_plan_values(product) for product in products]

    @api.model
    def _website_saas_plan_values(self, product):
        """Build the public dictionary of one plan product.

        Only data that is safe to show a visitor is returned: name, amounts for
        both billing periods, capacities, the report count and the variant id the
        cart form posts.
        """
        template = product.subscription_template_id
        catalog = self.env["aei.website.catalog"]
        discount_rate = self.env["website"].aei_annual_discount_rate()
        annual = annual_amounts(product.list_price, discount_rate=discount_rate)
        level = int(product.aei_plan_module_level or 0)
        values = {
            "key": product.aei_plan_code or template.plan,
            "level": level,
            "name": product.name,
            "price": product.list_price,
            "price_label": self._format_plan_price(product.list_price),
            "users": template.included_users,
            "storage_gi": template.storage_gi,
            "support_hours": int(template.support_hours_included),
            "report_count": catalog.report_count(level),
            "badge_title": product.aei_plan_badge_title or DEFAULT_BADGE_TITLE,
            "badge_subtitle": product.aei_plan_badge_subtitle or DEFAULT_BADGE_SUBTITLE,
            "mcp_enabled": bool(product.aei_plan_mcp_enabled),
            "mcp_title": product.aei_plan_mcp_title or DEFAULT_MCP_TITLE,
            "mcp_subtitle": product.aei_plan_mcp_subtitle or DEFAULT_MCP_SUBTITLE,
            "variant_id": product.product_variant_id.id,
            "copy": self._website_plan_copy(product),
        }
        values.update(
            annual_price_label=format_number(annual["monthly_equivalent"]),
            annual_detail="%s facturados al año" % format_money(annual["total"]),
            annual_saving="Ahorras %s al año" % format_money(annual["saving"]),
        )
        return values

    @api.model
    def _website_plan_copy(self, product):
        """Build the card text of a plan from the fields typed in the product form."""
        return {
            "css": CSS_BY_STYLE.get(product.aei_plan_style, ""),
            "ribbon": product.aei_plan_ribbon or "",
            "symbol": product.aei_plan_symbol or "",
            "scope": product.aei_plan_scope or "",
            "headline": product.aei_plan_headline or "",
            "description": product.aei_plan_description or "",
            "highlights": [
                line.strip() for line in (product.aei_plan_highlights or "").splitlines() if line.strip()
            ],
        }

    @api.model
    def _format_plan_price(self, amount):
        """Format a price the Bolivian way: dot as thousands separator, no decimals."""
        return "{:,.0f}".format(amount).replace(",", ".")
