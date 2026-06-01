"""Shared base class: thread-safety, an injectable clock, and the public API."""
from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import Callable


class RateLimitExceeded(Exception):
    """Raised by ``try_acquire`` when a request is not allowed."""


class RateLimiter(ABC):
    """Base class for all limiters.

    The clock is injected (``time_func``) so time-based behaviour can be tested
    deterministically by advancing a fake clock instead of sleeping. A single lock
    makes every limiter safe to share across threads.
    """

    def __init__(self, time_func: Callable[[], float] = time.monotonic):
        self._time = time_func
        self._lock = threading.Lock()

    @abstractmethod
    def _allow(self, key: str, cost: float, now: float) -> bool:
        """Algorithm-specific decision. Called while holding the lock."""

    def allow(self, key: str = "global", cost: float = 1.0) -> bool:
        """Return True and consume ``cost`` if allowed; otherwise return False."""
        if cost <= 0:
            raise ValueError("cost must be positive")
        with self._lock:
            return self._allow(key, cost, self._time())

    def try_acquire(self, key: str = "global", cost: float = 1.0) -> None:
        """Like ``allow`` but raise ``RateLimitExceeded`` instead of returning False."""
        if not self.allow(key, cost):
            raise RateLimitExceeded(f"rate limit exceeded for key={key!r}")
