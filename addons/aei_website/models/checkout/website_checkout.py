"""Multi-step AEI SaaS checkout: read-only context, Boliviano pricing, and company persistence."""
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from odoo import models

from ..plans.plan_pricing import annual_amounts, format_money

INDUSTRY_LABELS = {
    "commerce": "Comercial",
    "industry": "Industrial",
    "services": "Servicios",
}


class WebsiteCheckout(models.Model):
    """Extends website with read-only context and company persistence for the 3-step AEI checkout."""

    _inherit = "website"

    def aei_checkout_context(self, params, session):
        """Build the template rendering dictionary for GET /checkout without DB writes."""
        self.ensure_one()
        plans = self.env["product.template"].website_saas_plans()
        raw_key = (params.get("plan") or "starter").strip().lower()
        plan_key = "enterprise" if raw_key in ("advanced", "enterprise") else raw_key
        plan = next((p for p in plans if p["key"] == plan_key), plans[0] if plans else False)
        if not plan:
            return {"aei_has_plans": False, "aei_plan": False, "aei_step": "empty"}
        cycle = "annual" if params.get("cycle") == "annual" else "monthly"
        mode = "trial" if params.get("mode") == "trial" else "paid"
        coupon_eval = self.aei_evaluate_coupon(params.get("coupon"))
        coupon = coupon_eval["code"]
        is_public = self.env.user._is_public()
        auth_tab = "login" if params.get("auth") == "login" else "register"

        company = dict(session.get("aei_checkout_company") or {})
        if not is_public:
            partner = self.env.user.partner_id.sudo()
            company.setdefault("kind", partner.aei_account_kind or "company")
            company.setdefault("industry", partner.aei_business_industry or "services")
            company.setdefault("name", partner.company_name or partner.name or "")
            company.setdefault("nit", partner.vat or "")
            company.setdefault("phone", partner.phone or "")
            company.setdefault("city", partner.city or "Santa Cruz de la Sierra")

        req_step = (params.get("step") or "").strip()
        if is_public:
            step = "1"
        elif req_step in ("1", "2", "3", "done"):
            step = req_step
        else:
            step = "2"

        pricing = self._aei_checkout_pricing(plan["price"], cycle, mode, coupon_eval["submitted"])
        now = datetime.utcnow()
        end_dt = now + (timedelta(days=15) if mode == "trial" else timedelta(days=365 if cycle == "annual" else 30))
        qr_info = {}
        done_info = {}
        if not is_public and step == "3" and mode == "paid":
            qr_info = self._aei_read_qr_transaction(plan, pricing["total_amount"], session)
        elif not is_public and step == "done":
            done_info = self._aei_build_done_summary()
            if not done_info:
                # Nothing was bought: never show "Pago confirmado", send the customer back to Step 1.
                step = "1"

        base_q = {"plan": "advanced" if plan_key == "enterprise" else plan_key, "cycle": cycle, "mode": mode}
        if coupon:
            base_q["coupon"] = coupon
        return {
            "aei_has_plans": True,
            "aei_plan": plan,
            "aei_plan_param": base_q["plan"],
            "aei_cycle": cycle,
            "aei_mode": mode,
            "aei_coupon": coupon,
            "aei_coupon_enabled": coupon_eval["is_configured"],
            "aei_coupon_input": coupon_eval["submitted"],
            "aei_coupon_feedback": coupon_eval,
            "aei_step": step,
            "aei_auth_tab": auth_tab,
            "aei_is_public": is_public,
            "aei_user": self.env.user,
            "aei_company": company,
            "aei_pricing": pricing,
            "aei_qr": qr_info,
            "aei_done": done_info,
            "aei_trial_used": session.pop("aei_checkout_error", None) == "trial_used",
            "aei_start_date": now.strftime("%d %b %Y"),
            "aei_end_date": end_dt.strftime("%d %b %Y"),
            "aei_step1_url": "/checkout?" + urlencode({**base_q, "step": "1"}),
            "aei_step2_url": "/checkout?" + urlencode({**base_q, "step": "2"}),
            "aei_step2_redirect": "/checkout?" + urlencode({**base_q, "step": "2"}),
            "aei_url_monthly": "/checkout?" + urlencode({**base_q, "cycle": "monthly", "step": step}),
            "aei_url_annual": "/checkout?" + urlencode({**base_q, "cycle": "annual", "step": step}),
            "aei_url_trial": "/checkout?" + urlencode({**base_q, "mode": "trial", "step": step}),
            "aei_url_paid": "/checkout?" + urlencode({**base_q, "mode": "paid", "step": step}),
            "aei_step_done_url": "/checkout?" + urlencode({**base_q, "step": "done"}),
        }

    def _aei_checkout_pricing(self, monthly_price, cycle, mode, coupon):
        """Compute Boliviano amounts for the right-hand TU SELECCIÓN summary card."""
        annual_rate = self.aei_annual_discount_rate()
        annual_pct_label = self.aei_annual_discount_percent_label()
        if cycle == "annual":
            ann = annual_amounts(monthly_price, discount_rate=annual_rate)
            base = ann["total"] + ann["saving"]
            annual_discount = ann["saving"]
            subtotal = ann["total"]
        else:
            base = Decimal(str(monthly_price))
            annual_discount = Decimal("0.00")
            subtotal = base
        coupon_eval = self.aei_evaluate_coupon(coupon)
        coupon_discount = (
            (subtotal * coupon_eval["rate"]).quantize(Decimal("0.01"))
            if coupon_eval["status"] == "applied"
            else Decimal("0.00")
        )
        net_total = subtotal - coupon_discount
        payable = Decimal("0.00") if mode == "trial" else net_total
        return {
            "period_label": "12 mensualidades" if cycle == "annual" else "1 mensualidad",
            "base_label": format_money(base),
            "annual_percent_label": annual_pct_label,
            "annual_discount_label": ("−" + format_money(annual_discount)) if annual_discount else False,
            "annual_saving_raw": format_money(annual_discount) if annual_discount else False,
            "coupon_code": coupon_eval["code"],
            "coupon_percent_label": coupon_eval["percent_label"],
            "coupon_discount_label": ("−" + format_money(coupon_discount)) if coupon_discount else False,
            "subtotal_label": format_money(net_total),
            "trial_discount_label": ("−" + format_money(net_total)) if mode == "trial" else False,
            "total_label": format_money(payable),
            "total_amount": float(net_total),
        }

    def aei_save_checkout_company(self, post, session):
        """Save Step 2 company details to session and the authenticated user's res.partner."""
        name = (post.get("name") or "").strip()[:120]
        city = (post.get("city") or "Santa Cruz de la Sierra").strip()[:100]
        nit = (post.get("nit") or "").strip()[:30]
        phone = (post.get("phone") or "").strip()[:30]
        kind = "person" if post.get("kind") == "person" else "company"
        industry = post.get("industry") if post.get("industry") in INDUSTRY_LABELS else "services"
        if not name or not city:
            return False
        company_data = {
            "kind": kind,
            "industry": industry,
            "name": name,
            "nit": nit,
            "phone": phone,
            "city": city,
        }
        session["aei_checkout_company"] = company_data
        session["saas_instance_name"] = name
        if not self.env.user._is_public():
            bolivia = self.env.ref("base.bo", raise_if_not_found=False)
            partner = self.env.user.partner_id.sudo()
            vals = {
                "company_name": name,
                "aei_account_kind": kind,
                "aei_business_industry": industry,
                "city": city,
                "street": partner.street or city,
                "zip": partner.zip or "0000",
            }
            if nit:
                vals["vat"] = nit
            if phone:
                vals["phone"] = phone
            if bolivia:
                vals["country_id"] = bolivia.id
            partner.write(vals)
        return True
