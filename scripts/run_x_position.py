"""x_position_v1 (R926): does Kraken's long/short account count predict the Kraken-minus-Hyperliquid funding gap D,
and does a side rule that uses it avoid CARRY_KHL's losing entries? (POSITION, 2026-12-23; H-POSITION, K35)

H-POSITION: Kraken's captive EEA clientele moves slowly and its head-count imbalance sets the local price, so today's
positioning predicts the sign and size of D over the next week beyond D's own trailing mean (R895 P3: short accounts
multiply where Kraken longs pay more), and a side rule that uses positioning enters fewer gaps that are about to flip.

Definitions (frozen in experiments/x_position_v1/PREREG.md):
- D = Kraken minus Hyperliquid funding paid by longs, bp/day (hour-start UTC days, >= 20 hourly rows per venue);
- lsr = log((long accounts + 0.5) / (short accounts + 0.5)) from Kraken's daily long-short-info bucket [d - 1 day, d),
  known at instant d (the daily bucket equals the hourly bucket at d - 1 h: checked on 4 coins, 304 days, 100%);
- z = (lsr(d) - mean) / sd of the 90 values before d (>= 60 present), the coin's own trailing norm;
- side s = +1 when R275's candidate is short Kraken / long HL (Kraken's trailing funding higher, D14 > 0), -1 otherwise;
  positioning disagrees with the trailing sign when s * z >= 1 (K35's sign: more long accounts than normal predicts a
  lower D, more short accounts a higher D).

Steps:
- power (before the freeze; no statistic linking positioning at t to D after t) -> power.json;
- run (gate 0, seen rows < 2026-10-01 filtered at read time, once) -> results/summary.json, panel.csv, daily.csv,
  trades.csv;
- forward-fetch / forward (T3, decisive for money): read once on or after 2027-06-30T01:00Z; both refuse earlier.

Paper only: public data; nothing here can place an order or read a key.

usage: python scripts/run_x_position.py power|run
       python scripts/run_x_position.py forward-fetch [--out DIR]
       python scripts/run_x_position.py forward --root data/xfund_eea_fwd --pos DIR [--layout carrylane]
"""
import argparse
import hashlib
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg, xfund  # noqa: E402
import run_x_shortsel as ss  # noqa: E402  (R877's frozen helpers: week_t, net_bp, read_prices, build_universe, ...)

LANE = ROOT / "experiments" / "x_position_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
POOL = ROOT / "data" / "allvenue_funding"
FUND = POOL / "panel_funding_hourly.parquet"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
ANALYTICS = ROOT / "data" / "kraken_analytics_20261222"

DAY, H = xfund.DAY, xfund.H
ms = ss.ms
CUT_MS = 1_790_812_800_000                  # 2026-10-01 00:00 UTC: no row at or after this is read in power/run
CUT_S = CUT_MS // 1000
assert CUT_MS == ms("2026-10-01")
T0 = ms("2025-11-01")                       # book day axis start (lookback and identity guard warm-up)
LAST = ms("2026-09-30")                     # last day instant of the seen axis
VENUES = ["kraken", "hyperliquid"]
KR = 0                                      # index of Kraken in VENUES
L, TH, K = 14, 0.05, 20                     # R275's L14d th5% K20 on R508's 111-coin table
COSTS = {"1x": 7e-4, "2x": 14e-4, "3x": 21e-4, "m18": 18e-4}   # per leg-side; m18 = R510's measured Kraken cost
NORM, NORM_MIN = 90, 60                     # trailing positioning norm (days) and values needed
ZTH, ZTH_ALT = 1.0, 0.5                     # disagreement threshold (primary, label)
HOLD = 7                                    # flipped entries are held 7 days (T1's horizon)
ENTRY_DAYS = 7                              # entry window of a trade (EDGESURVIVAL: money is lost at entry)
MIN_ROWS = 20                               # hourly rows per venue-day for a D day
WINS = (0.01, 0.99)                         # daily D winsorized at pooled quantiles of 2026-01..09 (outcome only)
PANEL_FIRST, PANEL_LAST = "2026-01-05", "2026-09-21"   # decision Mondays; last outcome week 09-21..09-27
WINDOWS = {"whole": None, "y2026": "2026-01-01", "last3": "2026-07-01"}
BOOKS = {"r275": ("r275", ZTH), "skip1": ("skip", ZTH), "flip1": ("flip", ZTH), "skip05": ("skip", ZTH_ALT)}
FWD_FIRST, FWD_LAST_DAY = "2026-12-24", "2027-06-30"   # decisions 2026-12-24..2027-06-29, last close 06-30 00:00
FWD_WARM = ms("2026-11-01")                            # forward root rows from here (lookback 14 d, guard 30 d)
FWD_POS_SINCE = ms("2026-09-01")                       # positioning fetched at the read from here (90-day norm)
SEED = 20261223
N_DRAWS = 100
TBILL, BAR = 1.13, 1.52


# ---------------------------------------------------------------- pure functions (tests/test_x_position.py)
def lsr_counts(longs, shorts):
    """log((L + 0.5) / (S + 0.5)): defined at zero counts."""
    return np.log((np.asarray(longs, float) + 0.5) / (np.asarray(shorts, float) + 0.5))


