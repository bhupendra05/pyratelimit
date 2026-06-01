"""Deterministic tests for every limiter — a fake clock replaces real time."""
import threading

import pytest

from pyratelimit import (
    FixedWindowCounter,
    LeakyBucket,
    RateLimitExceeded,
    SlidingWindowCounter,
    SlidingWindowLog,
    TokenBucket,
    rate_limited,
)


class FakeClock:
    def __init__(self, t: float = 0.0):
        self.t = float(t)

    def __call__(self) -> float:
        return self.t

    def advance(self, d: float) -> None:
        self.t += d


# ── Token bucket ──────────────────────────────────────────────────────────────
def test_token_bucket_burst_then_refill():
    c = FakeClock()
    tb = TokenBucket(rate=1, capacity=5, time_func=c)
    assert sum(tb.allow("u") for _ in range(5)) == 5  # burst of 5
    assert not tb.allow("u")                           # 6th blocked
    c.advance(2)                                        # 2 tokens refill
    assert tb.allow("u") and tb.allow("u")
    assert not tb.allow("u")


def test_token_bucket_caps_at_capacity():
    c = FakeClock()
    tb = TokenBucket(rate=1, capacity=5, time_func=c)
    c.advance(1000)                 # would refill huge, but capacity caps it
    assert sum(tb.allow("u") for _ in range(10)) == 5


# ── Leaky bucket ──────────────────────────────────────────────────────────────
def test_leaky_bucket_drains_over_time():
    c = FakeClock()
    lb = LeakyBucket(rate=1, capacity=5, time_func=c)
    assert sum(lb.allow("u") for _ in range(5)) == 5
    assert not lb.allow("u")
    c.advance(2)                    # leaks 2 units of headroom
    assert lb.allow("u") and lb.allow("u")
    assert not lb.allow("u")


# ── Fixed window ──────────────────────────────────────────────────────────────
def test_fixed_window_resets():
    c = FakeClock()
    fw = FixedWindowCounter(limit=3, window=10, time_func=c)
    assert sum(fw.allow("u") for _ in range(3)) == 3
    assert not fw.allow("u")
    c.advance(10)
    assert sum(fw.allow("u") for _ in range(3)) == 3


# ── Sliding window log ────────────────────────────────────────────────────────
def test_sliding_log_is_exact():
    c = FakeClock()
    sl = SlidingWindowLog(limit=3, window=10, time_func=c)
    assert sum(sl.allow("u") for _ in range(3)) == 3
    assert not sl.allow("u")
    c.advance(5)                    # nothing expired yet
    assert not sl.allow("u")
    c.advance(6)                    # now the original 3 (at t=0) have aged out
    assert sl.allow("u")


# ── Sliding window counter ────────────────────────────────────────────────────
def test_sliding_counter_blocks_and_recovers():
    c = FakeClock()
    sc = SlidingWindowCounter(limit=10, window=10, time_func=c)
    assert sum(sc.allow("u") for _ in range(10)) == 10
    assert not sc.allow("u")
    c.advance(15)                   # previous window only half-overlaps now
    assert sc.allow("u")


# ── Decorator + errors ────────────────────────────────────────────────────────
def test_decorator_raises_when_exceeded():
    c = FakeClock()
    limiter = FixedWindowCounter(limit=1, window=100, time_func=c)

    @rate_limited(limiter)
    def handler():
        return "ok"

    assert handler() == "ok"
    with pytest.raises(RateLimitExceeded):
        handler()


def test_zero_cost_rejected():
    with pytest.raises(ValueError):
        TokenBucket(rate=1, capacity=1).allow("u", cost=0)


# ── Thread safety ─────────────────────────────────────────────────────────────
def test_thread_safe_no_overcounting():
    # 1000 concurrent calls, limit 500 -> exactly 500 allowed (lock prevents races).
    fw = FixedWindowCounter(limit=500, window=10_000)
    results = []
    lock = threading.Lock()

    def worker():
        local = sum(fw.allow("shared") for _ in range(100))
        with lock:
            results.append(local)

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(results) == 500
