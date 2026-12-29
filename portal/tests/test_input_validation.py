"""HU-16 Phase 1: strict allowlist validation for all portal inputs."""
import os
import pathlib
import sys
import unittest
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from k8s_utils import validators  # noqa: E402
from routers import instances  # noqa: E402


class TestValidatorsUnit(unittest.TestCase):
    """Direct unit tests for portal/k8s_utils/validators.py."""

    def test_validate_tenant_id(self):
        self.assertEqual(validators.validate_tenant_id("acme-srl"), "acme-srl")
        self.assertEqual(validators.validate_tenant_id("ab"), "ab")
        for bad in ("", "a", "admin", "stg", "kube-system", "Acme", "acme_srl", "acme\n", "-acme", "acme-", "a" * 49):
            with self.subTest(tenant_id=bad), self.assertRaises(ValueError):
                validators.validate_tenant_id(bad)

    def test_validate_install_modules(self):
        self.assertEqual(validators.validate_install_modules(""), "")
        self.assertEqual(validators.validate_install_modules("sale,account_reconcile,l10n_bo"), "sale,account_reconcile,l10n_bo")
        bad_values = (
            "base; id",
            "base|sh",
            "base&whoami",
            "$(id)",
            "`id`",
            "'base'",
            '"base"',
            "base, sale",
            "base\nsale",
            "-flag",
            "1module",
            "Base",
            "base,",
            ",base",
            ",".join(f"mod_{i}" for i in range(51)),
        )
        for bad in bad_values:
            with self.subTest(install_modules=bad), self.assertRaises(ValueError):
                validators.validate_install_modules(bad)

    def test_validate_odoo_version(self):
        self.assertEqual(validators.validate_odoo_version("18.0"), "18.0")
        for bad in ("latest", "17.0", "19.0", "18.0;id", ""):
            with self.subTest(version=bad), self.assertRaises(ValueError):
                validators.validate_odoo_version(bad)
        with mock.patch.dict(os.environ, {"PORTAL_ALLOWED_ODOO_VERSIONS": "18.0,19.0"}):
            self.assertEqual(validators.validate_odoo_version("19.0"), "19.0")

    def test_validate_custom_image(self):
        digest = "a" * 64
        for good in (
            None,
            "",
            "odoo:18.0",
            "ghcr.io/aei-software/aei-odoo-saas/odoo:18.0-20261221",
            f"ghcr.io/aei-software/aei-odoo-saas/odoo@sha256:{digest}",
        ):
            with self.subTest(image=good):
                self.assertEqual(validators.validate_custom_image(good), good)

        bad_images = (
            "odoo:latest",
            "odoo:main",
            "odoo:stable",
            "ghcr.io/aei-software/odoo:latest",
            "ghcr.io/aei-software/odoo:main",
            "ghcr.io/aei-software/odoo:stable",
            "ghcr.io/aei-software/../evil/odoo:18.0",
            "docker.io/evil/odoo:18.0",
            "ghcr.io/other-org/odoo:18.0",
            "odoo",
            "odoo:18.0;id",
        )
        for bad in bad_images:
            with self.subTest(image=bad), self.assertRaises(ValueError):
                validators.validate_custom_image(bad)

    def test_validate_addons_repos(self):
        valid = [{"url": "https://github.com/AEI-Software/my-addons.git", "branch": "18.0"}]
        self.assertEqual(validators.validate_addons_repos(valid), valid)
        self.assertEqual(validators.validate_addons_repos([]), [])

        bad_repos = (
            [{"url": "https://github.com/evil/repo.git"}],
            [{"url": "https://token@github.com/AEI-Software/repo.git"}],
            [{"url": "https://github.com/AEI-Software/../evil.git"}],
            [{"url": "-o/upload-pack=sh"}],
            [{"url": "http://github.com/AEI-Software/repo.git"}],
            [{"url": "https://github.com/AEI-Software/repo.git", "branch": "--upload-pack=id"}],
            [{"url": "https://github.com/AEI-Software/repo.git", "branch": "main..dev"}],
            [{"url": "https://github.com/AEI-Software/repo.git", "branch": "main;id"}],
            [{"url": "https://github.com/AEI-Software/repo.git", "extra": "x"}],
            ["not-a-dict"],
            [{"url": f"https://github.com/AEI-Software/r{i}.git"} for i in range(11)],
        )
        for bad in bad_repos:
            with self.subTest(repos=bad), self.assertRaises(ValueError):
                validators.validate_addons_repos(bad)

    def test_validate_storage_gi(self):
        self.assertEqual(validators.validate_storage_gi(5), 5)
        self.assertEqual(validators.validate_storage_gi(500), 500)
        for bad in (0, 4, 501, -10, True, "10"):
            with self.subTest(storage_gi=bad), self.assertRaises(ValueError):
                validators.validate_storage_gi(bad)

    def test_validate_plan(self):
        for good in ("starter", "pro", "enterprise"):
            self.assertEqual(validators.validate_plan(good), good)
        for bad in ("free", "ultra", "", "Starter"):
            with self.subTest(plan=bad), self.assertRaises(ValueError):
                validators.validate_plan(bad)

    def test_validate_log_lines(self):
        self.assertEqual(validators.validate_log_lines(1), 1)
        self.assertEqual(validators.validate_log_lines(2000), 2000)
        for bad in (0, -5, 2001, True, "100"):
            with self.subTest(lines=bad), self.assertRaises(ValueError):
                validators.validate_log_lines(bad)

    def test_validate_odoo_conf_update_blocks_protected_keys(self):
        self.assertIn("workers = 4", validators.validate_odoo_conf_update("[options]\nworkers = 4\nlimit_time_cpu = 120\n"))
        for key in ("db_host", "db_port", "db_user", "db_password", "admin_passwd", "list_db", "dbfilter"):
            for variant in (f"{key} = x", f"{key.upper()} = x", f"  {key}: x"):
                with self.subTest(line=variant), self.assertRaises(ValueError):
                    validators.validate_odoo_conf_update(f"[options]\n{variant}\n")

    def test_redact_odoo_conf_masks_passwords(self):
        raw = "[options]\ndb_host = pg\ndb_password = super-secret\nADMIN_PASSWD: another-secret\nworkers = 2\n"
        redacted = validators.redact_odoo_conf(raw)
        self.assertNotIn("super-secret", redacted)
        self.assertNotIn("another-secret", redacted)
        self.assertIn("db_password = ***REDACTED***", redacted)
        self.assertIn("ADMIN_PASSWD: ***REDACTED***", redacted)
        self.assertIn("workers = 2", redacted)


