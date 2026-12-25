# -*- coding: utf-8 -*-
"""HU-16: checkout never exposes demo credentials or demo flags when AEI_BANK_SIMULATION=0."""

import os
from unittest.mock import patch

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCheckoutSimulationLock(TransactionCase):
    """Checkout Step Done and QR lookup respect AEI_BANK_SIMULATION=0."""

    def setUp(self):
        """Create a portal buyer and a ready environment linked to a confirmed order."""
        super().setUp()
        self.provider = self.env["payment.provider"].sudo().search(
            [("code", "=", "qr_ganadero")], limit=1,
        )
        if not self.provider:
            self.skipTest("payment_qr_ganadero is not installed")
        self.user = new_test_user(self.env, login="buyer_hu16", groups="base.group_portal")
        self.website = self.env["website"].browse(1).with_user(self.user)
        self.plan = next(
            p for p in self.env["product.template"].website_saas_plans() if p["key"] == "starter"
        )
        self.provider.state = "test"
        order = self.env["website"].browse(1)._aei_get_or_create_checkout_order(
            self.user.partner_id, self.plan, 0.0, "HU16 Lock SRL", months=1,
        )
        order.sudo().action_confirm()
        self.instance = self.env["saas.instance"].sudo().create({
            "name": "HU16 Lock",
            "tenant_id": "hu16-lock",
            "partner_id": self.user.partner_id.id,
            "sale_order_id": order.id,
            "state": "ready",
            "url": "http://hu16-lock.aeisoftware.com",
            "admin_password": "DemoPasswordLocked1",
        })

    def test_done_summary_hides_demo_password_when_simulation_disabled(self):
        """With AEI_BANK_SIMULATION=0, demo_password stays empty and login URL uses HTTPS."""
        with patch.dict(os.environ, {"AEI_BANK_SIMULATION": "0"}):
            done = self.website._aei_build_done_summary()
        self.assertEqual(done["demo_password"], "")
        self.assertTrue(done["login_url"].startswith("https://"))
        self.assertFalse(self.instance.demo_password_shown)

    def test_qr_read_sets_is_demo_false_when_simulation_disabled(self):
        """With AEI_BANK_SIMULATION=0, _aei_read_qr_transaction reports is_demo=False."""
        with patch.dict(os.environ, {"AEI_BANK_SIMULATION": "0"}):
            qr_state = self.website._aei_read_qr_transaction(self.plan, 0.0, {})
        self.assertFalse(qr_state["is_demo"])
