"""Pre-freeze audit 2 for R650: event counts on DEV days for a grid of K (counts only, no price after any event)."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))  # repo root
from scripts import run_b_liqflow as r  # noqa: E402

GRID = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)


def one(args):
    ex, day = args
    ctv = r.ctvals()
    day0 = r.day_ms(day)
    liqs = r.load_liqs("dev", ex, day, None, ctv)
    out = {"ex": ex, "day": day, "ev": {}}
    for coin in r.COINS:
        sym = r.symbol(ex, coin)
        bars = r.load_bars("dev", ex, sym, day)
        if bars is None:
            continue
        med = r.median_minute_notional(bars, day0)
        for side in ("sell", "buy"):
            if (sym, side) not in liqs:
                continue
            ts, local, usd = liqs[(sym, side)]
            for K in GRID:
                ev = r.detect(ts, local, usd, med, K, day0)
                lags = [e[2] - e[1] for e in ev]
                out["ev"][f"{coin}|{side}|{K}"] = [len(ev), sum(1 for l in lags if l <= 60_000)]
    return out


if __name__ == "__main__":
    jobs = [(ex, d) for ex in r.EXCHANGES for d in r.DEV_DAYS]
    with ProcessPoolExecutor(4) as p:
        res = list(p.map(one, jobs))
    json.dump(res, open(__import__("os").environ.get("AUDIT_JSON", "/tmp/flows_b_audit2.json"), "w"))
    for K in GRID:
        line = [f"K={K}:"]
        tot = tot60 = 0
        for ex in r.EXCHANGES:
            rr = [x for x in res if x["ex"] == ex]
            n = sum(v[0] for x in rr for k, v in x["ev"].items() if k.endswith(f"|{K}"))
            n60 = sum(v[1] for x in rr for k, v in x["ev"].items() if k.endswith(f"|{K}"))
            days = sum(1 for x in rr if sum(v[1] for k, v in x["ev"].items() if k.endswith(f"|{K}")))
            tot += n
            tot60 += n60
            line.append(f"{ex} {n} (lag<=60s {n60}, days {days})")
        cal = {}
        for x in res:
            cal[x["day"]] = cal.get(x["day"], 0) + sum(v[1] for k, v in x["ev"].items() if k.endswith(f"|{K}"))
        line.append(f"total {tot} lag<=60s {tot60}; calendar days with events {sum(1 for c in cal.values() if c)}; "
                    f"max day share {max(cal.values()) / max(1, tot60):.2f}")
        print(" ".join(line))
        for coin in r.COINS:
            print("    ", coin, sum(v[1] for x in res for k, v in x["ev"].items() if k.startswith(coin + "|") and k.endswith(f"|{K}")))
