"""Guard for HU-19: customer-facing emails, terms, categories and views never name Odoo."""
from lxml import etree, html

from odoo.tests import TransactionCase, tagged

BANNED_WORDS = ("odoo", "mercantil")
MAIL_XMLIDS = (
    "odoo_k8s_saas.mail_template_instance_provisioned",
    "odoo_k8s_saas.email_template_saas_credentials",
    "odoo_k8s_saas_subscription.email_template_dunning_level1",
    "odoo_k8s_saas_subscription.email_template_dunning_level2",
    "odoo_k8s_saas_subscription.email_template_dunning_level3",
    "odoo_k8s_saas_subscription.email_template_renewal_invoice",
    "odoo_k8s_saas_subscription.email_template_saas_reactivated",
)
TERMS_XMLIDS = (
    "odoo_k8s_saas_subscription.subscription_template_saas_starter",
    "odoo_k8s_saas_subscription.subscription_template_saas_pro",
    "odoo_k8s_saas_subscription.subscription_template_saas_enterprise",
)
VIEW_MODULES = ("odoo_k8s_saas_subscription", "odoo_k8s_saas_support", "aei_website")


def banned_words_in(text):
    """Return the banned words that appear in the given text (case-insensitive)."""
    lowered = (text or "").lower()
    return [word for word in BANNED_WORDS if word in lowered]


@tagged("post_install", "-at_install")
class TestBrandingGuard(TransactionCase):
    """Scenario E5 of docs/specs/hu14-hu19-portal-and-whitelabel-ui.md."""

    def test_e5_customer_emails_have_no_banned_words(self):
        """Subject and visible body of every customer email avoid Odoo and Banco Mercantil."""
        for xmlid in MAIL_XMLIDS:
            template = self.env.ref(xmlid, raise_if_not_found=False)
            self.assertTrue(template, "missing mail template %s" % xmlid)
            body = html.fragment_fromstring(template.body_html or "<p/>", create_parent="div").text_content()
            self.assertFalse(banned_words_in(template.subject), "subject of %s" % xmlid)
            self.assertFalse(banned_words_in(body), "body of %s" % xmlid)

    def test_e5_subscription_terms_and_category_have_no_banned_words(self):
        """Subscription terms and the SaaS product category name avoid the banned words."""
        for xmlid in TERMS_XMLIDS:
            template = self.env.ref(xmlid)
            self.assertFalse(banned_words_in(template.description), "terms of %s" % xmlid)
        category = self.env.ref("odoo_k8s_saas.product_category_odoo_saas")
        self.assertFalse(banned_words_in(category.name))

    def test_e5_customer_views_have_no_visible_banned_text(self):
        """QWeb text nodes of portal and website views never mention Odoo."""
        data = self.env["ir.model.data"].sudo().search(
            [("model", "=", "ir.ui.view"), ("module", "in", VIEW_MODULES)]
        )
        views = self.env["ir.ui.view"].sudo().browse(data.mapped("res_id")).exists()
        offenders = []
        for view in views.filtered(lambda v: v.type == "qweb"):
            root = etree.fromstring(view.arch_db.encode())
            for element in root.iter():
                if not isinstance(element.tag, str):
                    continue
                for chunk in (element.text, element.tail):
                    # A primary-inherit view repeats its own xmlid as text: that is not visible copy.
                    if banned_words_in(chunk) and (chunk or "").strip() != view.key:
                        offenders.append((view.key, (chunk or "").strip()[:60]))
        self.assertFalse(offenders, "visible banned text: %s" % offenders)
