"""Paying a renewal invoice switches the suspended environments back on (HU-15)."""
import logging

from odoo import models

from ..subscription.dunning import SUSPENDED_LEVEL

logger = logging.getLogger(__name__)

_STAGE_CLOSED = "subscription_oca.subscription_stage_closed"
_REACTIVATED_TEMPLATE = "odoo_k8s_saas_subscription.email_template_saas_reactivated"


class AccountMoveRenewalPayment(models.Model):
    """A renewal invoice is linked to its subscription, not to a sale order."""

    _inherit = "account.move"

    def _saas_check_and_provision(self):
        """Run the sale-order logic, then handle the invoices that belong to a subscription."""
        result = super()._saas_check_and_provision()
        self._saas_reactivate_after_payment()
        return result

    def _saas_reactivate_after_payment(self):
        """Resume the environments suspended for non-payment and clear the reminders.

        Nothing happens while another invoice of the subscription is still overdue, nor when the
        subscription is closed (a late payment must not bring a cancelled system back). An
        environment suspended by hand (no overdue history) is left as it is.
        """
        self.ensure_one()
        subscription = self.subscription_id.sudo()
        if not subscription:
            return
        closed = self.env.ref(_STAGE_CLOSED, raise_if_not_found=False)
        if (closed and subscription.stage_id == closed) or subscription._saas_has_overdue_invoices():
            return
        instances = subscription.saas_instance_ids
        resumed = self.env["saas.instance"]
        for inst in instances.filtered(lambda i: i.state == "suspended" and i.dunning_level >= SUSPENDED_LEVEL):
            try:
                inst.action_resume()
            except Exception:
                logger.exception("Failed to resume instance %s after payment", inst.tenant_id)
                continue
            resumed |= inst
        instances.filtered(lambda i: i.dunning_level > 0).write({"dunning_level": 0, "dunning_last_sent": False})
        self._saas_announce_reactivation(resumed)

    def _saas_announce_reactivation(self, instances):
        """E-mail the customer that each of these environments is running again."""
        template = self.env.ref(_REACTIVATED_TEMPLATE, raise_if_not_found=False)
        for inst in instances if template else ():
            try:
                template.send_mail(inst.id, force_send=True)
            except Exception:
                logger.exception("Failed to send the reactivation e-mail for %s", inst.tenant_id)
