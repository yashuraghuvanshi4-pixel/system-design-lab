from __future__ import annotations

import unittest

from system_design_lab.load_balancer import Backend, ConsistentHashLoadBalancer


class TestConsistentHashLoadBalancer(unittest.TestCase):
    def test_basic_routing_and_health_checks(self) -> None:
        healthy_state = {"s1": True, "s2": False, "s3": True}
        lb = ConsistentHashLoadBalancer(
            replicas=10,
            backends=[Backend("s1"), Backend("s2"), Backend("s3")],
            health_checker=lambda b: healthy_state.get(b.id, True),
        )

        # s2 is unhealthy, should not appear in ring
        self.assertIn("s1", lb.ring.nodes)
        self.assertNotIn("s2", lb.ring.nodes)
        self.assertIn("s3", lb.ring.nodes)

        b1 = lb.next_backend("key-abc")
        self.assertIsNotNone(b1)
        self.assertIn(b1.id, ["s1", "s3"])

        # Heal s2
        healthy_state["s2"] = True
        health_results = lb.check_health()
        self.assertTrue(health_results["s2"])
        self.assertIn("s2", lb.ring.nodes)

    def test_connection_tracking(self) -> None:
        lb = ConsistentHashLoadBalancer(
            backends=[Backend("s1"), Backend("s2")]
        )
        lb.acquire("s1")
        self.assertEqual(lb.backends[0].active_connections, 1)
        lb.release("s1")
        self.assertEqual(lb.backends[0].active_connections, 0)
        lb.release("s1") # cannot go below 0
        self.assertEqual(lb.backends[0].active_connections, 0)

    def test_fallback_without_key(self) -> None:
        lb = ConsistentHashLoadBalancer(
            backends=[Backend("s1")]
        )
        b = lb.next_backend()
        self.assertEqual(b.id, "s1")

    def test_all_backends_unhealthy(self) -> None:
        lb = ConsistentHashLoadBalancer(
            backends=[Backend("s1")],
            health_checker=lambda b: False,
        )
        self.assertEqual(lb.ring.nodes, [])
        self.assertIsNone(lb.next_backend("some-key"))
        self.assertIsNone(lb.next_backend())


if __name__ == "__main__":
    unittest.main()
