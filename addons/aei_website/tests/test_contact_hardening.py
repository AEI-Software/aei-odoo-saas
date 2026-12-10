"""TDD tests for HU-08: rubro field, optional subject, header/HTML sanitization, anti-spam, and delivery."""
from smtplib import SMTPAuthenticationError
from unittest.mock import patch

from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestContactHardeningModel(TransactionCase):
    """Verify scenarios E1, E2, E3, and E5 at the website contact model layer."""

    def setUp(self):
        """Load website record and clean mail counter baseline."""
        super().setUp()
        self.website = self.env["website"].search([], limit=1)
        self.mails = self.env["mail.mail"].sudo()

    def _base_payload(self, **overrides):
        """Return a valid HU-08 Gherkin payload (with rubro and no explicit subject)."""
        data = {
            "name": "Gerencia Andina",
            "email_from": "gerencia@empresa.bo",
            "rubro": "commerce",
            "description": "Necesitamos asesoría sobre los planes de AEI Software.",
        }
        data.update(overrides)
        return data

    def test_e1_rubro_and_optional_subject_default_to_commercial_subject(self):
        """Gherkin E1: submitting without subject uses rubro label in subject and body."""
        before = self.mails.search([]).ids
        ok, cleaned = self.website.submit_aei_contact_form(self._base_payload(rubro="Comercial"))
        self.assertTrue(ok)
        self.assertEqual(cleaned["rubro"], "commerce")
        created = self.mails.search([("id", "not in", before)])
        self.assertEqual(len(created), 1)
        self.assertIn("Comercial", created.subject)
        self.assertIn("Rubro:", created.body_html)
        self.assertIn("Comercial", created.body_html)
        self.assertFalse(created.auto_delete)

    def test_e2_honeypot_max_lengths_crlf_and_html_escape(self):
        """Honeypot skips mail; oversize/CRLF rejected; HTML payloads are escaped."""
        before = self.mails.search([]).ids
        # Honeypot silently succeeds without creating mail.mail.
        ok, _ = self.website.submit_aei_contact_form(self._base_payload(website_url="https://bot.test"))
        self.assertTrue(ok)
        self.assertFalse(self.mails.search([("id", "not in", before)]))

        # Exceeding max lengths fails closed.
        ok, _ = self.website.submit_aei_contact_form(self._base_payload(name="A" * 121))
        self.assertFalse(ok)
        ok, _ = self.website.submit_aei_contact_form(self._base_payload(subject="S" * 181))
        self.assertFalse(ok)
        ok, _ = self.website.submit_aei_contact_form(self._base_payload(description="D" * 4001))
        self.assertFalse(ok)

        # CRLF / newlines in subject must be rejected (anti header injection).
        for bad_subject in ("Hola\r\nBcc: evil@attacker.test", "Linea 1\nLinea 2", "Linea 1\rLinea 2"):
            ok, _ = self.website.submit_aei_contact_form(self._base_payload(subject=bad_subject))
            self.assertFalse(ok, bad_subject)
        self.assertFalse(self.mails.search([("id", "not in", before)]))

        # HTML injection in fields must be escaped in body_html.
        xss = '<script>alert("xss")</script>'
        ok, _ = self.website.submit_aei_contact_form(
            self._base_payload(name=xss, company=xss, subject="Consulta <b>Pro</b>", description=xss)
        )
        self.assertTrue(ok)
        created = self.mails.search([("id", "not in", before)])
        self.assertEqual(len(created), 1)
        self.assertNotIn("<script>", created.body_html)
        self.assertIn("&lt;script&gt;", created.body_html)

    def test_e3_sender_is_never_visitor_email_even_when_company_email_empty(self):
        """SPF/DMARC safety: email_from stays corporate and visitor email goes only in reply_to."""
        self.website.company_id.sudo().write({"email": False})
        before = self.mails.search([]).ids
        ok, _ = self.website.submit_aei_contact_form(self._base_payload(email_from="cliente@externo.bo"))
        self.assertTrue(ok)
        created = self.mails.search([("id", "not in", before)])
        self.assertEqual(len(created), 1)
        self.assertNotIn("cliente@externo.bo", created.email_from)
        self.assertEqual(created.reply_to, "cliente@externo.bo")

    def test_e5_smtp_failure_keeps_exception_mail_and_returns_false(self):
        """When an active SMTP server fails, keep mail in queue (exception) and return ok=False."""
        self.env["ir.mail_server"].sudo().create(
            {"name": "Test Broken SMTP", "smtp_host": "smtp.example.test", "smtp_port": 587, "active": True}
        )
        before = self.mails.search([]).ids
        err = SMTPAuthenticationError(535, b"Incorrect authentication data")
        with patch("odoo.addons.base.models.ir_mail_server.IrMailServer.send_email", side_effect=err), \
             mute_logger("odoo.addons.mail.models.mail_mail", "odoo.addons.aei_website"):
            ok, cleaned = self.website.submit_aei_contact_form(self._base_payload())

        self.assertFalse(ok)
        self.assertEqual(cleaned.get("_error"), "delivery")
        created = self.mails.search([("id", "not in", before)])
        self.assertEqual(len(created), 1)
        self.assertEqual(created.state, "exception")
        self.assertFalse(created.auto_delete)


