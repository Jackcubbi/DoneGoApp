"""Small in-memory sliding-window limiter for search endpoints.

Each app process keeps its own window. That's enough to stop casual scraping of
the firm and people searches; it isn't meant as a hard security boundary.
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException

_hits: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def check(key: str, limit: int, window_seconds: int) -> None:
    """Record one hit for `key`; raise 429 once `limit` hits fall inside the window."""
    now = time.monotonic()
    with _lock:
        q = _hits[key]
        while q and now - q[0] > window_seconds:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(status_code=429, detail="Too many searches")
        q.append(now)
        # Drop idle keys now and then so the dict doesn't grow forever
        if len(_hits) > 10000:
            for k in [k for k, v in _hits.items() if not v or now - v[-1] > window_seconds]:
                del _hits[k]


def reset() -> None:
    """Tests only."""
    with _lock:
        _hits.clear()
