"""Strict allowlist validators and redactors for portal API inputs (HU-16)."""
from __future__ import annotations

import os
import re

from k8s_utils.manifests import PLAN_RESOURCES
from k8s_utils.reserved import is_reserved

_TENANT_SLUG_RE = re.compile(r"[a-z0-9][a-z0-9\-]{0,46}[a-z0-9]")
_MODULE_NAME_RE = re.compile(r"[a-z][a-z0-9_]{0,62}")
_CUSTOM_IMAGE_RE = re.compile(
    r"(ghcr\.io/aei-software/[a-z0-9._/-]+|odoo)"
    r"(:[A-Za-z0-9][A-Za-z0-9._-]{0,127}|@sha256:[0-9a-f]{64})"
)
_REPO_URL_RE = re.compile(r"https://github\.com/AEI-Software/[A-Za-z0-9._-]+(\.git)?")
_BRANCH_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}")
_CONF_KEY_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)\s*[=:]")
_CONF_KV_RE = re.compile(r"^(\s*)([A-Za-z0-9_.-]+)(\s*[=:]\s*)(.*)$")

_FORBIDDEN_IMAGE_TAGS = frozenset({"latest", "main", "stable"})
_ALLOWED_REPO_KEYS = frozenset({"url", "branch"})
_MAX_MODULES = 50
_MAX_ADDONS_REPOS = 10
_MIN_STORAGE_GI = 5
_MAX_STORAGE_GI = 500
_MIN_LOG_LINES = 1
_MAX_LOG_LINES = 2000

_PROTECTED_CONF_KEYS = frozenset({
    "db_host",
    "db_port",
    "db_user",
    "db_password",
    "admin_passwd",
    "list_db",
    "dbfilter",
})
_REDACT_CONF_KEYS = frozenset({"db_password", "admin_passwd"})


def validate_tenant_id(tenant_id: str) -> str:
    """Validate tenant slug format and reject reserved platform names."""
    if not isinstance(tenant_id, str) or not _TENANT_SLUG_RE.fullmatch(tenant_id):
        raise ValueError("tenant_id must be lowercase alphanumeric/hyphens, 2-48 chars")
    if is_reserved(tenant_id):
        raise ValueError(f"tenant_id '{tenant_id}' is reserved")
    return tenant_id


def validate_install_modules(raw: str) -> str:
    """Validate an empty or comma-separated list of Odoo technical module names."""
    if raw is None or raw == "":
        return ""
    if not isinstance(raw, str):
        raise ValueError("install_modules must be a string")
    tokens = raw.split(",")
    if len(tokens) > _MAX_MODULES:
        raise ValueError(f"install_modules cannot exceed {_MAX_MODULES} modules")
    for token in tokens:
        if not _MODULE_NAME_RE.fullmatch(token):
            raise ValueError(f"Invalid module name in install_modules: '{token}'")
    return raw


def validate_odoo_version(version: str) -> str:
    """Validate odoo_version against PORTAL_ALLOWED_ODOO_VERSIONS (default '18.0')."""
    allowed_raw = os.getenv("PORTAL_ALLOWED_ODOO_VERSIONS", "18.0")
    allowed = {item.strip() for item in allowed_raw.split(",") if item.strip()}
    if not isinstance(version, str) or version not in allowed:
        raise ValueError(f"odoo_version '{version}' is not allowed")
    return version


def validate_custom_image(image: str | None) -> str | None:
    """Validate optional custom image against allowed registries and immutable tags."""
    if image is None or image == "":
        return image
    if not isinstance(image, str):
        raise ValueError("custom_image must be a string")
    if ".." in image or "//" in image:
        raise ValueError("custom_image contains disallowed path sequence")
    if not _CUSTOM_IMAGE_RE.fullmatch(image):
        raise ValueError("custom_image is not in the allowed registry or tag format")
    if "@sha256:" not in image:
        repo, tag = image.rsplit(":", 1)
        if repo.endswith("/") or tag.lower() in _FORBIDDEN_IMAGE_TAGS:
            raise ValueError(f"custom_image tag '{tag}' is forbidden")
    return image


