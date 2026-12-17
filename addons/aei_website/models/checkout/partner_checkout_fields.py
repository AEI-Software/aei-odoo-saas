"""Customer onboarding profile fields stored on res.partner from /checkout Step 2 (HU-05)."""
from odoo import fields, models

ACCOUNT_KIND_SELECTION = [
    ("company", "Empresa"),
    ("person", "Persona / profesional independiente"),
]
BUSINESS_INDUSTRY_SELECTION = [
    ("commerce", "Comercial"),
    ("industry", "Industrial"),
    ("services", "Servicios"),
]


class ResPartnerCheckoutProfile(models.Model):
    """Stores the account kind and business activity selected in /checkout Step 2."""

    _inherit = "res.partner"

    aei_account_kind = fields.Selection(
        selection=ACCOUNT_KIND_SELECTION,
        string="Tipo de cuenta AEI",
        help="Tipo de cuenta elegido por el cliente en el Paso 2 de /checkout.",
    )
    aei_business_industry = fields.Selection(
        selection=BUSINESS_INDUSTRY_SELECTION,
        string="Actividad comercial AEI",
        help="Rubro elegido por el cliente en el Paso 2 de /checkout.",
    )
