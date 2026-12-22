"""R600 a_wfcarry_v1: walk-forward cross-venue perp-perp funding design-gap carry over every same-asset venue pair of
the all-venue panel, scored once on the sealed window 2026-09-01..2026-11-30 (experiments/a_wfcarry_v1/PREREG.md).

The rule, as frozen:
1. Every Monday 00:00 UTC (the decision instant D), each cross-venue pair of perps of one asset is scored by its
   trailing L-day funding differential, from settlements strictly before D only: the short leg is the venue whose
   funding over [D - L days, D) was higher. Net score = gross per day - round-trip cost / 14 days, where the round
   trip is 2 sides x (taker fee + measured $10k walk-the-book cost) on both legs (data/allvenue_books).
2. The book holds at most K pairs, one per asset, equal stake (one unit of notional per leg). Free slots are filled by
   the best-scoring asset pairs whose annualised net score is at least 5%, that are fresh at D and pass the identity
   guards (30-day return correlation >= 0.9, median price ratio within 5%). A held pair exits on a Monday when its
   gross trailing spread falls below 2.5% a year; any day when a leg stops trading (dead) or the legs' price ratio
   moves 20% from entry (blowout). Marks, freshness and funding are lab.xfund_v2's (fixed quantity per leg).
3. Daily net on stake = (sum of pair P&L - k x cost of the legs traded that day) / (2 K), at k = 1, 2, 3.

Writes experiments/a_wfcarry_v1/results/{daily.csv, pairs.csv, by_venue_pair.csv, cells.csv, placebo.csv,
report.json}. The sealed window is read once: results/.read_started is created before any statistic and the script
refuses to run again while it exists (--rerun-after-crash records a second start in report.json).

usage: python scripts/run_a_wfcarry.py [--dry] [--rerun-after-crash] [--placebo 100] [--workers 3]
--dry builds legs, costs and coverage counts only (no funding value, no return) and prints them.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import xfund as v1  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab.allvenue import FEES  # noqa: E402
from lab.inference import boot_means  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "a_wfcarry_v1"
PREREG = LANE / "PREREG.md"
OUT = LANE / "results"
PANEL = ROOT / "data" / "allvenue_funding"
BOOKS = ROOT / "data" / "allvenue_books" / "2026-12-21"
TBILL = LANE / "inputs" / "tbill_dtb3_20261221.csv"

DAY, H = v1.DAY, v1.H
T0 = int(pd.Timestamp("2021-01-01", tz="UTC").value // 10**6)
END = int(pd.Timestamp("2026-12-01", tz="UTC").value // 10**6)       # the panel's end (exclusive for funding rows)
SEAL0 = dt.date(2026, 9, 1)                                           # sealed decision window, inclusive
SEAL1 = dt.date(2026, 11, 30)

LOOKBACKS = (7, 14, 30)
SLOTS = (10, 20)
THRESHOLD = 0.05            # net score, per year
EXIT_FRACTION = 0.5         # a held pair exits below THRESHOLD x EXIT_FRACTION gross
HOLD_DAYS = 14.0            # cost amortisation
COVERAGE = 0.9              # share of the window's hours with a funding row, per leg
CORR_DAYS, CORR_MIN, CORR_OBS = 30, 0.9, 20
RATIO_DAYS, RATIO_DEV, RATIO_OBS = 30, 0.05, 10
COSTS = (1, 2, 3)
DECIDE_COST = 2
ALPHA = 0.05
TRIM = 10
BOOT_N, BOOT_BLOCK, SEED = 10_000, 10, 600
TBILL_LAG_DAYS = 2
BAD_GUARD = ("fail", "noisy")

EEA = frozenset(("okx_xperp", "kraken", "hyperliquid", "lighter", "dydx", "deribit"))
NEW_VENUES = frozenset(("okx", "bitget", "deribit", "bitfinex", "dydx"))
BINANCE_SEEN = frozenset(("gate", "mexc", "hyperliquid"))
IMPACT_PROXY = ("okx", "bitget", "gate")           # Binance perp books are unobtainable (HTTP 451)
DEFAULT_QUANTILE = 0.75


def cells():
    return [(l, k) for l in LOOKBACKS for k in SLOTS]


def cell_name(l, k):
    return f"L{l} K{k}"


def day_index(ms):
    return (np.asarray(ms, np.int64) - T0) // DAY


def date_of(d, t0=T0):
    return (pd.Timestamp(t0 + int(d) * DAY, unit="ms")).date()


def n_days(t0=T0, end=END):
    return (end - t0) // DAY + 1


# ---------------------------------------------------------------- legs

class Legs:
    """Per leg (one perp contract on one venue): identity, the score buckets (funding settled in [day k, day k + 1),
    and hours covered), and the xfund_v2 Daily used for marks, freshness and the funding earned."""

    def __init__(self, names, venue, asset, sf, hc, series, close_adj, t0, nd):
        self.names, self.venue, self.asset = list(names), np.asarray(venue, object), np.asarray(asset, object)
        self.t0, self.nd = t0, nd
        self.cs = np.hstack([np.zeros((len(names), 1)), np.cumsum(sf, axis=1)])    # cs[:, k] = buckets < k
        self.ch = np.hstack([np.zeros((len(names), 1)), np.cumsum(hc, axis=1)])
        self.series = series
        self.close_adj = close_adj
        self.fresh = np.vstack([s.fresh for s in series]) if series else np.zeros((0, nd), bool)
        self.val = np.vstack([s.val for s in series]) if series else np.zeros((0, nd))
        self.first_hour = np.array([int(np.flatnonzero(h > 0)[0]) if (h > 0).any() else 2**30 for h in hc])

    def __len__(self):
        return len(self.names)

    def window(self, idx, D, l):
        """(funding sum, coverage) over settlements in [D - l days, D) for leg indices idx."""
        idx = np.asarray(idx)
        s = self.cs[idx, D] - self.cs[idx, D - l]
        c = (self.ch[idx, D] - self.ch[idx, D - l]) / (24.0 * l)
        return s, c


def _leg_codes(frame):
    """(row code, names 'venue|symbol', asset per name) without building a string per row."""
    v = frame.venue.astype("category")
    s = frame.symbol.astype("category")
    key = v.cat.codes.to_numpy(np.int64) * (len(s.cat.categories) + 1) + s.cat.codes.to_numpy(np.int64)
    uniq, first, inv = np.unique(key, return_index=True, return_inverse=True)
    vc, sc = v.cat.categories, s.cat.categories
    vcodes, scodes = v.cat.codes.to_numpy()[first], s.cat.codes.to_numpy()[first]
    names = [f"{vc[a]}|{sc[b]}" for a, b in zip(vcodes, scodes)]
    asset = np.asarray(frame.asset.iloc[first].astype(str))
    return inv.astype(np.int64).ravel(), names, list(asset)


def build_legs(fund, bars, t0=T0, end=END):
    """Legs from a funding frame (asset, venue, symbol, hour, settle_ms, rate_per_hour[, guard]) and a perp bar frame
    (asset, venue, symbol, day, close, close_adj, volume[, guard]). A leg needs both."""
    nd = n_days(t0, end)
    if "guard" in bars:
        bars = bars[~bars.guard.astype(str).isin(BAD_GUARD)]
    bcode, bnames, basset = _leg_codes(bars)
    code0 = {n: i for i, n in enumerate(bnames)}
    L0 = len(bnames)
    sf = np.zeros((L0, nd))
    hc = np.zeros((L0, nd))
    fm = np.zeros((L0, nd))
    nm = np.zeros((L0, nd), np.int64)
    fund_asset = {}
    for chunk in ([fund] if isinstance(fund, pd.DataFrame) else fund):
        if "guard" in chunk:
            chunk = chunk[~chunk.guard.astype(str).isin(BAD_GUARD)]
        if chunk.empty:
            continue
        fcode, fnames, fasset = _leg_codes(chunk)
        fund_asset.update(zip(fnames, fasset))
        fmap = np.array([code0.get(n, -1) for n in fnames], np.int64)
        fi = fmap[fcode]
        s = chunk.settle_ms.to_numpy(np.int64)
        r = chunk.rate_per_hour.to_numpy(np.float64)
        hr = chunk.hour.to_numpy(np.int64)
        ok = (fi >= 0) & (s >= t0) & (s < end) & np.isfinite(r)
        fi, s, r, hr = fi[ok], s[ok], r[ok], hr[ok]
        # score buckets: settlement s in [t0 + k DAY, t0 + (k + 1) DAY) -> k; known at any instant D > s
        k = (s - t0) // DAY
        sf += np.bincount(fi * nd + k, weights=r, minlength=L0 * nd).reshape(L0, nd)
        hc += np.bincount(fi * nd + k, minlength=L0 * nd).reshape(L0, nd)
        # marks: xfund's rule, a settlement at s (floored to the hour) belongs to day ceil((s - t0) / DAY)
        th = s - s % H
        dm = (th - t0 + DAY - 1) // DAY
        okm = (dm >= 1) & (dm < nd)
        fm += np.bincount(fi[okm] * nd + dm[okm], weights=r[okm], minlength=L0 * nd).reshape(L0, nd)
        settle_row = okm & (hr == s)
        nm += np.bincount(fi[settle_row] * nd + dm[settle_row], minlength=L0 * nd).reshape(L0, nd)
    have = [i for i, n in enumerate(bnames) if n in fund_asset]       # a leg needs funding rows and bars
    names = [bnames[i] for i in have]
    sf, hc, fm, nm = sf[have], hc[have], fm[have], nm[have]
    code = {n: i for i, n in enumerate(names)}
    L = len(names)
    venue = [n.split("|", 1)[0] for n in names]
    asset = [fund_asset[n] for n in names]
    series, adj = [], []
    bmap = np.array([code.get(n, -1) for n in bnames], np.int64)
    bi = bmap[bcode]
    order = np.argsort(bi, kind="stable")
    bounds = np.searchsorted(bi[order], np.arange(L + 1))
    for i, n in enumerate(names):
        g = bars.iloc[order[bounds[i]:bounds[i + 1]]]
        t = g.day.to_numpy(np.float64)
        close, fresh = v2.daily_prices(t, g.close.to_numpy(np.float64), g.volume.to_numpy(np.float64), DAY, t0, nd)
        ca, _ = v2.daily_prices(t, g.close_adj.to_numpy(np.float64), g.volume.to_numpy(np.float64), DAY, t0, nd)
        series.append(v2.Daily.build(close, fresh, fm[i], nm[i]))
        adj.append(ca)
    return Legs(names, venue, asset, sf, hc, series, np.vstack(adj) if adj else np.zeros((0, nd)), t0, nd)


def load_panel():
    import pyarrow.parquet as pq
    dic = ["asset", "venue", "symbol", "guard"]

    def fund():
        f = pq.ParquetFile(PANEL / "panel_funding_hourly.parquet", read_dictionary=dic)
        for b in f.iter_batches(batch_size=4_000_000,
                                columns=["asset", "venue", "symbol", "hour", "settle_ms", "rate_per_hour", "guard"]):
            yield b.to_pandas()

    bars = pq.read_table(PANEL / "panel_bars_daily.parquet",
                         columns=["asset", "venue", "symbol", "day", "close", "close_adj", "volume", "kind", "guard"],
                         read_dictionary=dic + ["kind"]).to_pandas()
    bars = bars[bars.kind.astype(str) == "perp"].drop(columns="kind")
    return fund(), bars


# ---------------------------------------------------------------- costs

def taker_fees():
    return {v: t / 1e4 for v, p, t, *_ in FEES if p == "perp"}


def book_impact(books):
    """{venue|symbol: $10k walk-the-book cost per side (fraction)}: per snapshot the mean of the buy and sell side,
    then the median over snapshots; NaN when the shown book is thinner than $10k in every snapshot."""
    b = books[books.kind == "perp"].copy()
    b["side10"] = (b.buy_10k_bp + b.sell_10k_bp) / 2.0
    b["_k"] = b.venue.astype(str) + "|" + b.symbol.astype(str)
    agg = b.groupby("_k").side10.median()                       # median skips NaN snapshots
    asset = b.drop_duplicates("_k").set_index("_k")[["venue", "asset"]]
    return (agg / 1e4).to_dict(), asset


def leg_costs(legs, books):
    """Cost per leg-side (fraction of notional) at 1x: taker fee + measured $10k impact. Binance perps take the median
    impact of the same asset on OKX, Bitget and Gate; a leg with no book row takes its venue's 75th percentile of
    measured impacts; a leg whose book is thinner than $10k is untradeable (NaN)."""
    fee = taker_fees()
    imp, meta = book_impact(books)
    listed = set(meta.index)
    meta = meta.assign(imp=pd.Series(imp))
    proxy = (meta[meta.venue.isin(IMPACT_PROXY)].dropna(subset=["imp"]).groupby("asset").imp.median().to_dict())
    default = meta.dropna(subset=["imp"]).groupby("venue").imp.quantile(DEFAULT_QUANTILE).to_dict()
    bin_default = float(np.quantile(list(proxy.values()), DEFAULT_QUANTILE)) if proxy else math.nan
    out, src = np.full(len(legs), np.nan), []
    for i, n in enumerate(legs.names):
        v, a = legs.venue[i], legs.asset[i]
        if v == "binance":
            x, how = (proxy[a], "proxy") if a in proxy else (bin_default, "default")
        elif n in listed:
            x, how = imp.get(n, math.nan), "book"
            if not math.isfinite(x):
                how = "thin"
        else:
            x, how = default.get(v, math.nan), "default"
        out[i] = fee.get(v, math.nan) + x if math.isfinite(x) else math.nan
        src.append(how)
    return out, np.array(src, object)


# ---------------------------------------------------------------- pairs, universes and scores

def all_pairs(legs):
    """(i, j) leg indices of every cross-venue pair of one asset, i < j."""
    df = pd.DataFrame({"a": legs.asset, "v": legs.venue, "i": np.arange(len(legs))})
    pi, pj = [], []
    for _, g in df.groupby("a", sort=True):
        ix, vs = g.i.to_numpy(), g.v.to_numpy()
        for x in range(len(ix)):
            for y in range(x + 1, len(ix)):
                if vs[x] != vs[y]:
                    pi.append(ix[x])
                    pj.append(ix[y])
    return np.array(pi, np.int64), np.array(pj, np.int64)


def in_universe(name, va, vb):
    if name == "all":
        return True
    if name == "eea":
        return va in EEA and vb in EEA
    if name == "new":
        if va in NEW_VENUES or vb in NEW_VENUES:
            return True
        if va == "binance":
            return vb not in BINANCE_SEEN
        if vb == "binance":
            return va not in BINANCE_SEEN
        return False
    raise ValueError(name)


def universe_pairs(legs, pi, pj, name):
    m = np.array([in_universe(name, legs.venue[a], legs.venue[b]) for a, b in zip(pi, pj)], bool)
    return pi[m], pj[m]


def rebalance_days(nd, t0=T0, lmax=max(LOOKBACKS)):
    """Mondays 00:00 UTC with a full lookback of the longest L behind them, up to nd - 2."""
    out = []
    for d in range(lmax, nd - 1):
        if date_of(d, t0).weekday() == 0:
            out.append(d)
    return out


def score_date(legs, pi, pj, cost, D, l, hold=HOLD_DAYS):
    """Scores of every pair at instant D from settlements strictly before D: DataFrame (pair, asset, lo, hi, gross,
    net), gross and net per day, eligible pairs only."""
    s, c = legs.window(np.arange(len(legs)), D, l)
    ok_leg = ((c >= COVERAGE) & (legs.first_hour <= D - l) & legs.fresh[:, D] & np.isfinite(legs.val[:, D])
              & (legs.val[:, D] > 0) & np.isfinite(cost))
    m = ok_leg[pi] & ok_leg[pj]
    a, b = pi[m], pj[m]
    diff = (s[b] - s[a]) / l
    lo = np.where(diff >= 0, a, b)
    hi = np.where(diff >= 0, b, a)
    gross = np.abs(diff)
    rt = 2.0 * (cost[a] + cost[b])
    net = gross - rt / hold
    return pd.DataFrame({"pair": np.flatnonzero(m), "asset": legs.asset[a], "lo": lo, "hi": hi, "gross": gross,
                         "net": net})


def best_per_asset(sc):
    """The best net pair per asset (ties: the lower pair index)."""
    if sc.empty:
        return sc
    return sc.sort_values(["asset", "net", "pair"], ascending=[True, False, True]).drop_duplicates("asset")


def held_gross(legs, lo, hi, D, l):
    """Gross trailing spread per day of a held pair in its held orientation, or None if a leg's window is short."""
    s, c = legs.window([lo, hi], D, l)
    if (c < COVERAGE).any() or legs.first_hour[lo] > D - l or legs.first_hour[hi] > D - l:
        return None
    return (s[1] - s[0]) / l


