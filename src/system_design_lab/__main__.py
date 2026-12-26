"""Command-line demo runner for System Design Lab modules."""

from __future__ import annotations

import argparse
import sys

from .consistent_hash import ConsistentHashRing
from .lru_cache import LRUCache
from .lfu_cache import LFUCache
from .bloom_filter import BloomFilter
from .load_balancer import (
    Backend,
    RoundRobinBalancer,
    WeightedRoundRobinBalancer,
    LeastConnectionsBalancer,
    ConsistentHashLoadBalancer,
)
from .rate_limiter import (
    FixedWindowCounterRateLimiter,
    SlidingWindowCounterRateLimiter,
    SlidingWindowLogRateLimiter,
    TokenBucketRateLimiter,
)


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


def _demo_rate_limiter_counters() -> int:
    print("=== Rate Limiter Counters Simulation ===")

    print("\n1. Fixed Window Counter (max_requests=3, window=10s)")
    fw_clock = _StepClock()
    fw = FixedWindowCounterRateLimiter(max_requests=3, window_seconds=10.0, clock=fw_clock)
    for t in [1.0, 3.0, 8.0, 9.5, 10.5, 12.0]:
        fw_clock.now = t
        res = fw.allow("user:charlie")
        status = "ALLOW" if res.allowed else "DENY "
        print(f"  t={t:>4.1f}s  request    -> {status}  remaining={res.remaining}  retry_after={res.retry_after:.2f}s")

    print("\n2. Sliding Window Counter (max_requests=3, window=10s)")
    swc_clock = _StepClock()
    swc = SlidingWindowCounterRateLimiter(max_requests=3, window_seconds=10.0, clock=swc_clock)
    for t in [8.0, 9.0, 9.5, 10.5]:
        swc_clock.now = t
        res = swc.allow("user:dave")
        status = "ALLOW" if res.allowed else "DENY "
        print(f"  t={t:>4.1f}s  request    -> {status}  remaining={res.remaining}  retry_after={res.retry_after:.2f}s")

    return 0


def _demo_consistent_hash() -> int:
    print("=== Consistent Hashing Ring with Virtual Nodes Simulation ===")
    ring = ConsistentHashRing(replicas=50, nodes=["cache-node-1", "cache-node-2", "cache-node-3"])
    print(f"Initial Nodes: {ring.nodes}")

    keys = ["session:1001", "session:1002", "session:1003", "session:1004", "session:1005"]
    print("\nRouting Keys to Nodes:")
    for k in keys:
        node = ring.get_node(k)
        print(f"  {k} -> {node}")

    print("\nAdding 'cache-node-4'...")
    ring.add_node("cache-node-4")
    for k in keys:
        node = ring.get_node(k)
        print(f"  {k} -> {node}")

    print("\nRemoving 'cache-node-1'...")
    ring.remove_node("cache-node-1")
    for k in keys:
        node = ring.get_node(k)
        print(f"  {k} -> {node}")

    return 0


def _demo_lru_cache() -> int:
    print("=== LRU Cache with TTL Simulation ===")
    clock = _StepClock(100.0)
    cache = LRUCache[str, str](capacity=2, clock=clock)

    cache.put("k1", "val1")
    cache.put("k2", "val2")
    print(f"Put k1, k2. Keys: {cache.keys()}")

    print(f"Get k1 -> {cache.get('k1')}")
    cache.put("k3", "val3")
    print(f"Put k3 (capacity=2, evicts k2). Keys: {cache.keys()}")
    print(f"Get k2 -> {cache.get('k2')}")

    print("\nAdding item with TTL=5s...")
    cache.put("k4", "val4", ttl=5.0)
    print(f"Get k4 at t=100.0s -> {cache.get('k4')}")

    clock.advance(6.0)
    print(f"Get k4 at t=106.0s (expired) -> {cache.get('k4')}")

    return 0


def _demo_lfu_cache() -> int:
    print("=== LFU Cache Simulation ===")
    cache = LFUCache[str, str](capacity=2)

    cache.put("a", "1")
    cache.put("b", "2")
    print(f"Put a, b. Keys: {cache.keys()}")

    print(f"Get a -> {cache.get('a')}")
    cache.put("c", "3")
    print(f"Put c (capacity=2, evicts b). Keys: {cache.keys()}")
    print(f"Get b -> {cache.get('b')}")

    return 0


