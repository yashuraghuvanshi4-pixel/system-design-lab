from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar

from ..consistent_hash import ConsistentHashRing
from .balancer import Backend, LoadBalancer

T = TypeVar("T")


class ConsistentHashLoadBalancer(LoadBalancer, Generic[T]):
    def __init__(
        self,
        replicas: int = 100,
        backends: list[Backend[T]] | None = None,
        health_checker: Callable[[Backend[T]], bool] | None = None,
    ) -> None:
        self._ring = ConsistentHashRing[str](replicas=replicas)
        self._backends: dict[str, Backend[T]] = {}
        self._health_checker = health_checker
        if backends:
            for b in backends:
                self.add_backend(b)

    def add_backend(self, backend: Backend[T]) -> None:
        self._backends[backend.id] = backend
        # Check health if checker provided; if healthy, add to ring
        healthy = True
        if self._health_checker:
            healthy = self._health_checker(backend)
        backend.metadata = {"healthy": healthy, **(backend.metadata if isinstance(backend.metadata, dict) else {})}
        if healthy:
            self._ring.add_node(backend.id)

    def remove_backend(self, backend_id: str) -> None:
        if backend_id in self._backends:
            del self._backends[backend_id]
        self._ring.remove_node(backend_id)

    def check_health(self) -> dict[str, bool]:
        results: dict[str, bool] = {}
        for bid, b in list(self._backends.items()):
            if self._health_checker:
                is_healthy = self._health_checker(b)
            else:
                is_healthy = True
            
            meta = b.metadata if isinstance(b.metadata, dict) else {}
            old_status = meta.get("healthy", True)
            meta["healthy"] = is_healthy
            b.metadata = meta
            results[bid] = is_healthy

            if is_healthy and not old_status:
                self._ring.add_node(bid)
            elif not is_healthy and old_status:
                self._ring.remove_node(bid)
        return results

    def next_backend(self, request_key: str | None = None) -> Backend[T] | None:
        if not request_key:
            # Fallback to any healthy backend or round-robin if no key provided
            healthy_ids = self._ring.nodes
            if not healthy_ids:
                return None
            return self._backends.get(healthy_ids[0])
        
        node_id = self._ring.get_node(request_key)
        if not node_id:
            return None
        return self._backends.get(node_id)

    def acquire(self, backend_id: str) -> None:
        b = self._backends.get(backend_id)
        if b:
            b.active_connections += 1

    def release(self, backend_id: str) -> None:
        b = self._backends.get(backend_id)
        if b:
            b.active_connections = max(0, b.active_connections - 1)

    @property
    def backends(self) -> list[Backend[T]]:
        return list(self._backends.values())

    @property
    def ring(self) -> ConsistentHashRing[str]:
        return self._ring
