"""HU-12 E2: who gets an environment and when, seen from the checkout."""
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

PATCH_PROVISION = "odoo.addons.odoo_k8s_saas.models.saas_instance.SaasInstance.action_provision"


@tagged("post_install", "-at_install", "saas_provision")
class TestEnvironmentRules(TransactionCase):
    """Trial: one per company. Paid: never before an invoice is paid."""

    def setUp(self):
        """Prepare two customers of the same company and silence the portal and the mail server."""
        super().setUp()
        self.Instance = self.env["saas.instance"]
        self.plan = next(p for p in self.env["product.template"].website_saas_plans() if p["key"] == "starter")
        self.ana = self._user("ana_trial", "Ana", vat="1023456")
        self.beto = self._user("beto_trial", "Beto", vat="1023-456")
        self.mail = patch.object(type(self.env.ref("odoo_k8s_saas.mail_template_instance_provisioned")), "send_mail")
        self.send_mail = self.mail.start()
        self.addCleanup(self.mail.stop)
        provision = patch(PATCH_PROVISION, autospec=True, side_effect=lambda rec: rec.write({"state": "provisioning"}))
        self.provision = provision.start()
        self.addCleanup(provision.stop)

    def _user(self, login, name, vat):
        """Create a portal user whose partner carries the company data."""
        partner = self.env["res.partner"].create({
            "name": name, "email": f"{login}@acme.com.bo", "vat": vat, "company_name": "Acme SRL",
        })
        return self.env["res.users"].create({
            "name": name, "login": login, "partner_id": partner.id,
            "groups_id": [(6, 0, [self.env.ref("base.group_portal").id])],
        })

    def _trial(self, user, session=None):
        session = {"aei_checkout_company": {"name": "Acme SRL"}} if session is None else session
        website = self.env["website"].with_user(user)
        return website.aei_confirm_checkout("starter", "monthly", "trial", "", session), session

    def test_a_trial_starts_one_flagged_environment_and_tells_the_customer(self):
        order_id, _session = self._trial(self.ana)
        instances = self.Instance.search([("sale_order_id", "=", order_id)])
        self.assertEqual(len(instances), 1)
        self.assertTrue(instances.is_trial)
        self.assertEqual(instances.tenant_id, "acme-srl")
        self.assertEqual(self.send_mail.call_count, 1)

    def test_a_colleague_of_the_same_company_cannot_start_a_second_trial(self):
        self._trial(self.ana)
        before = self.Instance.search_count([])
        confirmed, session = self._trial(self.beto)
        self.assertFalse(confirmed)
        self.assertEqual(session.get("aei_checkout_error"), "trial_used")
        self.assertEqual(self.Instance.search_count([]), before)

    def test_confirming_a_paid_order_by_hand_creates_no_environment(self):
        partner = self.ana.partner_id
        website = self.env["website"].with_user(self.ana)
        order = website._aei_get_or_create_checkout_order(
            partner.sudo(), self.plan, 349.0, "Acme SRL", {"aei_checkout_company": {}},
        )
        order.sudo().action_confirm()
        subscription = self.env["sale.subscription"].sudo().search([("sale_order_id", "=", order.id)], limit=1)
        self.assertTrue(subscription, "the order must have produced a subscription for this test to mean anything")
        stage = self.env.ref("subscription_oca.subscription_stage_in_progress")
        subscription.write({"stage_id": stage.id})
        self.assertFalse(self.Instance.search([("sale_order_id", "=", order.id)]))

    def test_unpaid_invoice_creates_no_environment(self):
        """Confirming and invoicing a paid order without payment must not start an environment."""
        partner = self.ana.partner_id
        website = self.env["website"].with_user(self.ana)
        order = website._aei_get_or_create_checkout_order(
            partner.sudo(), self.plan, 349.0, "Acme SRL", {"aei_checkout_company": {}},
        )
        order.sudo().action_confirm()
        invoice = order.sudo()._create_invoices(final=True)
        invoice.action_post()
        self.assertEqual(invoice.payment_state, "not_paid")
        self.assertFalse(self.Instance.search([("sale_order_id", "=", order.id)]))

    def test_a_paid_checkout_reconciles_invoice_and_starts_one_environment(self):
        """A confirmed QR transaction reconciles its invoice and provisions without manual steps."""
        provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        if not provider:
            self.skipTest("payment_qr_ganadero is not installed")
        provider.state = "test"
        # Production invoices the order as soon as the bank confirms the payment.
        self.env["ir.config_parameter"].sudo().set_param("sale.automatic_invoice", "True")
        self.env["res.currency"].with_context(active_test=False).search([("name", "=", "BOB")]).active = True
        website = self.env["website"].with_user(self.ana)
        session = {"aei_checkout_company": {"name": "Acme SRL"}}
        order_id = website.aei_confirm_checkout("starter", "monthly", "paid", "", session)
        order = self.env["sale.order"].browse(order_id)
        tx = order.transaction_ids[:1]
        invoice = order.invoice_ids[:1]
        self.assertTrue(tx.operation, "transaction must carry an operation so Odoo reconciles its invoice")
        self.assertTrue(tx.payment_id, "post-processing must create an account.payment")
        self.assertIn(
            invoice.payment_state,
            ("in_payment", "paid"),
            f"QR payment must reconcile the invoice automatically (got {invoice.payment_state})",
        )
        self.assertAlmostEqual(invoice.amount_residual, 0.0, places=2)
        instances = self.Instance.search([("sale_order_id", "=", order_id)])
        self.assertEqual(len(instances), 1, f"invoice={invoice.payment_state}")
        self.assertFalse(instances.is_trial)
        self.assertEqual(instances.tenant_id, "acme-srl")
        self.assertEqual(self.send_mail.call_count, 1)
