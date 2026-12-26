# 08 — Bloom Filter with Configurable False-Positive Rate

A Bloom filter is a space-efficient probabilistic data structure used to test whether an element is a member of a set. False positive matches are possible, but false negatives are not.

## Membership Flow

```mermaid
flowchart LR
    I[Input Item] --> H1[Hash Function 1]
    I --> H2[Hash Function 2]
    H1 --> B[(Bit Array)]
    H2 --> B
    B --> Q{All Bits Set?}
    Q -->|Yes| P[Probable Membership]
    Q -->|No| N[Definitely Not Present]
```

## Mathematical Derivations
- **Bit Array Size ($m$)**: $m = - \frac{n \ln p}{(\ln 2)^2}$
- **Hash Count ($k$)**: $k = \frac{m}{n} \ln 2$

Where:
- $n$ = expected number of items
- $p$ = target false-positive rate

## Production Considerations
- **No Deletions**: Standard Bloom filters do not support item deletion without risking clearing shared bits (use Counting Bloom Filters for deletions).
- **Capacity Exceeded**: If significantly more items than $n$ are inserted, the false-positive rate degrades rapidly.
