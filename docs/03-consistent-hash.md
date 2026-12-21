# 03 — Consistent Hashing Ring with Virtual Nodes

Consistent hashing is a distributed hashing scheme that operates independently of the number of servers or objects in a distributed hash table, allowing servers and objects to be added or removed with minimal reshuffling.

## Ring Architecture

```mermaid
flowchart LR
    K[Key / Request] --> H[MD5 Hash Function]
    H --> R((Hash Ring))
    R --> VN1[Virtual Node A_1]
    R --> VN2[Virtual Node B_1]
    VN1 --> N1[Physical Node A]
    VN2 --> N2[Physical Node B]
```

## Core Concepts

### 1. Hash Ring
- Keys and nodes are mapped onto a circular space ranging from $0$ to $2^{32}-1$.
- Finding a node for a given key takes $O(\log V)$ time using binary search (`bisect`), where $V$ is the total number of virtual nodes.

### 2. Virtual Nodes
- To prevent hot-spotting and uneven key distribution, each physical node is represented by multiple virtual nodes (replicas) distributed across the ring.

## Run It

```bash
PYTHONPATH=src python3 -m system_design_lab consistent-hash
PYTHONPATH=src python3 -m unittest tests.test_consistent_hash -v
```
