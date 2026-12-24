from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

T = TypeVar("T")


@dataclass
class Backend(Generic[T]):
    id: str
    weight: int = 1
    active_connections: int = 0
    metadata: T | None = None


class LoadBalancer(ABC):
    @abstractmethod
    def add_backend(self, backend: Backend[Any]) -> None:
        pass

    @abstractmethod
    def remove_backend(self, backend_id: str) -> None:
        pass

    @abstractmethod
    def next_backend(self) -> Backend[Any] | None:
        pass

    @abstractmethod
    def acquire(self, backend_id: str) -> None:
        pass

    @abstractmethod
    def release(self, backend_id: str) -> None:
        pass


class RoundRobinBalancer(LoadBalancer):
    def __init__(self, backends: list[Backend[Any]] | None = None) -> None:
        self._backends: list[Backend[Any]] = []
        self._index: int = 0
        if backends:
            for b in backends:
                self.add_backend(b)

    def add_backend(self, backend: Backend[Any]) -> None:
        if not any(b.id == backend.id for b in self._backends):
            self._backends.append(backend)

    def remove_backend(self, backend_id: str) -> None:
        self._backends = [b for b in self._backends if b.id != backend_id]
        if self._backends:
            self._index = self._index % len(self._backends)
        else:
            self._index = 0

    def next_backend(self) -> Backend[Any] | None:
        if not self._backends:
            return None
        backend = self._backends[self._index]
        self._index = (self._index + 1) % len(self._backends)
        return backend

    def acquire(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections += 1
                break

    def release(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections = max(0, b.active_connections - 1)
                break


class WeightedRoundRobinBalancer(LoadBalancer):
    def __init__(self, backends: list[Backend[Any]] | None = None) -> None:
        self._backends: list[Backend[Any]] = []
        self._current_index: int = -1
        self._current_weight: int = 0
        self._max_weight: int = 0
        self._gcd_weight: int = 1
        self._n: int = 0
        if backends:
            for b in backends:
                self.add_backend(b)

    def _gcd(self, a: int, b: int) -> int:
        while b:
            a, b = b, a % b
        return a

    def _recalculate_weights(self) -> None:
        if not self._backends:
            self._max_weight = 0
            self._gcd_weight = 1
            self._n = 0
            return
        self._n = len(self._backends)
        self._max_weight = max(b.weight for b in self._backends)
        gcds = self._backends[0].weight
        for b in self._backends[1:]:
            gcds = self._gcd(gcds, b.weight)
        self._gcd_weight = max(1, gcds)

    def add_backend(self, backend: Backend[Any]) -> None:
        if not any(b.id == backend.id for b in self._backends):
            self._backends.append(backend)
            self._recalculate_weights()

    def remove_backend(self, backend_id: str) -> None:
        self._backends = [b for b in self._backends if b.id != backend_id]
        self._current_index = -1
        self._current_weight = 0
        self._recalculate_weights()

    def next_backend(self) -> Backend[Any] | None:
        if not self._backends:
            return None
        
        # Smooth Weighted Round Robin algorithm (Nginx style)
        while True:
            self._current_index = (self._current_index + 1) % self._n
            if self._current_index == 0:
                self._current_weight -= self._gcd_weight
                if self._current_weight <= 0:
                    self._current_weight = self._max_weight
                    if self._current_weight == 0:
                        return None
            if self._backends[self._current_index].weight >= self._current_weight:
                return self._backends[self._current_index]

    def acquire(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections += 1
                break

    def release(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections = max(0, b.active_connections - 1)
                break


class LeastConnectionsBalancer(LoadBalancer):
    def __init__(self, backends: list[Backend[Any]] | None = None) -> None:
        self._backends: list[Backend[Any]] = []
        if backends:
            for b in backends:
                self.add_backend(b)

    def add_backend(self, backend: Backend[Any]) -> None:
        if not any(b.id == backend.id for b in self._backends):
            self._backends.append(backend)

    def remove_backend(self, backend_id: str) -> None:
        self._backends = [b for b in self._backends if b.id != backend_id]

    def next_backend(self) -> Backend[Any] | None:
        if not self._backends:
            return None
        # Pick the backend with the minimum active connections.
        # In case of a tie, use round robin or first encountered for determinism.
        min_conn = min(b.active_connections for b in self._backends)
        candidates = [b for b in self._backends if b.active_connections == min_conn]
        return candidates[0]

    def acquire(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections += 1
                break

    def release(self, backend_id: str) -> None:
        for b in self._backends:
            if b.id == backend_id:
                b.active_connections = max(0, b.active_connections - 1)
                break
