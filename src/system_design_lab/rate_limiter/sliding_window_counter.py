from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after: float


class SlidingWindowCounterRateLimiter:
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.clock = clock
        self._counters: dict[str, tuple[int, int]] = {}

    def allow(self, key: str, count: int = 1) -> RateLimitResult:
        if count <= 0:
            raise ValueError("count must be positive")

        now = self.clock()
        window_id = int(now // self.window_seconds)
        window_start = window_id * self.window_seconds
        elapsed = now - window_start
        weight = max(0.0, 1.0 - (elapsed / self.window_seconds))

        prev_window_id = window_id - 1
        curr_window_id, curr_count, prev_count = self._get_counters(key, window_id, prev_window_id)

        estimated_count = int(prev_count * weight) + curr_count

        if estimated_count + count <= self.max_requests:
            curr_count += count
            self._counters[key] = (window_id, curr_count)
            self._store_prev_if_needed(key, window_id, curr_count, prev_window_id, prev_count)
            remaining = max(0, self.max_requests - (int(prev_count * weight) + curr_count))
            return RateLimitResult(allowed=True, remaining=remaining, retry_after=0.0)
        else:
            retry_after = max(0.0, (window_start + self.window_seconds) - now)
            remaining = max(0, self.max_requests - estimated_count)
            return RateLimitResult(allowed=False, remaining=remaining, retry_after=retry_after)

    def _get_counters(self, key: str, window_id: int, prev_window_id: int) -> tuple[int, int, int]:
        if key not in self._counters:
            return window_id, 0, 0
        stored_window_id, stored_curr_count = self._counters[key]
        
        if stored_window_id == window_id:
            return window_id, stored_curr_count, 0
        elif stored_window_id == prev_window_id:
            return window_id, 0, stored_curr_count
        else:
            return window_id, 0, 0

    def _store_prev_if_needed(
        self, key: str, window_id: int, curr_count: int, prev_window_id: int, old_prev_count: int
    ) -> None:
        self._counters[key] = (window_id, curr_count)
