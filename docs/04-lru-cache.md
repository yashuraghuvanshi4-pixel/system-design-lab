# 04 — LRU Cache with TTL (O(1) Doubly Linked List + Hash Map)

An LRU (Least Recently Used) Cache evicts the item that has not been accessed for the longest time when capacity is reached. By combining a Hash Map with a Doubly Linked List, both `get` and `put` operations run in strict **O(1) time complexity**.

## Architecture Flow

```mermaid
flowchart LR
    Client -->|get/put key| LRU[LRU Cache]
    LRU -->|O(1) lookup| HM[(Hash Map)]
    LRU -->|O(1) reorder/evict| DLL[Doubly Linked List]
```

## Core Data Structures

### 1. Hash Map (`dict`)
- Maps cache keys directly to Doubly Linked List nodes for instant O(1) lookups.

### 2. Doubly Linked List (`_Node`)
- Maintains usage recency. The head represents the **most recently used** item, while the tail represents the **least recently used** item.

### 3. TTL Expiry
- Each entry can optionally specify a time-to-live (`ttl`). Expired entries are lazily purged or re-evaluated on access and capacity checks.

## Operations Complexity

| Operation | Time Complexity | Space Complexity |
| --- | --- | --- |
| `get(key)` | O(1) | O(1) per lookup |
| `put(key, value)` | O(1) | O(capacity) total |
| `delete(key)` | O(1) | O(1) |

## Run It

```bash
PYTHONPATH=src python3 -m system_design_lab lru-cache
PYTHONPATH=src python3 -m unittest tests.test_lru_cache -v
```
