# -*- coding: utf-8 -*-
"""HU-13: the one-use link page shows the password to its owner once and to nobody else."""

from lxml import html

from odoo.tests import HttpCase, new_test_user, tagged

PASSWORD = 'Sup3rSecretPw'


@tagged('post_install', '-at_install')
class TestCredentialsPage(HttpCase):
    """Opening the link asks; confirming it shows the password; nothing else can."""

    def setUp(self):
        """Create the owner, a stranger and a ready environment with a one-use link."""
        super().setUp()
        self.owner = new_test_user(self.env, login='env_owner', password='env-owner-pw', groups='base.group_portal')
        self.stranger = new_test_user(self.env, login='env_eve', password='env-eve-pw', groups='base.group_portal')
        self.instance = self.env['saas.instance'].create({
            'name': 'Acme', 'tenant_id': 'acme-page', 'partner_id': self.owner.partner_id.id,
            'state': 'ready', 'url': 'https://acme-page.aeisoftware.com', 'admin_password': PASSWORD,
        })
        self.path = '/my/environment/credentials/' + self.instance._saas_issue_credentials_url().rsplit('/', 1)[1]

    def _open(self, path, data=None):
        """Open a page on loopback HTTP, where the hardened Secure cookies must be relaxed."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(path, data=data)
        for cookie in self.opener.cookies:
            cookie.secure = False
        return response

    def _reveal(self):
        """Open the link, confirm it and return the page that comes back."""
        page = self._open(self.path)
        csrf = html.fromstring(page.content).xpath('//input[@name="csrf_token"]/@value')
        return self._open(self.path, data={'csrf_token': csrf[0] if csrf else 'missing'})

    def test_opening_the_link_does_not_show_or_burn_the_password(self):
        self.authenticate('env_owner', 'env-owner-pw')
        first = self._open(self.path)
        self.assertEqual(first.status_code, 200)
        self.assertNotIn(PASSWORD, first.text)
        self.assertIn('Mostrar mi contraseña', first.text)
        self.assertIn('Mostrar mi contraseña', self._open(self.path).text)

    def test_confirming_shows_the_password_once(self):
        self.authenticate('env_owner', 'env-owner-pw')
        shown = self._reveal()
        self.assertIn(PASSWORD, shown.text)
        self.assertEqual(shown.headers.get('Cache-Control'), 'no-store')
        again = self._open(self.path)
        self.assertNotIn(PASSWORD, again.text)
        self.assertIn('ya no está disponible', again.text)

    def test_confirming_without_the_csrf_token_is_refused(self):
        self.authenticate('env_owner', 'env-owner-pw')
        refused = self._open(self.path, data={'csrf_token': 'forged'})
        self.assertNotIn(PASSWORD, refused.text)

    def test_a_stranger_sees_the_same_refusal_and_never_the_password(self):
        self.authenticate('env_eve', 'env-eve-pw')
        shown = self._open(self.path)
        self.assertNotIn(PASSWORD, shown.text)
        self.assertNotIn('Mostrar mi contraseña', shown.text)
        self.assertIn('ya no está disponible', shown.text)

    def test_without_a_session_the_link_asks_to_log_in(self):
        response = self._open(self.path)
        self.assertNotIn(PASSWORD, response.text)
        self.assertIn('/web/login', response.url)
