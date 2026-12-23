"""Serves AEI Software's legal pages (/terms and /privacy) inside the AEI chrome."""
from odoo import http
from odoo.http import request
from odoo.addons.account.controllers.terms import TermsController


class AeiTermsController(TermsController):
    """Overrides /terms and serves /privacy inside the AEI Software chrome."""

    @http.route("/terms", type="http", auth="public", website=True, sitemap=True)
    def terms_conditions(self, **kwargs):
        """Render the AEI terms page, independent of the company's invoice-terms setting."""
        return request.render("aei_website.terms_page")

    @http.route("/privacy", type="http", auth="public", website=True, sitemap=True)
    def privacy_policy(self, **kwargs):
        """Render the AEI Software privacy policy in Spanish."""
        return request.render("aei_website.privacy_page")
