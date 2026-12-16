# -*- coding: utf-8 -*-
"""HU-12 E1: pure rules that turn a company name into a safe subdomain."""

from odoo.tests import BaseCase, tagged

from odoo.addons.odoo_k8s_saas.tools import tenant_names


@tagged('post_install', '-at_install', 'saas_naming')
class TestTenantNames(BaseCase):
    """Slug, length, reserved-name and collision rules, with no database."""

    def test_accents_and_symbols_are_cleaned(self):
        self.assertEqual(tenant_names.slugify('Constructora Ándina S.R.L.'), 'constructora-andina-s-r-l')
        self.assertEqual(tenant_names.slugify('  Ñandú & Hijos!! '), 'nandu-hijos')

    def test_a_name_without_usable_letters_gets_a_neutral_base(self):
        self.assertEqual(tenant_names.slugify('???'), '')
        self.assertEqual(tenant_names.build_tenant_id('???', lambda _t: False), 'cliente')

    def test_company_name_becomes_the_subdomain(self):
        self.assertEqual(
            tenant_names.build_tenant_id('Constructora Andina', lambda _t: False), 'constructora-andina',
        )

    def test_length_never_exceeds_the_limit_even_with_a_suffix(self):
        taken = {tenant_names.build_tenant_id('x' * 80, lambda _t: False)}
        result = tenant_names.build_tenant_id('x' * 80, lambda t: t in taken, suffix_hint='sub00012')
        self.assertLessEqual(len(result), tenant_names.MAX_TENANT_LENGTH)
        self.assertTrue(result.endswith('-sub00012'))
        self.assertNotIn('--', result)

    def test_reserved_names_are_detected(self):
        for name in ('admin', 'stg', 'portal', 'www', 'kube-system', 'kube-anything', 'ADMIN'):
            self.assertTrue(tenant_names.is_reserved(name), name)
        self.assertFalse(tenant_names.is_reserved('constructora-andina'))
        self.assertFalse(tenant_names.is_reserved('administradora-sur'))

    def test_a_company_called_admin_never_gets_a_reserved_subdomain(self):
        self.assertEqual(tenant_names.build_tenant_id('Admin', lambda _t: False), 'admin-2')
        self.assertEqual(tenant_names.build_tenant_id('STG', lambda _t: False, suffix_hint='sub1'), 'stg-sub1')

    def test_collisions_use_the_hint_first_then_a_counter(self):
        taken = {'acme'}
        self.assertEqual(tenant_names.build_tenant_id('Acme', taken.__contains__), 'acme-2')
        self.assertEqual(tenant_names.build_tenant_id('Acme', taken.__contains__, suffix_hint='sub7'), 'acme-sub7')
        taken |= {'acme-sub7'}
        self.assertEqual(tenant_names.build_tenant_id('Acme', taken.__contains__, suffix_hint='sub7'), 'acme-2')
