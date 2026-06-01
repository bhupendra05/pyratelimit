"""Sliding window log: keep exact timestamps of requests within the window."""
from __future__ import annotations

from collections import deque
from typing import Deque, Dict

from .base import RateLimiter


class SlidingWindowLog(RateLimiter):
    """Exact sliding window: store a timestamp per request, drop ones older than ``window``.

    Perfectly accurate (no boundary bursts), at the cost of O(limit) memory per key. Each
    ``allow`` amortizes to O(1): every timestamp is appended once and popped once.
    """

    def __init__(self, limit: int, window: float, **kwargs):
        super().__init__(**kwargs)
        if limit <= 0 or window <= 0:
            raise ValueError("limit and window must be positive")
        self.limit = int(limit)
        self.window = float(window)
        self._state: Dict[str, Deque[float]] = {}

    def _allow(self, key: str, cost: float, now: float) -> bool:
        log = self._state.setdefault(key, deque())
        cutoff = now - self.window
        while log and log[0] <= cutoff:
            log.popleft()
        n = int(cost)
        if len(log) + n <= self.limit:
            log.extend([now] * n)
            return True
        return False
