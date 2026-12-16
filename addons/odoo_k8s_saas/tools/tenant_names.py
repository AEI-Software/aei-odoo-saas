# -*- coding: utf-8 -*-
"""Rules that turn a company name into a safe tenant subdomain (HU-12).

Keep ``RESERVED_NAMES`` and ``RESERVED_PREFIXES`` identical to
``portal/k8s_utils/reserved.py``: a test compares both files. This module has no
Odoo imports so that the test (and the portal) can load it on its own.
"""

import re
import unicodedata

# Longest tenant id the portal accepts; the namespace is "odoo-<tenant>".
MAX_TENANT_LENGTH = 48
# Base used when a company name has no letters or digits at all.
FALLBACK_BASE = 'cliente'

# Names that would collide with platform namespaces (odoo-admin is production,
# odoo-stg is staging) or with public hostnames of the platform.
RESERVED_NAMES = frozenset({
    'admin', 'stg', 'staging', 'portal', 'www', 'api', 'app', 'mail', 'smtp', 'imap',
    'ftp', 'ns1', 'ns2', 'traefik', 'cloudflared', 'default', 'localhost', 'root',
    'saas', 'odoo', 'postgres', 'postgresql', 'db', 'grafana', 'prometheus',
    'monitoring', 'status', 'support', 'billing', 'aei', 'aeisoftware',
})
RESERVED_PREFIXES = ('kube-',)


def slugify(text):
    """Return ``text`` as lowercase ASCII letters and digits joined by single hyphens."""
    ascii_text = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', ascii_text.lower()).strip('-')


def is_reserved(name):
    """Return True when ``name`` may not be used as a customer subdomain."""
    lowered = (name or '').strip().lower()
    return lowered in RESERVED_NAMES or lowered.startswith(RESERVED_PREFIXES)


def _fit(base, suffix=''):
    """Join ``base`` and ``suffix`` with a hyphen without exceeding the length limit."""
    if not suffix:
        return base[:MAX_TENANT_LENGTH].rstrip('-')
    room = MAX_TENANT_LENGTH - len(suffix) - 1
    return f"{base[:room].rstrip('-')}-{suffix}"


def _candidates(base, suffix_hint):
    """Yield, in order of preference, the ids to try for ``base``."""
    yield _fit(base)
    hint = slugify(suffix_hint)
    if hint:
        yield _fit(base, hint)
    counter = 2
    while True:
        yield _fit(base, str(counter))
        counter += 1


def build_tenant_id(company_name, is_taken, suffix_hint=''):
    """Return the first free, non-reserved tenant id for ``company_name``.

    ``is_taken`` is a callable that says whether an id is already in use.
    The plain name is preferred; on collision ``suffix_hint`` (for example the
    subscription code) is tried, then ``-2``, ``-3``...
    """
    base = slugify(company_name) or FALLBACK_BASE
    for candidate in _candidates(base, suffix_hint):
        if len(candidate) >= 2 and not is_reserved(candidate) and not is_taken(candidate):
            return candidate
