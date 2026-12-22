import sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))  # repo root
from scripts import run_b_liqflow as r
def one(a):
    ex, day = a; ctv = r.ctvals(); d0 = r.day_ms(day); liqs = r.load_liqs("dev", ex, day, None, ctv); out = []
    for coin in r.COINS:
        sym = r.symbol(ex, coin); b = r.load_bars("dev", ex, sym, day)
        if b is None: continue
        med = r.median_minute_notional(b, d0)
        for side in ("sell", "buy"):
            if (sym, side) not in liqs: continue
            ts, lo, usd = liqs[(sym, side)]
            for K in r.KS:
                for e in r.detect(ts, lo, usd, med, K, d0): out.append((ex, day, coin, side, K, e[2]-e[1], e[3]))
    return out
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as p: res = [x for o in p.map(one, [(ex, d) for ex in r.EXCHANGES for d in r.DEV_DAYS]) for x in o]
    for K in r.KS:
        for ex in r.EXCHANGES:
            l = np.array([x[5] for x in res if x[0]==ex and x[4]==K]); ok = l[l<=60000]
            sides = {s: sum(1 for x in res if x[0]==ex and x[4]==K and x[3]==s and x[5]<=60000) for s in ("sell","buy")}
            yrs = {y: sum(1 for x in res if x[0]==ex and x[4]==K and x[1].startswith(y) and x[5]<=60000) for y in ("2021","2022","2023","2024","2025")}
            print(f"K={K} {ex}: events {len(l)}, late(>60s) {int((l>60000).sum())}, actionable lag p50/p90 ms {np.percentile(ok,[50,90]).round(0).tolist() if len(ok) else None}, sides {sides}, years {yrs}")
        ok = [x for x in res if x[4]==K and x[5]<=60000]
        print(f"K={K} pooled actionable {len(ok)}; calendar days {len(set(x[1] for x in ok))}; median burst usd {np.median([x[6] for x in ok]):.0f}")
