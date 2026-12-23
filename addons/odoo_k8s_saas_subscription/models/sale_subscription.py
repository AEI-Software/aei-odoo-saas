"""
models/sale_subscription.py

Subscription lifecycle hooks for SaaS provisioning/suspension,
portal.mixin for customer-facing /my/subscriptions portal,
and re-provision action when an instance is manually deleted.

Stage transitions:
  → In Progress : provision the linked saas.instance (if not already)
  → Closed      : delete/suspend the linked saas.instance
"""
import logging
import os

import requests

from odoo import models, fields, api, _
from odoo.exceptions import UserError

logger = logging.getLogger(__name__)

PORTAL_URL = os.getenv("SAAS_PORTAL_URL", "http://portal.aeisoftware.svc.cluster.local:8000")
PORTAL_KEY = os.getenv("SAAS_PORTAL_KEY", "")

# Stage XML IDs from subscription_oca
_STAGE_IN_PROGRESS = "subscription_oca.subscription_stage_in_progress"
_STAGE_CLOSED = "subscription_oca.subscription_stage_closed"


class SaleSubscription(models.Model):
    _inherit = ["sale.subscription", "portal.mixin"]
    _name = "sale.subscription"

    # ── Relational fields ───────────────────────────────────────
    saas_instance_ids = fields.One2many(
        "saas.instance",
        "subscription_id",
        string="SaaS Instances",
    )

    # ── Computed fields ─────────────────────────────────────────
    saas_instance_count = fields.Integer(
        string="SaaS Instances",
        compute="_compute_saas_instance_count",
    )
    has_active_instance = fields.Boolean(
        compute="_compute_saas_instance_count",
    )

    # ── Per-user billing computed fields ──────────────────────────
    current_user_count = fields.Integer(
        string="Current Users",
        compute="_compute_user_billing",
        help="Sum of active users across all instances linked to this subscription.",
    )
    extra_users = fields.Integer(
        string="Extra Users",
        compute="_compute_user_billing",
        help="Number of users beyond the included amount.",
    )
    extra_users_amount = fields.Float(
        string="Extra Users Amount",
        compute="_compute_user_billing",
        digits="Product Price",
        help="Monthly charge for extra users (extra_users × price_per_extra_user).",
    )
    support_hours_included = fields.Float(
        string="Support Hours / Month",
        related="template_id.support_hours_included",
        help="Monthly support hours included per instance (pooled, expire monthly). "
             "Consumption tracking arrives with the helpdesk integration.",
    )
    @api.depends("saas_instance_ids", "saas_instance_ids.state")
    def _compute_saas_instance_count(self):
        for rec in self:
            active = rec.saas_instance_ids.filtered(
                lambda i: i.state not in ("deleted",)
            )
            rec.saas_instance_count = len(active)
            rec.has_active_instance = bool(active)

    @api.depends(
        "saas_instance_ids.user_count",
        "saas_instance_ids.state",
        "template_id.included_users",
        "template_id.price_per_extra_user",
    )
    def _compute_user_billing(self):
        for rec in self:
            active_instances = rec.saas_instance_ids.filtered(
                lambda i: i.state not in ("deleted",)
            )
            # user_count = -1 is the portal's connectivity-error sentinel;
            # it must never subtract from the billable total.
            total_users = sum(
                c for c in active_instances.mapped("user_count") if c >= 0
            )
            included = rec.template_id.included_users if rec.template_id else 0
            extra = max(0, total_users - included)
            price = rec.template_id.price_per_extra_user if rec.template_id else 0.0

            rec.current_user_count = total_users
            rec.extra_users = extra
            rec.extra_users_amount = extra * price

    # ── Portal mixin ────────────────────────────────────────────
    def _compute_access_url(self):
        super()._compute_access_url()
        for rec in self:
            rec.access_url = f"/my/subscriptions/{rec.id}"

    # ── Actions ─────────────────────────────────────────────────
    def action_view_saas_instances(self):
        """Open a list of linked SaaS instances."""
        self.ensure_one()
        instances = self.env["saas.instance"].search([
            ("subscription_id", "=", self.id),
        ])
        action = {
            "type": "ir.actions.act_window",
            "name": _("SaaS Instances"),
            "res_model": "saas.instance",
            "view_mode": "list,form",
            "domain": [("id", "in", instances.ids)],
            "context": {"default_subscription_id": self.id},
        }
        if len(instances) == 1:
            action["view_mode"] = "form"
            action["res_id"] = instances.id
        return action

    def action_portal_upgrade(self, new_template_id: int):
        """Change the subscription plan from the customer portal.

        Validates that the new template is a SaaS plan and is different from
        the current one. The existing write() hook on template_id change handles
        the K8s resource update (CPU/RAM/workers) automatically.
        Must be called via sudo() from a controller that has already validated
        the portal user's ownership of this subscription.
        """
        self.ensure_one()
        new_template = self.env["sale.subscription.template"].sudo().browse(new_template_id)
        if not new_template.exists():
            raise UserError(_("Plan not found."))
        if not getattr(new_template, "is_saas_plan", False):
            raise UserError(_("Invalid plan selected."))
        if new_template.id == self.template_id.id:
            raise UserError(_("Already on plan: %s") % new_template.name)
        old_plan = self.template_id.name if self.template_id else "?"
        self.write({"template_id": new_template_id})
        logger.info(
            "action_portal_upgrade: subscription %s changed from '%s' to '%s' by portal user",
            self.display_name, old_plan, new_template.name,
        )

    def action_reprovision_instance(self):
        """Re-create and provision a saas.instance when the old one was deleted."""
        self.ensure_one()

        # Guard: subscription must be "In Progress"
        stage_in_progress = self.env.ref(_STAGE_IN_PROGRESS, raise_if_not_found=False)
        if stage_in_progress and self.stage_id.id != stage_in_progress.id:
            raise UserError(
                _("You can only re-provision an instance for subscriptions "
                  "that are in the 'In Progress' stage.")
            )

        # Guard: must not already have an active instance
        existing = self.env["saas.instance"].search([
            ("subscription_id", "=", self.id),
            ("state", "not in", ["deleted"]),
        ], limit=1)
        if existing:
            raise UserError(
                _("This subscription already has an active instance: %s.\n"
                  "Delete it first if you want to re-provision.")
                % existing.tenant_id
            )

        # Generate a new tenant ID
        sub_code = (self.name or "").lower().replace("/", "-")
        tenant_id = self._generate_saas_tenant_id(self.partner_id, sub_code)

        # Determine plan from subscription template
        plan = self.template_id.plan or "starter" if self.template_id else "starter"
        storage_gi = self.template_id.storage_gi or 10 if self.template_id else 10

        # Determine saas product to copy configuration
        saas_product = False
        if self.sale_order_id:
            saas_category = self.env.ref("odoo_k8s_saas.product_category_odoo_saas", raise_if_not_found=False)
            for line in self.sale_order_id.order_line:
                if not line.product_id: continue
                in_categ = saas_category and self._is_saas_category(line.product_id.categ_id, saas_category)
                in_name = "saas" in (line.product_id.name or "").lower()
                if in_categ or in_name:
                    saas_product = line.product_id
                    break

        instance = self.env["saas.instance"].create({
            "name": f"{self.partner_id.name} — Re-provision ({self.display_name})",
            "tenant_id": tenant_id,
            "plan": plan,
            "storage_gi": storage_gi,
            "partner_id": self.partner_id.id,
            "sale_order_id": self.sale_order_id.id if self.sale_order_id else False,
            "subscription_id": self.id,
            "odoo_version": saas_product.odoo_version if saas_product else "18.0",
            "custom_image": saas_product.custom_image if saas_product else False,
            "install_modules": saas_product.install_modules if saas_product else False,
            "addons_repos_json": saas_product.addons_repos_json if saas_product else "[]",
        })

        logger.info(
            "Re-provisioned instance %s for subscription %s",
            instance.tenant_id, self.display_name,
        )

        # Auto-provision it
        try:
            instance.action_provision()
        except Exception:
            logger.exception(
                "Auto-provision failed for re-provisioned instance %s",
                instance.tenant_id,
            )

        # Return the instance form view
        return {
            "type": "ir.actions.act_window",
            "name": _("Re-provisioned Instance"),
            "res_model": "saas.instance",
            "view_mode": "form",
            "res_id": instance.id,
        }

    # ── Stage-change and Template-change hooks ────────────────────────────────
    def write(self, vals):
        """Detect stage_id, template_id, and recurring_next_date changes and trigger SaaS actions."""
        old_stages = {rec.id: rec.stage_id.id for rec in self}
        old_templates = {rec.id: rec.template_id.id for rec in self}
        res = super().write(vals)

        # Handle template_id change (Upgrades)
        if "template_id" in vals:
            for rec in self:
                if old_templates.get(rec.id) == rec.template_id.id:
                    continue

                old_template = self.env["sale.subscription.template"].browse(
                    old_templates.get(rec.id)
                )
                new_template = rec.template_id

                # ── 1. Update K8s resources ───────────────────────────────
                instances = self.env["saas.instance"].search([
                    ("subscription_id", "=", rec.id),
                    ("state", "not in", ["deleted"]),
                ])
                plan = new_template.plan or "starter"
                new_storage = new_template.storage_gi or 10

                for inst in instances:
                    if inst.plan != plan or inst.storage_gi != new_storage:
                        logger.info(
                            "Upgrade/Downgrade: Subscription %s template %s→%s. "
                            "Updating instance %s.",
                            rec.display_name, old_template.id, new_template.id,
                            inst.tenant_id,
                        )
                        inst.write({"plan": plan, "storage_gi": new_storage})
                        try:
                            inst.action_upgrade()
                        except Exception:
                            logger.exception(
                                "Failed to apply upgraded resource limits for %s",
                                inst.tenant_id,
                            )

                # ── 2. Update billing lines ───────────────────────────────
                if new_template.product_id:
                    new_price = (
                        new_template.recurring_price
                        if new_template.recurring_price
                        else new_template.product_id.list_price
                    )
                    new_name = new_template.name or new_template.product_id.display_name

                    if old_template and old_template.product_id:
                        # Replace lines that match the old template's product
                        old_lines = rec.sale_subscription_line_ids.filtered(
                            lambda l: l.product_id == old_template.product_id
                        )
                    else:
                        # Fallback: replace lines that are SaaS plan products
                        # (identified by being in the SaaS category or having "saas" in name)
                        saas_categ = self.env.ref(
                            "odoo_k8s_saas.product_category_odoo_saas",
                            raise_if_not_found=False,
                        )
                        old_lines = rec.sale_subscription_line_ids.filtered(
                            lambda l: (
                                (saas_categ and self._is_saas_category(
                                    l.product_id.categ_id, saas_categ))
                                or "saas" in (l.product_id.name or "").lower()
                            )
                        )

                    if old_lines:
                        old_lines.write({
                            "product_id": new_template.product_id.id,
                            "name": new_name,
                            "price_unit": new_price,
                        })
                        logger.info(
                            "Billing line updated for subscription %s: "
                            "%s → %s at %.2f",
                            rec.display_name,
                            old_template.name if old_template else "?",
                            new_name, new_price,
                        )
                    else:
                        # No matching line found — create one
                        self.env["sale.subscription.line"].create({
                            "sale_subscription_id": rec.id,
                            "product_id": new_template.product_id.id,
                            "name": new_name,
                            "product_uom_qty": 1.0,
                            "price_unit": new_price,
                        })
                        logger.info(
                            "Created new billing line for subscription %s: %s at %.2f",
                            rec.display_name, new_name, new_price,
                        )
                else:
                    logger.warning(
                        "Template %s has no product_id — billing lines NOT updated "
                        "for subscription %s. Set 'Recurring Product' on the template.",
                        new_template.name, rec.display_name,
                    )

        if "stage_id" not in vals:
            return res

        new_stage_id = int(vals["stage_id"])  # RPC may deliver as str; cast for safe comparison

        # Resolve known stage IDs
        stage_in_progress = self.env.ref(_STAGE_IN_PROGRESS, raise_if_not_found=False)
        stage_closed = self.env.ref(_STAGE_CLOSED, raise_if_not_found=False)

        if not stage_closed:
            logger.warning(
                "Stage XML ID '%s' not found — instance cleanup on Closed is DISABLED. "
                "Ensure subscription_oca is installed.",
                _STAGE_CLOSED,
            )

        for rec in self:
            old_stage_id = old_stages.get(rec.id)
            if old_stage_id == new_stage_id:
                continue  # no change

            # Find linked SaaS instances
            instances = self.env["saas.instance"].search([
                ("subscription_id", "=", rec.id),
                ("state", "not in", ["deleted"]),
            ])

            # → In Progress: create and provision
            if stage_in_progress and new_stage_id == stage_in_progress.id:
                # Guard: only provision if the template is marked as a SaaS plan
                # Only a free trial may start an environment from here. A paid order gets
                # its environment when the invoice is paid (saas_sale.py), never before.
                if (not instances and rec.sale_order_id
                        and rec.template_id and getattr(rec.template_id, 'is_saas_plan', False)
                        and rec._saas_may_start_trial()):
                    # Collect ALL SaaS order lines (one instance per line)
                    saas_category = self.env.ref(
                        "odoo_k8s_saas.product_category_odoo_saas",
                        raise_if_not_found=False,
                    )
                    saas_lines = []
                    for line in rec.sale_order_id.order_line:
                        if not line.product_id:
                            continue
                        in_categ = (saas_category
                                    and rec._is_saas_category(
                                        line.product_id.categ_id, saas_category))
                        in_name = "saas" in (line.product_id.name or "").lower()
                        if in_categ or in_name:
                            saas_lines.append(line)

                    for sol in saas_lines:
                        saas_product = sol.product_id
                        sub_code = (rec.name or "").lower().replace("/", "-")
                        tenant_id = rec._generate_saas_tenant_id(
                            rec.partner_id, sub_code, sol)
                        # Append version suffix when there are multiple SaaS lines
                        if len(saas_lines) > 1 and saas_product.odoo_version:
                            tenant_id = f"{tenant_id}-{saas_product.odoo_version.replace('.', '')}"

                        # ── Idempotency guard 1: by sale_order_line_id ────────
                        existing = self.env["saas.instance"].search(
                            [("sale_order_line_id", "=", sol.id)], limit=1,
                        )
                        if existing:
                            logger.warning(
                                "write() subscription %s: order line %s already "
                                "has saas.instance (id=%s) — reusing.",
                                rec.name, sol.id, existing.id,
                            )
                            if not existing.subscription_id:
                                existing.subscription_id = rec.id
                            instances |= existing
                            continue

                        # ── Idempotency guard 2: by tenant_id ─────────────────
                        existing_by_tid = self.env["saas.instance"].search(
                            [("tenant_id", "=", tenant_id)], limit=1,
                        )
                        if existing_by_tid:
                            logger.warning(
                                "write() subscription %s: tenant_id '%s' "
                                "already exists (id=%s) — reusing.",
                                rec.name, tenant_id, existing_by_tid.id,
                            )
                            if not existing_by_tid.subscription_id:
                                existing_by_tid.subscription_id = rec.id
                            instances |= existing_by_tid
                            continue

                        # ── Create instance ───────────────────────────────────
                        plan = rec.template_id.plan or "starter" if rec.template_id else "starter"
                        storage_gi = rec.template_id.storage_gi or 10 if rec.template_id else 10

                        inst = self.env["saas.instance"].create({
                            "name": f"{rec.partner_id.name} — {rec.display_name}",
                            "tenant_id": tenant_id,
                            "plan": plan,
                            "storage_gi": storage_gi,
                            "partner_id": rec.partner_id.id,
                            "sale_order_id": rec.sale_order_id.id,
                            "sale_order_line_id": sol.id,
                            "subscription_id": rec.id,
                            "odoo_version": saas_product.odoo_version if saas_product else "18.0",
                            "custom_image": saas_product.custom_image if saas_product else False,
                            "install_modules": saas_product.install_modules if saas_product else False,
                            "addons_repos_json": saas_product.addons_repos_json if saas_product else "[]",
                            "is_trial": True,
                            "trial_company_key": self.env["saas.instance"]._saas_trial_key(rec.partner_id),
                        })
                        logger.info(
                            "Created saas.instance %s (version=%s) from "
                            "subscription %s, order line %s",
                            inst.tenant_id, inst.odoo_version,
                            rec.name, sol.id,
                        )
                        instances |= inst

                # Single entry point: provisions draft/failed instances and e-mails once.
                instances._saas_start_environment()

            # → Closed: suspend every running environment and stamp the closing date
            elif stage_closed and new_stage_id == stage_closed.id:
                rec._saas_close_instances(instances)

        return res

    def _generate_saas_tenant_id(self, partner, suffix="", order_line=None):
        """Return the tenant id of a new environment, named after the customer's company.

        ``suffix`` (the subscription code) is only used when the plain name is taken.
        """
        Instance = self.env["saas.instance"]
        company = Instance._saas_company_name(partner, order_line)
        return Instance._saas_build_tenant_id(company, suffix)

    def _is_saas_category(self, categ, saas_categ):
        """Return True if categ is saas_categ or a child of it."""
        while categ:
            if categ.id == saas_categ.id:
                return True
            categ = categ.parent_id
        return False

    @api.model
    def _cron_sync_user_count(self):
        """Cron: sync active-user counts from the portal API.

        Calls GET /api/v1/instances/{tenant_id} for each active instance
        and updates saas.instance.user_count.
        """
        instances = self.env["saas.instance"].search([
            ("state", "in", ["ready", "provisioning"]),
        ])
        logger.info("_cron_sync_user_count: syncing %d instances", len(instances))
        for inst in instances:
            try:
                resp = requests.get(
                    f"{PORTAL_URL}/api/v1/instances/{inst.tenant_id}",
                    headers={"X-API-Key": PORTAL_KEY},
                    timeout=10,
                )
                if resp.status_code != 200:
                    continue
                data = resp.json()
                user_count = data.get("user_count", 0)
                if user_count < 0:
                    # -1 = portal could not reach the tenant DB; keep the
                    # last known good count instead of storing the sentinel.
                    logger.warning(
                        "_cron_sync_user_count: portal reported connectivity "
                        "error for %s — keeping previous count %d",
                        inst.tenant_id, inst.user_count,
                    )
                    continue
                if user_count != inst.user_count:
                    inst.user_count = user_count
                    logger.info(
                        "_cron_sync_user_count: %s → %d users",
                        inst.tenant_id, user_count,
                    )
            except Exception:
                logger.exception(
                    "_cron_sync_user_count: failed for %s", inst.tenant_id
                )

    @api.model
    def _cron_update_extra_user_line(self):
        """Daily cron: update subscription line qty for extra users.

        For each active SaaS subscription:
        - If extra_users > 0: create or update an "Extra User" line
          with qty = extra_users and price = template.price_per_extra_user
        - If extra_users <= 0: remove any existing "Extra User" line

        This runs daily, ensuring the subscription line reflects the current
        user count before OCA's invoicing cron generates the monthly invoice.
        """
        stage_in_progress = self.env.ref(_STAGE_IN_PROGRESS, raise_if_not_found=False)
        if not stage_in_progress:
            logger.warning(
                "_cron_update_extra_user_line: stage '%s' not found — skipping.",
                _STAGE_IN_PROGRESS,
            )
            return

        active_subs = self.search([
            ("stage_id", "=", stage_in_progress.id),
            ("template_id.is_saas_plan", "=", True),
        ])

        extra_user_product = self.env.ref(
            "odoo_k8s_saas_subscription.product_extra_user",
            raise_if_not_found=False,
        )
        if not extra_user_product:
            logger.error(
                "_cron_update_extra_user_line: missing product "
                "'product_extra_user' — cannot bill extra users."
            )
            return

        logger.info(
            "_cron_update_extra_user_line: processing %d active subscriptions",
            len(active_subs),
        )

        for sub in active_subs:
            extra = sub.extra_users  # computed field
            existing_line = sub.sale_subscription_line_ids.filtered(
                lambda l: l.product_id == extra_user_product
            )

            if extra <= 0:
                # No extra users — remove the billing line if present
                if existing_line:
                    existing_line.unlink()
                    logger.info(
                        "_cron_update_extra_user_line: removed extra-user line "
                        "from subscription %s (no extra users)",
                        sub.display_name,
                    )
                continue

            price = sub.template_id.price_per_extra_user

            if existing_line:
                # Update qty/price only if changed
                if existing_line.product_uom_qty != extra or existing_line.price_unit != price:
                    existing_line.write({
                        "product_uom_qty": extra,
                        "price_unit": price,
                        "name": f"Extra Users ({extra} × {price} Bs./user/month)",
                    })
                    logger.info(
                        "_cron_update_extra_user_line: updated %s → %d extra users "
                        "× %.2f Bs.",
                        sub.display_name, extra, price,
                    )
            else:
                # Create new extra-user line
                self.env["sale.subscription.line"].create({
                    "sale_subscription_id": sub.id,
                    "product_id": extra_user_product.id,
                    "name": f"Extra Users ({extra} × {price} Bs./user/month)",
                    "product_uom_qty": extra,
                    "price_unit": price,
                })
                logger.info(
                    "_cron_update_extra_user_line: created extra-user line for "
                    "%s → %d extra users × %.2f Bs.",
                    sub.display_name, extra, price,
                )

    # NOTE: no generate_invoice override for emailing. With invoicing_mode
    # 'invoice'/'invoice_send', subscription_oca already posts the invoice and
    # emails it (PDF attached) using template_id.invoice_mail_template_id —
    # which the SaaS templates point at email_template_renewal_invoice.
    # A manual send here produced duplicate renewal emails.
