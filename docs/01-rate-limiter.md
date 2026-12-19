# 01 — Rate Limiter (Token Bucket & Sliding Window Log)

Rate limiters protect APIs and downstream services from overload, abuse, and cascading failures by enforcing request budgets per client key (user ID, API key, IP address).

## Request Flow

```mermaid
flowchart LR
    C[Client Request] --> GW[API Gateway]
    GW --> RL{Rate Limiter}
    RL -->|Allowed| S[Upstream Service]
    RL -->|Denied| E["429 Too Many Requests + Retry-After"]
```

## Implemented Algorithms

### 1. Token Bucket (`TokenBucketRateLimiter`)
- Each key holds a bucket of up to `capacity` tokens refilling continuously at `refill_rate` tokens/second.
- Supports controlled bursts up to `capacity`.
- **Time**: O(1) per check. **Space**: O(active keys).

### 2. Sliding Window Log (`SlidingWindowLogRateLimiter`)
- Stores request timestamps per key in a bounded `deque`.
- Evicts timestamps older than `now - window_seconds` before evaluating the quota.
- Eliminates fixed-window boundary bursts with exact enforcement.
- **Time**: amortized O(1) per check. **Space**: O(max_requests × active keys).

## Comparison

| Algorithm | Memory / Key | Burst Handling | Boundary Accuracy |
| --- | --- | --- | --- |
| Token Bucket | O(1) | Allows bursts up to `capacity` | Smooth average rate |
| Sliding Window Log | O(max_requests) | Exact rolling cap | Exact |

## Production Considerations
- **Distributed state**: Move counters/scripts to Redis using atomic Lua scripts when running multiple API gateway instances.
- **Clock skew**: Use monotonic clocks inside a single node, or server-side Redis `TIME` across nodes.
- **Eviction**: Expire idle keys via TTL to prevent unbounded memory growth.
- **Response headers**: Return `X-RateLimit-Remaining` and `Retry-After` derived from `RateLimitResult`.

## Run It

```bash
PYTHONPATH=src python3 -m system_design_lab rate-limiter
PYTHONPATH=src python3 -m unittest tests.test_rate_limiter -v
```
