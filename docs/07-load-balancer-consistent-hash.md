# 07 — Load Balancer: Consistent Hashing & Health-Check Routing

Consistent hashing combined with active health-check routing provides stateful, sticky load balancing that gracefully absorbs backend failures and scale events without causing global cache or session remapping storms.

## Architecture Flow

```mermaid
flowchart LR
    C[Client Request] --> LB[Consistent Hash LB]
    subgraph LB Cluster
        R[Virtual Node Ring]
        HC[Health Checker] -->|Probe| B1[Backend 1 - Healthy]
        HC -->|Probe| B2[Backend 2 - Unhealthy]
        HC -->|Probe| B3[Backend 3 - Healthy]
        R -. excludes .-> B2
    end
    LB -->|Hash key -> VNode| B1
```

## Core Mechanics

1. **Consistent Hash Ring**: Client keys or session IDs are hashed onto a continuous ring using virtual nodes (`vnodes`) to ensure even distribution.
2. **Health-Check Integration**: Periodic health probes determine backend availability. Unhealthy backends are dynamically pruned from the hash ring.
3. **Minimal Key Remapping**: When a backend fails or recovers, only keys mapped directly to that backend are shifted to neighbors, preserving high cache hit ratios in downstream caches.

## Production Considerations

- **Thundering Herd / Hotspots**: Virtual nodes mitigate key skew across heterogeneous hardware.
- **Flapping Detection**: Guard against rapid up/down status flapping by introducing hysteresis or failure threshold counters.

## Run It

```bash
PYTHONPATH=src python3 -m system_design_lab load-balancer-consistent-hash
PYTHONPATH=src python3 -m unittest tests.test_load_balancer_consistent_hash -v
```
