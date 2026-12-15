# -*- coding: utf-8 -*-
"""Outbound QR generation, status check, and daily transactions (Points 3, 4, and 5)."""

import base64
from datetime import datetime

from odoo import _, models
from odoo.exceptions import ValidationError

from .bank_formats import (
    default_expiration_date, demo_qr_id, is_valid_ddmmyyyy, sanitize_gloss, strip_image_prefix,
)

_MAX_AMOUNT_BOB = 69000.00

_DEMO_QR_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
  <rect width="200" height="200" fill="white" stroke="#ccc" stroke-width="1"/>
  <rect x="10" y="10" width="50" height="50" fill="none" stroke="#1a5235" stroke-width="6"/>
  <rect x="22" y="22" width="26" height="26" fill="#1a5235"/>
  <rect x="140" y="10" width="50" height="50" fill="none" stroke="#1a5235" stroke-width="6"/>
  <rect x="152" y="22" width="26" height="26" fill="#1a5235"/>
  <rect x="10" y="140" width="50" height="50" fill="none" stroke="#1a5235" stroke-width="6"/>
  <rect x="22" y="152" width="26" height="26" fill="#1a5235"/>
  <rect x="45" y="80" width="110" height="40" rx="4" fill="#1a5235"/>
  <text x="100" y="106" font-family="Arial,sans-serif" font-size="15" font-weight="bold"
        fill="white" text-anchor="middle">DEMO GANADERO</text>
</svg>"""
_DEMO_QR_B64 = base64.b64encode(_DEMO_QR_SVG.encode()).decode()


class PaymentProviderGanaderoQrRequests(models.Model):
    """Implement Points 3 (/collections), 4 (/transactions), and 5 (/status)."""

    _inherit = 'payment.provider'

    def _qr_ganadero_generate_qr(
        self, amount, currency_name, gloss, reference='', expiration_date=None, single_use=1
    ):
        """Generate a payment QR via Point 3 (/qrcode/collections) or return demo SVG in test mode."""
        self.ensure_one()
        numeric_amount, single_use_flag = self._qr_ganadero_validate_qr_request(
            amount, currency_name, expiration_date, single_use
        )
        if self.state == 'test':
            suffix = reference or datetime.now().strftime('%H%M%S')
            return {
                'result': 'COD000',
                'message': 'Modo Demo Banco Ganadero',
                'qrId': demo_qr_id(suffix),
                'qrImage': _DEMO_QR_B64,
            }

        token = self._qr_ganadero_get_token()
        # Point 8 requires all keys to be present in the JSON payload even if optional.
        api_key = ''.join((self.qr_ganadero_api_key or '').split())
        payload = {
            'accountReference': (self.qr_ganadero_account_ref or '').strip()[:20],
            'amount': numeric_amount,
            'currency': currency_name,
            'gloss': sanitize_gloss(gloss),
            'expirationDate': expiration_date or default_expiration_date(),
            'singleUse': single_use_flag,
            'userName': (self.qr_ganadero_username or '').strip()[:50],
            'apiKey': api_key,
        }
        reply = self._qr_ganadero_post_with_jwt('/collections', token, payload)
        return self._qr_ganadero_clean_qr_reply(reply)

    @staticmethod
    def _qr_ganadero_validate_qr_request(amount, currency_name, expiration_date, single_use):
        """Validate the Point 3 inputs and return (rounded amount, singleUse flag); fail before any HTTP call."""
        numeric_amount = round(float(amount), 2)
        if numeric_amount <= 0:
            raise ValidationError(_('QR Banco Ganadero: el monto debe ser mayor a cero.'))
        if currency_name not in ('BOB', 'USD'):
            raise ValidationError(
                _('QR Banco Ganadero: moneda %s no soportada (solo BOB o USD).') % currency_name
            )
        if currency_name == 'BOB' and numeric_amount > _MAX_AMOUNT_BOB:
            raise ValidationError(
                _('QR Banco Ganadero: el monto (%.2f Bs) supera el máximo permitido de 69.000,00 Bs.')
                % numeric_amount
            )
        if expiration_date and not is_valid_ddmmyyyy(expiration_date):
            raise ValidationError(_('QR Banco Ganadero: la fecha de vencimiento debe tener formato ddmmyyyy.'))
        try:
            single_use_flag = int(single_use)
        except (TypeError, ValueError):
            single_use_flag = None
        if single_use_flag not in (0, 1):
            raise ValidationError(_('QR Banco Ganadero: singleUse debe ser 0 o 1.'))
        return numeric_amount, single_use_flag

    @staticmethod
    def _qr_ganadero_clean_qr_reply(reply):
        """Return the bank reply with a bare base64 image; COD000 without qrId or image is an error."""
        qr_id = (reply.get('qrId') or '').strip()
        image = strip_image_prefix(reply.get('qrImage'))
        if not qr_id or not image:
            raise ValidationError(
                _('QR Banco Ganadero: el banco respondió COD000 sin qrId o sin imagen del QR.')
            )
        return dict(reply, qrId=qr_id, qrImage=image)

    def _qr_ganadero_get_status(self, qr_id):
        """Query order status by qrId via Point 5 (/qrcode/status)."""
        self.ensure_one()
        if self.state == 'test':
            return {
                'result': 'COD000',
                'message': 'Modo Demo',
                'orderState': 1,
                'payday': '',
                'payHour': '',
                'transactionNumber': 0,
            }
        token = self._qr_ganadero_get_token()
        api_key = ''.join((self.qr_ganadero_api_key or '').split())
        payload = {
            'qrId': (qr_id or '')[:20],
            'userName': (self.qr_ganadero_username or '').strip()[:50],
            'apiKey': api_key,
        }
        return self._qr_ganadero_post_with_jwt('/status', token, payload, raise_on_error=False)

    def _qr_ganadero_list_daily_transactions(self, start_date, end_date):
        """Query daily orders summary via Point 4 (/qrcode/transactions)."""
        self.ensure_one()
        if self.state == 'test':
            return {'result': 'COD000', 'message': 'Modo Demo', 'orders': []}
        token = self._qr_ganadero_get_token()
        api_key = ''.join((self.qr_ganadero_api_key or '').split())
        payload = {
            'userName': (self.qr_ganadero_username or '').strip()[:50],
            'startDate': start_date,
            'endDate': end_date,
            'apiKey': api_key,
        }
        return self._qr_ganadero_post_with_jwt('/transactions', token, payload)