def zscore(x, norm=NORM, min_n=NORM_MIN):
    """z of each value against the mean and sd (ddof 1) of the `norm` values before it (>= min_n present)."""
    s = pd.Series(np.asarray(x, float))
    prev = s.shift(1).rolling(norm, min_periods=min_n)
    m, sd = prev.mean(), prev.std(ddof=1)
    z = (s - m) / sd
    return z.where(sd > 0).to_numpy()


def disagrees(side, z, zth=ZTH):
    """Positioning disagrees with the trailing sign: side s (+1 short Kraken, -1 long Kraken) and s * z >= zth."""
    return bool(z is not None and np.isfinite(z) and side * z >= zth)


def entry_net_bp(gross_days, entry_day, exit_day, cost, n=ENTRY_DAYS):
    """Net of a trade's first n intervals per unit of pair capital (2 legs), bp: sum of the first n daily gross
    (one leg's notional) minus the entry legs (2 x cost) and the exit legs if the trade closes by day entry + n."""
    g = float(np.sum(np.asarray(gross_days, float)[:n]))
    legs = 2.0 + (2.0 if exit_day is not None and exit_day <= entry_day + n else 0.0)
    return (g - legs * cost) / 2.0 * 1e4


def trade_net_bp(gross_days, cost):
    """Net of a whole trade per unit of pair capital (2 legs), bp: all daily gross minus 4 legs of cost."""
    return (float(np.sum(gross_days)) - 4.0 * cost) / 2.0 * 1e4


def t3_decide(diff_mean, diff_t, rule_mean):
    """T3's frozen rule at 14 bp per leg: PASS iff the side rule minus R275 > 0 with t >= 2 and the side rule's net > 0."""
    return "PASS" if (diff_mean > 0 and diff_t >= 2.0 and rule_mean > 0) else "FAIL"


def demean(df, cols, fe, iters=50):
    """Alternating projections: cols demeaned on each fixed-effect column in `fe`."""
    out = df[cols].astype(float).copy()
    for _ in range(iters if len(fe) > 1 else 1):
        for f in fe:
            out = out - out.groupby(df[f]).transform("mean")
    return out


def fe_ols(df, y, xs, fe=("coin",), cluster="week"):
    """OLS of y on xs after absorbing `fe`; CR1 cluster SE with the FE in the dof. Returns {x: (b, se, t)}, n, G."""
    d = df.dropna(subset=[y] + list(xs)).reset_index(drop=True)
    dm = demean(d, [y] + list(xs), list(fe))
    X, Y = dm[list(xs)].to_numpy(float), dm[y].to_numpy(float)
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ Y
    e = Y - X @ b
    g = d[cluster].to_numpy()
    meat = np.zeros((X.shape[1], X.shape[1]))
    for k in np.unique(g):
        s = X[g == k].T @ e[g == k]
        meat += np.outer(s, s)
    G, n = len(np.unique(g)), len(d)
    n_fe = sum(d[f].nunique() for f in fe) - (len(fe) - 1)
    V = XtX_inv @ meat @ XtX_inv * G / (G - 1) * (n - 1) / max(n - X.shape[1] - n_fe, 1)
    se = np.sqrt(np.diag(V))
    return {x: (float(b[i]), float(se[i]), float(b[i] / se[i]) if se[i] > 0 else float("nan"))
            for i, x in enumerate(xs)}, int(n), int(G)


def icc(e, groups):
    """Intra-group correlation of a residual (moment estimator, pairs within groups)."""
    e = np.asarray(e, float) - np.mean(e)
    num = den = 0.0
    for k in np.unique(groups):
        x = e[groups == k]
        num += x.sum() ** 2 - (x ** 2).sum()
        den += len(x) * (len(x) - 1)
    return float(num / den / e.var()) if den > 0 and e.var() > 0 else float("nan")


# ---------------------------------------------------------------- the side rule on R275's book (lab.xfund, unchanged)
class PosBook(xfund.Book):
    """R275's book whose entries consult positioning: mode 'r275' (no change), 'skip' (a disagreeing candidate is not
    entered; the slot goes to the next widest candidate) or 'flip' (a disagreeing candidate is entered with its legs
    swapped and held HOLD days). zfun(c, d) -> z or None."""

    def __init__(self, vset, lookback, threshold, slots, mode="r275", zfun=None, zth=ZTH, hold=HOLD):
        super().__init__(vset, lookback, threshold, slots)
        self.mode, self.zfun, self.zth, self.hold = mode, zfun, zth, hold
        self.flags = []                      # (coin, day, side, z, flagged) of every candidate given a slot decision

    def exits(self, u, d, forced_fn=None):
        flipped = [p for p in self.open if getattr(p, "flipped", False)]
        self.open = [p for p in self.open if not getattr(p, "flipped", False)]
        out = super().exits(u, d, forced_fn)
        for p in flipped:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            forced = forced_fn(p, d) if forced_fn else (a.last_fresh < d or h.last_fresh < d)
            if forced or d - p.entry_day >= self.hold:
                out.append((p, forced))
            else:
                self.open.append(p)
        return out

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held = {p.coin for p in self.open}
        cs = []
        for c in range(len(u.keys)):
            if c in held:
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is not None and x.spread >= self.threshold:
                cs.append((c, x))
        cs.sort(key=lambda z: (-z[1].spread, z[0]))
        new = []
        for c, x in cs:
            if len(self.open) + len(new) >= self.slots:
                break
            side = 1 if x.hi == KR else -1
            z = self.zfun(c, d) if self.zfun else None
            flag = disagrees(side, z, self.zth)
            self.flags.append((c, d, side, z, flag))
            if flag and self.mode == "skip":
                continue
            if flag and self.mode == "flip":
                p = xfund.Position(c, x.hi, x.lo, d, -x.spread)
                p.flipped = True
            else:
                p = xfund.Position(c, x.lo, x.hi, d, x.spread)
            p.side, p.z, p.flag = side, z, flag
            new.append(p)
        self.open.extend(new)
        return new


