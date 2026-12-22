"""R601 a_cashbasis_v1: walk-forward cash-and-carry (book A: long spot, short the same asset's perp on any venue) and
dated-futures basis against the same venue's trailing perp funding (book B), scored once on the sealed window
2026-09-01..2026-11-30 (experiments/a_cashbasis_v1/PREREG.md).

The rule, as frozen:
- Book A. Every Monday 00:00 UTC (instant D) each (spot, perp) pair of one asset, spot on binance_spot, okx_spot or
  kraken_spot and perp on any panel venue, is scored by the perp's trailing L-day funding from settlements strictly
  before D: g = F_perp(D, L) / L (per day); only g > 0 can enter; n = g - RT / 14 with RT = 2 x (c_spot + c_perp).
  Long spot (fully paid, never levered, no funding), short perp. R600's entry, guards, marks and exits, with the spot
  leg carrying zero funding. Book A is replayed by scripts/run_a_wfcarry.run_book itself: a spot leg is a leg with no
  funding and full funding coverage, so R600's score, guard and Monday-exit code read only the perp's funding.
- Book B. Each Monday every dated contract on binance_um, binance_cm, deribit and kraken (expired ones included) with
  its venue's perp of the same asset (Binance USD-M perp, the Deribit USDC linear perp, the Kraken PF perp): basis
  b = ln(F_dated / P_perp) x 365 / tau from the last closes at or before D, tau = (expiry - D) in days, 14 <= tau <=
  180, both legs fresh; fp = 365 x F_perp(D, L) / L; gap = b - fp. gap > 0: short dated, long perp; gap < 0: long
  dated, short perp. n = |gap| / 365 - RT / min(tau, 28), RT = 2 x (c_dated + c_perp), c_dated = the venue's perp
  taker fee + 2 x the hedge perp's $10k book cost. One position per asset (best contract by n), n x 365 >= 5%, K = 5.
  Monday exit when the held orientation's gap < 2.5% a year (or undefined); exit at the first daily instant with
  tau <= 2 days (no expiry settlement is modelled); daily dead and blowout exits as R600. Inverse contracts are marked
  as linear in USD at fixed quantity.
- Daily net on stake = (sum of pair P&L - k x cost of the legs traded) / (2 K), k = 1, 2, 3.

`replay` below is the generic form of R600's run_book (same order of exits, entries and marks, through
lab.xfund_v2.Book.interval) with hooks for book B's exits and an optional liquidation hook used by R602
(scripts/run_a_levbook.py). With R600's hooks it reproduces run_book exactly (tests/test_run_a_cashbasis.py).

Writes experiments/a_cashbasis_v1/results/{cells.csv, daily.csv, pairs.csv, by_venue.csv, placebo.csv, report.json}.
The sealed window is read once: results/.read_started is created before any statistic.

usage: python scripts/run_a_cashbasis.py [--dry] [--rerun-after-crash] [--placebo 100] [--workers 3]
"""
import argparse
import datetime as dt
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab.allvenue import FEES  # noqa: E402
from scripts import run_a_wfcarry as R  # noqa: E402

LANE = ROOT / "experiments" / "a_cashbasis_v1"
PREREG = LANE / "PREREG.md"
OUT = LANE / "results"
DATED = R.PANEL / "dated"
DAY = R.DAY

SPOT_VENUES = ("binance_spot", "okx_spot", "kraken_spot")
EEA_SPOT = frozenset(("kraken_spot",))
A_LOOKBACKS, A_SLOTS = (7, 30), (10, 20)
B_LOOKBACKS, B_SLOTS = (7, 30), 5
B_VENUES = ("binance_um", "binance_cm", "deribit", "kraken")            # decided
B_EEA = frozenset(("deribit", "kraken"))
B_DIAG = ("okx",)                                                        # live contracts only: reported
HEDGE_VENUE = {"binance_um": "binance", "binance_cm": "binance", "deribit": "deribit", "kraken": "kraken",
               "okx": "okx"}
TAU_MIN, TAU_MAX, TAU_EXIT, B_AMORT = 14.0, 180.0, 2.0, 28.0
N_CELLS = 6
SEED = 601
STAKES = ("10k", "50k", "250k", "1m")


def a_cells():
    return [(l, k) for l in A_LOOKBACKS for k in A_SLOTS]


def b_cells():
    return [(l, B_SLOTS) for l in B_LOOKBACKS]


# ---------------------------------------------------------------- legs

def _series(frame, t0, nd, bar_ms=DAY, t_col="day", adj_col="close_adj"):
    """(Daily with zero funding, close_adj per day) of one leg's daily bars."""
    t = frame[t_col].to_numpy(np.float64)
    vol = frame.volume.to_numpy(np.float64)
    close, fresh = v2.daily_prices(t, frame.close.to_numpy(np.float64), vol, bar_ms, t0, nd)
    adj, _ = v2.daily_prices(t, frame[adj_col].to_numpy(np.float64), vol, bar_ms, t0, nd)
    z = np.zeros(nd)
    return v2.Daily.build(close, fresh, z, z.astype(np.int64)), adj


def spot_legs(bars, t0=R.T0, end=R.END):
    """(names, venues, assets, series, close_adj) of the spot legs in a spot bar frame (asset, venue, symbol, day, close,
    close_adj, volume[, guard]); guard fail and noisy dropped."""
    nd = R.n_days(t0, end)
    if "guard" in bars:
        bars = bars[~bars.guard.astype(str).isin(R.BAD_GUARD)]
    names, venue, asset, series, adj = [], [], [], [], []
    for (v, s), g in bars.groupby([bars.venue.astype(str), bars.symbol.astype(str)], sort=True):
        d, a = _series(g.sort_values("day", kind="stable"), t0, nd)
        if not d.fresh.any():
            continue
        names.append(f"{v}|{s}")
        venue.append(v)
        asset.append(str(g.asset.iloc[0]))
        series.append(d)
        adj.append(a)
    return names, venue, asset, series, adj


