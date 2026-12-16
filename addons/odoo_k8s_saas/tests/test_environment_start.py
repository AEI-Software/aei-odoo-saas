# -*- coding: utf-8 -*-
"""HU-12 E2: one entry point starts an environment, and a company gets one free trial."""

from contextlib import nullcontext
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'saas_provision')
class TestEnvironmentStart(TransactionCase):
    """`_saas_start_environment` provisions once and tells the customer exactly once."""

    def setUp(self):
        """Create a customer and a draft environment."""
        super().setUp()
        self.partner = self.env['res.partner'].create({
            'name': 'Ana Gómez', 'company_name': 'Acme SRL', 'email': 'ana@acme.com.bo',
        })
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-srl', 'partner_id': self.partner.id,
        })
        self.template = self.env.ref('odoo_k8s_saas.mail_template_instance_provisioned')

    def _start(self, instance=None):
        """Start the environment with the portal call and the mail server replaced."""
        provision = patch.object(
            type(self.instance), 'action_provision',
            autospec=True, side_effect=lambda rec: rec.write({'state': 'provisioning'}),
        )
        send = patch.object(type(self.template), 'send_mail', autospec=True)
        with provision as provision_mock, send as send_mock:
            (instance or self.instance)._saas_start_environment()
        return provision_mock, send_mock

    def test_starting_provisions_and_sends_the_preparing_email_once(self):
        provision, send = self._start()
        self.assertEqual(provision.call_count, 1)
        self.assertEqual(send.call_count, 1)
        self.assertTrue(self.instance.preparing_mail_sent)

    def test_starting_twice_does_nothing_the_second_time(self):
        self._start()
        provision, send = self._start()
        self.assertEqual((provision.call_count, send.call_count), (0, 0))

    def test_a_failed_environment_is_retried_without_a_second_email(self):
        self._start()
        self.instance.write({'state': 'error'})
        provision, send = self._start()
        self.assertEqual((provision.call_count, send.call_count), (1, 0))

    def test_a_failure_while_provisioning_never_raises(self):
        with patch.object(type(self.instance), 'action_provision', side_effect=RuntimeError('portal down')):
            self.instance._saas_start_environment()
        self.assertEqual(self.instance.state, 'draft')


@tagged('post_install', '-at_install', 'saas_provision')
class TestFreeTrialPerCompany(TransactionCase):
    """A company is identified by NIT, else by corporate e-mail domain, else by the partner."""

    def setUp(self):
        """Prepare the model shortcut."""
        super().setUp()
        self.Instance = self.env['saas.instance']

    def _partner(self, name, **vals):
        return self.env['res.partner'].create(dict(name=name, **vals))

    def _trial_for(self, partner, tenant):
        return self.Instance.create({
            'name': tenant, 'tenant_id': tenant, 'partner_id': partner.id,
            'is_trial': True, 'trial_company_key': self.Instance._saas_trial_key(partner),
        })

    def test_the_key_prefers_nit_then_corporate_domain_then_partner(self):
        with_nit = self._partner('A', vat=' 1023-456 ', email='a@gmail.com')
        corporate = self._partner('B', email='Bea@Acme.com.bo')
        free_mail = self._partner('C', email='c@gmail.com')
        self.assertEqual(self.Instance._saas_trial_key(with_nit), 'nit:1023456')
        self.assertEqual(self.Instance._saas_trial_key(corporate), 'mail:acme.com.bo')
        self.assertEqual(self.Instance._saas_trial_key(free_mail), f'partner:{free_mail.commercial_partner_id.id}')

    def test_a_second_trial_of_the_same_company_is_detected(self):
        first = self._partner('Ana', vat='1023456', email='ana@acme.com.bo')
        colleague = self._partner('Beto', vat='1023-456', email='beto@otro.com')
        self._trial_for(first, 'acme-uno')
        self.assertTrue(self.Instance._saas_trial_used(colleague))

    def test_a_deleted_trial_still_counts(self):
        first = self._partner('Ana', email='ana@acme.com.bo')
        self._trial_for(first, 'acme-uno').write({'state': 'deleted'})
        self.assertTrue(self.Instance._saas_trial_used(self._partner('Beto', email='beto@acme.com.bo')))

    def test_another_company_may_still_start_a_trial(self):
        self._trial_for(self._partner('Ana', vat='1023456'), 'acme-uno')
        self.assertFalse(self.Instance._saas_trial_used(self._partner('Zoe', vat='999')))

    def test_paid_environments_do_not_use_up_the_trial(self):
        partner = self._partner('Ana', vat='1023456')
        self.Instance.create({'name': 'p', 'tenant_id': 'acme-pago', 'partner_id': partner.id})
        self.assertFalse(self.Instance._saas_trial_used(partner))


@tagged('post_install', '-at_install', 'saas_provision')
class TestStartAfterCommit(TransactionCase):
    """HU-12 E3: the portal call and the e-mail wait for the commit of the invoice."""

    def setUp(self):
        """Create a draft environment."""
        super().setUp()
        partner = self.env['res.partner'].create({'name': 'Ana', 'company_name': 'Acme SRL'})
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-srl', 'partner_id': partner.id,
        })
        self.model = type(self.instance)

    def test_a_deferred_start_does_nothing_until_the_commit(self):
        scheduled = []
        with patch.object(self.model, 'action_provision') as provision, \
                patch.object(self.model, '_saas_schedule_after_commit', lambda rec, ids: scheduled.append(ids)):
            self.instance.with_context(saas_defer_start=True)._saas_start_environment()
        provision.assert_not_called()
        self.assertEqual(scheduled, [self.instance.ids])
        self.assertEqual(self.instance.state, 'draft')

    def test_the_commit_callback_provisions_in_its_own_transaction(self):
        callback = self.instance._saas_after_commit_callback(self.instance.ids)
        provision = patch.object(
            self.model, 'action_provision', autospec=True,
            side_effect=lambda rec: rec.write({'state': 'provisioning'}),
        )
        send = patch.object(type(self.env.ref('odoo_k8s_saas.mail_template_instance_provisioned')), 'send_mail')
        # A real commit would let the new cursor see the record; here the test cursor stands in for it.
        new_cursor = patch.object(type(self.env.registry), 'cursor', lambda registry: nullcontext(self.env.cr))
        with provision as provision_mock, send as send_mock, new_cursor:
            callback()
        self.assertEqual((provision_mock.call_count, send_mock.call_count), (1, 1))
        self.assertEqual(self.instance.state, 'provisioning')
