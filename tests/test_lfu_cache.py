from __future__ import annotations

import unittest

from system_design_lab.lfu_cache import LFUCache


class TestLFUCache(unittest.TestCase):
    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            LFUCache(0)
        with self.assertRaises(ValueError):
            LFUCache(-1)

    def test_basic_get_put(self):
        cache = LFUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual(cache.get("a"), 1)
        cache.put("c", 3)  # evicts b (freq 1, least recently used among freq 1)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_frequency_ordering(self):
        cache = LFUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        # Access 'a' twice so freq('a') = 2, freq('b') = 1
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("a"), 1)
        
        # Insert 'c' should evict 'b' because 'b' has lower frequency (1 vs 2)
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_update_existing_key(self):
        cache = LFUCache(2)
        cache.put("a", 1)
        cache.put("a", 10)
        self.assertEqual(cache.get("a"), 10)
        self.assertEqual(len(cache), 1)

    def test_keys_listing(self):
        cache = LFUCache(3)
        cache.put("x", 10)
        cache.put("y", 20)
        cache.put("z", 30)
        self.assertEqual(set(cache.keys()), {"x", "y", "z"})


if __name__ == "__main__":
    unittest.main()
