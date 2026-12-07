"""White-label rules: no Odoo branding in public SEO metadata, HTML head, footer or plan copy."""
from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged

ODOO_SEO = {
    "website_meta_title": "AEI Software — Odoo en la nube para empresas bolivianas",
    "website_meta_description": "Tu Odoo 18 funcionando hoy: facturación electrónica SIAT incluida.",
    "website_meta_keywords": "odoo bolivia, erp bolivia, odoo en la nube",
}
PRICING_VIEW_KEY = "aei_website.pricing_page"
PUBLIC_PATHS = ("/", "/pricing", "/contactus", "/web/login")


def _mentions_odoo(text):
    """Return True when the text names the Odoo brand, whatever its case."""
    return "odoo" in (text or "").lower()


@tagged("post_install", "-at_install")
class TestSeoDefaults(TransactionCase):
    """The SEO defaults that replace Odoo wording on install and upgrade."""

    def setUp(self):
        super().setUp()
        self.pages = self.env["website.page"]
        self.langs = [code for code, _name in self.env["res.lang"].get_installed()]
        self.homepage_views = self.pages.with_context(active_test=False).search(
            [("url", "=", "/")]
        ).view_id
        self.pricing_views = self.env["ir.ui.view"].with_context(active_test=False).search(
            [("key", "=", PRICING_VIEW_KEY)]
        )
        self.assertTrue(self.homepage_views)
        self.assertTrue(self.pricing_views)

    def _write_in_every_language(self, views, values):
        """Store the same SEO values under every installed language of the views."""
        for lang in self.langs:
            views.with_context(lang=lang).write(values)

    def _assert_clean_in_every_language(self, views, field_names):
        """No view mentions Odoo in the given fields, in any installed language."""
        for lang in self.langs:
            for view in views.with_context(lang=lang):
                for field_name in field_names:
                    self.assertFalse(
                        _mentions_odoo(view[field_name]),
                        "%s still mentions Odoo in %s" % (field_name, lang),
                    )

    def test_odoo_wording_on_homepage_is_replaced_in_every_language(self):
        self._write_in_every_language(self.homepage_views, ODOO_SEO)
        self.pages.aei_apply_seo_defaults()
        self._assert_clean_in_every_language(self.homepage_views, ODOO_SEO)
        for view in self.homepage_views:
            self.assertTrue(view.website_meta_title)
            self.assertTrue(view.website_meta_description)
            self.assertTrue(view.website_meta_keywords)

    def test_custom_text_without_odoo_is_kept(self):
        self._write_in_every_language(self.homepage_views, ODOO_SEO)
        self._write_in_every_language(
            self.homepage_views, {"website_meta_title": "Título escrito por marketing"}
        )
        self.pages.aei_apply_seo_defaults()
        for view in self.homepage_views:
            self.assertEqual(view.website_meta_title, "Título escrito por marketing")
        self._assert_clean_in_every_language(
            self.homepage_views, ("website_meta_description", "website_meta_keywords")
        )

    def test_empty_pricing_metadata_gets_spanish_defaults(self):
        self._write_in_every_language(
            self.pricing_views,
            {"website_meta_title": False, "website_meta_description": False},
        )
        self.pages.aei_apply_seo_defaults()
        for view in self.pricing_views:
            self.assertTrue(view.website_meta_title)
            self.assertTrue(view.website_meta_description)
        self._assert_clean_in_every_language(
            self.pricing_views, ("website_meta_title", "website_meta_description")
        )

    def test_applying_the_defaults_twice_changes_nothing(self):
        self.pages.aei_apply_seo_defaults()
        before = {view.id: view.website_meta_description for view in self.homepage_views}
        self.pages.aei_apply_seo_defaults()
        after = {view.id: view.website_meta_description for view in self.homepage_views}
        self.assertEqual(before, after)

    def test_plan_sales_description_loses_the_odoo_name(self):
        starter = self.env.ref("aei_website.product_saas_plan_starter")
        starter.description_sale = "Odoo 18 en la nube con facturación electrónica SIAT incluida."
        self.env["product.template"].aei_seed_launch_plans()
        self.assertFalse(_mentions_odoo(starter.description_sale))
        self.assertTrue(starter.description_sale)

    def test_social_accounts_of_odoo_are_cleared_but_own_ones_are_kept(self):
        website = self.env["website"].search([], limit=1)
        company = website.company_id
        website.social_twitter = "https://twitter.com/Odoo"
        company.social_twitter = "https://twitter.com/Odoo"
        website.social_facebook = "https://www.facebook.com/aeisoftware"
        self.env["website"].aei_clear_odoo_social_accounts()
        self.assertFalse(website.social_twitter)
        self.assertFalse(company.social_twitter)
        self.assertEqual(website.social_facebook, "https://www.facebook.com/aeisoftware")


@tagged("post_install", "-at_install")
class TestPublicPagesWhiteLabel(HttpCase):
    """What a visitor, a crawler or WhatsApp receives from the public pages."""

    def _head_of(self, path):
        """Parse a public page and return its lxml document."""
        response = self.url_open(path)
        self.assertEqual(response.status_code, 200, path)
        return html.fromstring(response.content)

    def test_head_metadata_never_names_odoo(self):
        for path in PUBLIC_PATHS:
            doc = self._head_of(path)
            for title in doc.xpath("//head/title"):
                self.assertFalse(_mentions_odoo(title.text), "%s <title>" % path)
            for meta in doc.xpath("//head/meta[@name or @property]"):
                label = meta.get("name") or meta.get("property")
                self.assertFalse(
                    _mentions_odoo(meta.get("content")), "%s meta %s" % (path, label)
                )

    def test_shared_pages_declare_a_description_for_link_previews(self):
        for path in ("/", "/pricing", "/contactus"):
            doc = self._head_of(path)
            og_description = doc.xpath("//head/meta[@property='og:description']/@content")
            self.assertTrue(og_description and og_description[0].strip(), path)

    def test_pages_do_not_advertise_the_odoo_brand(self):
        for path in PUBLIC_PATHS:
            body = self.url_open(path).text.lower()
            self.assertNotIn("odoo.com", body, path)
            self.assertNotIn("odoo_logo", body, path)
