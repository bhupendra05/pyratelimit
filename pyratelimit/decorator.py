"""A decorator that rate-limits any callable."""
from __future__ import annotations

import functools
from typing import Callable, Optional

from .base import RateLimiter


def rate_limited(
    limiter: RateLimiter,
    key: Optional[Callable[..., str]] = None,
    cost: float = 1.0,
):
    """Wrap a function so each call must pass ``limiter``.

    ``key`` derives the limiter key from the call arguments (defaults to the function name);
    a blocked call raises ``RateLimitExceeded``.
    """

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key_value = key(*args, **kwargs) if key else fn.__name__
            limiter.try_acquire(key_value, cost)
            return fn(*args, **kwargs)

        return wrapper

    return decorator
