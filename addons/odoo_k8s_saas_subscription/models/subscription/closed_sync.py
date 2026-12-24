"""Cancellation at the end of the paid period and closing of a subscription (HU-15)."""
import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

logger = logging.getLogger(__name__)

_STAGE_IN_PROGRESS = "subscription_oca.subscription_stage_in_progress"
_STAGE_CLOSED = "subscription_oca.subscription_stage_closed"
# States of an environment that closing a subscription still has to deal with.
_CLOSEABLE_STATES = ("draft", "provisioning", "ready", "suspended")
_GONE_STATES = ["deleted", "pending_delete"]


class SaleSubscriptionClosing(models.Model):
    """What happens when a customer cancels and when a subscription is closed."""

    _inherit = "sale.subscription"

    def action_portal_cancel(self):
        """Cancel from the customer portal.

        The customer keeps the service until the end of the period already paid (clause 9 of the
        terms): the subscription is flagged and closed when that date arrives, and no new invoice
        is issued. With an unpaid invoice, or when the period already ended, it closes at once.
        Must run with sudo from a controller that already checked the ownership.
        """
        self.ensure_one()
        stage_closed = self.env.ref(_STAGE_CLOSED, raise_if_not_found=False)
        if not stage_closed:
            raise UserError(_("Cannot cancel: Closed stage not configured."))
        stage_in_progress = self.env.ref(_STAGE_IN_PROGRESS, raise_if_not_found=False)
        if stage_in_progress and self.stage_id.id != stage_in_progress.id:
            raise UserError(_("Only active subscriptions can be cancelled. Current stage: %s") % self.stage_id.name)
        paid_until = self.recurring_next_date
        if paid_until and paid_until > fields.Date.today() and not self._saas_has_unpaid_invoices():
            self.cancel_at_period_end = True
            logger.info("action_portal_cancel: %s ends on %s", self.display_name, paid_until)
            return
        self.write({"stage_id": stage_closed.id})
        logger.info("action_portal_cancel: %s closed now", self.display_name)

    def _saas_close_instances(self, instances):
        """Suspend each running environment and stamp the closing date on every one of them.

        Environments still being prepared are stamped only: they cannot be stopped yet. One that
        fails to stop is logged and does not prevent the others from being closed.
        """
        closeable = instances.filtered(lambda i: i.state in _CLOSEABLE_STATES)
        if not closeable:
            return
        if not (self.env.su or self.env.user.has_group("base.group_system")):
            raise AccessError(
                _("Only SaaS administrators can close subscriptions with active environments.")
            )
        now = fields.Datetime.now()
        for inst in closeable:
            if inst.state == "ready":
                self._saas_stop(inst)
            if not inst.closed_date:
                inst.closed_date = now

    @api.model
    def _cron_sync_closed_subscriptions(self):
        """Hourly safety net for closed subscriptions.

        Suspends what is still running and stamps the closing date; once the grace period
        (``saas.grace_period_days``) has passed, marks each environment for deletion.
        """
        stage_closed = self.env.ref(_STAGE_CLOSED, raise_if_not_found=False)
        if not stage_closed:
            logger.warning("_cron_sync_closed_subscriptions: stage '%s' not found.", _STAGE_CLOSED)
            return
        grace_days = self._saas_grace_days()
        cutoff = fields.Datetime.now() - timedelta(days=grace_days)
        closed_subs = self.search([("stage_id", "=", stage_closed.id)])
        logger.info("_cron_sync_closed_subscriptions: %d closed subscription(s), grace %d days",
                    len(closed_subs), grace_days)
        for sub in closed_subs:
            for inst in self.env["saas.instance"].search([
                ("subscription_id", "=", sub.id), ("state", "not in", _GONE_STATES),
            ]):
                first_seen = not inst.closed_date
                sub._saas_close_instances(inst)
                if first_seen or inst.closed_date > cutoff:
                    continue  # a full grace period starts the first time it is seen
                try:
                    inst.action_request_delete()
                except Exception:
                    logger.exception("Failed to request deletion of %s", inst.tenant_id)
