"""Grace period before the environments of a closed subscription are deleted (HU-15).

The number of days is a system parameter, so it can be changed from Odoo. A wrong value never
breaks the automatic control: the last valid value, then the environment variable, then seven days.
"""
import logging
import os

from odoo import api, models

logger = logging.getLogger(__name__)

GRACE_PARAM = "saas.grace_period_days"
LAST_VALID_PARAM = "saas.grace_period_days.last_valid"
DEFAULT_GRACE_DAYS = 7


def positive_int(raw):
    """Return ``raw`` as a positive integer, or None when it is anything else."""
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


class SaleSubscriptionGraceConfig(models.Model):
    """Reads the configurable grace period."""

    _inherit = "sale.subscription"

    @api.model
    def _saas_grace_days(self):
        """Return the grace period in days, always a positive number."""
        params = self.env["ir.config_parameter"].sudo()
        raw = params.get_param(GRACE_PARAM)
        configured = positive_int(raw)
        if configured:
            if params.get_param(LAST_VALID_PARAM) != str(configured):
                params.set_param(LAST_VALID_PARAM, str(configured))
            return configured
        if raw is not False:
            logger.warning("%s has the invalid value %r; keeping the last valid one.", GRACE_PARAM, raw)
        return (
            positive_int(params.get_param(LAST_VALID_PARAM))
            or positive_int(os.getenv("SAAS_GRACE_PERIOD_DAYS"))
            or DEFAULT_GRACE_DAYS
        )
