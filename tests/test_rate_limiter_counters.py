from __future__ import annotations

import unittest

from system_design_lab.rate_limiter import (
    FixedWindowCounterRateLimiter,
    SlidingWindowCounterRateLimiter,
)


class StepClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now


class TestFixedWindowCounterRateLimiter(unittest.TestCase):
    def test_basic_allowing_and_blocking(self) -> None:
        clock = StepClock(0.0)
        limiter = FixedWindowCounterRateLimiter(max_requests=2, window_seconds=10.0, clock=clock)

        res1 = limiter.allow("user:1")
        self.assertTrue(res1.allowed)
        self.assertEqual(res1.remaining, 1)

        res2 = limiter.allow("user:1")
        self.assertTrue(res2.allowed)
        self.assertEqual(res2.remaining, 0)

        res3 = limiter.allow("user:1")
        self.assertFalse(res3.allowed)
        self.assertEqual(res3.remaining, 0)

    def test_window_reset(self) -> None:
        clock = StepClock(0.0)
        limiter = FixedWindowCounterRateLimiter(max_requests=1, window_seconds=10.0, clock=clock)

        res1 = limiter.allow("user:1")
        self.assertTrue(res1.allowed)

        clock.now = 5.0
        res2 = limiter.allow("user:1")
        self.assertFalse(res2.allowed)

        clock.now = 10.0
        res3 = limiter.allow("user:1")
        self.assertTrue(res3.allowed)

    def test_invalid_params(self) -> None:
        with self.assertRaises(ValueError):
            FixedWindowCounterRateLimiter(max_requests=0, window_seconds=10.0)
        with self.assertRaises(ValueError):
            FixedWindowCounterRateLimiter(max_requests=5, window_seconds=-1.0)
        
        limiter = FixedWindowCounterRateLimiter(max_requests=5, window_seconds=10.0)
        with self.assertRaises(ValueError):
            limiter.allow("user:1", count=0)


class TestSlidingWindowCounterRateLimiter(unittest.TestCase):
    def test_sliding_window_counter_behavior(self) -> None:
        clock = StepClock(0.0)
        limiter = SlidingWindowCounterRateLimiter(max_requests=10, window_seconds=10.0, clock=clock)

        # Fill window 0 completely
        clock.now = 5.0
        for _ in range(10):
            self.assertTrue(limiter.allow("user:1").allowed)

        # At t=15.0 (halfway through window 1), weight of window 0 is 0.5
        # Estimated count = 10 * 0.5 + 0 = 5
        clock.now = 15.0
        res = limiter.allow("user:1", count=3)
        self.assertTrue(res.allowed)

    def test_invalid_params(self) -> None:
        with self.assertRaises(ValueError):
            SlidingWindowCounterRateLimiter(max_requests=0, window_seconds=10.0)
        with self.assertRaises(ValueError):
            SlidingWindowCounterRateLimiter(max_requests=5, window_seconds=0.0)
        
        limiter = SlidingWindowCounterRateLimiter(max_requests=5, window_seconds=10.0)
        with self.assertRaises(ValueError):
            limiter.allow("user:1", count=-1)


if __name__ == "__main__":
    unittest.main()
