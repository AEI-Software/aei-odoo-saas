# -*- coding: utf-8 -*-
"""Wire-level helpers of the simulated bank: response stand-in, JWT segments and a demo QR image."""

import base64
import json
from datetime import datetime, timedelta

import requests

from ..provider.bank_formats import BOLIVIA_TZ

# 1x1 transparent PNG: enough for the checkout to render something in demos.
PNG_B64 = (
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
)


def b64url(raw):
    """Encode bytes as unpadded URL-safe Base64 (one JWT segment)."""
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def bolivia_date(epoch, days_delta=0):
    """Format an epoch timestamp (optionally shifted by days) as Bolivia ddmmyyyy."""
    moment = datetime.fromtimestamp(epoch, BOLIVIA_TZ) + timedelta(days=days_delta)
    return moment.strftime('%d%m%Y')


def issue_sim_token(exp, jti):
    """Build an unsigned demo JWT with the given expiration epoch and token id."""
    header = b64url(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode())
    claims = b64url(json.dumps({'exp': int(exp), 'jti': jti}).encode())
    return f'{header}.{claims}.{b64url(b"simulated")}'


def is_date_past(expiration_ddmmyyyy, today_ddmmyyyy):
    """Return True when the Bolivia calendar date ``today`` is strictly after ``expiration``."""
    if not (expiration_ddmmyyyy and today_ddmmyyyy):
        return False
    return datetime.strptime(today_ddmmyyyy, '%d%m%Y').date() > datetime.strptime(
        expiration_ddmmyyyy, '%d%m%Y'
    ).date()


class SimulatedReply:
    """Minimal stand-in for requests.Response."""

    def __init__(self, status_code, body):
        """Keep the status code and the JSON body."""
        self.status_code = status_code
        self._body = body
        self.content = json.dumps(body).encode()

    def json(self):
        """Return the JSON body."""
        return self._body

    def raise_for_status(self):
        """Raise HTTPError for 4xx/5xx like requests does."""
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f'{self.status_code} simulated', response=self)
