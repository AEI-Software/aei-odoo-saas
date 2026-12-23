"""HU-19: system e-mails (password reset, invitations, layouts) never name Odoo or link to odoo.com."""
from lxml import html

from odoo.tests import TransactionCase, new_test_user, tagged

BRAND = "AEI Software"
OLD_PURPLE = "#875a7b"

# Stock templates of other modules that a customer can receive.
SYSTEM_TEMPLATES = (
    "auth_signup.set_password_email",
    "auth_signup.mail_template_user_signup_account_created",
    "auth_signup.mail_template_data_unregistered_users",
    "portal.mail_template_data_portal_welcome",
    "auth_totp_mail.mail_template_totp_invite",
    "website_profile.validation_email",
    "gamification.email_template_badge_received",
)

# QWeb e-mail views and the layouts that wrap every notification.
SYSTEM_VIEWS = (
    "auth_signup.reset_password_email",
    "auth_signup.alert_login_new_device",
    "mail.mail_notification_layout",
    "mail.mail_notification_light",
)


def odoo_leaks(text):
    """Return True when a text (or a link) names Odoo, in any letter case."""
    return "odoo" in (text or "").lower()


def visible_text(fragment):
    """Return the text a reader sees in an HTML fragment (tags and attributes excluded)."""
    root = html.fragment_fromstring(str(fragment or "<p/>"), create_parent="div")
    return root.text_content()


@tagged("post_install", "-at_install")
class TestSystemMailWhiteLabel(TransactionCase):
    """Scenario E6: the platform mails carry only the AEI Software identity."""

    def test_system_templates_have_no_odoo_in_any_language(self):
        """Subject, visible body and links of each stock template are free of Odoo and its purple."""
        langs = self.env["res.lang"].search([]).mapped("code")
        checked = 0
        for xmlid in SYSTEM_TEMPLATES:
            template = self.env.ref(xmlid, raise_if_not_found=False)
            if not template:
                continue
            checked += 1
            for lang in langs:
                localized = template.with_context(lang=lang)
                raw = str(localized.body_html or "")
                where = "%s [%s]" % (xmlid, lang)
                self.assertFalse(odoo_leaks(localized.subject), "subject of " + where)
                self.assertFalse(odoo_leaks(visible_text(raw)), "visible body of " + where)
                self.assertNotIn("odoo.com", raw.lower(), "link in " + where)
                self.assertNotIn(OLD_PURPLE, raw.lower(), "stock purple in " + where)
        self.assertGreaterEqual(checked, 2, "the stock templates were not found")

    def test_invitation_speaks_spanish_and_names_aei(self):
        """The new-user invitation is the AEI Spanish text, not the stock English marketing copy."""
        template = self.env.ref("auth_signup.set_password_email")
        body = visible_text(template.body_html)
        self.assertIn("Aceptar invitación", body)
        self.assertIn(BRAND, body)
        self.assertNotIn("Never heard of", body)

    def test_email_views_and_layouts_have_no_odoo(self):
        """Combined arch of the reset e-mail, the new-device alert and both layouts never names Odoo."""
        for xmlid in SYSTEM_VIEWS:
            view = self.env.ref(xmlid, raise_if_not_found=False)
            self.assertTrue(view, "missing view %s" % xmlid)
            root = view.sudo()._get_combined_arch()
            offenders = []
            for element in root.iter():
                if not isinstance(element.tag, str):
                    continue
                for chunk in (element.text, element.tail, element.get("href")):
                    if odoo_leaks(chunk):
                        offenders.append((element.tag, (chunk or "").strip()[:60]))
            self.assertFalse(offenders, "Odoo in %s: %s" % (xmlid, offenders))

    def test_password_reset_email_is_spanish_and_branded(self):
        """The rendered reset e-mail names AEI Software, never Odoo, and offers the Spanish button."""
        user = new_test_user(self.env, login="reset_brand_owner", groups="base.group_portal")
        user.partner_id.email = "reset.brand@example.com"
        body = self.env["mail.render.mixin"]._render_template(
            self.env.ref("auth_signup.reset_password_email"),
            model="res.users", res_ids=user.ids,
            engine="qweb_view", options={"post_process": True},
        )[user.id]
        text = visible_text(body)
        self.assertFalse(odoo_leaks(str(body)), "the reset e-mail names Odoo")
        self.assertIn("Cambiar contraseña", text)
        self.assertIn(BRAND, text)
