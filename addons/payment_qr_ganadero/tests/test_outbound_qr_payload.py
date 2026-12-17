# -*- coding: utf-8 -*-
"""HU-09: what we send to /qrcode/collections and how we store what the bank answers."""

import hashlib
import time
from datetime import datetime, timezone
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo.addons.payment_qr_ganadero.models.provider import bank_formats, bank_http_client
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from .provider_fixtures import ACCESS_OK, GanaderoProviderMixin, bank_reply, fake_bank

POST = 'requests.Session.post'
QR_OK = {'result': 'COD000', 'message': 'ok', 'qrId': 'QRPAYLOAD00001', 'qrImage': 'iVBORw0KGgo='}


@tagged('post_install', '-at_install')
class TestGanaderoFormats(TransactionCase):
    """Pure helpers that clean or validate values sent to / received from the bank."""

    def test_gloss_keeps_only_letters_digits_and_spaces(self):
        cleaned = bank_formats.sanitize_gloss('Pedido S00123-1 / Suscripción Pro!')
        self.assertEqual(cleaned, 'Pedido S00123 1 Suscripcion Pro')

    def test_gloss_is_limited_and_never_empty(self):
        self.assertEqual(len(bank_formats.sanitize_gloss('A' * 100)), 60)
        self.assertEqual(bank_formats.sanitize_gloss('---'), bank_formats.GLOSS_FALLBACK)

    def test_default_expiration_uses_the_bolivia_calendar(self):
        late_evening_in_bolivia = datetime(2026, 12, 16, 2, 0, tzinfo=timezone.utc)
        self.assertEqual(bank_formats.default_expiration_date(late_evening_in_bolivia), '16122026')
        morning_in_bolivia = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(bank_formats.default_expiration_date(morning_in_bolivia), '16122026')

    def test_image_prefix_is_stripped_once(self):
        self.assertEqual(bank_formats.strip_image_prefix('data:image/png;base64,AAAA'), 'AAAA')
        self.assertEqual(bank_formats.strip_image_prefix('AAAA'), 'AAAA')
        self.assertEqual(bank_formats.strip_image_prefix(None), '')

    def test_demo_qr_ids_stay_unique_and_within_20_characters(self):
        first = bank_formats.demo_qr_id('S00123-2026-AAAAAAAA')
        second = bank_formats.demo_qr_id('S00123-2026-BBBBBBBB')
        expected_first = 'TEST-' + hashlib.sha256(b'TEST-S00123-2026-AAAAAAAA').hexdigest()[:15]
        self.assertEqual(first, expected_first)
        self.assertNotEqual(first, second)
        self.assertTrue(len(first) <= 20 and len(second) <= 20)
        self.assertEqual(bank_formats.demo_qr_id('S0002'), 'TEST-S0002')


@tagged('post_install', '-at_install')
class TestGanaderoCollectionsPayload(GanaderoProviderMixin, TransactionCase):
    """Validation of the request and of the reply of /qrcode/collections."""

    @classmethod
    def setUpClass(cls):
        """Configure an enabled provider with a valid cached token."""
        super().setUpClass()
        cls.provider = cls._configure_provider()
        cls.provider.write({'qr_ganadero_token_cache': 'cached-jwt', 'qr_ganadero_token_expires': time.time() + 3600})

    def _generate(self, reply=QR_OK, **kwargs):
        """Generate a QR against a bank answering `reply`; return (result, mocked post)."""
        params = dict({'amount': 349.0, 'currency_name': 'BOB', 'gloss': 'Pedido S0001'}, **kwargs)
        with patch(POST, return_value=bank_reply(reply)) as post:
            return self.provider._qr_ganadero_generate_qr(**params), post

    def test_gloss_is_sanitized_before_it_is_sent(self):
        _result, post = self._generate(gloss='Pedido S00123-1')
        self.assertEqual(post.call_args.kwargs['json']['gloss'], 'Pedido S00123 1')

    def test_non_positive_amounts_are_rejected_without_calling_the_bank(self):
        for amount in (0, -5):
            with patch(POST) as post, self.assertRaises(ValidationError):
                self.provider._qr_ganadero_generate_qr(amount, 'BOB', 'Pedido')
            post.assert_not_called()

    def test_expiration_date_and_single_use_are_validated(self):
        for bad_date in ('2026-12-16', '32132026', 'abc'):
            with self.assertRaises(ValidationError):
                self._generate(expiration_date=bad_date)
        with self.assertRaises(ValidationError):
            self._generate(single_use=2)
        _result, post = self._generate(expiration_date='16122026', single_use=0)
        self.assertEqual(post.call_args.kwargs['json']['expirationDate'], '16122026')
        self.assertEqual(post.call_args.kwargs['json']['singleUse'], 0)

    def test_default_expiration_is_sent_in_ddmmyyyy(self):
        _result, post = self._generate()
        self.assertTrue(bank_formats.is_valid_ddmmyyyy(post.call_args.kwargs['json']['expirationDate']))

    def test_duplicated_image_prefix_is_removed(self):
        result, _post = self._generate(dict(QR_OK, qrImage='data:image/png;base64,iVBORw0KGgo='))
        self.assertEqual(result['qrImage'], 'iVBORw0KGgo=')

    def test_cod000_without_qr_id_or_image_is_an_error(self):
        for broken in (dict(QR_OK, qrId=''), dict(QR_OK, qrImage=''), dict(QR_OK, qrImage=None)):
            with self.assertRaises(ValidationError):
                self._generate(broken)

    def test_transaction_goes_to_error_instead_of_waiting_with_an_empty_qr(self):
        tx = self._create_pending_tx(self.provider, 'GAN-EMPTY-001')
        bank = fake_bank(access=ACCESS_OK, collections=dict(QR_OK, qrImage=''))
        with patch(POST, side_effect=bank), self.assertLogs('odoo.addons.payment_qr_ganadero', 'WARNING'):
            values = tx._get_specific_rendering_values({'reference': tx.reference, 'amount': tx.amount})
        self.assertEqual(tx.state, 'error')
        self.assertFalse(values['qr_image'])

    def test_bank_calls_use_split_timeouts_and_one_shared_session(self):
        _result, post = self._generate()
        self.assertEqual(post.call_args.kwargs['timeout'], (3, 8))
        self.assertIs(bank_http_client.get_session(), bank_http_client.get_session())


@tagged('post_install', '-at_install')
class TestGanaderoQrIdUniqueness(GanaderoProviderMixin, TransactionCase):
    """A qrId identifies exactly one transaction; unset ids may repeat."""

    def test_same_qr_id_cannot_be_stored_twice(self):
        provider = self._configure_provider()
        self._create_pending_tx(provider, 'GAN-UNIQ-001', qr_id='QRUNIQUE0000001')
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.cr.savepoint():
            self._create_pending_tx(provider, 'GAN-UNIQ-002', qr_id='QRUNIQUE0000001')

    def test_transactions_without_qr_id_do_not_collide(self):
        provider = self._configure_provider()
        self._create_pending_tx(provider, 'GAN-UNIQ-003', qr_id=False)
        self._create_pending_tx(provider, 'GAN-UNIQ-004', qr_id=False)
