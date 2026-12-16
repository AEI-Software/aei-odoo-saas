"""HU-12 E3: the per-tenant lock is a Postgres advisory lock, so it also works across portal replicas."""
import pathlib
import sys
import unittest

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from k8s_utils.tenant_lock import TenantBusy, tenant_lock  # noqa: E402
from fake_postgres import FakePostgres  # noqa: E402


class TestTenantLock(unittest.TestCase):
    """Granted, busy and released-on-error behaviors."""

    def test_the_same_tenant_always_maps_to_the_same_lock_key(self):
        first, second = FakePostgres(), FakePostgres()
        for pg in (first, second):
            with tenant_lock("acme", lambda pg=pg: pg):
                pass
        self.assertEqual(first.params[0], second.params[0])

    def test_a_busy_tenant_raises_and_the_connection_is_closed(self):
        pg = FakePostgres(lock_granted=False)
        with self.assertRaises(TenantBusy), tenant_lock("acme", lambda: pg):
            self.fail("the body must not run")
        self.assertTrue(pg.closed)

    def test_the_lock_is_released_even_when_the_body_fails(self):
        pg = FakePostgres()
        with self.assertRaises(ValueError), tenant_lock("acme", lambda: pg):
            raise ValueError("boom")
        self.assertTrue(any("pg_advisory_unlock" in s for s in pg.statements))
        self.assertTrue(pg.closed)


if __name__ == "__main__":
    unittest.main()