def pos_interval(u, p, d):
    a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
    return a.ret(d) - h.ret(d) + h.fund_on(d + 1) - a.fund_on(d + 1)


def replay(u, book, w0):
    """xfund.replay with per-trade daily gross (one leg's notional) and the trade's side, z and flags."""
    rows, trades, idx = [], [], {}
    for d in range(w0, u.nd - 1):
        legs = 0.0
        for p, forced in book.exits(u, d):
            legs += 2.0
            trades[idx.pop(id(p))].update(exit_day=d, forced=forced)
        for p in book.entries(u, d):
            legs += 2.0
            idx[id(p)] = len(trades)
            trades.append({"coin": u.keys[p.coin], "long": u.names[p.lo], "short": u.names[p.hi], "entry_day": d,
                           "exit_day": None, "spread_in": p.spread_in, "forced": False,
                           "side": getattr(p, "side", 1 if p.hi == KR else -1), "z": getattr(p, "z", None),
                           "flag": bool(getattr(p, "flag", False)), "flipped": bool(getattr(p, "flipped", False)),
                           "gross": []})
        g, f = book.interval(u, d)
        gs = 0.0
        for p in book.open:
            x = pos_interval(u, p, d)
            trades[idx[id(p)]]["gross"].append(x)
            gs += x
        assert abs(gs - g) < 1e-12
        rows.append({"day": d, "gross": g, "funding": f, "legs": legs, "held": len(book.open)})
    if rows:
        rows[-1]["legs"] += 2.0 * len(book.open)
    r = pd.DataFrame(rows)
    r["date"] = pd.to_datetime(u.t0 + r["day"].astype(np.int64) * DAY, unit="ms")
    return r, trades


def zfun_for(u, zmap):
    """zmap[key] = array of z on the universe's day axis (day d = instant t0 + d days)."""
    def f(c, d):
        z = zmap.get(u.keys[c])
        return None if z is None or d >= len(z) or not np.isfinite(z[d]) else float(z[d])
    return f


def run_variant(u, zmap, name, w0, k=K):
    mode, zth = BOOKS[name]
    b = PosBook([0, 1], L, TH, k, mode=mode, zfun=zfun_for(u, zmap), zth=zth)
    r, tr = replay(u, b, w0)
    return r, tr, b.flags


# ---------------------------------------------------------------- data (seen rows only, filtered at read time)
def read_panel(lo=T0 - 20 * DAY, cut=CUT_MS):
    """Kraken and HL hourly funding, guard pass, HL main dex; `hour` and `settle_ms` both < cut in pyarrow."""
    tab = pq.read_table(FUND, columns=["venue", "symbol", "hour", "settle_ms", "rate_per_hour", "interval_h"],
                        filters=[("hour", ">=", lo), ("hour", "<", cut), ("settle_ms", "<", cut),
                                 ("venue", "in", VENUES), ("guard", "=", "pass")]).to_pandas()
    assert tab["hour"].max() < cut and tab["settle_ms"].max() < cut
    tab = tab[~((tab["venue"] == "hyperliquid") & tab["symbol"].str.contains(":"))].copy()
    tab["rate"] = tab["rate_per_hour"] * tab["interval_h"]
    return tab


def funding_dict(tab):
    """{venue: {symbol: frame(t = settlement ms, rate)}} for lab.xfund."""
    out = {v: {} for v in VENUES}
    for (v, s), g in tab.groupby(["venue", "symbol"]):
        out[v][s] = g[["settle_ms", "rate"]].rename(columns={"settle_ms": "t"}).sort_values("t").reset_index(drop=True)
    return out


def daily_D(tab, table):
    """Per coin (R508 key) and hour-start UTC day: D = 1e4 x (Kraken - HL) summed rates, days with >= MIN_ROWS rows on
    both venues."""
    t = tab.copy()
    t["day"] = t["hour"] // DAY
    g = t.groupby(["venue", "symbol", "day"])["rate"].agg(["sum", "count"]).reset_index()
    g = g[g["count"] >= MIN_ROWS]
    k = g[g["venue"] == "kraken"].rename(columns={"symbol": "kraken", "sum": "fk"})[["kraken", "day", "fk"]]
    h = g[g["venue"] == "hyperliquid"].rename(columns={"symbol": "hyperliquid", "sum": "fh"})[["hyperliquid", "day", "fh"]]
    m = table.merge(k, on="kraken").merge(h, on=["hyperliquid", "day"])
    m["D_raw"] = 1e4 * (m["fk"] - m["fh"])
    return m[["key", "kraken", "day", "D_raw"]]


