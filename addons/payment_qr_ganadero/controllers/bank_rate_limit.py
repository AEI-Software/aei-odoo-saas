# -*- coding: utf-8 -*-
"""In-memory sliding-window attempt counters for the public bank endpoints (/login and /payments).

This is the Odoo layer of a defense in depth: Cloudflare and Traefik rate-limit the same paths
before the request reaches the pod. Counters live per worker process, which is enough to stop
a single address from hammering the endpoints.
"""

import threading
import time

_MAX_TRACKED_ADDRESSES = 5000


class SlidingWindowLimiter:
    """Allow at most `limit` hits per key within the last `window_s` seconds."""

    def __init__(self, limit, window_s):
        """Create an empty limiter."""
        self.limit = limit
        self.window_s = window_s
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key, now=None):
        """Register one attempt for `key`; return False when it exceeds the limit."""
        now = time.monotonic() if now is None else now
        cutoff = now - self.window_s
        with self._lock:
            recent = [hit for hit in self._hits.get(key, ()) if hit > cutoff]
            allowed = len(recent) < self.limit
            if allowed:
                recent.append(now)
            self._hits[key] = recent
            if len(self._hits) > _MAX_TRACKED_ADDRESSES:
                self._forget_idle_keys(cutoff)
            return allowed

    def reset(self):
        """Forget every counted attempt."""
        with self._lock:
            self._hits.clear()

    def _forget_idle_keys(self, cutoff):
        """Drop addresses with no attempt inside the window so memory stays bounded."""
        self._hits = {key: hits for key, hits in self._hits.items() if hits and hits[-1] > cutoff}


# Bank traffic is a handful of requests per minute; these ceilings only stop abuse.
LIMITERS = {
    'login': SlidingWindowLimiter(limit=10, window_s=60),
    'payments': SlidingWindowLimiter(limit=60, window_s=60),
}
