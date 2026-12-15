# -*- coding: utf-8 -*-
"""Point 7 (/payments): validate the bank notification and confirm the transaction exactly once."""

import logging
import re

from odoo import models

from .bank_formats import is_valid_ddmmyyyy

_logger = logging.getLogger(__name__)

_QR_ID_RE = re.compile(r'[A-Za-z0-9_-]{1,20}')
_TX_ID_RE = re.compile(r'[A-Za-z0-9]{1,12}')
_OK = {'result': 'COD000', 'message': 'Resultado satisfactorio'}
_MISSING = {'result': 'COD001', 'message': 'Parámetros de entrada insuficientes'}
_BAD_FORMAT = {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido'}
_FAILED = {'result': 'COD003', 'message': 'Problemas de procesamiento, vuelva a intentar'}


class PaymentProviderGanaderoInboundPayments(models.Model):
    """Process Point 7 notifications authenticated with the JWT issued in Point 6."""

    _inherit = 'payment.provider'

    @staticmethod
    def _qr_ganadero_bearer_token(auth_header):
        """Return the token of an `Authorization: Bearer <token>` header (scheme is case-insensitive)."""
        scheme, _separator, token = (auth_header or '').strip().partition(' ')
        return token.strip() if scheme.lower() == 'bearer' else ''

    def _qr_ganadero_process_bank_payment(self, auth_header, body):
        """Validate the JWT and payload of a Point 7 call; return (reply dict, HTTP status)."""
        self.ensure_one()
        token = self._qr_ganadero_bearer_token(auth_header)
        if not token or not self._qr_ganadero_verify_inbound_jwt(token):
            return dict(_BAD_FORMAT), 401
        if not isinstance(body, dict):
            return dict(_MISSING), 200

        qr_id, transaction_id, pay_date = (body.get(key) for key in ('qrId', 'transactionId', 'payDate'))
        if not qr_id or not transaction_id or not pay_date:
            return dict(_MISSING), 200
        qr_id, transaction_id, pay_date = (str(value).strip() for value in (qr_id, transaction_id, pay_date))
        if not (_QR_ID_RE.fullmatch(qr_id) and _TX_ID_RE.fullmatch(transaction_id) and is_valid_ddmmyyyy(pay_date)):
            return dict(_BAD_FORMAT), 200

        tx = self.env['payment.transaction'].sudo().search([
            ('qr_ganadero_qr_id', '=', qr_id),
            ('provider_code', '=', 'qr_ganadero'),
        ], limit=1)
        if not tx:
            return dict(_BAD_FORMAT), 200
        self._qr_ganadero_lock_transaction(tx)
        return self._qr_ganadero_confirm_locked(tx, qr_id, transaction_id, pay_date)

    def _qr_ganadero_lock_transaction(self, tx):
        """Lock the transaction row so two simultaneous notifications of the same payment run one after the other."""
        tx.flush_recordset()
        self.env.cr.execute('SELECT id FROM payment_transaction WHERE id = %s FOR UPDATE', (tx.id,))
        tx.invalidate_recordset()

    def _qr_ganadero_confirm_locked(self, tx, qr_id, bank_transaction_id, pay_date):
        """Confirm a locked transaction once; late or conflicting notifications never change a closed one."""
        if tx.state in ('cancel', 'error'):
            _logger.warning(
                'QR Banco Ganadero: notificación de pago ignorada: %s (qrId=%s) está en estado %s.',
                tx.reference, qr_id, tx.state,
            )
            return dict(_BAD_FORMAT), 200
        if tx.state == 'done':
            stored = tx.qr_ganadero_transaction_id
            if stored and stored != bank_transaction_id:
                _logger.warning(
                    'QR Banco Ganadero: qrId=%s ya estaba confirmado con transactionId=%s y el banco '
                    'reenvió transactionId=%s; se conserva el original.',
                    qr_id, stored, bank_transaction_id,
                )
            return dict(_OK), 200
        try:
            tx._handle_notification_data('qr_ganadero', {
                'qrId': qr_id,
                'transactionId': bank_transaction_id,
                'payDate': pay_date,
            })
        except Exception:
            _logger.exception('QR Banco Ganadero: error al procesar pago qrId=%s', qr_id)
            return dict(_FAILED), 200
        return dict(_OK), 200
