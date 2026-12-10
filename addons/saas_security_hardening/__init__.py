"""Deterministic cookie hardening for session_id and frontend_lang (VULN-0006/0008/0011)."""
import inspect
import logging

from . import controllers

_logger = logging.getLogger(__name__)

# Cookies that must always carry Secure + HttpOnly + SameSite in {Lax, Strict}, regardless of
# whether Odoo detects HTTPS via X-Forwarded-Proto (which can be lost across in-cluster tunnels).
_HARDENED_COOKIES = {"session_id", "frontend_lang"}


def _normalize_samesite(value):
    """Enforce a non-None SameSite value: keep Strict/Lax, upgrade None or invalid values to Lax."""
    if isinstance(value, str) and value.strip().lower() in ("lax", "strict"):
        return value.strip().capitalize()
    return "Lax"


def _harden(cls):
    """Wrap `cls.set_cookie` so hardened cookies always get Secure, HttpOnly, and SameSite != None."""
    if cls is None or "_saas_secure_cookies_patched" in cls.__dict__:
        return False

    _orig_set_cookie = getattr(cls, "set_cookie", None)
    if not callable(_orig_set_cookie):
        return False

    sig = inspect.signature(_orig_set_cookie)

    def set_cookie(self, key, value="", *args, **kwargs):
        """Force Secure, HttpOnly, and safe SameSite on hardened cookies across pos/kw call shapes."""
        if key in _HARDENED_COOKIES:
            bound = sig.bind(self, key, value, *args, **kwargs)
            bound.apply_defaults()
            bound.arguments["secure"] = True
            bound.arguments["httponly"] = True
            bound.arguments["samesite"] = _normalize_samesite(bound.arguments.get("samesite"))
            return _orig_set_cookie(*bound.args, **bound.kwargs)
        return _orig_set_cookie(self, key, value, *args, **kwargs)

    cls.set_cookie = set_cookie
    cls._saas_secure_cookies_patched = True
    return True


def _patch_secure_cookies():
    """Patch Odoo HTTP response classes on module import to enforce hardened session cookies."""
    import odoo.http as http

    # Odoo 18 sets session_id via FutureResponse.set_cookie and other cookies via Response.set_cookie.
    patched = []
    for name in ("FutureResponse", "Response"):
        cls = getattr(http, name, None)
        if _harden(cls):
            patched.append(name)
    if patched:
        _logger.info(
            "saas_security_hardening: session cookies hardened (Secure/HttpOnly/SameSite) on %s",
            ", ".join(patched),
        )


_patch_secure_cookies()
