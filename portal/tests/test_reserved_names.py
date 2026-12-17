"""HU-12 E1: the portal refuses reserved tenant names on every route and mirrors the Odoo list."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "portal"))

from k8s_utils import reserved  # noqa: E402


def _load_odoo_rules():
    """Load the Odoo-side rules file directly (it has no Odoo imports)."""
    path = ROOT / "addons" / "odoo_k8s_saas" / "tools" / "tenant_names.py"
    spec = importlib.util.spec_from_file_location("odoo_tenant_names", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestReservedNames(unittest.TestCase):
    """The reserved list is defined twice (portal, Odoo); both must agree."""

    def test_lists_are_identical_in_portal_and_odoo(self):
        odoo = _load_odoo_rules()
        self.assertEqual(set(reserved.RESERVED_NAMES), set(odoo.RESERVED_NAMES))
        self.assertEqual(tuple(reserved.RESERVED_PREFIXES), tuple(odoo.RESERVED_PREFIXES))

    def test_production_namespaces_are_protected(self):
        for name in ("admin", "stg", "Admin", "kube-system", "kube-public"):
            self.assertTrue(reserved.is_reserved(name), name)

    def test_normal_customer_names_pass(self):
        for name in ("constructora-andina", "administradora-sur", "ribentek"):
            self.assertFalse(reserved.is_reserved(name), name)


if __name__ == "__main__":
    unittest.main()
