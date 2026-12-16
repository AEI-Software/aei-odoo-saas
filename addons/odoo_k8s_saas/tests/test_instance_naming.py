# -*- coding: utf-8 -*-
"""HU-12 E1: instances are named after the customer's company and reserved names are refused."""

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'saas_naming')
class TestInstanceNaming(TransactionCase):
    """Odoo side of the naming rules: company name source, reserved names, plan label."""

    def setUp(self):
        """Create a customer whose personal name differs from the company name."""
        super().setUp()
        self.Instance = self.env['saas.instance']
        self.partner = self.env['res.partner'].create({
            'name': 'Juan Pérez', 'company_name': 'Constructora Andina',
        })

    def _create_instance(self, tenant_id):
        return self.Instance.create({
            'name': tenant_id, 'tenant_id': tenant_id, 'partner_id': self.partner.id,
        })

    def test_company_name_is_used_instead_of_the_person_name(self):
        name = self.Instance._saas_company_name(self.partner)
        self.assertEqual(name, 'Constructora Andina')
        self.assertEqual(self.Instance._saas_build_tenant_id(name), 'constructora-andina')

    def test_the_name_typed_at_checkout_wins(self):
        self.assertIn('saas_instance_name', self.env['sale.order.line']._fields)
        line = self.env['sale.order.line'].new({'saas_instance_name': 'Mi Tienda Ñ'})
        self.assertEqual(self.Instance._saas_company_name(self.partner, line), 'Mi Tienda Ñ')

    def test_without_company_the_contact_name_is_the_fallback(self):
        person = self.env['res.partner'].create({'name': 'María López'})
        self.assertEqual(self.Instance._saas_company_name(person), 'María López')

    def test_an_existing_instance_forces_a_distinct_subdomain(self):
        self._create_instance('constructora-andina')
        self.assertEqual(self.Instance._saas_build_tenant_id('Constructora Andina'), 'constructora-andina-2')
        self.assertEqual(
            self.Instance._saas_build_tenant_id('Constructora Andina', 'sub00012'),
            'constructora-andina-sub00012',
        )

    def test_reserved_names_are_refused_by_the_model(self):
        for reserved in ('admin', 'stg', 'portal', 'kube-system'):
            with self.subTest(reserved), self.assertRaises(ValidationError):
                self._create_instance(reserved)

    def test_billing_generators_use_the_company_name(self):
        move_name = self.env['account.move']._generate_tenant_id(self.partner)
        self.assertTrue(move_name.startswith('constructora-andina'), move_name)

    def test_the_top_plan_is_shown_as_advanced(self):
        self.assertEqual(dict(self.Instance._fields['plan'].selection)['enterprise'], 'Advanced')
