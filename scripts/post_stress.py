"""Limits to arbitrage after dated stress days (POSTSTRESS, R861; experiments/ps_poststress_v1/PREREG.md).

The PREREG fixes the stress-day rule, the outcomes and the gate-0 criterion; `run` checks its hash first.
Inputs (read-only pool; every parquet is read with a pyarrow filter 2021-01-01 <= t < 2026-10-01, 2020 never read):
  data/klines_1h (BTCUSDT, ETHUSDT), data/allvenue_funding (panel_funding_hourly, panel_bars_daily, per-venue bars and
  funding), data/tardis_free/liquidations (first-of-month days), data/vaults_20261222 (cut 2026-11-10),
  docs/reviews/vault_hazard_20261222/events.csv.
Outputs: data/post_stress_20261222/*.csv and summary.json.

usage: python scripts/post_stress.py run      (about 5 minutes, one thread)
       python scripts/post_stress.py power    (forward power from summary.json, lab.power)
"""
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg, xfund, xfund_v3  # noqa: E402
from lab.liquidation import iso_liq_move  # noqa: E402

PREREG = ROOT / "experiments" / "ps_poststress_v1" / "PREREG.md"
POOL = ROOT / "data" / "allvenue_funding"
OUT = ROOT / "data" / "post_stress_20261222"
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)
LO_MS, CUT_MS, VAULT_CUT = ms("2021-01-01"), ms("2026-10-01"), pd.Timestamp("2026-11-10")
DAY, H = xfund.DAY, xfund.H
TH, GAP, PRE, POST = 0.10, 30, 10, 60
COST = 7e-4                                   # R275: 7 bp per leg per side at 1x
K, L, ENTRY = 20, 14, 0.05
SEED, NBOOT = 20261222, 2000
BAR, TBILL = 1.52, 1.13                       # bp/day: stake bar and 3-month T-bill (UNIT_RULES section 4)
BOOK_VENUES = ["binance", "gate", "hyperliquid", "mexc"]
PERP_VENUES = ["binance", "okx", "okx_xperp", "bitget", "gate", "mexc", "kucoin", "dydx", "kraken", "lighter",
               "hyperliquid", "deribit", "bitfinex"]
NAMED = {"2021-05-19": "May 2021 crash", "2022-05-09": "LUNA/UST", "2022-11-08": "FTX", "2024-08-05": "yen carry unwind",
         "2025-03-26": "Hyperliquid JELLY", "2025-10-10": "10 Oct 2025 cascade"}


# ---------------------------------------------------------------- pure functions (tests/test_post_stress.py)
def dd24(t_ms, logret):
    """Per UTC day, the minimum of the 24-bar rolling sum of hourly log returns over the bars opening in that day."""
    s = pd.Series(np.asarray(logret, float), index=pd.to_datetime(np.asarray(t_ms), unit="ms"))
    r24 = s.rolling(24, min_periods=24).sum()
    return r24.groupby(r24.index.floor("D")).min().dropna()


def stress_days(dd, th=TH):
    """Days whose 24 h fall is th or more: dd <= ln(1 - th)."""
    return list(dd.index[dd <= math.log(1.0 - th)])


def decluster(days, gap=GAP):
    """Event starts: stress days with no stress day in the `gap` calendar days before them."""
    out, last = [], None
    for d in sorted(days):
        if last is None or (d - last).days > gap:
            out.append(d)
        last = d
    return out


def align(series, events, lo=-PRE, hi=POST):
    """Event-time matrix: rows = events, columns k = lo..hi, value = series at event + k days (NaN if absent)."""
    ks = np.arange(lo, hi + 1)
    m = np.full((len(events), len(ks)), np.nan)
    for i, e in enumerate(events):
        idx = pd.DatetimeIndex([e + pd.Timedelta(days=int(k)) for k in ks])
        m[i] = series.reindex(idx).to_numpy(float)
    return pd.DataFrame(m, index=pd.DatetimeIndex(events), columns=ks)


def excess(mat, lo=-PRE):
    """Each event's values minus that event's own pre-window mean (k in [lo, -1])."""
    pre = mat.loc[:, lo:-1].mean(axis=1, skipna=True)
    return mat.sub(pre, axis=0)


