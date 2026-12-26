# Daily Progress Log

Chronological log of daily System Design Lab commits.

## Day 01 — 2026-12-19
- **Module**: Rate Limiter (`TokenBucketRateLimiter` & `SlidingWindowLogRateLimiter`)
- **Highlights**:
  - Thread-safe per-key rate limiting with injectable monotonic clock for deterministic tests
  - CLI simulation (`python3 -m system_design_lab rate-limiter`)
  - 10 unit tests including burst handling, refill capping, rolling-window expiry, key isolation, and multi-threaded contention
  - Architecture doc with Mermaid request-flow diagram

## Day 02 — 2026-12-20

Implemented Fixed Window Counter and Sliding Window Counter rate limiters with deterministic tests, interactive CLI demos, and architecture documentation.

## Day 03 — 2026-12-21

Implemented **Consistent Hashing Ring with Virtual Nodes** under `src/system_design_lab/consistent_hash/` with binary search routing, replica placement, deterministic unit tests, and CLI demonstration.

## Day 04 — 2026-12-22

- Implemented **LRU Cache** with O(1) hash map and doubly linked list operations.
- Added configurable **TTL** support with injectable clock for deterministic time-based eviction testing.
- Created comprehensive unit tests in `tests/test_lru_cache.py` and architecture guide in `docs/04-lru-cache.md`.

## Day 05 — 2026-12-23

Implemented O(1) Least Frequently Used (LFU) cache with frequency buckets, doubly linked lists, deterministic tests, and architecture guide.

## Day 06 — 2026-12-24

Implemented robust load balancing algorithms including standard Round Robin, Smooth Weighted Round Robin, and Least Connections with active connection tracking, complete with unit tests and architecture notes.

## Day 07 — 2026-12-26

### Load Balancer: Consistent Hashing & Health-Check Routing
- Implemented `ConsistentHashLoadBalancer` combining consistent hashing rings with dynamic health-check probe integration in `src/system_design_lab/load_balancer/consistent_hash_balancer.py`.
- Added comprehensive unit tests in `tests/test_load_balancer_consistent_hash.py` verifying stateful remapping, health recovery, and connection tracking.
- Authored architecture guide with Mermaid diagram in `docs/07-load-balancer-consistent-hash.md`.
- Wired interactive simulation into `src/system_design_lab/__main__.py` under `load-balancer-consistent-hash`.

## Day 08 — 2026-12-26

### Bloom Filter with Configurable False-Positive Rate
- Implemented `BloomFilter` in `src/system_design_lab/bloom_filter/filter.py` supporting automatic optimal bit array size ($m$) and hash function count ($k$) derivation from capacity ($n$) and false-positive rate ($p$).
- Added comprehensive deterministic tests in `tests/test_bloom_filter.py` verifying true positive guarantees, bound false-positive rates, batch updates, and parameter validation.
- Authored architecture guide in `docs/08-bloom-filter.md` complete with a Mermaid diagram.
- Wired interactive demo into `src/system_design_lab/__main__.py` under `bloom-filter`.
