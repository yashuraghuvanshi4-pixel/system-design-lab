"""Configurable False-Positive Rate Bloom Filter implementation."""

from __future__ import annotations

import math
from typing import Any, Iterable


class BloomFilter:
    """A probabilistic space-efficient set membership data structure.

    Given expected number of elements (n) and desired false-positive rate (p),
    automatically calculates optimal bit array size (m) and hash function count (k).
    """

    def __init__(self, capacity: int, false_positive_rate: float = 0.01) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if not (0.0 < false_positive_rate < 1.0):
            raise ValueError("false_positive_rate must be between 0.0 and 1.0 (exclusive)")

        self.capacity = capacity
        self.false_positive_rate = false_positive_rate

        # Optimal size of bit array m = - (n * ln(p)) / (ln(2)^2)
        self.size = int(- (capacity * math.log(false_positive_rate)) / (math.log(2) ** 2))
        if self.size < 1:
            self.size = 1

        # Optimal number of hash functions k = (m / n) * ln(2)
        self.num_hashes = int((self.size / capacity) * math.log(2))
        if self.num_hashes < 1:
            self.num_hashes = 1

        # Bit array stored as a bytearray or integer bitfield
        self._bit_array = bytearray((self.size + 7) // 8)
        self._count = 0

    def _get_indexes(self, item: Any) -> list[int]:
        data = str(item).encode("utf-8")
        # Use double hashing technique: h(i) = (h1(i) + i * h2(i)) % m
        h1 = hash((data, 0x12345678))
        h2 = hash((data, 0x87654321))
        indexes = []
        for i in range(self.num_hashes):
            idx = abs(h1 + i * h2) % self.size
            indexes.append(idx)
        return indexes

    def add(self, item: Any) -> None:
        """Add an item to the Bloom filter."""
        for idx in self._get_indexes(item):
            byte_idx = idx // 8
            bit_idx = idx % 8
            self._bit_array[byte_idx] |= (1 << bit_idx)
        self._count += 1

    def __contains__(self, item: Any) -> bool:
        """Check if an item might be in the set (may return false positives)."""
        for idx in self._get_indexes(item):
            byte_idx = idx // 8
            bit_idx = idx % 8
            if not (self._bit_array[byte_idx] & (1 << bit_idx)):
                return False
        return True

    def update(self, items: Iterable[Any]) -> None:
        """Add multiple items to the Bloom filter."""
        for item in items:
            self.add(item)

    @property
    def count(self) -> int:
        return self._count

    def estimated_false_positive_rate(self) -> float:
        """Calculate current estimated false-positive rate based on items added."""
        if self._count == 0:
            return 0.0
        # p = (1 - e^(-k * count / m))^k
        exponent = -self.num_hashes * self._count / self.size
        return (1.0 - math.exp(exponent)) ** self.num_hashes
