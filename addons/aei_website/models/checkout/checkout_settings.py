"""Settings fields for annual billing discount and promotional checkout coupons."""
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    """Exposes AEI checkout pricing and coupon parameters in Settings > Website."""

    _inherit = "res.config.settings"

    aei_annual_discount_percent = fields.Char(
        string="Annual billing discount (%)",
        config_parameter="aei_website.annual_discount_percent",
        help="Percentage discount applied when a customer picks annual billing (0 to 90, default 20).",
    )
    aei_coupon_code = fields.Char(
        string="Checkout coupon code",
        config_parameter="aei_website.coupon_code",
        help="Promotional code accepted on /checkout (leave empty to disable coupons).",
    )
    aei_coupon_discount_percent = fields.Char(
        string="Checkout coupon discount (%)",
        config_parameter="aei_website.coupon_discount_percent",
        help="Additional percentage discount applied on the first billing period (0 to 90, default 10).",
    )
    aei_coupon_expires_at = fields.Char(
        string="Checkout coupon expiration date",
        config_parameter="aei_website.coupon_expires_at",
        help="Optional ISO date (YYYY-MM-DD, Bolivia local time) after which the coupon stops working.",
    )
