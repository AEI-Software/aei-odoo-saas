# -*- coding: utf-8 -*-
"""Frontend status polling controller with PostgreSQL throttle."""

import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class QrGanaderoStatusPollingController(http.Controller):
    """Return transaction state to the browser and poll Point 5 (/status) as fallback."""

    @http.route(
        '/payment/qr_ganadero/status',
        type='json',
        auth='public',
        methods=['POST'],
    )
    def check_status(self, reference=None, access_token=None, **kwargs):
        """Return current transaction state; query Banco Ganadero at most once every 10s.

        Only the payment's owner or the holder of its signed token gets an answer;
        every other caller receives the same generic error (HU-11B).
        """
        tx = request.env['payment.transaction']._qr_ganadero_find_authorized(
            reference, access_token, request.env.user,
        )
        if not tx:
            return {'state': 'error', 'message': 'not available'}

        if tx.state in ('done', 'cancel', 'error'):
            if tx.state == 'done' and not tx.is_post_processed:
                self._post_process_safely(tx)
            return {
                'state': tx.state,
                'reference': tx.reference,
                'landing_route': tx.landing_route or '/payment/status',
            }

        if tx.provider_id.state == 'test':
            return {
                'state': tx.state,
                'reference': tx.reference,
                'is_demo': tx.provider_id._qr_ganadero_simulation_allowed(),
                'landing_route': tx.landing_route or '/payment/status',
            }

        self._poll_bank_if_due(tx)
        tx.invalidate_recordset()
        return {
            'state': tx.state,
            'reference': tx.reference,
            'landing_route': tx.landing_route or '/payment/status',
        }

    def _post_process_safely(self, tx):
        """Finish a bank-confirmed payment (order, invoice) right away, like Odoo's own poll.

        Without this the sale order waits for the post-processing cron. A failure is logged
        and left to that cron, so the browser still learns that the payment is done.
        """
        try:
            tx._post_process()
        except Exception:
            _logger.exception('QR Banco Ganadero: post-proceso diferido al cron ref=%s', tx.reference)

    def _poll_bank_if_due(self, tx):
        """Ask the bank at most once every 10 s per transaction, holding no database lock meanwhile."""
        tx._qr_ganadero_poll_one()