def fit_half_life(k, y):
    """Least-squares fit of y = a exp(-lam (k - k[0])) + b; returns (a, lam, b, half-life in days, NaN if lam <= 0)."""
    k, y = np.asarray(k, float), np.asarray(y, float)
    ok = np.isfinite(y)
    if ok.sum() < 5:
        return math.nan, math.nan, math.nan, math.nan
    k, y = k[ok] - k[ok][0], y[ok]
    best = None
    for lam in np.exp(np.linspace(np.log(1e-3), np.log(3.0), 400)):     # profile least squares over lam
        x = np.exp(-lam * k)
        A = np.column_stack([x, np.ones_like(x)])
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        sse = float(((A @ coef - y) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, lam, coef)
    _, lam, (a, b) = best
    lo, hi = lam / 1.05, lam * 1.05                                     # golden refinement around the grid best
    f = lambda la: float(((np.column_stack([np.exp(-la * k), np.ones_like(k)]) @ np.linalg.lstsq(
        np.column_stack([np.exp(-la * k), np.ones_like(k)]), y, rcond=None)[0] - y) ** 2).sum())
    for _ in range(80):
        m1, m2 = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
        lo, hi = (lo, m2) if f(m1) < f(m2) else (m1, hi)
    lam = (lo + hi) / 2
    a, b = np.linalg.lstsq(np.column_stack([np.exp(-lam * k), np.ones_like(k)]), y, rcond=None)[0]
    if lam <= 1.0001e-3 or lam >= 2.99 or not math.isfinite(lam):
        return float(a), float(lam), float(b), math.nan
    return float(a), float(lam), float(b), math.log(2) / lam


def cluster_boot(values, stat, n=NBOOT, seed=SEED):
    """Bootstrap over clusters (rows of `values`, one per event, or a list of per-event arrays): `stat` of each
    resample of whole clusters with replacement. Same seed, same draws."""
    rng = np.random.default_rng(seed)
    m = len(values)
    out = np.empty(n)
    for i in range(n):
        idx = rng.integers(0, m, m)
        out[i] = stat([values[j] for j in idx])
    return out


def ar_term(close, high, low):
    """Abdi-Ranaldo (2017) per-observation term (c_t - eta_t)(c_t - eta_{t+1}), logs; the last row is NaN."""
    c, eta = np.log(close), (np.log(high) + np.log(low)) / 2.0
    return (c - eta) * (c - np.roll(eta, -1)) if len(c) else c


def ar_spread(terms):
    """Spread estimate from the mean of the terms: sqrt(max(0, 4 x mean))."""
    x = np.nanmean(terms) if np.isfinite(terms).any() else math.nan
    return math.sqrt(max(0.0, 4.0 * x)) if math.isfinite(x) else math.nan


def eff_spread(buy_qty, sell_qty, buy_notional, sell_notional):
    """Trade-based effective spread of one day, bp: the median over 100 ms bars holding both buys and sells of
    (buy VWAP - sell VWAP) / their midpoint. NaN when no bar has both sides."""
    bq, sq, bn, sn = (np.asarray(x, float) for x in (buy_qty, sell_qty, buy_notional, sell_notional))
    ok = (bq > 0) & (sq > 0)
    if not ok.any():
        return math.nan
    bv, sv = bn[ok] / bq[ok], sn[ok] / sq[ok]
    return float(np.median((bv - sv) / ((bv + sv) / 2.0)) * 1e4)


def on_days(stress, days, n):
    """ON(D) = 1 when some stress day s has s + 1 <= D <= s + n."""
    days = pd.DatetimeIndex(days)
    on = np.zeros(len(days), bool)
    for s in stress:
        on |= (days >= s + pd.Timedelta(days=1)) & (days <= s + pd.Timedelta(days=n))
    return on


def apart_daily(trades, days, slots=K, reasons=("blowout", "identity")):
    """Booked P&L (price + funding) of the trades that exit on `reasons`, spread evenly over their held intervals
    (engine days entry..exit-1), per unit of two-leg capital, as an array over engine days `days`. lab.xfund_v2 reports
    such exits apart "so a result cannot rest on them"; net minus this is the ex-blowout book."""
    out = np.zeros(int(max(days)) + 2)
    for t in trades:
        if t.get("reason") in reasons and t.get("exit_day") is not None and t["exit_day"] > t["entry_day"]:
            n = t["exit_day"] - t["entry_day"]
            out[t["entry_day"]: t["exit_day"]] += (t["price_pnl"] + t["funding_pnl"]) / n
    return out[np.asarray(days, int)] / (2.0 * slots)


def book_net(gross, legs, mult, k, slots=K, cost=COST):
    """Daily net per unit of two-leg capital: (gross - k x cost x mult x legs) / (2 slots)."""
    return (np.asarray(gross) - k * cost * np.asarray(mult) * np.asarray(legs)) / (2.0 * slots)


# ---------------------------------------------------------------- data
def read_pq(path, cols, tcol="t", lo=LO_MS):
    return pq.read_table(path, columns=cols, filters=[(tcol, ">=", lo), (tcol, "<", CUT_MS)]).to_pandas()


def market():
    px = {s: read_pq(ROOT / "data" / "klines_1h" / f"{s}.parquet", ["t", "close"]).set_index("t").close
          for s in ("BTCUSDT", "ETHUSDT")}
    df = pd.DataFrame(px).sort_index()
    ew = np.log(df).diff().mean(axis=1)
    d = dd24(df.index.to_numpy(), ew.to_numpy())
    return d[d.index >= pd.Timestamp("2021-01-02")]


def funding_daily():
    """(asset, venue, day) -> daily funding in bp/day, perp venues, guard ref/pass, >= 20 hours present."""
    f = ds.dataset(POOL / "panel_funding_hourly.parquet")
    flt = (pc.field("hour") >= LO_MS) & (pc.field("hour") < CUT_MS) & pc.field("venue").isin(PERP_VENUES) & \
        pc.field("guard").isin(["ref", "pass"])
    parts = []
    for b in f.to_batches(columns=["asset", "venue", "hour", "rate_per_hour"], filter=flt, batch_size=4_000_000):
        x = b.to_pandas()
        x["day"] = x.hour // DAY
        parts.append(x.groupby(["asset", "venue", "day"]).rate_per_hour.agg(["sum", "count"]))
    g = pd.concat(parts).groupby(level=[0, 1, 2]).sum()
    g = g[g["count"] >= 20]
    g["f"] = g["sum"] * 24.0 / g["count"] * 1e4
    return g["f"].reset_index()


def gap_panel(fd):
    """Per day: mean |gap|, dispersion (mean over assets of the sd across venues), share of pairs above 2/4/6
    bp/day, pair count."""
    fd = fd.assign(asset=fd.asset.astype("category").cat.codes.astype(np.int32),
                   venue=fd.venue.astype("category").cat.codes.astype(np.int8))
    a = fd.merge(fd, on=["asset", "day"], suffixes=("_i", "_j"))
    a = a[a.venue_i < a.venue_j]
    a["g"] = (a.f_i - a.f_j).abs()
    out = a.groupby("day").agg(mean_gap=("g", "mean"), n_pairs=("g", "size"),
                               share_1x=("g", lambda s: (s > 2.0).mean()), share_2x=("g", lambda s: (s > 4.0).mean()),
                               share_3x=("g", lambda s: (s > 6.0).mean()))
    sd = fd.groupby(["asset", "day"]).f.agg(["std", "count"])
    out["dispersion"] = sd[sd["count"] >= 2]["std"].groupby(level=1).mean()
    out.index = pd.to_datetime(out.index * DAY, unit="ms")
    return out


def bars_panel():
    return pq.read_table(POOL / "panel_bars_daily.parquet",
                         columns=["asset", "venue", "day", "high", "low", "close", "kind", "guard"],
                         filters=[("day", ">=", LO_MS), ("day", "<", CUT_MS)]).to_pandas()


def basis_panel(bars):
    bars = bars[bars.guard.isin(["ref", "pass"])]
    out = {}
    for perp, spot in (("binance", "binance_spot"), ("okx", "okx_spot")):
        p = bars[(bars.venue == perp) & (bars.kind == "perp")][["asset", "day", "close"]]
        s = bars[(bars.venue == spot) & (bars.kind == "spot")][["asset", "day", "close"]]
        m = p.merge(s, on=["asset", "day"], suffixes=("_p", "_s"))
        m = m[(m.close_p > 0) & (m.close_s > 0)]
        m["b"] = np.log(m.close_p / m.close_s) * 1e4
        m = m[m.b.abs() < 3000]
        out[f"{perp}_abs"] = m.groupby("day").b.apply(lambda s: s.abs().mean())
        out[f"{perp}_mean"] = m.groupby("day").b.mean()
        out[f"{perp}_n"] = m.groupby("day").b.size()
    df = pd.DataFrame(out)
    df.index = pd.to_datetime(df.index, unit="ms")
    return df


def spread_mult(bars, normal):
    """Abdi-Ranaldo spread per book venue and day, and m(D) = max(1, median over venues of S(D) / normal median)."""
    b = bars[bars.venue.isin(BOOK_VENUES) & (bars.kind == "perp") & bars.guard.isin(["ref", "pass"])]
    b = b[(b.high > 0) & (b.low > 0) & (b.close > 0) & (b.high >= b.low)].sort_values(["venue", "asset", "day"])
    parts = []
    for (_, _), g in b.groupby(["venue", "asset"], sort=False):
        t = ar_term(g.close.to_numpy(), g.high.to_numpy(), g.low.to_numpy())
        nxt = np.roll(g.day.to_numpy(), -1)
        t = np.where(nxt - g.day.to_numpy() == DAY, t, np.nan)       # needs the next calendar day's bar
        parts.append(pd.DataFrame({"venue": g.venue.to_numpy(), "day": g.day.to_numpy(), "term": t}))
    t = pd.concat(parts)
    s = t.groupby(["venue", "day"]).term.apply(lambda x: ar_spread(x.to_numpy())).unstack(0)
    s.index = pd.to_datetime(s.index, unit="ms")
    base = s[s.index.isin(normal)].median()
    ratio = (s / base).median(axis=1, skipna=True)
    s["m"] = np.maximum(1.0, ratio.fillna(1.0))
    return s


def book_universe():
    tabs = []
    for v in BOOK_VENUES:
        c = pd.read_csv(POOL / v / "contracts.csv")
        if "dex" in c.columns:
            c = c[c.dex.isna()]
        tabs.append(c[["symbol", "asset"]].drop_duplicates("asset").set_index("asset").symbol.rename(v))
    tab = pd.concat(tabs, axis=1)
    tab = tab[tab.notna().sum(axis=1) >= 2]
    t0, last = ms("2021-01-01"), ms("2026-09-30")
    nd = (last - t0) // DAY + 1
    keys, series = [], []
    for asset, r in tab.iterrows():
        row = []
        for v in BOOK_VENUES:
            sym = r[v]
            daily = None
            if isinstance(sym, str):
                bp, fp = POOL / v / "bars" / f"{sym}.parquet", POOL / v / "funding" / f"{sym}.parquet"
                if bp.exists() and fp.exists():
                    b, f = read_pq(bp, ["t", "close", "volume"]), read_pq(fp, ["t", "rate"])
                    if len(b) and len(f):
                        f64 = lambda s: s.to_numpy(np.float64)
                        close, fresh = xfund_v3.v2.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * H, t0, nd)
                        fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), t0, nd)
                        daily = xfund_v3.v2.Daily.build(close, fresh, fs, n)
            row.append(daily)
        if sum(x is not None for x in row) >= 2:
            keys.append(asset)
            series.append(row)
    return xfund.Universe(keys, BOOK_VENUES, series, t0, nd, 30, 0.9, 20)