def shuffle_scores(table, rng):
    """Placebo: the (gross, net) values permuted across the assets of one date; pairs and legs stay put, so the
    date's cross-section of scores is preserved exactly."""
    if len(table) < 2:
        return table.copy()
    p = rng.permutation(len(table))
    out = table.copy()
    out["gross"] = table.gross.to_numpy()[p]
    out["net"] = table.net.to_numpy()[p]
    return out


# ---------------------------------------------------------------- guards

def ratio_ok(legs, a, b, d):
    lo = max(d + 1 - RATIO_DAYS, 0)
    x, y = legs.close_adj[a, lo:d + 1], legs.close_adj[b, lo:d + 1]
    fa, fb = legs.fresh[a, lo:d + 1], legs.fresh[b, lo:d + 1]
    ok = np.isfinite(x) & np.isfinite(y) & (x > 0) & (y > 0) & fa & fb
    if ok.sum() < RATIO_OBS:
        return False
    return float(np.median(np.abs(np.log(x[ok] / y[ok])))) < math.log1p(RATIO_DEV)


def guard_ok(legs, a, b, d, cache):
    key = (min(a, b), max(a, b), d)
    if key not in cache:
        r = v1.pair_corr(legs.series[a], legs.series[b], d, CORR_DAYS, CORR_OBS)
        cache[key] = r is not None and r >= CORR_MIN and ratio_ok(legs, a, b, d)
    return cache[key]


