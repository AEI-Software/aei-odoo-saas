# -*- coding: utf-8 -*-
"""Inbound authentication and HS256 JWT signing/verification (Points 6 and 8)."""

import base64
import hashlib
import hmac
import json
import logging
import re
import secrets
import time

from odoo import models

_logger = logging.getLogger(__name__)

_ALPHANUM_RE = re.compile(r'[A-Za-z0-9]{1,50}')
# Tolerated difference between our clock and the `iat` claim of a token we issued.
_CLOCK_SKEW_S = 60


def _b64url_encode(raw_bytes):
    """Encode bytes using URL-safe Base64 without padding per RFC 7515."""
    return base64.urlsafe_b64encode(raw_bytes).rstrip(b'=').decode('ascii')


def _b64url_decode(segment):
    """Decode a URL-safe Base64 segment with RFC 7515 padding restoration."""
    padded = segment + '=' * (-len(segment) % 4)
    return base64.urlsafe_b64decode(padded.encode('ascii'))


def _is_number(value):
    """Return True for int/float claims; a JSON boolean is not a number here."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _claims_are_valid(payload, now):
    """Return True when iat and exp are real numbers, iat is not in the future and exp has not passed."""
    iat, exp = payload.get('iat'), payload.get('exp')
    if not _is_number(iat) or not _is_number(exp):
        return False
    return iat <= now + _CLOCK_SKEW_S and now < exp


class PaymentProviderGanaderoInboundJwt(models.Model):
    """Implement Point 6 (/login) and Point 7 (/payments) business logic and JWT security."""

    _inherit = 'payment.provider'

    def _qr_ganadero_ensure_jwt_secret(self):
        """Ensure a cryptographically strong random JWT secret exists on the provider record."""
        for provider in self:
            if not provider.qr_ganadero_inbound_jwt_secret:
                provider.sudo().write({
                    'qr_ganadero_inbound_jwt_secret': secrets.token_hex(32),
                })

    def _qr_ganadero_issue_inbound_jwt(self, subject_user):
        """Issue an HS256-signed JWT with exp claim for Banco Ganadero (Point 6)."""
        self.ensure_one()
        self._qr_ganadero_ensure_jwt_secret()
        now = int(time.time())
        ttl = max(int(self.qr_ganadero_inbound_jwt_ttl or 3600), 60)
        header = {'alg': 'HS256', 'typ': 'JWT'}
        payload = {
            'sub': subject_user,
            'iat': now,
            'exp': now + ttl,
            'jti': secrets.token_hex(8),
        }
        signing_input = (
            f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))}."
            f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))}"
        )
        secret_bytes = self.qr_ganadero_inbound_jwt_secret.encode('utf-8')
        sig = hmac.new(secret_bytes, signing_input.encode('ascii'), hashlib.sha256).digest()
        return f'{signing_input}.{_b64url_encode(sig)}'

    def _qr_ganadero_verify_inbound_jwt(self, token):
        """Verify an HS256 JWT issued to Banco Ganadero; any malformed, forged or expired token returns False."""
        self.ensure_one()
        if not token or not isinstance(token, str) or not self.qr_ganadero_inbound_jwt_secret:
            return False
        parts = token.strip().split('.')
        if len(parts) != 3:
            return False
        try:
            header = json.loads(_b64url_decode(parts[0]).decode('utf-8'))
            payload = json.loads(_b64url_decode(parts[1]).decode('utf-8'))
            provided_sig = _b64url_decode(parts[2])
        except Exception:
            return False
        if not isinstance(header, dict) or not isinstance(payload, dict) or header.get('alg') != 'HS256':
            return False

        signing_input = f'{parts[0]}.{parts[1]}'.encode('ascii')
        secret_bytes = self.qr_ganadero_inbound_jwt_secret.encode('utf-8')
        expected_sig = hmac.new(secret_bytes, signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(provided_sig, expected_sig):
            return False
        return _claims_are_valid(payload, time.time())

    def _qr_ganadero_authenticate_bank(self, body):
        """Validate Point 6 (/login) credentials and return Point 8 response dict."""
        self.ensure_one()
        if not isinstance(body, dict):
            return {'result': 'COD001', 'message': 'Parámetros de entrada insuficientes', 'token': ''}

        user_name = body.get('userName')
        password = body.get('password')
        if not user_name or not password:
            return {'result': 'COD001', 'message': 'Parámetros de entrada insuficientes', 'token': ''}

        if not isinstance(user_name, str) or not isinstance(password, str):
            return {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido', 'token': ''}

        # Point 8: alphanumeric only, max 50 chars, no special characters
        if not _ALPHANUM_RE.fullmatch(user_name) or not _ALPHANUM_RE.fullmatch(password):
            return {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido', 'token': ''}

        expected_user = (self.qr_ganadero_bank_user or '').strip()
        expected_pass = (self.qr_ganadero_bank_password or '').strip()
        if not expected_user or not expected_pass:
            return {'result': 'COD003', 'message': 'Problemas de procesamiento, vuelva a intentar', 'token': ''}

        user_ok = hmac.compare_digest(user_name.encode('utf-8'), expected_user.encode('utf-8'))
        pass_ok = hmac.compare_digest(password.encode('utf-8'), expected_pass.encode('utf-8'))
        if not (user_ok and pass_ok):
            return {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido', 'token': ''}

        token = self._qr_ganadero_issue_inbound_jwt(user_name)
        return {
            'result': 'COD000',
            'message': 'Resultado satisfactorio',
            'token': token,
        }
