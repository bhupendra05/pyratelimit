"""Sliding window counter: O(1) approximation that smooths the window boundary."""
from __future__ import annotations

from typing import Dict, Tuple

from .base import RateLimiter


class SlidingWindowCounter(RateLimiter):
    """Approximate sliding window using two fixed windows.

    Keeps a count for the current window and the previous one, then estimates the rolling
    count as ``prev * overlap + current``, where ``overlap`` is the fraction of the previous
    window still inside the rolling view. O(1) memory, no boundary burst — the approximation
    real systems (e.g. Cloudflare) actually use.
    """

    def __init__(self, limit: int, window: float, **kwargs):
        super().__init__(**kwargs)
        if limit <= 0 or window <= 0:
            raise ValueError("limit and window must be positive")
        self.limit = int(limit)
        self.window = float(window)
        # key -> (window_start, current_count, previous_count)
        self._state: Dict[str, Tuple[float, float, float]] = {}

    def _allow(self, key: str, cost: float, now: float) -> bool:
        start, current, previous = self._state.get(key, (now, 0.0, 0.0))
        elapsed = now - start

        if elapsed >= 2 * self.window:
            start, current, previous = now, 0.0, 0.0
        elif elapsed >= self.window:
            start = start + self.window
            previous, current = current, 0.0

        elapsed = now - start
        overlap = max(0.0, 1.0 - elapsed / self.window)
        estimate = previous * overlap + current

        allowed = estimate + cost <= self.limit
        if allowed:
            current += cost
        self._state[key] = (start, current, previous)
        return allowed
