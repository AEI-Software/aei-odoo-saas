"""Serves AEI Software's own terms and conditions at /terms instead of Odoo's placeholder."""
from odoo import http
from odoo.http import request
from odoo.addons.account.controllers.terms import TermsController


class AeiTermsController(TermsController):
    """Overrides /terms so it always renders the AEI document inside the AEI chrome."""

    @http.route("/terms", type="http", auth="public", website=True, sitemap=True)
    def terms_conditions(self, **kwargs):
        """Render the AEI terms page, independent of the company's invoice-terms setting."""
        return request.render("aei_website.terms_page")
