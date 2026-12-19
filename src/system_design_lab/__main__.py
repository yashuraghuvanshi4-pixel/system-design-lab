"""Command-line demo runner for System Design Lab modules."""

from __future__ import annotations

import argparse
import sys

from .rate_limiter import SlidingWindowLogRateLimiter, TokenBucketRateLimiter


class _StepClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _demo_rate_limiter() -> int:
    print("=== Rate Limiter Simulation ===")

    print("\n1. Token Bucket (capacity=4, refill_rate=2 req/s)")
    tb_clock = _StepClock()
    tb = TokenBucketRateLimiter(capacity=4, refill_rate=2.0, clock=tb_clock)
    for t, label in [(0.0, "burst-1"), (0.0, "burst-2"), (0.0, "burst-3"), (0.0, "burst-4"), (0.0, "burst-5"), (0.5, "after-0.5s"), (1.0, "after-1.0s")]:
        tb_clock.now = t
        res = tb.allow("user:alice")
        status = "ALLOW" if res.allowed else "DENY "
        print(f"  t={t:>3.1f}s  {label:<10} -> {status}  remaining={res.remaining}  retry_after={res.retry_after:.2f}s")

    print("\n2. Sliding Window Log (max_requests=3, window=10s)")
    sw_clock = _StepClock()
    sw = SlidingWindowLogRateLimiter(max_requests=3, window_seconds=10.0, clock=sw_clock)
    for t in [0.0, 2.0, 5.0, 6.0, 10.0, 11.0]:
        sw_clock.now = t
        res = sw.allow("user:bob")
        status = "ALLOW" if res.allowed else "DENY "
        print(f"  t={t:>4.1f}s  request    -> {status}  remaining={res.remaining}  retry_after={res.retry_after:.2f}s")

    return 0


DEMOS = {
    "rate-limiter": _demo_rate_limiter,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="system_design_lab",
        description="Run interactive demonstrations of system design building blocks.",
    )
    parser.add_argument(
        "module",
        nargs="?",
        default="rate-limiter",
        choices=sorted(DEMOS.keys()),
        help="Which module demo to run.",
    )
    args = parser.parse_args(argv)
    return DEMOS[args.module]()


if __name__ == "__main__":
    sys.exit(main())
