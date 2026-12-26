from __future__ import annotations

import unittest
from system_design_lab.bloom_filter import BloomFilter


class TestBloomFilter(unittest.TestCase):
    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            BloomFilter(capacity=0)
        with self.assertRaises(ValueError):
            BloomFilter(capacity=100, false_positive_rate=0.0)
        with self.assertRaises(ValueError):
            BloomFilter(capacity=100, false_positive_rate=1.0)

    def test_membership_guarantee(self):
        bf = BloomFilter(capacity=100, false_positive_rate=0.01)
        
        # Insert items
        items = [f"user:{i}" for i in range(50)]
        for item in items:
            bf.add(item)

        # True positives: all inserted items must test positive
        for item in items:
            self.assertIn(item, bf)

    def test_batch_update_and_count(self):
        bf = BloomFilter(capacity=10, false_positive_rate=0.05)
        bf.update([1, 2, 3, 4, 5])
        self.assertEqual(bf.count, 5)
        self.assertIn(1, bf)
        self.assertIn(5, bf)

    def test_false_positive_rate_bound(self):
        capacity = 200
        target_fpr = 0.05
        bf = BloomFilter(capacity=capacity, false_positive_rate=target_fpr)

        inserted = {f"key-{i}" for i in range(capacity)}
        for k in inserted:
            bf.add(k)

        # Check true positives
        for k in inserted:
            self.assertIn(k, bf)

        # Check false positives on uninserted keys
        uninserted = {f"other-{i}" for i in range(1000)}
        false_positives = sum(1 for k in uninserted if k in bf)
        actual_fpr = false_positives / len(uninserted)

        # Actual FPR should be reasonably close to or below target FPR with some buffer for variance
        self.assertLess(actual_fpr, target_fpr * 3.0)

    def test_estimated_fpr(self):
        bf = BloomFilter(capacity=100, false_positive_rate=0.01)
        self.assertAlmostEqual(bf.estimated_false_positive_rate(), 0.0)
        bf.add("test")
        self.assertGreater(bf.estimated_false_positive_rate(), 0.0)