def dated_asset(venue, symbol, asset):
    """The panel asset key of a dated contract. contracts.csv parses Binance coin-margined BNBUSD_ as base BN (quote
    BUSD), key X:BN; the contract is BNB's, so Binance contracts take the symbol's base + USDT when the file's key is an
    X: key."""
    if venue in ("binance_um", "binance_cm") and str(asset).startswith("X:"):
        base = symbol.split("_", 1)[0]
        for q in (("USD",) if venue == "binance_cm" else ("USDT", "USDC", "BUSD")):
            if base.endswith(q):
                return base[: -len(q)] + "USDT"
    return str(asset)


def load_contracts(venues, root=DATED):
    """Dated contracts with bars: DataFrame (venue, symbol, asset, margin, expiry_ms, status, path)."""
    out = []
    for v in venues:
        c = pd.read_csv(root / v / "contracts.csv")
        c = c[(c.rows > 0) & c.status.isin(["expired", "live"])].copy()
        c["venue"] = v
        c["asset"] = [dated_asset(v, s, a) for s, a in zip(c.symbol, c.asset)]
        c["path"] = [str(root / v / f"{s}.parquet") for s in c.symbol]
        out.append(c[["venue", "symbol", "asset", "margin", "expiry_ms", "status", "path"]])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def dated_legs(contracts, t0=R.T0, end=R.END, frames=None):
    """(names, venues, assets, series, close_adj, kept contract rows) of dated contracts; daily klines t = bar open.
    frames: optional {path: DataFrame} instead of reading the parquet files (tests)."""
    nd = R.n_days(t0, end)
    names, venue, asset, series, adj, keep = [], [], [], [], [], []
    for i, c in enumerate(contracts.itertuples(index=False)):
        try:
            k = frames[c.path] if frames is not None else pd.read_parquet(c.path)
        except (FileNotFoundError, OSError, KeyError):
            continue
        if k.empty:
            continue
        k = k.sort_values("t", kind="stable").assign(close_adj=k.close)
        d, a = _series(k, t0, nd, t_col="t")
        if not d.fresh.any():
            continue
        names.append(f"{c.venue}|{c.symbol}")
        venue.append(c.venue)
        asset.append(c.asset)
        series.append(d)
        adj.append(a)
        keep.append(i)
    return names, venue, asset, series, adj, contracts.iloc[keep].reset_index(drop=True)


def merge_legs(base, extra):
    """A run_a_wfcarry.Legs with `extra` legs appended: [(names, venues, assets, series, close_adj)]. Appended legs have
    no funding and full funding coverage (so R600's score and exit code read only the funded leg of a pair)."""
    names, venue, asset, series, adj = list(base.names), list(base.venue), list(base.asset), list(base.series), [
        base.close_adj]
    nd = base.nd
    n_new = 0
    for nm, vv, aa, ss, cc in extra:
        names += list(nm)
        venue += list(vv)
        asset += list(aa)
        series += list(ss)
        if len(cc):
            adj.append(np.vstack(cc))
        n_new += len(nm)
    out = R.Legs.__new__(R.Legs)
    out.names, out.venue, out.asset = names, np.asarray(venue, object), np.asarray(asset, object)
    out.t0, out.nd = base.t0, nd
    out.cs = np.vstack([base.cs, np.zeros((n_new, nd + 1))])
    out.ch = np.vstack([base.ch, np.tile(24.0 * np.arange(nd + 1), (n_new, 1))])
    out.series = series
    out.close_adj = np.vstack(adj)
    out.fresh = np.vstack([s.fresh for s in series])
    out.val = np.vstack([s.val for s in series])
    out.first_hour = np.concatenate([base.first_hour, np.zeros(n_new, base.first_hour.dtype)])
    out.n_funded = len(base)
    return out


# ---------------------------------------------------------------- costs

def stake_impact(books, kind, stake="10k"):
    """{venue|symbol: walk-the-book cost per side (fraction) at `stake`}: per snapshot the mean of the buy and sell
    side, then the median over snapshots (NaN snapshots skipped); NaN when the shown book is thinner than the stake in
    every snapshot. '1m' is 2 x the $250k cost (square-root impact; books were walked to $250k). Also returns the
    (venue, asset) of every listed row."""
    s = "250k" if stake == "1m" else stake
    b = books[books.kind == kind].copy()
    b["side"] = (b[f"buy_{s}_bp"] + b[f"sell_{s}_bp"]) / 2.0
    b["_k"] = b.venue.astype(str) + "|" + b.symbol.astype(str)
    agg = b.groupby("_k").side.median() / 1e4
    if stake == "1m":
        agg = 2.0 * agg
    meta = b.drop_duplicates("_k").set_index("_k")[["venue", "asset"]]
    return agg.to_dict(), meta


def perp_costs(legs, books, stake="10k"):
    """(cost per leg-side, impact per leg-side, source) for perp legs at `stake`, by R600's rules (leg_costs): taker
    + measured impact; Binance perps take the median impact of the same asset on OKX, Bitget and Gate, else the 75th
    percentile of those proxies; an unlisted leg takes its venue's 75th percentile; a thinner book is untradeable (NaN).
    Non-perp legs are NaN. At $10k this equals run_a_wfcarry.leg_costs."""
    fee = R.taker_fees()
    imp, meta = stake_impact(books, "perp", stake)
    listed = set(meta.index)
    meta = meta.assign(imp=pd.Series(imp, dtype=float))
    proxy = meta[meta.venue.isin(R.IMPACT_PROXY)].dropna(subset=["imp"]).groupby("asset").imp.median().to_dict()
    default = meta.dropna(subset=["imp"]).groupby("venue").imp.quantile(R.DEFAULT_QUANTILE).to_dict()
    bin_default = float(np.quantile(list(proxy.values()), R.DEFAULT_QUANTILE)) if proxy else math.nan
    n = len(legs)
    cost, impact, src = np.full(n, np.nan), np.full(n, np.nan), []
    n_f = getattr(legs, "n_funded", n)
    for i, name in enumerate(legs.names):
        v, a = legs.venue[i], legs.asset[i]
        if v not in fee or i >= n_f:
            src.append("not_perp")
            continue
        if v == "binance":
            x, how = (proxy[a], "proxy") if a in proxy else (bin_default, "default")
        elif name in listed:
            x, how = imp.get(name, math.nan), "book"
            if not math.isfinite(x):
                how = "thin"
        else:
            x, how = default.get(v, math.nan), "default"
        if math.isfinite(x):
            impact[i] = x
            cost[i] = fee[v] + x
        src.append(how)
    return cost, impact, np.array(src, object)


