# 02 — Rate Limiter: Fixed Window Counter & Sliding Window Counter

Fixed Window Counter and Sliding Window Counter algorithms provide memory-efficient rate limiting with O(1) state complexity per client key.

## Request Flow

```mermaid
flowchart LR
    C[Client Request] --> GW[API Gateway]
    GW --> RL{Counter Rate Limiter}
    RL -->|Allowed| S[Upstream Service]
    RL -->|Denied| E["429 Too Many Requests"]
```

## Implemented Algorithms

### 1. Fixed Window Counter (`FixedWindowCounterRateLimiter`)
- Divides timeline into fixed-size windows (e.g. 10 seconds).
- Resets counter at each window boundary.
- **Time**: O(1). **Space**: O(active keys).

### 2. Sliding Window Counter (`SlidingWindowCounterRateLimiter`)
- Blends previous window count with current window count using sliding weights.
- Smooths out spike issues at fixed window boundaries.
- **Time**: O(1). **Space**: O(active keys).

## Run It

```bash
PYTHONPATH=src python3 -m system_design_lab rate-limiter-counters
PYTHONPATH=src python3 -m unittest tests.test_rate_limiter_counters -v
```
