# 06 — Load Balancer (Round Robin, Weighted Round Robin & Least Connections)

Load balancers distribute incoming client requests across a pool of backend servers to optimize resource utilization, throughput, and fault tolerance.

## Request Distribution Flow

```mermaid
flowchart LR
    C[Client Requests] --> LB[Load Balancer]
    LB -->|Strategy| B1[Backend 1]
    LB -->|Strategy| B2[Backend 2]
    LB -->|Strategy| B3[Backend 3]
```

## Implemented Algorithms

### 1. Round Robin (`RoundRobinBalancer`)
- Distributes requests sequentially across the backend list in circular order.
- **Time**: O(1). **Space**: O(N).

### 2. Weighted Round Robin (`WeightedRoundRobinBalancer`)
- Allocates traffic proportional to server capacity weights using smooth weighted round-robin distribution (Nginx style).
- **Time**: O(N). **Space**: O(N).

### 3. Least Connections (`LeastConnectionsBalancer`)
- Directs incoming requests to the backend server with the fewest active connections, handling request duration variance effectively.
- **Time**: O(N). **Space**: O(N).
