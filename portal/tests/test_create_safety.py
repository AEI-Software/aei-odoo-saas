"""HU-12 E3: creating a tenant is serialized per name and leaves nothing behind when it fails."""
import pathlib
import sys
import unittest
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from k8s_utils import client as k8s  # noqa: E402
from routers import instances  # noqa: E402
from fake_postgres import FakePostgres  # noqa: E402


class TestCreateSafety(unittest.TestCase):
    """One creation per tenant name at a time, and a full cleanup on any failure."""

    def setUp(self):
        """Mount the router with a fake Postgres and a cluster that has no such tenant yet."""
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        self.client = TestClient(app, raise_server_exceptions=False)
        self.pg = FakePostgres()
        self.create_user = mock.Mock()
        self.drop_user = mock.Mock()
        self.delete_ns = mock.Mock()
        self.apply = mock.Mock()
        for target, value in (
            (instances, {"_pg_conn": mock.Mock(side_effect=lambda *a, **k: self.pg)}),
            (instances, {"_create_pg_user": self.create_user, "_drop_pg_user": self.drop_user}),
            (instances, {"delete_namespace": self.delete_ns, "apply_manifest": self.apply}),
            (instances, {"all_manifests": mock.Mock(return_value=[{"kind": "Namespace"}])}),
            (k8s, {"namespace_exists": mock.Mock(return_value=False)}),
        ):
            for name, fake in value.items():
                patcher = mock.patch.object(target, name, fake)
                patcher.start()
                self.addCleanup(patcher.stop)

    def _create(self):
        return self.client.post("/api/v1/instances", json={"tenant_id": "acme-srl"})

    def test_a_second_creation_of_the_same_name_gets_409_and_touches_nothing(self):
        self.pg.lock_granted = False
        self.assertEqual(self._create().status_code, 409)
        self.create_user.assert_not_called()
        self.apply.assert_not_called()

    def test_a_successful_creation_releases_the_lock_and_closes_the_connection(self):
        self.assertEqual(self._create().status_code, 202)
        self.assertTrue(any("pg_advisory_unlock" in s for s in self.pg.statements))
        self.assertTrue(self.pg.closed)

    def test_a_postgres_failure_drops_the_half_created_role_and_database(self):
        self.create_user.side_effect = RuntimeError("disk full")
        self.assertEqual(self._create().status_code, 500)
        self.drop_user.assert_called_once_with("odoo-acme-srl", "odoo_acme-srl")
        self.assertTrue(self.pg.closed)

    def test_a_manifest_failure_removes_namespace_role_and_database(self):
        self.apply.side_effect = RuntimeError("quota exceeded")
        self.assertEqual(self._create().status_code, 500)
        self.delete_ns.assert_called_once_with("odoo-acme-srl")
        self.drop_user.assert_called_once_with("odoo-acme-srl", "odoo_acme-srl")


if __name__ == "__main__":
    unittest.main()
