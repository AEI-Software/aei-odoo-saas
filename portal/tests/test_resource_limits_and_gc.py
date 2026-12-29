"""HU-18: plan DB/memory/time limits, PostgreSQL CONNECTION LIMIT, and GC delete safety."""
import pathlib
import sys
import unittest
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from fake_postgres import FakePostgres  # noqa: E402
from k8s_utils import client as k8s_client  # noqa: E402
from k8s_utils import manifests  # noqa: E402
from routers import gc, instances  # noqa: E402

EXPECTED_PLAN_LIMITS = {
    "starter": {
        "workers": 2,
        "cron_threads": 1,
        "db_maxconn": 8,
        "pg_conn_limit": 16,
        "limit_memory_soft": 536870912,
        "limit_memory_hard": 786432000,
        "limit_time_cpu": 120,
        "limit_time_real": 240,
    },
    "pro": {
        "workers": 4,
        "cron_threads": 1,
        "db_maxconn": 12,
        "pg_conn_limit": 32,
        "limit_memory_soft": 805306368,
        "limit_memory_hard": 1073741824,
        "limit_time_cpu": 120,
        "limit_time_real": 240,
    },
    "enterprise": {
        "workers": 8,
        "cron_threads": 1,
        "db_maxconn": 16,
        "pg_conn_limit": 48,
        "limit_memory_soft": 1073741824,
        "limit_memory_hard": 1610612736,
        "limit_time_cpu": 180,
        "limit_time_real": 360,
    },
}


class TestPlanResourcesAndOdooConf(unittest.TestCase):
    """PLAN_RESOURCES and odoo_conf_secret_manifest enforce per-plan DB and memory caps."""

    def test_plan_resources_define_expected_limits(self):
        for plan, expected in EXPECTED_PLAN_LIMITS.items():
            with self.subTest(plan=plan):
                actual = manifests.PLAN_RESOURCES[plan]
                for key, value in expected.items():
                    self.assertEqual(actual.get(key), value, f"{plan}.{key}")

    def test_odoo_conf_secret_manifest_renders_limits_for_each_plan(self):
        for plan, expected in EXPECTED_PLAN_LIMITS.items():
            with self.subTest(plan=plan):
                secret = manifests.odoo_conf_secret_manifest(
                    tenant_id="acme",
                    db_password="db-pw",
                    admin_password="admin-pw",
                    plan=plan,
                )
                conf = secret["stringData"]["odoo.conf"]
                self.assertIn(f"workers = {expected['workers']}", conf)
                self.assertIn(f"max_cron_threads = {expected['cron_threads']}", conf)
                self.assertIn(f"db_maxconn = {expected['db_maxconn']}", conf)
                self.assertIn(f"limit_memory_soft = {expected['limit_memory_soft']}", conf)
                self.assertIn(f"limit_memory_hard = {expected['limit_memory_hard']}", conf)
                self.assertIn(f"limit_time_cpu = {expected['limit_time_cpu']}", conf)
                self.assertIn(f"limit_time_real = {expected['limit_time_real']}", conf)


