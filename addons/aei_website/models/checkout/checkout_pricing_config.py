"""System-parameter backed annual discount and expiring coupon rules for /checkout."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hmac
import logging
import re

from odoo import api, models

from ..plans.plan_pricing import format_number

_logger = logging.getLogger(__name__)

PARAM_ANNUAL_PERCENT = "aei_website.annual_discount_percent"
PARAM_COUPON_CODE = "aei_website.coupon_code"
PARAM_COUPON_PERCENT = "aei_website.coupon_discount_percent"
PARAM_COUPON_EXPIRES = "aei_website.coupon_expires_at"

DEFAULT_ANNUAL_PERCENT = Decimal("20")
DEFAULT_COUPON_CODE = "AEI10"
DEFAULT_COUPON_PERCENT = Decimal("10")
MAX_DISCOUNT_PERCENT = Decimal("90")
BOLIVIA_TZ = timezone(timedelta(hours=-4))
COUPON_CODE_RE = re.compile(r"^[A-Z0-9_-]{1,30}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class WebsiteCheckoutPricingConfig(models.Model):
    """Reads and validates annual discount and coupon parameters from ir.config_parameter."""

    _inherit = "website"

    @api.model
    def _aei_parse_percent(self, raw_value, default_percent):
        """Parse a percentage in [0, 90] and fall back safely on invalid or missing input."""
        if not isinstance(raw_value, str) or not raw_value.strip():
            return default_percent
        try:
            value = Decimal(raw_value.strip().replace(",", "."))
        except InvalidOperation:
            return default_percent
        if value < Decimal("0") or value > MAX_DISCOUNT_PERCENT:
            return default_percent
        return value

    @api.model
    def _aei_bolivia_today(self):
        """Return the current calendar date in Bolivia local time (UTC-4)."""
        return datetime.now(BOLIVIA_TZ).date()

    @api.model
    def _aei_parse_expiry(self, raw_value):
        """Parse an optional ISO date (YYYY-MM-DD); fail closed when non-empty and malformed."""
        text = raw_value.strip() if isinstance(raw_value, str) else ""
        if not text:
            return None, False
        if not ISO_DATE_RE.match(text):
            _logger.warning("AEI checkout: malformed coupon expiration date '%s', treating as expired", text)
            return None, True
        try:
            expires_at = date.fromisoformat(text)
        except ValueError:
            _logger.warning("AEI checkout: invalid coupon expiration date '%s', treating as expired", text)
            return None, True
        return expires_at, self._aei_bolivia_today() > expires_at

    @api.model
    def aei_annual_discount_rate(self):
        """Return the annual billing discount as a Decimal fraction (e.g. 0.20 for 20%)."""
        raw = self.env["ir.config_parameter"].sudo().get_param(PARAM_ANNUAL_PERCENT)
        percent = self._aei_parse_percent(raw, DEFAULT_ANNUAL_PERCENT)
        return percent / Decimal("100")

    @api.model
    def aei_annual_discount_percent_label(self):
        """Return the formatted annual discount percentage without the % sign (e.g. '20')."""
        raw = self.env["ir.config_parameter"].sudo().get_param(PARAM_ANNUAL_PERCENT)
        percent = self._aei_parse_percent(raw, DEFAULT_ANNUAL_PERCENT)
        return format_number(percent)

    @api.model
    def aei_coupon_config(self):
        """Return the sanitized active promotional coupon configuration."""
        params = self.env["ir.config_parameter"].sudo()
        raw_code = params.get_param(PARAM_COUPON_CODE)
        code = (raw_code or "").strip().upper()
        if code and not COUPON_CODE_RE.match(code):
            code = ""
        percent = self._aei_parse_percent(params.get_param(PARAM_COUPON_PERCENT), DEFAULT_COUPON_PERCENT)
        expires_at, is_expired = self._aei_parse_expiry(params.get_param(PARAM_COUPON_EXPIRES))
        return {
            "code": code,
            "rate": percent / Decimal("100"),
            "percent_label": format_number(percent),
            "expires_at": expires_at,
            "is_expired": is_expired,
            "is_configured": bool(code) and percent > Decimal("0"),
            "is_active": bool(code) and not is_expired and percent > Decimal("0"),
        }

    @api.model
    def aei_evaluate_coupon(self, raw_coupon):
        """Evaluate a submitted coupon code against config and expiry, returning status and message."""
        cfg = self.aei_coupon_config()
        submitted = (raw_coupon or "").strip().upper()[:30]
        if not submitted:
            hint = (
                f"Prueba {cfg['code']}: {cfg['percent_label']}% adicional en el primer periodo."
                if cfg["is_active"]
                else "Ingresa tu código promocional si cuentas con uno."
            )
            return {
                "code": "",
                "submitted": "",
                "rate": Decimal("0.00"),
                "percent_label": cfg["percent_label"],
                "is_configured": cfg["is_configured"],
                "status": "none",
                "message": hint,
            }
        matches = bool(cfg["code"]) and hmac.compare_digest(submitted, cfg["code"])
        if matches and cfg["is_expired"]:
            return {
                "code": "",
                "submitted": submitted,
                "rate": Decimal("0.00"),
                "percent_label": cfg["percent_label"],
                "is_configured": cfg["is_configured"],
                "status": "expired",
                "message": "El cupón ingresado ya venció.",
            }
        if matches and cfg["is_active"]:
            return {
                "code": cfg["code"],
                "submitted": submitted,
                "rate": cfg["rate"],
                "percent_label": cfg["percent_label"],
                "is_configured": cfg["is_configured"],
                "status": "applied",
                "message": f"Cupón aplicado: {cfg['percent_label']}% adicional en el primer periodo.",
            }
        return {
            "code": "",
            "submitted": submitted,
            "rate": Decimal("0.00"),
            "percent_label": cfg["percent_label"],
            "is_configured": cfg["is_configured"],
            "status": "invalid",
            "message": "El código de cupón no es válido.",
        }
