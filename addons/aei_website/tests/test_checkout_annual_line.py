"""HU-12: an annual plan is billed as twelve months at the catalogue price and lasts twelve months."""
from datetime import date

from dateutil.relativedelta import relativedelta

from odoo.addons.aei_website.models.checkout.checkout_order_line import order_line_values
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestOrderLineValues(TransactionCase):
    """The line keeps the catalogue price and carries the discount, so months x price x discount = total."""

    def test_monthly_without_coupon_is_the_catalogue_price(self):
        self.assertEqual(order_line_values(349.0, 1, 349.0), (1.0, 349.0, 0.0))

    def test_annual_is_twelve_months_with_the_annual_discount(self):
        self.assertEqual(order_line_values(349.0, 12, 3350.40), (12.0, 349.0, 20.0))
        self.assertEqual(order_line_values(649.0, 12, 6230.40), (12.0, 649.0, 20.0))

    def test_annual_with_a_coupon_stacks_both_discounts(self):
        # 20% annual then 10% coupon on the annual total: 349 x 12 x 0.8 x 0.9 = 3015.36 (28% overall).
        self.assertEqual(order_line_values(349.0, 12, 3015.36), (12.0, 349.0, 28.0))

    def test_a_free_trial_costs_nothing(self):
        self.assertEqual(order_line_values(349.0, 1, 0.0), (1.0, 0.0, 0.0))


@tagged("post_install", "-at_install")
class TestAnnualOrder(TransactionCase):
    """The draft order of the checkout bills the exact annual amount without touching the catalogue."""

    def setUp(self):
        """Pick the Starter plan and a customer."""
        super().setUp()
        self.website = self.env["website"].browse(1)
        self.plan = next(p for p in self.env["product.template"].website_saas_plans() if p["key"] == "starter")
        self.partner = self.env["res.partner"].create({"name": "Ana", "email": "ana@acme.com.bo"})

    def _order(self, cycle):
        pricing = self.website._aei_checkout_pricing(self.plan["price"], cycle, "paid", "")
        months = 12 if cycle == "annual" else 1
        return self.website._aei_get_or_create_checkout_order(
            self.partner, self.plan, pricing["total_amount"], "Acme SRL", months=months,
        ), pricing

    def test_annual_order_is_twelve_months_at_the_catalogue_price(self):
        order, pricing = self._order("annual")
        line = order.order_line
        self.assertEqual((line.product_uom_qty, line.price_unit), (12.0, self.plan["price"]))
        self.assertAlmostEqual(order.amount_total, pricing["total_amount"], places=2)

    def test_monthly_order_is_one_month(self):
        order, pricing = self._order("monthly")
        self.assertEqual(order.order_line.product_uom_qty, 1.0)
        self.assertAlmostEqual(order.amount_total, pricing["total_amount"], places=2)

    def test_the_catalogue_price_is_not_changed(self):
        before = self.plan["price"]
        self._order("annual")
        again = next(p for p in self.env["product.template"].website_saas_plans() if p["key"] == "starter")
        self.assertEqual(again["price"], before)

    def test_the_subscription_lasts_twelve_months(self):
        order, _pricing = self._order("annual")
        order.action_confirm()
        sub = self.env["sale.subscription"].search([("sale_order_id", "=", order.id)], limit=1)
        self.assertTrue(sub)
        expected = date.today() + relativedelta(months=12)
        self.assertLessEqual(abs((sub.recurring_next_date - expected).days), 1)