class TestPgConnectionLimits(unittest.TestCase):
    """Role and database CONNECTION LIMIT are applied on create and updated on upgrade."""

    def _make_fake_pg(self, fetchone_values):
        executed = []
        fake_cur = mock.MagicMock()
        fake_cur.fetchone.side_effect = fetchone_values
        fake_cur.execute.side_effect = lambda q, params=None: executed.append((str(q), params))
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value.__enter__.return_value = fake_cur
        return fake_conn, executed

    def test_create_pg_user_sets_connection_limit_on_new_role_and_database(self):
        fake_conn, executed = self._make_fake_pg([None, None])
        with mock.patch.object(instances, "_pg_admin_conn", return_value=fake_conn):
            instances._create_pg_user("odoo-acme", "pw-123", "odoo_acme", conn_limit=32)

        role_calls = [c for c in executed if "CREATE ROLE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        db_calls = [c for c in executed if "ALTER DATABASE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        self.assertEqual(len(role_calls), 1)
        self.assertEqual(role_calls[0][1], ("pw-123", 32))
        self.assertEqual(len(db_calls), 1)
        self.assertEqual(db_calls[0][1], (32,))

    def test_create_pg_user_updates_connection_limit_on_existing_role_and_database(self):
        fake_conn, executed = self._make_fake_pg([(1,), (1,)])
        with mock.patch.object(instances, "_pg_admin_conn", return_value=fake_conn):
            instances._create_pg_user("odoo-acme", "pw-456", "odoo_acme", conn_limit=48)

        role_calls = [c for c in executed if "ALTER ROLE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        db_calls = [c for c in executed if "ALTER DATABASE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        self.assertEqual(len(role_calls), 1)
        self.assertEqual(role_calls[0][1], ("pw-456", 48))
        self.assertEqual(len(db_calls), 1)
        self.assertEqual(db_calls[0][1], (48,))

    def test_update_pg_conn_limit_updates_role_and_database(self):
        fake_conn, executed = self._make_fake_pg([])
        with mock.patch.object(instances, "_pg_admin_conn", return_value=fake_conn):
            instances._update_pg_conn_limit("odoo-acme", "odoo_acme", 48)

        role_calls = [c for c in executed if "ALTER ROLE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        db_calls = [c for c in executed if "ALTER DATABASE" in c[0] and "CONNECTION LIMIT %s" in c[0]]
        self.assertEqual(len(role_calls), 1)
        self.assertEqual(role_calls[0][1], (48,))
        self.assertEqual(len(db_calls), 1)
        self.assertEqual(db_calls[0][1], (48,))

    def test_invalid_conn_limit_raises_value_error_without_touching_pg(self):
        fake_conn = mock.MagicMock()
        with mock.patch.object(instances, "_pg_admin_conn", return_value=fake_conn) as pg_mock:
            for bad_limit in (0, -5, True, "16"):
                with self.subTest(bad_limit=bad_limit):
                    with self.assertRaises(ValueError):
                        instances._create_pg_user("odoo-acme", "pw", "odoo_acme", conn_limit=bad_limit)
                    with self.assertRaises(ValueError):
                        instances._update_pg_conn_limit("odoo-acme", "odoo_acme", bad_limit)
        pg_mock.assert_not_called()

    def test_create_instance_passes_plan_conn_limit_to_pg_setup(self):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        client = TestClient(app, raise_server_exceptions=False)
        for plan, expected in EXPECTED_PLAN_LIMITS.items():
            with self.subTest(plan=plan):
                pg = FakePostgres()
                create_user = mock.Mock()
                with mock.patch.object(instances, "_pg_conn", return_value=pg), \
                        mock.patch.object(instances, "_create_pg_user", create_user), \
                        mock.patch.object(instances, "apply_manifest"), \
                        mock.patch.object(instances, "all_manifests", return_value=[{"kind": "Namespace"}]), \
                        mock.patch.object(k8s_client, "namespace_exists", return_value=False):
                    resp = client.post("/api/v1/instances", json={"tenant_id": "acme-srl", "plan": plan})
                self.assertEqual(resp.status_code, 202)
                self.assertEqual(create_user.call_args.kwargs.get("conn_limit"), expected["pg_conn_limit"])


class TestUpgradeUpdatesAllLimits(unittest.TestCase):
    """PATCH /upgrade updates odoo.conf limits and PostgreSQL CONNECTION LIMIT."""

    def _upgrade(self, initial_conf: str, plan: str):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        client = TestClient(app, raise_server_exceptions=False)
        patch_secret = mock.Mock()
        update_limit = mock.Mock()
        fake_apps = mock.Mock()
        restart = mock.Mock()

        with mock.patch.object(k8s_client, "namespace_exists", return_value=True), \
                mock.patch.object(k8s_client, "read_tenant_odoo_conf", return_value=({"odoo.conf": initial_conf}, "secret")), \
                mock.patch.object(k8s_client, "patch_namespaced_secret_data", patch_secret), \
                mock.patch.object(k8s_client, "_load_config"), \
                mock.patch.object(k8s_client, "_apps", return_value=fake_apps), \
                mock.patch.object(k8s_client, "restart_deployment", restart), \
                mock.patch.object(instances, "_update_pg_conn_limit", update_limit):
            resp = client.patch("/api/v1/instances/acme/upgrade", json={"plan": plan})
        return resp, patch_secret, update_limit, restart

    def test_upgrade_updates_existing_limits_and_pg_conn_limit(self):
        starter_conf = (
            "[options]\n"
            "workers = 2\n"
            "max_cron_threads = 1\n"
            "db_maxconn = 8\n"
            "limit_memory_soft = 536870912\n"
            "limit_memory_hard = 786432000\n"
            "limit_time_cpu = 120\n"
            "limit_time_real = 240\n"
        )
        expected = EXPECTED_PLAN_LIMITS["enterprise"]
        resp, patch_secret, update_limit, restart = self._upgrade(starter_conf, "enterprise")

        self.assertEqual(resp.status_code, 200)
        patched_conf = patch_secret.call_args.args[2]["odoo.conf"]
        for key in (
            "workers",
            "max_cron_threads",
            "db_maxconn",
            "limit_memory_soft",
            "limit_memory_hard",
            "limit_time_cpu",
            "limit_time_real",
        ):
            expected_key = "cron_threads" if key == "max_cron_threads" else key
            self.assertIn(f"{key} = {expected[expected_key]}", patched_conf)
        update_limit.assert_called_once_with("odoo-acme", "odoo_acme", expected["pg_conn_limit"])
        restart.assert_called_once_with("odoo-acme", "odoo")

    def test_upgrade_adds_missing_limit_keys_to_legacy_odoo_conf(self):
        legacy_conf = "[options]\nworkers = 2\nmax_cron_threads = 1\nproxy_mode = True\n"
        expected = EXPECTED_PLAN_LIMITS["pro"]
        resp, patch_secret, update_limit, restart = self._upgrade(legacy_conf, "pro")

        self.assertEqual(resp.status_code, 200)
        patched_conf = patch_secret.call_args.args[2]["odoo.conf"]
        self.assertIn(f"db_maxconn = {expected['db_maxconn']}", patched_conf)
        self.assertIn(f"limit_memory_soft = {expected['limit_memory_soft']}", patched_conf)
        self.assertIn(f"limit_memory_hard = {expected['limit_memory_hard']}", patched_conf)
        self.assertIn(f"limit_time_cpu = {expected['limit_time_cpu']}", patched_conf)
        self.assertIn(f"limit_time_real = {expected['limit_time_real']}", patched_conf)
        update_limit.assert_called_once_with("odoo-acme", "odoo_acme", expected["pg_conn_limit"])
        restart.assert_called_once_with("odoo-acme", "odoo")

    def test_upgrade_returns_500_without_restart_when_pg_limit_update_fails(self):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        client = TestClient(app, raise_server_exceptions=False)
        restart = mock.Mock()
        with mock.patch.object(k8s_client, "namespace_exists", return_value=True), \
                mock.patch.object(k8s_client, "read_tenant_odoo_conf", return_value=({"odoo.conf": "[options]\nworkers = 2\n"}, "secret")), \
                mock.patch.object(k8s_client, "patch_namespaced_secret_data"), \
                mock.patch.object(k8s_client, "_load_config"), \
                mock.patch.object(k8s_client, "_apps", return_value=mock.Mock()), \
                mock.patch.object(k8s_client, "restart_deployment", restart), \
                mock.patch.object(instances, "_update_pg_conn_limit", side_effect=RuntimeError("pg secret err")):
            resp = client.patch("/api/v1/instances/acme/upgrade", json={"plan": "pro"})

        self.assertEqual(resp.status_code, 500)
        self.assertNotIn("pg secret err", resp.text)
        restart.assert_not_called()


class TestGcDeleteSafety(unittest.TestCase):
    """DELETE /api/v1/gc/dbs never drops protected or reserved databases or roles."""

    def test_delete_orphaned_dbs_drops_only_genuine_orphan(self):
        app = FastAPI()
        app.include_router(gc.router, prefix="/api/v1/gc")
        client = TestClient(app, raise_server_exceptions=False)

        executed = []
        fake_cur = mock.MagicMock()
        fake_cur.fetchall.return_value = [
            ("admin", "10 MB"),
            ("staging", "10 MB"),
            ("odoo_admin", "10 MB"),
            ("odoo_stg", "10 MB"),
            ("odoo_portal", "10 MB"),
            ("odoo_kube-system", "10 MB"),
            ("odoo_old-client", "20 MB"),
        ]
        fake_cur.fetchone.return_value = (1,)
        fake_cur.execute.side_effect = lambda q, params=None: executed.append((str(q), params))
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value.__enter__.return_value = fake_cur

        with mock.patch.object(gc, "_pg_conn", return_value=fake_conn), \
                mock.patch.object(gc, "namespace_exists", return_value=False):
            resp = client.delete("/api/v1/gc/dbs?dry_run=false")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["errors"], [])
        self.assertEqual([d["db"] for d in body["dropped"]], ["odoo_old-client"])
        self.assertEqual([d["role"] for d in body["dropped"]], ["odoo-old-client"])

        drop_db_calls = [s for s, _ in executed if "DROP DATABASE" in s]
        drop_role_calls = [s for s, _ in executed if "DROP ROLE" in s]
        self.assertEqual(len(drop_db_calls), 1)
        self.assertEqual(len(drop_role_calls), 1)
        self.assertIn("odoo_old-client", drop_db_calls[0])
        self.assertIn("odoo-old-client", drop_role_calls[0])

        for protected in ("admin", "staging", "odoo_admin", "odoo_stg", "odoo_portal", "odoo_kube-system"):
            for stmt in drop_db_calls + drop_role_calls:
                self.assertNotIn(f"'{protected}'", stmt)
                self.assertNotIn(f"'{protected.replace('_', '-')}'", stmt)


if __name__ == "__main__":
    unittest.main()
