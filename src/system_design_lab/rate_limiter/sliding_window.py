"""Thread-safe Sliding Window Log rate limiter with deterministic clock injection."""

from __future__ import annotations

from collections import deque
import threading
import time
from typing import Callable

from .token_bucket import RateLimitResult


class SlidingWindowLogRateLimiter:
    """Exact per-key Sliding Window Log rate limiter.

    Tracks request timestamps within the trailing ``window_seconds`` interval.
    Guarantees strict adherence to ``max_requests`` across any rolling window,
    at the cost of O(max_requests) memory per active key.
    """

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._logs: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> RateLimitResult:
        """Check and record a request for ``key``."""
        now = self._clock()
        cutoff = now - self.window_seconds

        with self._lock:
            timestamps = self._logs.get(key)
            if timestamps is None:
                timestamps = deque()
                self._logs[key] = timestamps

            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) < self.max_requests:
                timestamps.append(now)
                remaining = self.max_requests - len(timestamps)
                return RateLimitResult(allowed=True, remaining=remaining, retry_after=0.0)

            retry_after = max(0.0, (timestamps[0] + self.window_seconds) - now)
            return RateLimitResult(allowed=False, remaining=0, retry_after=retry_after)

    def reset(self, key: str | None = None) -> None:
        """Reset state for a single key, or all keys when ``key`` is ``None``."""
        with self._lock:
            if key is None:
                self._logs.clear()
            else:
                self._logs.pop(key, None)
