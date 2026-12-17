# -*- coding: utf-8 -*-
"""HU-10: HTTP behaviour of /login and /payments (auth attacks, rate limit, test mode, failure logs)."""

import json
from unittest.mock import patch

from odoo.addons.payment_qr_ganadero.controllers import bank_rate_limit
from odoo.tests import HttpCase, TransactionCase, tagged

from .provider_fixtures import FAKE_CREDENTIALS, GanaderoProviderMixin, forge_jwt

LOGGER = 'odoo.addons.payment_qr_ganadero'
LOGIN = '/payment/qr_ganadero/login'
PAYMENTS = '/payment/qr_ganadero/payments'
BANK_LOGIN = {
    'userName': FAKE_CREDENTIALS['qr_ganadero_bank_user'],
    'password': FAKE_CREDENTIALS['qr_ganadero_bank_password'],
}


@tagged('post_install', '-at_install')
class TestSlidingWindowLimiter(TransactionCase):
    """The attempt counter used by the public bank endpoints."""

    def test_blocks_after_the_limit_and_recovers_when_the_window_passes(self):
        limiter = bank_rate_limit.SlidingWindowLimiter(limit=2, window_s=10)
        self.assertTrue(limiter.allow('1.1.1.1', now=0))
        self.assertTrue(limiter.allow('1.1.1.1', now=1))
        self.assertFalse(limiter.allow('1.1.1.1', now=2))
        self.assertTrue(limiter.allow('1.1.1.1', now=11))

    def test_each_address_has_its_own_counter(self):
        limiter = bank_rate_limit.SlidingWindowLimiter(limit=1, window_s=10)
        self.assertTrue(limiter.allow('1.1.1.1', now=0))
        self.assertTrue(limiter.allow('2.2.2.2', now=0))
        self.assertFalse(limiter.allow('1.1.1.1', now=1))


