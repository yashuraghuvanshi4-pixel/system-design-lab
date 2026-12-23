# 05 — LFU Cache (O(1) Frequency Buckets)

Least Frequently Used (LFU) cache evicts items that are accessed the least often. By maintaining frequency buckets backed by doubly linked lists and a hash map, both `get` and `put` execute in strict O(1) time.

## Architecture

```mermaid
flowchart LR
    HM[Key Hash Map] --> N[_Node]
    FL[Freq Map] --> DL[_DoublyLinkedList]
    DL --> N
```

## Complexity

- **Time Complexity**: O(1) for both `get` and `put`.
- **Space Complexity**: O(capacity) for storing active keys and frequency nodes.
