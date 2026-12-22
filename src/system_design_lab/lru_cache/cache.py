from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


@dataclass
class CacheEntry(Generic[K, V]):
    key: K
    value: V
    expiry: float | None = None


class _Node(Generic[K, V]):
    __slots__ = ("key", "value", "expiry", "prev", "next")

    def __init__(
        self,
        key: K,
        value: V,
        expiry: float | None = None,
        prev: Optional[_Node[K, V]] = None,
        next: Optional[_Node[K, V]] = None,
    ) -> None:
        self.key = key
        self.value = value
        self.expiry = expiry
        self.prev = prev
        self.next = next


class LRUCache(Generic[K, V]):
    def __init__(
        self,
        capacity: int,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if capacity <= 0:
            raise ValueError("Capacity must be greater than 0")
        self.capacity = capacity
        self.clock = clock
        self._map: dict[K, _Node[K, V]] = {}

        self._head = _Node(None, None)  # type: ignore
        self._tail = _Node(None, None)  # type: ignore
        self._head.next = self._tail
        self._tail.prev = self._head

    def __len__(
        self,
    ) -> int:
        self._purge_expired()
        return len(self._map)

    def get(
        self, key: K
    ) -> V | None:
        self._purge_expired()
        node = self._map.get(key)
        if node is None:
            return None

        if node.expiry is not None and node.expiry <= self.clock():
            self._remove_node(node)
            del self._map[key]
            return None

        self._move_to_head(node)
        return node.value

    def put(
        self, key: K, value: V, ttl: float | None = None
    ) -> None:
        self._purge_expired()
        now = self.clock()
        expiry = now + ttl if ttl is not None else None

        if key in self._map:
            node = self._map[key]
            node.value = value
            node.expiry = expiry
            self._move_to_head(node)
            return

        if len(self._map) >= self.capacity:
            lru = self._tail.prev
            if lru is not None and lru is not self._head:
                self._remove_node(lru)
                del self._map[lru.key]

        new_node = _Node(key, value, expiry)
        self._map[key] = new_node
        self._add_to_head(new_node)

    def delete(
        self, key: K
    ) -> bool:
        self._purge_expired()
        node = self._map.get(key)
        if node is None:
            return False
        self._remove_node(node)
        del self._map[key]
        return True

    def clear(self) -> None:
        self._map.clear()
        self._head.next = self._tail
        self._tail.prev = self._head

    def keys(self) -> list[K]:
        self._purge_expired()
        res: list[K] = []
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            res.append(curr.key)
            curr = curr.next
        return res

    def values(self) -> list[V]:
        self._purge_expired()
        res: list[V] = []
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            res.append(curr.value)
            curr = curr.next
        return res

    def _add_to_head(self, node: _Node[K, V]) -> None:
        nxt = self._head.next
        self._head.next = node
        node.prev = self._head
        node.next = nxt
        if nxt is not None:
            nxt.prev = node

    def _remove_node(self, node: _Node[K, V]) -> None:
        prev = node.prev
        nxt = node.next
        if prev is not None:
            prev.next = nxt
        if nxt is not None:
            nxt.prev = prev

    def _move_to_head(self, node: _Node[K, V]) -> None:
        self._remove_node(node)
        self._add_to_head(node)

    def _purge_expired(self) -> None:
        now = self.clock()
        curr = self._tail.prev
        while curr is not None and curr is not self._head:
            if curr.expiry is not None and curr.expiry <= now:
                prev_node = curr.prev
                self._remove_node(curr)
                del self._map[curr.key]
                curr = prev_node
            else:
                curr = curr.prev
