"""Tests for HU-05 configurable annual discount and expiring coupon parameters."""
from datetime import date, timedelta
from decimal import Decimal

from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged

PARAM_ANNUAL = "aei_website.annual_discount_percent"
PARAM_CODE = "aei_website.coupon_code"
PARAM_RATE = "aei_website.coupon_discount_percent"
PARAM_EXPIRES = "aei_website.coupon_expires_at"


@tagged("post_install", "-at_install")
class TestCheckoutPricingSettings(TransactionCase):
    """System parameters and Settings > Website fields for annual discount and coupon."""

    def setUp(self):
        """Grab website record and ir.config_parameter helper."""
        super().setUp()
        self.website = self.env["website"].search([], limit=1)
        self.params = self.env["ir.config_parameter"].sudo()

    def test_defaults_and_settings_view_fields_exist(self):
        """Installed defaults match 20% annual and AEI10 10% without expiry, editable in Settings."""
        self.assertEqual(self.params.get_param(PARAM_ANNUAL), "20")
        self.assertEqual(self.params.get_param(PARAM_CODE), "AEI10")
        self.assertEqual(self.params.get_param(PARAM_RATE), "10")
        self.assertFalse(self.params.get_param(PARAM_EXPIRES))

        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        for field_name in (
            "aei_annual_discount_percent",
            "aei_coupon_code",
            "aei_coupon_discount_percent",
            "aei_coupon_expires_at",
        ):
            self.assertIn(field_name, arch)

        settings = self.env["res.config.settings"].create({
            "aei_annual_discount_percent": "15",
            "aei_coupon_code": "PROMO25",
            "aei_coupon_discount_percent": "25",
            "aei_coupon_expires_at": "2030-12-31",
        })
        settings.execute()
        self.assertEqual(self.params.get_param(PARAM_ANNUAL), "15")
        self.assertEqual(self.params.get_param(PARAM_CODE), "PROMO25")
        self.assertEqual(self.params.get_param(PARAM_RATE), "25")
        self.assertEqual(self.params.get_param(PARAM_EXPIRES), "2030-12-31")

    def test_invalid_percentages_and_bad_expiry_fail_safely(self):
        """Out-of-range percentages fall back to defaults and malformed expiry dates fail closed."""
        for bad in ("-5", "95", "not-a-number", ""):
            self.params.set_param(PARAM_ANNUAL, bad)
            self.assertEqual(self.website.aei_annual_discount_rate(), Decimal("0.20"), bad)
            self.params.set_param(PARAM_RATE, bad)
            self.assertEqual(self.website.aei_coupon_config()["rate"], Decimal("0.10"), bad)

        self.params.set_param(PARAM_CODE, "AEI10")
        self.params.set_param(PARAM_EXPIRES, "31/12/2030")
        result = self.website.aei_evaluate_coupon("AEI10")
        self.assertEqual(result["status"], "expired")
        self.assertEqual(result["code"], "")
        self.assertEqual(result["rate"], Decimal("0.00"))


