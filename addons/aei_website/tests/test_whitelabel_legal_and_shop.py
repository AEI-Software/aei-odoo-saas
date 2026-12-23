# -*- coding: utf-8 -*-
"""HU-19: privacy policy (/privacy), support conditions (/terms#soporte), Spanish auth titles, and /shop redirects."""

from lxml import html

from odoo.tests import HttpCase, tagged

PLAN_XMLIDS = (
    "aei_website.product_saas_plan_starter",
    "aei_website.product_saas_plan_pro",
    "aei_website.product_saas_plan_enterprise",
)


@tagged("post_install", "-at_install")
class TestWhiteLabelLegalAndShop(HttpCase):
    """Verify the remaining HU-19 white-label, legal, support SLA, and residual /shop behaviors."""

    def _open_html(self, path):
        """Fetch a public route expecting HTTP 200 and return (response, parsed HTML tree)."""
        response = self.url_open(path)
        self.assertEqual(response.status_code, 200, msg=f"Unexpected status for {path}")
        return response, html.fromstring(response.content)

    def test_privacy_page_is_spanish_branded_and_linked_from_footer(self):
        """GET /privacy renders AEI's Spanish privacy policy and is linked in the shared footer."""
        _resp, tree = self._open_html("/privacy")
        title = (tree.xpath("string(//title)") or "").strip()
        self.assertIn("Política de privacidad", title)
        self.assertIn("AEI Software", title)
        self.assertTrue(tree.xpath('//header[contains(@class, "aei-site-header")]'))
        self.assertTrue(tree.xpath('//footer[contains(@class, "aei-footer")]'))
        text = " ".join(tree.xpath('string(//div[@id="wrap"])').split()).lower()
        self.assertNotIn("odoo", text)
        self.assertNotIn("mercantil", text)
        self.assertIn("privacidad", text)
        self.assertIn("respaldos", text)

        _home_resp, home_tree = self._open_html("/")
        footer = home_tree.xpath('//footer[contains(@class, "aei-footer")]')[0]
        self.assertTrue(footer.xpath('.//a[@href="/terms"]'))
        self.assertTrue(footer.xpath('.//a[@href="/privacy"]'))

    def test_terms_includes_support_sla_privacy_link_and_v1_backup_copy(self):
        """GET /terms publishes support hours, response times, scope, /privacy link, and v1.0 backup wording."""
        _resp, tree = self._open_html("/terms")
        support = tree.xpath('//*[@id="soporte"]')
        self.assertTrue(support, "Missing #soporte section in /terms")
        text = " ".join(tree.text_content().split())
        for expected in (
            "2 horas hábiles",
            "4 horas hábiles",
            "1 día hábil",
            "Incluye",
            "No incluye",
            "solicitar un respaldo completo",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("descargar un respaldo completo desde tu cuenta", text)
        self.assertTrue(tree.xpath('//a[@href="/privacy"]'))

    def test_auth_pages_use_spanish_titles_without_third_party_branding(self):
        """Login, signup, and password reset pages set Spanish AEI titles."""
        expected_titles = (
            ("/web/login", "Iniciar sesión"),
            ("/web/signup", "Crear cuenta"),
            ("/web/reset_password", "Recuperar contraseña"),
        )
        for path, phrase in expected_titles:
            _resp, tree = self._open_html(path)
            title = (tree.xpath("string(//title)") or "").strip()
            self.assertIn(phrase, title, msg=f"{path} title was {title!r}")
            self.assertIn("AEI Software", title, msg=f"{path} title was {title!r}")
            lowered = title.lower()
            for banned in ("odoo", "login", "sign up", "reset password"):
                self.assertNotIn(banned, lowered, msg=f"{path} title leaked {banned!r}: {title!r}")

    def test_shop_redirects_to_pricing_and_plan_product_redirects_to_checkout(self):
        """Direct visits to /shop or a SaaS plan product URL redirect away from the generic shop."""
        shop_resp = self.url_open("/shop", allow_redirects=False)
        self.assertIn(shop_resp.status_code, (301, 302, 303))
        self.assertTrue(
            shop_resp.headers.get("Location", "").endswith("/pricing#planes"),
            msg=f"Unexpected /shop redirect: {shop_resp.headers.get('Location')}",
        )

        starter = self.env.ref("aei_website.product_saas_plan_starter")
        product_url = starter.website_url
        self.assertTrue(product_url and product_url.startswith("/shop/"))
        prod_resp = self.url_open(product_url, allow_redirects=False)
        self.assertIn(prod_resp.status_code, (301, 302, 303))
        location = prod_resp.headers.get("Location", "")
        self.assertIn("/checkout?", location)
        self.assertIn("plan=starter", location)

    def test_published_plan_descriptions_have_no_foreign_brand(self):
        """Published SaaS plan descriptions never mention Odoo or Banco Mercantil."""
        for xmlid in PLAN_XMLIDS:
            product = self.env.ref(xmlid)
            desc = (product.description_sale or "").lower()
            self.assertNotIn("odoo", desc, msg=f"{xmlid} description_sale mentions Odoo")
            self.assertNotIn("mercantil", desc, msg=f"{xmlid} description_sale mentions Mercantil")
