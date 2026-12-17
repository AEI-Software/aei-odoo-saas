# -*- coding: utf-8 -*-
"""Scheduled fallback that confirms pending Banco Ganadero QR payments (Point 5: /qrcode/status)."""

from datetime import timedelta

from odoo import api, fields, models

POLL_MAX_AGE_HOURS = 24
POLL_BATCH_SIZE = 50


class PaymentTransactionGanaderoCron(models.Model):
    """Check the QRs of the last 24 hours, the least recently checked first."""

    _inherit = 'payment.transaction'

    @api.model
    def _cron_qr_ganadero_poll_pending(self):
        """Check a bounded batch of pending QRs of enabled providers; each one is isolated from the rest."""
        since = fields.Datetime.now() - timedelta(hours=POLL_MAX_AGE_HOURS)
        pending = self.search(
            self._qr_ganadero_pending_domain(since),
            order='qr_ganadero_last_polled ASC NULLS FIRST, id ASC',
            limit=POLL_BATCH_SIZE,
        )
        for tx in pending:
            tx._qr_ganadero_poll_one()
