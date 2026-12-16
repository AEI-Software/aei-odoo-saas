# -*- coding: utf-8 -*-
"""HU-11A: periodic and browser status checks confirm payments safely (tested with the simulated bank)."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from odoo import fields
from odoo.tests import HttpCase, TransactionCase, tagged

from ..models.provider import bank_http_client
from ..models.simulator.bank_simulator import SimulatedBank
from ..models.transaction import transaction_cron
from .provider_fixtures import FAKE_CREDENTIALS, GanaderoProviderMixin

CREDS = {
    'username': FAKE_CREDENTIALS['qr_ganadero_username'],
    'password': FAKE_CREDENTIALS['qr_ganadero_password'],
    'api_key': FAKE_CREDENTIALS['qr_ganadero_api_key'],
}
CRON_XMLID = 'payment_qr_ganadero.ir_cron_qr_ganadero_poll'


class StatusSyncMixin(GanaderoProviderMixin):
    """Enabled provider talking to a SimulatedBank, plus helpers to create paid/pending QRs."""

    def _start_bank(self):
        """Enable the provider and route its HTTP calls to the simulator."""
        self.provider = self._configure_provider()
        self.bank = SimulatedBank(**CREDS)
        self._route_bank_calls_to(self.bank.post)

    def _route_bank_calls_to(self, post):
        """Send only the provider's bank calls to `post` (the test's own HTTP client stays untouched)."""
        patcher = patch.object(bank_http_client, 'get_session', return_value=SimpleNamespace(post=post))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _new_tx(self, reference):
        """Create a QR in the simulated bank and its pending transaction in Odoo."""
        gloss = 'Pedido ' + reference.replace('-', ' ')
        qr_id = self.provider._qr_ganadero_generate_qr(349.0, 'BOB', gloss, reference=reference)['qrId']
        return self._create_pending_tx(self.provider, reference, qr_id=qr_id)

    def _status_calls(self):
        """Number of /status calls the bank received."""
        return [c['endpoint'] for c in self.bank.calls].count('status')


@tagged('post_install', '-at_install', 'bank_sim')
class TestPendingPaymentsCron(StatusSyncMixin, TransactionCase):
    """The scheduled check of pending QR payments."""

    def setUp(self):
        """Start the simulated bank."""
        super().setUp()
        self._start_bank()
        self.Tx = self.env['payment.transaction']

    def _run_cron(self):
        self.Tx._cron_qr_ganadero_poll_pending()

    def test_cron_has_a_clear_spanish_name(self):
        self.assertEqual(self.env.ref(CRON_XMLID).name, 'QR Banco Ganadero: verificar pagos pendientes')

    def test_paid_qr_is_confirmed_stores_the_bank_number_and_is_post_processed(self):
        tx = self._new_tx('SYNC-001')
        self.bank.pay(tx.qr_ganadero_qr_id, tx_number=123456)
        with patch.object(type(tx), '_post_process') as post_process:
            self._run_cron()
        self.assertEqual(tx.state, 'done')
        self.assertEqual(tx.qr_ganadero_transaction_id, '123456')
        post_process.assert_called_once()

    def test_cancelled_qr_cancels_the_transaction(self):
        tx = self._new_tx('SYNC-002')
        self.bank.cancel(tx.qr_ganadero_qr_id)
        self._run_cron()
        self.assertEqual(tx.state, 'cancel')

    def test_registered_qr_stays_pending_without_noise(self):
        tx = self._new_tx('SYNC-003')
        self._run_cron()
        self.assertEqual(tx.state, 'pending')
        self.assertFalse(tx.qr_ganadero_event_log)

    def test_unknown_order_state_is_logged_on_the_transaction(self):
        tx = self._new_tx('SYNC-004')
        self.bank.force_state(tx.qr_ganadero_qr_id, 5)
        with self.assertLogs('odoo.addons.payment_qr_ganadero', 'WARNING'):
            self._run_cron()
        self.assertEqual(tx.state, 'pending')
        self.assertIn('orderState', tx.qr_ganadero_event_log)
        self.assertIn('5', tx.qr_ganadero_event_log)

    def test_bank_error_code_is_logged_on_the_transaction(self):
        tx = self._new_tx('SYNC-005')
        del self.bank.orders[tx.qr_ganadero_qr_id]
        with self.assertLogs('odoo.addons.payment_qr_ganadero', 'WARNING'):
            self._run_cron()
        self.assertIn('COD002', tx.qr_ganadero_event_log)

    def test_bank_timeout_is_logged_and_other_payments_still_confirm(self):
        slow, paid = self._new_tx('SYNC-006'), self._new_tx('SYNC-007')
        self.bank.timeout_next('status')
        self.bank.pay(paid.qr_ganadero_qr_id)
        with self.assertLogs('odoo.addons.payment_qr_ganadero', 'WARNING'):
            self._run_cron()
        self.assertEqual(slow.state, 'pending')
        self.assertIn('sin respuesta', slow.qr_ganadero_event_log)
        self.assertEqual(paid.state, 'done')

    def test_one_failing_transaction_does_not_undo_earlier_confirmations(self):
        first, broken, last = (self._new_tx(ref) for ref in ('SYNC-008', 'SYNC-009', 'SYNC-010'))
        for tx in (first, broken, last):
            self.bank.pay(tx.qr_ganadero_qr_id)
        original = type(first)._qr_ganadero_apply_status

        def flaky(record, reply):
            if record.reference == 'SYNC-009':
                raise RuntimeError('boom')
            return original(record, reply)

        with patch.object(type(first), '_qr_ganadero_apply_status', flaky):
            with self.assertLogs('odoo.addons.payment_qr_ganadero', 'ERROR'):
                self._run_cron()
        self.assertEqual((first.state, broken.state, last.state), ('done', 'pending', 'done'))

    def test_only_enabled_providers_are_checked(self):
        tx = self._new_tx('SYNC-011')
        self.bank.pay(tx.qr_ganadero_qr_id)
        for state in ('disabled', 'test'):
            self.provider.state = state
            self._run_cron()
        self.assertEqual(tx.state, 'pending')
        self.assertEqual(self._status_calls(), 0)

    def test_transactions_older_than_24_hours_are_ignored(self):
        tx = self._new_tx('SYNC-012')
        self.bank.pay(tx.qr_ganadero_qr_id)
        old = fields.Datetime.now() - timedelta(hours=25)
        self.env.cr.execute('UPDATE payment_transaction SET create_date = %s WHERE id = %s', (old, tx.id))
        tx.invalidate_recordset()
        self._run_cron()
        self.assertEqual(tx.state, 'pending')

    def test_batch_is_limited_and_starts_with_the_least_recently_checked(self):
        recent, never_a, never_b = (self._new_tx(ref) for ref in ('SYNC-013', 'SYNC-014', 'SYNC-015'))
        recent.qr_ganadero_last_polled = fields.Datetime.now() - timedelta(seconds=60)
        for tx in (recent, never_a, never_b):
            self.bank.pay(tx.qr_ganadero_qr_id)
        with patch.object(transaction_cron, 'POLL_BATCH_SIZE', 2):
            self._run_cron()
        self.assertEqual((recent.state, never_a.state, never_b.state), ('pending', 'done', 'done'))

    def test_row_lock_is_released_before_calling_the_bank(self):
        tx = self._new_tx('SYNC-016')
        events = []
        real_post = self.bank.post

        def spy(url, **kwargs):
            events.append(url.rstrip('/').rsplit('/', 1)[-1])
            return real_post(url, **kwargs)

        cursor_events = events
        with patch.object(type(tx), '_qr_ganadero_release_row_lock', autospec=True,
                          side_effect=lambda record: cursor_events.append('release')):
            self._route_bank_calls_to(spy)
            self._run_cron()
        self.assertLess(events.index('release'), events.index('status'), events)
        self.assertEqual(tx.state, 'pending')


@tagged('post_install', '-at_install', 'bank_sim')
class TestPollThrottleAndLateConfirmation(StatusSyncMixin, TransactionCase):
    """10-second throttle in UTC and protection of the stored bank transaction number."""

    def setUp(self):
        """Start the simulated bank."""
        super().setUp()
        self._start_bank()

    def test_throttle_allows_one_check_every_ten_seconds_in_utc(self):
        tx = self._new_tx('SYNC-020')
        self.assertTrue(tx._qr_ganadero_claim_poll())
        self.assertFalse(tx._qr_ganadero_claim_poll())
        tx.qr_ganadero_last_polled = fields.Datetime.now() - timedelta(seconds=5)
        self.assertFalse(tx._qr_ganadero_claim_poll())
        tx.qr_ganadero_last_polled = fields.Datetime.now() - timedelta(seconds=11)
        self.assertTrue(tx._qr_ganadero_claim_poll())

    def test_a_late_notification_never_overwrites_the_stored_bank_number(self):
        tx = self._new_tx('SYNC-021')
        tx._process_notification_data({'transactionId': '777', 'payDate': '01012026'})
        tx._process_notification_data({'transactionId': 'POLL', 'payDate': '02022026'})
        self.assertEqual((tx.qr_ganadero_transaction_id, tx.qr_ganadero_pay_date), ('777', '01012026'))

    def test_a_poll_without_transaction_number_does_not_invent_one(self):
        tx = self._new_tx('SYNC-022')
        self.bank.pay(tx.qr_ganadero_qr_id)
        self.bank.orders[tx.qr_ganadero_qr_id]['tx_number'] = 0
        tx._qr_ganadero_poll_one()
        self.assertEqual(tx.state, 'done')
        self.assertFalse(tx.qr_ganadero_transaction_id)


@tagged('post_install', '-at_install', 'bank_sim')
class TestBrowserStatusRoute(StatusSyncMixin, HttpCase):
    """The browser's status route uses the same safe check."""

    def test_route_confirms_a_paid_qr_post_processes_it_and_throttles(self):
        self._start_bank()
        tx = self._new_tx('SYNC-030')
        self.bank.pay(tx.qr_ganadero_qr_id)
        with patch.object(type(tx), '_post_process') as post_process:
            first = self.make_jsonrpc_request('/payment/qr_ganadero/status', {'reference': tx.reference})
        self.assertEqual(first['state'], 'done')
        post_process.assert_called_once()

    def test_route_asks_the_bank_at_most_once_every_ten_seconds(self):
        self._start_bank()
        tx = self._new_tx('SYNC-031')
        for _attempt in range(3):
            result = self.make_jsonrpc_request('/payment/qr_ganadero/status', {'reference': tx.reference})
        self.assertEqual(result['state'], 'pending')
        self.assertEqual(self._status_calls(), 1)
