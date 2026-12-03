"""R545 maker_exec_v1: does R513's resting-order saving on Kraken's thin perps survive once fills come only from
executions after the order arrived?

    python scripts/run_maker_exec.py windows   # before the freeze: count the flagged fills and their windows
    python scripts/run_maker_exec.py fetch     # after the freeze: Kraken executions of each flagged fill's first candle
    python scripts/run_maker_exec.py run       # once

A Kraken trade candle opens at the previous non-empty candle's close (R544: 477,848 of 477,848 candles), so its high
or low can be a trade from before the candle. R513's rule (`scripts/run_passive_kraken.py`) fills an order when a
5-minute candle starting at or after the order's arrival and closing by t0 + H goes strictly through the limit. For
every candle after the first non-empty one, a through extreme is a real trade after arrival: its open is the previous
non-empty candle's close, itself after arrival. In the first non-empty candle, a low below the open (buy) or a high
above it (sell) is a trade, and so is the close. The only doubtful fill is **open-only**: its only through candle is
the first, whose extreme on the limit's side equals its open, and whose close is not through. Those fills are checked
here on the candle's executions: a fill stands only if an execution strictly through the limit happened at or after
the order's arrival inside that candle. Everything else is R513's, unchanged.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import pilot_kraken_orders as KX  # noqa: E402
from scripts import run_maker_latency as R543  # noqa: E402
from scripts import run_maker_seconds as R544  # noqa: E402
from scripts import run_passive_kraken as R513  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "maker_exec_v1"
DATA = ROOT / "data" / "kraken_mk3"
HORIZONS = (1, 6)
LATS_MIN = (0, 5)
DECIDED = {"h": 6, "lat": 0}           # R513's decided cell (k 1, H 6 h, thin coins)
REPORTED = {"h": 1, "lat": 0}          # R514's decided horizon
T_PASS = 2.0                           # R513's PASS rule: mean > 0 and NW t (lag 5) >= 2.0
MAX_BAD_SHARE = 0.05
STALE_MS = 300_000
EXPECT = {(1, 0): 8.23, (1, 5): 2.80, (6, 0): 4.91, (6, 5): 0.30}   # R513 / R543 levels, rounded


def orders(tr, mk, hs_bp, cost_bp, days, horizons=HORIZONS, lats=LATS_MIN):
    """One row per (day, side, horizon, latency) at k 1, R513's rule, with the open-only flag and its first candle."""
    m = dict(zip(mk.t, mk.open))
    nz = tr[tr.volume > 0].sort_values("t")
    tt, lo, hi, op, cl = (nz[c].to_numpy() for c in ("t", "low", "high", "open", "close"))
    taker = cost_bp + R513.TAKER_BP
    out = []
    for t0 in days:
        mid = m.get(t0)
        if mid is None or not mid > 0:
            continue
        for side, sgn in (("buy", 1), ("sell", -1)):
            limit = mid * (1 - sgn * hs_bp / 1e4)
            thr = (lo < limit) if sgn == 1 else (hi > limit)
            ext_open = np.isclose(lo if sgn == 1 else hi, op, rtol=1e-12, atol=0.0)
            cl_thr = (cl < limit) if sgn == 1 else (cl > limit)
            for h in horizons:
                end = t0 + h * R513.H_MS
                mid_h = m.get(end)
                if mid_h is None or not mid_h > 0:
                    continue
                miss = sgn * (mid_h / mid - 1) * 1e4 + taker
                for lat in lats:
                    arrive = t0 + lat * 60_000
                    assert arrive % R513.M5_MS == 0, "arrival must sit on a 5-minute candle boundary"
                    sel = np.where((tt + R513.M5_MS <= end) & (tt >= arrive))[0]
                    th = sel[thr[sel]]
                    filled = len(th) > 0
                    open_only = bool(filled and len(th) == 1 and th[0] == sel[0] and ext_open[th[0]]
                                     and not cl_thr[th[0]])
                    prev = np.where(tt < arrive)[0]
                    out.append({"t": t0, "side": side, "h": h, "lat": lat, "limit": limit, "arrive": arrive,
                                "filled": filled, "open_only": open_only,
                                "first_tt": int(tt[sel[0]]) if len(sel) else -1,
                                "prev_age_ms": int(arrive - tt[prev[-1]] - R513.M5_MS) if len(prev) else -1,
                                "sav_fill": taker - (-hs_bp + R513.MAKER_BP), "sav_miss": taker - miss})
    return pd.DataFrame(out)


