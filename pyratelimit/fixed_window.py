"""Fixed window counter: count requests per fixed time window."""
from __future__ import annotations

from typing import Dict, Tuple

from .base import RateLimiter


class FixedWindowCounter(RateLimiter):
    """At most ``limit`` requests per ``window`` seconds, counted in fixed buckets.

    Simplest and cheapest (O(1) state per key), but a client can fire ``limit`` requests at
    the end of one window and ``limit`` at the start of the next — a 2x burst across the
    boundary. The sliding-window variants fix exactly this.
    """

    def __init__(self, limit: int, window: float, **kwargs):
        super().__init__(**kwargs)
        if limit <= 0 or window <= 0:
            raise ValueError("limit and window must be positive")
        self.limit = int(limit)
        self.window = float(window)
        self._state: Dict[str, Tuple[float, float]] = {}  # key -> (window_start, count)

    def _allow(self, key: str, cost: float, now: float) -> bool:
        start, count = self._state.get(key, (now, 0.0))
        if now - start >= self.window:
            start, count = now, 0.0
        allowed = count + cost <= self.limit
        if allowed:
            count += cost
        self._state[key] = (start, count)
        return allowed