# ---------------------------------------------------------------- the book

class _U:
    """The minimal universe lab.xfund_v2.Book.interval reads: series[coin][leg]."""

    def __init__(self, legs):
        self.series = {}
        self.legs = legs

    def get(self, c):
        return self.series[c]


def run_book(legs, cost, tables, l, k, th=THRESHOLD, rng=None, guard_cache=None):
    """Replay one cell. tables: {D: score table (score_date) restricted to the universe}. Returns (daily frame, trades
    frame, contributions frame). Daily columns: day, gross, funding, cost1 (sum over legs traded of the 1x cost per
    side), held, unobserved. Costs are charged on the day of the trade; open pairs are closed on the last row."""
    nd = legs.nd
    days = sorted(tables)
    if not days:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    reb = set(days)
    w0 = days[0]
    cache = {} if guard_cache is None else guard_cache
    book = v2.Book(vset=[], lookback=l, threshold=th, slots=k)
    u = _U(legs)
    coin_of, next_coin = {}, 0
    rows, trades, contrib = [], [], []
    open_meta = {}

    def close(p, d, reason):
        meta = open_meta.pop(id(p))
        c = cost[p.lo] + cost[p.hi]
        trades[meta["i"]].update(exit_day=d, reason=reason, price_pnl=p.price_pnl, funding_pnl=p.funding_pnl,
                                 unobserved=p.unobserved, cost1=trades[meta["i"]]["cost1"] + c)
        contrib.append((d, meta["asset"], 0.0, c))
        return c

    for d in range(w0, nd - 1):
        c_day = 0.0
        keep = []
        for p in book.open:                                     # daily: dead and blowout (lab.xfund_v2's rules)
            a, h = legs.series[p.lo], legs.series[p.hi]
            if a.last_fresh < d or h.last_fresh < d:
                c_day += close(p, d, "dead")
            elif v2.ratio_move(a, h, p, d) > math.log1p(book.blowout):
                c_day += close(p, d, "blowout")
            else:
                keep.append(p)
        book.open = keep
        if d in reb:
            tab = best_per_asset(tables[d])
            if rng is not None:
                tab = shuffle_scores(tab, rng)
            by_asset = tab.set_index("asset") if len(tab) else None
            keep = []
            for p in book.open:                                 # Monday: the spread exit
                a, h = legs.series[p.lo], legs.series[p.hi]
                if not (a.fresh[d] and h.fresh[d]):
                    keep.append(p)
                    continue
                asset = open_meta[id(p)]["asset"]
                if rng is not None and by_asset is not None and asset in by_asset.index:
                    g = float(by_asset.loc[asset, "gross"])
                else:
                    g = held_gross(legs, p.lo, p.hi, d, l)
                if g is None or g * 365.0 < th * EXIT_FRACTION:
                    c_day += close(p, d, "spread")
                else:
                    keep.append(p)
            book.open = keep
            free = k - len(book.open)
            if free > 0 and by_asset is not None:
                held = {open_meta[id(p)]["asset"] for p in book.open}
                cand = tab[(tab.net * 365.0 >= th) & ~tab.asset.isin(held)]
                cand = cand.sort_values(["net", "pair"], ascending=[False, True])
                for row in cand.itertuples(index=False):
                    if free == 0:
                        break
                    lo, hi = int(row.lo), int(row.hi)
                    if not guard_ok(legs, lo, hi, d, cache):
                        continue
                    if row.asset not in coin_of:
                        coin_of[row.asset] = next_coin
                        next_coin += 1
                    p = v2.Position(coin_of[row.asset], lo, hi, d, float(row.net) * 365.0,
                                    pl_e=float(legs.val[lo, d]), ph_e=float(legs.val[hi, d]))
                    book.open.append(p)
                    c = cost[lo] + cost[hi]
                    c_day += c
                    open_meta[id(p)] = {"i": len(trades), "asset": row.asset}
                    contrib.append((d, row.asset, 0.0, c))
                    trades.append({"asset": row.asset, "long": legs.names[lo], "short": legs.names[hi],
                                   "long_venue": legs.venue[lo], "short_venue": legs.venue[hi], "entry_day": d,
                                   "exit_day": None, "score_in": float(row.net) * 365.0,
                                   "gross_in": float(row.gross) * 365.0, "reason": None, "cost1": c})
                    free -= 1
        # the interval d -> d + 1, per position (lab.xfund_v2.Book.interval on one position at a time)
        g_day = f_day = 0.0
        n_unobs = 0
        for p in book.open:
            u.series[p.coin] = {p.lo: legs.series[p.lo], p.hi: legs.series[p.hi]}
            before = p.price_pnl + p.funding_pnl
            one = v2.Book(vset=[], lookback=l, threshold=th, slots=1, open=[p])
            g, f, n_u = one.interval(u, d)
            g_day += g
            f_day += f
            n_unobs += n_u
            contrib.append((d, open_meta[id(p)]["asset"], p.price_pnl + p.funding_pnl - before, 0.0))
        if d == nd - 2:
            for p in list(book.open):
                c_day += close(p, d, "end")
            book.open = []
        rows.append({"day": d, "gross": g_day, "funding": f_day, "cost1": c_day, "held": len(book.open) if d < nd - 2
                     else 0, "unobserved": n_unobs})
    daily = pd.DataFrame(rows)
    tr = pd.DataFrame(trades)
    cb = pd.DataFrame(contrib, columns=["day", "asset", "pnl", "cost1"])
    return daily, tr, cb


