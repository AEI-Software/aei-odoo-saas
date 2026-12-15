# -*- coding: utf-8 -*-
"""HU-10: inbound JWT validation, payment notification rules and credential format (Points 6, 7, 8)."""

import time
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from .provider_fixtures import GanaderoProviderMixin, forge_jwt

LOGGER = 'odoo.addons.payment_qr_ganadero'
TX_ID = '000012345678'
PAY_DATE = '10122026'


def notification(qr_id, transaction_id=TX_ID):
    """Return the body the bank posts to /payments."""
    return {'qrId': qr_id, 'transactionId': transaction_id, 'payDate': PAY_DATE}


@tagged('post_install', '-at_install')
class TestGanaderoInboundJwt(GanaderoProviderMixin, TransactionCase):
    """The token the bank sends back must be strictly validated."""

    @classmethod
    def setUpClass(cls):
        """Configure an enabled provider that already holds its inbound JWT secret."""
        super().setUpClass()
        cls.provider = cls._configure_provider()
        cls.secret = cls.provider.qr_ganadero_inbound_jwt_secret

    def _claims(self, **overrides):
        """Valid claims: issued now, valid for 10 minutes."""
        now = int(time.time())
        return dict({'sub': 'BANK', 'iat': now, 'exp': now + 600}, **overrides)

    def test_valid_token_is_accepted(self):
        self.assertTrue(self.provider._qr_ganadero_verify_inbound_jwt(forge_jwt(self.secret, self._claims())))

    def test_malformed_or_untrustworthy_tokens_are_rejected(self):
        now = int(time.time())
        cases = {
            'expired': forge_jwt(self.secret, self._claims(exp=now - 10)),
            'exp is a boolean': forge_jwt(self.secret, self._claims(exp=True)),
            'exp is a string': forge_jwt(self.secret, self._claims(exp=str(now + 600))),
            'exp missing': forge_jwt(self.secret, {'sub': 'BANK', 'iat': now}),
            'iat in the future': forge_jwt(self.secret, self._claims(iat=now + 3600)),
            'iat is a string': forge_jwt(self.secret, self._claims(iat='today')),
            'iat is a boolean': forge_jwt(self.secret, self._claims(iat=True)),
            'alg none': forge_jwt(self.secret, self._claims(), header={'alg': 'none'}, signature='none'),
            'alg none but signed': forge_jwt(self.secret, self._claims(), header={'alg': 'none'}),
            'tampered signature': forge_jwt(self.secret, self._claims(), signature='tampered'),
            'signed with another secret': forge_jwt('another-secret', self._claims()),
            'header is not an object': forge_jwt(self.secret, self._claims(), header=[]),
            'payload is not an object': forge_jwt(self.secret, []),
            'garbage': 'a.b.c',
            'empty': '',
        }
        for label, token in cases.items():
            with self.subTest(label):
                self.assertFalse(self.provider._qr_ganadero_verify_inbound_jwt(token))


@tagged('post_install', '-at_install')
class TestGanaderoInboundPayments(GanaderoProviderMixin, TransactionCase):
    """Rules applied to every payment notification coming from the bank."""

    @classmethod
    def setUpClass(cls):
        """Configure an enabled provider."""
        super().setUpClass()
        cls.provider = cls._configure_provider()

    def _process(self, bearer_prefix, body):
        """Send a notification with a fresh bank token; return (result dict, HTTP status)."""
        return self.provider._qr_ganadero_process_bank_payment(
            f'{bearer_prefix} {self._bank_jwt(self.provider)}', body
        )

    def test_bearer_scheme_is_case_insensitive(self):
        for index, prefix in enumerate(('bearer', 'BEARER', 'Bearer')):
            tx = self._create_pending_tx(self.provider, f'GAN-BEARER-{index}', qr_id=f'QRBEARER000000{index}')
            with self.subTest(prefix):
                result, status = self._process(prefix, notification(tx.qr_ganadero_qr_id))
                self.assertEqual((result['result'], status), ('COD000', 200))
                self.assertEqual(tx.state, 'done')

    def test_cancelled_transaction_is_not_confirmed_and_is_logged(self):
        tx = self._create_pending_tx(self.provider, 'GAN-CANCEL-001', qr_id='QRCANCEL0000001')
        tx._set_canceled()
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            result, _status = self._process('Bearer', notification('QRCANCEL0000001'))
        self.assertEqual(result['result'], 'COD002')
        self.assertEqual(tx.state, 'cancel')
        self.assertIn('QRCANCEL0000001', '\n'.join(logs.output))

    def test_transaction_in_error_is_not_confirmed(self):
        tx = self._create_pending_tx(self.provider, 'GAN-ERROR-001', qr_id='QRERROR00000001')
        tx._set_error('bank rejected the QR')
        with self.assertLogs(LOGGER, 'WARNING'):
            result, _status = self._process('Bearer', notification('QRERROR00000001'))
        self.assertEqual(result['result'], 'COD002')
        self.assertEqual(tx.state, 'error')

    def test_retry_with_another_transaction_id_warns_and_keeps_the_original(self):
        tx = self._create_pending_tx(self.provider, 'GAN-RETRY-001', qr_id='QRRETRY00000001')
        self._process('Bearer', notification('QRRETRY00000001'))
        with self.assertLogs(LOGGER, 'WARNING') as logs:
            result, _status = self._process('Bearer', notification('QRRETRY00000001', '000099999999'))
        self.assertEqual(result['result'], 'COD000')
        self.assertEqual(tx.qr_ganadero_transaction_id, TX_ID)
        self.assertIn('transactionId', '\n'.join(logs.output))

    def test_the_row_is_locked_before_confirming(self):
        tx = self._create_pending_tx(self.provider, 'GAN-LOCK-001', qr_id='QRLOCK0000000001')
        provider_model = type(self.provider)
        original = provider_model._qr_ganadero_lock_transaction
        with patch.object(provider_model, '_qr_ganadero_lock_transaction', autospec=True, side_effect=original) as lock:
            self._process('Bearer', notification('QRLOCK0000000001'))
        lock.assert_called_once()
        self.assertEqual(lock.call_args.args[1].id, tx.id)
        self.assertEqual(tx.state, 'done')


@tagged('post_install', '-at_install')
class TestGanaderoInboundCredentialFormat(GanaderoProviderMixin, TransactionCase):
    """Inbound user and password must be alphanumeric when they are saved, not only when used."""

    def test_non_alphanumeric_values_cannot_be_saved(self):
        provider = self._configure_provider()
        for field in ('qr_ganadero_bank_user', 'qr_ganadero_bank_password'):
            for bad_value in ('BAD_USER!', 'with space', 'a' * 51, 'ñandú'):
                with self.subTest(field=field, value=bad_value):
                    with self.assertRaises(ValidationError), self.cr.savepoint():
                        provider.write({field: bad_value})
                    provider.invalidate_recordset()
            provider.write({field: 'GoodValue123'})
        provider.write({'qr_ganadero_bank_user': False, 'qr_ganadero_bank_password': False})
