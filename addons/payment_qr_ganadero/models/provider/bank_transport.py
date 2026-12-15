# -*- coding: utf-8 -*-
"""Authenticated POST to the bank QR endpoints, with one token renewal on HTTP 401/500."""

import logging

import requests

from odoo import _, models
from odoo.exceptions import ValidationError

from . import bank_http_client

_logger = logging.getLogger(__name__)

_BASE_SERVICE_PATH = '/ws-servicio-codigo-qr-empresas/service/v1/qrcode'
# The bank answers 401 for an expired token and sometimes 500 for a rejected one.
_RENEW_TOKEN_STATUSES = (401, 500)


class PaymentProviderGanaderoTransport(models.Model):
    """Send JSON requests to Points 3, 4 and 5 and read the bank reply."""

    _inherit = 'payment.provider'

    def _qr_ganadero_post_with_jwt(self, sub_path, token, payload, raise_on_error=True):
        """POST to a QR endpoint; on HTTP 401/500 renew the token and retry exactly once."""
        self.ensure_one()
        response = self._qr_ganadero_post_once(sub_path, token, payload)
        if response is not None and response.status_code in _RENEW_TOKEN_STATUSES:
            _logger.info(
                'QR Banco Ganadero: %s respondió HTTP %s; se renueva el token y se reintenta una vez.',
                sub_path, response.status_code,
            )
            response = self._qr_ganadero_post_once(sub_path, self._qr_ganadero_renew_token(), payload)
        return self._qr_ganadero_read_reply(response, sub_path, raise_on_error)

    def _qr_ganadero_post_once(self, sub_path, token, payload):
        """Send one authenticated POST; return the response, or None when the bank is unreachable."""
        base_url = (self.qr_ganadero_base_url or '').rstrip('/')
        api_key = ''.join((self.qr_ganadero_api_key or '').split())
        headers = {
            'Authorization': f'Bearer {token}',
            'X-Api-Key': api_key,
            'Content-Type': 'application/json',
        }
        try:
            return bank_http_client.post_json(
                f'{base_url}{_BASE_SERVICE_PATH}{sub_path}',
                headers,
                payload,
                verify=bool(self.qr_ganadero_ssl_verify),
            )
        except requests.exceptions.RequestException as exc:
            _logger.error('QR Banco Ganadero: error HTTP en %s: %s', sub_path, type(exc).__name__)
            return None

    def _qr_ganadero_read_reply(self, response, sub_path, raise_on_error):
        """Return the JSON reply; failures raise ValidationError, or return {} when raise_on_error is off."""
        failure = None
        data = {}
        if response is None:
            failure = _('Error de comunicación con Banco Ganadero en %s.') % sub_path
        else:
            try:
                response.raise_for_status()
                data = response.json() if response.content else {}
            except requests.exceptions.RequestException as exc:
                _logger.error('QR Banco Ganadero: error HTTP en %s: %s', sub_path, type(exc).__name__)
                failure = _('Error de comunicación con Banco Ganadero en %s.') % sub_path
            except ValueError:
                _logger.warning('QR Banco Ganadero: %s devolvió una respuesta que no es JSON.', sub_path)
                failure = _('El Banco Ganadero devolvió una respuesta inesperada en %s.') % sub_path
        if failure:
            if raise_on_error:
                raise ValidationError(failure)
            return {}
        if raise_on_error and (data.get('result') or '').strip() != 'COD000':
            raise ValidationError(
                _('QR Banco Ganadero (%s): %s')
                % (data.get('result', 'ERR'), data.get('message', 'Error en servicio QR'))
            )
        return data
