# -*- coding: utf-8 -*-
"""HU-09: outbound JWT cache follows the real expiry; bank calls renew it once on HTTP 401/500."""

import time
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from .provider_fixtures import GanaderoProviderMixin, bank_reply, fake_jwt, http_error_reply

QR_OK = {'result': 'COD000', 'message': 'ok', 'qrId': 'QRRETRY0000001', 'qrImage': 'iVBORw0KGgo='}
STATUS_PAID = {'result': 'COD000', 'message': 'ok', 'orderState': 2, 'transactionNumber': 99}
POST = 'requests.Session.post'


def access(token):
    """Fake /qrcode/access reply carrying the given token."""
    return bank_reply({'result': 'COD000', 'message': 'ok', 'token': token})


@tagged('post_install', '-at_install')
class TestGanaderoTokenTtl(GanaderoProviderMixin, TransactionCase):
    """The bank token lives 5 minutes: cache it only until shortly before its real expiry."""

    @classmethod
    def setUpClass(cls):
        """Configure an enabled provider without any cached token."""
        super().setUpClass()
        cls.provider = cls._configure_provider()

    def test_cache_follows_the_exp_claim_of_the_bank_jwt(self):
        token = fake_jwt(300)
        with patch(POST, side_effect=[access(token)]) as post:
            self.assertEqual(self.provider._qr_ganadero_get_token(), token)
            self.assertEqual(self.provider._qr_ganadero_get_token(), token)
        self.assertEqual(post.call_count, 1)
        self.assertAlmostEqual(self.provider.qr_ganadero_token_expires, time.time() + 300, delta=3)

    def test_token_about_to_expire_is_renewed(self):
        first, second = fake_jwt(20, 'A'), fake_jwt(300, 'B')
        with patch(POST, side_effect=[access(first), access(second)]) as post:
            self.assertEqual(self.provider._qr_ganadero_get_token(), first)
            self.assertEqual(self.provider._qr_ganadero_get_token(), second)
        self.assertEqual(post.call_count, 2)

    def test_token_without_exp_claim_gets_a_short_fallback_ttl(self):
        with patch(POST, side_effect=[access('opaque-token')]):
            self.provider._qr_ganadero_get_token()
        remaining = self.provider.qr_ganadero_token_expires - time.time()
        self.assertTrue(0 < remaining <= 305, remaining)


@tagged('post_install', '-at_install')
class TestGanaderoRetryOnAuthFailure(GanaderoProviderMixin, TransactionCase):
    """HTTP 401/500 from the bank: fetch a fresh token and retry exactly once."""

    @classmethod
    def setUpClass(cls):
        """Configure an enabled provider without any cached token."""
        super().setUpClass()
        cls.provider = cls._configure_provider()

    def _generate(self, replies):
        """Run a QR generation against the scripted replies; return (result, mocked post)."""
        with patch(POST, side_effect=replies) as post:
            result = self.provider._qr_ganadero_generate_qr(349.0, 'BOB', 'Pedido S0001')
        return result, post

    def _assert_retry_with_new_token(self, status_code):
        old, new = fake_jwt(300, 'OLD'), fake_jwt(300, 'NEW')
        replies = [access(old), http_error_reply(status_code), access(new), bank_reply(QR_OK)]
        result, post = self._generate(replies)
        self.assertEqual(result['qrId'], QR_OK['qrId'])
        self.assertEqual(post.call_count, 4)
        self.assertEqual(post.call_args_list[1].kwargs['headers']['Authorization'], f'Bearer {old}')
        self.assertEqual(post.call_args_list[3].kwargs['headers']['Authorization'], f'Bearer {new}')

    def test_collections_retries_once_after_http_401(self):
        self._assert_retry_with_new_token(401)

    def test_collections_retries_once_after_http_500(self):
        self._assert_retry_with_new_token(500)

    def test_collections_gives_up_after_the_second_failure(self):
        replies = [access(fake_jwt(300, 'A')), http_error_reply(401), access(fake_jwt(300, 'B')), http_error_reply(401)]
        with self.assertRaises(ValidationError), self.assertLogs('odoo.addons.payment_qr_ganadero', 'ERROR'):
            self._generate(replies)

    def test_status_query_also_renews_the_token_after_http_401(self):
        replies = [access(fake_jwt(300, 'A')), http_error_reply(401), access(fake_jwt(300, 'B')), bank_reply(STATUS_PAID)]
        with patch(POST, side_effect=replies) as post:
            status = self.provider._qr_ganadero_get_status('QRSTATUS0000001')
        self.assertEqual(status['orderState'], 2)
        self.assertEqual(post.call_count, 4)
