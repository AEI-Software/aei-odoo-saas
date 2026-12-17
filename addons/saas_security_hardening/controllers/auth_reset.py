"""Hardened password-reset controller preventing user enumeration without breaking token redemption."""
import logging

import werkzeug.exceptions

from odoo import _, http
from odoo.http import request
from odoo.addons.auth_signup.controllers.main import AuthSignupHome

_logger = logging.getLogger(__name__)

GENERIC_RESET_MESSAGE = (
    "Si existe una cuenta asociada a ese correo electrónico, "
    "enviamos un enlace para restablecer tu contraseña."
)
RECAPTCHA_ERROR_MESSAGE = (
    "Se detectó actividad sospechosa en la verificación de Google reCaptcha."
)


class SaasAuthSignupHome(AuthSignupHome):
    """Extends AuthSignupHome to normalize reset-link responses while preserving token redemption."""

    @http.route()
    def web_auth_reset_password(self, *args, **kw):
        """Prevent account enumeration on reset requests without intercepting token-bearing POSTs."""
        qcontext = self.get_auth_signup_qcontext()

        if not qcontext.get("token") and not qcontext.get("reset_password_enabled"):
            raise werkzeug.exceptions.NotFound()

        # Only intercept initial email-reset requests (no token, no prior error).
        # Token-bearing POSTs must delegate to super() so do_signup() actually updates the password.
        if (
            request.httprequest.method == "POST"
            and not qcontext.get("token")
            and "error" not in qcontext
            and qcontext.get("login")
        ):
            if not request.env["ir.http"]._verify_request_recaptcha_token("password_reset"):
                qcontext["error"] = _(RECAPTCHA_ERROR_MESSAGE)
                return self._render_reset_response(qcontext)
            login = qcontext["login"]
            try:
                with request.env.cr.savepoint():
                    request.env["res.users"].sudo().reset_password(login)
            except Exception as exc:  # noqa: BLE001 — intentionally swallow to avoid disclosure
                _logger.info(
                    "saas_security_hardening: reset_password exception suppressed (%s)",
                    type(exc).__name__,
                )
            # Uniform message without echoing login (VULN-0005, CWE-204).
            qcontext.pop("login", None)
            qcontext["message"] = _(GENERIC_RESET_MESSAGE)
            return self._render_reset_response(qcontext)

        return super().web_auth_reset_password(*args, **kw)

    def _render_reset_response(self, qcontext):
        """Render the reset-password page with Odoo's anti-clickjacking headers."""
        response = request.render("auth_signup.reset_password", qcontext)
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
        return response
