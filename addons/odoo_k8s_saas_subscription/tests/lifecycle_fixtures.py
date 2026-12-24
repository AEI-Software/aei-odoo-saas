# -*- coding: utf-8 -*-
"""Shared fixtures for the HU-15 tests: a subscription, its environments and its renewal invoices."""

from datetime import timedelta
from unittest.mock import patch

from odoo import fields

STAGE_IN_PROGRESS = 'subscription_oca.subscription_stage_in_progress'
STAGE_CLOSED = 'subscription_oca.subscription_stage_closed'
TEMPLATE_STARTER = 'odoo_k8s_saas_subscription.subscription_template_saas_starter'
INSTANCE_CLASS = 'odoo.addons.odoo_k8s_saas.models.saas_instance.SaasInstance'


class LifecycleFixtures:
    """Mixin for TransactionCase: builds the records and silences the portal and the mail server."""

    def setup_lifecycle(self):
        """Create the customer and replace stop, resume and send_mail by harmless doubles."""
        self.partner = self.env['res.partner'].create({'name': 'Ana Mora', 'email': 'ana@mora.com.bo'})
        self.today = fields.Date.today()
        self.stop = self._start(patch(
            INSTANCE_CLASS + '.action_stop', autospec=True,
            side_effect=lambda rec: rec.write({'state': 'suspended'})))
        self.resume = self._start(patch(
            INSTANCE_CLASS + '.action_resume', autospec=True,
            side_effect=lambda rec: rec.write({'state': 'ready'})))
        self.send_mail = self._start(patch.object(
            type(self.env['mail.template']), 'send_mail', autospec=True))

    def _start(self, patcher):
        """Start a patch, undo it when the test ends and return its mock."""
        mock = patcher.start()
        self.addCleanup(patcher.stop)
        return mock

    def make_subscription(self, **values):
        """Return a running starter subscription whose next renewal is a month away."""
        vals = {
            'partner_id': self.partner.id,
            'template_id': self.env.ref(TEMPLATE_STARTER).id,
            'pricelist_id': self.env['product.pricelist'].search([], limit=1).id,
            'stage_id': self.env.ref(STAGE_IN_PROGRESS).id,
            'in_progress': True,
            'recurring_next_date': self.today + timedelta(days=30),
        }
        return self.env['sale.subscription'].create(dict(vals, **values))

    def make_instance(self, subscription, tenant, state='ready', **values):
        """Return an environment of the subscription in the given state."""
        vals = {'name': tenant, 'tenant_id': tenant, 'partner_id': self.partner.id,
                'subscription_id': subscription.id, 'state': state}
        return self.env['saas.instance'].create(dict(vals, **values))

    def make_invoice(self, subscription, days_overdue):
        """Return a posted, unpaid renewal invoice that fell due ``days_overdue`` days ago."""
        due = self.today - timedelta(days=days_overdue)
        move = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.partner.id,
            'subscription_id': subscription.id,
            'invoice_date': due - timedelta(days=5), 'invoice_date_due': due,
            'invoice_line_ids': [(0, 0, {'name': 'Renovación', 'quantity': 1, 'price_unit': 349.0})],
        })
        move.action_post()
        move.invoice_date_due = due
        return move

    def mailed_templates(self):
        """Return the xml ids of the templates the code asked to send, in order."""
        found = []
        for call in self.send_mail.call_args_list:
            data = self.env['ir.model.data'].search(
                [('model', '=', 'mail.template'), ('res_id', '=', call.args[0].id)], limit=1)
            found.append('%s.%s' % (data.module, data.name))
        return found
