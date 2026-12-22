"""a_carrypool_fwd (R603) step 1: correlation and power of a pooled structural-carry book, on history only.

Descriptive pre-registration work (CARRYPOOL, 2026-12-22). It reads data/allvenue_funding (Track A panel;
provenance docs/provenance/allvenue_funding.json) cut before 2026-10-22 00:00 UTC, the panel cut FUNDMATH used. No
forward window of R509/R510/R512/R520/R524/R527 is opened, and no row at or after the cut is read: bars are kept when
their day (bar open) is before the cut, funding settlements when they are stamped at or before it.

For each structural pair (long a venue without the interest term, short a floor venue) it runs R275's rule as
lab/xfund_v3.py implements it (L14d, th5%, K20, correlation guard 30 d / 0.9 / 20 obs, stale exit after 3 untraded
days, identity recheck after every gap, blowout at 20%) and books the daily net per unit of the book's capital
(2 x slots legs of one unit) at 1x/2x/3x of the cost model `COSTS`. Then:
- the cross-pair correlation of daily nets (and of weekly sums);
- the effective number of independent pairs;
- the pooled book's long-run sd, its MDE and its time to 80% power under the lab/anytime_v2.py monitor (simulated
  with lab/power.py's path generator), at the in-sample effect and at half of it,
for two books: the EEA book and the all-venue book.

Usage: python scripts/a_carrypool_power.py [--out experiments/a_carrypool_fwd/power] [--paths 400]
"""
import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from lab import anytime_v2, power, xfund, xfund_v3  # noqa: E402

PANEL = ROOT / "data" / "allvenue_funding"
CUT_MS = 1792627200000                    # 2026-10-22 00:00 UTC (FUNDMATH's cut; the first forward carry day)
T0 = "2024-01-01"                         # Hyperliquid's panel funding is sparse before 2024 (8-hourly samples)
DAY, H = xfund.DAY, xfund.H
BP = 1e-4
CASH_BP = 1.13                            # 3-month T-bill, bp a day (UNIT_RULES section 4)
BAR_BP = 1.52                             # the stake's bar (docs/reviews/yields_20261203.md)
L, TH, K = 14, 0.05, 20                   # R275's rule
CORR = (30, 0.9, 20)
MIN_DAYS = 120                            # a pair-book enters the estimates only with this many booked days

LONG_ZERO = ["kraken", "deribit", "dydx", "bitfinex"]          # no interest term (lab/funding_math.py)
SHORT_FLOOR = ["hyperliquid", "lighter", "okx_xperp", "binance", "okx", "gate", "mexc", "kucoin", "bitget"]
EEA = {"kraken", "hyperliquid", "lighter", "dydx", "deribit", "okx_xperp"}   # OKX EEA = its X-perps
# The forward lane's pairs: the EEA structural pairs with a public forward data path here (lab.kraken, lab.deribit,
# lab.carrylane's Hyperliquid and Lighter clients). dYdX (20 ACTIVE markets on 2026-12-21, 56 bp a leg-side) and
# OKX EEA X-perps (37 days of panel history, 68 bp a leg-side) are in the estimates but not in the forward book.
FWD_PAIRS = [("kraken", "hyperliquid"), ("kraken", "lighter"), ("deribit", "hyperliquid"), ("deribit", "lighter")]

# Cost per leg-side at 1x, bp of notional: book walk of a $1,000 market order plus the taker fee.
# - Kraken, Hyperliquid: R510's measured walks on the coins the book held (experiments/xfund_eea_fast/FINDINGS.md:
#   Kraken 18.0, HL 7.6 before fees) plus R509's fees (5 and 4.5 bp).
# - Others: 2 x the venue's median $1k walk over its perps in data/allvenue_books/2026-12-21 (the book holds thinner
#   coins than the median: on Kraken and HL the measured walk was 2.3x and 1.75x that median, 7.72 and 4.34 bp),
#   plus the taker fee of lab/allvenue.FEES. Binance's books were not captured from this host (HTTP 451): proxy =
#   Hyperliquid's median walk. KuCoin's median walk (105.6 bp) looks like a contract-size problem in the snapshot:
#   2 x its median half-spread (30.24) is used instead, flagged.
WALK_MED = {"deribit": 4.03, "dydx": 25.54, "bitfinex": 13.93, "lighter": 3.87, "okx_xperp": 31.60, "okx": 8.69,
            "gate": 18.84, "mexc": 4.43, "bitget": 13.55, "binance": 4.34, "kucoin": 30.24}
