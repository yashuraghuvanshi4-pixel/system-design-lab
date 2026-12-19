from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after: float


class FixedWindowCounterRateLimiter:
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
        self._windows: dict[str, tuple[int, int]] = {}

    def allow(self, key: str, count: int = 1) -> RateLimitResult:
        if count <= 0:
            raise ValueError("count must be positive")

        now = self.clock()
        window_id = int(now // self.window_seconds)
        window_start = window_id * self.window_seconds
        window_end = window_start + self.window_seconds
        retry_after = max(0.0, window_end - now)

        current_window_id, current_count = self._windows.get(key, (-1, 0))

        if current_window_id != window_id:
            current_count = 0
            current_window_id = window_id

        if current_count + count <= self.max_requests:
            current_count += count
            self._windows[key] = (current_window_id, current_count)
            remaining = self.max_requests - current_count
            return RateLimitResult(allowed=True, remaining=remaining, retry_after=0.0)
        else:
            remaining = max(0, self.max_requests - current_count)
            return RateLimitResult(allowed=False, remaining=remaining, retry_after=retry_after)
