# -*- coding: utf-8 -*-
"""HU-13: the admin password is delivered by a one-use link, never written in the e-mail."""

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import TransactionCase, tagged

PASSWORD = 'Sup3rSecretPw'


@tagged('post_install', '-at_install', 'saas_provision')
class TestCredentialsLink(TransactionCase):
    """The link shows the password to the owner, once, within seven days."""

    def setUp(self):
        """Create an owner, a stranger and a ready environment with a known password."""
        super().setUp()
        self.owner = self.env['res.partner'].create({'name': 'Ana', 'email': 'ana@acme.com.bo'})
        self.stranger = self.env['res.partner'].create({'name': 'Eve', 'email': 'eve@evil.com'})
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-link', 'partner_id': self.owner.id,
            'state': 'ready', 'admin_password': PASSWORD,
        })

    def _token(self):
        return self.instance._saas_issue_credentials_url().rsplit('/', 1)[1]

    def test_the_url_is_complete_and_the_token_is_not_stored(self):
        url = self.instance._saas_issue_credentials_url()
        self.assertTrue(url.startswith('http') and '/my/environment/credentials/' in url)
        self.assertNotIn(url.rsplit('/', 1)[1], self.instance.sudo().credentials_token_hash)

    def test_the_owner_gets_the_password_once(self):
        token = self._token()
        self.assertEqual(self.env['saas.instance']._saas_consume_credentials(token, self.owner), PASSWORD)
        self.assertIsNone(self.env['saas.instance']._saas_consume_credentials(token, self.owner))

    def test_a_stranger_never_gets_it_and_does_not_burn_the_link(self):
        token = self._token()
        self.assertIsNone(self.env['saas.instance']._saas_consume_credentials(token, self.stranger))
        self.assertEqual(self.env['saas.instance']._saas_consume_credentials(token, self.owner), PASSWORD)

    def test_an_expired_link_gives_nothing(self):
        token = self._token()
        self.instance.sudo().credentials_token_expires = fields.Datetime.now() - timedelta(minutes=1)
        self.assertIsNone(self.env['saas.instance']._saas_consume_credentials(token, self.owner))

    def test_a_wrong_token_gives_nothing(self):
        self._token()
        self.assertIsNone(self.env['saas.instance']._saas_consume_credentials('nope', self.owner))

    def test_a_new_link_replaces_the_old_one(self):
        old = self._token()
        new = self._token()
        self.assertIsNone(self.env['saas.instance']._saas_consume_credentials(old, self.owner))
        self.assertEqual(self.env['saas.instance']._saas_consume_credentials(new, self.owner), PASSWORD)

    def test_the_demo_password_is_shown_once(self):
        self.assertEqual(self.instance._saas_demo_password_once(), PASSWORD)
        self.assertEqual(self.instance._saas_demo_password_once(), '')


@tagged('post_install', '-at_install', 'saas_provision')
class TestCredentialsEmail(TransactionCase):
    """The e-mail carries the link, not the password."""

    def setUp(self):
        """Create a ready environment with a known password."""
        super().setUp()
        partner = self.env['res.partner'].create({'name': 'Ana', 'email': 'ana@acme.com.bo'})
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-mail', 'partner_id': partner.id,
            'state': 'ready', 'admin_password': PASSWORD, 'url': 'https://acme-mail.aeisoftware.com',
        })
        self.template = self.env.ref('odoo_k8s_saas.email_template_saas_credentials')

    def test_the_body_has_the_link_and_not_the_password(self):
        link = 'https://www.aeisoftware.com/my/environment/credentials/abc123'
        body = str(self.template.with_context(credentials_url=link)._render_field(
            'body_html', [self.instance.id])[self.instance.id])
        self.assertIn(link, body)
        self.assertNotIn(PASSWORD, body)

    def test_sending_issues_a_link_first(self):
        sent = {}

        def fake_send(template, res_id, **kwargs):
            sent['url'] = template.env.context.get('credentials_url')

        with patch.object(type(self.template), 'send_mail', autospec=True, side_effect=fake_send):
            self.instance.action_send_credentials_email()
        self.assertIn('/my/environment/credentials/', sent['url'])
        self.assertTrue(self.instance.sudo().credentials_token_hash)
