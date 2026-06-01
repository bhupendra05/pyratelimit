"""Leaky bucket (as a meter): the bucket leaks at a fixed rate; a request must fit."""
from __future__ import annotations

from typing import Dict, Tuple

from .base import RateLimiter


class LeakyBucket(RateLimiter):
    """Water (requests) drains at ``rate``/sec; a request is allowed only if it fits under
    ``capacity``. This is the mirror image of the token bucket: it enforces a *smooth* rate
    and does not permit bursts beyond the current headroom.

    State per key is ``(level, last_leak_time)``. ``allow`` is O(1).
    """

    def __init__(self, rate: float, capacity: float, **kwargs):
        super().__init__(**kwargs)
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be positive")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self._state: Dict[str, Tuple[float, float]] = {}

    def _allow(self, key: str, cost: float, now: float) -> bool:
        level, last = self._state.get(key, (0.0, now))
        level = max(0.0, level - (now - last) * self.rate)
        allowed = level + cost <= self.capacity
        if allowed:
            level += cost
        self._state[key] = (level, now)
        return allowed
