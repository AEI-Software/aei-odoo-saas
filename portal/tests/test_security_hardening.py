"""HU-16 Phase 1: auth hardening, diagnostics, GC safety, manifests, and PG isolation."""
import asyncio
import base64
import importlib
import json
import os
import pathlib
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from k8s_utils import client as k8s_client  # noqa: E402
from k8s_utils import manifests  # noqa: E402
from routers import gc, instances  # noqa: E402
import main as portal_main  # noqa: E402

VALID_KEY = "a-very-strong-test-api-key-1234"


class TestAuthAndDiagnostics(unittest.TestCase):
    """Fail-closed API key, disabled docs, protected metrics, redacted readyz."""

    def test_docs_and_openapi_disabled_by_default(self):
        client = TestClient(portal_main.app, raise_server_exceptions=False)
        for path in ("/docs", "/redoc", "/openapi.json"):
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 404)

    def test_verify_key_fails_closed_when_unset_or_weak(self):
        client = TestClient(portal_main.app, raise_server_exceptions=False)
        for weak in ("", "changeme", "short-key"):
            with self.subTest(key=weak), mock.patch.object(portal_main, "API_KEY", weak):
                resp = client.get("/metrics", headers={"X-API-Key": weak or "anything"})
                self.assertEqual(resp.status_code, 503)

    def test_lifespan_refuses_weak_api_key(self):
        for weak in ("", "changeme", "too-short"):
            with self.subTest(key=weak), mock.patch.object(portal_main, "API_KEY", weak):
                async def _enter():
                    async with portal_main.lifespan(portal_main.app):
                        pass
                with self.assertRaises(RuntimeError):
                    asyncio.run(_enter())

    def test_metrics_and_metrics_tenants_require_api_key(self):
        client = TestClient(portal_main.app, raise_server_exceptions=False)
        with mock.patch.object(portal_main, "API_KEY", VALID_KEY), \
                mock.patch.object(portal_main, "refresh_tenant_gauges"):
            for path in ("/metrics", "/metrics/tenants"):
                self.assertEqual(client.get(path).status_code, 403)
                self.assertEqual(client.get(path, headers={"X-API-Key": "wrong-key-value-1234"}).status_code, 403)
                self.assertEqual(client.get(path, headers={"X-API-Key": VALID_KEY}).status_code, 200)

    def test_readyz_returns_valid_json_without_leaking_exceptions(self):
        client = TestClient(portal_main.app, raise_server_exceptions=False)
        with mock.patch("psycopg2.connect", side_effect=RuntimeError("pg password=secret-leak")), \
                mock.patch("kubernetes.config.load_incluster_config", side_effect=RuntimeError("k8s-token-leak")), \
                mock.patch("kubernetes.config.load_kube_config", side_effect=RuntimeError("k8s-token-leak")):
            resp = client.get("/readyz")
        self.assertEqual(resp.status_code, 503)
        data = json.loads(resp.text)
        self.assertEqual(data, {"status": "degraded", "checks": {"postgres": "error", "kubernetes": "error"}})
        self.assertNotIn("secret-leak", resp.text)
        self.assertNotIn("k8s-token-leak", resp.text)

    def test_instances_500_responses_redact_internal_errors(self):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        client = TestClient(app, raise_server_exceptions=False)

        with mock.patch.object(instances, "delete_namespace", side_effect=RuntimeError("internal-k8s-secret")):
            resp = client.delete("/api/v1/instances/acme")
        self.assertEqual(resp.status_code, 500)
        self.assertNotIn("internal-k8s-secret", resp.text)

        with mock.patch.object(k8s_client, "read_tenant_odoo_conf", side_effect=RuntimeError("raw-secret-err")):
            resp = client.get("/api/v1/instances/acme/config")
        self.assertEqual(resp.status_code, 500)
        self.assertNotIn("raw-secret-err", resp.text)


