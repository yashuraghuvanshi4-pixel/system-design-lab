from __future__ import annotations

import unittest

from system_design_lab.consistent_hash import ConsistentHashRing


class TestConsistentHashRing(unittest.TestCase):
    def test_empty_ring(self):
        ring: ConsistentHashRing[str] = ConsistentHashRing()
        self.assertIsNone(ring.get_node("some-key"))
        self.assertEqual(ring.nodes, [])

    def test_add_and_get_node(self):
        ring = ConsistentHashRing(replicas=10, nodes=["nodeA", "nodeB"])
        self.assertEqual(ring.nodes, ["nodeA", "nodeB"])
        node = ring.get_node("my-key")
        self.assertIn(node, ["nodeA", "nodeB"])

    def test_remove_node(self):
        ring = ConsistentHashRing(replicas=10, nodes=["nodeA", "nodeB"])
        ring.remove_node("nodeA")
        self.assertEqual(ring.nodes, ["nodeB"])
        self.assertEqual(ring.get_node("my-key"), "nodeB")

    def test_virtual_node_distribution(self):
        ring = ConsistentHashRing(replicas=100, nodes=["nodeA", "nodeB", "nodeC"])
        allocations = {"nodeA": 0, "nodeB": 0, "nodeC": 0}
        for i in range(300):
            n = ring.get_node(f"key-{i}")
            if n:
                allocations[n] += 1
        for n, count in allocations.items():
            self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
