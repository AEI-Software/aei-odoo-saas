"""Recipient of the /contactus inquiries: configurable, defaulting to the commercial mailbox."""
from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged

PARAM = "aei_website.contact_recipient"
PARAM_WHATSAPP = "aei_website.contact_whatsapp"
PARAM_MAPS = "aei_website.contact_maps_url"
PARAM_DAYS = "aei_website.contact_days"
PARAM_HOURS = "aei_website.contact_hours"
DEFAULT_RECIPIENT = "ebendek@ribentek.com"
DEFAULT_WHATSAPP = "+591 78081947"
DEFAULT_MAPS = "https://maps.app.goo.gl/YAR3N2eSuXYH6h4A6"
DEFAULT_DAYS = "Lunes a viernes"
DEFAULT_HOURS = "08:30 a 18:00"
PAYLOAD = {
    "name": "Gerencia Demo",
    "email_from": "gerencia@empresa.bo",
    "rubro": "commerce",
    "subject": "Consulta Plan Pro",
    "description": "Quisiera una demostración para 10 usuarios.",
}


@tagged("post_install", "-at_install")
class TestContactRecipient(TransactionCase):
    """Where the queued inquiry mail is addressed and how that address is configured."""

    def setUp(self):
        super().setUp()
        self.website = self.env["website"].search([], limit=1)
        self.params = self.env["ir.config_parameter"].sudo()

    def _submit_and_get_recipient(self):
        """Submit a valid inquiry and return the email_to of the single mail it queued."""
        mails = self.env["mail.mail"].sudo()
        before = mails.search([]).ids
        ok, _cleaned = self.website.submit_aei_contact_form(dict(PAYLOAD))
        self.assertTrue(ok)
        created = mails.search([("id", "not in", before)])
        self.assertEqual(len(created), 1)
        return created.email_to

    def test_installed_default_points_to_the_commercial_mailbox(self):
        self.assertEqual(self.params.get_param(PARAM), DEFAULT_RECIPIENT)

    def test_inquiry_goes_to_the_configured_recipient(self):
        self.params.set_param(PARAM, "ventas@empresa.bo")
        self.assertEqual(self._submit_and_get_recipient(), "ventas@empresa.bo")

    def test_company_email_does_not_receive_the_inquiries(self):
        self.website.company_id.email = "info@aeisoftware.com"
        self.params.set_param(PARAM, DEFAULT_RECIPIENT)
        self.assertEqual(self._submit_and_get_recipient(), DEFAULT_RECIPIENT)

    def test_several_recipients_are_accepted(self):
        self.params.set_param(PARAM, "a@empresa.bo,  b@empresa.bo")
        self.assertEqual(self._submit_and_get_recipient(), "a@empresa.bo, b@empresa.bo")

    def test_invalid_value_falls_back_to_the_default(self):
        for bad in ("no-es-correo", "a@empresa.bo, malo"):
            self.params.set_param(PARAM, bad)
            self.assertEqual(self._submit_and_get_recipient(), DEFAULT_RECIPIENT, bad)

    def test_empty_value_falls_back_to_the_default(self):
        self.params.set_param(PARAM, "")
        self.assertEqual(self._submit_and_get_recipient(), DEFAULT_RECIPIENT)

    def test_settings_field_saves_the_parameter(self):
        settings = self.env["res.config.settings"].create({"aei_contact_recipient": "x@empresa.bo"})
        settings.execute()
        self.assertEqual(self.params.get_param(PARAM), "x@empresa.bo")

    def test_settings_form_shows_the_field(self):
        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        self.assertIn("aei_contact_recipient", arch)