class GatedBook(xfund_v3.Book):
    """R275's book whose entries are allowed only on ON days; every pair exits on the first OFF day."""
    on: np.ndarray = None

    def exits(self, u, d, forced_fn=None):
        if self.on is None:
            return super().exits(u, d, forced_fn)
        off = not self.on[d]
        f = lambda p, dd: off or (u.series[p.coin][p.lo].last_fresh < dd or u.series[p.coin][p.hi].last_fresh < dd)
        return super().exits(u, d, f)

    def entries(self, u, d):
        if self.on is not None and not self.on[d]:
            return []
        return super().entries(u, d)


def run_book(u, vset, on=None):
    b = GatedBook(vset, L, ENTRY, K)
    b.on = on
    w0 = xfund_v3.window_start(u, vset, L)
    rows, trades = xfund_v3.replay(u, b, w0)
    rows["date"] = pd.to_datetime(u.t0 + rows.day * DAY, unit="ms")
    return rows, trades


def liquidations_fom():
    out = []
    for ex in ("binance-futures", "bybit"):
        for p in sorted((ROOT / "data" / "tardis_free" / "liquidations" / ex).glob("*.csv.gz")):
            day = pd.Timestamp(p.name[:10])
            if not (pd.Timestamp("2021-01-01") <= day < pd.Timestamp("2026-10-01")):
                continue
            x = pd.read_csv(gzip.open(p), usecols=["symbol", "price", "amount"])
            lin = x.symbol.str.endswith("USDT")
            usd = float((x.price[lin] * x.amount[lin]).sum()) + (float(x.amount[~lin].sum()) if ex == "bybit" else 0.0)
            out.append({"date": day, "exchange": ex, "notional_usd": usd, "prints": len(x)})
    return pd.DataFrame(out)


