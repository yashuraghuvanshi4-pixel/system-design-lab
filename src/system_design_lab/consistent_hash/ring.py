from __future__ import annotations

import bisect
import hashlib
from typing import Generic, TypeVar

T = TypeVar("T")


class ConsistentHashRing(Generic[T]):
    def __init__(self, replicas: int = 100, nodes: list[T] | None = None) -> None:
        if replicas < 1:
            raise ValueError("replicas must be at least 1")
        self.replicas = replicas
        self._ring: list[int] = []
        self._hash_to_node: dict[int, T] = {}
        self._nodes: set[T] = set()

        if nodes:
            for node in nodes:
                self.add_node(node)

    def _hash(self, key: str) -> int:
        digest = hashlib.md5(key.encode("utf-8")).digest()
        return int.from_bytes(digest[:4], byteorder="big")

    def add_node(self, node: T) -> None:
        if node in self._nodes:
            return
        self._nodes.add(node)
        for i in range(self.replicas):
            vnode_key = f"{node}#vnode{i}"
            h = self._hash(vnode_key)
            idx = bisect.bisect_left(self._ring, h)
            self._ring.insert(idx, h)
            self._hash_to_node[h] = node

    def remove_node(self, node: T) -> None:
        if node not in self._nodes:
            return
        self._nodes.remove(node)
        to_remove = [h for h, n in self._hash_to_node.items() if n == node]
        for h in to_remove:
            del self._hash_to_node[h]
        self._ring = [h for h in self._ring if h in self._hash_to_node]

    def get_node(self, key: str) -> T | None:
        if not self._ring:
            return None
        h = self._hash(key)
        idx = bisect.bisect_right(self._ring, h)
        if idx == len(self._ring):
            idx = 0
        return self._hash_to_node[self._ring[idx]]

    @property
    def nodes(self) -> list[T]:
        return sorted(list(self._nodes), key=str)
