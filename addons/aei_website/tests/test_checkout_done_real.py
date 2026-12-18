"""HU-13: the confirmation screen only shows a real purchase, with the real data of the customer."""
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCheckoutDoneIsReal(TransactionCase):
    """Step Done is built from the customer's environment, order and subscription, never from the URL."""

    def setUp(self):
        """Create a logged-in customer, the Starter plan and a way to put the QR provider in any state."""
        super().setUp()
        self.user = new_test_user(self.env, login="buyer", groups="base.group_portal")
        self.website = self.env["website"].browse(1).with_user(self.user)
        self.plan = next(p for p in self.env["product.template"].website_saas_plans() if p["key"] == "starter")
        self.provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        if not self.provider:
            self.skipTest("payment_qr_ganadero is not installed")

    def _buy(self, trial=False, state="ready", url="https://acme-done.aeisoftware.com"):
        """Confirm an order for the customer and create its environment (as a payment or a trial would)."""
        partner = self.user.partner_id
        site = self.env["website"].browse(1)
        order = site._aei_get_or_create_checkout_order(partner, self.plan, 0.0, "Acme SRL", months=1)
        order.sudo().action_confirm()
        return self.env["saas.instance"].sudo().create({
            "name": "Acme", "tenant_id": "acme-done", "partner_id": partner.id, "sale_order_id": order.id,
            "state": state, "url": url, "is_trial": trial, "admin_password": "Dem0Passw0rd",
        })

    def _context(self, **params):
        return self.website.aei_checkout_context(dict(params, plan="starter", step="done"), {})

    def test_without_a_purchase_the_screen_sends_the_customer_to_step_one(self):
        ctx = self._context()
        self.assertEqual(ctx["aei_step"], "1")
        self.assertFalse(ctx["aei_done"])

    def test_the_url_cannot_fake_the_plan_or_the_status(self):
        self._buy(trial=True)
        done = self._context(plan="advanced", mode="paid")["aei_done"]
        self.assertEqual(done["plan_name"], "Starter")
        self.assertEqual(done["status_label"], "En prueba")

    def test_the_validity_comes_from_the_real_subscription(self):
        instance = self._buy(trial=True)
        subscription = self.env["sale.subscription"].sudo().search([("sale_order_id", "=", instance.sale_order_id.id)])
        self.assertTrue(subscription)
        subscription.recurring_next_date = "2027-03-05"
        self.assertEqual(self._context()["aei_done"]["end_date"], "05 Mar 2027")

    def test_a_real_provider_gets_https_and_never_the_password(self):
        self.provider.state = "enabled"
        self._buy(url="http://acme-done.aeisoftware.com")
        done = self._context()["aei_done"]
        self.assertEqual(done["login_url"], "https://acme-done.aeisoftware.com/web/login")
        self.assertEqual(done["demo_password"], "")

    def test_a_provider_that_is_not_configured_never_shows_the_password(self):
        self.provider.state = "disabled"
        self._buy()
        done = self._context()["aei_done"]
        self.assertEqual(done["demo_password"], "")
        self.assertTrue(done["login_url"].startswith("https://"))

    def test_the_demo_password_is_shown_once(self):
        self.provider.state = "test"
        self._buy()
        self.assertEqual(self._context()["aei_done"]["demo_password"], "Dem0Passw0rd")
        self.assertEqual(self._context()["aei_done"]["demo_password"], "")

    def test_an_environment_still_in_preparation_has_no_link_yet(self):
        self._buy(state="provisioning")
        done = self._context()["aei_done"]
        self.assertFalse(done["env_ready"])
        self.assertFalse(done["login_url"])
