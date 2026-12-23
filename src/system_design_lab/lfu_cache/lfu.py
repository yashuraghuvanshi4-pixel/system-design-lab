from __future__ import annotations

from typing import Generic, TypeVar, Optional


K = TypeVar("K")
V = TypeVar("V")


class _Node(Generic[K, V]):
    __slots__ = ("key", "val", "freq", "prev", "next")

    def __init__(self, key: K, val: V, freq: int = 1) -> None:
        self.key = key
        self.val = val
        self.freq = freq
        self.prev: Optional[_Node[K, V]] = None
        self.next: Optional[_Node[K, V]] = None


class _DoublyLinkedList(Generic[K, V]):
    def __init__(self) -> None:
        self.head = _Node(None, None, 0)  # sentinel
        self.tail = _Node(None, None, 0)  # sentinel
        self.head.next = self.tail
        self.tail.prev = self.head
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def append(self, node: _Node[K, V]) -> None:
        prev_node = self.tail.prev
        assert prev_node is not None
        prev_node.next = node
        node.prev = prev_node
        node.next = self.tail
        self.tail.prev = node
        self._size += 1

    def remove(self, node: _Node[K, V]) -> None:
        p = node.prev
        n = node.next
        if p is not None:
            p.next = n
        if n is not None:
            n.prev = p
        node.prev = None
        node.next = None
        self._size -= 1

    def pop_front(self) -> Optional[_Node[K, V]]:
        if self._size == 0:
            return None
        assert self.head.next is not None
        node = self.head.next
        if node is self.tail:
            return None
        self.remove(node)
        return node


class LFUCache(Generic[K, V]):
    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("Capacity must be greater than 0")
        self.capacity = capacity
        self.min_freq = 0
        self.key_to_node: dict[K, _Node[K, V]] = {}
        self.freq_to_list: dict[int, _DoublyLinkedList[K, V]] = {}

    def __len__(self) -> int:
        return len(self.key_to_node)

    def keys(self) -> list[K]:
        result = []
        for freq in sorted(self.freq_to_list.keys()):
            lst = self.freq_to_list[freq]
            curr = lst.head.next
            while curr is not None and curr is not lst.tail:
                result.append(curr.key)
                curr = curr.next
        return result

    def get(self, key: K) -> Optional[V]:
        if key not in self.key_to_node:
            return None
        node = self.key_to_node[key]
        self._increment_freq(node)
        return node.val

    def put(self, key: K, value: V) -> None:
        if self.capacity <= 0:
            return

        if key in self.key_to_node:
            node = self.key_to_node[key]
            node.val = value
            self._increment_freq(node)
            return

        if len(self.key_to_node) >= self.capacity:
            self._evict()

        new_node = _Node(key, value, 1)
        self.key_to_node[key] = new_node
        if 1 not in self.freq_to_list:
            self.freq_to_list[1] = _DoublyLinkedList()
        self.freq_to_list[1].append(new_node)
        self.min_freq = 1

    def _increment_freq(self, node: _Node[K, V]) -> None:
        f = node.freq
        old_list = self.freq_to_list[f]
        old_list.remove(node)
        if old_list._size == 0 and self.min_freq == f:
            self.min_freq += 1

        node.freq += 1
        nf = node.freq
        if nf not in self.freq_to_list:
            self.freq_to_list[nf] = _DoublyLinkedList()
        self.freq_to_list[nf].append(node)

    def _evict(self) -> None:
        lst = self.freq_to_list.get(self.min_freq)
        if not lst:
            return
        evict_node = lst.pop_front()
        if evict_node is not None:
            del self.key_to_node[evict_node.key]
