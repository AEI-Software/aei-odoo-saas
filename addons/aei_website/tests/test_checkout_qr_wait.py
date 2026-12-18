"""HU-11B: Step 3 gives the browser what it needs to wait safely, and a customer can renew an old QR."""
from datetime import timedelta

from lxml import html

from odoo import fields
from odoo.tests import HttpCase, tagged

STEP3 = "/checkout?plan=starter&cycle=monthly&mode=paid&step=3"
PREPARE = "/checkout/prepare-qr"


@tagged("post_install", "-at_install")
class TestCheckoutQrWait(HttpCase):
    """Demo-mode QR (no bank): the page carries the signed token, a deadline and a renewal form."""

    def setUp(self):
        super().setUp()
        self.provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        if not self.provider:
            self.skipTest("payment_qr_ganadero is not installed")
        self.provider.state = "test"
        self.authenticate("admin", "admin")

    def _open(self, path, data=None):
        """url_open on loopback HTTP, where the hardened Secure cookies must be relaxed."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(path, data=data)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return response

    def _csrf(self):
        tree = html.fromstring(self._open(STEP3).content)
        return tree.xpath('//form[@action="/checkout/prepare-qr"]//input[@name="csrf_token"]/@value')[0]

    def _prepare(self, **extra):
        data = {"csrf_token": self._csrf(), "plan": "starter", "cycle": "monthly", "mode": "paid"}
        response = self._open(PREPARE, data=dict(data, **extra))
        self.assertEqual(response.status_code, 200)
        return html.fromstring(response.content)

    def _open_transactions(self):
        return self.env["payment.transaction"].sudo().search(
            [("provider_code", "=", "qr_ganadero"), ("state", "in", ["draft", "pending"])]
        )

    def test_step3_carries_token_deadline_and_a_hidden_renewal_form(self):
        tree = self._prepare()
        status = tree.xpath('//*[@data-aei-qr-poll]')[0]
        self.assertTrue(status.get("data-aei-access-token"))
        self.assertTrue(0 < int(status.get("data-aei-expires-in")) <= 1800)
        renew = tree.xpath('//*[contains(@class, "aei-qr-expired")]')[0]
        self.assertIn("hidden", renew.attrib)
        self.assertEqual(renew.xpath('.//input[@name="renew"]/@value'), ["1"])
        self.assertEqual(renew.xpath('.//form/@action'), ["/checkout/prepare-qr"])

    def test_renewing_replaces_the_open_qr_with_a_new_one(self):
        self._prepare()
        old = self._open_transactions()
        self.assertEqual(len(old), 1)
        self._prepare(renew="1")
        self.assertEqual(old.state, "cancel")
        current = self._open_transactions()
        self.assertEqual(len(current), 1)
        self.assertNotEqual(current.qr_ganadero_qr_id, old.qr_ganadero_qr_id)

    def test_preparing_again_without_renew_keeps_the_same_qr(self):
        self._prepare()
        first = self._open_transactions()
        self._prepare()
        self.assertEqual(self._open_transactions(), first)

    def test_expired_qr_renders_zero_seconds_and_local_urls(self):
        """A QR older than 30 minutes reports expires_in=0 and keeps local status/done routes."""
        self._prepare()
        tx = self._open_transactions()
        old = fields.Datetime.now() - timedelta(minutes=35)
        self.env.cr.execute("UPDATE payment_transaction SET create_date = %s WHERE id = %s", (old, tx.id))
        tx.invalidate_recordset()
        tree = html.fromstring(self._open(STEP3).content)
        status = tree.xpath('//*[@data-aei-qr-poll]')[0]
        self.assertEqual(status.get("data-aei-expires-in"), "0")
        for attr in ("data-aei-status-url", "data-aei-done-url"):
            url = status.get(attr, "")
            self.assertTrue(url.startswith("/") and not url.startswith("//"), f"Non-local {attr}: {url}")