@tagged("post_install", "-at_install")
class TestContactHardeningHttp(HttpCase):
    """Verify HTTP rendering of rubro, optional subject, rate limit (429), reCAPTCHA, and 503."""

    def setUp(self):
        """Reset in-app rate limit state before every HTTP test."""
        super().setUp()
        self.params = self.env["ir.config_parameter"].sudo()
        self.env["website"].aei_clear_contact_rate_limit()

    def _open(self, path, data=None, allow_redirects=True):
        """Run url_open with Secure cookies relaxed on loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        resp = self.url_open(path, data=data, allow_redirects=allow_redirects)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return resp

    def _csrf_and_tree(self):
        """Fetch /contactus and return (csrf_token, parsed_html_tree)."""
        resp = self._open("/contactus")
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        token = tree.xpath('//form[@action="/contactus/submit"]//input[@name="csrf_token"]/@value')[0]
        return token, tree

    def test_e1_contactus_form_renders_rubro_select_and_optional_subject(self):
        """GET /contactus exposes select[name=rubro] and non-required input[name=subject]."""
        csrf, tree = self._csrf_and_tree()
        self.assertTrue(tree.xpath('//form[@action="/contactus/submit"]//select[@name="rubro"]'))
        self.assertFalse(tree.xpath('//form[@action="/contactus/submit"]//input[@name="subject" and @required]'))

        resp = self._open(
            "/contactus/submit",
            data={
                "csrf_token": csrf,
                "name": "Gerencia Demo",
                "email_from": "gerencia@empresa.bo",
                "rubro": "commerce",
                "description": "Consulta sin asunto explícito.",
            },
            allow_redirects=False,
        )
        self.assertEqual(resp.status_code, 303)
        self.assertIn("/contactus-thank-you", resp.headers.get("Location", ""))

    def test_e4_recaptcha_block_and_ip_rate_limit_return_429(self):
        """Failed reCAPTCHA rejects submission and bursting past max per IP returns HTTP 429."""
        csrf, _ = self._csrf_and_tree()
        payload = {
            "csrf_token": csrf,
            "name": "Visitante",
            "email_from": "visitante@empresa.bo",
            "rubro": "services",
            "description": "Consulta de prueba.",
        }
        before = self.env["mail.mail"].sudo().search_count([])
        with patch.object(type(self.env["ir.http"]), "_verify_request_recaptcha_token", return_value=False):
            bot_resp = self._open("/contactus/submit", data=payload, allow_redirects=False)
        self.assertEqual(bot_resp.status_code, 200)
        self.assertEqual(self.env["mail.mail"].sudo().search_count([]), before)

        self.params.set_param("aei_website.contact_rate_limit_max", "2")
        self.params.set_param("aei_website.contact_rate_limit_window", "600")
        self.assertEqual(self._open("/contactus/submit", data=payload, allow_redirects=False).status_code, 303)
        self.assertEqual(self._open("/contactus/submit", data=payload, allow_redirects=False).status_code, 303)
        blocked = self._open("/contactus/submit", data=payload, allow_redirects=False)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(self.env["mail.mail"].sudo().search_count([]), before + 2)

    def test_e5_http_smtp_failure_returns_503_and_does_not_redirect_to_thank_you(self):
        """SMTP failure on POST /contactus/submit returns HTTP 503 with honest error, never 303."""
        self.env["ir.mail_server"].sudo().create(
            {"name": "Test Broken HTTP SMTP", "smtp_host": "smtp.example.test", "smtp_port": 587, "active": True}
        )
        csrf, _ = self._csrf_and_tree()
        err = SMTPAuthenticationError(535, b"Incorrect authentication data")
        with patch("odoo.addons.base.models.ir_mail_server.IrMailServer.send_email", side_effect=err), \
             mute_logger("odoo.addons.mail.models.mail_mail", "odoo.addons.aei_website"):
            resp = self._open(
                "/contactus/submit",
                data={"csrf_token": csrf, "name": "Visitante", "email_from": "visitante@empresa.bo",
                      "rubro": "commerce", "description": "Prueba de fallo SMTP."},
                allow_redirects=False,
            )
        self.assertEqual(resp.status_code, 503)
        self.assertIn("No pudimos entregar tu consulta", resp.text)
