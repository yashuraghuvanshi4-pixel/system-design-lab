# System Design Lab

A daily, hands-on engineering repository of **runnable system design building blocks**, deterministic unit tests, benchmarks, and Mermaid architecture notes — implemented in clean, zero-dependency Python 3.

## Quick Start

```bash
# Run all unit tests
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Run a module simulation
PYTHONPATH=src python3 -m system_design_lab rate-limiter
```

Or with `make`:

```bash
make test
make demo
```

## Implemented Modules

| Day | Module | Code | Tests | Guide |
| --- | --- | --- | --- | --- |
| 01 | Token Bucket & Sliding Window Log Rate Limiter | [`rate_limiter/`](src/system_design_lab/rate_limiter/) | [`test_rate_limiter.py`](tests/test_rate_limiter.py) | [`01-rate-limiter.md`](docs/01-rate-limiter.md) |
| 02 | Fixed Window & Sliding Window Counter Rate Limiter | [`rate_limiter/`](src/system_design_lab/rate_limiter/) | [`test_rate_limiter_counters.py`](tests/test_rate_limiter_counters.py) | [`02-rate-limiter-counters.md`](docs/02-rate-limiter-counters.md) |
| 03 | Consistent Hashing Ring with Virtual Nodes | [`consistent_hash/`](src/system_design_lab/consistent_hash/) | [`test_consistent_hash.py`](tests/test_consistent_hash.py) | [`03-consistent-hash.md`](docs/03-consistent-hash.md) |
| 04 | LRU Cache (O(1) Doubly Linked List + Hash Map) with TTL | [`lru_cache/`](src/system_design_lab/lru_cache/) | [`test_lru_cache.py`](tests/test_lru_cache.py) | [`04-lru-cache.md`](docs/04-lru-cache.md) |
| 05 | LFU Cache (O(1) Frequency Buckets) | [`lfu_cache/`](src/system_design_lab/lfu_cache/) | [`test_lfu_cache.py`](tests/test_lfu_cache.py) | [`05-lfu-cache.md`](docs/05-lfu-cache.md) |
| 06 | Load Balancer: Round Robin, Weighted Round Robin & Least Connections | [`load_balancer/`](src/system_design_lab/load_balancer/) | [`test_load_balancer.py`](tests/test_load_balancer.py) | [`06-load-balancer.md`](docs/06-load-balancer.md) |
| 07 | Load Balancer: Consistent Hashing & Health-Check Routing | [`load_balancer/`](src/system_design_lab/load_balancer/) | [`test_load_balancer_consistent_hash.py`](tests/test_load_balancer_consistent_hash.py) | [`07-load-balancer-consistent-hash.md`](docs/07-load-balancer-consistent-hash.md) |
| 08 | Bloom Filter with Configurable False-Positive Rate | [`bloom_filter/`](src/system_design_lab/bloom_filter/) | [`test_bloom_filter.py`](tests/test_bloom_filter.py) | [`08-bloom-filter.md`](docs/08-bloom-filter.md) |

## Daily Roadmap & Progress

- See [`ROADMAP.md`](ROADMAP.md) for the upcoming 30-day build plan.
- See [`PROGRESS.md`](PROGRESS.md) for the chronological commit log.

## Repository Structure

```text
system-design-lab/
├── docs/                      # Architecture notes & Mermaid diagrams
├── src/system_design_lab/     # Zero-dependency Python implementations
├── tests/                     # Deterministic unit & concurrency tests
├── ROADMAP.md                 # Ordered backlog for daily builds
└── PROGRESS.md                # Daily build journal
```

## License

MIT — see [LICENSE](LICENSE).
