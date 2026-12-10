"""HTTP tests for HU-05 checkout confirmation, CSRF enforcement, and /shop/cart redirects."""
from datetime import timedelta
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse

from lxml import html

from odoo import fields
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestCheckoutConfirmAndCart(HttpCase):
    """Verify scenarios E2 (CSRF), E6 (confirm), and E7 (/shop/cart redirects) of HU-05."""

    def setUp(self):
        """Authenticate as admin and resolve partner and payment provider."""
        super().setUp()
        self.authenticate("admin", "admin")
        self.partner = self.env.ref("base.user_admin").partner_id
        self.provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)

    def _open(self, path, data=None, allow_redirects=True):
        """Run url_open with Secure cookies relaxed for HttpCase loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(path, data=data, allow_redirects=allow_redirects)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return response

    def _csrf_token(self, path="/checkout?plan=starter&cycle=monthly&mode=trial&step=2"):
        """Load a checkout page and extract a valid CSRF token from its forms."""
        resp = self._open(path)
        self.assertEqual(resp.status_code, 200)
        tokens = html.fromstring(resp.content).xpath('//form//input[@name="csrf_token"]/@value')
        self.assertTrue(tokens, f"No CSRF token found on {path}")
        return tokens[0]

    def test_e2_post_routes_reject_requests_without_csrf_token(self):
        """Every state-changing checkout POST route enforces Odoo CSRF protection."""
        with mute_logger("odoo.http"):
            for route in ("/checkout/prepare-qr", "/checkout/company", "/checkout/confirm"):
                resp = self._open(route, data={"plan": "starter", "mode": "paid"}, allow_redirects=False)
                self.assertIn(resp.status_code, (400, 403), route)

    def test_e6_confirm_trial_and_demo_paid_and_block_enabled_manual_confirm(self):
        """POST /checkout/confirm enforces accept_terms, handles trial/demo paid, and blocks real mode."""
        token = self._csrf_token("/checkout?plan=starter&cycle=monthly&mode=trial&step=2")
        self._open(
            "/checkout/company",
            data={"csrf_token": token, "plan": "starter", "cycle": "monthly", "mode": "trial", "name": "Demo SRL", "city": "Tarija"},
            allow_redirects=False,
        )

        # Missing accept_terms stays on step 3.
        no_terms = self._open(
            "/checkout/confirm",
            data={"csrf_token": token, "plan": "starter", "cycle": "monthly", "mode": "trial"},
            allow_redirects=False,
        )
        self.assertEqual(no_terms.status_code, 303)
        self.assertIn("step=3", no_terms.headers.get("Location", ""))

        # Trial confirmation succeeds without touching external K8s APIs.
        with patch("requests.post", return_value=MagicMock(status_code=200, json=lambda: {})), \
             patch("requests.get", return_value=MagicMock(status_code=200, json=lambda: {})), \
             mute_logger("odoo.addons.odoo_k8s_saas"):
            trial_ok = self._open(
                "/checkout/confirm",
                data={"csrf_token": token, "plan": "starter", "cycle": "monthly", "mode": "trial", "accept_terms": "1"},
                allow_redirects=False,
            )
        self.assertEqual(trial_ok.status_code, 303)
        self.assertIn("step=done", trial_ok.headers.get("Location", ""))
        sub = self.env["sale.subscription"].sudo().search([("partner_id", "=", self.partner.id)], order="id desc", limit=1)
        if sub:
            self.assertEqual(sub.recurring_next_date, fields.Date.today() + timedelta(days=15))

        if not self.provider:
            return
        # Demo paid confirmation succeeds; enabled provider rejects manual confirmation.
        self.provider.write({"state": "test"})
        with patch("requests.post", return_value=MagicMock(status_code=200, json=lambda: {})), \
             patch("requests.get", return_value=MagicMock(status_code=200, json=lambda: {})), \
             mute_logger("odoo.addons.odoo_k8s_saas"):
            paid_ok = self._open(
                "/checkout/confirm",
                data={"csrf_token": token, "plan": "starter", "cycle": "monthly", "mode": "paid", "accept_terms": "1"},
                allow_redirects=False,
            )
        self.assertEqual(paid_ok.status_code, 303)
        self.assertIn("step=done", paid_ok.headers.get("Location", ""))

        self.provider.write({"state": "enabled"})
        with patch.object(type(self.env["website"]), "_aei_prepare_qr_transaction", return_value={"is_demo": False}):
            blocked = self._open(
                "/checkout/confirm",
                data={"csrf_token": token, "plan": "starter", "cycle": "monthly", "mode": "paid", "accept_terms": "1"},
                allow_redirects=False,
            )
        self.assertEqual(blocked.status_code, 303)
        self.assertIn("step=3", blocked.headers.get("Location", ""))

    def test_e7_cart_update_and_shop_cart_redirect_to_checkout(self):
        """Both /shop/cart/update with aei_* params and /shop/cart with a SaaS plan redirect to /checkout."""
        plans = self.env["product.template"].website_saas_plans()
        pro = next(p for p in plans if p["key"] == "pro")
        token = self._csrf_token("/checkout?plan=pro&cycle=monthly&mode=paid&step=2")

        upd = self._open(
            "/shop/cart/update",
            data={"csrf_token": token, "product_id": str(pro["variant_id"]), "aei_mode": "trial", "aei_cycle": "annual"},
            allow_redirects=False,
        )
        self.assertEqual(upd.status_code, 303)
        parsed = urlparse(upd.headers.get("Location", ""))
        self.assertEqual(parsed.path, "/checkout")
        qs = parse_qs(parsed.query)
        self.assertEqual((qs["plan"][0], qs["cycle"][0], qs["mode"][0]), ("pro", "annual", "trial"))

        # Add SaaS plan to the normal website cart and verify GET /shop/cart redirects to /checkout.
        self._open(
            "/shop/cart/update",
            data={"csrf_token": token, "product_id": str(pro["variant_id"]), "add_qty": "1"},
            allow_redirects=False,
        )
        cart_resp = self._open("/shop/cart", allow_redirects=False)
        self.assertEqual(cart_resp.status_code, 303)
        cart_parsed = urlparse(cart_resp.headers.get("Location", ""))
        self.assertEqual(cart_parsed.path, "/checkout")
        self.assertEqual(parse_qs(cart_parsed.query)["plan"][0], "pro")
