# -*- coding: utf-8 -*-
"""Which subscriptions may start an environment without a paid invoice (HU-12)."""

import logging

from odoo import models

_logger = logging.getLogger(__name__)


class SaleSubscriptionTrialRule(models.Model):
    """A free trial is the only subscription that gets an environment before payment."""

    _inherit = 'sale.subscription'

    def _saas_may_start_trial(self):
        """Return True when this subscription is a free trial whose company has none yet.

        A trial is an order with nothing to pay. Anything else needs a paid invoice first.
        """
        self.ensure_one()
        order = self.sale_order_id
        if not order.currency_id.is_zero(order.amount_total):
            return False
        if self.env['saas.instance']._saas_trial_used(self.partner_id):
            _logger.warning(
                'Subscription %s: the company of %s already used its free trial — no environment.',
                self.name, self.partner_id.display_name,
            )
            return False
        return True