TARDIS_SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"]


def eff_spread_fom():
    """Binance USD-M effective spread (eff_spread) on every Tardis first-of-month day, five majors."""
    rows = []
    for sym in TARDIS_SYMS:
        for p in sorted((ROOT / "data" / "tardis_free" / "bars100ms" / "binance-futures" / sym).glob("*.parquet")):
            day = pd.Timestamp(p.stem)
            if not (pd.Timestamp("2021-01-01") <= day < pd.Timestamp("2026-10-01")):
                continue
            x = pq.read_table(p, columns=["buy_qty", "sell_qty", "buy_notional", "sell_notional"]).to_pandas()
            rows.append({"date": day, "symbol": sym, "eff_bp": eff_spread(x.buy_qty, x.sell_qty, x.buy_notional,
                                                                         x.sell_notional)})
    return pd.DataFrame(rows)


def vaults():
    llp = pd.read_csv(ROOT / "data" / "vaults_20261222" / "llp_daily_returns.csv")
    llp["date"] = pd.to_datetime(llp.ts_ms, unit="ms").dt.floor("D")
    llp = llp[llp.date <= VAULT_CUT].groupby("date").daily_return.sum() * 1e4
    h = pd.read_csv(ROOT / "data" / "vaults_20261222" / "hlp_alltime.csv")
    h["date"] = pd.to_datetime(h.ts_ms, unit="ms")
    h = h[h.date <= VAULT_CUT].reset_index(drop=True)
    st = pd.DataFrame({"start": h.date.shift(1), "end": h.date,
                       "ret": (h.pnl.diff()) / h.account_value.shift(1)}).iloc[1:]
    st = st[h.account_value.shift(1).iloc[1:] > 1e6]
    st["days"] = (st.end - st.start).dt.total_seconds() / 86400.0
    st["bp_day"] = st.ret / st.days * 1e4
    return llp, st


