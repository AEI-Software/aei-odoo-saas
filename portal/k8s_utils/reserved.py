"""Tenant names the portal never creates, reads, stops or deletes (HU-12).

``odoo-admin`` is the production namespace and ``odoo-stg`` the staging one, so a
tenant called ``admin`` or ``stg`` must be refused before it reaches Kubernetes.
Keep the lists identical to ``addons/odoo_k8s_saas/tools/tenant_names.py``; a test
compares both files.
"""

RESERVED_NAMES = frozenset({
    "admin", "stg", "staging", "portal", "www", "api", "app", "mail", "smtp", "imap",
    "ftp", "ns1", "ns2", "traefik", "cloudflared", "default", "localhost", "root",
    "saas", "odoo", "postgres", "postgresql", "db", "grafana", "prometheus",
    "monitoring", "status", "support", "billing", "aei", "aeisoftware",
})
RESERVED_PREFIXES = ("kube-",)


def is_reserved(name: str) -> bool:
    """Return True when ``name`` may not be used as a tenant id."""
    lowered = (name or "").strip().lower()
    return lowered in RESERVED_NAMES or lowered.startswith(RESERVED_PREFIXES)
