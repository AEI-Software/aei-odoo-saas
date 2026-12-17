"""Translate Kubernetes readiness into the status words of the portal API (HU-12)."""


def status_from_info(info: dict) -> str:
    """Return ``ready``, ``stopped``, ``error`` or ``provisioning`` for a deployment status dict.

    A missing namespace (``NotFound``) is handled by the caller, which answers HTTP 404.
    """
    if info.get("ready"):
        return "ready"
    phase = info.get("phase")
    if phase == "Stopped":
        return "stopped"
    if phase in ("Error", "Failed"):
        return "error"
    return "provisioning"
