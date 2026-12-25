"""Step Done of the checkout: built only from the customer's real purchase (HU-13)."""
import os

from odoo import models

NO_DATE = "—"
_SIMULATION_OFF_VALUES = ("0", "false", "no", "off")


def simulation_allowed():
    """Return False when AEI_BANK_SIMULATION forbids demo/simulation mode in this environment."""
    return os.environ.get("AEI_BANK_SIMULATION", "1").strip().lower() not in _SIMULATION_OFF_VALUES


class WebsiteCheckoutDone(models.Model):
    """Finds the purchase of the logged-in customer and describes it for the confirmation screen."""

    _inherit = "website"

    def _aei_build_done_summary(self):
        """Return the data of the confirmation screen, or an empty dict when the customer bought nothing.

        Nothing comes from the URL: plan, status, validity and address are read from the
        customer's own environment, order and subscription.
        """
        partner = self.env.user.partner_id.sudo()
        instance = self._aei_find_instance(partner)
        order = instance.sale_order_id if instance else self._aei_find_paid_order(partner)
        if not order:
            return {}
        provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        is_demo = bool(provider) and provider.state == "test" and simulation_allowed()
        is_trial = bool(instance.is_trial) if instance else False
        data = {
            "plan_name": instance.plan_label if instance else order.order_line[:1].product_id.name,
            "status_label": "En prueba" if is_trial else "Activa",
            "is_trial": is_trial,
            "end_date": self._aei_validity_label(order),
            "tenant_login": "admin",
            "email": self.env.user.email or self.env.user.login,
            "user_first_name": (self.env.user.name or "Cliente").split()[0],
            "env_ready": False,
            "domain": "",
            "login_url": False,
            "demo_password": "",
        }
        if instance and instance.url and instance.state == "ready":
            host = instance.url.split("://", 1)[-1].rstrip("/")
            base = instance.url.rstrip("/") if is_demo else f"https://{host}"
            data.update({
                "env_ready": True,
                "domain": host,
                "login_url": f"{base}/web/login",
                "demo_password": instance._saas_demo_password_once() if is_demo else "",
            })
        return data

    def _aei_find_instance(self, partner):
        """Return the latest live environment bought with a confirmed order by this customer's company."""
        return self.env["saas.instance"].sudo().search([
            ("partner_id", "child_of", partner.commercial_partner_id.id),
            ("sale_order_id.state", "=", "sale"),
            ("state", "not in", ("deleted", "pending_delete")),
        ], order="id desc", limit=1)

    def _aei_find_paid_order(self, partner):
        """Return the confirmed order whose payment is done but whose environment is not created yet."""
        transaction = self.env["payment.transaction"].sudo().search([
            ("partner_id", "child_of", partner.commercial_partner_id.id),
            ("state", "=", "done"),
            ("sale_order_ids.state", "=", "sale"),
        ], order="id desc", limit=1)
        return transaction.sale_order_ids.filtered(lambda so: so.state == "sale")[:1]

    def _aei_validity_label(self, order):
        """Return the next renewal date of the order's subscription, as the screen prints it."""
        subscription = self.env["sale.subscription"].sudo().search(
            [("sale_order_id", "=", order.id)], order="id desc", limit=1,
        )
        date = subscription.recurring_next_date
        return date.strftime("%d %b %Y") if date else NO_DATE
