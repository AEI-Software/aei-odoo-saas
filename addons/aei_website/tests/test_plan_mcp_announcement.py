"""TDD tests for the MCP with Claude announcement across every published plan card and /pricing."""
from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged

PLAN_KEYS = ("starter", "pro", "enterprise")


@tagged("post_install", "-at_install", "mcp_announcement")
class TestPlanMcpFieldsAndSeed(TransactionCase):
    """Scenarios E2 and E4: editable MCP fields on product.template and non-destructive seed."""

    def _plan(self, key):
        return self.env.ref("aei_website.product_saas_plan_" + key)

    def test_e2_launch_plans_are_seeded_with_mcp_fields_and_exposed_in_form(self):
        """All three launch plans enable MCP with default copy and show the fields in SaaS Plan."""
        for key in PLAN_KEYS:
            plan = self._plan(key)
            self.assertTrue(plan.aei_plan_mcp_enabled, key)
            self.assertEqual(plan.aei_plan_mcp_title, "MCP con Claude incluido", key)
            self.assertEqual(plan.aei_plan_mcp_subtitle, "Desde tu celular o laptop · Permisos por rol", key)
            # Highlights stay 1:1 with no hidden extra line injected.
            self.assertEqual(len(plan.aei_plan_highlights.splitlines()), 5, key)

        view_id = self.env.ref("product.product_template_only_form_view").id
        arch = self.env["product.template"].get_view(view_id=view_id, view_type="form")["arch"]
        for field_name in ("aei_plan_mcp_enabled", "aei_plan_mcp_title", "aei_plan_mcp_subtitle"):
            self.assertIn(field_name, arch)

    def test_e4_seed_is_idempotent_and_preserves_manual_edits(self):
        """Re-running aei_seed_launch_plans never overwrites custom MCP copy edited by the admin."""
        starter = self._plan("starter")
        starter.write({
            "aei_plan_mcp_title": "MCP con Claude · Próximamente",
            "aei_plan_mcp_subtitle": "Disponible en el lanzamiento v1.0",
        })
        self.env["product.template"].aei_seed_launch_plans()
        self.assertEqual(starter.aei_plan_mcp_title, "MCP con Claude · Próximamente")
        self.assertEqual(starter.aei_plan_mcp_subtitle, "Disponible en el lanzamiento v1.0")

        # Previous default subtitle is migrated cleanly on upgrade.
        starter.aei_plan_mcp_subtitle = "IA conectada · Permisos por rol"
        self.env["product.template"].aei_seed_launch_plans()
        self.assertEqual(starter.aei_plan_mcp_subtitle, "Desde tu celular o laptop · Permisos por rol")


@tagged("post_install", "-at_install", "mcp_announcement")
class TestPlanMcpRendering(HttpCase):
    """Scenarios E1, E2 and E3: MCP badge on landing, /pricing, plan dialogs, and comparison matrix."""

    def _tree(self, path):
        response = self.url_open(path)
        self.assertEqual(response.status_code, 200, path)
        return html.fromstring(response.content)

    def test_e1_every_plan_card_on_home_and_pricing_shows_mcp_badge(self):
        """Starter, Pro and Advanced cards on / and /pricing render the MCP with Claude badge."""
        for path in ("/", "/pricing"):
            tree = self._tree(path)
            for key in PLAN_KEYS:
                card = tree.xpath('//*[@data-plan-card="%s"]' % key)[0]
                badges = card.xpath('.//*[contains(@class, "aei-mcp-badge")]')
                self.assertEqual(len(badges), 1, f"{key} on {path}")
                text = " ".join(badges[0].text_content().split())
                self.assertIn("MCP con Claude incluido", text)
                self.assertIn("Desde tu celular o laptop · Permisos por rol", text)

    def test_e2_product_edits_toggle_and_escape_mcp_badge_safely(self):
        """Admin edits reflect live, disabling hides the badge, and HTML input is escaped."""
        starter = self.env.ref("aei_website.product_saas_plan_starter")
        starter.write({
            "aei_plan_mcp_title": "MCP <script>alert(1)</script> Claude",
            "aei_plan_mcp_subtitle": "Roles controlados",
        })
        tree = self._tree("/")
        card = tree.xpath('//*[@data-plan-card="starter"]')[0]
        self.assertFalse(card.xpath(".//script"), "QWeb t-out must escape HTML in badge copy")
        badge_text = " ".join(card.xpath('.//*[contains(@class, "aei-mcp-badge")]')[0].text_content().split())
        self.assertIn("Roles controlados", badge_text)

        starter.aei_plan_mcp_enabled = False
        tree_off = self._tree("/")
        self.assertFalse(tree_off.xpath('//*[@data-plan-card="starter"]//*[contains(@class, "aei-mcp-badge")]'))
        self.assertFalse(tree_off.xpath('//dialog[@id="aei-plan-dialog-starter"]//*[contains(@class, "aei-mcp-badge")]'))

    def test_e3_plan_dialogs_pricing_matrix_and_common_strip_include_mcp(self):
        """Every plan dialog, /pricing#modulos platform row, and common checkmarks include MCP."""
        tree = self._tree("/pricing")
        for key in PLAN_KEYS:
            dialog = tree.xpath('//dialog[@id="aei-plan-dialog-%s"]' % key)[0]
            self.assertEqual(len(dialog.xpath('.//*[contains(@class, "aei-mcp-badge")]')), 1, key)
            self.assertIn("Conexión IA con Claude (MCP)", dialog.text_content(), key)
            self.assertIn("celular o laptop", dialog.text_content(), key)

        row = tree.xpath('//tr[@data-module-row="mcp_claude"][@data-group="platform"]')
        self.assertEqual(len(row), 1)
        self.assertEqual(len(row[0].xpath('.//*[contains(@class, "aei-included")]')), 3)

        common_text = " ".join(tree.xpath('//*[contains(@class, "aei-plans-common")]')[0].text_content().split())
        self.assertIn("MCP con Claude", common_text)
