"""Unit tests for Token Bucket and Sliding Window Log rate limiters."""

from __future__ import annotations

import threading
import unittest

from system_design_lab.rate_limiter import (
    SlidingWindowLogRateLimiter,
    TokenBucketRateLimiter,
)


class FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestTokenBucketRateLimiter(unittest.TestCase):
    def test_burst_up_to_capacity_and_deny(self) -> None:
        clock = FakeClock()
        limiter = TokenBucketRateLimiter(capacity=3, refill_rate=1.0, clock=clock)

        self.assertTrue(limiter.allow("u1").allowed)
        self.assertTrue(limiter.allow("u1").allowed)
        res3 = limiter.allow("u1")
        self.assertTrue(res3.allowed)
        self.assertEqual(res3.remaining, 0)

        denied = limiter.allow("u1")
        self.assertFalse(denied.allowed)
        self.assertAlmostEqual(denied.retry_after, 1.0)

    def test_refill_over_time_capped_at_capacity(self) -> None:
        clock = FakeClock()
        limiter = TokenBucketRateLimiter(capacity=2, refill_rate=2.0, clock=clock)

        self.assertTrue(limiter.allow("u1", tokens=2).allowed)
        self.assertFalse(limiter.allow("u1").allowed)

        clock.advance(0.25)
        denied = limiter.allow("u1")
        self.assertFalse(denied.allowed)
        self.assertAlmostEqual(denied.retry_after, 0.25)

        clock.advance(10.0)
        res = limiter.allow("u1")
        self.assertTrue(res.allowed)
        self.assertEqual(res.remaining, 1)

    def test_keys_are_isolated(self) -> None:
        clock = FakeClock()
        limiter = TokenBucketRateLimiter(capacity=1, refill_rate=0.5, clock=clock)

        self.assertTrue(limiter.allow("alice").allowed)
        self.assertFalse(limiter.allow("alice").allowed)
        self.assertTrue(limiter.allow("bob").allowed)

    def test_request_larger_than_capacity_is_rejected(self) -> None:
        limiter = TokenBucketRateLimiter(capacity=2, refill_rate=1.0, clock=FakeClock())
        res = limiter.allow("u1", tokens=5)
        self.assertFalse(res.allowed)
        self.assertEqual(res.retry_after, float("inf"))

    def test_reset_single_and_all(self) -> None:
        limiter = TokenBucketRateLimiter(capacity=1, refill_rate=0.1, clock=FakeClock())
        self.assertTrue(limiter.allow("a").allowed)
        self.assertTrue(limiter.allow("b").allowed)

        limiter.reset("a")
        self.assertTrue(limiter.allow("a").allowed)
        self.assertFalse(limiter.allow("b").allowed)

        limiter.reset()
        self.assertTrue(limiter.allow("b").allowed)

    def test_invalid_arguments(self) -> None:
        with self.assertRaises(ValueError):
            TokenBucketRateLimiter(capacity=0, refill_rate=1.0)
        with self.assertRaises(ValueError):
            TokenBucketRateLimiter(capacity=1, refill_rate=0.0)
        limiter = TokenBucketRateLimiter(capacity=2, refill_rate=1.0)
        with self.assertRaises(ValueError):
            limiter.allow("u1", tokens=0)

    def test_thread_safety_under_contention(self) -> None:
        clock = FakeClock()
        capacity = 50
        limiter = TokenBucketRateLimiter(capacity=capacity, refill_rate=0.001, clock=clock)
        allowed_count = 0
        lock = threading.Lock()

        def worker() -> None:
            nonlocal allowed_count
            for _ in range(10):
                if limiter.allow("shared").allowed:
                    with lock:
                        allowed_count += 1

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(allowed_count, capacity)


class TestSlidingWindowLogRateLimiter(unittest.TestCase):
    def test_exact_rolling_window_boundary(self) -> None:
        clock = FakeClock()
        limiter = SlidingWindowLogRateLimiter(max_requests=3, window_seconds=10.0, clock=clock)

        for t in [0.0, 2.0, 5.0]:
            clock.now = t
            self.assertTrue(limiter.allow("u1").allowed)

        clock.now = 6.0
        denied = limiter.allow("u1")
        self.assertFalse(denied.allowed)
        self.assertAlmostEqual(denied.retry_after, 4.0)

        # At t=10.0, timestamp 0.0 expires from the rolling window.
        clock.now = 10.0
        allowed = limiter.allow("u1")
        self.assertTrue(allowed.allowed)
        self.assertEqual(allowed.remaining, 0)

        # Still denied until t=12.0 when timestamp 2.0 expires.
        clock.now = 11.0
        denied2 = limiter.allow("u1")
        self.assertFalse(denied2.allowed)
        self.assertAlmostEqual(denied2.retry_after, 1.0)

    def test_keys_isolated_and_reset(self) -> None:
        clock = FakeClock()
        limiter = SlidingWindowLogRateLimiter(max_requests=1, window_seconds=5.0, clock=clock)

        self.assertTrue(limiter.allow("alice").allowed)
        self.assertFalse(limiter.allow("alice").allowed)
        self.assertTrue(limiter.allow("bob").allowed)

        limiter.reset("alice")
        self.assertTrue(limiter.allow("alice").allowed)

    def test_invalid_arguments(self) -> None:
        with self.assertRaises(ValueError):
            SlidingWindowLogRateLimiter(max_requests=0, window_seconds=10.0)
        with self.assertRaises(ValueError):
            SlidingWindowLogRateLimiter(max_requests=1, window_seconds=-1.0)


if __name__ == "__main__":
    unittest.main()
