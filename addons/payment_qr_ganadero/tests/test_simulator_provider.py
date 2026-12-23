# -*- coding: utf-8 -*-
"""HU-20: the provider in test mode answers /status and /transactions from its own payment ledger."""

import os
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged

from ..models.provider.bank_formats import BOLIVIA_TZ
from .provider_fixtures import GanaderoProviderMixin


def _today():
    from datetime import datetime
    return datetime.now(BOLIVIA_TZ).strftime('%d%m%Y')


@tagged('post_install', '-at_install', 'bank_sim')
class TestTestModeLedger(GanaderoProviderMixin, TransactionCase):
    """Status and daily orders reflect what happened to each transaction."""

    @classmethod
    def setUpClass(cls):
        """Configure the provider in demo (test) mode."""
        super().setUpClass()
        cls.provider = cls._configure_provider(state='test')

    def test_pending_paid_and_cancelled_are_reported_with_the_bank_format(self):
        pending = self._create_pending_tx(self.provider, 'SIM-L-001', qr_id='QRSIM0000000001')
        paid = self._create_pending_tx(self.provider, 'SIM-L-002', qr_id='QRSIM0000000002')
        cancelled = self._create_pending_tx(self.provider, 'SIM-L-003', qr_id='QRSIM0000000003')
        paid._set_done()
        cancelled._set_canceled()
        status = self.provider._qr_ganadero_get_status
        self.assertEqual(status(pending.qr_ganadero_qr_id)['orderState'], 1)
        self.assertEqual(status(cancelled.qr_ganadero_qr_id)['orderState'], 3)
        data = status(paid.qr_ganadero_qr_id)
        self.assertEqual((data['result'], data['orderState']), ('COD000', 2))
        self.assertTrue(data['transactionNumber'])
        self.assertEqual(len(data['payday']), 8)

    def test_unknown_qr_is_reported_as_a_bank_error(self):
        self.assertEqual(self.provider._qr_ganadero_get_status('NOEXISTE')['result'], 'COD002')

    def test_daily_orders_list_the_paid_transaction_with_its_amount(self):
        tx = self._create_pending_tx(self.provider, 'SIM-L-004', qr_id='QRSIM0000000004', amount=349.0)
        tx._set_done()
        today = _today()
        orders = self.provider._qr_ganadero_list_daily_transactions(today, today)['orders']
        mine = [o for o in orders if o['qrId'] == 'QRSIM0000000004']
        self.assertEqual([(o['orderState'], o['amount']) for o in mine], [(2, 349.0)])
        past = self.provider._qr_ganadero_list_daily_transactions('01012020', '01012020')
        self.assertEqual(past['orders'], [])

    def test_scenarios_reproduce_bank_failures(self):
        tx = self._create_pending_tx(self.provider, 'SIM-L-005', qr_id='QRSIM0000000005')
        expected = {'cancelled': 3, 'expired': 3, 'unknown_state': 5}
        for scenario, order_state in expected.items():
            self.provider.qr_ganadero_sim_scenario = scenario
            self.assertEqual(self.provider._qr_ganadero_get_status(tx.qr_ganadero_qr_id)['orderState'], order_state)
        self.provider.qr_ganadero_sim_scenario = 'expired'
        reply = self.provider._qr_ganadero_get_status(tx.qr_ganadero_qr_id)
        self.assertEqual(tx._qr_ganadero_apply_status(reply), 'cancelled')
        self.assertEqual(tx.state, 'cancel')
        self.provider.qr_ganadero_sim_scenario = 'bank_error'
        self.assertEqual(self.provider._qr_ganadero_get_status(tx.qr_ganadero_qr_id)['result'], 'COD002')
        self.provider.qr_ganadero_sim_scenario = 'timeout'
        self.assertEqual(self.provider._qr_ganadero_get_status(tx.qr_ganadero_qr_id), {})
        with self.assertRaises(ValidationError):
            self.provider._qr_ganadero_list_daily_transactions(_today(), _today())

    def test_simulation_is_blocked_by_the_environment_flag(self):
        tx = self._create_pending_tx(self.provider, 'SIM-L-006', qr_id='QRSIM0000000006')
        with patch.dict(os.environ, {'AEI_BANK_SIMULATION': '0'}):
            with self.assertRaises(ValidationError):
                self.provider._qr_ganadero_get_status(tx.qr_ganadero_qr_id)
            with self.assertRaises(ValidationError):
                self.provider._qr_ganadero_generate_qr(349.0, 'BOB', 'Pedido S0001', reference='S0001')

    def test_provider_form_shows_a_visible_simulation_banner(self):
        arch = self.env['payment.provider'].get_view(self.env.ref('payment.payment_provider_form').id)['arch']
        self.assertIn('MODO SIMULADO', arch)
        self.assertIn('qr_ganadero_sim_scenario', arch)


@tagged('post_install', '-at_install', 'bank_sim')
class TestSimulationRouteLock(GanaderoProviderMixin, HttpCase):
    """The browser's demo payment button is blocked when the environment forbids simulation."""

    def test_simulate_route_is_rejected_when_the_environment_blocks_it(self):
        provider = self._configure_provider(state='test')
        tx = self._create_pending_tx(provider, 'SIM-R-001', qr_id='QRSIM0000000011')
        with patch.dict(os.environ, {'AEI_BANK_SIMULATION': '0'}):
            result = self.make_jsonrpc_request('/payment/qr_ganadero/simulate', self._route_params(tx))
        self.assertEqual(result['status'], 'error')
        self.assertEqual(tx.state, 'pending')