def spot_fees():
    return {v: t / 1e4 for v, p, t, *_ in FEES if p == "spot"}


def spot_costs(legs, books, stake="10k"):
    """(cost per leg-side, source) for spot legs: spot taker + measured walk-the-book cost at `stake`; a spot leg with
    no book row takes its venue's 75th percentile of measured spot legs; a book thinner than the stake is untradeable.
    Non-spot legs are NaN."""
    fee = spot_fees()
    imp, meta = stake_impact(books, "spot", stake)
    listed = set(meta.index)
    meta = meta.assign(imp=pd.Series(imp, dtype=float))
    default = meta.dropna(subset=["imp"]).groupby("venue").imp.quantile(R.DEFAULT_QUANTILE).to_dict()
    cost, src = np.full(len(legs), np.nan), []
    for i, name in enumerate(legs.names):
        v = legs.venue[i]
        if v not in SPOT_VENUES:
            src.append("not_spot")
            continue
        if name in listed:
            x, how = imp.get(name, math.nan), "book"
            if not math.isfinite(x):
                how = "thin"
        else:
            x, how = default.get(v, math.nan), "default"
        if math.isfinite(x):
            cost[i] = fee[v] + x
        src.append(how)
    return cost, np.array(src, object)


def hedge_index(legs, contracts, dated_idx):
    """Per dated leg, the leg index of its venue's perp of the same asset (-1 if none)."""
    pref = {"deribit": lambda s: s.endswith("USDC-PERPETUAL"), "kraken": lambda s: s.startswith("PF_"),
            "okx": lambda s: s.endswith("-USDT-SWAP"), "binance": lambda s: True}
    by = {}
    for i in range(getattr(legs, "n_funded", len(legs))):
        v = legs.venue[i]
        sym = legs.names[i].split("|", 1)[1]
        if v in pref and pref[v](sym):
            by.setdefault((v, legs.asset[i]), []).append(i)
    out = np.full(len(dated_idx), -1, np.int64)
    for j, (c, di) in enumerate(zip(contracts.itertuples(index=False), dated_idx)):
        cand = by.get((HEDGE_VENUE[c.venue], c.asset), [])
        if len(cand) == 1:
            out[j] = cand[0]
        elif len(cand) > 1:
            raise ValueError(f"{c.venue} {c.symbol}: {len(cand)} hedge perps")
    return out


def dated_costs(perp_cost, perp_impact, hedge, venues):
    """c_dated per contract: the venue's perp taker fee + 2 x the hedge perp's walk-the-book cost (dated books were not
    recorded); NaN when the hedge is missing or untradeable."""
    fee = R.taker_fees()
    out = np.full(len(hedge), np.nan)
    for j, (h, v) in enumerate(zip(hedge, venues)):
        if h >= 0 and math.isfinite(perp_impact[h]) and math.isfinite(perp_cost[h]):
            out[j] = fee[HEDGE_VENUE[v]] + 2.0 * perp_impact[h]
    return out


# ---------------------------------------------------------------- book A

def pairs_a(legs, universe="all"):
    """(spot leg, perp leg) index arrays of every same-asset pair; universe 'all' or 'eea' (Kraken spot against a perp
    on an EEA venue)."""
    n_f = getattr(legs, "n_funded", len(legs))
    spot = [i for i in range(len(legs)) if legs.venue[i] in SPOT_VENUES]
    perp_by = {}
    for i in range(n_f):
        perp_by.setdefault(legs.asset[i], []).append(i)
    si, pj = [], []
    for s in spot:
        for p in perp_by.get(legs.asset[s], []):
            if universe == "eea" and not (legs.venue[s] in EEA_SPOT and legs.venue[p] in R.EEA):
                continue
            si.append(s)
            pj.append(p)
    return np.array(si, np.int64), np.array(pj, np.int64)


def score_a(legs, si, pj, cost, D, l, hold=R.HOLD_DAYS):
    """Book A scores at D from settlements strictly before D: (pair, asset, lo = spot, hi = perp, gross = perp funding
    per day, net), eligible pairs with gross > 0 only (the positive-funding direction)."""
    s, c = legs.window(np.arange(len(legs)), D, l)
    ok = ((c >= R.COVERAGE) & (legs.first_hour <= D - l) & legs.fresh[:, D] & np.isfinite(legs.val[:, D])
          & (legs.val[:, D] > 0) & np.isfinite(cost))
    m = ok[si] & ok[pj]
    a, b = si[m], pj[m]
    gross = s[b] / l
    net = gross - 2.0 * (cost[a] + cost[b]) / hold
    pos = gross > 0
    return pd.DataFrame({"pair": np.flatnonzero(m)[pos], "asset": legs.asset[a][pos], "lo": a[pos], "hi": b[pos],
                         "gross": gross[pos], "net": net[pos]})


def tables_a(legs, cost, si, pj, l, days):
    return {D: score_a(legs, si, pj, cost, D, l) for D in days}


