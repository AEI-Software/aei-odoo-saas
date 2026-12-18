"""Checkout confirmation (demo QR / 15-day trial) and Step Done summary."""
import logging
from datetime import datetime, timedelta
import re

from odoo import fields, models

from .website_checkout_qr import MONTHS_PER_YEAR, SESSION_ORDER_KEY

_logger = logging.getLogger(__name__)


class WebsiteCheckoutOrder(models.Model):
    """Confirms checkout trials/demo payments and builds the Step Done confirmation summary."""

    _inherit = "website"

    def aei_confirm_checkout(self, plan_key, cycle, mode, coupon, session):
        """Confirm either the QR payment (in test/demo mode) or the 15-day free trial."""
        if self.env.user._is_public():
            return False
        clean_ctx = {k: v for k, v in self.env.context.items() if k != "company_id"}
        clean_self = self.with_context(clean_ctx)
        plans = clean_self.env["product.template"].website_saas_plans()
        norm_key = "enterprise" if plan_key in ("advanced", "enterprise") else plan_key
        plan = next((p for p in plans if p["key"] == norm_key), plans[0] if plans else False)
        if not plan:
            return False
        company = session.get("aei_checkout_company") or {}
        pricing = clean_self._aei_checkout_pricing(plan["price"], cycle, mode, coupon)
        months = MONTHS_PER_YEAR if cycle == "annual" else 1
        partner = clean_self.env.user.partner_id.sudo()
        if mode == "paid":
            qr_info = clean_self._aei_prepare_qr_transaction(
                plan, pricing["total_amount"], company, session, months,
            )
            if not qr_info.get("is_demo"):
                # Real provider: only the bank (Point 7 webhook) may mark the payment as done.
                return False
            tx = clean_self.env["payment.transaction"].sudo().browse(qr_info.get("tx_id"))
            if tx and tx.exists() and tx.state != "done":
                tx._process_notification_data({
                    "qrId": tx.qr_ganadero_qr_id or tx.reference,
                    "transactionId": f"GAN-{tx.id:08d}",
                    "payDate": datetime.utcnow().strftime("%d%m%Y"),
                })
                try:
                    tx._post_process()
                except Exception:  # noqa: BLE001
                    _logger.exception("AEI checkout: invoice e-mail deferred to cron for %s", tx.reference)
            order = tx.sale_order_ids[:1]
        else:
            if clean_self.env["saas.instance"].sudo()._saas_trial_used(partner):
                # One free trial per company: the wizard tells the customer to buy a plan.
                if session is not None:
                    session["aei_checkout_error"] = "trial_used"
                return False
            order = clean_self._aei_get_or_create_checkout_order(partner, plan, 0.0, company.get("name"), session)
            if order.state == "draft":
                order.action_confirm()
            sub = clean_self.env["sale.subscription"].sudo().search(
                [("sale_order_id", "=", order.id)], order="id desc", limit=1
            )
            stage = clean_self.env.ref(
                "subscription_oca.subscription_stage_in_progress", raise_if_not_found=False
            )
            if sub and stage:
                # Set stage first: subscription_oca.write() resets recurring_next_date to today on stage_id write.
                sub.write({"stage_id": stage.id})
                sub.write({"recurring_next_date": fields.Date.today() + timedelta(days=15)})
        if order and session is not None:
            session.pop(SESSION_ORDER_KEY, None)
        return order.id if order else False

    def _aei_build_done_summary(self, mode, company):
        """Build the confirmation summary shown on Step Done (.aei-success)."""
        raw_name = company.get("name") or self.env.user.name or "mi-empresa"
        slug = re.sub(r"[^a-z0-9]+", "-", raw_name.lower()).strip("-")[:32] or "mi-empresa"
        partner = self.env.user.partner_id.sudo()
        inst = self.env["saas.instance"].sudo().search(
            [("partner_id", "=", partner.id)], order="id desc", limit=1
        )
        tenant_slug = (inst.tenant_id if inst and inst.tenant_id else slug)
        if inst and inst.url:
            domain = re.sub(r"^https?://", "", inst.url).rstrip("/")
        else:
            domain = f"{tenant_slug}.aeisoftware.com"
        provider = self.env["payment.provider"].sudo().search([("code", "=", "qr_ganadero")], limit=1)
        # Demo only: with no SMTP the customer cannot receive the credentials e-mail, so the
        # generated password is shown here. Never shown when the provider is enabled (production).
        is_demo = not provider or provider.state == "test"
        login_url = f"http://{tenant_slug}.localhost:8080/web/login" if is_demo else f"https://{domain}/web/login"
        return {
            "status_label": "En prueba" if mode == "trial" else "Activa",
            "domain": domain,
            "login_url": login_url,
            "tenant_login": "admin",
            "demo_password": (inst.admin_password or "") if (inst and is_demo) else "",
            "email": self.env.user.email or self.env.user.login,
            "user_first_name": (self.env.user.name or "Cliente").split()[0],
        }