class TestInputValidationRoutes(unittest.TestCase):
    """HTTP routes reject invalid payloads with HTTP 422 before touching K8s/PG."""

    def setUp(self):
        app = FastAPI()
        app.include_router(instances.router, prefix="/api/v1/instances")
        self.client = TestClient(app, raise_server_exceptions=False)
        boom = mock.Mock(side_effect=AssertionError("must not touch cluster or DB"))
        for name in ("_create_pg_user", "apply_manifest", "delete_namespace", "get_deployment_status"):
            p = mock.patch.object(instances, name, boom)
            p.start()
            self.addCleanup(p.stop)

    def test_create_rejects_malicious_inputs_with_422(self):
        bad_payloads = [
            {"tenant_id": "acme", "install_modules": "base; id"},
            {"tenant_id": "acme", "custom_image": "evil/img:latest"},
            {"tenant_id": "acme", "odoo_version": "17.0"},
            {"tenant_id": "acme", "storage_gi": 4},
            {"tenant_id": "acme", "storage_gi": 501},
            {"tenant_id": "acme", "plan": "invalid"},
            {"tenant_id": "acme", "addons_repos": [{"url": "https://github.com/evil/r.git"}]},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/api/v1/instances", json=payload).status_code, 422)

    def test_upgrade_rejects_invalid_plan_and_storage_with_422(self):
        self.assertEqual(self.client.patch("/api/v1/instances/acme/upgrade", json={"plan": "bogus"}).status_code, 422)
        self.assertEqual(self.client.patch("/api/v1/instances/acme/upgrade", json={"plan": "pro", "storage_gi": 2}).status_code, 422)

    def test_config_put_and_patch_reject_protected_keys_and_bad_repos(self):
        for method in ("put", "patch"):
            resp = getattr(self.client, method)("/api/v1/instances/acme/config", json={"odoo_conf": "admin_passwd = hack\n"})
            self.assertEqual(resp.status_code, 422)
            resp = getattr(self.client, method)("/api/v1/instances/acme/config", json={"addons_repos": [{"url": "https://github.com/other/repo.git"}]})
            self.assertEqual(resp.status_code, 422)

    def test_logs_rejects_out_of_range_lines_with_422(self):
        self.assertEqual(self.client.get("/api/v1/instances/acme/logs?lines=0").status_code, 422)
        self.assertEqual(self.client.get("/api/v1/instances/acme/logs?lines=2001").status_code, 422)


if __name__ == "__main__":
    unittest.main()
