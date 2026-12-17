# -*- coding: utf-8 -*-
"""Safe status check of a pending QR (Point 5), shared by the scheduled job and the browser route.

Order of work for one transaction, so no database lock is held while the bank answers:
claim the check (atomic, 10 s throttle in UTC) -> commit -> ask the bank -> apply the answer
inside a savepoint -> commit.
"""

import logging

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.modules import module

_logger = logging.getLogger(__name__)

POLL_INTERVAL_S = 10
EVENT_LOG_LINES = 20
_ORDER_PENDING, _ORDER_PAID, _ORDER_CANCELLED = 1, 2, 3
_OPEN_STATES = ('draft', 'pending')


class PaymentTransactionGanaderoStatusSync(models.Model):
    """Claim, ask, apply and record the outcome of one Point 5 check."""

    _inherit = 'payment.transaction'

    qr_ganadero_event_log = fields.Text(
        string='Eventos de consulta al banco',
        copy=False,
        readonly=True,
        help='Respuestas inesperadas o fallos de comunicación al consultar el estado del QR (últimas líneas).',
    )

    def _qr_ganadero_claim_poll(self):
        """Atomically reserve the next check; False when one ran in the last 10 seconds (UTC, in SQL)."""
        self.ensure_one()
        self.flush_recordset(['qr_ganadero_last_polled'])
        self.env.cr.execute(
            """
            UPDATE payment_transaction
               SET qr_ganadero_last_polled = (clock_timestamp() AT TIME ZONE 'UTC')
             WHERE id = %s
               AND (qr_ganadero_last_polled IS NULL
                    OR qr_ganadero_last_polled < (clock_timestamp() AT TIME ZONE 'UTC') - %s * interval '1 second')
         RETURNING id
            """,
            (self.id, POLL_INTERVAL_S),
        )
        claimed = bool(self.env.cr.fetchone())
        self.invalidate_recordset(['qr_ganadero_last_polled'])
        return claimed

    def _qr_ganadero_poll_one(self):
        """Run one full check; return True when the bank was asked. Never raises."""
        self.ensure_one()
        if not self.qr_ganadero_qr_id or not self._qr_ganadero_claim_poll():
            return False
        self._qr_ganadero_release_row_lock()  # the claim's row lock must not live through the HTTP call
        try:
            reply = self.provider_id._qr_ganadero_get_status(self.qr_ganadero_qr_id)
        except ValidationError as exc:
            reply = {}
            _logger.warning('QR Banco Ganadero: no se pudo consultar ref=%s: %s', self.reference, exc.args[0])
        try:
            with self.env.cr.savepoint():
                self._qr_ganadero_apply_status(reply)
        except Exception:  # noqa: BLE001 - one broken transaction must not stop the others
            _logger.exception('QR Banco Ganadero: error al aplicar el estado de ref=%s', self.reference)
            self._qr_ganadero_log_event('Error interno al procesar la respuesta del banco')
        self._qr_ganadero_release_row_lock()
        return True

    def _qr_ganadero_release_row_lock(self):
        """Commit so no row lock is held; Odoo's test cursor forbids commits, so tests skip it."""
        if not (module.current_test or self.env.registry.in_test_mode()):
            self.env.cr.commit()

    def _qr_ganadero_apply_status(self, reply):
        """Translate the bank's answer into a transaction change; unexpected answers are recorded."""
        self.ensure_one()
        self.provider_id._qr_ganadero_lock_transaction(self)
        if self.state not in _OPEN_STATES:
            return 'closed'
        if not isinstance(reply, dict) or not reply:
            return self._qr_ganadero_unexpected('El banco no devolvió respuesta (sin respuesta)')
        result = str(reply.get('result') or '').strip()
        if result != 'COD000':
            return self._qr_ganadero_unexpected(
                f'El banco respondió {result or "sin código"}: {reply.get("message") or "sin mensaje"}'
            )
        try:
            order_state = int(reply.get('orderState'))
        except (TypeError, ValueError):
            order_state = None
        if order_state == _ORDER_PENDING:
            return 'pending'
        if order_state == _ORDER_CANCELLED:
            self._set_canceled()
            return 'cancelled'
        if order_state == _ORDER_PAID:
            return self._qr_ganadero_confirm_paid(reply)
        return self._qr_ganadero_unexpected(f'orderState inesperado: {reply.get("orderState")!r}')

    def _qr_ganadero_confirm_paid(self, reply):
        """Mark as paid like the bank's own notification and finish order and invoice right away."""
        self._handle_notification_data('qr_ganadero', {
            'qrId': self.qr_ganadero_qr_id,
            'transactionId': str(reply.get('transactionNumber') or '').strip(),
            'payDate': str(reply.get('payday') or '').strip(),
        })
        try:
            with self.env.cr.savepoint():
                self._post_process()
        except Exception:  # noqa: BLE001 - Odoo's post-processing cron will retry
            _logger.exception('QR Banco Ganadero: post-proceso diferido al cron ref=%s', self.reference)
        return 'paid'

    def _qr_ganadero_unexpected(self, message):
        """Record an unexpected answer on the transaction and in the server log; keep it pending."""
        _logger.warning('QR Banco Ganadero: ref=%s: %s', self.reference, message)
        self._qr_ganadero_log_event(message)
        return 'unexpected'

    def _qr_ganadero_log_event(self, message):
        """Append a timestamped line to the transaction's event log (last lines, no repeats)."""
        self.ensure_one()
        lines = (self.qr_ganadero_event_log or '').splitlines()
        if lines and lines[-1].endswith(f' — {message}'):
            return
        stamp = fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        lines.append(f'{stamp} UTC — {message}')
        self.sudo().write({'qr_ganadero_event_log': '\n'.join(lines[-EVENT_LOG_LINES:])})

    @api.model
    def _qr_ganadero_pending_domain(self, since):
        """Domain of the QRs the scheduled job must check."""
        return [
            ('provider_code', '=', 'qr_ganadero'),
            ('provider_id.state', '=', 'enabled'),
            ('state', 'in', list(_OPEN_STATES)),
            ('create_date', '>=', since),
            ('qr_ganadero_qr_id', '!=', False),
        ]