class TestConfigSecretAndRedaction(unittest.TestCase):
    """Tenant odoo.conf uses Secret/odoo-conf and redacts passwords on GET."""

    def test_all_manifests_uses_secret_for_odoo_conf(self):
        items = manifests.all_manifests(
            tenant_id="acme",
            db_password="db-secret-value",
            admin_password="admin-secret-value",
            app_admin_password="app-secret-value",
        )
        conf_cms = [m for m in items if m["kind"] == "ConfigMap" and m["metadata"]["name"] == "odoo-conf"]
        conf_secrets = [m for m in items if m["kind"] == "Secret" and m["metadata"]["name"] == "odoo-conf"]
        self.assertEqual(conf_cms, [])
        self.assertEqual(len(conf_secrets), 1)
        self.assertIn("odoo.conf", conf_secrets[0]["stringData"])

        dep = next(m for m in items if m["kind"] == "Deployment")
        vol = next(v for v in dep["spec"]["template"]["spec"]["volumes"] if v["name"] == "odoo-conf")
        self.assertEqual(vol["secret"], {"secretName": "odoo-conf", "defaultMode": 0o440})

    def test_get_config_redacts_passwords_and_supports_secret(self):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        client = TestClient(app, raise_server_exceptions=False)
        conf = "[options]\ndb_password = top-secret-db\nadmin_passwd = top-secret-admin\nworkers = 2\n"
        secret_obj = SimpleNamespace(data={
            "odoo.conf": base64.b64encode(conf.encode()).decode(),
            "addons.json": base64.b64encode(b"[]").decode(),
        })
        fake_core = mock.Mock()
        fake_core.read_namespaced_secret.return_value = secret_obj
        with mock.patch.object(k8s_client, "_core", return_value=fake_core):
            resp = client.get("/api/v1/instances/acme/config")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertNotIn("top-secret-db", body["odoo_conf"])
        self.assertNotIn("top-secret-admin", body["odoo_conf"])
        self.assertIn("db_password = ***REDACTED***", body["odoo_conf"])
        self.assertIn("admin_passwd = ***REDACTED***", body["odoo_conf"])


class TestManifestHardening(unittest.TestCase):
    """Pod security contexts, non-root clone-addons, NetworkPolicy isolation."""

    def test_clone_addons_is_pinned_non_root_and_hides_git_token(self):
        dep = manifests.deployment_manifest("acme")
        pod_spec = dep["spec"]["template"]["spec"]
        self.assertIs(pod_spec["automountServiceAccountToken"], False)

        clone = next(c for c in pod_spec["initContainers"] if c["name"] == "clone-addons")
        self.assertEqual(clone["image"], "alpine/git:2.47.2")
        self.assertIs(clone["securityContext"]["runAsNonRoot"], True)
        self.assertEqual(clone["securityContext"]["runAsUser"], 101)
        self.assertIs(clone["securityContext"]["allowPrivilegeEscalation"], False)
        self.assertEqual(clone["securityContext"]["capabilities"], {"drop": ["ALL"]})

        script = " ".join(clone["args"])
        self.assertNotIn("apk add", script)
        self.assertNotIn("https://{git_token}@", script)
        self.assertIn("GIT_ASKPASS", script)
        self.assertIn("https://github.com/AEI-Software/", script)
        self.assertIn("-- ", script)

        for container in pod_spec["initContainers"] + pod_spec["containers"]:
            with self.subTest(container=container["name"]):
                sc = container["securityContext"]
                self.assertIs(sc["allowPrivilegeEscalation"], False)
                self.assertEqual(sc["capabilities"], {"drop": ["ALL"]})

    def test_network_policy_isolates_portal_namespace_and_blocks_private_egress(self):
        with mock.patch.dict(os.environ, {"PORTAL_NAMESPACE": "staging", "PORTAL_APP_LABEL": "portal-stg"}):
            importlib.reload(manifests)
            self.addCleanup(importlib.reload, manifests)
            netpol = manifests.network_policy_manifest("acme")

        ingress = netpol["spec"]["ingress"]
        portal_rule = next(r for r in ingress if r["ports"] == [{"protocol": "TCP", "port": 8069}])
        self.assertEqual(len(portal_rule["from"]), 1)
        self.assertEqual(
            portal_rule["from"][0],
            {
                "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "staging"}},
                "podSelector": {"matchLabels": {"app": "portal-stg"}},
            },
        )

        traefik_rule = next(r for r in ingress if len(r["ports"]) == 2)
        for peer in traefik_rule["from"]:
            self.assertIn("podSelector", peer)
            self.assertEqual(peer["podSelector"]["matchLabels"], {"app.kubernetes.io/name": "traefik"})

        https_rule = next(r for r in netpol["spec"]["egress"] if r["ports"] == [{"protocol": "TCP", "port": 443}])
        except_cidrs = set(https_rule["to"][0]["ipBlock"]["except"])
        self.assertTrue(
            {"10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.169.254/32"}.issubset(except_cidrs)
        )

    def test_network_policy_uses_pg_network_cidr_from_env(self):
        with mock.patch.dict(os.environ, {"PG_NETWORK_CIDR": "10.9.13.0/24"}):
            importlib.reload(manifests)
            self.addCleanup(importlib.reload, manifests)
            netpol = manifests.network_policy_manifest("acme")

        pg_ip_rules = [
            r for r in netpol["spec"]["egress"]
            if r["ports"] == [{"protocol": "TCP", "port": manifests.POSTGRES_PORT}]
            and any("ipBlock" in peer for peer in r["to"])
        ]
        self.assertEqual(len(pg_ip_rules), 1)
        self.assertEqual(pg_ip_rules[0]["to"], [{"ipBlock": {"cidr": "10.9.13.0/24"}}])

    def test_network_policy_defaults_pg_network_cidr_when_unset(self):
        with mock.patch.dict(os.environ, {"PG_NETWORK_CIDR": ""}):
            importlib.reload(manifests)
            self.addCleanup(importlib.reload, manifests)
            netpol = manifests.network_policy_manifest("acme")

        pg_ip_rules = [
            r for r in netpol["spec"]["egress"]
            if r["ports"] == [{"protocol": "TCP", "port": manifests.POSTGRES_PORT}]
            and any("ipBlock" in peer for peer in r["to"])
        ]
        self.assertEqual(len(pg_ip_rules), 1)
        self.assertEqual(pg_ip_rules[0]["to"], [{"ipBlock": {"cidr": "192.168.0.0/24"}}])