def all_orders():
    """R513's thin coins, its window, with the data checks R543 made."""
    print(f"R543 receipts: {R543.check_receipts()} matched")
    coins = R513.coin_table()
    R513.check_data(coins)
    coins = coins[coins.thin]
    days = list(range(R513.ms(R513.START), R513.ms(R513.END) + R513.DAY, R513.DAY))
    parts = []
    for _, r in coins.iterrows():
        tr = pd.read_parquet(R513.DATA / "trade5m" / f"{r.kraken}.parquet")
        mk = pd.read_parquet(R513.DATA / "mark1h" / f"{r.kraken}.parquet")
        df = orders(tr, mk, r.hs_bp, r.cost_1000_bp, days)
        if len(df):
            parts.append(df.assign(key=r.key, kraken=r.kraken))
    d = pd.concat(parts, ignore_index=True)
    d["saving_bp"] = np.where(d.filled, d.sav_fill, d.sav_miss)
    return d


def reproduce(d):
    """The candle levels must equal R513's and R543's cells before anything is corrected."""
    got = {(h, lat): round(float(g.saving_bp.mean()), 2) for (h, lat), g in d.groupby(["h", "lat"])}
    return {"ok": got == EXPECT, "levels": {f"H{h} lat{lat}": v for (h, lat), v in got.items()}}


def windows(d):
    """Unique (symbol, first candle start) of the open-only fills."""
    f = d[d.open_only]
    return sorted(set(zip(f.kraken, f.first_tt.astype(int))))


def confirm(side, limit, arrive, first_tt, px):
    """True when an execution strictly through the limit happened at or after arrival inside the first candle."""
    lo_t, hi_t = max(first_tt, arrive), first_tt + R513.M5_MS
    for ts, p, _ in px:
        if lo_t <= ts < hi_t and (p < limit if side == "buy" else p > limit):
            return True
    return False


def correct(d, confirmed):
    """confirmed: {row index: bool} for every open-only row. Returns d with fill_x and saving_x."""
    d = d.copy()
    d["confirmed"] = pd.Series(confirmed, dtype=object).reindex(d.index)
    d["fill_x"] = d.filled & (~d.open_only | (d.confirmed == True))  # noqa: E712
    d["saving_x"] = np.where(d.fill_x, d.sav_fill, d.sav_miss)
    # sensitivity: a false fill whose last trade was within 5 min before arrival is read as a taker order at arrival
    stale = d.open_only & (d.confirmed == False) & (d.prev_age_ms >= 0) & (d.prev_age_ms < STALE_MS)  # noqa: E712
    d["saving_stale0"] = np.where(stale, 0.0, d.saving_x)
    return d


def verdict(test, bad_share):
    if bad_share > MAX_BAD_SHARE:
        return "INCOMPLETE"
    if test.get("days", 0) < 30:
        return "UNREADABLE"
    if test["mean_bp"] <= 0:
        return "ARTIFACT"
    if test["nw_t"] >= T_PASS:
        return "CONFIRMED"
    return "WEAK"


def paired(d, a, b, col):
    """Daily mean of col(a) - col(b) over the same orders; NW lag 5."""
    def cell(c):
        g = d[(d.h == c["h"]) & (d.lat == c["lat"])]
        return g.set_index(["t", "key", "side"])[col]
    x = (cell(a) - cell(b)).dropna().groupby(level="t").mean().sort_index().to_numpy(float)
    if len(x) < 10:
        return {"days": int(len(x))}
    _, mu, t = newey_west_t(x, 5)
    return {"days": int(len(x)), "mean_bp": float(mu), "nw_t": float(t)}


