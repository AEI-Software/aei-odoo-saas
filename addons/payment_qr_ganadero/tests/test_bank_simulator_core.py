# -*- coding: utf-8 -*-
"""HU-20: the pure SimulatedBank speaks the bank's format, including its failures."""

import time

import requests

from odoo.tests import TransactionCase, tagged

from ..models.provider.bank_formats import token_expiry
from ..models.simulator.bank_simulator import SimulatedBank

BASE = 'https://sim.bank.test/ws-servicio-codigo-qr-empresas/service/v1/qrcode'
CREDS = {'username': 'SIMCOBRADOR1', 'password': 'SIMPASSWORD1', 'api_key': 'SIMAPIKEY0001'}


@tagged('post_install', '-at_install', 'bank_sim')
class TestSimulatedBankCore(TransactionCase):
    """Access, collections, status and transactions behave like the bank (v1.17.4)."""

    def setUp(self):
        """Create a fresh simulated bank."""
        super().setUp()
        self.bank = SimulatedBank(**CREDS)

    def _post(self, endpoint, payload, token=None):
        headers = {'X-Api-Key': CREDS['api_key']}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        return self.bank.post(f'{BASE}/{endpoint}', headers=headers, json=payload)

    def _login(self):
        reply = self._post('access', {'userName': CREDS['username'], 'password': CREDS['password']})
        return reply.json()['token']

    def _create_qr(self, token, gloss='Pedido S0001', amount=349.0, expiration_date='31122099'):
        payload = {
            'accountReference': 'SIMREF', 'amount': amount, 'currency': 'BOB', 'gloss': gloss,
            'expirationDate': expiration_date, 'singleUse': 1, 'userName': CREDS['username'],
            'apiKey': CREDS['api_key'],
        }
        return self._post('collections', payload, token)

    def _status(self, token, qr_id):
        return self._post('status', {'qrId': qr_id, 'userName': CREDS['username'], 'apiKey': CREDS['api_key']}, token)

    def _new_qr_id(self, token):
        return self._create_qr(token).json()['qrId']

    def test_access_returns_a_token_that_lives_five_minutes(self):
        data = self._post('access', {'userName': CREDS['username'], 'password': CREDS['password']}).json()
        self.assertEqual(data['result'], 'COD000')
        self.assertAlmostEqual(token_expiry(data['token']), time.time() + 300, delta=3)

    def test_access_rejects_wrong_credentials(self):
        data = self._post('access', {'userName': CREDS['username'], 'password': 'WRONG'}).json()
        self.assertNotEqual(data['result'], 'COD000')
        self.assertNotIn('token', data)

    def test_collections_without_token_is_unauthorized(self):
        with self.assertRaises(requests.exceptions.HTTPError):
            self._create_qr(token=None).raise_for_status()

    def test_collections_with_hyphen_in_gloss_fails_with_http_500(self):
        with self.assertRaises(requests.exceptions.HTTPError):
            self._create_qr(self._login(), gloss='PRUEBA-AEI').raise_for_status()

    def test_collections_creates_unique_short_qr_ids_with_image(self):
        token = self._login()
        first, second = self._create_qr(token).json(), self._create_qr(token).json()
        self.assertEqual(first['result'], 'COD000')
        self.assertTrue(first['qrImage'])
        self.assertNotEqual(first['qrId'], second['qrId'])
        self.assertLessEqual(len(first['qrId']), 20)

    def test_status_follows_registered_paid_and_cancelled(self):
        token = self._login()
        paid, cancelled = self._new_qr_id(token), self._new_qr_id(token)
        self.assertEqual(self._status(token, paid).json()['orderState'], 1)
        self.bank.pay(paid)
        self.bank.cancel(cancelled)
        data = self._status(token, paid).json()
        self.assertEqual((data['result'], data['orderState']), ('COD000', 2))
        self.assertTrue(data['transactionNumber'])
        self.assertEqual(len(data['payday']), 8)
        self.assertEqual(self._status(token, cancelled).json()['orderState'], 3)

    def test_status_of_an_unknown_qr_is_a_bank_error(self):
        self.assertEqual(self._status(self._login(), 'NOEXISTE').json()['result'], 'COD002')

    def test_forced_state_reproduces_the_unknown_order_state(self):
        token = self._login()
        qr_id = self._new_qr_id(token)
        self.bank.force_state(qr_id, 5)
        self.assertEqual(self._status(token, qr_id).json()['orderState'], 5)

    def test_transactions_lists_orders_of_the_range_only(self):
        token = self._login()
        qr_id = self._new_qr_id(token)
        self.bank.pay(qr_id)
        today = self.bank.today()
        body = {'startDate': today, 'endDate': today, 'userName': CREDS['username'], 'apiKey': CREDS['api_key']}
        orders = self._post('transactions', body, token).json()['orders']
        self.assertEqual([(o['qrId'], o['orderState']) for o in orders], [(qr_id, 2)])
        old = dict(body, startDate='01012020', endDate='01012020')
        self.assertEqual(self._post('transactions', old, token).json()['orders'], [])

    def test_transactions_rejects_a_malformed_date(self):
        body = {'startDate': '2026-12-01', 'endDate': '01122026', 'userName': 'X', 'apiKey': 'Y'}
        self.assertEqual(self._post('transactions', body, self._login()).json()['result'], 'COD002')

    def test_token_expires_after_five_minutes(self):
        token = self._login()
        qr_id = self._new_qr_id(token)
        self.bank.advance(301)
        with self.assertRaises(requests.exceptions.HTTPError):
            self._status(token, qr_id).raise_for_status()
        self.assertEqual(self._status(self._login(), qr_id).json()['result'], 'COD000')

    def test_queued_failures_hit_once_and_then_recover(self):
        token = self._login()
        qr_id = self._new_qr_id(token)
        self.bank.fail_next('status', 500)
        with self.assertRaises(requests.exceptions.HTTPError):
            self._status(token, qr_id).raise_for_status()
        self.assertEqual(self._status(token, qr_id).json()['result'], 'COD000')
        self.bank.timeout_next('status')
        with self.assertRaises(requests.exceptions.ReadTimeout):
            self._status(token, qr_id)
        self.assertEqual(self._status(token, qr_id).json()['result'], 'COD000')

    def test_expired_qr_becomes_cancelled_after_expiration_date(self):
        token = self._login()
        created_day = self.bank.today()
        qr_id = self._create_qr(token, expiration_date=created_day).json()['qrId']
        self.assertEqual(self._status(token, qr_id).json()['orderState'], 1)
        self.bank.advance(86400)
        fresh = self._login()
        status = self._status(fresh, qr_id).json()
        self.assertEqual((status['result'], status['orderState']), ('COD000', 3))
        body = {
            'startDate': created_day, 'endDate': created_day,
            'userName': CREDS['username'], 'apiKey': CREDS['api_key'],
        }
        orders = self._post('transactions', body, fresh).json()['orders']
        self.assertEqual([(o['qrId'], o['orderState']) for o in orders], [(qr_id, 3)])
        with self.assertRaises(ValueError):
            self.bank.pay(qr_id)

    def test_expire_helper_cancels_pending_qr_and_keeps_paid_qr(self):
        token = self._login()
        paid, pending = self._new_qr_id(token), self._new_qr_id(token)
        self.bank.pay(paid)
        self.bank.expire(paid)
        self.bank.expire(pending)
        self.assertEqual(self._status(token, paid).json()['orderState'], 2)
        self.assertEqual(self._status(token, pending).json()['orderState'], 3)
