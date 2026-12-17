"""HTTP tests for HU-14 / HU-20: AEI chrome on /my, branded error pages and /terms."""
from lxml import html

from odoo.tests import HttpCase, tagged

PORTAL_LOGIN = "aei_portal_tester"
PORTAL_PASSWORD = "AeiPortal#2026xyz"
PORTAL_PATHS = ("/my", "/my/subscriptions", "/my/orders", "/my/invoices")


def visible_text(content):
    """Return the lowercase visible body text of an HTML page, without scripts or styles."""
    tree = html.fromstring(content)
    for node in tree.xpath("//script|//style|//noscript"):
        node.drop_tree()
    body = tree.xpath("//body")
    return " ".join(body[0].text_content().split()).lower() if body else ""


class AeiChromeMixin:
    """Shared helpers: loopback-safe requests and AEI chrome assertions."""

    def _open(self, path, data=None):
        """Run url_open with Secure cookies relaxed for HttpCase loopback HTTP."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(path, data=data)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return response

    def _assert_aei_chrome(self, tree, label):
        """Assert the AEI header and footer are present and Odoo's native ones are absent."""
        headers = tree.xpath('//header[contains(@class, "aei-site-header")]')
        footers = tree.xpath('//footer[contains(@class, "aei-footer")]')
        self.assertEqual(len(headers), 1, "%s: AEI header missing" % label)
        self.assertEqual(len(footers), 1, "%s: AEI footer missing" % label)
        self.assertFalse(tree.xpath('//header[@id="top"]'), "%s: native Odoo header present" % label)
        self.assertFalse(tree.xpath('//footer[@id="bottom"]'), "%s: native Odoo footer present" % label)


@tagged("post_install", "-at_install")
class TestPortalChrome(AeiChromeMixin, HttpCase):
    """Scenarios E1 and E2 of docs/specs/hu14-hu20-portal-and-whitelabel-ui.md."""

    def setUp(self):
        """Create a portal customer and log in as that user."""
        super().setUp()
        self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "AEI Portal Tester",
            "login": PORTAL_LOGIN,
            "email": "aei.portal.tester@example.com",
            "password": PORTAL_PASSWORD,
            "groups_id": [(6, 0, [self.env.ref("base.group_portal").id])],
        })
        self.authenticate(PORTAL_LOGIN, PORTAL_PASSWORD)

    def test_e1_portal_pages_use_aei_chrome_and_keep_portal_wrapper(self):
        """Every /my page shows the AEI header and footer, a logout link and no Odoo chrome."""
        for path in PORTAL_PATHS:
            response = self._open(path)
            self.assertEqual(response.status_code, 200, path)
            tree = html.fromstring(response.content)
            self._assert_aei_chrome(tree, path)
            self.assertTrue(tree.xpath('//div[@id="wrap" and contains(@class, "o_portal_wrap")]'), path)
            self.assertTrue(tree.xpath('//header//a[contains(@href, "/web/session/logout")]'), path)
            self.assertNotIn("fonts.googleapis.com", response.text, path)

    def test_e2_portal_text_never_mentions_odoo(self):
        """Visible text of /my and /my/subscriptions is free of the word Odoo."""
        home = visible_text(self._open("/my").content)
        self.assertIn("sistema aei", home)
        for path in ("/my", "/my/subscriptions"):
            self.assertNotIn("odoo", visible_text(self._open(path).content), path)


@tagged("post_install", "-at_install")
class TestErrorPagesAndTerms(AeiChromeMixin, HttpCase):
    """Scenarios E3 and E4 of docs/specs/hu14-hu20-portal-and-whitelabel-ui.md."""

    def test_e3_404_page_uses_aei_chrome_in_spanish(self):
        """An unknown URL renders the AEI 404 page with links home and to /contactus."""
        response = self._open("/aei-ruta-inexistente")
        self.assertEqual(response.status_code, 404)
        tree = html.fromstring(response.content)
        self._assert_aei_chrome(tree, "404")
        text = visible_text(response.content)
        self.assertIn("no encontramos", text)
        self.assertNotIn("don't panic", text)
        self.assertTrue(tree.xpath('//main//a[@href="/contactus"]'))
        self.assertTrue(tree.xpath('//main//a[@href="/"]'))

    def test_e3_400_page_hides_technical_details(self):
        """A rejected POST (missing CSRF token) renders the AEI 400 page without technical output."""
        response = self._open("/contactus/submit", data={"name": "Prueba"})
        self.assertEqual(response.status_code, 400)
        self._assert_aei_chrome(html.fromstring(response.content), "400")
        text = visible_text(response.content)
        self.assertNotIn("traceback", text)
        self.assertNotIn("something went wrong", text)

    def test_e4_terms_page_is_own_spanish_document(self):
        """/terms renders AEI's own terms inside the AEI chrome, with no Odoo placeholder text."""
        response = self._open("/terms")
        self.assertEqual(response.status_code, 200)
        self._assert_aei_chrome(html.fromstring(response.content), "/terms")
        text = visible_text(response.content)
        self.assertIn("términos y condiciones", text)
        self.assertIn("aei software", text)
        for forbidden in ("odoo", "my company", "oops"):
            self.assertNotIn(forbidden, text)

    def test_e4_footer_plan_link_points_to_pricing(self):
        """The footer link 'Elige tu plan' targets /pricing#planes, never /shop."""
        tree = html.fromstring(self._open("/pricing").content)
        links = tree.xpath('//footer//a[normalize-space()="Elige tu plan"]/@href')
        self.assertEqual(links, ["/pricing#planes"])
