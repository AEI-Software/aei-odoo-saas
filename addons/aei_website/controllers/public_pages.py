"""Public HTTP routes for /pricing, /account alias, and CSRF-protected /contactus form."""
from urllib.parse import urlencode

from odoo import http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

GENERIC_CONTACT_ERROR = "Revisa los datos ingresados e inténtalo nuevamente."
RECAPTCHA_CONTACT_ERROR = "No pudimos validar tu envío. Inténtalo nuevamente."
RATE_LIMIT_CONTACT_ERROR = "Has enviado demasiadas consultas en poco tiempo. Inténtalo en unos minutos."
DELIVERY_CONTACT_ERROR = (
    "No pudimos entregar tu consulta en este momento. Inténtalo más tarde o escríbenos por WhatsApp."
)


class AeiPublicPagesController(http.Controller):
    """Serves the /pricing page, /account redirect, and public contact inquiries."""

    @http.route(["/pricing", "/pricing/"], type="http", auth="public", website=True, methods=["GET"])
    def pricing_page(self, **_kwargs):
        """Render the dedicated AEI Software plans, module comparison, and reports page."""
        return request.render("aei_website.pricing_page")

    @http.route(["/account", "/account/"], type="http", auth="public", website=True, methods=["GET"])
    def account_redirect(self, **kwargs):
        """Redirect /account to /web/signup (or /web/login if mode=login, or /my when signed in)."""
        if not request.env.user._is_public():
            return request.redirect("/my", code=303)
        mode = kwargs.pop("mode", None)
        base_route = "/web/login" if mode == "login" else "/web/signup"
        query = urlencode(kwargs) if kwargs else ""
        target = f"{base_route}?{query}" if query else base_route
        return request.redirect(target, code=303)

    @http.route("/contactus/submit", type="http", auth="public", website=True, methods=["POST"])
    def submit_contact_form(self, **post):
        """Validate, rate-limit, and deliver the public contact form with CSRF protection."""
        cleaned_preview = request.website._clean_contact_payload(post)
        if not self._verify_contact_recaptcha():
            return self._render_contact_error(RECAPTCHA_CONTACT_ERROR, cleaned_preview)
        client_ip = request.httprequest.remote_addr or ""
        if not request.website.aei_check_contact_rate_limit(client_ip):
            return self._render_contact_error(RATE_LIMIT_CONTACT_ERROR, cleaned_preview, status=429)
        ok, cleaned = request.website.submit_aei_contact_form(post)
        if not ok:
            if cleaned.get("_error") == "delivery":
                return self._render_contact_error(DELIVERY_CONTACT_ERROR, cleaned, status=503)
            return self._render_contact_error(GENERIC_CONTACT_ERROR, cleaned)
        return request.redirect("/contactus-thank-you", code=303)

    @http.route("/contactus-thank-you", type="http", auth="public", website=True, methods=["GET"])
    def contact_thank_you(self, **_kwargs):
        """Render the AEI-styled confirmation page after a valid contact submission."""
        return request.render("aei_website.contactus_thanks_page")

    def _verify_contact_recaptcha(self):
        """Verify the Google reCAPTCHA v3 token for contactus, turning errors into a safe False."""
        try:
            return bool(request.env["ir.http"]._verify_request_recaptcha_token("contactus"))
        except (UserError, ValidationError):
            return False

    def _render_contact_error(self, message, values, status=200):
        """Render /contactus preserving visitor inputs and returning the proper HTTP status."""
        response = request.render(
            "website.contactus",
            {
                "aei_contact_error": message,
                "aei_contact_values": values,
            },
        )
        response.status_code = status
        return response
