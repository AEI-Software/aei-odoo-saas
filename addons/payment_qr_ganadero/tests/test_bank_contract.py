# -*- coding: utf-8 -*-
"""HU-20: one contract for every bank — the simulator today, the bank's QA environment later.

Tags: `bank_sim` = verified in simulation; `bank_real` = certified against the bank (skipped until
the bank delivers QA credentials, see docs/specs/hu20-bank-simulator.md).
"""

import os
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from ..models.simulator.bank_simulator import SimulatedBank
from .provider_fixtures import FAKE_CREDENTIALS, GanaderoProviderMixin

CREDS = {
    'username': FAKE_CREDENTIALS['qr_ganadero_username'],
    'password': FAKE_CREDENTIALS['qr_ganadero_password'],
    'api_key': FAKE_CREDENTIALS['qr_ganadero_api_key'],
}


class BankContract(GanaderoProviderMixin):
    """Behaviour every bank (simulated or real) must show through the provider API."""

    def contract_new_qr(self):
        """Generate a QR through the provider and return its qrId."""
        data = self.provider._qr_ganadero_generate_qr(349.0, 'BOB', 'Pedido S0001', reference='C0001')
        return data['qrId']

    def contract_pay(self, qr_id):
        """Make the bank report the QR as paid."""
        raise NotImplementedError

    def test_contract_registered_qr_is_reported_as_registered(self):
        data = self.provider._qr_ganadero_get_status(self.contract_new_qr())
        self.assertEqual((data['result'], data['orderState']), ('COD000', 1))

    def test_contract_paid_qr_is_reported_with_transaction_number_and_date(self):
        qr_id = self.contract_new_qr()
        self.contract_pay(qr_id)
        data = self.provider._qr_ganadero_get_status(qr_id)
        self.assertEqual(data['orderState'], 2)
        self.assertTrue(data['transactionNumber'])
        self.assertEqual(len(data['payday']), 8)


@tagged('post_install', '-at_install', 'bank_sim')
class TestContractAgainstSimulatedBank(BankContract, TransactionCase):
    """Enabled provider talking HTTP to the SimulatedBank (full token and transport path)."""

    def setUp(self):
        """Enable the provider and route its HTTP calls to the simulator."""
        super().setUp()
        self.provider = self._configure_provider()
        self.bank = SimulatedBank(**CREDS)
        patcher = patch('requests.Session.post', side_effect=self.bank.post)
        patcher.start()
        self.addCleanup(patcher.stop)

    def contract_pay(self, qr_id):
        """Pay the QR inside the simulated bank."""
        self.bank.pay(qr_id)

    def test_contract_expired_token_is_renewed_transparently(self):
        qr_id = self.contract_new_qr()
        self.bank.advance(301)
        self.assertEqual(self.provider._qr_ganadero_get_status(qr_id)['orderState'], 1)
        self.assertEqual([c['endpoint'] for c in self.bank.calls].count('access'), 2)

    def test_contract_expired_qr_cancels_pending_transaction_on_poll(self):
        qr_id = self.contract_new_qr()
        tx = self._create_pending_tx(self.provider, 'CONTRACT-EXP-001', qr_id=qr_id)
        # Advance 2 days so both the 5-minute JWT and the default next-day QR expirationDate pass.
        self.bank.advance(86400 * 2)
        self.assertTrue(tx._qr_ganadero_poll_one())
        self.assertEqual(tx.state, 'cancel')
        self.assertFalse(tx.qr_ganadero_event_log)

    def test_contract_timeout_during_qr_generation_raises_validation_error(self):
        self.bank.timeout_next('collections')
        with self.assertRaises(ValidationError):
            self.provider._qr_ganadero_generate_qr(349.0, 'BOB', 'Pedido S0002', reference='C0002')


@tagged('post_install', '-at_install', 'bank_sim')
class TestContractAgainstTestMode(BankContract, TransactionCase):
    """Provider in test mode answering from its own ledger."""

    def setUp(self):
        """Put the provider in demo mode."""
        super().setUp()
        self.provider = self._configure_provider(state='test')

    def contract_new_qr(self):
        """Generate the demo QR and register its transaction in the ledger."""
        qr_id = super().contract_new_qr()
        self._create_pending_tx(self.provider, 'CONTRACT-C0001', qr_id=qr_id)
        return qr_id

    def contract_pay(self, qr_id):
        """Confirm the ledger transaction."""
        self.env['payment.transaction'].search([('qr_ganadero_qr_id', '=', qr_id)])._set_done()


@tagged('post_install', '-at_install', 'bank_real')
class TestContractAgainstRealBank(BankContract, TransactionCase):
    """Runs only when the bank QA environment is configured (AEI_BANK_QA=1)."""

    def setUp(self):
        """Skip until the bank delivers QA credentials."""
        super().setUp()
        if os.environ.get('AEI_BANK_QA') != '1':
            self.skipTest('Sin credenciales QA del Banco Ganadero (pendiente externo de HU-09/HU-10).')
        self.provider = self.env.ref('payment_qr_ganadero.payment_provider_qr_ganadero')

    def contract_pay(self, qr_id):
        """The bank pays QA QRs by hand; this contract step needs a human with the bank."""
        self.skipTest('El pago en QA lo ejecuta el banco manualmente.')
