"""Pre-freeze audit for R650: counts only (rows, events, lags, bar coverage) on DEV days. No price after any event."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))  # repo root
from scripts import run_b_liqflow as r  # noqa: E402


def one(args):
    ex, day = args
    ctv = r.ctvals()
    day0 = r.day_ms(day)
    liqs = r.load_liqs("dev", ex, day, None, ctv)
    out = {"ex": ex, "day": day, "rows": {}, "events": {}, "lags": [], "missing": [], "early": 0}
    for coin in r.COINS:
        sym = r.symbol(ex, coin)
        bars = r.load_bars("dev", ex, sym, day)
        for side in ("sell", "buy"):
            if (sym, side) in liqs:
                ts, local, usd = liqs[(sym, side)]
                out["rows"][f"{coin}|{side}"] = [int(len(ts)), float(usd.sum())]
                out["lags"].extend((local - ts).tolist())
        if bars is None:
            out["missing"].append(sym)
            continue
        med = r.median_minute_notional(bars, day0)
        for side in ("sell", "buy"):
            if (sym, side) not in liqs:
                continue
            ts, local, usd = liqs[(sym, side)]
            for K in r.KS:
                ev = r.detect(ts, local, usd, med, K, day0)
                out["events"][f"{coin}|{side}|{K}"] = [len(ev), [e[2] - e[1] for e in ev]]
    return out


if __name__ == "__main__":
    jobs = [(ex, d) for ex in r.EXCHANGES for d in r.DEV_DAYS]
    with ProcessPoolExecutor(4) as p:
        res = list(p.map(one, jobs))
    json.dump(res, open(__import__("os").environ.get("AUDIT_JSON", "/tmp/flows_b_audit.json"), "w"))
    for ex in r.EXCHANGES:
        rr = [x for x in res if x["ex"] == ex]
        lags = np.concatenate([np.array(x["lags"], float) for x in rr if x["lags"]])
        print(ex, "universe liq rows", int(sum(v[0] for x in rr for v in x["rows"].values())),
              "missing bar files", sum(len(x["missing"]) for x in rr))
        print("  print lag ms p5/25/50/75/95", np.percentile(lags, [5, 25, 50, 75, 95]).round(0).tolist())
        for y in range(2021, 2026):
            ly = [np.array(x["lags"], float) for x in rr if x["day"].startswith(str(y)) and x["lags"]]
            if ly:
                print("   ", y, "lag p50/p95", np.percentile(np.concatenate(ly), [50, 95]).round(0).tolist())
        for K in r.KS:
            per_day = [sum(v[0] for k, v in x["events"].items() if k.endswith(f"|{K}")) for x in rr]
            evlag = [l for x in rr for k, v in x["events"].items() if k.endswith(f"|{K}") for l in v[1]]
            sides = {s: sum(v[0] for x in rr for k, v in x["events"].items() if k.endswith(f"|{K}") and f"|{s}|" in k)
                     for s in ("sell", "buy")}
            print(f"  K={K}: events {sum(per_day)}, per exchange-day min/median/max {min(per_day)}/"
                  f"{int(np.median(per_day))}/{max(per_day)}, days with >=1 event {sum(1 for c in per_day if c)}, "
                  f"sides {sides}, actionable lag p50/p95 ms "
                  f"{np.percentile(evlag, [50, 95]).round(0).tolist() if evlag else None}")
