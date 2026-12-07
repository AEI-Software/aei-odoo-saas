"""Remove the social accounts of Odoo that a fresh database ships with.

The company social accounts default to Odoo's own profiles. Odoo publishes them as
``twitter:site`` in the page head, so a shared link would credit Odoo's account.
"""
from odoo import api, models

SOCIAL_FIELDS = (
    "social_twitter",
    "social_facebook",
    "social_github",
    "social_linkedin",
    "social_youtube",
    "social_instagram",
    "social_tiktok",
)
# Odoo's YouTube channel is called "OpenERPonline", so the old product name counts too.
FOREIGN_BRAND_WORDS = ("odoo", "openerp")


class WebsiteSocialAccounts(models.Model):
    """Clears the default Odoo social accounts of the websites and their companies."""

    _inherit = "website"

    @api.model
    def aei_clear_odoo_social_accounts(self):
        """Empty every social account that points to Odoo, keeping the owner's own accounts."""
        websites = self.with_context(active_test=False).search([])
        companies = self.env["res.company"].with_context(active_test=False).search([])
        for record in [*websites, *companies]:
            stale = {
                field_name: False
                for field_name in SOCIAL_FIELDS
                if field_name in record._fields and self._aei_is_foreign_account(record[field_name])
            }
            if stale:
                record.write(stale)

    @api.model
    def _aei_is_foreign_account(self, url):
        """True when the account URL belongs to Odoo."""
        lowered = (url or "").lower()
        return any(word in lowered for word in FOREIGN_BRAND_WORDS)
