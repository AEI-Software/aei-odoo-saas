# -*- coding: utf-8 -*-
"""HU-12: the plan is called «Advanced» for the customer in e-mails, the portal and the contract."""

from odoo.tests import TransactionCase, tagged

CUSTOMER_TEMPLATES = (
    'odoo_k8s_saas.mail_template_instance_provisioned',
    'odoo_k8s_saas.email_template_saas_credentials',
    'odoo_k8s_saas_subscription.email_template_dunning_level1',
    'odoo_k8s_saas_subscription.email_template_dunning_level2',
    'odoo_k8s_saas_subscription.email_template_dunning_level3',
)


@tagged('post_install', '-at_install', 'saas_provision')
class TestPlanLabel(TransactionCase):
    """The technical key `enterprise` never reaches the customer."""

    def setUp(self):
        """Create an Advanced environment (technical key ``enterprise``)."""
        super().setUp()
        partner = self.env['res.partner'].create({'name': 'Ana', 'email': 'ana@acme.com.bo'})
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-adv', 'partner_id': partner.id, 'plan': 'enterprise',
        })

    def test_the_label_is_advanced(self):
        self.assertEqual(self.instance.plan_label, 'Advanced')

    def test_customer_emails_say_advanced(self):
        for xml_id in CUSTOMER_TEMPLATES:
            with self.subTest(template=xml_id):
                template = self.env.ref(xml_id)
                body = template._render_field('body_html', [self.instance.id])[self.instance.id]
                self.assertNotIn('Enterprise', body)

    def test_the_customer_portal_does_not_print_the_technical_key(self):
        arch = self.env.ref('odoo_k8s_saas_subscription.portal_subscription_page').arch_db
        self.assertIn('plan_label', arch)
        self.assertNotIn("inst.plan or 'starter'", arch)


@tagged('post_install', '-at_install', 'saas_provision')
class TestContractName(TransactionCase):
    """The contract the customer signs and the plan name in Odoo use the same name."""

    def test_no_contract_template_says_enterprise(self):
        templates = self.env['sale.subscription.template'].search([('is_saas_plan', '=', True)])
        self.assertTrue(templates)
        for template in templates:
            with self.subTest(template=template.name):
                self.assertNotIn('enterprise', (template.name or '').lower())
                self.assertNotIn('plan enterprise', (template.description or '').lower())