def net_series(daily, k, slots):
    return (daily.gross - k * daily.cost1) / (2.0 * slots)


# ---------------------------------------------------------------- statistics

def tbill_daily(path, days, t0=T0):
    """Per day the latest DTB3 (per cent) dated at least TBILL_LAG_DAYS earlier, as a daily rate (/100/365)."""
    t = pd.read_csv(path)
    t.columns = ["date", "pct"]
    t = t[pd.to_numeric(t.pct, errors="coerce").notna()]
    t["date"] = pd.to_datetime(t.date).dt.date
    t["pct"] = t.pct.astype(float)
    dates = [date_of(d, t0) - dt.timedelta(days=TBILL_LAG_DAYS) for d in days]
    s = pd.Series(t.pct.to_numpy(), index=pd.to_datetime(t.date)).sort_index()
    v = s.reindex(pd.to_datetime(dates), method="ffill").to_numpy()
    return v / 100.0 / 365.0


def boot_p(x, n_boot=None, block=BOOT_BLOCK, seed=SEED):
    """One-sided p that the mean is <= 0: stationary block bootstrap (lab.inference) of the mean-removed series."""
    n_boot = BOOT_N if n_boot is None else n_boot
    x = np.asarray(x, float)
    if len(x) < 2 or not np.isfinite(x).all():
        return math.nan
    m = x.mean()
    bm = boot_means((x - m)[:, None], n_boot=n_boot, block=block, rng=np.random.default_rng(seed))[:, 0]
    return float((1 + np.sum(bm >= m)) / (1 + n_boot))


