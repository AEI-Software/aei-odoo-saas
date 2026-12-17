"""HU-12 E3: the portal reports what is really running, never a stale "provisioning"."""
import pathlib
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

PORTAL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTAL))

from kubernetes.client.exceptions import ApiException  # noqa: E402

from k8s_utils import client as k8s  # noqa: E402
from k8s_utils.status import status_from_info  # noqa: E402


def _pod(phase="Running", ready=True, waiting=None):
    state = SimpleNamespace(waiting=SimpleNamespace(reason=waiting) if waiting else None)
    container = SimpleNamespace(ready=ready, state=state)
    return SimpleNamespace(status=SimpleNamespace(phase=phase, container_statuses=[container]))


class TestDeploymentStatus(unittest.TestCase):
    """`get_deployment_status` asks Kubernetes the right questions in the right order."""

    def setUp(self):
        """Replace both Kubernetes clients with mocks that answer like a healthy tenant."""
        self.core = mock.Mock()
        self.apps = mock.Mock()
        self.apps.read_namespaced_deployment.return_value = SimpleNamespace(spec=SimpleNamespace(replicas=1))
        self.core.list_namespaced_pod.return_value = SimpleNamespace(items=[_pod()])
        for name, fake in (("_core", self.core), ("_apps", self.apps)):
            patcher = mock.patch.object(k8s, name, return_value=fake)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _status(self):
        return k8s.get_deployment_status("odoo-acme")

    def test_a_namespace_that_does_not_exist_is_not_found(self):
        # Listing pods of a missing namespace returns an empty list, so the namespace itself is checked.
        self.core.read_namespace.side_effect = ApiException(status=404)
        self.assertEqual(self._status()["phase"], "NotFound")

    def test_a_namespace_without_deployment_yet_is_pending(self):
        self.apps.read_namespaced_deployment.side_effect = ApiException(status=404)
        self.assertEqual(self._status(), {"phase": "Pending", "ready": False})

    def test_zero_replicas_means_stopped(self):
        self.apps.read_namespaced_deployment.return_value = SimpleNamespace(spec=SimpleNamespace(replicas=0))
        self.assertEqual(self._status(), {"phase": "Stopped", "ready": False})

    def test_a_ready_pod_is_ready(self):
        self.assertEqual(self._status(), {"phase": "Running", "ready": True})

    def test_a_pod_that_is_not_ready_yet_is_running_but_not_ready(self):
        self.core.list_namespaced_pod.return_value = SimpleNamespace(items=[_pod(ready=False)])
        self.assertEqual(self._status(), {"phase": "Running", "ready": False})

    def test_a_crash_looping_pod_is_an_error(self):
        self.core.list_namespaced_pod.return_value = SimpleNamespace(
            items=[_pod(ready=False, waiting="CrashLoopBackOff")],
        )
        self.assertEqual(self._status()["phase"], "Error")

    def test_no_pods_yet_is_pending(self):
        self.core.list_namespaced_pod.return_value = SimpleNamespace(items=[])
        self.assertEqual(self._status(), {"phase": "Pending", "ready": False})


class TestStatusMapping(unittest.TestCase):
    """The API only speaks four words: ready, provisioning, stopped, error."""

    def test_mapping(self):
        cases = [
            ({"phase": "Running", "ready": True}, "ready"),
            ({"phase": "Running", "ready": False}, "provisioning"),
            ({"phase": "Pending", "ready": False}, "provisioning"),
            ({"phase": "Stopped", "ready": False}, "stopped"),
            ({"phase": "Error", "ready": False}, "error"),
            ({"phase": "Failed", "ready": False}, "error"),
        ]
        for info, expected in cases:
            with self.subTest(info=info):
                self.assertEqual(status_from_info(info), expected)


if __name__ == "__main__":
    unittest.main()
