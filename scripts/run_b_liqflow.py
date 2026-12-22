"""R650 b_liqflow_v1: fade a burst of forced-liquidation prints with a passive limit order posted 1-10 s after it.

The rule (experiments/b_liqflow_v1/PREREG.md):
- venues binance-futures (USDT-M), bybit (USDT linear), okex-swap (USDT swaps); BTC, ETH, SOL, XRP, DOGE;
- burst: on (venue, symbol, side) the same-side liquidation notional in USD over the trailing 10 s (exchange
  timestamp) reaches K times the median 1-minute traded notional of the 60 complete minutes before the print's minute
  (from the venue's own 100 ms trade bars); one event per (venue, symbol, side) per 120 s;
- the event is actionable at A = the latest local_timestamp of the window's prints; the order goes in at T0 = A + d;
- after forced sells (side 'sell', longs liquidated) a buy limit at min(last trade, the latest taker-sell price of the
  10 s before T0), symmetric after forced buys; filled at its own price only when a bar starting at or after T0 and
  before T0 + 30 s trades strictly through it; else no trade;
- exit at fill + h as a taker: the bar mid proxy at the exit time, crossed by half the typical spread;
- cost at 1x = maker fee + taker fee + half spread, scored at 1x, 2x, 3x.

usage: python scripts/run_b_liqflow.py dev        (dev days only; refuses once results/dev_verdict.json exists)
       python scripts/run_b_liqflow.py holdout    (once, only after results/dev_verdict.json with gate 0 passed)
"""
import hashlib
import itertools
import json
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "b_liqflow_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
DATA = ROOT / "data" / "tardis_free"
PROVENANCE = ROOT / "docs" / "provenance" / "tardis_free.json"

EXCHANGES = ("binance-futures", "bybit", "okex-swap")
COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE")
FEES = {"binance-futures": (2.0, 5.0), "bybit": (2.0, 5.5), "okex-swap": (2.0, 5.0)}   # bp: maker, taker (VIP0)
KS = (0.1, 1.0)                  # x the median 1-minute traded notional (chosen on dev event counts only)
DS = (1, 5, 10)                  # s after the actionable time
HS = (30, 300)                   # s after the fill
PRIMARY = (1.0, 5, 300)
MAX_LAG_MS = 60_000              # an event received more than 60 s after its exchange time is 'late' and not traded
VENUE_MIN_FILLS = 20             # a venue with fewer primary fills does not count as positive
WINDOW_MS = 10_000
MERGE_MS = 120_000
FILL_MS = 30_000
BAR_MS = 100
MIN_MS = 60_000
STALE_MS = 60_000
SIDE_MS = 10_000                 # the opposite-side price and the exit mid come from the last 10 s
SPREAD_MS = 300_000              # half spread: median over the 300 s before the exit
SPREAD_MIN_BARS = 10
MULTS = (1, 2, 3)
SEED = 650
BOOT = 10_000
WORKERS = 4


def _months(a, b):
    y, m = a
    out = []
    while (y, m) <= b:
        out.append(f"{y}-{m:02d}-01")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


DEV_DAYS = tuple(_months((2021, 1), (2025, 6)))
HOLDOUT_DAYS = tuple(_months((2025, 7), (2026, 12)))


class SealedError(Exception):
    pass


def guard(stage, day):
    """Raise unless `day` belongs to `stage`. Every loader calls this before opening a file."""
    if stage == "dev" and day in DEV_DAYS:
        return
    if stage == "holdout" and day in HOLDOUT_DAYS:
        return
    raise SealedError(f"day {day} is not a {stage} day")


def symbol(ex, coin):
    return f"{coin}-USDT-SWAP" if ex == "okex-swap" else f"{coin}USDT"


def ctvals(path=None):
    p = json.loads(Path(path or DATA / "okx_instruments.json").read_text())
    return {i["instId"]: float(i["ctVal"]) for i in p["instruments"]}


def day_ms(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() * 1000)


# ---------- data checks ----------