def trimmed_mean(x, trim=TRIM):
    x = np.sort(np.asarray(x, float))
    return float(x[trim:len(x) - trim].mean()) if len(x) > 2 * trim else math.nan


def leave_two_out(contrib, days, k_cost, slots, tbill):
    """Mean daily excess after removing the two assets with the largest net contribution over `days`."""
    c = contrib[contrib.day.isin(days)]
    if c.empty:
        return math.nan, []
    per = (c.pnl - k_cost * c.cost1).groupby(c.asset).sum().sort_values(ascending=False)
    top = list(per.index[:2])
    rest = c[~c.asset.isin(top)]
    by_day = (rest.pnl - k_cost * rest.cost1).groupby(rest.day).sum().reindex(days, fill_value=0.0)
    x = by_day.to_numpy() / (2.0 * slots) - tbill
    return float(x.mean()), top


def window_stats(daily, contrib, slots, days, tb, k_cost):
    """Statistics of one cell on one window at cost multiple k_cost."""
    d = daily.set_index("day").reindex(days)
    gross = d.gross.fillna(0.0).to_numpy()
    c1 = d.cost1.fillna(0.0).to_numpy()
    net = (gross - k_cost * c1) / (2.0 * slots)
    ex = net - tb
    n, mu, t = newey_west_t(ex, 10) if len(ex) > 2 else (len(ex), math.nan, math.nan)
    l2o, top = leave_two_out(contrib, days, k_cost, slots, tb)
    return {"days": len(days), "net_bp_day": float(net.mean() * 1e4) if len(net) else math.nan,
            "net_pct_yr": float(net.mean() * 365 * 100) if len(net) else math.nan,
            "tbill_pct_yr": float(tb.mean() * 365 * 100) if len(tb) else math.nan,
            "excess_bp_day": float(ex.mean() * 1e4) if len(ex) else math.nan,
            "excess_pct_yr": float(ex.mean() * 365 * 100) if len(ex) else math.nan,
            "nw_t10": float(t), "boot_p": boot_p(ex), "trimmed_excess_bp_day": trimmed_mean(ex) * 1e4,
            "l2po_excess_bp_day": l2o * 1e4, "l2po_dropped": top,
            "pos_days": float((net > 0).mean()) if len(net) else math.nan,
            "held_mean": float(d.held.fillna(0).mean()) if len(d) else math.nan}