def read_positioning(folder, syms, cut_s=CUT_S):
    """{kraken symbol: Series(lsr) indexed by the instant (ms) it is known: bucket start + 1 day}. Files hold only
    buckets ending at or before the cut (fetch-time cut); asserted here."""
    out = {}
    for s in syms:
        p = Path(folder) / "daily" / "long-short-info" / f"{s}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        ts = np.asarray(d["timestamp"], np.int64)
        if not len(ts):
            continue
        assert int(ts.max()) + int(d["interval"]) <= cut_s, f"{s}: a bucket ends after the cut"
        x = lsr_counts(d["data"]["longCount"], d["data"]["shortCount"])
        out[s] = pd.Series(x, index=(ts + 86400) * 1000).sort_index()
    return out


def z_on_axis(pos, keys_by_sym, t0, nd):
    """{key: z array on the day axis t0 + d days} from daily lsr; z uses the NORM values before each day."""
    out = {}
    axis = t0 + np.arange(nd, dtype=np.int64) * DAY
    for s, ser in pos.items():
        full = ser.reindex(np.arange(ser.index.min(), max(ser.index.max(), axis[-1]) + DAY, DAY))
        z = pd.Series(zscore(full.to_numpy()), index=full.index)
        out[keys_by_sym[s]] = z.reindex(axis).to_numpy()
    return out


def load_seen():
    table = pd.read_csv(SYMBOLS)
    prices = {v: ss.read_prices(table[v].tolist(), v, lo=T0 - 5 * DAY, cut=CUT_MS) for v in VENUES}
    tab = read_panel()
    funding = funding_dict(tab)
    nd = (LAST - T0) // DAY + 1
    u = ss.build_universe(table, prices, funding, T0, nd)
    pos = read_positioning(ANALYTICS, table["kraken"].tolist())
    keys = dict(zip(table["kraken"], table["key"]))
    zmap = z_on_axis(pos, keys, T0, nd)
    return u, table, prices, tab, pos, zmap


