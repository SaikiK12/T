"""x_sizing_v2 (R928): R871's account-path method (scripts/run_x_sizing.py, copied, CPPI and G3 left out) on all 297
seen days with real hourly prices on every day. R871 filled its hourly candles backwards (ffill().bfill(), lines 128
and 131 of scripts/run_x_sizing.py), so its accounts did not move on the 175 days before 2026-06-01 (ALLOCATOR4).
Here a held coin-hour without a price raises PriceGap; nothing is filled backwards.

    OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_sizing_v2.py calib   # pre-freeze, 2026-06..09 only
    OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_sizing_v2.py power   # pre-freeze, 2026-06..09 only
    OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_sizing_v2.py run     # verifies the PREREG first

Prices (experiments/x_sizing_v2/PREREG.md):
- Kraken account: 1h MARK closes (Kraken liquidates on the mark). Candle starts <= 2025-12-16 23:00 from KRAKENHIST
  (data/kraken_hist_20261223, 92 contracts) or this lane's fetch (data/sizing2_candles_20261223/kraken_mark_1h, the 12
  other coins held on 2025-12-08..16); from 2025-12-17 00:00 INDEXGAP (data/index_gap_20261223). The JSON files hold
  no candle at or after 2026-10-01 (their provenance); the loader raises if one appears, it never drops one.
- Hyperliquid account: 1h TRADE closes from 2026-06-01 00:00 (data/tail_evt_20261222/hl_1h, parquet read with a
  pyarrow filter t < 2026-10-01). Before that Hyperliquid serves no 1h candle (5,000-candle limit), so its 4h trade
  closes (data/sizing2_candles_20261223/hl_4h) are anchors every 4 hours and the hours between follow PREREG's
  frozen fill (anchored: Kraken's hourly mark times the Hyperliquid/Kraken basis, log-linear between anchors).
  After Hyperliquid's last candle of a coin (CHILLGUY, MEW stop in May 2026 while R508 still holds them), Kraken's
  mark times the last basis stands in (R871's stand-in rule for a coin without Hyperliquid data).
"""
import csv
import datetime as dt
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import carry_sizing as cs  # noqa: E402
from lab import prereg, tail_evt  # noqa: E402
from lab import rebalance as rb  # noqa: E402

LANE = ROOT / "experiments" / "x_sizing_v2"
RES = LANE / "results"
V1 = ROOT / "experiments" / "x_sizing_v1" / "results"
XF = ROOT / "experiments" / "xfund_eea_v1"
TEVT = ROOT / "data" / "tail_evt_20261222"
IGAP = ROOT / "data" / "index_gap_20261223" / "kraken_mark_1h"
KHIST = ROOT / "data" / "kraken_hist_20261223" / "kraken_mark_1h"
OWN = ROOT / "data" / "sizing2_candles_20261223"
TRANSFERS = ROOT / "research" / "allocator" / "transfer_costs.json"
CUT = "2026-10-01"
CUT_MS = 1790812800000                     # 2026-10-01T00:00:00Z
DAY_MS, HOUR_MS = 86_400_000, 3_600_000
JUNE_MS = 1780272000000                    # 2026-06-01T00:00:00Z, first candle start of tail_evt hl_1h
SEAM_MS = 1765929600000                    # 2025-12-17T00:00:00Z, first candle start of INDEXGAP
MM_K, MM_H = 0.05, 0.1667                  # research/allocator/population.csv CARRY_KHL mm_long / mm_short
COSTS = {"1x": 7e-4, "2x": 14e-4, "3x": 21e-4}
SLOTS = 20
SEED = 20261223
POST_BP = 1.69                             # R871's primary level (research/allocator/2026-12-23.md posterior)
V4_BP = 1.33                               # docs/reviews/allocator_v4_20261223.md:58 forward-year mean, decay mixture
EURUSD = 1.0706638097763062                # research/allocator/external_rates.json eurusd.last_close
FEE_USD = 1.0
STAKE_EUR = 10000.0
LEVELS = (1.0, 1.5, 2.0, 3.0)
HL_FILL = "anchored"                       # PREREG: frozen after the 2026-06..09 calibration (calibration.json)
CAL_FROM = "2026-06-02"                    # calibration days: the first whose base close (06-01 23:00) is 1h data


class PriceGap(ValueError):
    """A held coin has no price at an hour its account path needs."""


