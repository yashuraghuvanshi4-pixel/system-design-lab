from __future__ import annotations

import unittest
from system_design_lab.lru_cache import LRUCache


class _StepClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestLRUCache(unittest.TestCase):
    def test_basic_operations(self) -> None:
        cache = LRUCache[str, int](capacity=2)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual(cache.get("a"), 1)

        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_update_existing(self) -> None:
        cache = LRUCache[str, int](capacity=2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("a", 10)
        self.assertEqual(cache.get("a"), 10)
        cache.put("c", 3)
        self.assertEqual(cache.get("b"), None)
        self.assertEqual(cache.get("a"), 10)

    def test_ttl_expiry(self) -> None:
        clock = _StepClock(100.0)
        cache = LRUCache[str, str](capacity=3, clock=clock)
        cache.put("token:1", "auth_a", ttl=5.0)
        cache.put("token:2", "auth_b", ttl=10.0)

        self.assertEqual(cache.get("token:1"), "auth_a")
        self.assertEqual(cache.get("token:2"), "auth_b")

        clock.advance(6.0)
        self.assertIsNone(cache.get("token:1"))
        self.assertEqual(cache.get("token:2"), "auth_b")

        clock.advance(5.0)
        self.assertIsNone(cache.get("token:2"))

    def test_delete_and_clear(self) -> None:
        cache = LRUCache[str, int](capacity=2)
        cache.put("x", 10)
        self.assertTrue(cache.delete("x"))
        self.assertFalse(cache.delete("x"))
        self.assertIsNone(cache.get("x"))

        cache.put("y", 20)
        cache.put("z", 30)
        self.assertEqual(len(cache), 2)
        cache.clear()
        self.assertEqual(len(cache), 0)
        self.assertIsNone(cache.get("y"))

    def test_invalid_capacity(self) -> None:
        with self.assertRaises(ValueError):
            LRUCache(0)


if __name__ == "__main__":
    unittest.main()
