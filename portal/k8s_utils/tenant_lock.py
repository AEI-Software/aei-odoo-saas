"""One creation per tenant name at a time, across every portal replica (HU-12).

A Postgres session-level advisory lock is used instead of a Python lock because the
portal can run several replicas. The lock disappears with its connection, so a crashed
request can never leave a tenant name blocked.
"""
import zlib
from contextlib import contextmanager


class TenantBusy(Exception):
    """Another request is already creating or removing this tenant."""


def _lock_key(tenant_id: str) -> int:
    """Return a stable 32-bit key for ``tenant_id`` (advisory locks take integers)."""
    return zlib.crc32(f"aei-tenant:{tenant_id}".encode())


@contextmanager
def tenant_lock(tenant_id: str, connect):
    """Hold the advisory lock of ``tenant_id`` or raise :class:`TenantBusy` at once.

    ``connect`` opens a Postgres connection; it is closed on exit, which also frees the lock.
    """
    conn = connect()
    conn.autocommit = True
    key = _lock_key(tenant_id)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_try_advisory_lock(%s)", (key,))
            if not cur.fetchone()[0]:
                raise TenantBusy(tenant_id)
        try:
            yield
        finally:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_unlock(%s)", (key,))
    finally:
        conn.close()