# ---------------------------------------------------------------- book B

class Dated:
    """Book B's contracts: dated leg, hedge perp leg, expiry, venue and asset per contract."""

    def __init__(self, legs, dated_idx, hedge, contracts):
        self.legs = legs
        self.di = np.asarray(dated_idx, np.int64)
        self.hp = np.asarray(hedge, np.int64)
        self.expiry = contracts.expiry_ms.to_numpy(np.int64)
        self.venue = contracts.venue.to_numpy(object)
        self.asset = contracts.asset.to_numpy(object)
        self.symbol = contracts.symbol.to_numpy(object)
        self.margin = contracts.margin.to_numpy(object)

    def __len__(self):
        return len(self.di)

    def subset(self, venues):
        return np.flatnonzero(np.isin(self.venue, list(venues)) & (self.hp >= 0))

    def tau(self, j, d):
        return (self.expiry[j] - (self.legs.t0 + np.asarray(d, np.int64) * DAY)) / DAY


def gaps_b(db, cost, idx, D, l):
    """Every contract of idx with both legs fresh and priced at D, finite costs and a defined trailing perp funding:
    (pair = contract, asset, dated, perp, tau, basis, fp, gap, eligible = 14 <= tau <= 180). Per year."""
    legs = db.legs
    j = np.asarray(idx, np.int64)
    if not len(j):
        return pd.DataFrame(columns=["pair", "asset", "dated", "perp", "tau", "basis", "fp", "gap", "eligible"])
    dl, hp = db.di[j], db.hp[j]
    s, c = legs.window(hp, D, l)
    px_d, px_p = legs.val[dl, D], legs.val[hp, D]
    tau = db.tau(j, D)
    ok = (legs.fresh[dl, D] & legs.fresh[hp, D] & np.isfinite(px_d) & np.isfinite(px_p) & (px_d > 0) & (px_p > 0)
          & np.isfinite(cost[dl]) & np.isfinite(cost[hp]) & (c >= R.COVERAGE) & (legs.first_hour[hp] <= D - l)
          & (tau > 0))
    j, dl, hp, tau, s = j[ok], dl[ok], hp[ok], tau[ok], s[ok]
    basis = np.log(legs.val[dl, D] / legs.val[hp, D]) * 365.0 / tau
    fp = 365.0 * s / l
    return pd.DataFrame({"pair": j, "asset": db.asset[j], "dated": dl, "perp": hp, "tau": tau, "basis": basis,
                         "fp": fp, "gap": basis - fp, "eligible": (tau >= TAU_MIN) & (tau <= TAU_MAX)})


def pick_b(g, cost):
    """Book B candidates from a gap table: eligible contracts, orientation by the sign of the gap, n = |gap| / 365 -
    RT / min(tau, 28); the best contract per asset (ties: the lower contract index)."""
    g = g[g.eligible.astype(bool)]
    if g.empty:
        return g.assign(lo=[], hi=[], sign=[], gross=[], net=[])
    sign = np.where(g.gap.to_numpy() > 0, 1, -1)
    dl, hp = g.dated.to_numpy(), g.perp.to_numpy()
    lo = np.where(sign > 0, hp, dl)                   # gap > 0: long perp, short dated
    hi = np.where(sign > 0, dl, hp)
    rt = 2.0 * (cost[dl] + cost[hp])
    gross = np.abs(g.gap.to_numpy()) / 365.0
    net = gross - rt / np.minimum(g.tau.to_numpy(), B_AMORT)
    return R.best_per_asset(g.assign(lo=lo, hi=hi, sign=sign, gross=gross, net=net))


# ---------------------------------------------------------------- generic replay