def fetch():
    prereg.verify(LANE / "PREREG.md")
    check_inputs(LANE / "PREREG.md")
    d = all_orders()
    rep = reproduce(d)
    if not rep["ok"]:
        raise SystemExit(f"candle levels do not reproduce R513/R543: {rep}")
    DATA.mkdir(parents=True, exist_ok=True)
    receipts, failed = {}, []
    for sym, tt in windows(d):
        f = DATA / f"{sym}_{tt}.json"
        if not f.exists():
            try:
                els, pages, capped = R544.page_all(sym, tt, tt + R513.M5_MS)
            except (R544.NoData, RuntimeError, OSError, ValueError) as e:
                failed.append(f"{f.name}: {e}")      # not cached: a re-run of fetch retries it
                time.sleep(KX.PAUSE)
                continue
            f.write_text(json.dumps({"symbol": sym, "start": int(tt), "pages": pages, "capped": capped,
                                     "elements": els}))
            time.sleep(KX.PAUSE)
        receipts[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (DATA / "receipts.json").write_text(json.dumps(receipts, indent=0, sort_keys=True))
    print(f"fetched {len(receipts)} windows; failed {len(failed)} (re-run fetch to retry)")
    for x in failed[:10]:
        print("  ", x)


def run():
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res = LANE / "results"
    if (res / "started.json").exists():
        raise SystemExit("this lane was started once already: it is read once")
    pin = (LANE / "data_receipts.sha256").read_text().split()[0]
    if prereg.sha256_file(DATA / "receipts.json") != pin:
        raise SystemExit("data/kraken_mk3/receipts.json differs from the pinned hash")
    rec = json.loads((DATA / "receipts.json").read_text())
    d = all_orders()
    rep = reproduce(d)
    if not rep["ok"]:
        raise SystemExit(f"candle levels do not reproduce R513/R543: {rep}")
    cache, bad = {}, set()
    for sym, tt in windows(d):
        f = DATA / f"{sym}_{tt}.json"
        if f.name not in rec:                        # never fetched successfully: bad
            bad.add((sym, tt))
            cache[(sym, tt)] = []
            continue
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != rec[f.name]:
            raise SystemExit(f"{f.name}: missing or differs from its receipt")
        w = json.loads(f.read_text())
        px = R544.prints(w["elements"])
        if w["capped"] or not px:                    # capped, or no execution in a candle with volume: bad
            bad.add((sym, tt))
        cache[(sym, tt)] = px
    res.mkdir(parents=True, exist_ok=True)
    (res / "started.json").write_text(json.dumps({"started": pd.Timestamp.utcnow().isoformat()}) + "\n")
    confirmed = {}
    for i, r in d[d.open_only].iterrows():
        key = (r.kraken, int(r.first_tt))
        confirmed[i] = None if key in bad else confirm(r.side, r.limit, int(r.arrive), int(r.first_tt), cache[key])
    d = correct(d, confirmed)
    oo = d[d.open_only]
    od = oo[(oo.h == DECIDED["h"]) & (oo.lat == DECIDED["lat"])]
    out = {"reproduces": rep, "windows": len(cache), "bad_windows": len(bad),
           "bad_windows_empty": int(sum(1 for k in bad if not cache[k])),
           "bad_share_of_flags_all_cells": float(oo.confirmed.isna().mean()) if len(oo) else 0.0,
           "bad_share_of_flags": float(od.confirmed.isna().mean()) if len(od) else 0.0, "cells": {}}
    for (h, lat), g in d.groupby(["h", "lat"]):
        f = g[g.open_only]
        out["cells"][f"H{h} lat{lat}"] = {
            "orders": int(len(g)), "fill_candles": float(g.filled.mean()), "fill_executions": float(g.fill_x.mean()),
            "open_only": int(len(f)), "open_only_confirmed": int((f.confirmed == True).sum()),  # noqa: E712
            "open_only_false": int((f.confirmed == False).sum()),  # noqa: E712
            "open_only_bad_window": int(f.confirmed.isna().sum()),
            "as_run": R513.daily_test(g, "saving_bp"), "corrected": R513.daily_test(g, "saving_x"),
            "corrected_stale_as_taker": R513.daily_test(g, "saving_stale0")}
    dec = out["cells"][f"H{DECIDED['h']} lat{DECIDED['lat']}"]
    out["decided"] = {"cell": DECIDED, "test": dec["corrected"],
                      "verdict": verdict(dec["corrected"], out["bad_share_of_flags"])}
    out["reported_h1"] = {"cell": REPORTED, "verdict_if_decided": verdict(
        out["cells"][f"H{REPORTED['h']} lat{REPORTED['lat']}"]["corrected"], out["bad_share_of_flags"])}
    out["r543_drop"] = {"as_run": paired(d[d.h == 6], {"h": 6, "lat": 0}, {"h": 6, "lat": 5}, "saving_bp"),
                        "corrected": paired(d[d.h == 6], {"h": 6, "lat": 0}, {"h": 6, "lat": 5}, "saving_x")}
    out["by_side_decided"] = {s: R513.daily_test(d[(d.h == 6) & (d.lat == 0) & (d.side == s)], "saving_x")
                              for s in ("buy", "sell")}
    keep = ["key", "kraken", "t", "side", "h", "lat", "filled", "open_only", "confirmed", "fill_x", "first_tt",
            "prev_age_ms", "saving_bp", "saving_x"]
    d[keep].to_parquet(res / "orders.parquet", index=False)
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"decided": out["decided"], "reported_h1": out["reported_h1"]}, indent=1, default=float))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1:] or ["run"]
    if cmd == ["windows"]:
        d = all_orders()
        print(reproduce(d))
        print("open-only by cell:", d[d.open_only].groupby(["h", "lat"]).size().to_dict())
        print("windows:", len(windows(d)))
    elif cmd == ["fetch"]:
        fetch()
    else:
        run()
