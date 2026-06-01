"""pyratelimit — five rate-limiting algorithms with one clean interface."""
from __future__ import annotations

from .base import RateLimiter, RateLimitExceeded
from .decorator import rate_limited
from .fixed_window import FixedWindowCounter
from .leaky_bucket import LeakyBucket
from .sliding_window_counter import SlidingWindowCounter
from .sliding_window_log import SlidingWindowLog
from .token_bucket import TokenBucket

__version__ = "0.1.0"
__all__ = [
    "RateLimiter",
    "RateLimitExceeded",
    "TokenBucket",
    "LeakyBucket",
    "FixedWindowCounter",
    "SlidingWindowLog",
    "SlidingWindowCounter",
    "rate_limited",
]