# ---------------------------------------------------------------- run
CACHE = ROOT / ".ps_cache"                  # temporary, untracked, deleted after the run (UNIT_RULES section 1)


def cached(name, fn):
    CACHE.mkdir(exist_ok=True)
    p = CACHE / f"{name}.pkl"
    if p.exists():
        return pd.read_pickle(p)
    x = fn()
    x.to_pickle(p)
    return x


def summarize_profile(name, series, events, out_rows, summary):
    m = excess(align(series, events))
    m = m[m.loc[:, -PRE:-1].notna().any(axis=1) & m.loc[:, 1:5].notna().any(axis=1)]
    vals = [r for r in m.to_numpy()]
    prof = np.nanmean(m.to_numpy(), axis=0)
    bp = np.array([np.nanmean(np.array(v), axis=0) for v in
                   [[vals[j] for j in idx] for idx in np.random.default_rng(SEED).integers(0, len(vals), (NBOOT, len(vals)))]])
    lo, hi = np.nanpercentile(bp, 5, axis=0), np.nanpercentile(bp, 95, axis=0)
    for i, k in enumerate(m.columns):
        out_rows.append({"metric": name, "k": int(k), "excess": prof[i], "lo90": lo[i], "hi90": hi[i],
                         "n_events": int(np.isfinite(m.iloc[:, i]).sum())})
    widen = lambda v: float(np.nanmean([np.nanmean(r[PRE + 1:PRE + 6]) for r in v]))
    wb = cluster_boot(vals, widen)
    ks = np.arange(0, 6)
    k0 = int(ks[np.nanargmax(prof[PRE:PRE + 6])])
    hl = lambda p: fit_half_life(np.arange(k0, POST + 1), p[PRE + k0:])[3]
    hb = np.array([hl(r) for r in bp[:400]])
    a, lam, b, h = fit_half_life(np.arange(k0, POST + 1), prof[PRE + k0:])
    summary[name] = {"events": len(vals), "widening_k1_5": widen(vals), "widening_lo90": float(np.nanpercentile(wb, 5)),
                     "widening_hi90": float(np.nanpercentile(wb, 95)),
                     "widening_p_le0": float((wb <= 0).mean()), "peak_k": k0, "fit_a": a, "fit_b": b,
                     "half_life_days": h, "half_life_lo90": float(np.nanpercentile(hb, 5)) if np.isfinite(hb).any() else None,
                     "half_life_hi90": float(np.nanpercentile(hb, 95)) if np.isfinite(hb).any() else None,
                     "half_life_finite_share": float(np.isfinite(hb).mean())}
    return m


