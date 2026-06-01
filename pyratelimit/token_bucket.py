"""Token bucket: refill tokens at a fixed rate, spend one per request."""
from __future__ import annotations

from typing import Dict, Tuple

from .base import RateLimiter


class TokenBucket(RateLimiter):
    """Tokens accrue at ``rate``/sec up to ``capacity``; a request spends ``cost`` tokens.

    Allows short bursts (up to ``capacity``) while bounding the long-run rate to ``rate``.
    State per key is ``(tokens, last_refill_time)``. ``allow`` is O(1).
    """

    def __init__(self, rate: float, capacity: float, **kwargs):
        super().__init__(**kwargs)
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be positive")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self._state: Dict[str, Tuple[float, float]] = {}

    def _allow(self, key: str, cost: float, now: float) -> bool:
        tokens, last = self._state.get(key, (self.capacity, now))
        tokens = min(self.capacity, tokens + (now - last) * self.rate)
        allowed = tokens >= cost
        if allowed:
            tokens -= cost
        self._state[key] = (tokens, now)
        return allowed