def _demo_load_balancer() -> int:
    print("=== Load Balancer Simulation ===")
    print("\n1. Round Robin")
    rr = RoundRobinBalancer([Backend("server-1"), Backend("server-2")])
    for _ in range(3):
        b = rr.next_backend()
        print(f"  Routed to: {b.id if b else None}")

    print("\n2. Weighted Round Robin")
    wrr = WeightedRoundRobinBalancer([Backend("server-A", weight=3), Backend("server-B", weight=1)])
    for _ in range(4):
        b = wrr.next_backend()
        print(f"  Routed to: {b.id if b else None}")

    print("\n3. Least Connections")
    lc = LeastConnectionsBalancer([Backend("server-X"), Backend("server-Y")])
    b1 = lc.next_backend()
    print(f"  Routed to: {b1.id} (acquiring connection)")
    lc.acquire(b1.id)
    b2 = lc.next_backend()
    print(f"  Routed to: {b2.id} (least active connections)")
    return 0


def _demo_load_balancer_consistent_hash() -> int:
    print("=== Load Balancer: Consistent Hashing & Health-Check Routing Simulation ===")
    
    failed_nodes = {"server-2"}
    health_checker = lambda b: b.id not in failed_nodes

    backends = [Backend("server-1"), Backend("server-2"), Backend("server-3")]
    lb = ConsistentHashLoadBalancer(replicas=10, backends=backends, health_checker=health_checker)
    
    print(f"Initial Ring Nodes (healthy only): {lb.ring.nodes}")

    keys = ["user:101", "user:102", "user:103", "user:104"]
    print("\nRouting requests while server-2 is down:")
    for k in keys:
        b = lb.next_backend(k)
        print(f"  Key {k} -> Backend {b.id if b else None}")

    print("\nSimulating recovery of server-2...")
    failed_nodes.clear()
    lb.check_health()
    print(f"Ring Nodes after health check recovery: {lb.ring.nodes}")

    print(
        "\nRouting requests after recovery:"
    )
    for k in keys:
        b = lb.next_backend(k)
        print(f"  Key {k} -> Backend {b.id if b else None}")

    return 0


def _demo_bloom_filter() -> int:
    print("=== Bloom Filter Simulation ===")
    bf = BloomFilter(capacity=1000, false_positive_rate=0.01)
    print(f"Bloom Filter created with capacity=1000, target_fpr=0.01")
    print(f"Calculated bit array size (m): {bf.size} bits")
    print(f"Calculated hash functions (k): {bf.num_hashes}")

    emails = ["alice@example.com", "bob@example.com", "charlie@example.com"]
    print(f"\nAdding emails: {emails}")
    bf.update(emails)

    print("\nChecking membership:")
    for email in ["alice@example.com", "dave@example.com"]:
        present = email in bf
        print(f"  Is '{email}' in filter? -> {present}")

    print(f"\nCurrent item count: {bf.count}")
    print(f"Estimated FPR: {bf.estimated_false_positive_rate():.6f}")
    return 0


DEMOS = {
    "rate-limiter": _demo_rate_limiter,
    "rate-limiter-counters": _demo_rate_limiter_counters,
    "consistent-hash": _demo_consistent_hash,
    "lru-cache": _demo_lru_cache,
    "lfu-cache": _demo_lfu_cache,
    "load-balancer": _demo_load_balancer,
    "load-balancer-consistent-hash": _demo_load_balancer_consistent_hash,
    "bloom-filter": _demo_bloom_filter,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="system_design_lab",
        description="Run interactive demonstrations of system design building blocks.",
    )
    parser.add_argument(
        "module",
        nargs="*",
        default=["rate-limiter"],
        help="Which module demo to run.",
    )
    args = parser.parse_args(argv)
    
    mod = args.module[0] if isinstance(args.module, list) and args.module else args.module
    if mod not in DEMOS:
        mod = "rate-limiter"
    return DEMOS[mod]()


if __name__ == "__main__":
    sys.exit(main())
