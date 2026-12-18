# -*- coding: utf-8 -*-
"""HU-13: customer e-mails use only the AEI Software look, with full links and no third-party names."""

import re

from odoo.tests import TransactionCase, tagged

CUSTOMER_EMAILS = (
    'odoo_k8s_saas.email_template_saas_credentials',
    'odoo_k8s_saas.mail_template_instance_provisioned',
    'odoo_k8s_saas_subscription.email_template_dunning_level1',
    'odoo_k8s_saas_subscription.email_template_dunning_level2',
    'odoo_k8s_saas_subscription.email_template_dunning_level3',
    'odoo_k8s_saas_subscription.email_template_renewal_invoice',
    'sale.mail_template_sale_confirmation',
    'account.email_template_edi_invoice',
)
THIRD_PARTY = ('odoo', 'mercantil', 'brevo')


@tagged('post_install', '-at_install', 'saas_provision')
class TestEmailBranding(TransactionCase):
    """Every e-mail the customer receives looks like AEI Software."""

    def _bodies(self):
        for xml_id in CUSTOMER_EMAILS:
            template = self.env.ref(xml_id, raise_if_not_found=False)
            self.assertTrue(template, xml_id)
            yield xml_id, str(template.body_html or '')

    def test_none_uses_the_purple_of_the_platform_vendor(self):
        for xml_id, body in self._bodies():
            with self.subTest(template=xml_id):
                self.assertNotIn('875a7b', body.lower())

    def test_links_are_complete(self):
        for xml_id, body in self._bodies():
            with self.subTest(template=xml_id):
                self.assertIsNone(re.search(r'href="/(?!/)', body))

    def test_no_third_party_name_is_visible(self):
        for xml_id, body in self._bodies():
            with self.subTest(template=xml_id):
                visible = re.sub(r'<[^>]*>', ' ', body).lower()
                for name in THIRD_PARTY:
                    self.assertNotIn(name, visible)
