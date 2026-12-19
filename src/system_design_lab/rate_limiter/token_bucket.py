"""Thread-safe Token Bucket rate limiter with deterministic clock injection."""

from __future__ import annotations

from dataclasses import dataclass
import threading
import time
from typing import Callable


@dataclass(frozen=True)
class RateLimitResult:
    """Decision returned for each rate-limit check."""

    allowed: bool
    remaining: int
    retry_after: float


@dataclass
class _Bucket:
    tokens: float
    last_refill: float


class TokenBucketRateLimiter:
    """Per-key Token Bucket rate limiter.

    Tokens refill continuously at ``refill_rate`` tokens per second up to
    ``capacity``. Bursts up to ``capacity`` are permitted immediately.
    """

    def __init__(
        self,
        capacity: int,
        refill_rate: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_rate <= 0:
            raise ValueError("refill_rate must be positive")

        self.capacity = capacity
        self.refill_rate = refill_rate
        self._clock = clock
        self._buckets: dict[str, _Bucket] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, tokens: int = 1) -> RateLimitResult:
        """Attempt to consume ``tokens`` for ``key``."""
        if tokens <= 0:
            raise ValueError("tokens must be positive")
        if tokens > self.capacity:
            return RateLimitResult(allowed=False, remaining=0, retry_after=float("inf"))

        now = self._clock()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = _Bucket(tokens=float(self.capacity), last_refill=now)
                self._buckets[key] = bucket
            else:
                elapsed = max(0.0, now - bucket.last_refill)
                bucket.tokens = min(
                    float(self.capacity),
                    bucket.tokens + elapsed * self.refill_rate,
                )
                bucket.last_refill = now

            if bucket.tokens >= tokens:
                bucket.tokens -= tokens
                return RateLimitResult(
                    allowed=True,
                    remaining=int(bucket.tokens),
                    retry_after=0.0,
                )

            deficit = tokens - bucket.tokens
            retry_after = deficit / self.refill_rate
            return RateLimitResult(
                allowed=False,
                remaining=int(bucket.tokens),
                retry_after=retry_after,
            )

    def reset(self, key: str | None = None) -> None:
        """Reset state for a single key, or all keys when ``key`` is ``None``."""
        with self._lock:
            if key is None:
                self._buckets.clear()
            else:
                self._buckets.pop(key, None)
