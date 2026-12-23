"""18.0.1.14.0 — white label of the stock system e-mails on existing databases (HU-19).

Password reset, invitations and notification layouts named Odoo. The views are fixed by the XML of
this version; the templates, which live in noupdate data of other modules, are rewritten here.
"""
from odoo import SUPERUSER_ID, api

from odoo.addons.aei_website.tools.system_mail_branding import apply_system_mail_branding


def migrate(cr, version):
    """Rewrite the stock system templates for every installed language."""
    apply_system_mail_branding(api.Environment(cr, SUPERUSER_ID, {}))