def passes(s, n_cells):
    return bool(s["excess_bp_day"] > 0 and s["boot_p"] <= ALPHA / n_cells and s["trimmed_excess_bp_day"] > 0
                and s["l2po_excess_bp_day"] > 0)


def windows(daily, t0=T0):
    """(history day indices, sealed day indices) among the book's rows."""
    ds = daily.day.to_numpy()
    dates = np.array([date_of(d, t0) for d in ds])
    return list(ds[dates < SEAL0]), list(ds[(dates >= SEAL0) & (dates <= SEAL1)])


def lead_cell(hist_means):
    """The cell with the highest walk-forward-history 2x mean net (ties: shorter L, then smaller K)."""
    return sorted(hist_means, key=lambda c: (-hist_means[c], c[0], c[1]))[0]


def verdict(decided, lead_sealed_excess):
    if any(decided.values()):
        return "PASS"
    if lead_sealed_excess > 0:
        return "WEAK"
    return "NULL"


# ---------------------------------------------------------------- main

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_inputs(prereg_path, root=ROOT):
    """Check every `sha256 path` line of the PREREG's inputs block; raise on a mismatch or a missing file."""
    text = Path(prereg_path).read_text()
    if "```inputs" not in text:
        return 0
    block = text.split("```inputs", 1)[1].split("```", 1)[0]
    n = 0
    for line in block.strip().splitlines():
        want, rel = line.split()
        got = sha(Path(root) / rel)
        if got != want:
            raise prereg.PreregError(f"{rel}: {got} != frozen {want}")
        n += 1
    return n


