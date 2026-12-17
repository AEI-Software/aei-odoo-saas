# -*- coding: utf-8 -*-
"""Wire-level helpers of the simulated bank: response stand-in, JWT segments and a demo QR image."""

import base64
import json

import requests

# 1x1 transparent PNG: enough for the checkout to render something in demos.
PNG_B64 = (
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
)


def b64url(raw):
    """Encode bytes as unpadded URL-safe Base64 (one JWT segment)."""
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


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
