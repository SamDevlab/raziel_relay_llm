"""Optional API key authentication and bounded per-key rolling request limits."""
from collections import deque
from hashlib import sha256
from hmac import compare_digest
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException


class ApiAccess:
    """Per-process access control; only configured keys can allocate rate-limit state."""

    def __init__(self, keys=(), limit=60, clock=monotonic):
        if limit < 1:
            raise ValueError("RAZIEL_RATE_LIMIT_PER_MINUTE must be positive")
        self._keys = tuple(dict.fromkeys(sha256(key.encode()).digest() for key in keys))
        self._requests = {key: deque() for key in self._keys}
        self._limit = limit
        self._clock = clock
        self._lock = Lock()

    @property
    def enabled(self):
        """Whether at least one key is configured."""
        return bool(self._keys)

    def authorize(self, supplied):
        """Reject missing/invalid keys and limit each authenticated key to a rolling minute."""
        if not self.enabled:
            return
        digest = sha256((supplied or "").encode()).digest()
        matched = None
        for key in self._keys:
            if compare_digest(key, digest):
                matched = key
        if matched is None:
            raise HTTPException(401, "Missing or invalid API key")
        with self._lock:
            now = self._clock()
            requests = self._requests[matched]
            while requests and requests[0] <= now - 60:
                requests.popleft()
            if len(requests) >= self._limit:
                retry = max(1, ceil(requests[0] + 60 - now))
                raise HTTPException(
                    429, "Rate limit exceeded", headers={"Retry-After": str(retry)}
                )
            requests.append(now)


def csv_values(value):
    """Parse a comma-separated environment setting, ignoring empty entries."""
    return tuple(dict.fromkeys(part.strip() for part in value.split(",") if part.strip()))