def clean(o):
    """JSON-safe: numpy scalars to Python, NaN and inf to None, tuple keys to strings."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def build_tables(legs, cost, pi, pj, l, days):
    return {D: score_date(legs, pi, pj, cost, D, l) for D in days}


def _placebo_one(args):
    legs, cost, tables, l, k, seed, hist, seal, tb_h, tb_s = args
    daily, _, _ = run_book(legs, cost, tables, l, k, rng=np.random.default_rng(seed), guard_cache=GUARD_CACHE)
    d = daily.set_index("day")
    out = {"seed": seed}
    for name, days, tb in (("history", hist, tb_h), ("sealed", seal, tb_s)):
        x = d.reindex(days)
        net = ((x.gross.fillna(0) - DECIDE_COST * x.cost1.fillna(0)) / (2.0 * k)).to_numpy()
        out[f"{name}_net2x_bp_day"] = float(net.mean() * 1e4)
        out[f"{name}_excess2x_bp_day"] = float((net - tb).mean() * 1e4)
    return out


_SHARED = {}
GUARD_CACHE = {}


def _placebo_worker(seed):
    s = _SHARED
    return _placebo_one((s["legs"], s["cost"], s["tables"], s["l"], s["k"], seed, s["hist"], s["seal"], s["tb_h"],
                         s["tb_s"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--rerun-after-crash", action="store_true")
    ap.add_argument("--placebo", type=int, default=100)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args(argv)
    t_start = time.time()
    if not a.dry:
        digest = prereg.verify(PREREG)
        n_inputs = verify_inputs(PREREG)
        marker = OUT / ".read_started"
        starts = []
        if marker.exists():
            if not a.rerun_after_crash:
                raise SystemExit(f"{marker} exists: the sealed window was already read once")
            starts = json.loads(marker.read_text() or "[]")
        OUT.mkdir(parents=True, exist_ok=True)
        starts.append(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        marker.write_text(json.dumps(starts))
    fund, bars = load_panel()
    legs = build_legs(fund, bars)
    del fund, bars
    books = pd.concat([pd.read_parquet(p) for p in sorted(BOOKS.glob("*.parquet"))], ignore_index=True)
    cost, src = leg_costs(legs, books)
    pi, pj = all_pairs(legs)
    days = rebalance_days(legs.nd)
    print(f"legs {len(legs)}, pairs {len(pi)}, Mondays {len(days)} ({date_of(days[0])}..{date_of(days[-1])}); "
          f"cost source {pd.Series(src).value_counts().to_dict()}; load {time.time() - t_start:.0f}s", flush=True)
    if a.dry:
        for l in LOOKBACKS:
            n = []
            for D in days[::26]:
                _, c = legs.window(np.arange(len(legs)), D, l)
                ok = (c >= COVERAGE) & legs.fresh[:, D] & np.isfinite(cost)
                n.append((str(date_of(D)), int((ok[pi] & ok[pj]).sum())))
            print(f"L{l} eligible pairs (coverage and freshness only):", n)
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    universes = ("all", "eea", "new")
    upairs = {u: universe_pairs(legs, pi, pj, u) for u in universes}
    tb_cache = {}
    results, daily_out, trades_out, contrib_keep = [], [], [], {}
    for uname in universes:
        upi, upj = upairs[uname]
        for l in LOOKBACKS:
            tables = build_tables(legs, cost, upi, upj, l, days)
            for k in SLOTS:
                daily, tr, cb = run_book(legs, cost, tables, l, k, guard_cache=GUARD_CACHE)
                if daily.empty:
                    continue
                hist, seal = windows(daily)
                for wname, wd in (("history", hist), ("sealed", seal)):
                    key = tuple(wd[:1] + wd[-1:]) + (len(wd),)
                    if key not in tb_cache:
                        tb_cache[key] = tbill_daily(TBILL, wd)
                    tb = tb_cache[key]
                    for kc in COSTS:
                        s = window_stats(daily, cb, k, wd, tb, kc)
                        results.append({"universe": uname, "cell": cell_name(l, k), "L": l, "K": k, "window": wname,
                                        "cost_x": kc, "trades": int(((tr.entry_day >= wd[0]) & (tr.entry_day <= wd[-1])
                                                                     ).sum()) if len(tr) and wd else 0, **s})
                daily = daily.assign(universe=uname, cell=cell_name(l, k), date=[str(date_of(d)) for d in daily.day])
                for kc in COSTS:
                    daily[f"net{kc}x"] = net_series(daily, kc, k)
                daily_out.append(daily)
                if len(tr):
                    tr = tr.assign(universe=uname, cell=cell_name(l, k),
                                   entry_date=[str(date_of(d)) for d in tr.entry_day],
                                   exit_date=[str(date_of(d)) for d in tr.exit_day])
                    trades_out.append(tr)
                contrib_keep[(uname, l, k)] = (cb, tables if uname == "all" else None)
                print(f"{uname} {cell_name(l, k)} done {time.time() - t_start:.0f}s", flush=True)
    cells_df = pd.DataFrame(results)
    n_cells = len(cells())
    cells_df["passes"] = [passes(r, n_cells) for r in cells_df.to_dict("records")]
    cells_df.to_csv(OUT / "cells.csv", index=False)
    daily_all = pd.concat(daily_out, ignore_index=True)
    daily_all[["universe", "cell", "day", "date", "gross", "funding", "cost1", "held", "unobserved", "net1x", "net2x",
               "net3x"]].to_csv(OUT / "daily.csv", index=False)
    trades_all = pd.concat(trades_out, ignore_index=True) if trades_out else pd.DataFrame()
    trades_all.to_csv(OUT / "pairs.csv", index=False)

    sel = cells_df[(cells_df.universe == "all") & (cells_df.cost_x == DECIDE_COST)]
    hist_means = {(int(r.L), int(r.K)): r.net_bp_day for r in sel[sel.window == "history"].itertuples()}
    lead = lead_cell(hist_means)
    sealed = sel[sel.window == "sealed"].set_index("cell")
    decided = {c: bool(sealed.loc[c, "passes"]) for c in sealed.index}
    lead_ex = float(sealed.loc[cell_name(*lead), "excess_bp_day"])
    word = verdict(decided, lead_ex)

    # by venue pair, lead cell, all venues
    tl = trades_all[(trades_all.universe == "all") & (trades_all.cell == cell_name(*lead))].copy()
    tl["venue_pair"] = [" / ".join(sorted((a, b))) for a, b in zip(tl.long_venue, tl.short_venue)]
    tl["window"] = np.where(pd.to_datetime(tl.entry_date).dt.date >= SEAL0, "sealed", "history")
    k_lead = lead[1]
    for kc in COSTS:
        tl[f"net{kc}x_units"] = tl.price_pnl + tl.funding_pnl - kc * tl.cost1
    tl["days"] = tl.exit_day - tl.entry_day
    byvp = tl.groupby(["window", "venue_pair"]).agg(trades=("asset", "size"), pair_days=("days", "sum"),
                                                     funding_units=("funding_pnl", "sum"),
                                                     price_units=("price_pnl", "sum"),
                                                     net1x_units=("net1x_units", "sum"),
                                                     net2x_units=("net2x_units", "sum"),
                                                     net3x_units=("net3x_units", "sum")).reset_index()
    byvp["net2x_bp_per_pair_day"] = byvp.net2x_units / byvp.pair_days.clip(lower=1) * 1e4
    byvp["share_of_book_net2x"] = byvp.net2x_units / byvp.groupby("window").net2x_units.transform("sum")
    byvp.sort_values(["window", "net2x_units"], ascending=[True, False]).to_csv(OUT / "by_venue_pair.csv",
                                                                                  index=False)
    top_assets = (tl.groupby(["window", "asset"]).net2x_units.sum().reset_index()
                  .sort_values(["window", "net2x_units"], ascending=[True, False]).groupby("window").head(10))

    # placebo on the lead cell, all venues
    cb, tables = contrib_keep[("all",) + lead]
    lead_daily = daily_all[(daily_all.universe == "all") & (daily_all.cell == cell_name(*lead))]
    hist, seal = windows(lead_daily)
    _SHARED.update(legs=legs, cost=cost, tables=tables, l=lead[0], k=lead[1], hist=hist, seal=seal,
                   tb_h=tbill_daily(TBILL, hist), tb_s=tbill_daily(TBILL, seal))
    seeds = [SEED * 1000 + i for i in range(a.placebo)]
    if a.workers > 1 and a.placebo:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(a.workers) as pool:
            plac = pool.map(_placebo_worker, seeds)
    else:
        plac = [_placebo_worker(s) for s in seeds]
    plac = pd.DataFrame(plac)
    plac.to_csv(OUT / "placebo.csv", index=False)
    real = sel.set_index(["cell", "window"])
    plac_summary = {}
    for w in ("history", "sealed"):
        r = float(real.loc[(cell_name(*lead), w), "net_bp_day"])
        col = plac[f"{w}_net2x_bp_day"] if len(plac) else pd.Series(dtype=float)
        plac_summary[w] = {"real_net2x_bp_day": r, "placebo_mean": float(col.mean()) if len(col) else None,
                           "placebo_p95": float(col.quantile(0.95)) if len(col) else None,
                           "share_placebo_at_or_above_real": float((col >= r).mean()) if len(col) else None,
                           "replicas": int(len(col))}

    from lab import registry
    report = {
        "round": "R600", "lane": "a_wfcarry_v1", "prereg_sha256": digest,
        "script_sha256": sha(Path(__file__)), "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                                                       capture_output=True, text=True).stdout.strip(),
        "starts": starts, "inputs_verified": n_inputs, "run_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "seconds": round(time.time() - t_start, 1),
        "inputs": {"panel_funding_hourly": sha(PANEL / "panel_funding_hourly.parquet"),
                   "panel_bars_daily": sha(PANEL / "panel_bars_daily.parquet"),
                   "books": {p.name: sha(p) for p in sorted(BOOKS.glob("*.parquet"))}, "tbill": sha(TBILL)},
        "legs": len(legs), "pairs": int(len(pi)), "pairs_by_universe": {u: int(len(upairs[u][0])) for u in universes},
        "mondays": len(days), "cost_source": pd.Series(src).value_counts().to_dict(),
        "decided_cost_x": DECIDE_COST, "alpha_per_cell": ALPHA / n_cells, "cells": n_cells,
        "lead_cell": cell_name(*lead), "lead_rule": "highest all-venue walk-forward-history 2x mean net",
        "decided_sealed_pass": decided, "verdict": word,
        "sealed_all_2x": sealed.drop(columns=["universe", "window", "cost_x"]).reset_index().to_dict("records"),
        "top_assets_lead": top_assets.to_dict("records"), "placebo_lead": plac_summary,
        "program_trials_at_run": registry.program_trials(ROOT / "registry" / "rounds.csv"),
    }
    (OUT / "report.json").write_text(json.dumps(clean(report), indent=2) + "\n")
    print(f"verdict {word}; lead {cell_name(*lead)}; {time.time() - t_start:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