def replay(legs, cost, days, k, pick, monday_exit, daily_exit, guard, th=R.THRESHOLD, risk=None):
    """R600's run_book with hooks. pick(D) -> candidate table (asset, pair, lo, hi, net, gross, ...), one row per asset;
    monday_exit(p, meta, D) -> bool, called on rebalance days for held pairs with both legs fresh; daily_exit(p, meta,
    d) -> reason or None; guard(lo, hi, d) -> bool. risk (optional, R602): an object with `start(d, open)` returning
    {id(p): (liquidated leg 'lo' or 'hi', that leg's P&L for the day)} for the interval d -> d + 1 and `after(d, p,
    lo_pnl, hi_pnl)`; a liquidated pair closes at the next instant and pays the surviving leg's cost only. Returns
    (daily, trades, contrib) as run_book, with an extra daily column `liquidated`."""
    nd = legs.nd
    days = sorted(days)
    if not days:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    reb = set(days)
    w0 = days[0]
    open_, rows, trades, contrib = [], [], [], []
    pending = {}                                       # id(p) -> surviving leg of a liquidated pair

    class _U:
        series = {}

    u = _U()

    def close(p, m, d, reason, paid=("lo", "hi")):
        c = sum(cost[p.lo] if x == "lo" else cost[p.hi] for x in paid)
        t = trades[m["i"]]
        t.update(exit_day=d, reason=reason, price_pnl=p.price_pnl, funding_pnl=p.funding_pnl,
                 unobserved=p.unobserved, cost1=t["cost1"] + c)
        contrib.append((d, m["asset"], 0.0, c))
        return c

    for d in range(w0, nd - 1):
        c_day = 0.0
        keep = []
        for p, m in open_:
            if id(p) in pending:
                c_day += close(p, m, d, "liquidated", (pending.pop(id(p)),))
                continue
            reason = daily_exit(p, m, d)
            if reason:
                c_day += close(p, m, d, reason)
            else:
                keep.append((p, m))
        open_ = keep
        if d in reb:
            tab = pick(d)
            keep = []
            for p, m in open_:
                if not (legs.fresh[p.lo, d] and legs.fresh[p.hi, d]):
                    keep.append((p, m))
                elif monday_exit(p, m, d):
                    c_day += close(p, m, d, "spread")
                else:
                    keep.append((p, m))
            open_ = keep
            free = k - len(open_)
            if free > 0 and tab is not None and len(tab):
                held = {m["asset"] for _, m in open_}
                cand = tab[(tab.net * 365.0 >= th) & ~tab.asset.isin(held)]
                cand = cand.sort_values(["net", "pair"], ascending=[False, True])
                for row in cand.to_dict("records"):
                    if free == 0:
                        break
                    lo, hi = int(row["lo"]), int(row["hi"])
                    if not guard(lo, hi, d):
                        continue
                    p = v2.Position(len(trades), lo, hi, d, float(row["net"]) * 365.0, pl_e=float(legs.val[lo, d]),
                                    ph_e=float(legs.val[hi, d]))
                    c = cost[lo] + cost[hi]
                    c_day += c
                    m = {k_: v_ for k_, v_ in row.items() if k_ not in ("lo", "hi", "net", "gross")}
                    m.update(i=len(trades), asset=row["asset"])
                    open_.append((p, m))
                    contrib.append((d, row["asset"], 0.0, c))
                    extra = {k_: v_ for k_, v_ in m.items() if k_ not in ("i", "asset", "eligible")}
                    trades.append({"asset": row["asset"], "long": legs.names[lo], "short": legs.names[hi],
                                   "long_venue": legs.venue[lo], "short_venue": legs.venue[hi], "entry_day": d,
                                   "exit_day": None, "score_in": float(row["net"]) * 365.0,
                                   "gross_in": float(row["gross"]) * 365.0, "reason": None, "cost1": c, **extra})
                    free -= 1
        liq = risk.start(d, open_) if risk is not None else {}
        g_day = f_day = 0.0
        n_unobs = 0
        for p, m in open_:
            a, h = legs.series[p.lo], legs.series[p.hi]
            ql, qh = 1.0 / p.pl_e, 1.0 / p.ph_e
            lo_px = ql * (a.val[d + 1] - a.val[d])
            hi_px = -qh * (h.val[d + 1] - h.val[d])
            lo_f = -ql * a.val[d] * a.fund_on(d + 1)
            hi_f = qh * h.val[d] * h.fund_on(d + 1)
            before = p.price_pnl + p.funding_pnl
            if id(p) in liq:
                leg, loss = liq[id(p)]
                fresh1 = a.fresh[d + 1] and h.fresh[d + 1]
                if leg == "lo":
                    px = hi_px if math.isfinite(hi_px) else 0.0
                    f = hi_f if math.isfinite(hi_f) else 0.0
                    survivor = "hi"
                else:
                    px = lo_px if math.isfinite(lo_px) else 0.0
                    f = lo_f if math.isfinite(lo_f) else 0.0
                    survivor = "lo"
                if not fresh1:
                    px = min(px, 0.0)
                    p.unobserved += 1
                    n_unobs += 1
                p.price_pnl += px + loss
                p.funding_pnl += f
                g_day += px + loss + f
                f_day += f
                pending[id(p)] = survivor
            else:
                u.series = {p.coin: {p.lo: a, p.hi: h}}
                one = v2.Book(vset=[], lookback=1, threshold=th, slots=1, open=[p])
                g, f, n_u = one.interval(u, d)
                g_day += g
                f_day += f
                n_unobs += n_u
                if risk is not None:
                    risk.after(d, p, (lo_px if math.isfinite(lo_px) else 0.0) + (lo_f if math.isfinite(lo_f) else 0.0),
                               (hi_px if math.isfinite(hi_px) else 0.0) + (hi_f if math.isfinite(hi_f) else 0.0))
            contrib.append((d, m["asset"], p.price_pnl + p.funding_pnl - before, 0.0))
        if d == nd - 2:
            for p, m in open_:
                c_day += close(p, m, d, "end", (pending.pop(id(p)),) if id(p) in pending else ("lo", "hi"))
            open_ = []
        rows.append({"day": d, "gross": g_day, "funding": f_day, "cost1": c_day,
                     "held": len(open_) if d < nd - 2 else 0, "unobserved": n_unobs, "liquidated": len(liq)})
    return pd.DataFrame(rows), pd.DataFrame(trades), pd.DataFrame(contrib, columns=["day", "asset", "pnl", "cost1"])


def r600_hooks(legs, tables, l, th=R.THRESHOLD, cache=None):
    """R600's (and book A's) pick, Monday exit, daily exit and guard for `replay`."""
    cache = {} if cache is None else cache

    def pick(D):
        return R.best_per_asset(tables[D])

    def monday_exit(p, m, D):
        g = R.held_gross(legs, p.lo, p.hi, D, l)
        return g is None or g * 365.0 < th * R.EXIT_FRACTION

    def daily_exit(p, m, d):
        a, h = legs.series[p.lo], legs.series[p.hi]
        if a.last_fresh < d or h.last_fresh < d:
            return "dead"
        if v2.ratio_move(a, h, p, d) > math.log1p(v2.BLOWOUT):
            return "blowout"
        return None

    def guard(lo, hi, d):
        return R.guard_ok(legs, lo, hi, d, cache)

    return pick, monday_exit, daily_exit, guard


