"""Tests for configurable PostgreSQL HA CIDR in tenant NetworkPolicy manifests."""

import importlib
import os
import unittest
from unittest import mock

from k8s_utils import manifests


class TestPgNetworkCidr(unittest.TestCase):
    """Ensure tenant-isolation egress honors PG_NETWORK_CIDR from the environment."""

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

    def test_network_policy_defaults_pg_network_cidr_when_blank(self):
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