@tagged('post_install', '-at_install')
class TestGanaderoInboundHttp(GanaderoProviderMixin, HttpCase):
    """Real HTTP calls as Banco Ganadero (or an attacker) would make them."""

    def setUp(self):
        """Configure an enabled provider and start every test with empty attempt counters."""
        super().setUp()
        self.provider = self._configure_provider()
        self._reset_limiters()
        self.addCleanup(self._reset_limiters)

    @staticmethod
    def _reset_limiters():
        """Forget all counted attempts."""
        for limiter in bank_rate_limit.LIMITERS.values():
            limiter.reset()

    def _post(self, path, body=None, authorization=None, raw=None):
        """POST JSON to a bank endpoint; `raw` sends the given text unchanged."""
        headers = {'Content-Type': 'application/json'}
        if authorization:
            headers['Authorization'] = authorization
        return self.url_open(path, data=json.dumps(body) if raw is None else raw, headers=headers)

    def _token(self):
        """Log in as the bank and return the issued JWT."""
        return self._post(LOGIN, BANK_LOGIN).json()['token']

    def _claims(self, **overrides):
        """Valid claims for a forged token."""
        import time
        now = int(time.time())
        return dict({'sub': 'BANK', 'iat': now, 'exp': now + 600}, **overrides)

    def _pending(self, reference, qr_id):
        """Create a pending QR transaction and return it with its notification body."""
        tx = self._create_pending_tx(self.provider, reference, qr_id=qr_id)
        return tx, {'qrId': qr_id, 'transactionId': '000012345678', 'payDate': '10122026'}

    def test_login_issues_a_token_and_wrong_credentials_are_logged_without_secrets(self):
        self.assertEqual(self._post(LOGIN, BANK_LOGIN).json()['result'], 'COD000')
        wrong = dict(BANK_LOGIN, password='WRONGPASSWORD1')
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            reply = self._post(LOGIN, wrong).json()
        self.assertEqual(reply['result'], 'COD002')
        joined = '\n'.join(logs.output)
        self.assertIn('COD002', joined)
        for secret in ('WRONGPASSWORD1', BANK_LOGIN['password']):
            self.assertNotIn(secret, joined)

    def test_payment_notification_confirms_the_transaction(self):
        tx, body = self._pending('GAN-HTTP-001', 'QRHTTP0000000001')
        reply = self._post(PAYMENTS, body, authorization=f'Bearer {self._token()}')
        self.assertEqual((reply.status_code, reply.json()['result']), (200, 'COD000'))
        self.assertEqual(tx.state, 'done')

    def test_lowercase_bearer_scheme_is_accepted(self):
        tx, body = self._pending('GAN-HTTP-002', 'QRHTTP0000000002')
        reply = self._post(PAYMENTS, body, authorization=f'bearer {self._token()}')
        self.assertEqual(reply.json()['result'], 'COD000')
        self.assertEqual(tx.state, 'done')

    def test_forged_expired_or_missing_tokens_get_401_and_confirm_nothing(self):
        tx, body = self._pending('GAN-HTTP-003', 'QRHTTP0000000003')
        secret = self.provider.qr_ganadero_inbound_jwt_secret
        attempts = {
            'no header': None,
            'basic scheme': 'Basic abc',
            'alg none': 'Bearer ' + forge_jwt(secret, self._claims(), header={'alg': 'none'}, signature='none'),
            'tampered signature': 'Bearer ' + forge_jwt(secret, self._claims(), signature='tampered'),
            'expired': 'Bearer ' + forge_jwt(secret, self._claims(exp=1)),
        }
        for label, authorization in attempts.items():
            with self.subTest(label), self.assertLogs(LOGGER, 'WARNING'):
                reply = self._post(PAYMENTS, body, authorization=authorization)
                self.assertEqual(reply.status_code, 401)
        self.assertEqual(tx.state, 'pending')

    def test_a_body_that_is_not_an_object_is_a_controlled_error_not_http_500(self):
        authorization = f'Bearer {self._token()}'
        listed = self._post(PAYMENTS, [], authorization=authorization)
        self.assertEqual((listed.status_code, listed.json()['result']), (200, 'COD001'))
        broken = self._post(PAYMENTS, raw='{not json', authorization=authorization)
        self.assertEqual((broken.status_code, broken.json()['result']), (200, 'COD002'))

    def test_cancelled_transaction_is_not_confirmed_over_http(self):
        tx, body = self._pending('GAN-HTTP-004', 'QRHTTP0000000004')
        tx._set_canceled()
        with self.assertLogs(LOGGER, 'WARNING'):
            reply = self._post(PAYMENTS, body, authorization=f'Bearer {self._token()}')
        self.assertEqual(reply.json()['result'], 'COD002')
        self.assertEqual(tx.state, 'cancel')

    def test_nothing_is_accepted_while_the_provider_is_in_test_mode(self):
        tx, body = self._pending('GAN-HTTP-005', 'QRHTTP0000000005')
        token = self._token()
        self.provider.state = 'test'
        self.assertEqual(self._post(LOGIN, BANK_LOGIN).json()['result'], 'COD003')
        self.assertEqual(self._post(PAYMENTS, body, authorization=f'Bearer {token}').json()['result'], 'COD003')
        self.assertEqual(tx.state, 'pending')

    def test_login_attempts_are_limited_per_address(self):
        wrong = dict(BANK_LOGIN, password='WRONGPASSWORD1')
        with patch.object(bank_rate_limit.LIMITERS['login'], 'limit', 3), self.assertLogs(LOGGER, 'WARNING') as logs:
            statuses = [self._post(LOGIN, wrong).status_code for _attempt in range(4)]
        self.assertEqual(statuses, [200, 200, 200, 429])
        self.assertIn('límite', '\n'.join(logs.output))

    def test_payment_notifications_are_limited_per_address(self):
        _tx, body = self._pending('GAN-HTTP-006', 'QRHTTP0000000006')
        authorization = f'Bearer {self._token()}'
        with patch.object(bank_rate_limit.LIMITERS['payments'], 'limit', 2):
            statuses = [self._post(PAYMENTS, body, authorization=authorization).status_code for _attempt in range(3)]
        self.assertEqual(statuses, [200, 200, 429])
