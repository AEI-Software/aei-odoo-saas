"""Public contact channel settings (WhatsApp, Maps, business hours) for the website."""
import re
from urllib.parse import urlparse

from odoo import api, models

PARAM_WHATSAPP = "aei_website.contact_whatsapp"
PARAM_MAPS_URL = "aei_website.contact_maps_url"
PARAM_DAYS = "aei_website.contact_days"
PARAM_HOURS = "aei_website.contact_hours"

DEFAULT_WHATSAPP = "+591 78081947"
DEFAULT_WHATSAPP_DIGITS = "59178081947"
DEFAULT_MAPS_URL = "https://maps.app.goo.gl/YAR3N2eSuXYH6h4A6"
DEFAULT_DAYS = "Lunes a viernes"
DEFAULT_HOURS = "08:30 a 18:00"

UNSAFE_URL_CHARS = re.compile(r"[\s\"'<>]")


class WebsiteContactInfo(models.Model):
    """Provides sanitized public contact info from system parameters for QWeb views."""

    _inherit = "website"

    @api.model
    def aei_public_contact_info(self):
        """Return sanitized public contact details for the footer and /contactus.

        Every value falls back to its approved default when empty or invalid so
        a typo or unsafe URL in Settings > Website can never break public links.
        """
        params = self.env["ir.config_parameter"].sudo()
        whatsapp, wa_digits = self._clean_whatsapp(params.get_param(PARAM_WHATSAPP))
        return {
            "email": self.aei_public_contact_email(),
            "whatsapp": whatsapp,
            "whatsapp_url": f"https://wa.me/{wa_digits}",
            "maps_url": self._clean_https_url(params.get_param(PARAM_MAPS_URL)),
            "days": self._clean_short_text(params.get_param(PARAM_DAYS), DEFAULT_DAYS, 80),
            "hours": self._clean_short_text(params.get_param(PARAM_HOURS), DEFAULT_HOURS, 60),
        }

    @api.model
    def _clean_whatsapp(self, raw):
        """Validate a WhatsApp phone label and return (display_text, digits_only)."""
        text = self._clean_short_text(raw, "", 40)
        digits = re.sub(r"\D", "", text)
        if 8 <= len(digits) <= 15:
            return text, digits
        return DEFAULT_WHATSAPP, DEFAULT_WHATSAPP_DIGITS

    @api.model
    def _clean_https_url(self, raw):
        """Allow only well-formed https:// URLs without whitespace or HTML delimiters."""
        value = raw.strip() if isinstance(raw, str) else ""
        if not value or len(value) > 500 or UNSAFE_URL_CHARS.search(value):
            return DEFAULT_MAPS_URL
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc:
            return DEFAULT_MAPS_URL
        return value

    @api.model
    def _clean_short_text(self, raw, default, max_len):
        """Normalize single-line display text and fall back when blank or oversized."""
        if not isinstance(raw, str):
            return default
        cleaned = " ".join(raw.split())
        if not cleaned or len(cleaned) > max_len:
            return default
        return cleaned