class TestBackupRbacManifestsAndApply(unittest.TestCase):
    """HU-17: least-privilege per-tenant backup Role/RoleBinding and apply_manifest RBAC support."""

    def test_all_manifests_includes_least_privilege_backup_rbac(self):
        items = manifests.all_manifests(
            tenant_id="acme",
            db_password="db-secret-value",
            admin_password="admin-secret-value",
            app_admin_password="app-secret-value",
        )
        roles = [
            m for m in items
            if m["kind"] == "Role" and m["metadata"]["name"] == "backup-filestore-runner"
        ]
        bindings = [
            m for m in items
            if m["kind"] == "RoleBinding" and m["metadata"]["name"] == "backup-filestore-runner"
        ]
        self.assertEqual(len(roles), 1)
        self.assertEqual(len(bindings), 1)

        role = roles[0]
        binding = bindings[0]
        self.assertEqual(role["apiVersion"], "rbac.authorization.k8s.io/v1")
        self.assertEqual(role["metadata"]["namespace"], "odoo-acme")
        self.assertEqual(binding["apiVersion"], "rbac.authorization.k8s.io/v1")
        self.assertEqual(binding["metadata"]["namespace"], "odoo-acme")

        self.assertEqual(
            role["rules"],
            [
                {
                    "apiGroups": [""],
                    "resources": ["pods"],
                    "verbs": ["get", "list", "create", "delete"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["pods/exec"],
                    "verbs": ["create"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["persistentvolumeclaims"],
                    "verbs": ["get"],
                },
            ],
        )
        for rule in role["rules"]:
            self.assertNotIn("secrets", rule["resources"])
            self.assertNotIn("*", rule["apiGroups"])
            self.assertNotIn("*", rule["resources"])
            self.assertNotIn("*", rule["verbs"])

        self.assertEqual(
            binding["subjects"],
            [
                {
                    "kind": "ServiceAccount",
                    "name": "backup-runner",
                    "namespace": "backup-system",
                }
            ],
        )
        self.assertEqual(
            binding["roleRef"],
            {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": "backup-filestore-runner",
            },
        )

    def test_apply_manifest_creates_replaces_and_raises_for_role_and_role_binding(self):
        from kubernetes.client.exceptions import ApiException

        role, binding = manifests.backup_rbac_manifests("acme")
        cases = (
            (role, "create_namespaced_role", "replace_namespaced_role"),
            (binding, "create_namespaced_role_binding", "replace_namespaced_role_binding"),
        )
        for manifest, create_method, replace_method in cases:
            with self.subTest(kind=manifest["kind"]):
                fake_rbac = mock.Mock()
                with mock.patch.object(k8s_client, "_rbac_api", None), \
                        mock.patch.object(k8s_client, "_load_config"), \
                        mock.patch.object(k8s_client.client, "RbacAuthorizationV1Api", return_value=fake_rbac):
                    k8s_client.apply_manifest(manifest)
                getattr(fake_rbac, create_method).assert_called_once_with(
                    namespace="odoo-acme", body=manifest
                )
                getattr(fake_rbac, replace_method).assert_not_called()

                fake_rbac = mock.Mock()
                getattr(fake_rbac, create_method).side_effect = ApiException(status=409)
                with mock.patch.object(k8s_client, "_rbac_api", None), \
                        mock.patch.object(k8s_client, "_load_config"), \
                        mock.patch.object(k8s_client.client, "RbacAuthorizationV1Api", return_value=fake_rbac):
                    k8s_client.apply_manifest(manifest)
                getattr(fake_rbac, replace_method).assert_called_once_with(
                    name="backup-filestore-runner", namespace="odoo-acme", body=manifest
                )

                fake_rbac = mock.Mock()
                getattr(fake_rbac, create_method).side_effect = ApiException(status=500)
                with mock.patch.object(k8s_client, "_rbac_api", None), \
                        mock.patch.object(k8s_client, "_load_config"), \
                        mock.patch.object(k8s_client.client, "RbacAuthorizationV1Api", return_value=fake_rbac):
                    with self.assertRaises(ApiException) as ctx:
                        k8s_client.apply_manifest(manifest)
                self.assertEqual(ctx.exception.status, 500)
                getattr(fake_rbac, replace_method).assert_not_called()


class TestGCSafetyAndPostgresIsolation(unittest.TestCase):
    """GC protects admin/staging/reserved DBs and PVs; PG revokes PUBLIC."""

    def test_gc_protects_odoo_admin_stg_reserved_and_escapes_like(self):
        self.assertIn("odoo_admin", gc._PROTECTED_DBS)
        self.assertIn("odoo_stg", gc._PROTECTED_DBS)
        fake_cur = mock.MagicMock()
        fake_cur.fetchall.return_value = [
            ("odoo_admin", "10 MB"),
            ("odoo_stg", "10 MB"),
            ("odoo_portal", "10 MB"),
            ("odoo_acme", "20 MB"),
        ]
        fake_cur.fetchone.return_value = (1,)
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value.__enter__.return_value = fake_cur

        with mock.patch.object(gc, "_pg_conn", return_value=fake_conn), \
                mock.patch.object(gc, "namespace_exists", return_value=False):
            orphans = gc._find_orphaned_dbs()

        executed_sql = fake_cur.execute.call_args_list[0].args[0]
        self.assertIn(r"LIKE 'odoo\_%' ESCAPE '\'", executed_sql)
        self.assertEqual([o["db_name"] for o in orphans], ["odoo_acme"])

    def test_list_released_pvs_excludes_reserved_namespaces(self):
        def _pv(name, ns):
            return SimpleNamespace(
                metadata=SimpleNamespace(name=name),
                status=SimpleNamespace(phase="Released"),
                spec=SimpleNamespace(
                    claim_ref=SimpleNamespace(namespace=ns, name="odoo-data"),
                    capacity={"storage": "10Gi"},
                    storage_class_name="local-path",
                    persistent_volume_reclaim_policy="Retain",
                ),
            )

        fake_core = mock.Mock()
        fake_core.list_persistent_volume.return_value = SimpleNamespace(items=[
            _pv("pv-admin", "odoo-admin"),
            _pv("pv-stg", "odoo-stg"),
            _pv("pv-kube", "kube-system"),
            _pv("pv-reserved", "odoo-portal"),
            _pv("pv-tenant", "odoo-acme"),
        ])
        from kubernetes.client.exceptions import ApiException
        fake_core.read_namespace.side_effect = ApiException(status=404)

        with mock.patch.object(k8s_client, "_core", return_value=fake_core):
            pvs = k8s_client.list_released_pvs()
        self.assertEqual([p["name"] for p in pvs], ["pv-tenant"])

    def test_create_pg_user_revokes_public_on_database(self):
        statements = []
        fake_cur = mock.MagicMock()
        fake_cur.fetchone.side_effect = [None, None]
        fake_cur.execute.side_effect = lambda q, *a: statements.append(str(q))
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value.__enter__.return_value = fake_cur

        with mock.patch.object(instances, "_pg_admin_conn", return_value=fake_conn):
            instances._create_pg_user("odoo-acme", "pw-123", "odoo_acme")

        self.assertTrue(any("REVOKE ALL ON DATABASE" in s and "FROM PUBLIC" in s for s in statements))

    def test_image_hygiene_files(self):
        self.assertFalse((PORTAL / "_debug_user_sync.py").exists())
        dockerignore = (PORTAL / ".dockerignore").read_text()
        for entry in ("tests/", "__pycache__/", "*.pyc", ".env*", "*.md", ".git*", "*_debug_*.py"):
            with self.subTest(entry=entry):
                self.assertIn(entry, dockerignore)


if __name__ == "__main__":
    unittest.main()
