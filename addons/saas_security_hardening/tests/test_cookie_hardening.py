"""Regression tests for session_id and frontend_lang cookie hardening (VULN-0006/0008/0011)."""
from unittest.mock import MagicMock, patch

from odoo import http
from odoo.tests import HttpCase, TransactionCase, tagged


def _parse_cookie_flags(header_value):
    """Return a lower-cased set of flag tokens and attributes from a Set-Cookie header."""
    parts = [part.strip() for part in header_value.split(";")[1:] if part.strip()]
    flags = {p.lower() for p in parts if "=" not in p}
    attrs = {}
    for part in parts:
        if "=" in part:
            k, v = part.split("=", 1)
            attrs[k.strip().lower()] = v.strip()
    return flags, attrs


@tagged("post_install", "-at_install")
class TestCookieHardeningUnit(TransactionCase):
    """Verify FutureResponse and Response set_cookie enforce Secure, HttpOnly, and SameSite != None."""

    def _emit_cookie(self, cls, *args, **kwargs):
        """Invoke cls.set_cookie outside a live WSGI request and return the Set-Cookie header."""
        resp = cls()
        with patch.object(http, "request", MagicMock(db=None)):
            resp.set_cookie(*args, **kwargs)
        headers = resp.headers.getlist("Set-Cookie")
        self.assertEqual(len(headers), 1)
        return headers[0]

    def test_hardened_cookies_get_flags_even_when_explicitly_none_or_relaxed(self):
        """session_id and frontend_lang must never drop Secure, HttpOnly, or SameSite."""
        cases = [
            {},
            {"secure": False, "httponly": False, "samesite": None},
            {"secure": False, "httponly": False, "samesite": "None"},
            {"secure": False, "httponly": False, "samesite": "none"},
        ]
        for cls in (http.FutureResponse, http.Response):
            for cookie_name in ("session_id", "frontend_lang"):
                for kwargs in cases:
                    header = self._emit_cookie(cls, cookie_name, "val", **kwargs)
                    flags, attrs = _parse_cookie_flags(header)
                    self.assertIn("secure", flags, f"{cls.__name__} {cookie_name} {kwargs}: {header}")
                    self.assertIn("httponly", flags, f"{cls.__name__} {cookie_name} {kwargs}: {header}")
                    self.assertEqual(attrs.get("samesite"), "Lax", f"{cls.__name__} {cookie_name} {kwargs}: {header}")

    def test_positional_arguments_are_hardened_without_type_error(self):
        """Positional set_cookie calls must not crash and must still enforce all three flags."""
        for cls in (http.FutureResponse, http.Response):
            header = self._emit_cookie(
                cls, "session_id", "sid-pos", None, None, "/", None, False, False, "None"
            )
            flags, attrs = _parse_cookie_flags(header)
            self.assertIn("secure", flags)
            self.assertIn("httponly", flags)
            self.assertEqual(attrs.get("samesite"), "Lax")

    def test_strict_samesite_is_preserved_not_relaxed(self):
        """Hardening may only make cookies stricter, never downgrade SameSite=Strict to Lax."""
        for cls in (http.FutureResponse, http.Response):
            header = self._emit_cookie(cls, "session_id", "sid-strict", samesite="Strict")
            flags, attrs = _parse_cookie_flags(header)
            self.assertIn("secure", flags)
            self.assertIn("httponly", flags)
            self.assertEqual(attrs.get("samesite"), "Strict")

    def test_unrelated_cookie_keeps_its_original_flags(self):
        """Cookies outside the hardened allowlist are left untouched."""
        header = self._emit_cookie(
            http.FutureResponse, "aei_misc", "1", secure=False, httponly=False, samesite=None
        )
        flags, attrs = _parse_cookie_flags(header)
        self.assertNotIn("secure", flags)
        self.assertNotIn("httponly", flags)
        self.assertNotIn("samesite", attrs)


@tagged("post_install", "-at_install")
class TestCookieHardeningHttp(HttpCase):
    """Verify HTTP responses emit hardened cookies even without X-Forwarded-Proto."""

    def test_login_page_sets_hardened_session_cookie_without_forwarded_proto(self):
        """GET /web/login over plain HTTP must emit session_id with Secure, HttpOnly, SameSite!=None."""
        resp = self.url_open("/web/login")
        self.assertEqual(resp.status_code, 200)
        set_cookies = resp.raw.headers.getlist("Set-Cookie") if hasattr(resp.raw.headers, "getlist") else [
            resp.headers.get("Set-Cookie", "")
        ]
        session_headers = [h for h in set_cookies if h.startswith("session_id=")]
        self.assertTrue(session_headers, f"No session_id cookie in {set_cookies}")
        flags, attrs = _parse_cookie_flags(session_headers[-1])
        self.assertIn("secure", flags)
        self.assertIn("httponly", flags)
        self.assertIn(attrs.get("samesite"), ("Lax", "Strict"))
