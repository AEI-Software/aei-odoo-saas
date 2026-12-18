# -*- coding: utf-8 -*-
"""HU-12 E3: the environment status is always the real one, in the words the customer reads."""

from unittest.mock import MagicMock, patch

from odoo.addons.odoo_k8s_saas.models.provisioning.environment_status import next_state
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'saas_provision')
class TestNextState(TransactionCase):
    """`next_state` decides how the Odoo record follows what the portal reports."""

    def test_follows_the_portal(self):
        cases = [
            ('provisioning', 'ready', 'ready'),
            ('error', 'ready', 'ready'),
            ('provisioning', 'stopped', 'suspended'),
            ('ready', 'stopped', 'suspended'),
            ('ready', 'provisioning', 'error'),
            ('ready', 'not_ready', 'error'),
            ('ready', 'error', 'error'),
            ('provisioning', 'error', 'error'),
        ]
        for current, reported, expected in cases:
            with self.subTest(current=current, reported=reported):
                self.assertEqual(next_state(current, reported), expected)

    def test_leaves_alone_what_the_portal_cannot_change(self):
        cases = [
            ('ready', 'ready'), ('provisioning', 'provisioning'), ('suspended', 'ready'),
            ('draft', 'ready'), ('pending_delete', 'stopped'), ('deleted', 'error'),
        ]
        for current, reported in cases:
            with self.subTest(current=current, reported=reported):
                self.assertIsNone(next_state(current, reported))


@tagged('post_install', '-at_install', 'saas_provision')
class TestReconcile(TransactionCase):
    """The reconciliation cron applies `next_state` and never says «en preparación» for a missing environment."""

    def setUp(self):
        """Create one customer and a helper that builds an environment in a given state."""
        super().setUp()
        self.partner = self.env['res.partner'].create({'name': 'Ana', 'email': 'ana@acme.com.bo'})

    def _instance(self, tenant_id, state):
        """Return an environment in the given state."""
        return self.env['saas.instance'].create({
            'name': tenant_id, 'tenant_id': tenant_id, 'partner_id': self.partner.id, 'state': state,
        })

    def _reconcile(self, reported):
        """Run the cron against a portal that lists ``reported`` as ``{tenant_id: status}``."""
        response = MagicMock()
        response.json.return_value = [{'tenant_id': t, 'status': s} for t, s in reported.items()]
        with patch('odoo.addons.odoo_k8s_saas.models.saas_instance.requests.get', return_value=response), \
                patch.object(type(self.env['saas.instance']), 'action_send_credentials_email') as mail:
            self.env['saas.instance']._cron_reconcile_all()
        return mail

    def test_a_stopped_environment_is_shown_as_stopped(self):
        stopped = self._instance('stopped-co', 'ready')
        self._reconcile({'stopped-co': 'stopped'})
        self.assertEqual(stopped.state, 'suspended')

    def test_a_recovered_environment_leaves_the_error_state(self):
        broken = self._instance('broken-co', 'error')
        broken.error_msg = 'old failure'
        self._reconcile({'broken-co': 'ready'})
        self.assertEqual((broken.state, broken.error_msg), ('ready', False))

    def test_a_crashing_environment_is_shown_with_errors(self):
        crashing = self._instance('crash-co', 'ready')
        self._reconcile({'crash-co': 'error'})
        self.assertEqual(crashing.state, 'error')

    def test_credentials_are_mailed_only_when_it_becomes_ready_from_provisioning(self):
        booting = self._instance('boot-co', 'provisioning')
        recovered = self._instance('recovered-co', 'error')
        mail = self._reconcile({'boot-co': 'ready', 'recovered-co': 'ready'})
        self.assertEqual((booting.state, recovered.state), ('ready', 'ready'))
        self.assertEqual(mail.call_count, 1)

    def test_an_environment_that_no_longer_exists_is_never_left_in_preparation(self):
        vanished = self._instance('gone-co', 'provisioning')
        self._reconcile({'other-co': 'ready'})
        self.assertEqual(vanished.state, 'error')

    def test_the_states_have_the_words_of_the_customer(self):
        labels = dict(self.env['saas.instance']._fields['state']._description_selection(self.env))
        self.assertEqual(
            (labels['provisioning'], labels['ready'], labels['suspended'], labels['error']),
            ('En preparación', 'Listo', 'Detenido', 'Con errores'),
        )