@tagged("post_install", "-at_install")
class TestPublicContactEmailLinks(HttpCase):
    """Public mailto links in the footer and /contactus follow Settings > Website."""

    def setUp(self):
        super().setUp()
        self.params = self.env["ir.config_parameter"].sudo()

    def test_footer_and_contactus_display_configured_recipient(self):
        self.params.set_param(PARAM, "ventas@nuevaempresa.bo")
        for path in ("/", "/contactus"):
            response = self.url_open(path)
            self.assertEqual(response.status_code, 200, path)
            tree = html.fromstring(response.content)
            links = tree.xpath('//a[@href="mailto:ventas@nuevaempresa.bo"]')
            self.assertTrue(links, "missing dynamic mailto link on %s" % path)
            self.assertFalse(tree.xpath('//a[@href="mailto:%s"]' % DEFAULT_RECIPIENT), path)

    def test_multiple_recipients_display_only_first_address_in_public_links(self):
        self.params.set_param(PARAM, "primero@empresa.bo, segundo@empresa.bo")
        self.assertEqual(self.env["website"].aei_public_contact_email(), "primero@empresa.bo")
        tree = html.fromstring(self.url_open("/contactus").content)
        self.assertEqual(len(tree.xpath('//a[@href="mailto:primero@empresa.bo"]')), 2)

    def test_mailto_query_injection_falls_back_to_default(self):
        self.params.set_param(PARAM, "evil@empresa.bo?subject=phish")
        self.assertEqual(self.env["website"].aei_public_contact_email(), DEFAULT_RECIPIENT)

    def test_default_contact_info_parameters_and_settings_fields(self):
        self.assertEqual(self.params.get_param(PARAM_WHATSAPP), DEFAULT_WHATSAPP)
        self.assertEqual(self.params.get_param(PARAM_MAPS), DEFAULT_MAPS)
        self.assertEqual(self.params.get_param(PARAM_DAYS), DEFAULT_DAYS)
        self.assertEqual(self.params.get_param(PARAM_HOURS), DEFAULT_HOURS)

        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        for field_name in (
            "aei_contact_whatsapp",
            "aei_contact_maps_url",
            "aei_contact_days",
            "aei_contact_hours",
        ):
            self.assertIn(field_name, arch)

        settings = self.env["res.config.settings"].create(
            {
                "aei_contact_whatsapp": "+591 700-12345",
                "aei_contact_maps_url": "https://maps.app.goo.gl/NuevoMapa99",
                "aei_contact_days": "Lunes a sábado",
                "aei_contact_hours": "09:00 a 19:00",
            }
        )
        settings.execute()
        self.assertEqual(self.params.get_param(PARAM_WHATSAPP), "+591 700-12345")
        self.assertEqual(self.params.get_param(PARAM_MAPS), "https://maps.app.goo.gl/NuevoMapa99")
        self.assertEqual(self.params.get_param(PARAM_DAYS), "Lunes a sábado")
        self.assertEqual(self.params.get_param(PARAM_HOURS), "09:00 a 19:00")

    def test_footer_and_contactus_render_configured_whatsapp_maps_and_hours(self):
        self.params.set_param(PARAM_WHATSAPP, "+591 700-12345")
        self.params.set_param(PARAM_MAPS, "https://maps.app.goo.gl/NuevoMapa99")
        self.params.set_param(PARAM_DAYS, "Lunes a sábado")
        self.params.set_param(PARAM_HOURS, "09:00 a 19:00")

        for path in ("/", "/contactus"):
            response = self.url_open(path)
            self.assertEqual(response.status_code, 200, path)
            tree = html.fromstring(response.content)
            self.assertTrue(tree.xpath('//a[@href="https://wa.me/59170012345"]'), path)
            self.assertTrue(tree.xpath('//a[@href="https://maps.app.goo.gl/NuevoMapa99"]'), path)
            page_text = " ".join(tree.text_content().split())
            self.assertIn("+591 700-12345", page_text, path)
            self.assertIn("Lunes a sábado", page_text, path)
            self.assertIn("09:00 a 19:00", page_text, path)

    def test_unsafe_maps_url_and_invalid_whatsapp_fall_back_to_defaults(self):
        for bad_url in ("javascript:alert(1)", "http://insecure.example/map", "not a url"):
            self.params.set_param(PARAM_MAPS, bad_url)
            info = self.env["website"].aei_public_contact_info()
            self.assertEqual(info["maps_url"], DEFAULT_MAPS, bad_url)

        for bad_phone in ("", "abc", "123"):
            self.params.set_param(PARAM_WHATSAPP, bad_phone)
            info = self.env["website"].aei_public_contact_info()
            self.assertEqual(info["whatsapp"], DEFAULT_WHATSAPP, bad_phone)
            self.assertEqual(info["whatsapp_url"], "https://wa.me/59178081947", bad_phone)

        self.params.set_param(PARAM_DAYS, "")
        self.params.set_param(PARAM_HOURS, "   ")
        info = self.env["website"].aei_public_contact_info()
        self.assertEqual(info["days"], DEFAULT_DAYS)
        self.assertEqual(info["hours"], DEFAULT_HOURS)
