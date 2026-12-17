# -*- coding: utf-8 -*-
"""Pure helpers for Banco Ganadero payloads: gloss, dates, QR images, demo ids and token expiry.

Nothing here touches the database or the network, so every rule is unit-tested in isolation.
"""

import base64
import hashlib
import json
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BOLIVIA_TZ = ZoneInfo('America/La_Paz')
GLOSS_MAX_LENGTH = 60
GLOSS_FALLBACK = 'Pago AEI'
QR_ID_MAX_LENGTH = 20
# The bank token lasts 5 minutes; used when its exp claim cannot be read.
TOKEN_FALLBACK_TTL_S = 300

_NOT_GLOSS_CHARS = re.compile(r'[^A-Za-z0-9 ]+')
_DATA_URI_PREFIX = re.compile(r'^\s*data:[^,]*,', re.IGNORECASE)


def sanitize_gloss(text):
    """Return the gloss with only letters, digits and single spaces (a hyphen makes the bank answer HTTP 500)."""
    ascii_text = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode('ascii')
    words = _NOT_GLOSS_CHARS.sub(' ', ascii_text).split()
    return ' '.join(words)[:GLOSS_MAX_LENGTH].strip() or GLOSS_FALLBACK


def is_valid_ddmmyyyy(value):
    """Return True when value is an 8-digit calendar date written as ddmmyyyy."""
    if not isinstance(value, str) or len(value) != 8 or not value.isdigit():
        return False
    try:
        datetime.strptime(value, '%d%m%Y')
    except ValueError:
        return False
    return True


def default_expiration_date(now_utc=None):
    """Return tomorrow's date in Bolivia (ddmmyyyy); the server clock runs on UTC, 4 hours ahead."""
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now.astimezone(BOLIVIA_TZ) + timedelta(days=1)).strftime('%d%m%Y')


def strip_image_prefix(value):
    """Return the bare base64 of a QR image, dropping any 'data:<mime>;base64,' prefix."""
    return _DATA_URI_PREFIX.sub('', (value or '').strip(), count=1).strip()


def demo_qr_id(suffix):
    """Return a demo qrId (max 20 chars) that stays unique even for long references."""
    candidate = f'TEST-{suffix}'
    if len(candidate) <= QR_ID_MAX_LENGTH:
        return candidate
    return 'TEST-' + hashlib.sha256(candidate.encode()).hexdigest()[:QR_ID_MAX_LENGTH - 5]


def token_expiry(token, now=None):
    """Return the epoch when the bank JWT expires (its exp claim), or a short fallback when unreadable."""
    now = time.time() if now is None else now
    try:
        segment = token.split('.')[1]
        payload = json.loads(base64.urlsafe_b64decode(segment + '=' * (-len(segment) % 4)))
        exp = payload.get('exp')
    except (IndexError, ValueError, AttributeError, TypeError):
        exp = None
    if isinstance(exp, (int, float)) and not isinstance(exp, bool):
        return float(exp)
    return now + TOKEN_FALLBACK_TTL_S
