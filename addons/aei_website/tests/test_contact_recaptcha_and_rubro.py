"""TDD tests for HU-08 gaps: server-side required rubro and reCAPTCHA frontend/error handling."""
from pathlib import Path
from unittest.mock import patch

from lxml import html

from odoo.exceptions import UserError, ValidationError
from odoo.modules import get_module_path
from odoo.modules.module import get_manifest
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestContactRecaptchaAndRubro(HttpCase):
    """Verify server-side rubro enforcement and safe reCAPTCHA integration on /contactus."""

    def setUp(self):
        """Clear in-memory rate-limit state before each test."""
        super().setUp()
        self.website = self.env["website"].search([], limit=1)
        self.env["website"].aei_clear_contact_rate_limit()

    def _open(self, path, data=None, allow_redirects=True):
        """Run url_open with Secure cookies relaxed on loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        resp = self.url_open(path, data=data, allow_redirects=allow_redirects)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return resp

    def _csrf_token(self):
        """Fetch /contactus and extract the form csrf_token."""
        resp = self._open("/contactus")
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        return tree.xpath('//form[@action="/contactus/submit"]//input[@name="csrf_token"]/@value')[0]

    def test_missing_or_blank_rubro_is_rejected_on_server(self):
        """POST /contactus/submit and submit_aei_contact_form must reject missing or blank rubro."""
        mails = self.env["mail.mail"].sudo()
        before = mails.search_count([])

        for bad_payload in (
            {"name": "Ana", "email_from": "ana@empresa.bo", "description": "Consulta sin rubro"},
            {"name": "Ana", "email_from": "ana@empresa.bo", "rubro": "", "description": "Rubro vacío"},
            {"name": "Ana", "email_from": "ana@empresa.bo", "rubro": "   ", "description": "Solo espacios"},
        ):
            ok, _cleaned = self.website.submit_aei_contact_form(bad_payload)
            self.assertFalse(ok, f"Expected server rejection for payload: {bad_payload}")

        csrf = self._csrf_token()
        resp = self._open(
            "/contactus/submit",
            data={
                "csrf_token": csrf,
                "name": "Ana",
                "email_from": "ana@empresa.bo",
                "description": "Intento directo sin rubro",
            },
            allow_redirects=False,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Revisa los datos ingresados", resp.text)
        self.assertEqual(mails.search_count([]), before)

    def test_recaptcha_exceptions_render_controlled_error_preserving_inputs(self):
        """ValidationError or UserError from reCAPTCHA verification must render a friendly error."""
        csrf = self._csrf_token()
        mails = self.env["mail.mail"].sudo()
        before = mails.search_count([])
        payload = {
            "csrf_token": csrf,
            "name": "Carlos Méndez",
            "email_from": "carlos@empresa.bo",
            "rubro": "commerce",
            "description": "Necesito cotización para 15 usuarios.",
        }

        for exc in (
            ValidationError("The reCaptcha token is invalid."),
            UserError("Your request has timed out, please retry."),
        ):
            with patch.object(type(self.env["ir.http"]), "_verify_request_recaptcha_token", side_effect=exc):
                resp = self._open("/contactus/submit", data=payload, allow_redirects=False)
            self.assertEqual(resp.status_code, 200, repr(exc))
            self.assertIn("No pudimos validar tu envío", resp.text)
            self.assertIn("Carlos Méndez", resp.text)

        self.assertEqual(mails.search_count([]), before)

    def test_contact_recaptcha_widget_is_registered_and_hooks_contactus_form(self):
        """Frontend assets must ship the publicWidget that attaches recaptcha_token_response."""
        asset_path = "aei_website/static/src/js/contact_recaptcha.js"
        loaded = get_manifest("aei_website")["assets"]["web.assets_frontend"]
        self.assertIn(asset_path, loaded)

        js_file = Path(get_module_path("aei_website")) / "static/src/js/contact_recaptcha.js"
        self.assertTrue(js_file.is_file(), "Missing contact_recaptcha.js")
        source = js_file.read_text(encoding="utf-8")
        self.assertIn("@google_recaptcha/js/recaptcha", source)
        self.assertIn("#contactus_form", source)
        self.assertIn('"contactus"', source)
        self.assertIn("recaptcha_token_response", source)