# ---------------------------------------------------------------- data (read before the cut only)

def read_daily():
    rows = []
    with open(XF / "results" / "daily.csv", newline="") as fh:
        r = csv.reader(fh)
        h = next(r)
        ix = {k: h.index(k) for k in ("day", "date", "gross", "funding", "legs", "held")}
        for row in r:
            if row[ix["date"]] >= CUT:
                break                               # sorted by date: nothing past the cut is parsed
            rows.append({"day": int(row[ix["day"]]), "date": row[ix["date"]], "gross": float(row[ix["gross"]]),
                         "funding": float(row[ix["funding"]]), "legs": float(row[ix["legs"]]),
                         "held": int(row[ix["held"]])})
    assert rows and rows[-1]["date"] < CUT
    return rows


def read_trades(day2date):
    out = []
    with open(XF / "results" / "trades.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            e = int(row["entry_day"])
            if e not in day2date:
                continue
            x = int(float(row["exit_day"])) if row["exit_day"] not in ("", "None", "nan") else None
            closed = x is not None and x in day2date
            out.append({"coin": row["coin"], "long": row["long"], "short": row["short"], "entry_day": e,
                        "exit_day": x if closed else None, "closed": closed})
    return out


def symbols():
    with open(XF / "symbols.csv", newline="") as fh:
        return {r["key"]: (r["kraken"], r["hyperliquid"]) for r in csv.DictReader(fh)}


def kraken_json(path):
    """{candle start ms: close} of a Kraken charts file; raises if it holds a candle at or after the cut."""
    if not path.exists():
        return {}
    out = {}
    for c in json.loads(path.read_text())["candles"]:
        t = int(c["time"])
        if t >= CUT_MS:
            raise RuntimeError(f"{path}: candle at or after 2026-10-01 in a pre-cut file")
        out[t] = float(c["close"])
    return out


def kraken_mark(symbol):
    a = kraken_json(KHIST / f"{symbol}.json")
    a.update(kraken_json(OWN / "kraken_mark_1h" / f"{symbol}.json"))
    a = {t: v for t, v in a.items() if t < SEAM_MS}           # the two pre-seam sources cover the same hours
    a.update({t: v for t, v in kraken_json(IGAP / f"{symbol}.json").items() if t >= SEAM_MS})
    return a


def hl_1h(coin):
    p = TEVT / "hl_1h" / f"{coin}.parquet"
    if not p.exists():
        return {}
    t = pq.read_table(p, columns=["t", "close"], filters=[("t", ">=", JUNE_MS), ("t", "<", CUT_MS)]).to_pandas()
    assert t.empty or t.t.max() < CUT_MS
    t = t[t.close > 0].drop_duplicates("t")
    return dict(zip(t.t.astype(int), t.close.astype(float)))


def hl_4h_anchors(coin):
    """{1h-grid candle start ms: close} at the 4h boundaries: a 4h candle starting T closes at T + 4h, the close of
    the 1h candle starting T + 3h."""
    p = OWN / "hl_4h" / f"{coin}.json"
    if not p.exists():
        return {}
    out = {}
    for c in json.loads(p.read_text()):
        t = int(c["t"])
        if t + 4 * HOUR_MS > JUNE_MS:
            raise RuntimeError(f"{p}: 4h candle closing after 2026-06-01")
        if float(c["c"]) > 0:
            out[t + 3 * HOUR_MS] = float(c["c"])
    return out


def on_grid(d, grid):
    a = np.full(len(grid), np.nan)
    pos = {int(t): i for i, t in enumerate(grid)}
    for t, v in d.items():
        i = pos.get(int(t))
        if i is not None:
            a[i] = v
    return a


def fill_between(anchor, K, method, hi=None):
    """Hourly Hyperliquid prices from anchor closes (NaN off the anchors) on positions [0, hi). 'anchored': K times
    the anchor basis H/K, log-linear in time between anchors; 'step': the last anchor's close (what a 4h close series
    shows hourly). After the last anchor: K times the last basis (stand-in, both methods). Before the first anchor:
    left NaN (a held coin there raises PriceGap)."""
    hi = len(anchor) if hi is None else hi
    out = np.full(len(anchor), np.nan)
    idx = np.flatnonzero(np.isfinite(anchor[:hi]))
    if not idx.size:
        return out
    with np.errstate(invalid="ignore", divide="ignore"):
        lb = np.log(anchor[idx] / K[idx])
    pos = np.arange(idx[0], hi)
    if method == "anchored":
        b = np.interp(pos, idx, lb)              # flat (= the last basis) after the last anchor
        out[pos] = K[pos] * np.exp(b)
    elif method == "step":
        j = np.searchsorted(idx, pos, side="right") - 1
        out[pos] = anchor[idx[j]]
        last = pos > idx[-1]
        out[pos[last]] = K[pos[last]] * math.exp(lb[-1])
    else:
        raise ValueError(method)
    out[idx] = anchor[idx]
    return out


# ---------------------------------------------------------------- account paths

def price_grid(daily):
    d0 = dt.datetime.fromisoformat(daily[0]["date"]).replace(tzinfo=dt.timezone.utc)
    t0 = int(d0.timestamp() * 1000) - HOUR_MS
    return np.arange(t0, CUT_MS, HOUR_MS)


def series(coins, sym, grid, hl_fill=HL_FILL, pseudo_from=None):
    """K, H arrays on the grid. pseudo_from (calibration only): from that ms on, Hyperliquid's 1h closes are thinned
    to the 4h boundaries and refilled with hl_fill, to measure what the fill loses where the truth is known."""
    K, H, src = {}, {}, {}
    j0 = int(np.searchsorted(grid, JUNE_MS))
    for c in coins:
        kr, hl = sym[c]
        k = on_grid(kraken_mark(kr), grid)
        h1 = on_grid(hl_1h(hl), grid)
        if pseudo_from is not None:
            jp = int(np.searchsorted(grid, pseudo_from))
            anc = np.full(len(grid), np.nan)
            sel = np.arange(jp, len(grid))
            sel = sel[((grid[sel] + HOUR_MS) % (4 * HOUR_MS)) == 0]
            anc[sel] = h1[sel]
            h = h1.copy()
            if hl_fill != "1h":
                f = fill_between(anc, k, hl_fill)
                h[jp:] = f[jp:]
        else:
            anc = on_grid(hl_4h_anchors(hl), grid)
            pre = fill_between(anc, k, hl_fill, hi=j0)
            h = np.where(np.arange(len(grid)) < j0, pre, h1)
            if np.isfinite(anc[:j0]).any():
                last = int(np.flatnonzero(np.isfinite(anc[:j0]))[-1])
                src[c] = {"hl_last_4h_anchor": int(grid[last]) + HOUR_MS}
        K[c], H[c] = k, h
    return K, H, src


def account_paths(daily, trades, K, H, rows=None, one_direction=False):
    """R871's daily (R, X) of the Kraken and Hyperliquid accounts per unit of each account's gross notional (1/20 a
    slot) from hourly closes relative to the previous 24:00 UTC close; X = max(0, -min over the day's 24 closes).
    rows: the daily indices to build (default all). A held coin with a NaN price in the day's 25 closes raises."""
    rows = range(len(daily)) if rows is None else rows
    out = {"R_k": [], "X_k": [], "R_h": [], "X_h": [], "n_long_k": [], "n_open": [], "price_pair": []}
    for i in rows:
        row = daily[i]
        d = row["day"]
        held = [(t["coin"], +1 if (one_direction or t["long"] == "kraken") else -1) for t in trades
                if t["entry_day"] <= d and (t["exit_day"] is None or d < t["exit_day"])]
        base = i * 24                                    # grid[base] = close at 00:00 of the row's date
        vk, vh = np.zeros(24), np.zeros(24)
        for c, s in held:
            kk, hh = K[c][base: base + 25], H[c][base: base + 25]
            if not (np.isfinite(kk).all() and np.isfinite(hh).all()):
                raise PriceGap(f"{c} on {row['date']}: kraken {int(np.isfinite(kk).sum())}/25, "
                               f"hyperliquid {int(np.isfinite(hh).sum())}/25 closes")
            vk += s * (kk[1:] / kk[0] - 1.0) / SLOTS
            vh += -s * (hh[1:] / hh[0] - 1.0) / SLOTS
        out["R_k"].append(vk[-1]), out["R_h"].append(vh[-1])
        out["X_k"].append(max(0.0, -vk.min())), out["X_h"].append(max(0.0, -vh.min()))
        out["n_long_k"].append(sum(1 for _, s in held if s > 0)), out["n_open"].append(len(held))
        out["price_pair"].append(vk[-1] + vh[-1])
    return {k: np.array(v, float) for k, v in out.items()}


# ---------------------------------------------------------------- tails, band rule, Kelly (R871's code)

def cond_tail(R, X):
    """R871's cond_tail: AR(1)-GARCH(1,1) on the account's daily return, GPD on w = (X + mu_t) / sigma_t (frac
    0.10); p(x) = mean_t P(X_t >= x). Unconditional TailModel on X if the GARCH fit fails."""
    try:
        g = tail_evt.fit_garch(R)
        mu, s2, _, _, _ = tail_evt.garch_filter(R, (g["mu"], g["phi"], g["omega"], g["a"], g["b"]))
        sig = np.sqrt(np.maximum(s2, 1e-16))
        w = (X[1:] + mu) / sig
        ok = bool(g["ok"]) and np.isfinite(w).all()
    except Exception:  # noqa: BLE001  (the PREREG fallback)
        ok = False
    if not ok:
        tm = tail_evt.TailModel(X, frac=0.10)
        return (lambda x: float(tm.sf(np.array([x]))[0])), {"kind": "unconditional", "xi": tm.xi, "beta": tm.beta,
                                                             "u": tm.u}
    tm = tail_evt.TailModel(w, frac=0.10)
    p = lambda x: float(np.mean(tm.sf((x + mu) / sig)))  # noqa: E731
    return p, {"kind": "conditional", "garch": {k: g[k] for k in ("mu", "phi", "omega", "a", "b", "ok")},
               "xi": tm.xi, "beta": tm.beta, "u": tm.u, "k": tm.k, "n": tm.n}


def liq_dist(f):
    e_k, e_h = rb.centre_split(1.0, f / 2.0, MM_K, MM_H)
    return rb.distance(e_k, f / 2.0, MM_K, -1), rb.distance(e_h, f / 2.0, MM_H, -1)


def tail_block(R_k, X_k, R_h, X_h):
    p_k, fk = cond_tail(R_k, X_k)
    p_h, fh = cond_tail(R_h, X_h)
    return {"p": (p_k, p_h), "fit": {"kraken": fk, "hl": fh}, "days": int(len(R_k)),
            "x99": {"kraken": float(np.quantile(X_k, 0.99)), "hl": float(np.quantile(X_h, 0.99))},
            "xmax": {"kraken": float(X_k.max()), "hl": float(X_h.max())},
            "sd_R": {"kraken": float(R_k.std()), "hl": float(R_h.std())},
            "zero_days": int(np.sum((R_k == 0) & (R_h == 0))),
            "p_liq_per_year": {str(f): {"kraken": 365 * p_k(liq_dist(f)[0]), "hl": 365 * p_h(liq_dist(f)[1])}
                               for f in LEVELS}}


def band_block(R_k, X_k, R_h, X_h, side_k=-1):
    fixed = FEE_USD / (STAKE_EUR * EURUSD)
    out = []
    for L in LEVELS:
        o = cs.replay_mixed(R_k, X_k, R_h, X_h, L, MM_K, MM_H, fixed=fixed, side_k=side_k)
        out.append({"L": L, "transfers_per_year": 365 * o["transfers"] / len(R_k), "transfers": o["transfers"],
                    "liq": o["liq"], "near_days": o["near"], "closest": o["closest"],
                    "fee_bp_day": 1e4 * o["cost"] / len(R_k)})
    return out


def kelly(x, p_k, p_h, label, scale=1.0):
    """R871's T3: X with its left tail below the 10th percentile spliced with GPD draws, per-side liquidation jumps
    with probability scale x p_side(d_side(f)) a day; f* on [0, 3] (grid 0.01), 200,000 draws, seed 20261223."""
    f_grid = np.round(np.arange(0.0, 3.0001, 0.01), 2)
    tm = tail_evt.TailModel(-x, frac=0.10)
    g = np.random.default_rng(SEED)
    draws = -tm.smooth(-x[g.integers(0, len(x), 200_000)], g)
    uk, uh = g.random(len(draws)), g.random(len(draws))

    def jumps(f, uk=uk, uh=uh):
        if f <= 0:
            return 0.0
        dk, dh = liq_dist(f)
        return ((uk < scale * p_k(dk)) * cs.liq_loss(f, MM_K, dk) + (uh < scale * p_h(dh)) * cs.liq_loss(f, MM_H, dh))
    fs, gs = cs.kelly_exact(draws, f_grid, jumps=jumps)
    f0, _ = cs.kelly_exact(x, f_grid)
    curve = cs.kelly_curve(draws, f_grid, jumps=jumps)
    curve0 = cs.kelly_curve(draws, f_grid)
    return {"level": label, "mean_bp_day": 1e4 * float(x.mean()), "sd_bp_day": 1e4 * float(x.std()),
            "f_star": fs, "half_kelly": fs / 2, "growth_bp_day_at_f_star": 1e4 * gs, "f_star_empirical_only": f0,
            "mu_over_var": cs.mu_over_var(x), "jump_scale": scale,
            "growth_bp_day_at": {str(f): 1e4 * float(curve[int(round(f * 100))]) for f in LEVELS},
            "jump_cost_bp_day_at": {str(f): 1e4 * float(curve0[int(round(f * 100))] - curve[int(round(f * 100))])
                                    for f in LEVELS},
            "gpd_left": {"xi": tm.xi, "beta": tm.beta, "u": tm.u}}


def t1_verdict(half):
    """PREREG T1: HOLD if f*/2 >= 1.45 (R871's 1.50 less the draw-noise band at the 3x cap), LOWER otherwise."""
    return "HOLD" if half >= 1.45 - 1e-12 else "LOWER"


def levels(daily):
    gross = np.array([r["gross"] for r in daily])
    legs = np.array([r["legs"] for r in daily])
    r2 = cs.book_return(gross, legs, 1.0, COSTS["2x"])
    return {"posterior": r2 - r2.mean() + POST_BP * 1e-4, "v4_posterior": r2 - r2.mean() + V4_BP * 1e-4,
            "in_sample": r2}


def strip(t):
    return {k: v for k, v in t.items() if k != "p"}


def v1_accounts():
    """R871's committed accounts_daily.csv (streamed, stops at the cut): its 297 rows and the 122 priced ones."""
    rows = []
    with open(V1 / "accounts_daily.csv", newline="") as fh:
        rd = csv.DictReader(fh)
        for r in rd:
            if r["date"] >= CUT:
                break
            rows.append([float(r[k]) for k in ("R_kraken", "X_kraken", "R_hl", "X_hl")] + [r["date"]])
    a = np.array([r[:4] for r in rows], float)
    dates = [r[4] for r in rows]
    return a, dates


# ---------------------------------------------------------------- modes

def setup():
    daily = read_daily()
    day2date = {r["day"]: r["date"] for r in daily}
    trades = read_trades(day2date)
    assert len(daily) == 297 and all(b["day"] - a["day"] == 1 for a, b in zip(daily, daily[1:]))
    return daily, trades, symbols(), price_grid(daily)


def calib():
    """Pre-freeze: on the 121 days 2026-06-02..09-30 (already priced, R871 / allocator v4), what each Hyperliquid
    fill loses against the true 1h closes, and the Kraken mark against R871's Kraken trade closes. No price before
    2026-06-01 enters any number (the Kraken mark files are parsed whole; only the rows' 25 closes are used)."""
    daily, trades, sym, grid = setup()
    i0 = next(i for i, r in enumerate(daily) if r["date"] >= CAL_FROM)
    rows = list(range(i0, len(daily)))
    coins = sorted({t["coin"] for t in trades for i in rows if t["entry_day"] <= daily[i]["day"]
                    and (t["exit_day"] is None or daily[i]["day"] < t["exit_day"])})
    jp = JUNE_MS                                         # no close before 2026-06-01 00:00 is read here
    out = {"window": [daily[i0]["date"], daily[-1]["date"]], "days": len(rows), "coins": len(coins), "fills": {}}
    paths = {}
    for fill in ("1h", "anchored", "step"):
        K, H, _ = series(coins, sym, grid, hl_fill=fill, pseudo_from=jp)
        a = account_paths(daily, trades, K, H, rows=rows)
        paths[fill] = a
        tb = tail_block(a["R_k"], a["X_k"], a["R_h"], a["X_h"])
        out["fills"][fill] = {"x99_hl": float(np.quantile(a["X_h"], 0.99)), "xmean_hl": float(a["X_h"].mean()),
                              "xmax_hl": float(a["X_h"].max()), "sd_R_hl": float(a["R_h"].std()),
                              "p_liq_per_year_hl": {f: v["hl"] for f, v in tb["p_liq_per_year"].items()}}
    for fill in ("anchored", "step"):
        t, f = paths["1h"]["X_h"], paths[fill]["X_h"]
        out["fills"][fill].update(corr_X_hl=float(np.corrcoef(t, f)[0, 1]),
                                  log_ratio_x99=float(np.log(out["fills"][fill]["x99_hl"] / out["fills"]["1h"]["x99_hl"])),
                                  log_ratio_xmean=float(np.log(f.mean() / t.mean())),
                                  max_abs_dR=float(np.abs(paths["1h"]["R_h"] - paths[fill]["R_h"]).max()))
    best = min(("anchored", "step"), key=lambda m: (abs(out["fills"][m]["log_ratio_x99"]), m != "anchored"))
    out["rule"] = "choose the fill with the smaller |log(x99 fill / x99 1h)| on these days; tie -> anchored"
    out["chosen"] = best
    # Kraken: mark (this lane) against R871's trade closes (data/tail_evt_20261222/kraken_trade_1h) on the same days
    Kt = {}
    for c in coins:
        t = pq.read_table(TEVT / "kraken_trade_1h" / f"{sym[c][0]}.parquet", columns=["t", "close"],
                          filters=[("t", ">=", jp), ("t", "<", CUT_MS)]).to_pandas()
        Kt[c] = on_grid(dict(zip(t.t.astype(int), t.close.astype(float))), grid)
    a_t = account_paths(daily, trades, Kt, Kt, rows=rows)
    m = paths["1h"]
    out["kraken_mark_vs_trade"] = {"x99_mark": float(np.quantile(m["X_k"], 0.99)),
                                   "x99_trade": float(np.quantile(a_t["X_k"], 0.99)),
                                   "corr_X": float(np.corrcoef(m["X_k"], a_t["X_k"])[0, 1]),
                                   "corr_R": float(np.corrcoef(m["R_k"], a_t["R_k"])[0, 1])}
    # seam of this lane's 12 Kraken files with INDEXGAP (price continuity only; no account statistic)
    seam = []
    for p in sorted((OWN / "kraken_mark_1h").glob("*.json")):
        last = kraken_json(p)
        g = json.loads((IGAP / p.name).read_text())["candles"][0]
        seam.append(abs(math.log(float(g["open"]) / last[max(last)])) * 1e4)
    out["kraken_seam_bp"] = {"n": len(seam), "max": max(seam), "median": float(np.median(seam))}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "calibration.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def power():
    """Pre-freeze: how far the per-day liquidation probabilities would have to rise for T1 to flip. Kelly at the
    posterior level (R871's book returns, known) with the tails fitted on the already-priced days (this lane's
    prices, true 1h, 121 days from 2026-06-02), jump probabilities scaled by m."""
    daily, trades, sym, grid = setup()
    i0 = next(i for i, r in enumerate(daily) if r["date"] >= CAL_FROM)
    rows = list(range(i0, len(daily)))
    coins = sorted({t["coin"] for t in trades for i in rows if t["entry_day"] <= daily[i]["day"]
                    and (t["exit_day"] is None or daily[i]["day"] < t["exit_day"])})
    K, H, _ = series(coins, sym, grid, hl_fill="1h", pseudo_from=JUNE_MS)
    a = account_paths(daily, trades, K, H, rows=rows)
    tb = tail_block(a["R_k"], a["X_k"], a["R_h"], a["X_h"])
    p_k, p_h = tb["p"]
    x = levels(daily)["posterior"]
    out = {"basis": "tails on 2026-06-02..09-30 (121 days, Kraken mark, HL 1h); posterior level 1.69 bp/day",
           "p_liq_per_year_122": tb["p_liq_per_year"], "scan": []}
    for m in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1, 2, 3, 5):
        k = kelly(x, p_k, p_h, "posterior", scale=m)
        out["scan"].append({"m": m, "f_star": k["f_star"], "half_kelly": k["half_kelly"],
                            "jump_cost_bp_day_at_3x": k["jump_cost_bp_day_at"]["3.0"],
                            "p_liq_hl_per_year_3x": m * tb["p_liq_per_year"]["3.0"]["hl"],
                            "p_liq_k_per_year_3x": m * tb["p_liq_per_year"]["3.0"]["kraken"]})
    flips = [s for s in out["scan"] if s["half_kelly"] < 1.5]
    out["smallest_m_flipping_T1"] = min(s["m"] for s in flips) if flips else None
    out["hl_p_liq_per_year_3x_at_flip"] = min(s["p_liq_hl_per_year_3x"] for s in flips) if flips else None
    (LANE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def summarize(a, days):
    tb = tail_block(a["R_k"], a["X_k"], a["R_h"], a["X_h"])
    return tb, {"tails": strip(tb), "band": band_block(a["R_k"], a["X_k"], a["R_h"], a["X_h"]), "days": days}


def run():
    prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    daily, trades, sym, grid = setup()
    coins = sorted({t["coin"] for t in trades})
    n = len(daily)
    dates = [r["date"] for r in daily]
    i0 = dates.index("2026-06-01")
    i17 = dates.index("2025-12-17")
    summ = {"window": [dates[0], dates[-1]], "days": n, "trades_entered": len(trades), "hl_fill": HL_FILL}

    K, H, src = series(coins, sym, grid)
    acc = account_paths(daily, trades, K, H)
    one = account_paths(daily, trades, K, H, one_direction=True)
    gross = np.array([r["gross"] for r in daily])
    fund = np.array([r["funding"] for r in daily])
    pp = (gross - fund) / SLOTS
    summ["hl_last_4h_anchor"] = {c: v["hl_last_4h_anchor"] for c, v in src.items()
                                 if v["hl_last_4h_anchor"] < JUNE_MS}
    summ["zero_days"] = int(np.sum((acc["R_k"] == 0) & (acc["R_h"] == 0)))
    summ["data_check_price_part"] = {
        w: {"corr": float(np.corrcoef(acc["price_pair"][s], pp[s])[0, 1]),
            "mean_bp": [1e4 * float(acc["price_pair"][s].mean()), 1e4 * float(pp[s].mean())]}
        for w, s in (("297", slice(0, n)), ("175_new", slice(0, i0)), ("122", slice(i0, n)))}
    # second source for the Hyperliquid anchors: their basis to Kraken's mark at the same instants
    bas = []
    for c in coins:
        anc = on_grid(hl_4h_anchors(sym[c][1]), grid)
        j = np.flatnonzero(np.isfinite(anc) & np.isfinite(K[c]))
        if j.size:
            bas.append((c, float(np.median(np.abs(np.log(anc[j] / K[c][j])))) * 1e4, int(j.size)))
    summ["data_check_hl4h_vs_kraken_mark_bp"] = {"coins": len(bas), "median_of_medians": float(np.median(
        [b[1] for b in bas])), "max_median": max(b[1] for b in bas), "worst": sorted(bas, key=lambda b: -b[1])[:5]}

    # ---- T2: windows side by side ----
    v1a, v1d = v1_accounts()
    v1i = v4_first = int(np.flatnonzero((v1a[:, 0] != 0) | (v1a[:, 2] != 0))[0])
    win = {"v2_297": slice(0, n), "v2_122": slice(i0, n), "v2_175_new": slice(0, i0), "v2_288_from_1217": slice(i17, n)}
    t2, tails = {}, {}
    for w, s in win.items():
        a = {k: v[s] for k, v in acc.items()}
        tails[w], t2[w] = summarize(a, [dates[s][0], dates[s][-1]])
    for w, s in (("v1_297_zero_filled", slice(0, n)), ("v1_122_priced", slice(v1i, n))):
        a = {"R_k": v1a[s, 0], "X_k": v1a[s, 1], "R_h": v1a[s, 2], "X_h": v1a[s, 3]}
        tails[w], t2[w] = summarize(a, [v1d[s][0], v1d[s][-1]])
    od = {"R_k": one["R_k"], "X_k": one["X_k"], "R_h": one["R_h"], "X_h": one["X_h"]}
    tb1 = tail_block(od["R_k"], od["X_k"], od["R_h"], od["X_h"])
    t2["v2_297_one_direction"] = {"tails": strip(tb1), "band": band_block(od["R_k"], od["X_k"], od["R_h"], od["X_h"],
                                                                         side_k=+1)}
    summ["v1_first_priced_row"] = v4_first
    summ["T2"] = t2
    summ["liq_distance"] = {str(f): liq_dist(f) for f in LEVELS}

    # ---- T1: exact Kelly on 297 priced days (primary: R871's posterior level, R871's per-account tails) ----
    lv = levels(daily)
    p_k, p_h = tails["v2_297"]["p"]
    t1 = {"primary": kelly(lv["posterior"], p_k, p_h, "posterior")}
    t1["primary"]["verdict"] = t1_verdict(t1["primary"]["half_kelly"])
    t1["r871_rule"] = "CAP" if t1["primary"]["half_kelly"] < 2.0 else "SUPPORT"
    t1["secondary"] = {lab: kelly(lv[lab], p_k, p_h, lab) for lab in ("in_sample", "v4_posterior")}
    t1["sensitivity"] = {}
    for w in ("v2_122", "v2_288_from_1217", "v1_122_priced", "v1_297_zero_filled"):
        q_k, q_h = tails[w]["p"]
        t1["sensitivity"][w] = kelly(lv["posterior"], q_k, q_h, "posterior")
    # other Hyperliquid fill before June
    K2, H2, _ = series(coins, sym, grid, hl_fill="step" if HL_FILL == "anchored" else "anchored")
    alt = account_paths(daily, trades, K2, H2)
    tb_alt = tail_block(alt["R_k"], alt["X_k"], alt["R_h"], alt["X_h"])
    t1["sensitivity"]["other_hl_fill"] = kelly(lv["posterior"], *tb_alt["p"], "posterior")
    t2["v2_297_other_hl_fill"] = {"tails": strip(tb_alt), "band": band_block(alt["R_k"], alt["X_k"], alt["R_h"],
                                                                            alt["X_h"])}
    summ["T1"] = t1

    # ---- write the accounts file (allocator v4's netted-tail input) ----
    path = RES / "accounts_daily.csv"
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "R_kraken", "X_kraken", "R_hl", "X_hl", "kraken_longs", "open", "R1_kraken", "X1_kraken",
                    "R1_hl", "X1_hl", "hl_4h_anchored"])
        for i, r in enumerate(daily):
            w.writerow([r["date"]] + [f"{v:.8g}" for v in (acc["R_k"][i], acc["X_k"][i], acc["R_h"][i], acc["X_h"][i])]
                       + [int(acc["n_long_k"][i]), int(acc["n_open"][i])]
                       + [f"{v:.8g}" for v in (one["R_k"][i], one["X_k"][i], one["R_h"][i], one["X_h"][i])]
                       + [int(i < i0)])

    # ---- T3 (label): allocator v4's netted-tail fit (scripts/allocate.py netted_priced, read-only) on this file ----
    spec = importlib.util.spec_from_file_location("allocate_ro", ROOT / "scripts" / "allocate.py")
    al = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(al)
    t3 = {}
    for label, p in (("v2_297", path), ("v1_122_priced", V1 / "accounts_daily.csv")):
        o = al.netted_priced(p)
        t3[label] = {k: o[k] for k in ("window", "days", "zero_filled_days_dropped", "fit_kind", "x99", "fit",
                                       "p_liq_per_year")}
        if label == "v2_297":
            q_k = lambda x, o=o: float(np.interp(x, o["x"], o["f_kraken"]))  # noqa: E731
            q_h = lambda x, o=o: float(np.interp(x, o["x"], o["f_hl"]))  # noqa: E731
            t1["sensitivity"]["pooled_tail_v4"] = kelly(lv["posterior"], q_k, q_h, "posterior")
    summ["T3"] = t3
    for v in t1["sensitivity"].values():
        v["verdict"] = t1_verdict(v["half_kelly"])
    (RES / "summary.json").write_text(json.dumps(summ, indent=1, default=float) + "\n")
    print(json.dumps({"T1": {k: (v if k != "sensitivity" else {kk: (vv["f_star"], vv["half_kelly"])
                                                               for kk, vv in v.items()})
                             for k, v in t1.items()},
                      "T2": {w: {"x99": v["tails"]["x99"], "p_liq": v["tails"]["p_liq_per_year"]["2.0"],
                                 "band": [(b["L"], b["transfers_per_year"], b["near_days"], b["liq"]) for b in v["band"]]}
                             for w, v in t2.items()},
                      "T3": {k: (v["fit"], v["p_liq_per_year"]) for k, v in t3.items()},
                      "checks": [summ["data_check_price_part"], summ["data_check_hl4h_vs_kraken_mark_bp"],
                                 summ["zero_days"], summ["hl_last_4h_anchor"]]}, indent=1, default=float))


if __name__ == "__main__":
    {"calib": calib, "power": power, "run": run}[sys.argv[1]]()