def b_hooks(db, cost, idx, l, th=R.THRESHOLD, rng=None, cache=None):
    """Book B's hooks for `replay`. rng: placebo, the sign of each date's gaps flipped at random (one draw per contract
    and date, shared by entries and the Monday exit)."""
    cache = {} if cache is None else cache
    gcache = {}
    legs = db.legs

    def gaps(D):
        if D not in gcache:
            g = gaps_b(db, cost, idx, D, l)
            if rng is not None and len(g):
                g = g.assign(gap=g.gap.to_numpy() * rng.choice([-1.0, 1.0], size=len(g)))
            gcache[D] = g
        return gcache[D]

    def pick(D):
        return pick_b(gaps(D), cost)

    def monday_exit(p, m, D):
        g = gaps(D)
        x = g[g.pair == m["pair"]]
        if x.empty:
            return True
        return float(x.gap.iloc[0]) * m["sign"] < th * R.EXIT_FRACTION

    def daily_exit(p, m, d):
        if db.tau(int(m["pair"]), d) <= TAU_EXIT:
            return "expiry"
        a, h = legs.series[p.lo], legs.series[p.hi]
        if a.last_fresh < d or h.last_fresh < d:
            return "dead"
        if v2.ratio_move(a, h, p, d) > math.log1p(v2.BLOWOUT):
            return "blowout"
        return None

    def guard(lo, hi, d):
        return R.guard_ok(legs, lo, hi, d, cache)

    return pick, monday_exit, daily_exit, guard


def run_b(db, cost, idx, days, l, k=B_SLOTS, rng=None, cache=None, risk=None):
    pick, mon, dex, guard = b_hooks(db, cost, idx, l, rng=rng, cache=cache)
    return replay(db.legs, cost, days, k, pick, mon, dex, guard, risk=risk)


# ---------------------------------------------------------------- statistics

def stats(daily, contrib, slots, days, tb, kc, seed=SEED):
    """run_a_wfcarry.window_stats with this lane's bootstrap seed."""
    s = R.window_stats(daily, contrib, slots, days, tb, kc)
    d = daily.set_index("day").reindex(days)
    net = (d.gross.fillna(0.0).to_numpy() - kc * d.cost1.fillna(0.0).to_numpy()) / (2.0 * slots)
    s["boot_p"] = R.boot_p(net - tb, seed=seed)
    return s


def book_verdict(decided, lead_excess, any_sealed_position):
    if not any_sealed_position:
        return "NULL"
    return R.verdict(decided, lead_excess)


# ---------------------------------------------------------------- loading

def load_spot_bars():
    import pyarrow.parquet as pq
    t = pq.read_table(R.PANEL / "panel_bars_daily.parquet",
                      columns=["asset", "venue", "symbol", "day", "close", "close_adj", "volume", "kind", "guard"],
                      read_dictionary=["asset", "venue", "symbol", "kind", "guard"],
                      filters=[("kind", "=", "spot")]).to_pandas()
    return t[t.venue.astype(str).isin(SPOT_VENUES)].drop(columns="kind")


def build_all(dated_venues=B_VENUES + B_DIAG):
    """(legs with perps, spot and dated legs, Dated, contracts)."""
    fund, bars = R.load_panel()
    perps = R.build_legs(fund, bars)
    del fund, bars
    spot = spot_legs(load_spot_bars())
    contracts = load_contracts(dated_venues)
    dn, dv, da, ds, dadj, contracts = dated_legs(contracts)
    legs = merge_legs(perps, [spot, (dn, dv, da, ds, dadj)])
    del perps
    n0 = len(legs) - len(dn)
    dated_idx = np.arange(n0, len(legs))
    hedge = hedge_index(legs, contracts, dated_idx)
    return legs, Dated(legs, dated_idx, hedge, contracts), contracts


def load_books():
    return pd.concat([pd.read_parquet(p) for p in sorted(R.BOOKS.glob("*.parquet"))], ignore_index=True)


def all_costs(legs, db, books, stake="10k"):
    """One cost array over every leg (perp, spot, dated) at `stake`, plus sources."""
    pc, pimp, psrc = perp_costs(legs, books, stake)
    sc, ssrc = spot_costs(legs, books, stake)
    cost = np.where(np.isfinite(pc), pc, sc)
    dc = dated_costs(pc, pimp, db.hp, db.venue)
    cost[db.di] = dc
    src = np.where(psrc != "not_perp", psrc, np.where(ssrc != "not_spot", ssrc, "dated"))
    return cost, src


# ---------------------------------------------------------------- main

_SHARED = {}


def _placebo_a(seed):
    s = _SHARED
    daily, _, _ = R.run_book(s["legs"], s["cost"], s["tables"], s["l"], s["k"], rng=np.random.default_rng(seed),
                             guard_cache=s["cache"])
    return _placebo_row(daily, seed, s["k"])


def _placebo_b(seed):
    s = _SHARED
    daily, _, _ = run_b(s["db"], s["cost"], s["idx"], s["days"], s["l"], rng=np.random.default_rng(seed),
                        cache=s["cache"])
    return _placebo_row(daily, seed, B_SLOTS)


def _placebo_row(daily, seed, k):
    s = _SHARED
    d = daily.set_index("day")
    out = {"book": s["book"], "seed": seed}
    for name, days, tb in (("history", s["hist"], s["tb_h"]), ("sealed", s["seal"], s["tb_s"])):
        x = d.reindex(days)
        net = ((x.gross.fillna(0) - R.DECIDE_COST * x.cost1.fillna(0)) / (2.0 * k)).to_numpy()
        out[f"{name}_net2x_bp_day"] = float(net.mean() * 1e4)
        out[f"{name}_excess2x_bp_day"] = float((net - tb).mean() * 1e4)
    return out


