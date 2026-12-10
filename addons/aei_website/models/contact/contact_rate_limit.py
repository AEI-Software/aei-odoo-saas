"""Per-IP sliding-window rate limiter for /contactus/submit (application-layer defense)."""
from collections import deque
import threading
import time

from odoo import api, models

PARAM_RATE_LIMIT_MAX = "aei_website.contact_rate_limit_max"
PARAM_RATE_LIMIT_WINDOW = "aei_website.contact_rate_limit_window"

DEFAULT_MAX_REQUESTS = 5
DEFAULT_WINDOW_SECONDS = 600
MAX_TRACKED_IPS = 4096

_LOCK = threading.Lock()
_BUCKETS = {}


class WebsiteContactRateLimit(models.Model):
    """Provides configurable per-IP rate limiting for public /contactus submissions."""

    _inherit = "website"

    @api.model
    def _aei_rate_limit_config(self):
        """Read (max_requests, window_seconds) from ir.config_parameter with safe bounds."""
        params = self.env["ir.config_parameter"].sudo()
        max_req = self._aei_parse_positive_int(
            params.get_param(PARAM_RATE_LIMIT_MAX), DEFAULT_MAX_REQUESTS, 1, 100
        )
        window = self._aei_parse_positive_int(
            params.get_param(PARAM_RATE_LIMIT_WINDOW), DEFAULT_WINDOW_SECONDS, 10, 86400
        )
        return max_req, window

    @api.model
    def _aei_parse_positive_int(self, raw_value, default_value, min_val, max_val):
        """Parse a bounded positive integer or fall back to default_value."""
        try:
            parsed = int(str(raw_value).strip())
        except (TypeError, ValueError):
            return default_value
        if min_val <= parsed <= max_val:
            return parsed
        return default_value

    @api.model
    def aei_check_contact_rate_limit(self, client_ip):
        """Record an attempt for client_ip and return True when within the configured quota."""
        max_req, window = self._aei_rate_limit_config()
        key = (client_ip or "unknown").strip()[:64]
        now = time.monotonic()
        cutoff = now - window
        with _LOCK:
            if len(_BUCKETS) >= MAX_TRACKED_IPS and key not in _BUCKETS:
                # Evict stale entries before accepting a new IP bucket to cap memory usage.
                stale = [ip for ip, stamps in _BUCKETS.items() if not stamps or stamps[-1] <= cutoff]
                for ip in stale:
                    del _BUCKETS[ip]
                if len(_BUCKETS) >= MAX_TRACKED_IPS:
                    _BUCKETS.clear()
            bucket = _BUCKETS.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_req:
                return False
            bucket.append(now)
            return True

    @api.model
    def aei_clear_contact_rate_limit(self):
        """Reset in-memory contact rate-limit buckets (used by automated tests)."""
        with _LOCK:
            _BUCKETS.clear()