def provenance_hashes(path=PROVENANCE):
    return {f["path"]: f["sha256"] for f in json.loads(Path(path).read_text())["file_hashes"]}


def check_file(path, want):
    rel = str(Path(path).relative_to(DATA))
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if want.get(rel) != got:
        raise SystemExit(f"{rel} does not match docs/provenance/tardis_free.json")


def check_hashes(prereg=PREREG):
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


# ---------- loaders ----------

def load_liqs(stage, ex, day, want=None, ctv=None):
    """{(symbol, side): (ts_ms, local_ms, usd)} for the universe, sorted by exchange time (stable)."""
    import pandas as pd
    guard(stage, day)
    path = DATA / "liquidations" / ex / f"{day}.csv.gz"
    if want is not None:
        check_file(path, want)
    df = pd.read_csv(path, usecols=["symbol", "timestamp", "local_timestamp", "side", "price", "amount"])
    return liqs_from_frame(df, ex, ctv or ctvals())


def liqs_from_frame(df, ex, ctv):
    out = {}
    for coin in COINS:
        sym = symbol(ex, coin)
        s = df[df["symbol"] == sym]
        if not len(s):
            continue
        mult = ctv[sym] if ex == "okex-swap" else 1.0
        for side in ("sell", "buy"):
            x = s[s["side"] == side]
            if not len(x):
                continue
            ts = x["timestamp"].to_numpy(np.int64) // 1000
            order = np.argsort(ts, kind="stable")
            usd = (x["price"].to_numpy(float) * x["amount"].to_numpy(float) * mult)[order]
            out[(sym, side)] = (ts[order], x["local_timestamp"].to_numpy(np.int64)[order] // 1000, usd)
    return out


def load_bars(stage, ex, sym, day, want=None):
    import pandas as pd
    guard(stage, day)
    path = DATA / "bars100ms" / ex / sym / f"{day}.parquet"
    if not path.exists():
        return None
    if want is not None:
        check_file(path, want)
    b = pd.read_parquet(path)
    return {k: b[k].to_numpy(np.int64 if k == "t_ms" else float) for k in
            ("t_ms", "last", "low", "high", "buy_qty", "sell_qty", "buy_notional", "sell_notional")}


# ---------- the rule ----------

def median_minute_notional(bars, day0):
    """med[m] = median traded notional of minutes m-60..m-1 (UTC minutes of the day); NaN for m < 60."""
    m = np.clip((bars["t_ms"] - day0) // MIN_MS, 0, 1439)
    per = np.bincount(m, weights=bars["buy_notional"] + bars["sell_notional"], minlength=1440)[:1440]
    med = np.full(1440, np.nan)
    w = np.lib.stride_tricks.sliding_window_view(per, 60)        # w[j] = per[j:j+60]
    med[60:] = np.median(w[:1380], axis=1)
    return med


def detect(ts, local, usd, med, K, day0):
    """Events [(i, t_ms, actionable_ms, window_usd, threshold_usd)] with the 120 s merge."""
    if not len(ts):
        return []
    cum = np.concatenate([[0.0], np.cumsum(usd)])
    hi = np.searchsorted(ts, ts, side="right")
    lo = np.searchsorted(ts, ts - WINDOW_MS, side="right")
    S = cum[hi] - cum[lo]
    minute = (ts - day0) // MIN_MS
    ok_m = (minute >= 60) & (minute < 1440)
    thr = np.full(len(ts), np.inf)
    mm = np.clip(minute, 0, 1439)
    thr[ok_m] = K * med[mm[ok_m]]
    cond = np.isfinite(thr) & (thr > 0) & (S >= thr)
    events, next_ok = [], -np.inf
    for i in np.flatnonzero(cond):
        if ts[i] >= next_ok:
            a = int(local[lo[i]:hi[i]].max())
            events.append((int(i), int(ts[i]), a, float(S[i]), float(thr[i])))
            next_ok = ts[i] + MERGE_MS
    return events


class Book:
    """Index helpers over one symbol-day of 100 ms bars."""

    def __init__(self, bars, ctv=1.0):
        self.t = bars["t_ms"]
        self.end = self.t + BAR_MS
        self.last, self.low, self.high = bars["last"], bars["low"], bars["high"]
        bq, sq = bars["buy_qty"], bars["sell_qty"]
        with np.errstate(divide="ignore", invalid="ignore"):
            self.bv = bars["buy_notional"] / (bq * ctv)
            self.sv = bars["sell_notional"] / (sq * ctv)
        self.ib = np.flatnonzero(bq > 0)
        self.isl = np.flatnonzero(sq > 0)
        self.i2 = np.flatnonzero((bq > 0) & (sq > 0))
        mid = (self.bv[self.i2] + self.sv[self.i2]) / 2
        self.sp2 = np.maximum(0.0, (self.bv[self.i2] - self.sv[self.i2]) / mid) * 1e4
        self.end2 = self.end[self.i2]

    def last_before(self, T):
        j = int(np.searchsorted(self.end, T, side="right")) - 1
        return j

    def side_price(self, T, which):
        """Latest taker-sell ('s') or taker-buy ('b') vwap among bars ending in (T - 10 s, T]."""
        idx = self.isl if which == "s" else self.ib
        k = int(np.searchsorted(self.end[idx], T, side="right")) - 1
        if k < 0 or self.end[idx[k]] <= T - SIDE_MS:
            return None
        return float((self.sv if which == "s" else self.bv)[idx[k]])

    def mid(self, T):
        k = int(np.searchsorted(self.end2, T, side="right")) - 1
        if k >= 0 and self.end2[k] > T - SIDE_MS:
            i = self.i2[k]
            return float((self.bv[i] + self.sv[i]) / 2)
        j = self.last_before(T)
        return float(self.last[j]) if j >= 0 else None

    def half_spread(self, T, span=SPREAD_MS):
        a = int(np.searchsorted(self.end2, T - span, side="right"))
        b = int(np.searchsorted(self.end2, T, side="right"))
        if b - a < SPREAD_MIN_BARS:
            return None
        return 0.5 * float(np.median(self.sp2[a:b]))


def simulate(book, liq_side, T0, hs=HS, pre_event_T=None):
    """One order. Returns {'status', 'limit', 'fill_ms', h: (gross_bp, half_spread_bp)}."""
    j = book.last_before(T0)
    if j < 0 or book.end[j] < T0 - STALE_MS:
        return {"status": "stale"}
    P = float(book.last[j])
    if liq_side == "sell":            # longs were liquidated: forced sells; we buy
        direction, opp = 1, book.side_price(T0, "s")
        limit = min(P, opp) if opp is not None else P
    else:                             # shorts were liquidated: forced buys; we sell
        direction, opp = -1, book.side_price(T0, "b")
        limit = max(P, opp) if opp is not None else P
    a = int(np.searchsorted(book.t, T0, side="left"))
    b = int(np.searchsorted(book.t, T0 + FILL_MS, side="left"))
    through = book.low[a:b] < limit if direction == 1 else book.high[a:b] > limit
    hit = np.flatnonzero(through)
    if not len(hit):
        return {"status": "unfilled", "limit": limit}
    F = int(book.end[a + hit[0]])
    out = {"status": "filled", "limit": limit, "fill_ms": F, "dir": direction}
    for h in hs:
        X = F + h * 1000
        if X > book.end[-1]:
            out[h] = None             # truncated at the day's end
            continue
        m = book.mid(X)
        hsp = book.half_spread(X)
        if hsp is None and pre_event_T is not None:
            hsp = book.half_spread(pre_event_T, span=3_600_000)
        if m is None or hsp is None:
            out[h] = None
            continue
        out[h] = (direction * math.log(m / limit) * 1e4, hsp)
    return out


def process_day(args):
    """All rows for one (stage, exchange, day). Rows: one per (event, clock, d, h)."""
    stage, ex, day, check = args
    want = provenance_hashes() if check else None
    if want is not None:
        check_file(DATA / "okx_instruments.json", want)
    ctv = ctvals()
    day0 = day_ms(day)
    liqs = load_liqs(stage, ex, day, want, ctv)
    maker, taker = FEES[ex]
    rows, audit = [], {"exchange": ex, "day": day, "missing_bars": [], "events": {}}
    for coin in COINS:
        sym = symbol(ex, coin)
        bars = load_bars(stage, ex, sym, day, want)
        if bars is None:
            audit["missing_bars"].append(sym)
            continue
        book = Book(bars, ctv[sym] if ex == "okex-swap" else 1.0)
        med = median_minute_notional(bars, day0)
        for side in ("sell", "buy"):
            if (sym, side) not in liqs:
                continue
            ts, local, usd = liqs[(sym, side)]
            for K in KS:
                ev = detect(ts, local, usd, med, K, day0)
                audit["events"][f"{sym}|{side}|{K}"] = len(ev)
                for (_, t, A, S, thr) in ev:
                    for clock, base in (("local", A), ("exch", t)):
                        for d in DS:
                            late = A - t > MAX_LAG_MS
                            sim = {"status": "late"} if late else simulate(book, side, base + d * 1000, pre_event_T=t)
                            for h in HS:
                                r = {"stage": stage, "exchange": ex, "symbol": sym, "coin": coin, "day": day,
                                     "side": side, "K": K, "clock": clock, "d": d, "h": h, "t_ms": t,
                                     "act_ms": A, "lag_ms": A - t, "burst_usd": S, "thr_usd": thr,
                                     "status": sim["status"], "limit": sim.get("limit", np.nan),
                                     "fill_ms": sim.get("fill_ms", -1), "gross_bp": np.nan, "hs_bp": np.nan,
                                     "fee_bp": maker + taker}
                                if sim["status"] == "filled":
                                    if sim[h] is None:
                                        r["status"] = "no_exit"
                                    else:
                                        r["gross_bp"], r["hs_bp"] = sim[h]
                                rows.append(r)
    return rows, audit


# ---------- statistics ----------

def add_net(df):
    df["cost1x_bp"] = df["fee_bp"] + df["hs_bp"]
    for k in MULTS:
        df[f"net{k}x"] = df["gross_bp"] - k * df["cost1x_bp"]
    return df


def cluster_t(x, g):
    """One-sided t of the mean of x with clusters g (CR1)."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    m = x.mean()
    _, inv = np.unique(np.asarray(g), return_inverse=True)
    G = inv.max() + 1
    if G < 2:
        return float("nan")
    u = np.bincount(inv, weights=x - m, minlength=G)
    v = G / (G - 1) * float(np.sum(u ** 2)) / n ** 2
    return float(m / math.sqrt(v)) if v > 0 else float("nan")


def leave_two_out_min(x, g):
    x = np.asarray(x, float)
    _, inv = np.unique(np.asarray(g), return_inverse=True)
    s = np.bincount(inv, weights=x)
    c = np.bincount(inv).astype(float)
    S, N = x.sum(), len(x)
    best = float("inf")
    for a, b in itertools.combinations(range(len(s)), 2):
        n = N - c[a] - c[b]
        if n > 0:
            best = min(best, (S - s[a] - s[b]) / n)
    return best if math.isfinite(best) else float("nan")


def trimmed_mean(x, frac=0.05):
    from scipy.stats import trim_mean
    return float(trim_mean(np.asarray(x, float), frac)) if len(x) else float("nan")


def day_weights(days, boot=BOOT, seed=SEED):
    G = len(days)
    rng = np.random.default_rng(seed)
    return rng.multinomial(G, np.full(G, 1.0 / G), size=boot)


def boot_p(x, g, days, W):
    """One-sided p of the mean: share of day-resampled means, centred, at or above the observed mean."""
    x = np.asarray(x, float)
    idx = {d: i for i, d in enumerate(days)}
    gi = np.array([idx[d] for d in g])
    s = np.bincount(gi, weights=x, minlength=len(days))
    c = np.bincount(gi, minlength=len(days)).astype(float)
    m = s.sum() / c.sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        mb = (W @ s) / (W @ c)
    mb = mb[np.isfinite(mb)]
    return float(np.mean(mb - m >= m)), mb, m


def summarize(x, g):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "mean": float(x.mean()) if len(x) else float("nan"), "t_day": cluster_t(x, g),
            "trimmed5": trimmed_mean(x), "l2o_min": leave_two_out_min(x, g) if len(x) else float("nan")}


def gate0(prim, venues_pos):
    """The frozen dev rule on the primary cell at 2x."""
    checks = {"n_ge_200": prim["n"] >= 200, "mean_gt_0": prim["mean"] > 0, "t_ge_2": prim["t_day"] >= 2.0,
              "trimmed_gt_0": prim["trimmed5"] > 0, "l2o_gt_0": prim["l2o_min"] > 0, "venues_ge_2": venues_pos >= 2}
    checks = {k: bool(v) for k, v in checks.items()}
    return checks, all(checks.values())


def gate1(hold):
    return {"mean_gt_0": bool(hold["mean"] > 0), "t_ge_1_65": bool(hold["t_day"] >= 1.65)}


def verdict(g0_checks, g0, g1=None):
    if not g0_checks["n_ge_200"]:
        return "INSUFFICIENT"
    if not g0:
        return "NULL"
    if g1 is None:
        return "DEV_PASS_HOLDOUT_PENDING"
    return "PASS" if all(g1.values()) else "DEV_ONLY"


def score(df, stage):
    """Cell table, diagnostics and the primary block for one stage's rows (clock 'local' is scored)."""
    days = DEV_DAYS if stage == "dev" else HOLDOUT_DAYS
    W = day_weights(days)
    out = {"cells": [], "diagnostics": {}}
    loc = df[df["clock"] == "local"]
    for K, d, h in itertools.product(KS, DS, HS):
        c = loc[(loc.K == K) & (loc.d == d) & (loc.h == h)]
        f = c[c.status == "filled"]
        row = {"K": K, "d": d, "h": h, "orders": int(len(c)), "filled": int(len(f)),
               "fill_rate": float(len(f) / len(c)) if len(c) else float("nan"),
               "no_exit": int((c.status == "no_exit").sum()), "stale": int((c.status == "stale").sum()),
               "late": int((c.status == "late").sum()),
               "gross": float(f.gross_bp.mean()) if len(f) else float("nan"),
               "cost1x": float(f.cost1x_bp.mean()) if len(f) else float("nan"),
               "hs": float(f.hs_bp.mean()) if len(f) else float("nan"),
               "days_with_fills": int(f.day.nunique())}
        for k in MULTS:
            s = summarize(f[f"net{k}x"].to_numpy(), f.day.to_numpy()) if len(f) else summarize([], [])
            row[f"net{k}x"] = s["mean"]
            row[f"net{k}x_per_day"] = float(f[f"net{k}x"].sum() / len(days))
            row[f"t{k}x"] = s["t_day"]
            if k == 2:
                row["trimmed2x"], row["l2o2x"] = s["trimmed5"], s["l2o_min"]
                row["boot_p2x"] = boot_p(f.net2x.to_numpy(), f.day.to_numpy(), days, W)[0] if len(f) else float("nan")
        out["cells"].append(row)
    # Romano-Wolf over the 12 cells at 2x, same day draws
    stats, boots = [], []
    for K, d, h in itertools.product(KS, DS, HS):
        f = loc[(loc.K == K) & (loc.d == d) & (loc.h == h) & (loc.status == "filled")]
        if len(f) < 2:
            stats.append(-np.inf)
            boots.append(np.full(W.shape[0], -np.inf))
            continue
        x, g = f.net2x.to_numpy(), f.day.to_numpy()
        t = cluster_t(x, g)
        se = f.net2x.mean() / t if t and math.isfinite(t) and t != 0 else float("nan")
        idx = {dd: i for i, dd in enumerate(days)}
        gi = np.array([idx[dd] for dd in g])
        s_ = np.bincount(gi, weights=x, minlength=len(days))
        c_ = np.bincount(gi, minlength=len(days)).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            mb = (W @ s_) / (W @ c_)
        mb = np.where(np.isfinite(mb), mb, x.mean())
        stats.append(t if math.isfinite(t) else -np.inf)
        boots.append((mb - x.mean()) / se if math.isfinite(se) and se > 0 else np.full(W.shape[0], -np.inf))
    from lab.formulas import romano_wolf
    rw = romano_wolf(np.array(stats), np.column_stack(boots))
    for row, p in zip(out["cells"], rw):
        row["rw_p2x"] = float(p)
    K, d, h = PRIMARY
    pf = loc[(loc.K == K) & (loc.d == d) & (loc.h == h) & (loc.status == "filled")]
    prim = {}
    for k in MULTS:
        prim[f"{k}x"] = summarize(pf[f"net{k}x"].to_numpy(), pf.day.to_numpy()) if len(pf) else summarize([], [])
    prim["boot_p2x"] = boot_p(pf.net2x.to_numpy(), pf.day.to_numpy(), days, W)[0] if len(pf) else float("nan")
    prim["exchange_day_t2x"] = cluster_t(pf.net2x.to_numpy(), (pf.exchange + "|" + pf.day).to_numpy()) if len(pf) else float("nan")
    venue = {}
    for ex in EXCHANGES:
        v = pf[pf.exchange == ex]
        venue[ex] = {"n": int(len(v)), "net1x": float(v.net1x.mean()) if len(v) else float("nan"),
                     "net2x": float(v.net2x.mean()) if len(v) else float("nan"),
                     "net3x": float(v.net3x.mean()) if len(v) else float("nan"),
                     "gross": float(v.gross_bp.mean()) if len(v) else float("nan"),
                     "t2x": cluster_t(v.net2x.to_numpy(), v.day.to_numpy()) if len(v) > 1 else float("nan")}
    prim["venues"] = venue
    prim["venues_positive_2x"] = int(sum(1 for v in venue.values() if v["n"] >= VENUE_MIN_FILLS and v["net2x"] > 0))
    out["primary"] = prim
    # diagnostics (not scored)
    diag = out["diagnostics"]
    diag["side"] = {s: _brief(pf[pf.side == s]) for s in ("sell", "buy")}
    diag["coin"] = {c: _brief(pf[pf.coin == c]) for c in COINS}
    diag["year"] = {y: _brief(pf[pf.day.str[:4] == y]) for y in sorted(pf.day.str[:4].unique())}
    ex_clock = df[(df.clock == "exch") & (df.K == K) & (df.d == d) & (df.h == h) & (df.status == "filled")]
    diag["exchange_clock_primary"] = _brief(ex_clock)
    diag["exchange_clock_by_venue"] = {ex: _brief(ex_clock[ex_clock.exchange == ex]) for ex in EXCHANGES}
    ev = loc[(loc.d == DS[0]) & (loc.h == HS[0])]
    diag["lag_ms"] = {f"{ex}|K{k}": _quant(ev[(ev.exchange == ex) & (ev.K == k)].lag_ms.to_numpy())
                      for ex in EXCHANGES for k in KS}
    diag["side_cells"] = []
    for (K2, d2, h2), s in itertools.product(itertools.product(KS, DS, HS), ("sell", "buy")):
        c = loc[(loc.K == K2) & (loc.d == d2) & (loc.h == h2) & (loc.side == s) & (loc.status == "filled")]
        diag["side_cells"].append({"K": K2, "d": d2, "h": h2, "side": s, **_brief(c)})
    return out


def _brief(f):
    if not len(f):
        return {"n": 0}
    return {"n": int(len(f)), "gross": float(f.gross_bp.mean()), "net1x": float(f.net1x.mean()),
            "net2x": float(f.net2x.mean()), "net3x": float(f.net3x.mean()),
            "t2x": cluster_t(f.net2x.to_numpy(), f.day.to_numpy())}


def _quant(x):
    if not len(x):
        return {"n": 0}
    q = np.percentile(x, [5, 25, 50, 75, 95])
    return {"n": int(len(x)), "p5": float(q[0]), "p25": float(q[1]), "p50": float(q[2]), "p75": float(q[3]),
            "p95": float(q[4])}


# ---------- stages ----------

def run_stage(stage, check=True, workers=WORKERS):
    import pandas as pd
    days = DEV_DAYS if stage == "dev" else HOLDOUT_DAYS
    jobs = [(stage, ex, day, check) for ex in EXCHANGES for day in days]
    rows, audits = [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for r, a in pool.map(process_day, jobs):
            rows.extend(r)
            audits.append(a)
            print(f"{stage} {a['exchange']} {a['day']}: {len(r)} rows", flush=True)
    df = add_net(pd.DataFrame(rows))
    return df, audits


def _json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, default=float, allow_nan=True) + "\n")


def _exclusive(path):
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit(f"{path.relative_to(ROOT)} exists: this stage runs once")


def write_trades(df, stage):
    p = RES / f"{stage}_trades.parquet"
    df.to_parquet(p, index=False)
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None):
    import lab.prereg
    lab.prereg.verify(PREREG)
    from lab import registry
    argv = sys.argv[1:] if argv is None else argv
    if argv not in (["dev"], ["holdout"]):
        raise SystemExit(__doc__)
    stage = argv[0]
    check_hashes()
    RES.mkdir(parents=True, exist_ok=True)
    trials = registry.program_trials(str(ROOT / "registry" / "rounds.csv"))
    if stage == "dev":
        if (RES / "dev_verdict.json").exists():
            raise SystemExit("results/dev_verdict.json exists: the dev stage is decided")
        df, audits = run_stage("dev")
        sc = score(df, "dev")
        cells = pd_cells(sc)
        cells.to_csv(RES / "dev_cells.csv", index=False)
        sha = write_trades(df, "dev")
        prim = sc["primary"]
        checks, ok = gate0(prim["2x"], prim["venues_positive_2x"])
        v = verdict(checks, ok)
        _json({"stage": "dev", "audit": audits, "trades_parquet_sha256": sha, "rows": int(len(df)),
               "program_trials": trials, **sc}, RES / "dev_summary.json")
        _json({"gate0_checks": checks, "gate0_pass": ok, "verdict_after_dev": v,
               "holdout_allowed": ok, "primary_2x": prim["2x"], "venues_positive_2x": prim["venues_positive_2x"],
               "program_trials": trials, "written_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")},
              RES / "dev_verdict.json")
        print(json.dumps({"gate0": checks, "verdict": v, "primary": prim["2x"]}, default=float))
    else:
        vpath = RES / "dev_verdict.json"
        if not vpath.exists():
            raise SystemExit("results/dev_verdict.json missing: the holdout stays sealed until the dev verdict")
        dv = json.loads(vpath.read_text())
        if not dv.get("gate0_pass"):
            raise SystemExit("gate 0 failed on dev: by the frozen rule the holdout stays sealed")
        _exclusive(RES / ".holdout_read_started")
        df, audits = run_stage("holdout")
        sc = score(df, "holdout")
        pd_cells(sc).to_csv(RES / "holdout_cells.csv", index=False)
        sha = write_trades(df, "holdout")
        g1 = gate1(sc["primary"]["2x"])
        v = verdict(dv["gate0_checks"], dv["gate0_pass"], g1)
        _json({"stage": "holdout", "audit": audits, "trades_parquet_sha256": sha, "rows": int(len(df)),
               "program_trials": trials, **sc}, RES / "holdout_summary.json")
        _json({"gate1_checks": g1, "verdict": v, "primary_2x": sc["primary"]["2x"]}, RES / "holdout_verdict.json")
        print(json.dumps({"gate1": g1, "verdict": v}, default=float))


def pd_cells(sc):
    import pandas as pd
    return pd.DataFrame(sc["cells"])


if __name__ == "__main__":
    main()
