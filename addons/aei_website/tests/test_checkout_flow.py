"""HTTP tests for HU-05 checkout: read-only GET, POST company/QR isolation, and empty plans."""
from unittest.mock import patch

from lxml import html

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestCheckoutFlow(HttpCase):
    """Verify scenarios E1, E2, E3, and E4 of docs/specs/hu05-checkout.md."""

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

    def _csrf_token(self, path="/checkout?plan=starter&cycle=monthly&mode=paid&step=2"):
        """Load a checkout page and extract a valid CSRF token from its forms."""
        resp = self._open(path)
        self.assertEqual(resp.status_code, 200)
        tokens = html.fromstring(resp.content).xpath('//form//input[@name="csrf_token"]/@value')
        self.assertTrue(tokens, f"No CSRF token found on {path}")
        return tokens[0]

    def _create_unrelated_draft_order(self):
        """Create a regular draft order for the partner that checkout must never alter."""
        product = self.env["product.product"].sudo().create({
            "name": "Servicio Consultoria Ajeno",
            "list_price": 120.0,
            "type": "service",
        })
        order = self.env["sale.order"].sudo().create({
            "partner_id": self.partner.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 1.0, "price_unit": 120.0})],
        })
        return order, product

    def test_e1_get_step3_is_read_only_and_preserves_unrelated_draft_order(self):
        """GET /checkout?step=3&mode=paid must never write orders/transactions or call the bank."""
        unrelated_order, unrelated_product = self._create_unrelated_draft_order()
        orders_before = self.env["sale.order"].sudo().search_count([])
        tx_before = self.env["payment.transaction"].sudo().search_count([])

        with patch("requests.post") as mock_post:
            resp = self._open("/checkout?plan=starter&cycle=monthly&mode=paid&step=3")

        self.assertEqual(resp.status_code, 200)
        mock_post.assert_not_called()
        self.assertEqual(self.env["sale.order"].sudo().search_count([]), orders_before)
        self.assertEqual(self.env["payment.transaction"].sudo().search_count([]), tx_before)
        unrelated_order.invalidate_recordset()
        self.assertEqual(unrelated_order.order_line.product_id, unrelated_product)

        tree = html.fromstring(resp.content)
        forms = tree.xpath('//form[@action="/checkout/prepare-qr" and @method="post"]')
        self.assertEqual(len(forms), 1)
        self.assertTrue(forms[0].xpath('.//input[@name="csrf_token"]/@value'))

    def test_e2_post_company_prepares_qr_without_touching_unrelated_draft_order(self):
        """POST /checkout/company in paid mode creates an isolated order and QR transaction."""
        if not self.provider:
            self.skipTest("payment_qr_ganadero is not installed")
        self.provider.write({"state": "test"})
        unrelated_order, unrelated_product = self._create_unrelated_draft_order()
        token = self._csrf_token("/checkout?plan=starter&cycle=monthly&mode=paid&step=2")

        resp = self._open(
            "/checkout/company",
            data={
                "csrf_token": token,
                "plan": "starter",
                "cycle": "monthly",
                "mode": "paid",
                "kind": "company",
                "industry": "commerce",
                "name": "Constructora Andina SRL",
                "nit": "1020304050",
                "phone": "+591 70011223",
                "city": "Santa Cruz de la Sierra",
            },
            allow_redirects=False,
        )
        self.assertEqual(resp.status_code, 303)
        self.assertIn("step=3", resp.headers.get("Location", ""))

        unrelated_order.invalidate_recordset()
        self.assertEqual(unrelated_order.order_line.product_id, unrelated_product)

        step3 = self._open(resp.headers["Location"])
        self.assertEqual(step3.status_code, 200)
        unrelated_order.invalidate_recordset()
        self.assertEqual(unrelated_order.order_line.product_id, unrelated_product)
        tree = html.fromstring(step3.content)
        self.assertTrue(tree.xpath('//*[@data-aei-qr-poll]'))
        self.assertTrue(tree.xpath('//img[@alt="Código QR Banco Ganadero"]'))

    def test_e3_post_company_updates_partner_and_validates_required_fields(self):
        """POST /checkout/company persists partner data and returns to step 2 if name is blank."""
        token = self._csrf_token("/checkout?plan=pro&cycle=monthly&mode=trial&step=2")
        bad = self._open(
            "/checkout/company",
            data={"csrf_token": token, "plan": "pro", "cycle": "monthly", "mode": "trial", "name": "", "city": "La Paz"},
            allow_redirects=False,
        )
        self.assertEqual(bad.status_code, 303)
        self.assertIn("step=2", bad.headers.get("Location", ""))

        ok = self._open(
            "/checkout/company",
            data={
                "csrf_token": token,
                "plan": "pro",
                "cycle": "monthly",
                "mode": "trial",
                "kind": "person",
                "industry": "industry",
                "name": "Industrias Altiplano SA",
                "nit": "987654321",
                "phone": "+591 71122334",
                "city": "Cochabamba",
            },
            allow_redirects=False,
        )
        self.assertEqual(ok.status_code, 303)
        self.assertIn("step=3", ok.headers.get("Location", ""))
        self.partner.invalidate_recordset()
        self.assertEqual(self.partner.company_name, "Industrias Altiplano SA")
        self.assertEqual(self.partner.vat, "987654321")
        self.assertEqual(self.partner.city, "Cochabamba")
        self.assertEqual(self.partner.aei_account_kind, "person")
        self.assertEqual(self.partner.aei_business_industry, "industry")

        # Fresh session restores kind and industry from res.partner, and form view exposes them.
        ctx = self.env["website"].get_current_website().with_user(self.env.ref("base.user_admin")).aei_checkout_context(
            {"plan": "pro", "cycle": "monthly", "mode": "trial", "step": "2"}, {},
        )
        self.assertEqual(ctx["aei_company"]["kind"], "person")
        self.assertEqual(ctx["aei_company"]["industry"], "industry")
        partner_arch = self.env["res.partner"].get_view(view_type="form")["arch"]
        self.assertIn("aei_account_kind", partner_arch)
        self.assertIn("aei_business_industry", partner_arch)

    def test_e4_checkout_renders_safe_empty_state_when_no_plans_published(self):
        """GET /checkout returns HTTP 200 with a link to /contactus when no plans exist."""
        cat = self.env.ref("odoo_k8s_saas.product_category_odoo_saas", raise_if_not_found=False)
        self.env["product.template"].sudo().search([("categ_id", "=", cat.id)]).write({"aei_plan_public": False})

        resp = self._open("/checkout")
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        self.assertTrue(tree.xpath('//*[contains(@class, "aei-checkout-empty")]'))
        self.assertTrue(tree.xpath('//a[@href="/contactus"]'))
