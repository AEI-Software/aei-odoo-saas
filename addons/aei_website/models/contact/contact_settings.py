"""Settings field that edits the recipient of the /contactus inquiries."""
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    """Exposes the contact recipient in Settings > Website (stored as a system parameter)."""

    _inherit = "res.config.settings"

    aei_contact_recipient = fields.Char(
        string="Contact form recipient",
        config_parameter="aei_website.contact_recipient",
        help="Address that receives the inquiries sent from /contactus. "
        "Separate several addresses with commas.",
    )
    aei_contact_whatsapp = fields.Char(
        string="WhatsApp number",
        config_parameter="aei_website.contact_whatsapp",
        help="Public WhatsApp number shown in the footer and /contactus (e.g. +591 78081947).",
    )
    aei_contact_maps_url = fields.Char(
        string="Google Maps URL",
        config_parameter="aei_website.contact_maps_url",
        help="HTTPS link to the office location shown in the footer and /contactus.",
    )
    aei_contact_days = fields.Char(
        string="Business days",
        config_parameter="aei_website.contact_days",
        help="Operating days displayed in the footer and /contactus (e.g. Lunes a viernes).",
    )
    aei_contact_hours = fields.Char(
        string="Business hours",
        config_parameter="aei_website.contact_hours",
        help="Operating hours displayed in the footer and /contactus (e.g. 08:30 a 18:00).",
    )
