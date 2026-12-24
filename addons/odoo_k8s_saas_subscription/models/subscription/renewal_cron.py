"""Daily renewal run of the subscriptions, with the cancellation at period end (HU-15)."""
import logging

from odoo import api, fields, models

logger = logging.getLogger(__name__)


class SaleSubscriptionRenewal(models.Model):
    """Invoices each renewal, except for subscriptions the customer already cancelled."""

    _inherit = "sale.subscription"

    cancel_at_period_end = fields.Boolean(
        string="Cancel at period end", copy=False, tracking=True,
        help="The customer cancelled: the service runs until the next renewal date, "
             "no new invoice is issued and the subscription closes that day.",
    )

    @api.model
    def cron_subscription_management(self):
        """Run the renewal of every subscription; one failing subscription never stops the rest."""
        for subscription in self.search([], order="recurring_next_date asc"):
            try:
                subscription.with_company(subscription.company_id)._saas_process_renewal()
            except Exception:
                logger.exception("Fatal error processing subscription %s in cron", subscription.id)

    def _saas_process_renewal(self):
        """Invoice, start or close one subscription according to its dates."""
        self.ensure_one()
        today = fields.Date.today()
        if self.in_progress:
            if self.cancel_at_period_end and (not self.recurring_next_date or self.recurring_next_date <= today):
                self.close_subscription()
                return
            if self.recurring_next_date and self.recurring_next_date <= today and self.sale_subscription_line_ids:
                self._saas_generate_invoice()
            if not self.recurring_rule_boundary and self.date and self.date <= today:
                self.close_subscription()
        elif self.date_start and self.date_start <= today and self.stage_id.type == "pre":
            self.action_start_subscription()
            self._saas_generate_invoice()

    def _saas_generate_invoice(self):
        """Issue the renewal invoice, logging instead of raising so the run goes on."""
        try:
            self.generate_invoice()
        except Exception:
            logger.exception("Error on subscription invoice generate (Tenant: %s)", self.display_name)
