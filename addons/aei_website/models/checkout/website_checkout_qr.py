"""Isolated session sale.order and Banco Ganadero v1.17.4 QR transaction helpers."""
from odoo import models

from .checkout_done import simulation_allowed
from .checkout_order_line import order_line_values

# Public JSON route of payment_qr_ganadero that reports the state of a transaction.
QR_STATUS_ROUTE = "/payment/qr_ganadero/status"
# How often Step 3 asks for the payment state. The route itself throttles calls to the bank.
QR_POLL_INTERVAL_MS = 3000
# An annual plan is paid as twelve monthly units.
MONTHS_PER_YEAR = 12
# Session key storing the isolated draft sale.order created by this checkout flow.
SESSION_ORDER_KEY = "aei_checkout_order_id"


class WebsiteCheckoutQr(models.Model):
    """Handles isolated checkout order lookup and read-only/POST QR transaction wiring."""

    _inherit = "website"

    def _aei_get_session_order(self, partner, session):
        """Return the active draft checkout order bound to session, verifying partner ownership."""
        order_id = session.get(SESSION_ORDER_KEY) if session is not None else False
        if not order_id:
            return self.env["sale.order"]
        order = self.env["sale.order"].sudo().browse(int(order_id))
        if order.exists() and order.partner_id.id == partner.id and order.state == "draft":
            return order
        return self.env["sale.order"]

    def _aei_read_qr_transaction(self, plan, total_amount, session):
        """Read the existing QR transaction for Step 3 without writing to DB or calling the bank."""
        provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        is_demo = simulation_allowed() and (not provider or provider.state == "test")
        base = {"ready": False, "needs_prepare": True, "is_demo": is_demo, "error": False}
        if not provider or not plan:
            return base
        partner = self.env.user.partner_id.sudo()
        order = self._aei_get_session_order(partner, session)
        if not order or len(order.order_line) != 1 or order.order_line.product_id.id != plan["variant_id"]:
            return base
        if abs(order.amount_total - total_amount) >= 0.01:
            return base
        tx = self.env["payment.transaction"].sudo().search(
            [
                ("sale_order_ids", "in", order.ids),
                ("provider_code", "=", "qr_ganadero"),
                ("state", "in", ["draft", "pending", "error"]),
            ],
            order="id desc",
            limit=1,
        )
        if not tx:
            return base
        if tx.state == "error":
            return {
                "ready": False,
                "needs_prepare": False,
                "tx_id": tx.id,
                "reference": tx.reference,
                "qr_id": "",
                "qr_image": "",
                "is_demo": is_demo,
                "error": True,
            }
        if not tx.qr_ganadero_qr_id or abs(tx.amount - total_amount) >= 0.01:
            return base
        return {
            "ready": True,
            "needs_prepare": False,
            "tx_id": tx.id,
            "reference": tx.reference,
            "qr_id": tx.qr_ganadero_qr_id or tx.reference,
            "qr_image": tx.qr_ganadero_image or "",
            "is_demo": is_demo,
            "error": False,
            "status_url": QR_STATUS_ROUTE,
            "poll_interval_ms": QR_POLL_INTERVAL_MS,
            **self._aei_qr_wait_values(tx),
        }

    def aei_prepare_checkout_qr(self, plan_key, cycle, coupon, session, renew=False):
        """Prepare the checkout order and QR transaction from an explicit CSRF-protected POST.

        With ``renew`` the open QR is cancelled first (unless the bank reports it paid).
        """
        if self.env.user._is_public():
            return {}
        plans = self.env["product.template"].website_saas_plans()
        norm_key = "enterprise" if plan_key in ("advanced", "enterprise") else plan_key
        plan = next((p for p in plans if p["key"] == norm_key), plans[0] if plans else False)
        if not plan:
            return {}
        if renew:
            self._aei_cancel_open_qr(self.env.user.partner_id.sudo(), session)
        company = session.get("aei_checkout_company") or {}
        pricing = self._aei_checkout_pricing(plan["price"], cycle, "paid", coupon)
        months = MONTHS_PER_YEAR if cycle == "annual" else 1
        return self._aei_prepare_qr_transaction(plan, pricing["total_amount"], company, session, months)

    def _aei_prepare_qr_transaction(self, plan, total_amount, company, session=None, months=1):
        """Create or update the isolated checkout order and Banco Ganadero QR transaction."""
        partner = self.env.user.partner_id.sudo()
        order = self._aei_get_or_create_checkout_order(
            partner, plan, total_amount, company.get("name"), session, months,
        )
        provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        if not provider:
            return {
                "ready": False,
                "reference": order.name,
                "qr_image": "",
                "qr_id": "",
                "is_demo": simulation_allowed(),
            }
        tx = self.env["payment.transaction"].sudo().search(
            [
                ("sale_order_ids", "in", order.ids),
                ("provider_code", "=", "qr_ganadero"),
                ("state", "in", ["draft", "pending"]),
            ],
            order="id desc",
            limit=1,
        )
        if not tx:
            pm = self.env["payment.method"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
            if not pm and provider.payment_method_ids:
                pm = provider.payment_method_ids[0]
            ref = self.env["payment.transaction"].sudo()._compute_reference("qr_ganadero", prefix=order.name)
            tx = self.env["payment.transaction"].sudo().create({
                "provider_id": provider.id,
                "payment_method_id": pm.id if pm else False,
                "reference": ref,
                "amount": order.amount_total,
                "currency_id": order.currency_id.id,
                "partner_id": partner.id,
                "sale_order_ids": [(6, 0, [order.id])],
                "operation": "online_direct",
                "state": "pending",
            })
        elif abs(tx.amount - order.amount_total) >= 0.01:
            tx.write({"amount": order.amount_total, "qr_ganadero_qr_id": False})
        if not tx.qr_ganadero_qr_id:
            tx._get_specific_rendering_values({"reference": tx.reference, "amount": tx.amount})
        return {
            "ready": tx.state != "error" and bool(tx.qr_ganadero_qr_id),
            "tx_id": tx.id,
            "reference": tx.reference,
            "qr_id": tx.qr_ganadero_qr_id or tx.reference,
            "qr_image": tx.qr_ganadero_image or "",
            "is_demo": simulation_allowed() and provider.state == "test",
            "error": tx.state == "error",
            "status_url": QR_STATUS_ROUTE,
            "poll_interval_ms": QR_POLL_INTERVAL_MS,
            **self._aei_qr_wait_values(tx),
        }

    def _aei_get_or_create_checkout_order(
        self, partner, plan, total_amount, instance_name, session=None, months=1,
    ):
        """Ensure a dedicated draft sale.order exists for this checkout session without touching others.

        An annual plan is ``months`` = 12 at the catalogue price with the annual discount, so the
        invoice is the exact annual amount and the subscription lasts twelve months.
        """
        SaleOrder = self.env["sale.order"].sudo()
        order = self._aei_get_session_order(partner, session)
        bob = self.env["res.currency"].sudo().search([("name", "=", "BOB")], limit=1)
        if not order:
            order = SaleOrder.create({"partner_id": partner.id})
            if session is not None:
                session[SESSION_ORDER_KEY] = order.id
        if bob and order.pricelist_id.currency_id != bob:
            pl = self.env["product.pricelist"].sudo().search([("currency_id", "=", bob.id)], limit=1)
            if pl:
                order.pricelist_id = pl.id
        quantity, price_unit, discount = order_line_values(plan["price"], months, total_amount)
        line_vals = {
            "product_id": plan["variant_id"],
            "product_uom_qty": quantity,
            "price_unit": price_unit,
            "discount": discount,
            "tax_id": [(5, 0, 0)],
        }
        if "saas_instance_name" in self.env["sale.order.line"]._fields and instance_name:
            line_vals["saas_instance_name"] = instance_name
        if len(order.order_line) == 1 and order.order_line.product_id.id == plan["variant_id"]:
            order.order_line.sudo().write(line_vals)
        else:
            order.order_line.unlink()
            line_vals["order_id"] = order.id
            self.env["sale.order.line"].sudo().create(line_vals)
        return order
