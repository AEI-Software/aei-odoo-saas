# -*- coding: utf-8 -*-
"""HU-16: secret fields and portal actions on saas.instance require base.group_system."""

from unittest.mock import MagicMock, patch

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

REQUESTS_PATH = 'odoo.addons.odoo_k8s_saas.models.saas_instance.requests'
SECRET_FIELDS = ('admin_password', 'odoo_conf', 'pod_logs', 'support_password')
PROTECTED_ACTIONS = (
    'action_check_availability',
    'action_provision',
    'action_upgrade',
    'action_check_status',
    'action_delete',
    'action_stop',
    'action_resume',
    'action_fetch_config',
    'action_save_config',
    'action_fetch_logs',
    'action_patch_addons',
    'action_send_credentials_email',
)


def _mock_response(payload=None, status_code=200):
    """Build a minimal fake requests.Response object."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload or {}
    resp.raise_for_status.return_value = None
    return resp


@tagged('post_install', '-at_install', 'saas_security')
class TestSaasInstanceSecurity(TransactionCase):
    """Verify field-level ACLs, action guards, and chatter hygiene on saas.instance."""

    def setUp(self):
        """Create an internal non-admin user, a system admin, and a sample instance."""
        super().setUp()
        self.internal_user = new_test_user(
            self.env, login='saas_internal_hu16', groups='base.group_user',
        )
        self.admin_user = new_test_user(
            self.env, login='saas_admin_hu16', groups='base.group_user,base.group_system',
        )
        self.partner = self.env['res.partner'].create({
            'name': 'HU16 Customer',
            'email': 'hu16@example.test',
        })
        self.instance = self.env['saas.instance'].create({
            'name': 'HU16 Tenant',
            'tenant_id': 'hu16-sec',
            'partner_id': self.partner.id,
            'state': 'draft',
            'admin_password': 'AdminSecretValue1',
            'odoo_conf': '[options]\nadmin_passwd = secret\n',
            'pod_logs': 'sample pod log line',
            'support_password': 'SupportSecretValue1',
        })

    def test_internal_user_cannot_read_secret_fields(self):
        """A base.group_user cannot read any of the four sensitive fields via ORM."""
        inst = self.instance.with_user(self.internal_user)
        for field_name in SECRET_FIELDS:
            with self.assertRaises(AccessError, msg=f'{field_name} must be restricted'):
                inst.read([field_name])

    def test_internal_user_cannot_invoke_portal_or_credentials_actions(self):
        """A base.group_user is rejected before any HTTP request is issued."""
        inst = self.instance.with_user(self.internal_user)
        with patch(REQUESTS_PATH) as mock_requests:
            for action_name in PROTECTED_ACTIONS:
                with self.assertRaises(AccessError, msg=f'{action_name} must require admin'):
                    getattr(inst, action_name)()
            self.assertFalse(mock_requests.get.called)
            self.assertFalse(mock_requests.post.called)
            self.assertFalse(mock_requests.put.called)
            self.assertFalse(mock_requests.patch.called)
            self.assertFalse(mock_requests.delete.called)

    def test_provision_stores_support_password_outside_chatter(self):
        """action_provision stores support_password on the field and never logs it in chatter."""
        support_pw = 'GeneratedSupportPw99'
        inst = self.instance.with_user(self.admin_user)
        with patch(REQUESTS_PATH) as mock_requests:
            mock_requests.get.return_value = _mock_response({'available': True})
            mock_requests.post.return_value = _mock_response({
                'url': 'https://hu16-sec.aeisoftware.com',
                'namespace': 'odoo-hu16-sec',
                'app_admin_password': 'GeneratedAdminPw99',
                'support_login': 'soporte@aeisoftware.com',
                'support_password': support_pw,
            })
            inst.action_provision()

        self.assertEqual(inst.support_password, support_pw)
        self.assertEqual(inst.admin_password, 'GeneratedAdminPw99')
        messages = self.env['mail.message'].sudo().search([
            ('model', '=', 'saas.instance'),
            ('res_id', '=', inst.id),
        ])
        for msg in messages:
            self.assertNotIn(support_pw, msg.body or '')

    def test_system_admin_can_read_secrets_and_run_actions(self):
        """A base.group_system user retains full access to secrets and actions."""
        inst = self.instance.with_user(self.admin_user)
        values = inst.read(list(SECRET_FIELDS))[0]
        self.assertEqual(values['admin_password'], 'AdminSecretValue1')
        self.assertEqual(values['support_password'], 'SupportSecretValue1')
        self.assertIn('admin_passwd', values['odoo_conf'])
        self.assertEqual(values['pod_logs'], 'sample pod log line')

        with patch(REQUESTS_PATH) as mock_requests:
            mock_requests.get.return_value = _mock_response({'available': True})
            result = inst.action_check_availability()
            self.assertEqual(result['tag'], 'display_notification')
            self.assertTrue(mock_requests.get.called)

            mock_requests.post.return_value = _mock_response({'ok': True})
            inst.write({'state': 'ready'})
            inst.action_stop()
            self.assertEqual(inst.state, 'suspended')
            inst.action_resume()
            self.assertEqual(inst.state, 'ready')

            template = self.env.ref('odoo_k8s_saas.email_template_saas_credentials')
            with patch.object(type(template), 'send_mail', autospec=True) as mock_send:
                inst.action_send_credentials_email()
                self.assertTrue(mock_send.called)