FEE = {"kraken": 5.0, "hyperliquid": 4.5, "deribit": 3.5, "dydx": 5.0, "bitfinex": 0.0, "lighter": 0.0,
       "okx_xperp": 5.0, "okx": 5.0, "gate": 7.5, "mexc": 2.0, "bitget": 6.0, "binance": 5.0, "kucoin": 6.0}
COSTS = {"kraken": 18.0 + 5.0, "hyperliquid": 7.6 + 4.5,
         **{v: 2.0 * WALK_MED[v] + FEE[v] for v in WALK_MED}}


def day_index(ms_, t0):
    return (ms_ - t0) // DAY


def load(venues):
    """{venue: {asset: Daily}} on the axis T0 .. the cut (day nd - 1 is 2026-10-22 00:00)."""
    t0 = int(pd.Timestamp(T0, tz="UTC").value // 10**6)
    nd = int((CUT_MS - t0) // DAY) + 1
    b = pq.read_table(PANEL / "panel_bars_daily.parquet", columns=["asset", "venue", "day", "close", "volume", "kind",
                                                                   "guard"],
                      filters=[("venue", "in", list(venues)), ("day", "<", CUT_MS), ("day", ">=", t0 - 40 * DAY),
                               ("kind", "=", "perp"), ("guard", "in", ["ref", "pass"])]).to_pandas()
    f = pq.read_table(PANEL / "panel_funding_hourly.parquet",
                      columns=["asset", "venue", "rate_per_hour", "interval_h", "settled", "settle_ms", "guard"],
                      filters=[("venue", "in", list(venues)), ("settled", "=", True), ("settle_ms", "<=", CUT_MS),
                               ("settle_ms", ">", t0 - 40 * DAY), ("guard", "in", ["ref", "pass"])]).to_pandas()
    f["rate"] = f.rate_per_hour * f.interval_h            # the settled amount, fraction of notional
    out = {}
    fg = {k: g for k, g in f.groupby(["venue", "asset"], observed=True)}
    for (v, a), g in b.groupby(["venue", "asset"], observed=True):
        ff = fg.get((v, a))
        if ff is None or len(g) < 30:
            continue
        g = g.sort_values("day")
        close, fresh = xfund_v3.daily_prices(g.day.to_numpy(np.float64), g.close.to_numpy(np.float64),
                                             g.volume.to_numpy(np.float64), DAY, t0, nd)
        fs, fn = xfund.daily_funding(ff.settle_ms.to_numpy(np.float64), ff.rate.to_numpy(np.float64), t0, nd)
        out.setdefault(v, {})[a] = xfund_v3.Daily.build(close, fresh, fs, fn)
    return out, t0, nd


class FastUniverse(xfund.Universe):
    """lab.xfund.Universe with the 30-day return-correlation guard precomputed per coin (same window, same fresh-day
    rule, same minimum count as lab.xfund.pair_corr; Pearson from running sums)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._arr = {}

    def corr_ok(self, c, a, b, d):
        key = (c, min(a, b), max(a, b))
        if key not in self._arr:
            self._arr[key] = corr_pass(self.series[c][key[1]], self.series[c][key[2]], self.corr_days,
                                       self.corr_obs, self.corr_min)
        return bool(self._arr[key][d])


def corr_pass(A, B, days, min_obs, cmin):
    nd = len(A.close)
    with np.errstate(divide="ignore", invalid="ignore"):
        la, lb = np.log(A.close), np.log(B.close)
    ra, rb = np.zeros(nd), np.zeros(nd)
    ra[1:], rb[1:] = la[1:] - la[:-1], lb[1:] - lb[:-1]
    m = np.zeros(nd, bool)
    m[1:] = A.fresh[1:] & A.fresh[:-1] & B.fresh[1:] & B.fresh[:-1]
    m &= np.isfinite(ra) & np.isfinite(rb)
    x, y = np.where(m, ra, 0.0), np.where(m, rb, 0.0)
    cs = lambda v: np.concatenate([[0.0], np.cumsum(v)])
    cn, cx, cy, cxx, cyy, cxy = (cs(v) for v in (m.astype(float), x, y, x * x, y * y, x * y))
    d = np.arange(nd)
    lo = np.maximum(d + 1 - days, 1)
    w = lambda c: c[d + 1] - c[lo]
    n, sx, sy, sxx, syy, sxy = (w(c) for c in (cn, cx, cy, cxx, cyy, cxy))
    with np.errstate(divide="ignore", invalid="ignore"):
        vx, vy = sxx - sx * sx / n, syy - sy * sy / n
        r = (sxy - sx * sy / n) / np.sqrt(vx * vy)
    ok = (n >= max(min_obs, 3)) & (vx > 0) & (vy > 0) & np.isfinite(r) & (r >= cmin)
    return ok


_DATA = {}


def run_pair(pair):
    lo, hi = pair
    data, t0, nd = _DATA["data"], _DATA["t0"], _DATA["nd"]
    keys = sorted(set(data.get(lo, {})) & set(data.get(hi, {})))
    if not keys:
        return pair, None, None
    series = [[data[lo][k], data[hi][k]] for k in keys]
    u = FastUniverse(keys, [lo, hi], series, t0, nd, *CORR)
    w0 = xfund_v3.window_start(u, [0, 1], L)
    book = xfund_v3.Book([0, 1], L, TH, K)
    rows, trades = xfund_v3.replay(u, book, w0)
    if rows.empty:
        return pair, None, None
    c1 = (COSTS[lo] + COSTS[hi]) / 2.0 * BP              # each trade is one leg on each venue
    out = pd.DataFrame({"day": rows.day.to_numpy() + 1})  # the interval d -> d + 1, labelled by its end
    out["date"] = [str((pd.Timestamp(t0, unit="ms", tz="UTC") + pd.Timedelta(days=int(d))).date()) for d in out.day]
    out["held"] = rows.held.to_numpy()
    out["funding_bp"] = rows.funding.to_numpy() / (2 * K) / BP
    out["gross_bp"] = rows.gross.to_numpy() / (2 * K) / BP
    for m in (1, 2, 3):
        out[f"net{m}_bp"] = xfund_v3.net(rows, K, m * c1).to_numpy() / BP
    tr = pd.DataFrame(trades)
    info = {"long": lo, "short": hi, "coins": len(keys), "w0": out.date.iloc[0], "days": len(out),
            "trades": len(tr), "cost_leg_side_bp": c1 / BP,
            "long_share": float((tr["long"] == lo).mean()) if len(tr) else math.nan,
            "exits": tr["reason"].value_counts().to_dict() if len(tr) else {}}
    return pair, out, info


# ---------------------------------------------------------------- anytime_v2 monitor, vectorised over paths

def icbrt(n):
    return anytime_v2._icbrt(n)


def lr_sd_running(X):
    """anytime_v2.long_run_sd(x[:n]) for every n = 1..N and every row of X, from running sums."""
    P, N = X.shape
    n = np.arange(1, N + 1, dtype=float)
    b = np.minimum(np.array([icbrt(k) for k in range(1, N + 1)]), np.arange(N))
    C = np.cumsum(X, axis=1)
    m = C / n
    v = np.cumsum(X * X, axis=1) / n - m * m
    for k in range(1, int(b.max()) + 1):
        Sk = np.zeros((P, N))
        Sk[:, k:] = np.cumsum(X[:, k:] * X[:, :-k], axis=1)
        A = np.zeros((P, N))
        A[:, k:] = C[:, k:] - C[:, k - 1:k]
        B = np.zeros((P, N))
        B[:, k:] = C[:, :N - k]
        g = (Sk - m * (A + B) + (n - k) * m * m) / n
        wgt = np.where(b >= k, 1 - k / (b + 1.0), 0.0)
        v = v + 2.0 * wgt * np.where(n > k, g, 0.0)
    return np.sqrt(np.maximum(v, 1e-24))


def first_cross(X, burn=anytime_v2.DEFAULT["burn"], threshold=anytime_v2.DEFAULT["threshold"]):
    """First day (1-based) each row crosses lab.anytime_v2's monitor, or N + 1."""
    from scipy.special import log_ndtr
    rho, _ = anytime_v2.tune_rho(anytime_v2.DEFAULT["tstar"], anytime_v2.DEFAULT["alpha"])
    P, N = X.shape
    n = np.arange(1, N + 1, dtype=float)
    s = np.cumsum(X, axis=1) / lr_sd_running(X)
    a = 1.0 + rho * rho * n
    le = math.log(2.0) - 0.5 * np.log(a) + rho * rho * s * s / (2 * a) + log_ndtr(rho * s / np.sqrt(a))
    hit = (le >= math.log(threshold)) & (n >= burn)
    return np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, N + 1)


def crossing_curve(theta, phi, horizon, paths, seed):
    """Share of paths crossed by each day, drift theta in long-run-sd units, AR(1) phi (marginal sd scaled so the
    long-run sd is 1)."""
    sig = math.sqrt((1 - phi) / (1 + phi)) if phi > -1 else 1.0
    X = power.ar1_paths(paths, horizon, theta, sig, phi, seed=seed)
    fc = first_cross(X)
    return np.array([(fc <= d).mean() for d in range(1, horizon + 1)])


def day_at(curve, share):
    i = np.nonzero(curve >= share)[0]
    return int(i[0] + 1) if len(i) else None


def mde_by(sd_lr, phi, day, paths, seed, share=0.8):
    """Smallest drift (in the series' units) whose crossing share reaches `share` by `day`: bisection on theta."""
    lo, hi = 0.0, 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        c = crossing_curve(mid, phi, day, paths, seed)
        lo, hi = (lo, mid) if c[-1] >= share else (mid, hi)
    return hi * sd_lr


def book_power(x, name, paths, seed, horizon=1460):
    """Power numbers for one pooled daily series x (bp/day of net) at the in-sample and halved effects, decided
    on excess over cash (x - CASH_BP), and for reference on the net itself (H0: net <= 0)."""
    x = np.asarray(x, float)
    n = len(x)
    mu = float(x.mean())
    sd_lr = anytime_v2.long_run_sd(x)
    phi = float(power.acf(x, 1)[0])
    phi_sim = min(max(phi, -0.5), 0.8)
    res = {"book": name, "days": n, "mean_net_bp": mu, "sd_bp": float(x.std(ddof=1)), "sd_lr_bp": sd_lr,
           "acf1": phi, "nw_t_net": float(mu / (sd_lr / math.sqrt(n)))}
    for label, eff in (("in_sample", mu), ("halved", mu / 2.0)):
        for target, e in (("excess", eff - CASH_BP), ("net", eff)):
            k = f"{label}_{target}"
            res[f"{k}_bp"] = e
            if e <= 0:
                res[f"{k}_day80"] = None
                res[f"{k}_median_day"] = None
                res[f"{k}_power_365"] = 0.0
                continue
            cur = crossing_curve(e / sd_lr, phi_sim, horizon, paths, seed)
            res[f"{k}_day80"] = day_at(cur, 0.8)
            res[f"{k}_median_day"] = day_at(cur, 0.5)
            res[f"{k}_power_365"] = float(cur[364])
    res["mde_excess_365_bp"] = mde_by(sd_lr, phi_sim, 365, paths, seed)      # drift over cash, 80% by day 365
    res["mde_fixed365_t2.5_bp"] = power.mde(sd_lr, 365, crit=2.5)           # fixed-n NW t >= 2.5 at day 365
    return res


def pooled(series, pairs, how="common"):
    """Equal-capital pooled daily net of the pair-books: the mean over pairs on the days every pair is booked
    ("common"), or over the pairs booked that day ("available")."""
    w = pd.concat({f"{a}>{b}": series[(a, b)].set_index("date")["net1_bp"] for a, b in pairs}, axis=1).sort_index()
    if how == "common":
        w = w.dropna()
    return w.mean(axis=1), w


def n_eff(w):
    """(mean pairwise correlation, N/(1 + (N - 1) rho), variance ratio mean(var_i)/var(pool)) of the columns of w on
    their common days, daily and on weekly sums."""
    w = w.dropna()
    out = {}
    for lab, z in (("daily", w), ("weekly", w.groupby(np.arange(len(w)) // 7).sum())):
        N = z.shape[1]
        cm = z.corr().to_numpy()
        rho = float(cm[np.triu_indices(N, 1)].mean()) if N > 1 else math.nan
        out[f"{lab}_mean_corr"] = rho
        out[f"{lab}_neff_formula"] = N / (1 + (N - 1) * rho) if N > 1 else 1.0
        out[f"{lab}_neff_var"] = float(z.var().mean() / z.mean(axis=1).var())
    lr = [anytime_v2.long_run_sd(w[c].to_numpy()) ** 2 for c in w]
    out["lr_neff_var"] = float(np.mean(lr) / anytime_v2.long_run_sd(w.mean(axis=1).to_numpy()) ** 2)
    out["pairs"] = int(w.shape[1])
    out["common_days"] = int(len(w))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "experiments" / "a_carrypool_fwd" / "power"))
    ap.add_argument("--paths", type=int, default=400)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--measured-costs", action="store_true",
                    help="optimistic sensitivity: Kraken and Hyperliquid at R510's measured walks (18 / 7.6 bp per leg-side) without the taker fee, as if both legs were filled as maker at zero fee")
    a = ap.parse_args()
    if a.measured_costs:
        COSTS.update(kraken=18.0, hyperliquid=7.6)   # optimistic: R510's measured walk, taker fee dropped
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    venues = LONG_ZERO + SHORT_FLOOR
    data, t0, nd = load(venues)
    _DATA.update(data=data, t0=t0, nd=nd)
    pairs = [(lo, hi) for lo in LONG_ZERO for hi in SHORT_FLOOR]
    series, infos = {}, []
    with ProcessPoolExecutor(a.workers) as ex:
        for pair, s, info in ex.map(run_pair, pairs):
            if s is None:
                infos.append({"long": pair[0], "short": pair[1], "coins": 0, "days": 0})
                continue
            series[pair] = s
            info.update(mean_net1_bp=float(s.net1_bp.mean()), mean_net2_bp=float(s.net2_bp.mean()),
                        mean_net3_bp=float(s.net3_bp.mean()), mean_funding_bp=float(s.funding_bp.mean()),
                        sd_net1_bp=float(s.net1_bp.std(ddof=1)),
                        nw_t_net1=float(s.net1_bp.mean() / (anytime_v2.long_run_sd(s.net1_bp.to_numpy())
                                                            / math.sqrt(len(s)))),
                        mean_held=float(s.held.mean()), eea=pair[0] in EEA and pair[1] in EEA)
            infos.append(info)
    info = pd.DataFrame(infos)
    info.to_csv(out / "pairs.csv", index=False, float_format="%.6g")
    allrows = pd.concat([s.assign(pair=f"{p[0]}>{p[1]}") for p, s in series.items()])
    allrows[["pair", "date", "held", "funding_bp", "gross_bp", "net1_bp", "net2_bp", "net3_bp"]].to_csv(
        out / "pair_daily.csv.gz", index=False, float_format="%.5g")
    usable = [p for p, s in series.items() if len(s) >= MIN_DAYS and s.held.mean() >= 1.0]
    books = {"eea": [p for p in usable if p[0] in EEA and p[1] in EEA], "all": usable,
             "eea_fwd": [p for p in FWD_PAIRS if p in usable],
             "ref_kraken_hl": [p for p in [("kraken", "hyperliquid")] if p in usable]}
    summary = {"cut_utc": "2026-10-22T00:00:00Z", "t0": T0, "rule": {"lookback": L, "threshold": TH, "slots": K,
               "corr": CORR, "stale_days": xfund_v3.STALE_DAYS, "gap_tol": xfund_v3.GAP_TOL,
               "blowout": xfund_v3.BLOWOUT}, "costs_leg_side_bp_1x": COSTS, "cash_bp": CASH_BP, "bar_bp": BAR_BP,
               "min_days": MIN_DAYS, "books": {}}
    for name, ps in books.items():
        for how in ("common", "available"):
            x, w = pooled(series, ps, how)
            if len(x) < 60:
                continue
            key = f"{name}_{how}"
            res = book_power(x.to_numpy(), key, a.paths, 7)
            res["pairs"] = [f"{p[0]}>{p[1]}" for p in ps]
            res["first_day"], res["last_day"] = str(x.index.min()), str(x.index.max())
            for m in (2, 3):
                xm, _ = pooled({p: series[p].assign(net1_bp=series[p][f"net{m}_bp"]) for p in ps}, ps, how)
                res[f"mean_net{m}_bp"] = float(xm.mean())
            res.update(n_eff(w))
            w.corr().to_csv(out / f"corr_{key}.csv", float_format="%.3f")
            x.rename("net1_bp").to_csv(out / f"pooled_{key}.csv", float_format="%.5g")
            summary["books"][key] = res
            print(json.dumps({k: v for k, v in res.items() if k != "pairs"}, default=str))
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(info.to_string())


if __name__ == "__main__":
    main()
