"""End-to-end tests for password reset, anti-enumeration, savepoint, and reCAPTCHA (HU-07)."""
import re
from unittest.mock import patch
from urllib.parse import unquote

from lxml import html

from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestPasswordResetHardening(HttpCase):
    """Verify scenarios E1, E2, and E4 of docs/specs/hu07-auth-hardening.md."""

    def setUp(self):
        """Enable password reset and create an isolated portal test user."""
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_param("auth_signup.reset_password", "True")
        portal_group = self.env.ref("base.group_portal")
        self.test_email = "hu07.reset.test@example.test"
        self.old_password = "OldPassword!2026"
        self.new_password = "NewPassword!2026"
        self.reset_user = self.env["res.users"].sudo().create({
            "name": "Usuario Prueba Reset",
            "login": self.test_email,
            "email": self.test_email,
            "password": self.old_password,
            "groups_id": [(6, 0, [portal_group.id])],
        })

    def _open(self, path, data=None, allow_redirects=True):
        """Run url_open with Secure cookies relaxed on loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        resp = self.url_open(path, data=data, allow_redirects=allow_redirects)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return resp

    def _csrf_token(self, path):
        """Fetch path and extract the CSRF token from its form."""
        resp = self._open(path)
        self.assertEqual(resp.status_code, 200, path)
        tokens = html.fromstring(resp.content).xpath('//form//input[@name="csrf_token"]/@value')
        self.assertTrue(tokens, f"Missing csrf_token on {path}")
        return tokens[0]

    def test_e1_full_password_reset_flow_updates_password_and_allows_login(self):
        """Request reset link -> open token URL -> set new password -> log in with new password."""
        sent_messages = []

        def _capture_email(server, message, *args, **kwargs):
            sent_messages.append(message)
            return "fake-msg-id"

        csrf = self._csrf_token("/web/reset_password")
        with patch("odoo.addons.base.models.ir_mail_server.IrMailServer.send_email", new=_capture_email):
            req_resp = self._open(
                "/web/reset_password",
                data={"csrf_token": csrf, "login": self.test_email},
                allow_redirects=False,
            )
        self.assertEqual(req_resp.status_code, 200)
        self.assertEqual(req_resp.headers.get("X-Frame-Options"), "SAMEORIGIN")
        self.assertIn("frame-ancestors 'self'", req_resp.headers.get("Content-Security-Policy", ""))
        self.assertTrue(sent_messages, "Expected reset_password to send a reset email")

        email_body = "".join(
            part.get_payload(decode=True).decode("utf-8", errors="ignore")
            for part in sent_messages[-1].walk()
            if part.get_content_maintype() == "text"
        )
        match = re.search(r"/web/reset_password\?[^\"'\s<>]*token=([^&\"'\s<>]+)", email_body)
        self.assertTrue(match, "Expected /web/reset_password?...token=... link in reset email")
        token = unquote(match.group(1))

        token_path = f"/web/reset_password?token={token}"
        token_csrf = self._csrf_token(token_path)
        with patch("odoo.addons.base.models.ir_mail_server.IrMailServer.send_email", return_value="fake-msg-id") as mail_mock:
            change_resp = self._open(
                "/web/reset_password",
                data={
                    "csrf_token": token_csrf,
                    "token": token,
                    "login": self.test_email,
                    "name": self.reset_user.name,
                    "password": self.new_password,
                    "confirm_password": self.new_password,
                },
                allow_redirects=False,
            )
        # Must NOT re-send a reset e-mail; must complete password change and log in (redirect).
        mail_mock.assert_not_called()
        self.assertIn(change_resp.status_code, (302, 303), "Expected redirect after password change")

        # Verify old password fails and new password authenticates via /web/login.
        self.opener.cookies.clear()
        login_csrf = self._csrf_token("/web/login")
        bad_login = self._open(
            "/web/login",
            data={"csrf_token": login_csrf, "login": self.test_email, "password": self.old_password, "type": "password"},
            allow_redirects=False,
        )
        self.assertEqual(bad_login.status_code, 200, "Old password must be rejected")

        ok_login = self._open(
            "/web/login",
            data={"csrf_token": login_csrf, "login": self.test_email, "password": self.new_password, "type": "password"},
            allow_redirects=False,
        )
        self.assertIn(ok_login.status_code, (302, 303), "New password must succeed on /web/login")

    def test_e2_anti_enumeration_returns_identical_response_and_protects_logs(self):
        """Existing and non-existing accounts must produce the exact same status and message."""
        missing_email = "does.not.exist.hu07@example.test"
        with patch("odoo.addons.base.models.ir_mail_server.IrMailServer.send_email", return_value="fake-msg-id"):
            csrf_a = self._csrf_token("/web/reset_password")
            resp_a = self._open("/web/reset_password", data={"csrf_token": csrf_a, "login": self.test_email})
            self.opener.cookies.clear()
            csrf_b = self._csrf_token("/web/reset_password")
            with self.assertLogs("odoo.addons.saas_security_hardening", level="INFO") as captured:
                resp_b = self._open("/web/reset_password", data={"csrf_token": csrf_b, "login": missing_email})

        self.assertEqual(resp_a.status_code, 200)
        self.assertEqual(resp_b.status_code, 200)
        main_a = " ".join(html.fromstring(resp_a.content).xpath("string(//main)").split())
        main_b = " ".join(html.fromstring(resp_b.content).xpath("string(//main)").split())
        self.assertTrue(main_a)
        self.assertEqual(main_a, main_b)
        self.assertIn("Si existe una cuenta asociada a ese correo electrónico", main_a)
        self.assertNotIn(self.test_email, main_a)
        self.assertNotIn(missing_email, main_b)
        self.assertFalse(any(missing_email in line for line in captured.output))

    def test_e2_savepoint_keeps_transaction_healthy_on_sql_failure(self):
        """A SQL error inside reset_password must roll back a savepoint and still render HTTP 200."""
        def _broken_reset(records, login):
            records.env.cr.execute("SELECT 1 / 0")

        csrf = self._csrf_token("/web/reset_password")
        with patch("odoo.addons.auth_signup.models.res_users.ResUsers.reset_password", new=_broken_reset), \
             mute_logger("odoo.sql_db", "odoo.addons.saas_security_hardening"):
            resp = self._open("/web/reset_password", data={"csrf_token": csrf, "login": self.test_email})
        self.assertEqual(resp.status_code, 200)

    def test_e2_preserves_recaptcha_and_reset_password_enabled(self):
        """ReCAPTCHA rejection and disabled reset_password must both prevent reset_password()."""
        csrf = self._csrf_token("/web/reset_password")
        with patch.object(type(self.env["ir.http"]), "_verify_request_recaptcha_token", return_value=False), \
             patch("odoo.addons.auth_signup.models.res_users.ResUsers.reset_password") as mock_reset:
            bot_resp = self._open("/web/reset_password", data={"csrf_token": csrf, "login": self.test_email})
        mock_reset.assert_not_called()
        self.assertEqual(bot_resp.status_code, 200)
        self.assertIn("reCaptcha", bot_resp.text)

        self.env["ir.config_parameter"].sudo().set_param("auth_signup.reset_password", "False")
        with patch("odoo.addons.auth_signup.models.res_users.ResUsers.reset_password") as mock_reset, \
             mute_logger("odoo.http"):
            off_resp = self._open("/web/reset_password", data={"csrf_token": csrf, "login": self.test_email})
        mock_reset.assert_not_called()
        self.assertEqual(off_resp.status_code, 404)

    def test_e4_invalid_token_hides_submit_button(self):
        """An invalid reset token shows the error and hides the submit button."""
        resp = self._open("/web/reset_password?token=invalid-token-hu07")
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        self.assertTrue(tree.xpath('//*[contains(@class, "aei-form-error")]'))
        self.assertFalse(tree.xpath('//form//button[@type="submit"]'))
        self.assertTrue(tree.xpath('//a[starts-with(@href, "/web/login")]'))
