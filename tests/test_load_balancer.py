from __main__ import *
from system_design_lab.load_balancer import (
    Backend,
    RoundRobinBalancer,
    WeightedRoundRobinBalancer,
    LeastConnectionsBalancer,
)
import unittest


class TestLoadBalancer(unittest.TestCase):
    def test_round_robin_basic(self):
        b1 = Backend("b1")
        b2 = Backend("b2")
        lb = RoundRobinBalancer([b1, b2])

        self.assertEqual(lb.next_backend().id, "b1")
        self.assertEqual(lb.next_backend().id, "b2")
        self.assertEqual(lb.next_backend().id, "b1")

    def test_round_robin_dynamic_add_remove(self):
        lb = RoundRobinBalancer()
        lb.add_backend(Backend("b1"))
        lb.add_backend(Backend("b2"))

        self.assertEqual(lb.next_backend().id, "b1")
        lb.remove_backend("b1")
        self.assertEqual(lb.next_backend().id, "b2")
        self.assertEqual(lb.next_backend().id, "b2")

    def test_weighted_round_robin(self):
        b1 = Backend("b1", weight=3)
        b2 = Backend("b2", weight=1)
        lb = WeightedRoundRobinBalancer([b1, b2])

        results = [lb.next_backend().id for _ in range(4)]
        # Smooth WRR distributes weighted items interleavingly
        self.assertEqual(results.count("b1"), 3)
        self.assertEqual(results.count("b2"), 1)

    def test_least_connections(self):
        b1 = Backend("b1")
        b2 = Backend("b2")
        lb = LeastConnectionsBalancer([b1, b2])

        self.assertEqual(lb.next_backend().id, "b1")
        lb.acquire("b1")
        
        # Now b1 has 1 active connection, b2 has 0
        self.assertEqual(lb.next_backend().id, "b2")
        lb.acquire("b2")

        # Both have 1 active connection, tie-break picks b1
        self.assertEqual(lb.next_backend().id, "b1")
        lb.release("b1")

        self.assertEqual(lb.next_backend().id, "b1")
