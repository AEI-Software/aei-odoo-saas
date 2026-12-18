# -*- coding: utf-8 -*-
"""The plan name the customer reads, never the technical key (HU-12)."""

from odoo import api, fields, models


class SaasInstancePlanLabel(models.Model):
    """Adds ``plan_label``: «Advanced» for the technical key ``enterprise``."""

    _inherit = 'saas.instance'

    plan_label = fields.Char(
        string='Plan name', compute='_compute_plan_label',
        help='Name of the plan as the customer sees it in e-mails, the portal and the contract.',
    )

    @api.depends('plan')
    def _compute_plan_label(self):
        """Use the label of the plan selection, so every screen says the same name."""
        labels = dict(self._fields['plan']._description_selection(self.env))
        for instance in self:
            instance.plan_label = labels.get(instance.plan) or (instance.plan or 'Starter').capitalize()
