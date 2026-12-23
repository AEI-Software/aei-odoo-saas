# -*- coding: utf-8 -*-
"""Redirect residual /shop catalog routes to AEI pricing and checkout (HU-19)."""

from urllib.parse import urlencode

from odoo import http
from odoo.http import request

from odoo.addons.website_sale.controllers.main import WebsiteSale


class AeiShopRedirectController(WebsiteSale):
    """Keep visitors out of the stock English e-commerce catalog."""

    @http.route([
        "/shop",
        "/shop/page/<int:page>",
        '/shop/category/<model("product.public.category"):category>',
        '/shop/category/<model("product.public.category"):category>/page/<int:page>',
    ], type="http", auth="public", website=True, sitemap=False)
    def shop(self, page=0, category=None, search="", min_price=0.0, max_price=0.0, ppg=False, **post):
        """Send generic /shop visits to AEI Software's Spanish pricing section."""
        return request.redirect("/pricing#planes", code=302)

    @http.route(
        ['/shop/<model("product.template"):product>'],
        type="http", auth="public", website=True, sitemap=False,
    )
    def product(self, product, category="", search="", **kwargs):
        """Send SaaS plan product URLs to the 3-step checkout wizard, others to /pricing."""
        plan_key = self._aei_plan_key_from_template(product)
        if plan_key:
            query = urlencode({"plan": plan_key, "cycle": "monthly", "mode": "paid"})
            return request.redirect(f"/checkout?{query}", code=302)
        return request.redirect("/pricing#planes", code=302)

    @staticmethod
    def _aei_plan_key_from_template(template):
        """Return the checkout plan key when template is a published AEI SaaS plan."""
        if not template or not template.exists():
            return False
        tmpl = template.sudo()
        if tmpl.aei_plan_code:
            return tmpl.aei_plan_code
        if tmpl.subscription_template_id and tmpl.subscription_template_id.plan:
            return tmpl.subscription_template_id.plan
        return False
