# -*- coding: utf-8 -*-
"""HU-11B: only the payment's owner (session) or the holder of its signed token can use the QR routes."""

from unittest.mock import patch

from odoo.tests import HttpCase, tagged

from .provider_fixtures import GanaderoProviderMixin

UNIFORM_STATUS = {'state': 'error', 'message': 'not available'}
UNIFORM_SIMULATE = {'status': 'error', 'message': 'not available'}


@tagged('post_install', '-at_install', 'bank_sim')
class TestQrRouteAccess(GanaderoProviderMixin, HttpCase):
    """/display, /status and /simulate never reveal or change a payment to a stranger."""

    def setUp(self):
        """Create an owner with a pending payment, plus a second customer."""
        super().setUp()
        self.provider = self._configure_provider(state='test')
        self.owner = self._new_user('qr_owner')
        self.stranger = self._new_user('qr_stranger')
        self.tx = self._create_pending_tx(self.provider, 'ACC-001', qr_id='QRACC0000000001')
        self.tx.partner_id = self.owner.partner_id
        self.token = self.tx._qr_ganadero_access_token()

    def _new_user(self, login):
        return self.env['res.users'].create({
            'name': login, 'login': login, 'password': f'{login}-Pass-12345',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })

    def _login_as(self, user):
        self.authenticate(user.login, f'{user.login}-Pass-12345')
        for cookie in self.opener.cookies:
            cookie.secure = False  # the loopback test server is plain HTTP

    def _status(self, **params):
        return self.make_jsonrpc_request('/payment/qr_ganadero/status', params)

    def test_status_answers_are_identical_for_missing_unknown_and_unauthorized(self):
        self.assertEqual(self._status(), UNIFORM_STATUS)
        self.assertEqual(self._status(reference='NO-SUCH-REF'), UNIFORM_STATUS)
        self.assertEqual(self._status(reference=self.tx.reference), UNIFORM_STATUS)
        self.assertEqual(self._status(reference=self.tx.reference, access_token='forged'), UNIFORM_STATUS)

    def test_status_with_the_signed_token_returns_the_state(self):
        result = self._status(reference=self.tx.reference, access_token=self.token)
        self.assertEqual((result['state'], result['reference']), ('pending', 'ACC-001'))

    def test_a_token_of_another_payment_does_not_open_this_one(self):
        other = self._create_pending_tx(self.provider, 'ACC-002', qr_id='QRACC0000000002')
        result = self._status(reference=self.tx.reference, access_token=other._qr_ganadero_access_token())
        self.assertEqual(result, UNIFORM_STATUS)

    def test_status_for_the_logged_in_owner(self):
        self._login_as(self.owner)
        self.assertEqual(self._status(reference=self.tx.reference)['state'], 'pending')

    def test_status_for_a_different_logged_in_customer_is_rejected(self):
        self._login_as(self.stranger)
        self.assertEqual(self._status(reference=self.tx.reference), UNIFORM_STATUS)

    def test_display_redirects_strangers_and_serves_the_token_holder(self):
        base = f'/payment/qr_ganadero/display?reference={self.tx.reference}'
        self.assertEqual(self.url_open(base, allow_redirects=False).status_code, 303)
        self.assertEqual(self.url_open(base + '&access_token=forged', allow_redirects=False).status_code, 303)
        ok = self.url_open(base + f'&access_token={self.token}', allow_redirects=False)
        self.assertEqual(ok.status_code, 200)
        self.assertIn('qr_ganadero_access_token', ok.text)

    def test_simulate_needs_authorization_before_touching_the_payment(self):
        result = self.make_jsonrpc_request('/payment/qr_ganadero/simulate', {'reference': self.tx.reference})
        self.assertEqual(result, UNIFORM_SIMULATE)
        self.assertEqual(self.tx.state, 'pending')
        with patch.object(type(self.tx), '_post_process'):
            ok = self.make_jsonrpc_request(
                '/payment/qr_ganadero/simulate', {'reference': self.tx.reference, 'access_token': self.token},
            )
        self.assertEqual(ok['status'], 'ok')
        self.assertEqual(self.tx.state, 'done')
