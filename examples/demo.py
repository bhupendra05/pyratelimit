"""Run all five limiters side by side, then a quick throughput benchmark."""
import time

from pyratelimit import (
    FixedWindowCounter,
    LeakyBucket,
    SlidingWindowCounter,
    SlidingWindowLog,
    TokenBucket,
)


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, d):
        self.t += d


def run(limiter, clock, script):
    cells = []
    for step in script:
        if isinstance(step, str):
            cells.append("✓" if limiter.allow("u") else "✗")
        else:
            clock.advance(step)
            cells.append(f"[+{step}s]")
    return "  ".join(cells)


def main():
    script = ["r", "r", "r", "r", 2, "r", "r", "r"]  # 4 requests, wait 2s, 3 more

    print("Each row: ✓=allowed ✗=blocked, [+Ns]=advance clock\n")
    for name, limiter in [
        ("TokenBucket(rate=1, cap=3)", TokenBucket(1, 3)),
        ("LeakyBucket(rate=1, cap=3)", LeakyBucket(1, 3)),
        ("FixedWindow(limit=3, win=5)", FixedWindowCounter(3, 5)),
        ("SlidingLog(limit=3, win=5)", SlidingWindowLog(3, 5)),
        ("SlidingCounter(limit=3, win=5)", SlidingWindowCounter(3, 5)),
    ]:
        clock = FakeClock()
        limiter._time = clock  # inject the fake clock for the demo
        print(f"  {name:<32} {run(limiter, clock, script)}")

    # ── throughput benchmark ──────────────────────────────────────────────────
    n = 500_000
    tb = TokenBucket(rate=1e9, capacity=1e9)
    start = time.perf_counter()
    for _ in range(n):
        tb.allow("x")
    dur = time.perf_counter() - start
    print(f"\n  TokenBucket throughput: {n / dur:,.0f} allow()/sec  ({n:,} calls in {dur:.3f}s)")


if __name__ == "__main__":
    main()
