# -*- coding: utf-8 -*-
"""HU-16: portal customers can only read their own subscriptions, lines, and never foreign instances."""

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install', 'saas_security')
class TestPortalIsolation(TransactionCase):
    """Verify multi-tenant portal isolation across subscription, line, and instance records."""

    def setUp(self):
        """Create two isolated portal customers with subscriptions, lines, and instances."""
        super().setUp()
        self.user_a = new_test_user(self.env, login='portal_a_hu16', groups='base.group_portal')
        self.user_b = new_test_user(self.env, login='portal_b_hu16', groups='base.group_portal')
        self.product = self.env['product.product'].create({'name': 'HU16 Plan', 'type': 'service'})
        template = self.env['sale.subscription.template'].search([], limit=1)
        pricelist = self.env['product.pricelist'].search([], limit=1)
        self.sub_a = self.env['sale.subscription'].create({
            'partner_id': self.user_a.partner_id.id,
            'template_id': template.id if template else False,
            'pricelist_id': pricelist.id,
        })
        self.sub_b = self.env['sale.subscription'].create({
            'partner_id': self.user_b.partner_id.id,
            'template_id': template.id if template else False,
            'pricelist_id': pricelist.id,
        })
        self.line_a = self.env['sale.subscription.line'].create({
            'sale_subscription_id': self.sub_a.id,
            'product_id': self.product.id,
            'name': 'Customer A Plan',
            'product_uom_qty': 1.0,
            'price_unit': 100.0,
        })
        self.line_b = self.env['sale.subscription.line'].create({
            'sale_subscription_id': self.sub_b.id,
            'product_id': self.product.id,
            'name': 'Customer B Plan',
            'product_uom_qty': 1.0,
            'price_unit': 200.0,
        })
        self.inst_b = self.env['saas.instance'].create({
            'name': 'Tenant B',
            'tenant_id': 'hu16-tenant-b',
            'partner_id': self.user_b.partner_id.id,
            'subscription_id': self.sub_b.id,
        })

    def test_customer_a_can_read_own_subscription_and_line(self):
        """Customer A sees their own subscription and subscription line."""
        subs = self.env['sale.subscription'].with_user(self.user_a).search([
            ('id', '=', self.sub_a.id),
        ])
        lines = self.env['sale.subscription.line'].with_user(self.user_a).search([
            ('id', '=', self.line_a.id),
        ])
        self.assertEqual(subs, self.sub_a)
        self.assertEqual(lines, self.line_a)

    def test_customer_a_cannot_read_customer_b_subscription_or_line(self):
        """Customer A cannot search or read Customer B's subscription or line."""
        sub_model_a = self.env['sale.subscription'].with_user(self.user_a)
        line_model_a = self.env['sale.subscription.line'].with_user(self.user_a)
        self.assertFalse(sub_model_a.search([('id', '=', self.sub_b.id)]))
        self.assertFalse(line_model_a.search([('id', '=', self.line_b.id)]))
        with self.assertRaises(AccessError):
            self.sub_b.with_user(self.user_a).read(['partner_id'])
        with self.assertRaises(AccessError):
            self.line_b.with_user(self.user_a).read(['name'])

    def test_customer_a_cannot_read_customer_b_instance(self):
        """Portal users have no access to read saas.instance records directly."""
        with self.assertRaises(AccessError):
            self.inst_b.with_user(self.user_a).read(['tenant_id'])
