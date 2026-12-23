"""Overdue-payment sequence of a subscription: reminders, suspension (HU-15).

The clock starts at the due date of an unpaid renewal invoice. The next renewal date is not used:
the invoicing moves it forward before the customer has paid, which used to hide the debt.
"""
import logging

from odoo import api, fields, models

logger = logging.getLogger(__name__)

# Days after the due date of an unpaid renewal invoice.
FIRST_REMINDER_DAY = 1
FINAL_WARNING_DAY = 3
SUSPENSION_DAY = 5
# Days the data are kept once a subscription is closed, before the environment is deleted.
RETENTION_DAYS = 7
# dunning_level of an environment that was suspended for non-payment.
SUSPENDED_LEVEL = 3

_STAGE_CLOSED = "subscription_oca.subscription_stage_closed"
_DUNNING_TEMPLATES = {
    1: "odoo_k8s_saas_subscription.email_template_dunning_level1",
    2: "odoo_k8s_saas_subscription.email_template_dunning_level2",
    3: "odoo_k8s_saas_subscription.email_template_dunning_level3",
}


class SaleSubscriptionDunning(models.Model):
    """Unpaid-invoice queries and the daily overdue control."""

    _inherit = "sale.subscription"

    @api.model
    def _saas_unpaid_invoice_domain(self):
        """Return the domain of posted renewal invoices nobody has paid yet."""
        return [
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("payment_state", "in", ("not_paid", "partial")),
            ("subscription_id", "!=", False),
        ]

    def _saas_has_unpaid_invoices(self):
        """Return True when any renewal invoice of this subscription is still unpaid."""
        self.ensure_one()
        domain = self._saas_unpaid_invoice_domain() + [("subscription_id", "=", self.id)]
        return bool(self.env["account.move"].sudo().search_count(domain))

    def _saas_has_overdue_invoices(self):
        """Return True when an unpaid renewal invoice of this subscription is past its due date."""
        self.ensure_one()
        domain = self._saas_unpaid_invoice_domain() + [
            ("subscription_id", "=", self.id),
            ("invoice_date_due", "<", fields.Date.today()),
        ]
        return bool(self.env["account.move"].sudo().search_count(domain))

    def _send_dunning_email(self, inst, level: int):
        """Send the reminder of the given level (1, 2 or 3) and remember it on the environment."""
        template = self.env.ref(_DUNNING_TEMPLATES.get(level, ""), raise_if_not_found=False)
        if not template:
            logger.warning("_send_dunning_email: no template for level %s", level)
            return
        try:
            template.send_mail(inst.id, force_send=True)
            inst.write({"dunning_level": level, "dunning_last_sent": fields.Date.today()})
            logger.info("Dunning level %d sent for instance %s", level, inst.tenant_id)
        except Exception:
            logger.exception("Failed to send dunning level %d for instance %s", level, inst.tenant_id)

    def _saas_apply_dunning(self, days_overdue):
        """Send the reminder that matches the days overdue and suspend at the last day."""
        self.ensure_one()
        instances = self.env["saas.instance"].search([
            ("subscription_id", "=", self.id), ("state", "in", ("ready", "suspended")),
        ])
        for inst in instances:
            if days_overdue >= SUSPENSION_DAY and inst.dunning_level < SUSPENDED_LEVEL:
                if inst.state == "ready" and not self._saas_stop(inst):
                    continue  # still running: try again on the next run, do not announce it
                self._send_dunning_email(inst, level=3)
            elif days_overdue >= FINAL_WARNING_DAY and inst.dunning_level < 2:
                self._send_dunning_email(inst, level=2)
            elif days_overdue >= FIRST_REMINDER_DAY and inst.dunning_level < 1:
                self._send_dunning_email(inst, level=1)

    def _saas_stop(self, inst):
        """Suspend one environment; return False (and log) when the portal refuses."""
        try:
            inst.action_stop()
        except Exception:
            logger.exception("Failed to suspend overdue instance %s", inst.tenant_id)
            return False
        return True

    @api.model
    def _cron_suspend_overdue(self):
        """Daily: remind, warn and suspend subscriptions that have an overdue unpaid invoice.

        Timeline counted from the oldest unpaid due date: +1 day first reminder, +3 days final
        warning, +5 days suspension. Paying the invoice clears all of it (see renewal_payment.py).
        """
        today = fields.Date.today()
        closed = self.env.ref(_STAGE_CLOSED, raise_if_not_found=False)
        overdue = self.env["account.move"].sudo().search(
            self._saas_unpaid_invoice_domain() + [("invoice_date_due", "<", today)])
        oldest_due = {}
        for move in overdue:
            current = oldest_due.get(move.subscription_id.id)
            if not current or move.invoice_date_due < current:
                oldest_due[move.subscription_id.id] = move.invoice_date_due
        logger.info("_cron_suspend_overdue: %d subscription(s) with overdue invoices", len(oldest_due))
        for sub in self.browse(list(oldest_due)).exists():
            if closed and sub.stage_id == closed:
                continue  # the closing control owns closed subscriptions
            try:
                sub._saas_apply_dunning((today - oldest_due[sub.id]).days)
            except Exception:
                logger.exception("Overdue control failed for subscription %s", sub.display_name)