def validate_addons_repos(repos: list) -> list:
    """Validate addon repository entries against the AEI-Software GitHub allowlist."""
    if not isinstance(repos, list):
        raise ValueError("addons_repos must be a list")
    if len(repos) > _MAX_ADDONS_REPOS:
        raise ValueError(f"addons_repos cannot exceed {_MAX_ADDONS_REPOS} entries")
    validated = []
    for item in repos:
        if not isinstance(item, dict):
            raise ValueError("Each addons_repos entry must be an object")
        extra_keys = set(item.keys()) - _ALLOWED_REPO_KEYS
        if extra_keys:
            raise ValueError(f"Unexpected keys in addons_repos entry: {sorted(extra_keys)}")
        url = item.get("url")
        if (
            not isinstance(url, str)
            or ".." in url
            or "@" in url
            or url.startswith("-")
            or not _REPO_URL_RE.fullmatch(url)
        ):
            raise ValueError("Repository URL must be an HTTPS AEI-Software GitHub repository")
        entry = {"url": url}
        if "branch" in item and item["branch"] is not None:
            branch = item["branch"]
            if not isinstance(branch, str):
                raise ValueError("Repository branch must be a string")
            if branch != "":
                if ".." in branch or branch.startswith("-") or not _BRANCH_RE.fullmatch(branch):
                    raise ValueError("Repository branch contains disallowed characters")
            entry["branch"] = branch
        validated.append(entry)
    return validated


def validate_storage_gi(storage_gi: int) -> int:
    """Validate PVC storage size in GiB within [5, 500]."""
    if isinstance(storage_gi, bool) or not isinstance(storage_gi, int):
        raise ValueError("storage_gi must be an integer")
    if not (_MIN_STORAGE_GI <= storage_gi <= _MAX_STORAGE_GI):
        raise ValueError(f"storage_gi must be between {_MIN_STORAGE_GI} and {_MAX_STORAGE_GI}")
    return storage_gi


def validate_plan(plan: str) -> str:
    """Validate plan name against configured PLAN_RESOURCES tiers."""
    if not isinstance(plan, str) or plan not in PLAN_RESOURCES:
        raise ValueError(f"Invalid plan '{plan}'")
    return plan


def validate_log_lines(lines: int) -> int:
    """Validate pod log tail line count within [1, 2000]."""
    if isinstance(lines, bool) or not isinstance(lines, int):
        raise ValueError("lines must be an integer")
    if not (_MIN_LOG_LINES <= lines <= _MAX_LOG_LINES):
        raise ValueError(f"lines must be between {_MIN_LOG_LINES} and {_MAX_LOG_LINES}")
    return lines


def validate_odoo_conf_update(content: str) -> str:
    """Reject attempts to set or change protected keys in odoo.conf."""
    if not isinstance(content, str):
        raise ValueError("odoo_conf must be a string")
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";", "[")):
            continue
        match = _CONF_KEY_RE.match(line)
        if match and match.group(1).lower() in _PROTECTED_CONF_KEYS:
            raise ValueError(f"Protected odoo.conf key '{match.group(1)}' cannot be modified")
    return content


def redact_odoo_conf(content: str) -> str:
    """Mask db_password and admin_passwd values in odoo.conf before returning them."""
    if not content:
        return content
    lines = []
    for line in content.splitlines():
        match = _CONF_KV_RE.match(line)
        if match and match.group(2).lower() in _REDACT_CONF_KEYS:
            lines.append(f"{match.group(1)}{match.group(2)}{match.group(3)}***REDACTED***")
        else:
            lines.append(line)
    return "\n".join(lines) + ("\n" if content.endswith("\n") else "")
