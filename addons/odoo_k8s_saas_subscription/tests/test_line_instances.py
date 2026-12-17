# -*- coding: utf-8 -*-
"""HU-12 E2: an order line has at most one live environment."""

from psycopg2 import IntegrityError

from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install', 'saas_provision')
class TestLineInstances(TransactionCase):
    """Environments are matched to order lines, so a two-line order gets two environments."""

    def setUp(self):
        """Create an order with two lines and a customer."""
        super().setUp()
        self.partner = self.env['res.partner'].create({'name': 'Ana', 'company_name': 'Acme SRL'})
        product = self.env['product.product'].create({'name': 'Plan', 'type': 'service'})
        self.order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {'product_id': product.id, 'product_uom_qty': 1}) for _ in range(2)],
        })
        self.line_a, self.line_b = self.order.order_line
        self.Instance = self.env['saas.instance']

    def _create(self, tenant, line=None, **extra):
        vals = {'name': tenant, 'tenant_id': tenant, 'partner_id': self.partner.id,
                'sale_order_id': self.order.id, 'sale_order_line_id': line.id if line else False}
        return self.Instance.create(dict(vals, **extra))

    def test_each_line_finds_only_its_own_environment(self):
        env_a = self._create('acme-a', self.line_a)
        self.assertEqual(self.Instance._saas_find_for_line(self.order, self.line_a), env_a)
        self.assertFalse(self.Instance._saas_find_for_line(self.order, self.line_b))

    def test_an_environment_created_before_lines_were_tracked_still_matches(self):
        legacy = self._create('acme-legacy')
        self.assertEqual(self.Instance._saas_find_for_line(self.order, self.line_a), legacy)

    def test_deleted_environments_are_ignored(self):
        self._create('acme-a', self.line_a, state='deleted')
        self.assertFalse(self.Instance._saas_find_for_line(self.order, self.line_a))

    def test_new_environments_remember_their_line(self):
        self.assertEqual(self.Instance._saas_line_vals(self.line_a), {'sale_order_line_id': self.line_a.id})

    def test_the_database_refuses_two_live_environments_for_one_line(self):
        self._create('acme-a', self.line_a)
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.cr.savepoint():
            self._create('acme-b', self.line_a)

    def test_a_line_can_be_provisioned_again_after_its_environment_was_deleted(self):
        self._create('acme-a', self.line_a, state='deleted')
        self.assertTrue(self._create('acme-b', self.line_a))