def _run_placebo(fn, seeds, workers):
    if workers > 1 and seeds:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(workers) as pool:
            return pool.map(fn, seeds)
    return [fn(s) for s in seeds]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--rerun-after-crash", action="store_true")
    ap.add_argument("--placebo", type=int, default=100)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args(argv)
    t_start = time.time()
    starts, digest, n_inputs = [], None, 0
    if not a.dry:
        digest = prereg.verify(PREREG)
        n_inputs = R.verify_inputs(PREREG)
        marker = OUT / ".read_started"
        if marker.exists():
            if not a.rerun_after_crash:
                raise SystemExit(f"{marker} exists: the sealed window was already read once")
            starts = json.loads(marker.read_text() or "[]")
        OUT.mkdir(parents=True, exist_ok=True)
        starts.append(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        marker.write_text(json.dumps(starts))
    legs, db, contracts = build_all()
    books = load_books()
    cost, src = all_costs(legs, db, books)
    days = R.rebalance_days(legs.nd)
    upairs = {u: pairs_a(legs, u) for u in ("all", "eea")}
    bidx = {"all": db.subset(B_VENUES), "eea": db.subset(B_EEA), "okx": db.subset(B_DIAG)}
    n_f = legs.n_funded
    spot_mask = np.isin(legs.venue, SPOT_VENUES)
    info = {"perp_legs": int(n_f), "spot_legs": int(spot_mask.sum()), "dated_legs": int(len(db)),
            "spot_legs_by_venue": pd.Series(legs.venue[spot_mask]).value_counts().to_dict(),
            "dated_by_venue": pd.Series(db.venue).value_counts().to_dict(),
            "dated_with_hedge_by_venue": pd.Series(db.venue[db.hp >= 0]).value_counts().to_dict(),
            "a_pairs": {u: int(len(v[0])) for u, v in upairs.items()},
            "b_contracts": {u: int(len(v)) for u, v in bidx.items()},
            "cost_source": pd.Series(src).value_counts().to_dict(),
            "spot_cost_source": pd.Series(src[spot_mask]).value_counts().to_dict(),
            "a_pairs_untradeable": {u: float(np.mean(~(np.isfinite(cost[v[0]]) & np.isfinite(cost[v[1]]))))
                                    for u, v in upairs.items()},
            "b_contracts_untradeable": {u: float(np.mean(~np.isfinite(cost[db.di[v]]))) if len(v) else None
                                        for u, v in bidx.items()},
            "mondays": len(days)}
    print(json.dumps(R.clean(info)), f"load {time.time() - t_start:.0f}s", flush=True)
    if a.dry:
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    results, daily_out, trades_out, keep = [], [], [], {}
    tb_cache = {}

    def tb_for(wd):
        key = tuple(wd[:1] + wd[-1:]) + (len(wd),)
        if key not in tb_cache:
            tb_cache[key] = R.tbill_daily(R.TBILL, wd)
        return tb_cache[key]

    def collect(book, uname, l, k, daily, tr, cb):
        if daily.empty:
            return
        hist, seal = R.windows(daily)
        name = R.cell_name(l, k)
        for wname, wd in (("history", hist), ("sealed", seal)):
            tb = tb_for(wd)
            for kc in R.COSTS:
                s = stats(daily, cb, k, wd, tb, kc)
                n_tr = int(((tr.entry_day >= wd[0]) & (tr.entry_day <= wd[-1])).sum()) if len(tr) and wd else 0
                results.append({"book": book, "universe": uname, "cell": name, "L": l, "K": k, "window": wname,
                                "cost_x": kc, "trades": n_tr,
                                "position_days": int((daily.set_index("day").held.reindex(wd).fillna(0) > 0)
                                                            .sum()), **s})
        daily = daily.assign(book=book, universe=uname, cell=name, date=[str(R.date_of(d)) for d in daily.day])
        for kc in R.COSTS:
            daily[f"net{kc}x"] = R.net_series(daily, kc, k)
        daily_out.append(daily)
        if len(tr):
            trades_out.append(tr.assign(book=book, universe=uname, cell=name,
                                        entry_date=[str(R.date_of(d)) for d in tr.entry_day],
                                        exit_date=[str(R.date_of(d)) for d in tr.exit_day]))
        keep[(book, uname, l, k)] = cb
        print(f"{book} {uname} {name} done {time.time() - t_start:.0f}s", flush=True)

    tables_keep = {}
    for uname, (si, pj) in upairs.items():
        for l in A_LOOKBACKS:
            tables = tables_a(legs, cost, si, pj, l, days)
            if uname == "all":
                tables_keep[l] = tables
            for k in A_SLOTS:
                daily, tr, cb = R.run_book(legs, cost, tables, l, k, guard_cache=cache)
                collect("A", uname, l, k, daily, tr, cb)
    for uname, idx in bidx.items():
        for l, k in b_cells():
            daily, tr, cb = run_b(db, cost, idx, days, l, k, cache=cache)
            collect("B", uname, l, k, daily, tr, cb)

    cells_df = pd.DataFrame(results)
    cells_df["passes"] = [R.passes(r, N_CELLS) for r in cells_df.to_dict("records")]
    cells_df.to_csv(OUT / "cells.csv", index=False)
    daily_all = pd.concat(daily_out, ignore_index=True)
    daily_all[["book", "universe", "cell", "day", "date", "gross", "funding", "cost1", "held", "unobserved", "net1x",
               "net2x", "net3x"]].to_csv(OUT / "daily.csv", index=False)
    trades_all = pd.concat(trades_out, ignore_index=True) if trades_out else pd.DataFrame()
    trades_all.to_csv(OUT / "pairs.csv", index=False)

    verdicts, leads = {}, {}
    for book, cl in (("A", a_cells()), ("B", b_cells())):
        sel = cells_df[(cells_df.book == book) & (cells_df.universe == "all") & (cells_df.cost_x == R.DECIDE_COST)]
        hist_means = {(int(r.L), int(r.K)): r.net_bp_day for r in sel[sel.window == "history"].itertuples()}
        hist_means = {c: (v if math.isfinite(v) else -math.inf) for c, v in hist_means.items()}
        sealed = sel[sel.window == "sealed"].set_index("cell")
        if not hist_means or sealed.empty:
            verdicts[book] = {"verdict": "NULL", "note": "no rows"}
            continue
        lead = R.lead_cell(hist_means)
        decided = {c: bool(sealed.loc[c, "passes"]) for c in sealed.index}
        lead_ex = float(sealed.loc[R.cell_name(*lead), "excess_bp_day"])
        any_pos = bool((sealed.position_days > 0).any())
        verdicts[book] = {"verdict": book_verdict(decided, lead_ex, any_pos), "lead_cell": R.cell_name(*lead),
                          "decided_sealed_pass": decided, "lead_sealed_excess_bp_day": lead_ex,
                          "any_sealed_position": any_pos}
        leads[book] = lead

    # by venue (pair of venues) per book, lead cell, decided universe
    byv = []
    for book, lead in leads.items():
        t = trades_all[(trades_all.book == book) & (trades_all.universe == "all")
                       & (trades_all.cell == R.cell_name(*lead))].copy()
        if t.empty:
            continue
        t["venue_pair"] = t.long_venue.astype(str) + " / " + t.short_venue.astype(str)
        t["window"] = np.where(pd.to_datetime(t.entry_date).dt.date >= R.SEAL0, "sealed", "history")
        for kc in R.COSTS:
            t[f"net{kc}x_units"] = t.price_pnl + t.funding_pnl - kc * t.cost1
        t["days"] = t.exit_day - t.entry_day
        g = t.groupby(["window", "venue_pair"]).agg(trades=("asset", "size"), pair_days=("days", "sum"),
                                                    funding_units=("funding_pnl", "sum"),
                                                    price_units=("price_pnl", "sum"),
                                                    net1x_units=("net1x_units", "sum"),
                                                    net2x_units=("net2x_units", "sum"),
                                                    net3x_units=("net3x_units", "sum")).reset_index()
        g["net2x_bp_per_pair_day"] = g.net2x_units / g.pair_days.clip(lower=1) * 1e4
        byv.append(g.assign(book=book, cell=R.cell_name(*lead)))
        top = t.groupby(["window", "asset"]).net2x_units.sum().reset_index().sort_values(
            ["window", "net2x_units"], ascending=[True, False])
        verdicts[book]["top_assets"] = top.groupby("window").head(8).to_dict("records")
        verdicts[book]["bottom_assets"] = top.groupby("window").tail(5).to_dict("records")
        verdicts[book]["exit_reasons"] = t.groupby(["window", "reason"]).size().reset_index(name="n").to_dict(
            "records")
        st = t[t.unobserved >= 30]
        verdicts[book]["stale_holds_30d"] = st[["asset", "long", "short", "entry_date", "exit_date", "reason",
                                                "unobserved", "net2x_units"]].to_dict("records")
    (pd.concat(byv, ignore_index=True) if byv else pd.DataFrame()).to_csv(OUT / "by_venue.csv", index=False)

    # placebos on the lead cells, decided universe
    plac_rows, plac_summary = [], {}
    for book, lead in leads.items():
        l, k = lead
        ld = daily_all[(daily_all.book == book) & (daily_all.universe == "all")
                       & (daily_all.cell == R.cell_name(*lead))]
        hist, seal = R.windows(ld)
        _SHARED.clear()
        _SHARED.update(book=book, legs=legs, db=db, cost=cost, l=l, k=k, cache=cache, hist=hist, seal=seal,
                       tb_h=tb_for(hist), tb_s=tb_for(seal), days=days, idx=bidx["all"],
                       tables=tables_keep.get(l) if book == "A" else None)
        seeds = [SEED * 1000 + i for i in range(a.placebo)]
        rows = _run_placebo(_placebo_a if book == "A" else _placebo_b, seeds, a.workers)
        plac_rows += rows
        p = pd.DataFrame(rows)
        sel = cells_df[(cells_df.book == book) & (cells_df.universe == "all") & (cells_df.cost_x == R.DECIDE_COST)
                       & (cells_df.cell == R.cell_name(*lead))].set_index("window")
        plac_summary[book] = {}
        for w in ("history", "sealed"):
            r = float(sel.loc[w, "net_bp_day"])
            col = p[f"{w}_net2x_bp_day"] if len(p) else pd.Series(dtype=float)
            plac_summary[book][w] = {"real_net2x_bp_day": r, "placebo_mean": float(col.mean()) if len(col) else None,
                                     "placebo_p95": float(col.quantile(0.95)) if len(col) else None,
                                     "share_placebo_at_or_above_real": float((col >= r).mean()) if len(col) else None,
                                     "replicas": int(len(col))}
        print(f"placebo {book} done {time.time() - t_start:.0f}s", flush=True)
    pd.DataFrame(plac_rows).to_csv(OUT / "placebo.csv", index=False)

    from lab import registry
    report = {
        "round": "R601", "lane": "a_cashbasis_v1", "prereg_sha256": digest, "script_sha256": R.sha(Path(__file__)),
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "starts": starts, "inputs_verified": n_inputs,
        "run_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "seconds": round(time.time() - t_start, 1), **info,
        "decided_cost_x": R.DECIDE_COST, "alpha_per_cell": R.ALPHA / N_CELLS, "cells": N_CELLS,
        "verdict_A": verdicts.get("A", {}).get("verdict"), "verdict_B": verdicts.get("B", {}).get("verdict"),
        "books": verdicts, "placebo_lead": plac_summary,
        "deviations": ["binance_cm BNBUSD_ contracts carry the key X:BN in contracts.csv (base parsed as BN with "
                       "quote BUSD); they are matched to the BNBUSDT perp, the same asset (dated_asset).",
                       "the exit 'at the close of the last day with tau <= 2' is taken as the first daily instant "
                       "with tau <= 2 days (the position is closed at that 00:00 UTC close, before expiry)."],
        "program_trials_at_run": registry.program_trials(ROOT / "registry" / "rounds.csv"),
    }
    (OUT / "report.json").write_text(json.dumps(R.clean(report), indent=2) + "\n")
    print(f"verdict A {report['verdict_A']} B {report['verdict_B']}; {time.time() - t_start:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
