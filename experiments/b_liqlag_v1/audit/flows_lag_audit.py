"""Counts-only audit for R652 b_liqlag_v1 (before the freeze). No prices, no returns.

Per dev day: R650 events on venue A (imported detector), actionable (not late), and for each other venue B whether
B's bars exist for the coin and whether B has a bar ending in the 60 s before A + d (the stale rule). Also the
local - exchange timestamp skew of liquidation prints per venue and year (min, share negative, quantiles).
"""
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))  # repo root
from scripts import run_b_liqflow as lf  # noqa: E402

DS = (1, 5)


def job(day):
    ctv = lf.ctvals()
    day0 = lf.day_ms(day)
    out = defaultdict(int)
    lags = defaultdict(list)
    ends = {}
    meds = {}
    for ex in lf.EXCHANGES:
        for coin in lf.COINS:
            b = lf.load_bars("dev", ex, lf.symbol(ex, coin), day)
            if b is None:
                continue
            ends[(ex, coin)] = b["t_ms"] + lf.BAR_MS
            meds[(ex, coin)] = lf.median_minute_notional(b, day0)
    for A in lf.EXCHANGES:
        liqs = lf.load_liqs("dev", A, day, None, ctv)
        for (sym, side), (ts, local, usd) in liqs.items():
            lags[(A, day[:4])].append(local - ts)
            coin = [c for c in lf.COINS if lf.symbol(A, c) == sym][0]
            if (A, coin) not in meds:
                continue
            for K in lf.KS:
                for (_, t, act, S, thr) in lf.detect(ts, local, usd, meds[(A, coin)], K, day0):
                    out[(K, A, "events")] += 1
                    if act - t > lf.MAX_LAG_MS:
                        out[(K, A, "late")] += 1
                        continue
                    out[(K, A, "actionable")] += 1
                    for B in lf.EXCHANGES:
                        if B == A:
                            continue
                        if (B, coin) not in ends:
                            out[(K, A, B, "no_bars")] += 1
                            continue
                        for d in DS:
                            T = act + d * 1000
                            e = ends[(B, coin)]
                            j = int(np.searchsorted(e, T, side="right")) - 1
                            ok = j >= 0 and e[j] >= T - 60_000
                            out[(K, A, B, d, "tradeable" if ok else "stale")] += 1
                            if ok:
                                out[(K, A, B, d, "day:" + day)] = 1
    return dict(out), {k: np.concatenate(v) for k, v in lags.items()}


def main():
    tot = defaultdict(int)
    lags = defaultdict(list)
    with ProcessPoolExecutor(4) as pool:
        for o, lg in pool.map(job, lf.DEV_DAYS):
            for k, v in o.items():
                tot[k] += v
            for k, v in lg.items():
                lags[k].append(v)
    for K in lf.KS:
        print(f"== K {K}")
        for A in lf.EXCHANGES:
            print(A, {s: tot[(K, A, s)] for s in ("events", "late", "actionable")})
            for B in lf.EXCHANGES:
                if B == A:
                    continue
                for d in DS:
                    days = sum(1 for k in tot if k[:4] == (K, A, B, d) and str(k[4]).startswith("day:"))
                    print(f"  {A}->{B} d{d}: tradeable {tot[(K, A, B, d, 'tradeable')]} stale "
                          f"{tot[(K, A, B, d, 'stale')]} no_bars {tot[(K, A, B, 'no_bars')]} days {days}")
        for d in DS:
            n = sum(v for k, v in tot.items() if k[0] == K and len(k) == 5 and k[3] == d and k[4] == "tradeable")
            print(f"  pooled tradeable d{d}: {n}")
    print("== print lag local - exchange (ms) per venue-year: n, min, share<0, p1, p5, p50")
    for (ex, y) in sorted(lags):
        x = np.concatenate(lags[(ex, y)])
        q = np.percentile(x, [1, 5, 50])
        print(ex, y, len(x), int(x.min()), round(float((x < 0).mean()), 4), *[int(v) for v in q])


if __name__ == "__main__":
    main()