def run():
    sha = prereg.verify(PREREG)
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"prereg_sha256": sha, "cut": "2026-10-01", "vault_cut": "2026-11-10"}
    dd = market()
    stress = stress_days(dd)
    ev = decluster(stress)
    lists = {f"th{int(t * 100)}": decluster(stress_days(dd, t)) for t in (0.08, 0.10, 0.12, 0.15)}
    sd = pd.DataFrame({"date": dd.index, "dd24": dd.to_numpy()})
    sd["stress"] = sd.date.isin(stress)
    sd["event"] = sd.date.isin(ev)
    sd[sd.dd24 <= math.log1p(-0.08)].to_csv(OUT / "stress_days.csv", index=False)
    days = pd.date_range("2021-01-01", "2026-09-30", freq="D")
    near = np.zeros(len(days), bool)
    for s in stress:
        near |= (days >= s - pd.Timedelta(days=PRE)) & (days <= s + pd.Timedelta(days=POST))
    normal = days[~near]
    summary["stress"] = {"rule": "dd24 <= ln(0.90), 30-day declustering", "stress_days": len(stress),
                         "events": [str(e.date()) for e in ev], "normal_days": int(len(normal)),
                         "lists": {k: [str(e.date()) for e in v] for k, v in lists.items()},
                         "named": NAMED,
                         "named_dd24": {d: float(dd.get(pd.Timestamp(d), np.nan)) for d in NAMED}}
    after = {}
    for n in (14, 30, 60):
        hit = [any(e < s <= e + pd.Timedelta(days=n) for s in stress) for e in ev]
        late = [any(e + pd.Timedelta(days=3) < s <= e + pd.Timedelta(days=n) for s in stress) for e in ev]
        after[str(n)] = {"share": float(np.mean(hit)), "events_with_aftershock": int(np.sum(hit)),
                         "share_beyond_day3": float(np.mean(late))}
    summary["aftershock"] = after
    vh = pd.read_csv(ROOT / "docs" / "reviews" / "vault_hazard_20261222" / "events.csv")
    summary["venue_failures"] = vh[vh.group == "bad debt / liquidation cascade"][["date", "slug", "loss_usd"]].to_dict(
        "records")
    print("events", summary["stress"]["events"], flush=True)

    liq = cached("liq", liquidations_fom)
    liq.to_csv(OUT / "liquidations_fom.csv", index=False)
    tot = liq.groupby("date").notional_usd.sum()
    summary["liquidations_fom"] = {"days": int(len(tot)), "median_usd": float(tot.median()),
                                   "p90_usd": float(tot.quantile(0.9)), "max_usd": float(tot.max()),
                                   "max_date": str(tot.idxmax().date())}

    prof_rows = []
    gp = cached("gaps", lambda: gap_panel(funding_daily()))
    gp.to_csv(OUT / "daily_gaps.csv")
    print("gaps done", flush=True)
    for c in ("mean_gap", "dispersion", "share_1x", "share_2x", "share_3x"):
        summarize_profile(f"gap_{c}", gp[c], ev, prof_rows, summary)
    summary["gap_normal_means"] = {c: float(gp.loc[gp.index.isin(normal), c].mean()) for c in
                                   ("mean_gap", "dispersion", "share_1x", "share_2x", "share_3x")}
    bars = cached("bars", bars_panel)
    bs = basis_panel(bars)
    bs.to_csv(OUT / "daily_basis.csv")
    for c in ("binance_abs", "binance_mean", "okx_abs", "okx_mean"):
        summarize_profile(f"basis_{c}", bs[c], ev, prof_rows, summary)
    sm = spread_mult(bars, normal).rename(columns={"m": "m_ar"})
    sm.to_csv(OUT / "spread_mult_ar.csv")
    summary["ar_spread_degenerate"] = {
        "inf_days": int(np.isinf(sm.m_ar).sum()), "days": int(len(sm)),
        "normal_median_by_venue": {v: float(sm.loc[sm.index.isin(normal), v].median()) for v in BOOK_VENUES},
        "note": "PREREG m(D) is undefined where a venue's normal-day median S is 0; replaced post hoc by the "
                "Tardis effective-spread ratio below (deviation, docs/reviews/post_stress_20261222.md)"}
    es = eff_spread_fom()
    es.to_csv(OUT / "eff_spread_fom.csv", index=False)
    post30 = on_days(stress, es.date, 30)
    es["post30"] = post30
    es["normal"] = es.date.isin(normal)
    base = es[es.normal].groupby("symbol").eff_bp.median()
    es["ratio"] = es.eff_bp / es.symbol.map(base)
    day_ratio = es.groupby("date").agg(ratio=("ratio", "median"), post30=("post30", "first"), normal=("normal", "first"))
    r_post = float(day_ratio[day_ratio.post30].ratio.mean())
    rb = cluster_boot([np.array([x]) for x in day_ratio[day_ratio.post30].ratio.to_numpy()],
                      lambda v: float(np.mean(np.concatenate(v))))
    summary["eff_spread"] = {"symbols": TARDIS_SYMS, "fom_days": int(day_ratio.shape[0]),
                             "post30_days": int(day_ratio.post30.sum()), "normal_days": int(day_ratio.normal.sum()),
                             "ratio_post30_mean": r_post, "ratio_post30_lo90": float(np.percentile(rb, 5)),
                             "ratio_post30_hi90": float(np.percentile(rb, 95)),
                             "normal_median_bp": {k: float(v) for k, v in base.items()},
                             "post30_dates": [str(d.date()) for d in day_ratio.index[day_ratio.post30]]}
    print("basis/spread done", r_post, flush=True)

    llp, hlp = vaults()
    summarize_profile("vault_llp_bp", llp, [e for e in ev if e >= pd.Timestamp("2025-01-28")], prof_rows, summary)
    post = np.zeros(len(hlp), bool)
    for e in ev:
        post |= ((hlp.end > e) & (hlp.start <= e + pd.Timedelta(days=30))).to_numpy()
    summary["vault_hlp_steps"] = {"post30_mean_bp_day": float(hlp.bp_day[post].mean()), "post30_steps": int(post.sum()),
                                  "other_mean_bp_day": float(hlp.bp_day[~post].mean()), "other_steps": int((~post).sum())}
    hlp.to_csv(OUT / "hlp_steps.csv", index=False)

    u = book_universe()
    print("universe", len(u.keys), flush=True)
    mtrade = np.where(on_days(stress, days, 30), max(1.0, r_post), 1.0)      # trade at 00:00 of D, D in s+1..s+30
    books, trades_all = [], {}
    for bname, vset in (("four", [0, 1, 2, 3]), ("gate_hl", [1, 2])):
        variants = [("always", None)] + [(f"open{n}", on_days(stress, days, n)) for n in (14, 30, 60)]
        for vname, on in variants:
            rows, trades = run_book(u, vset, on)
            mm = mtrade[rows.day.to_numpy()]
            apart = apart_daily(trades, rows.day.to_numpy()) * 1e4
            for kk in (1, 2, 3):
                rows[f"net_{kk}x"] = book_net(rows.gross, rows.legs, 1.0, kk) * 1e4
                rows[f"net_m{kk}x"] = book_net(rows.gross, rows.legs, mm, kk) * 1e4
                rows[f"net_m{kk}x_ex"] = rows[f"net_m{kk}x"] - apart
            rows["book"], rows["variant"] = bname, vname
            books.append(rows)
            trades_all[(bname, vname)] = trades
            print("book", bname, vname, len(rows), len(trades), flush=True)
    bk = pd.concat(books)
    bk.to_csv(OUT / "book_daily.csv", index=False)
    summary["books"] = book_stats(bk, stress, ev, normal, summary)
    for (bn, vn), tr in trades_all.items():
        if vn in ("always", "open30"):
            pd.DataFrame(tr).to_csv(OUT / f"trades_{bn}_{vn}.csv", index=False)
    summary["apart_trades"] = {f"{bn}_{vn}": [{k: t[k] for k in ("coin", "long", "short", "entry_day", "exit_day",
                                                                 "reason", "price_pnl", "funding_pnl")}
                                              for t in tr if t.get("reason") in ("blowout", "identity")
                                              and abs(t["price_pnl"] + t["funding_pnl"]) > 0.5]
                               for (bn, vn), tr in trades_all.items()}
    trd = pd.DataFrame(trades_all[("four", "open30")])
    trd = liq_check(trd, bars, u)
    trd.to_csv(OUT / "trades_open30.csv", index=False)
    summary["liquidation_open30"] = {f"L{lv}": int(trd[f"liq_L{lv}"].sum()) for lv in (2, 3, 5)}
    summary["liquidation_open30"]["trades"] = int(len(trd))
    summary["liquidation_open30"]["worst_long_leg"] = float(trd.worst_long.min())
    summary["liquidation_open30"]["worst_short_leg"] = float(trd.worst_short.max())
    summary["liquidation_open30"]["checked"] = int(trd.worst_long.notna().sum())
    summary["liquidation_open30"]["worst_leg_move_q50_q90_q99"] = [float(x) for x in np.nanquantile(
        np.fmax(-trd.worst_long.to_numpy(), trd.worst_short.to_numpy()), [0.5, 0.9, 0.99])]
    al = pd.DataFrame(trades_all[("four", "always")])
    summary["liquidation_open30"]["always_trades"] = int(len(al))
    pd.DataFrame(prof_rows).to_csv(OUT / "event_profiles.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(json.dumps(summary["books"], indent=1, default=str)[:4000])


def book_stats(bk, stress, ev, normal, summary):
    res = {}
    for bname in ("four", "gate_hl"):
        a = bk[(bk.book == bname) & (bk.variant == "always")].set_index("date")
        for c in ("net_1x", "net_2x", "net_3x", "net_m1x", "net_m2x", "net_m3x", "net_m1x_ex", "net_m2x_ex",
                  "net_m3x_ex"):
            m = align(a[c], ev)
            post = m.loc[:, 1:30]
            nm = float(a.loc[a.index.isin(normal), c].mean())
            vals = [r[np.isfinite(r)] for r in post.to_numpy() if np.isfinite(r).any()]
            prem = lambda v: float(np.mean(np.concatenate(v))) - nm
            pb = cluster_boot(vals, prem)
            res[f"{bname}_always_{c}"] = {"normal_mean": nm, "post1_30_mean": prem(vals) + nm, "premium": prem(vals),
                                          "premium_lo90": float(np.percentile(pb, 5)),
                                          "premium_hi90": float(np.percentile(pb, 95)), "events": len(vals),
                                          "all_days_mean": float(a[c].mean()), "days": int(a[c].notna().sum())}
            summarize_profile(f"book_{bname}_{c}", a[c], ev, [], summary)
        for n in (14, 30, 60):
            o = bk[(bk.book == bname) & (bk.variant == f"open{n}")].set_index("date")
            onm = on_days(stress, o.index, n)
            # cluster: each ON day is assigned to the latest event start at or before it
            evi = np.searchsorted(np.array(ev, dtype="datetime64[ns]"), o.index.to_numpy(), side="right") - 1
            for c in ("net_2x", "net_m2x", "net_m1x", "net_m3x", "net_1x", "net_3x", "net_m1x_ex", "net_m2x_ex",
                      "net_m3x_ex"):
                x = o[c].to_numpy()
                # an ON window's last interval and the exit day's costs belong to the window: count days ON or the
                # first OFF day (the forced exit)
                exitday = np.r_[False, onm[:-1] & ~onm[1:]]
                use = onm | exitday
                cl = [x[use & (evi == j)] for j in range(len(ev)) if (use & (evi == j)).any()]
                nm = res[f"{bname}_always_{c}"]["normal_mean"]
                st = lambda v: float(np.mean(np.concatenate(v)))
                pb = cluster_boot(cl, lambda v: st(v) - nm)
                loo = [st([cl[i] for i in range(len(cl)) if i != j]) for j in range(len(cl))]
                ev_means = [float(np.mean(v)) for v in cl]
                res[f"{bname}_open{n}_{c}"] = {
                    "on_days": int(use.sum()), "events": len(cl), "on_mean": st(cl), "excess_vs_normal": st(cl) - nm,
                    "p_excess_le0": float((pb <= 0).mean()), "excess_lo90": float(np.percentile(pb, 5)),
                    "loo_min": float(min(loo)), "calendar_mean": float(np.nanmean(x)),
                    "event_means": ev_means}
        prim = res.get("four_open30_net_m2x")
        if bname == "four" and prim:
            prim["PASS0"] = bool(prim["on_mean"] >= BAR and prim["p_excess_le0"] <= 0.05 / 3 and prim["loo_min"] > 0)
    return res


def liq_check(trd, bars, u):
    b = bars[(bars.kind == "perp") & bars.guard.isin(["ref", "pass"])].copy()
    b["date"] = pd.to_datetime(b.day, unit="ms")
    idx = b.set_index(["venue", "asset", "date"]).sort_index()
    wl, ws = [], []
    for r in trd.itertuples():
        e = pd.to_datetime(u.t0 + r.entry_day * DAY, unit="ms")
        x = pd.to_datetime(u.t0 + (r.exit_day if r.exit_day is not None else u.nd - 1) * DAY, unit="ms")
        try:
            lg = idx.loc[(r.long, r.coin)]
            sh = idx.loc[(r.short, r.coin)]
        except KeyError:
            wl.append(np.nan)
            ws.append(np.nan)
            continue
        lg, sh = lg[(lg.index >= e - pd.Timedelta(days=1)) & (lg.index < x)], sh[(sh.index >= e - pd.Timedelta(days=1)) & (sh.index < x)]
        if len(lg) < 1 or len(sh) < 1:
            wl.append(np.nan)
            ws.append(np.nan)
            continue
        pl, ph = lg.close.iloc[0], sh.close.iloc[0]
        wl.append(float(lg.low.iloc[1:].min() / pl - 1) if len(lg) > 1 else 0.0)
        ws.append(float(sh.high.iloc[1:].max() / ph - 1) if len(sh) > 1 else 0.0)
    trd["worst_long"], trd["worst_short"] = wl, ws
    for lv in (2, 3, 5):
        ml, msh = iso_liq_move(1.0 / lv, 0.01, 1), iso_liq_move(1.0 / lv, 0.01, -1)
        trd[f"liq_L{lv}"] = (trd.worst_long <= -ml) | (trd.worst_short >= msh)
    return trd


def power_report():
    """Power of a forward post-stress lane (lab.power): one value per event (its ON-window mean at 2x measured cost
    minus the always-on normal-day mean), 2-4 events a year, read after 2 years; one-sided 5%. Reported for the
    PREREG series (net_m2x) and with blowout exits set apart (net_m2x_ex)."""
    from lab import power as pw
    s = json.loads((OUT / "summary.json").read_text())
    res = {}
    for c in ("net_m2x", "net_m2x_ex"):
        b = s["books"][f"four_open30_{c}"]
        nm = s["books"][f"four_always_{c}"]["normal_mean"]
        x = np.array(b["event_means"]) - nm
        sd = float(np.std(x, ddof=1))
        prem = s["books"][f"four_always_{c}"]["premium"]
        out = {"event_excess_sd": sd, "observed_excess": float(x.mean()), "always_on_premium": prem}
        for rate in (2, 3, 4):
            n = 2 * rate
            out[f"{rate}_per_year"] = {
                "n_events_2y": n, "mde_80": pw.mde(sd, n), "power_at_observed": pw.power(max(x.mean(), 0.0), sd, n),
                "power_at_always_on_premium": pw.power(max(prem, 0.0), sd, n),
                "events_for_80_at_always_on_premium": pw.sample_size(prem, sd) if prem > 0 else None}
        res[c] = out
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) > 1 and sys.argv[1] == "power":
        power_report()
    else:
        print(__doc__)
