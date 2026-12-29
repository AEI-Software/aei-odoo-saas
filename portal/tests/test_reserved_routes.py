"""HU-12 E1 / HU-16: every tenant route answers 422 for reserved or invalid names."""
import pathlib
import sys
import unittest
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from routers import instances  # noqa: E402

TENANT_ROUTES = [
    ("get", "/api/v1/instances/{t}", None),
    ("delete", "/api/v1/instances/{t}", None),
    ("post", "/api/v1/instances/{t}/stop", None),
    ("post", "/api/v1/instances/{t}/start", None),
    ("patch", "/api/v1/instances/{t}/upgrade", {"plan": "pro"}),
    ("get", "/api/v1/instances/check/{t}", None),
    ("get", "/api/v1/instances/{t}/config", None),
    ("put", "/api/v1/instances/{t}/config", {"odoo_conf": "workers = 2\n"}),
    ("patch", "/api/v1/instances/{t}/config", {"odoo_conf": "workers = 2\n"}),
    ("get", "/api/v1/instances/{t}/logs", None),
    ("get", "/api/v1/instances/{t}/backup", None),
    ("post", "/api/v1/instances", {"tenant_id": "{t}"}),
]


class TestReservedRoutes(unittest.TestCase):
    """A reserved or malformed tenant_id never reaches Kubernetes or Postgres."""

    def setUp(self):
        """Mount the router on a bare app and make any cluster call fail the test."""
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        self.client = TestClient(app, raise_server_exceptions=False)
        boom = mock.Mock(side_effect=AssertionError("the cluster must not be touched"))
        patches = [
            mock.patch.object(instances, name, boom)
            for name in ("delete_namespace", "get_deployment_status", "apply_manifest", "_create_pg_user")
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def _call(self, method, path, body, tenant):
        url = path.format(t=tenant)
        payload = {k: v.format(t=tenant) for k, v in body.items()} if body else None
        return getattr(self.client, method)(url, json=payload) if payload else getattr(self.client, method)(url)

    def test_reserved_names_get_422_on_every_route(self):
        for tenant in ("admin", "stg", "kube-system"):
            for method, path, body in TENANT_ROUTES:
                with self.subTest(tenant=tenant, route=f"{method} {path}"):
                    self.assertEqual(self._call(method, path, body, tenant).status_code, 422)

    def test_invalid_slugs_get_422_on_every_route(self):
        invalid_slugs = ("a", "UPPER", "bad_slug", "bad;id", "-leading", "trailing-", "a" * 49)
        for tenant in invalid_slugs:
            for method, path, body in TENANT_ROUTES:
                with self.subTest(tenant=tenant, route=f"{method} {path}"):
                    self.assertEqual(self._call(method, path, body, tenant).status_code, 422)


if __name__ == "__main__":
    unittest.main()
