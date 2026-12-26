# System Design Lab Roadmap

Each daily commit completes the **next unchecked item** below with:
1. Clean, zero-dependency Python implementation in `src/system_design_lab/`
2. Deterministic unit tests in `tests/` (using `unittest`)
3. Architecture note with a Mermaid diagram in `docs/`
4. Demo wired into `src/system_design_lab/__main__.py`
5. Updated `README.md`, `ROADMAP.md`, and `PROGRESS.md`

## Phase 1: Traffic Control & Caching
- [x] **Day 01** — Rate Limiter: Token Bucket & Sliding Window Log
- [x] **Day 02** — Rate Limiter: Fixed Window Counter & Sliding Window Counter
- [x] **Day 03** — Consistent Hashing Ring with Virtual Nodes
- [x] **Day 04** — LRU Cache (O(1) Doubly Linked List + Hash Map) with TTL
- [x] **Day 05** — LFU Cache (O(1) Frequency Buckets)
- [x] **Day 06** — Load Balancer: Round Robin, Weighted Round Robin & Least Connections
- [x] **Day 07** — Load Balancer: Consistent Hashing & Health-Check Routing

## Phase 2: Data Structures & Storage Internals
- [x] **Day 08** — Bloom Filter with Configurable False-Positive Rate
- [ ] **Day 09** — Count-Min Sketch for Heavy-Hitter Frequency Estimation
- [ ] **Day 10** — HyperLogLog for Approximate Cardinality Counting
- [ ] **Day 11** — Write-Ahead Log (WAL) with CRC32 Checksums & Recovery
- [ ] **Day 12** — Memtable + SSTable Mini LSM-Tree Storage Engine
- [ ] **Day 13** — B-Tree Index Node Split & Range Lookup Simulation
- [ ] **Day 14** — Inverted Index with TF-IDF Ranking

## Phase 3: Distributed Coordination & Reliability
- [ ] **Day 15** — Circuit Breaker (Closed / Open / Half-Open State Machine)
- [ ] **Day 16** — Retry Policy with Exponential Backoff & Full Jitter
- [ ] **Day 17** — Distributed ID Generator (Snowflake-Style 64-bit IDs)
- [ ] **Day 18** — Leader Election Lease Simulator
- [ ] **Day 19** — Vector Clocks & Causal Ordering Tracker
- [ ] **Day 20** — Quorum Read/Write Simulator (N, R, W & Sloppy Quorum)
- [ ] **Day 21** — Merkle Tree Anti-Entropy Diffing

## Phase 4: Messaging & Async Processing
- [ ] **Day 22** — In-Memory Pub/Sub Broker with Topic Wildcards
- [ ] **Day 23** — Work Queue with Visibility Timeout & Dead-Letter Queue (DLQ)
- [ ] **Day 24** — Append-Only Event Log with Consumer Group Offsets
- [ ] **Day 25** — Idempotency Key Store for Payment-Safe APIs

## Phase 5: End-to-End Case Studies
- [ ] **Day 26** — URL Shortener (Base62 Encoding, Collision Handling & Redirect Cache)
- [ ] **Day 27** — News Feed Fan-Out (Push vs Pull Hybrid Timeline)
- [ ] **Day 28** — Notification Dispatcher (Priority Queues, Retries & Deduplication)
- [ ] **Day 29** — Geohash Proximity Index (Nearby Driver Lookup)
- [ ] **Day 30** — Distributed Task Scheduler (Delayed Heap & Cron Trigger)
