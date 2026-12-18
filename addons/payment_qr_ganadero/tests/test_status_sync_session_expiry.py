# -*- coding: utf-8 -*-
"""HU-11A: periodic status check recovers from an expired 5-minute bank JWT against SimulatedBank."""

import time
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..models.provider import token_auth
from .test_status_sync import StatusSyncMixin


@tagged('post_install', '-at_install', 'bank_sim')
class TestPendingPaymentsSessionExpiry(StatusSyncMixin, TransactionCase):
    """Verify reactive (HTTP 401) and proactive (>5 min) JWT renewal during the status cron."""

    def setUp(self):
        """Enable provider connected to SimulatedBank."""
        super().setUp()
        self._start_bank()
        self.Tx = self.env['payment.transaction']

    def _endpoint_calls(self, endpoint):
        """Count how many calls SimulatedBank received for `endpoint`."""
        return [c['endpoint'] for c in self.bank.calls].count(endpoint)

    def test_cron_renews_expired_bank_session_on_401_and_confirms_payment(self):
        """When the bank rejects a stale token with HTTP 401, the cron renews and confirms the payment."""
        tx = self._new_tx('SYNC-EXP-001')
        self.bank.pay(tx.qr_ganadero_qr_id, tx_number=654321)
        self.assertEqual(self._endpoint_calls('access'), 1)

        # Bank clock moves past the 5-minute token lifetime while Odoo still holds the cached JWT.
        self.bank.advance(360)
        with patch.object(type(tx), '_post_process') as post_process:
            self.Tx._cron_qr_ganadero_poll_pending()

        self.assertEqual(tx.state, 'done')
        self.assertEqual(tx.qr_ganadero_transaction_id, '654321')
        self.assertFalse(tx.qr_ganadero_event_log)
        post_process.assert_called_once()
        self.assertEqual(self._endpoint_calls('access'), 2)
        self.assertEqual(self._endpoint_calls('status'), 2)

    def test_cron_proactively_refreshes_token_after_five_minute_ttl(self):
        """After 6 minutes elapse on both clocks, the cron refreshes the token before calling /status."""
        tx = self._new_tx('SYNC-EXP-002')
        self.bank.pay(tx.qr_ganadero_qr_id, tx_number=654322)
        self.assertEqual(self._endpoint_calls('access'), 1)

        future_epoch = time.time() + 360
        self.bank.advance(360)
        with patch.object(token_auth.time, 'time', return_value=future_epoch), \
             patch.object(type(tx), '_post_process') as post_process:
            self.Tx._cron_qr_ganadero_poll_pending()

        self.assertEqual(tx.state, 'done')
        self.assertEqual(tx.qr_ganadero_transaction_id, '654322')
        self.assertFalse(tx.qr_ganadero_event_log)
        post_process.assert_called_once()
        self.assertEqual(self._endpoint_calls('access'), 2)
        self.assertEqual(self._endpoint_calls('status'), 1)