def build_panel(dd, pos, table, wins):
    """Coin-week panel: decision Mondays E; y = mean D over days E..E+6 (>= 6), c14 / c7 = mean D over the 14 / 7 days
    before E (>= 12 / 6), c1 = D on day E - 1, x = lsr known at E, z = its trailing-norm z."""
    dd = dd.copy()
    dd["D"] = dd["D_raw"].clip(*wins)
    rows = []
    mondays = pd.date_range(PANEL_FIRST, PANEL_LAST, freq="7D")
    for key, g in dd.groupby("key"):
        sym = table.set_index("key").loc[key, "kraken"]
        if sym not in pos:
            continue
        ser = pos[sym]
        zs = pd.Series(zscore(ser.reindex(np.arange(ser.index.min(), ser.index.max() + DAY, DAY)).to_numpy()),
                       index=np.arange(ser.index.min(), ser.index.max() + DAY, DAY))
        Dd, Dr = g.set_index("day")["D"], g.set_index("day")["D_raw"]
        for E in mondays:
            e = int(E.value // 10**6) // DAY
            emms = e * DAY
            nxt, p14, p7 = Dd.reindex(range(e, e + 7)), Dd.reindex(range(e - 14, e)), Dd.reindex(range(e - 7, e))
            nxr, p14r = Dr.reindex(range(e, e + 7)), Dr.reindex(range(e - 14, e))
            if nxt.count() < 6 or p14.count() < 12 or emms not in ser.index:
                continue
            rows.append({"coin": key, "week": str(E.date()), "y": nxt.mean(), "c14": p14.mean(),
                         "c7": p7.mean() if p7.count() >= 6 else np.nan, "c1": Dd.get(e - 1, np.nan),
                         "y_raw": nxr.mean(), "c14_raw": p14r.mean(), "x": float(ser.loc[emms]),
                         "z": float(zs.get(emms, np.nan)), "half": "H1" if E < pd.Timestamp("2026-06-01") else "H2"})
    return pd.DataFrame(rows)


def wins_bounds(dd):
    days = pd.to_datetime(dd["day"] * DAY, unit="ms")
    x = dd.loc[(days >= "2026-01-01") & (days < "2026-10-01"), "D_raw"]
    return float(x.quantile(WINS[0])), float(x.quantile(WINS[1]))


# ---------------------------------------------------------------- power (before the freeze; no positioning(t) -> D(>t) link)
def power():
    t_start = time.time()
    u, table, prices, tab, pos, zmap = load_seen()
    dd = daily_D(tab, table)
    wins = wins_bounds(dd)
    panel = build_panel(dd, pos, table, wins)
    out = {"coins_table": int(len(table)), "coins_with_positioning": int(sum(s in pos for s in table["kraken"])),
           "wins_bp": wins, "panel_rows": int(len(panel)), "panel_coins": int(panel["coin"].nunique()),
           "panel_weeks": int(panel["week"].nunique())}
    # T1: outcome-only and positioning-only residual dispersions (each on coin FE + the trailing-mean control)
    ry = demean(panel, ["y", "c14"], ["coin"])
    rx = demean(panel, ["x", "c14"], ["coin"])
    by = np.linalg.lstsq(ry[["c14"]].to_numpy(), ry["y"].to_numpy(), rcond=None)[0]
    bx = np.linalg.lstsq(rx[["c14"]].to_numpy(), rx["x"].to_numpy(), rcond=None)[0]
    ey = ry["y"].to_numpy() - ry[["c14"]].to_numpy() @ by
    ex = rx["x"].to_numpy() - rx[["c14"]].to_numpy() @ bx
    wk = panel["week"].to_numpy()
    rho_y, rho_x = icc(ey, wk), icc(ex, wk)
    m_bar = len(panel) / panel["week"].nunique()
    deff = 1 + (m_bar - 1) * rho_x * rho_y
    sd_y, sd_x, n = float(ey.std(ddof=1)), float(ex.std(ddof=1)), len(panel)
    mde = 2.80 * sd_y / (sd_x * math.sqrt(n)) * math.sqrt(max(deff, 1.0))
    out["T1"] = {"n": n, "sd_resid_y_bp": sd_y, "sd_resid_x_logpts": sd_x, "sd_within_x_raw": float(
        demean(panel, ["x"], ["coin"])["x"].std(ddof=1)), "icc_week_y": rho_y, "icc_week_x": rho_x,
        "coins_per_week": m_bar, "moulton_deff": deff, "mde80_slope_bp_per_logpt": mde,
        "mde80_bp_per_sd_x": mde * sd_x, "k35_expected_bp_per_sd": [2.0, 0.99],
        "power_at_2bp_per_sd": float(ss._power(2.0, mde * sd_x / 2.80)),
        "power_at_0.99bp_per_sd": float(ss._power(0.99, mde * sd_x / 2.80)),
        "y_c14_slope_outcome_only": float(by[0]), "x_on_c14_slope": float(bx[0]),
        "z_autocorr_lag1": float(pd.Series(np.concatenate([v[1:] for v in zmap.values()])).corr(
            pd.Series(np.concatenate([v[:-1] for v in zmap.values()]))))}
    # T2 / T3: R275's book, its entries' flag rate (positioning at entry and the entry side only), placebo books
    w0 = xfund.window_start(u, [0, 1], L)
    t1 = time.time()
    r0, tr0, fl0 = run_variant(u, zmap, "r275", w0)
    out["replay_seconds"] = round(time.time() - t1, 1)
    rb, _ = ss.run_book(u, K, w0)                       # parity: PosBook 'r275' = lab.xfund's Book
    out["r275_parity_max_abs_gross_diff"] = float(np.max(np.abs(rb["gross"].to_numpy() - r0["gross"].to_numpy())))
    out["r275_parity_legs_equal"] = bool((rb["legs"].to_numpy() == r0["legs"].to_numpy()).all())
    a14 = ss.net_bp(r0, K, COSTS["2x"])
    out["r275_book"] = {"w0": str(r0["date"].iloc[0].date()), "last": str(r0["date"].iloc[-1].date()),
                        "days": int(len(r0)), "trades": len(tr0),
                        "net": {c: ss.week_t(ss.net_bp(r0, K, cv), r0["date"]) for c, cv in COSTS.items()}}
    fl = pd.DataFrame(fl0, columns=["coin", "day", "side", "z", "flag"])
    zt = np.array([t["z"] if t["z"] is not None else np.nan for t in tr0], float)
    st = np.array([t["side"] for t in tr0])
    out["flag_rate"] = {"r275_entries_with_z": int(np.isfinite(zt).sum()),
                        "r275_entries_flagged_z1": int(np.sum(np.isfinite(zt) & (st * zt >= ZTH))),
                        "r275_entries_flagged_z05": int(np.sum(np.isfinite(zt) & (st * zt >= ZTH_ALT))),
                        "entries_short_kraken": int(np.sum(st == 1)), "slot_decisions": int(len(fl))}
    # entry-loss dispersion of R275's trades (outcome only, no positioning): MDE of flagged minus unflagged
    tt0 = trade_table(tr0, u, r0["date"])
    n1 = out["flag_rate"]["r275_entries_flagged_z1"]
    n0 = len(tt0) - n1
    out["entry_dispersion_2x"] = {
        "trades": int(len(tt0)), "sd_e7_bp": float(tt0["e7_2x"].std()), "sd_whole_bp": float(tt0["w_2x"].std()),
        "mde80_flagged_minus_unflagged_e7_bp": float(2.8 * tt0["e7_2x"].std() * math.sqrt(1 / max(n1, 1) + 1 / max(n0, 1))),
        "mde80_flagged_minus_unflagged_whole_bp": float(2.8 * tt0["w_2x"].std() * math.sqrt(1 / max(n1, 1) + 1 / max(n0, 1))),
        "book_effect_if_skips_save_mde_e7_bp_day": float(2.8 * tt0["e7_2x"].std() * math.sqrt(1 / max(n1, 1)) * n1
                                                         / (K * len(r0)))}
    # placebo: the same rule on an AR(1) z independent of D (phi = the real z's lag-1 autocorrelation)
    phi = out["T1"]["z_autocorr_lag1"]
    rng = np.random.default_rng(SEED)
    nd = u.nd
    res = {"skip1": [], "flip1": []}
    last188 = r0["date"] >= r0["date"].iloc[-1] - pd.Timedelta(days=187)
    for i in range(N_DRAWS):
        zp = {}
        for key in zmap:
            e = rng.normal(size=nd)
            z = np.empty(nd)
            z[0] = e[0]
            for j in range(1, nd):
                z[j] = phi * z[j - 1] + math.sqrt(max(1 - phi ** 2, 0)) * e[j]
            zp[key] = z
        for name in res:
            r, _, _ = run_variant(u, zp, name, w0)
            dif = ss.net_bp(r, K, COSTS["2x"]) - a14
            m, se, _, g = ss.week_t(dif, r["date"])
            m2, se2, _, _ = ss.week_t(dif[last188.to_numpy()], r["date"][last188])
            res[name].append((m, se, se2, float((dif != 0).mean())))
    out["placebo"] = {}
    for name, v in res.items():
        a = np.array(v)
        se_med, se188 = float(np.median(a[:, 1])), float(np.median(a[:, 2]))
        out["placebo"][name] = {"draws": N_DRAWS, "phi": phi, "median_week_se_seen": se_med,
                                "mde80_seen_bp_day": 2.8 * se_med, "sd_of_draw_means": float(a[:, 0].std()),
                                "median_week_se_188d": se188, "mde80_188d_bp_day": 2.8 * se188,
                                "share_days_differing": float(np.median(a[:, 3]))}
    out["seconds"] = round(time.time() - t_start, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


# ---------------------------------------------------------------- run (gate 0; after the freeze, once)
def t1_cells(panel):
    c = {}
    c["T1"] = fe_ols(panel, "y", ["x", "c14"])
    c["T1a_raw"] = fe_ols(panel, "y_raw", ["x", "c14_raw"])
    c["T1b_week_fe"] = fe_ols(panel, "y", ["x", "c14"], fe=("coin", "week"))
    c["T1c_recent_D"] = fe_ols(panel, "y", ["x", "c14", "c7", "c1"])
    c["T1d_z"] = fe_ols(panel, "y", ["z", "c14"])
    c["T1e_H1"] = fe_ols(panel[panel["half"] == "H1"], "y", ["x", "c14"])
    c["T1e_H2"] = fe_ols(panel[panel["half"] == "H2"], "y", ["x", "c14"])
    c["T1f_coin_cluster"] = fe_ols(panel, "y", ["x", "c14"], cluster="coin")
    out = {}
    for k, (coef, n, G) in c.items():
        out[k] = {"coef": coef, "n": n, "weeks": G}
    return out


def t1_verdict(b, t):
    if b < 0 and t <= -2.0:
        return "PASS"
    if b > 0 and t >= 2.0:
        return "REVERSED"
    return "NULL"


def trade_table(trades, u, dates):
    rows = []
    for t in trades:
        g = np.asarray(t["gross"], float)
        rec = {k: t[k] for k in ("coin", "long", "short", "entry_day", "exit_day", "side", "z", "flag", "flipped",
                                 "forced", "spread_in")}
        rec["entry_date"] = str(pd.Timestamp(u.t0 + t["entry_day"] * DAY, unit="ms").date())
        rec["days_held"] = len(g)
        for c, cv in COSTS.items():
            rec[f"e7_{c}"] = entry_net_bp(g, t["entry_day"], t["exit_day"], cv)
            rec[f"w_{c}"] = trade_net_bp(g, cv)
        rec["gross7_bp"] = float(g[:ENTRY_DAYS].sum()) / 2 * 1e4
        rows.append(rec)
    return pd.DataFrame(rows)


def mean_t(vals, dates):
    vals = np.asarray(vals, float)
    if len(vals) < 2:
        return (float(np.mean(vals)) if len(vals) else float("nan"), float("nan"), float("nan"), len(vals))
    return ss.week_t(vals, pd.to_datetime(dates))


def flip_share(tt, dd):
    """Share of trades whose entry side is contradicted by D over the first 7 days (side x mean D(entry..+6) < 0)."""
    D = dd.set_index(["key", "day"])["D_raw"]
    out = []
    for _, r in tt.iterrows():
        e = (T0 // DAY) + int(r["entry_day"])
        x = [D.get((r["coin"], e + j), np.nan) for j in range(7)]
        x = np.array(x, float)
        out.append(float(r["side"] * np.nanmean(x) < 0) if np.isfinite(x).sum() >= 4 else np.nan)
    return np.array(out)


def run():
    digest = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the gate-0 read runs once")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    u, table, prices, tab, pos, zmap = load_seen()
    dd = daily_D(tab, table)
    wins = wins_bounds(dd)
    panel = build_panel(dd, pos, table, wins)
    panel.to_csv(RES / "panel.csv", index=False)
    out = {"prereg_sha256": digest, "wins_bp": wins, "panel_rows": int(len(panel))}
    t1 = t1_cells(panel)
    b, se, t = t1["T1"]["coef"]["x"]
    sdx = float(demean(panel, ["x"], ["coin"])["x"].std(ddof=1))
    out["T1"] = t1
    out["T1_verdict"] = t1_verdict(b, t)
    out["T1_bp_per_sd"] = {"sd_within_x": sdx, "b_x_sd": b * sdx, "se_x_sd": se * sdx}
    # T2: books on the same days
    w0 = xfund.window_start(u, [0, 1], L)
    books, trades, flags = {}, {}, {}
    for name in BOOKS:
        books[name], trades[name], flags[name] = run_variant(u, zmap, name, w0)
    r0 = books["r275"]
    for name, r in books.items():
        assert (r["day"].to_numpy() == r0["day"].to_numpy()).all()
    cells = {}
    for name, r in books.items():
        cells[name] = {"net": {w: {c: ss.week_t(ss.net_bp(r if lo is None else r[r["date"] >= pd.Timestamp(lo)], K, cv),
                                                (r if lo is None else r[r["date"] >= pd.Timestamp(lo)])["date"])
                                   for c, cv in COSTS.items()} for w, lo in WINDOWS.items()},
                       "per_deployed_2x": ss.per_position_bp(r, COSTS["2x"]),
                       "mean_held": float(r["held"].mean()), "trades": len(trades[name])}
        if name != "r275":
            cells[name]["diff_vs_r275"] = ss.diff_cells(r, K, r0, K, windows=WINDOWS)
            cells[name]["diff_vs_r275_m18"] = {w: ss.week_t((ss.net_bp(r, K, COSTS["m18"]) - ss.net_bp(r0, K, COSTS["m18"]))[
                (r0["date"] >= pd.Timestamp(lo)).to_numpy() if lo else np.ones(len(r0), bool)],
                r0["date"][(r0["date"] >= pd.Timestamp(lo)) if lo else np.ones(len(r0), bool)]) for w, lo in WINDOWS.items()}
    out["T2_books"] = cells
    # entry losses: first 7 days of each trade, per book, and R275's own entries split by the flag
    ent = {}
    tts = {}
    for name in BOOKS:
        tt = trade_table(trades[name], u, r0["date"])
        tts[name] = tt
        ent[name] = {c: {"e7": mean_t(tt[f"e7_{c}"], tt["entry_date"]), "whole": mean_t(tt[f"w_{c}"], tt["entry_date"]),
                         "e7_sum_bp_per_book_day": float(tt[f"e7_{c}"].sum() * 2 / (2 * K) / len(r0)),
                         "share_e7_negative": float((tt[f"e7_{c}"] < 0).mean())} for c in COSTS}
    out["T2_entry"] = ent
    t0 = tts["r275"].copy()
    t0["fs"] = flip_share(t0, dd)
    t0["flag05"] = [disagrees(s, z, ZTH_ALT) for s, z in zip(t0["side"], t0["z"])]
    split = {}
    for lab_, mask in (("flagged_z1", t0["flag"]), ("unflagged_z1", ~t0["flag"]), ("flagged_z05", t0["flag05"]),
                       ("no_z", t0["z"].isna())):
        x = t0[mask.astype(bool)]
        split[lab_] = {"trades": int(len(x)), "flip_share_7d": float(np.nanmean(x["fs"])) if len(x) else float("nan"),
                       **{c: {"e7": mean_t(x[f"e7_{c}"], x["entry_date"]), "whole": mean_t(x[f"w_{c}"], x["entry_date"])}
                          for c in COSTS}}
    a, bb = t0[t0["flag"]], t0[~t0["flag"] & t0["z"].notna()]
    split["flagged_minus_unflagged_2x"] = {
        "e7": float(a["e7_2x"].mean() - bb["e7_2x"].mean()) if len(a) and len(bb) else float("nan"),
        "whole": float(a["w_2x"].mean() - bb["w_2x"].mean()) if len(a) and len(bb) else float("nan"),
        "flip_share": float(np.nanmean(a["fs"]) - np.nanmean(bb["fs"])) if len(a) and len(bb) else float("nan")}
    # Welch-style t of the flagged-minus-unflagged e7 difference with entry-week clusters (stacked regression)
    if len(a) >= 2 and len(bb) >= 2:
        st = pd.concat([a.assign(g=1.0), bb.assign(g=0.0)], ignore_index=True)
        st["wk"] = ((pd.to_datetime(st["entry_date"]) - pd.Timestamp("2025-01-06")).dt.days // 7)
        for col in ("e7_2x", "w_2x"):
            coef, n, G = fe_ols(st.assign(c0=0), col, ["g"], fe=("c0",), cluster="wk")
            split["flagged_minus_unflagged_2x"][f"{col}_t_week"] = coef["g"][2]
    out["T2_r275_split"] = split
    out["trials"] = TRIALS
    daily = pd.DataFrame({"date": r0["date"].dt.strftime("%Y-%m-%d")})
    for name, r in books.items():
        for c, cv in COSTS.items():
            daily[f"{name}_{c}"] = ss.net_bp(r, K, cv).to_numpy()
        daily[f"{name}_held"] = r["held"].to_numpy()
    daily.to_csv(RES / "daily.csv", index=False)
    pd.concat([t.assign(book=n) for n, t in tts.items()]).drop(columns=[], errors="ignore").to_csv(
        RES / "trades.csv", index=False)
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: out[k] for k in ("T1_verdict", "T1_bp_per_sd")}, indent=1, default=float))


# ---------------------------------------------------------------- forward (T3, decisive for money; at the read only)
def _refuse_before(now_ms, end):
    if now_ms < end + H:
        raise SystemExit(f"T3 reads on or after {pd.Timestamp(end + H, unit='ms')} UTC; not before")


def forward_fetch(out_dir, now_ms=None, last_day=FWD_LAST_DAY, since_ms=FWD_POS_SINCE, syms=None, fetch=None):
    """At the read only: Kraken daily long-short-info since 2026-09-01 for the table's coins, every request `to` <
    last_day 00:00 and every bucket ending after it dropped in memory; raw bodies hashed in fetch_log.jsonl."""
    import fetch_kraken_analytics as fk
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    end = ms(last_day)
    _refuse_before(now_ms, end)
    fetch = fetch or fk.fetch
    out_dir = Path(out_dir)
    cut_s = end // 1000
    syms = syms or pd.read_csv(SYMBOLS)["kraken"].tolist()
    for s in syms:
        url = fk.URL.format(sym=s, typ="long-short-info", since=since_ms // 1000, iv=86400, to=cut_s - 1)
        raw = fetch(url)
        rec = {"symbol": s, "url": url, "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        if raw is not None:
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            res = json.loads(raw).get("result") or {}
            ts = res.get("timestamp") or []
            kts, kdata, dropped = fk.cut_series(ts, res.get("data") or {}, 86400, cut_s) if ts else ([], {}, 0)
            rec.update(kept=len(kts), dropped=dropped, more=bool(res.get("more")))
            p = out_dir / "daily" / "long-short-info" / f"{s}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"symbol": s, "type": "long-short-info", "interval": 86400, "timestamp": kts,
                                     "data": kdata}, separators=(",", ":")))
        with open(out_dir / "fetch_log.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
    return out_dir


def forward(root, pos_dir, layout="carrylane", now_ms=None, out_dir=None, table=None, first=FWD_FIRST,
            last_day=FWD_LAST_DAY, warm=FWD_WARM, k=K, check_prereg=True):
    """T3: the skip rule (z >= 1) minus R275's book on decisions first..last_day - 1, both books empty at `first`,
    funding and prices from the forward root, positioning from `pos_dir` (fetched at the read)."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if check_prereg:
        prereg.verify(PREREG)
    end = ms(last_day)
    _refuse_before(now_ms, end)
    out_dir = Path(out_dir or RES)
    out_dir.mkdir(parents=True, exist_ok=True)
    flag = out_dir / ".forward_read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: T3 is read once")
    flag.write_text(str(now_ms) + "\n")
    table = pd.read_csv(SYMBOLS) if table is None else table
    syms = {v: table[v].tolist() for v in VENUES}
    prices, funding = ss.read_root(root, layout, syms, warm, end, end)
    t0 = warm
    nd = (end - t0) // DAY + 1
    u = ss.build_universe(table, prices, funding, t0, nd)
    pos = read_positioning(pos_dir, table["kraken"].tolist(), cut_s=end // 1000)
    zmap = z_on_axis(pos, dict(zip(table["kraken"], table["key"])), t0, nd)
    w0 = (ms(first) - t0) // DAY
    books, trades = {}, {}
    for name in BOOKS:
        books[name], trades[name], _ = run_variant(u, zmap, name, w0, k=k)
    r0 = books["r275"]
    res = {"first_day": str(r0["date"].iloc[0].date()), "last_day": str(r0["date"].iloc[-1].date()),
           "days": int(len(r0)), "k": k, "coins_with_positioning": len(pos), "cells": {}}
    for name, r in books.items():
        res["cells"][name] = {c: {"net": ss.week_t(ss.net_bp(r, k, cv), r["date"]),
                                  "diff": ss.week_t(ss.net_bp(r, k, cv).to_numpy() - ss.net_bp(r0, k, cv).to_numpy(),
                                                    r0["date"])} for c, cv in COSTS.items()}
        tt = trade_table(trades[name], u, r0["date"])
        res["cells"][name]["entry_e7_2x"] = mean_t(tt["e7_2x"], tt["entry_date"]) if len(tt) else None
        res["cells"][name]["trades"] = int(len(tt))
    c2 = res["cells"]["skip1"]["2x"]
    res["T3"] = t3_decide(c2["diff"][0], c2["diff"][2], c2["net"][0])
    res["vs_cash_skip1_2x"] = c2["net"][0] - TBILL
    (out_dir / "forward.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    return res


TRIALS = 37   # PREREG "Multiplicity": T1 8, T2 24, T3 5


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["power", "run", "forward-fetch", "forward"])
    ap.add_argument("--root", default="data/xfund_eea_fwd")
    ap.add_argument("--layout", default="carrylane", choices=["carrylane", "archive"])
    ap.add_argument("--pos", default="data/position_fwd_20270630")
    ap.add_argument("--out", default="data/position_fwd_20270630")
    a = ap.parse_args(argv)
    if a.cmd == "power":
        power()
    elif a.cmd == "run":
        run()
    elif a.cmd == "forward-fetch":
        print(forward_fetch(a.out))
    else:
        print(json.dumps(forward(a.root, a.pos, a.layout), indent=1, default=float))


if __name__ == "__main__":
    main()
