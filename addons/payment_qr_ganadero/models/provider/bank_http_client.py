# -*- coding: utf-8 -*-
"""Single HTTP entry point to the Banco Ganadero QR API: shared session and split timeouts."""

import threading

import requests

CONNECT_TIMEOUT_S = 3
READ_TIMEOUT_S = 8

_session = None
_session_lock = threading.Lock()


def get_session():
    """Return the process-wide Session so TLS connections to the bank are reused between calls.

    The bank API is stateless (no cookies), so sharing the session between worker threads is safe.
    """
    global _session
    if _session is None:
        with _session_lock:
            if _session is None:
                _session = requests.Session()
    return _session


def post_json(url, headers, payload, verify=True):
    """POST a JSON body with separate connect/read timeouts through the shared session."""
    return get_session().post(
        url,
        headers=headers,
        json=payload,
        timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        verify=verify,
    )
