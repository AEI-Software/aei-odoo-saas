"""HU-12 E3: the list of environments speaks the same four status words as the detail route."""
import pathlib
import sys
import unittest
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))

from routers import instances  # noqa: E402

PHASES = {
    "odoo-ready": {"phase": "Running", "ready": True},
    "odoo-booting": {"phase": "Running", "ready": False},
    "odoo-paused": {"phase": "Stopped", "ready": False},
    "odoo-broken": {"phase": "Error", "ready": False},
}


class TestListStatus(unittest.TestCase):
    """`GET /list` must tell a stopped or broken environment apart from one that is booting."""

    def _list(self):
        """Call the route with a fake cluster that has one environment per phase."""
        with mock.patch("k8s_utils.client.list_tenant_namespaces", return_value=list(PHASES)), \
                mock.patch.object(instances, "get_deployment_status", side_effect=lambda ns: PHASES[ns]):
            return {item.tenant_id: item.status for item in instances.list_instances()}

    def test_every_environment_reports_one_of_the_four_words(self):
        self.assertEqual(
            self._list(),
            {"ready": "ready", "booting": "provisioning", "paused": "stopped", "broken": "error"},
        )


if __name__ == "__main__":
    unittest.main()
