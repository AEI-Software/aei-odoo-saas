# -*- coding: utf-8 -*-
"""Inbound endpoints exposed to Banco Ganadero (Point 6 /login and Point 7 /payments)."""

import json
import logging

from odoo import http
from odoo.http import request

from .bank_rate_limit import LIMITERS

_logger = logging.getLogger(__name__)

_TOO_MANY = {'result': 'COD003', 'message': 'Demasiados intentos, vuelva a intentar más tarde'}


class QrGanaderoBankWebhookController(http.Controller):
    """Implement server-to-server endpoints required by Banco Ganadero QR v1.17.4."""

    @staticmethod
    def _json_response(payload, status=200):
        """Return a raw application/json HTTP response without Odoo JSON-RPC wrapping."""
        return request.make_response(
            json.dumps(payload),
            status=status,
            headers=[('Content-Type', 'application/json')],
        )

    @staticmethod
    def _find_provider():
        """Return the enabled QR Banco Ganadero provider; demo (test) mode never accepts the bank."""
        return request.env['payment.provider'].sudo().search(
            [('code', '=', 'qr_ganadero'), ('state', '=', 'enabled')],
            limit=1,
        )

    @staticmethod
    def _client_ip():
        """Return the caller address (Odoo already resolves proxy headers in proxy_mode)."""
        return request.httprequest.remote_addr or 'unknown'

    def _throttled(self, endpoint, extra=None):
        """Return a 429 response when the caller exceeded the attempts for `endpoint`, else None."""
        ip = self._client_ip()
        if LIMITERS[endpoint].allow(ip):
            return None
        _logger.warning('QR Banco Ganadero: /%s bloqueado por límite de intentos (ip=%s)', endpoint, ip)
        return self._json_response(dict(_TOO_MANY, **(extra or {})), status=429)

    @http.route(
        '/payment/qr_ganadero/login',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
        save_session=False,
    )
    def bank_login(self, **kwargs):
        """Point 6: Authenticate Banco Ganadero and return an HS256 JWT token."""
        throttled = self._throttled('login', {'token': ''})
        if throttled:
            return throttled
        provider = self._find_provider()
        if not provider:
            _logger.warning('QR Banco Ganadero: /login recibido sin proveedor habilitado (ip=%s)', self._client_ip())
            return self._json_response(
                {'result': 'COD003', 'message': 'Problemas de procesamiento, vuelva a intentar', 'token': ''},
                status=200,
            )
        try:
            body = json.loads(request.httprequest.get_data(as_text=True) or '{}')
        except ValueError:
            return self._json_response(
                {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido', 'token': ''},
                status=200,
            )

        res = provider._qr_ganadero_authenticate_bank(body)
        if res.get('result') != 'COD000':
            _logger.warning('QR Banco Ganadero: /login rechazado (%s) ip=%s', res.get('result'), self._client_ip())
        return self._json_response(res, status=200)

    @http.route(
        '/payment/qr_ganadero/payments',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
        save_session=False,
    )
    def bank_payments(self, **kwargs):
        """Point 7: Receive payment confirmation from Banco Ganadero with Bearer JWT."""
        throttled = self._throttled('payments')
        if throttled:
            return throttled
        provider = self._find_provider()
        if not provider:
            _logger.warning('QR Banco Ganadero: /payments recibido sin proveedor habilitado (ip=%s)', self._client_ip())
            return self._json_response(
                {'result': 'COD003', 'message': 'Problemas de procesamiento, vuelva a intentar'},
                status=200,
            )
        try:
            body = json.loads(request.httprequest.get_data(as_text=True) or '{}')
        except ValueError:
            return self._json_response(
                {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido'},
                status=200,
            )

        auth_header = request.httprequest.headers.get('Authorization', '')
        res, status_code = provider._qr_ganadero_process_bank_payment(auth_header, body)
        if status_code != 200 or res.get('result') != 'COD000':
            _logger.warning(
                'QR Banco Ganadero: /payments rechazado (%s, HTTP %s) ip=%s',
                res.get('result'), status_code, self._client_ip(),
            )
        return self._json_response(res, status=status_code)