@tagged("post_install", "-at_install")
class TestCheckoutCouponHttp(HttpCase):
    """Verify POST /checkout/coupon and dynamic discount labels over HTTP."""

    def setUp(self):
        """Load config parameter helper for HTTP scenarios."""
        super().setUp()
        self.params = self.env["ir.config_parameter"].sudo()

    def _open(self, path, data=None, allow_redirects=True):
        """Run url_open with Secure cookies relaxed on loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(path, data=data, allow_redirects=allow_redirects)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return response

    def _csrf(self, path):
        """Return a fresh CSRF token from the coupon form on the given checkout URL."""
        tree = html.fromstring(self._open(path).content)
        return tree.xpath('//form[@action="/checkout/coupon"]//input[@name="csrf_token"]/@value')[0]

    def test_custom_annual_discount_and_active_coupon_post(self):
        """Configured annual % and active coupon apply via POST /checkout/coupon and can be cleared."""
        tomorrow = (date.today() + timedelta(days=2)).isoformat()
        self.params.set_param(PARAM_ANNUAL, "15")
        self.params.set_param(PARAM_CODE, "PROMO20")
        self.params.set_param(PARAM_RATE, "20")
        self.params.set_param(PARAM_EXPIRES, tomorrow)

        start_url = "/checkout?plan=starter&cycle=annual&mode=paid&step=1"
        csrf = self._csrf(start_url)
        applied = self._open(
            "/checkout/coupon",
            data={"csrf_token": csrf, "plan": "starter", "cycle": "annual", "mode": "paid", "step": "1", "coupon": "promo20"},
            allow_redirects=True,
        )
        self.assertEqual(applied.status_code, 200)
        text = " ".join(html.fromstring(applied.content).text_content().split())
        self.assertIn("−15%", text)
        self.assertIn("Ahorro anual · 15%", text)
        self.assertIn("Cupón PROMO20 · 20%", text)
        # Starter 349 * 12 = 4188; 15% off = 628.20 -> 3559.80; 20% coupon = 711.96 -> 2847.84
        self.assertIn("Bs 2.847,84", text)

        cleared = self._open(
            "/checkout/coupon",
            data={
                "csrf_token": csrf,
                "plan": "starter",
                "cycle": "annual",
                "mode": "paid",
                "step": "1",
                "coupon": "PROMO20",
                "coupon_action": "clear",
            },
            allow_redirects=True,
        )
        cleared_text = " ".join(html.fromstring(cleared.content).text_content().split())
        self.assertNotIn("Cupón PROMO20 · 20%", cleared_text)
        self.assertIn("Bs 3.559,80", cleared_text)

    def test_expired_and_invalid_coupons_show_clear_feedback_and_zero_discount(self):
        """Expired and invalid coupons must apply no discount and show distinct feedback."""
        yesterday = (date.today() - timedelta(days=2)).isoformat()
        self.params.set_param(PARAM_CODE, "PROMO20")
        self.params.set_param(PARAM_RATE, "20")
        self.params.set_param(PARAM_EXPIRES, yesterday)

        csrf = self._csrf("/checkout?plan=starter&cycle=monthly&mode=paid&step=1")
        expired = self._open(
            "/checkout/coupon",
            data={"csrf_token": csrf, "plan": "starter", "cycle": "monthly", "mode": "paid", "step": "1", "coupon": "PROMO20"},
            allow_redirects=True,
        )
        expired_text = " ".join(html.fromstring(expired.content).text_content().split())
        self.assertIn("venció", expired_text.lower())
        self.assertIn("Bs 349,00", expired_text)

        self.params.set_param(PARAM_EXPIRES, "")
        invalid = self._open(
            "/checkout/coupon",
            data={"csrf_token": csrf, "plan": "starter", "cycle": "monthly", "mode": "paid", "step": "1", "coupon": "NOEXISTE"},
            allow_redirects=True,
        )
        invalid_text = " ".join(html.fromstring(invalid.content).text_content().split())
        self.assertIn("no es válido", invalid_text.lower())
        self.assertIn("Bs 349,00", invalid_text)

    def test_empty_or_zero_coupon_hides_form_and_ignores_submitted_codes(self):
        """Clearing coupon code in Settings or setting 0% hides the form and blocks discounts."""
        settings = self.env["res.config.settings"].create({"aei_coupon_code": False})
        settings.execute()

        page = self._open("/checkout?plan=starter&cycle=monthly&mode=paid&step=1&coupon=AEI10")
        self.assertEqual(page.status_code, 200)
        tree = html.fromstring(page.content)
        text = " ".join(tree.text_content().split())
        self.assertFalse(tree.xpath('//form[@action="/checkout/coupon"]'))
        self.assertNotIn("¿Tienes un cupón?", text)
        self.assertNotIn("AEI10", text)
        self.assertIn("Bs 349,00", text)

        self.params.set_param(PARAM_CODE, "PROMO20")
        self.params.set_param(PARAM_RATE, "0")
        zero_page = self._open("/checkout?plan=starter&cycle=monthly&mode=paid&step=1&coupon=PROMO20")
        zero_tree = html.fromstring(zero_page.content)
        self.assertFalse(zero_tree.xpath('//form[@action="/checkout/coupon"]'))
        self.assertIn("Bs 349,00", " ".join(zero_tree.text_content().split()))

        self.params.set_param(PARAM_RATE, "15")
        restored = html.fromstring(self._open("/checkout?plan=starter&cycle=monthly&mode=paid&step=1").content)
        self.assertEqual(len(restored.xpath('//form[@action="/checkout/coupon"]')), 1)
