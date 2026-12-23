"""x_onetrade_fwd_v1 (R922): One Trading-long / Hyperliquid-short carry on rows nobody has seen (ONETRADE, 2026-12-23).

M1278 (EUPERPS R878 gate 0, seen rows < 2026-10-01): One Trading's five-year dated futures with funding sat -6.13 bp/day
under Hyperliquid's perps (NW t -6.97, 10 of 10 coins) and R275's book (K 3) netted +2.92 bp/day of capital at 2x over
233 days. The other session's R566 read One Trading's rows of 2026-10-01..12-21 and found its discount inside the 5 bp
flat zone. This lane reads only the window 2026-12-24 00:00 .. 2027-06-30 00:00 UTC, once, on or after
2027-06-30T01:00Z (experiments/x_onetrade_fwd_v1/PREREG.md).

Modes
- power (before the freeze): MDE of the decisive T1 from R878's seen gate-0 One Trading book
  (experiments/x_euperps_v1/results/gate0_books.csv, rows < 2026-10-01) and the design-gap arithmetic of the frozen
  rates -> experiments/x_onetrade_fwd_v1/power.json. No row of the window exists yet.
- read (T1 decisive, T2 label): verify() first; refuses before 2027-06-30T01:00Z and when results/.read_started exists;
  needs data/onetrade_fwd_20270630/fetch_done.json (scripts/onetrade_fwd_fetch.py). Writes results/read.json,
  results/read_book.csv and results/read_trades.csv.

Units. Day d is the instant t0 + d days, 00:00 UTC, t0 = 2026-12-24; settlements in (day d - 1, day d] belong to day d
(lab.xfund.daily_funding); funding in bp/day of notional = 1e4 x the day's sum of settlements. D = One Trading minus
Hyperliquid on full days (6 and 24 settlements). Book: R275's rule (lab.xfund_v3.Book: lookback 14 days, entry 5%/yr,
exit below half, widest first, 30-day return-correlation guard >= 0.9 on >= 20 days), K = 3, net per unit of capital
(2K leg notionals at 1x) = (gross - cost x legs) / (2K), cost per leg-side.

Paper only: public data; nothing here can place an order or read a key.

usage: python scripts/run_x_onetrade_fwd.py power|read
"""
import glob
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import power as lp  # noqa: E402
from lab import prereg  # noqa: E402
from lab import xfund  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "x_onetrade_fwd_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
DATA = ROOT / "data" / "onetrade_fwd_20270630"
GATE0_BOOKS = ROOT / "experiments" / "x_euperps_v1" / "results" / "gate0_books.csv"

DAY, H = xfund.DAY, xfund.H
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)  # noqa: E731
START_MS = ms("2026-12-24")            # day 0: the first instant this lane may read (the day after the freeze)
END_MS = ms("2027-06-30")              # the last settlement and the last close; intervals 2026-12-24..2027-06-29
READ_FROM_MS = END_MS + H              # 2027-06-30T01:00Z: the window's last bar and settlement are complete
JITTER_MS = 999                        # Hyperliquid stamps sit a fraction of a second after the hour
COINS = ["BTC", "ETH", "XRP", "SOL", "LTC", "SUI", "TAO", "DOGE", "LINK", "ADA"]   # R878's One Trading USD list
NAMES = ["onetrading", "hyperliquid"]
FULL = {"onetrading": 6, "hyperliquid": 24}
K = 3
L, TH = 14, 0.05
FEE_BP = (20.0 + 4.5) / 2.0            # per leg-side: One Trading futures tier 0 taker 20 bp, Hyperliquid taker 4.5 bp
COSTS_BP = {"1x": FEE_BP, "2x": 2.0 * FEE_BP, "3x": 3.0 * FEE_BP}
LAB_COSTS_BP = {"lab7": 7.0, "lab14": 14.0, "lab21": 21.0}   # R878's grid, for comparison only
CASH_BP, STAKE_BAR_BP = 1.13, 1.52
T_MIN = 2.0
MIN_DAYS, MIN_COINS = 120, 5
NW_LAG = 10
# design rates (EUPERPS T0 sources: docs.onetrading.com funding-rate methodology; Hyperliquid's 0.01%/8h interest)
R_ANNUAL = 0.04                        # One Trading per-market interest rate (BTC modal settlement; doc example)
PD_MIN = 240                           # funding period, minutes
N_PER_YEAR = 365 * 1440 / PD_MIN       # 2190 periods a year
R_PERIOD = (1.0 + R_ANNUAL) ** (1.0 / N_PER_YEAR) - 1.0     # 1.79092e-05 per 4 h, paid inside the dead zone
HL_FLOOR_H = 0.0001 / 8.0              # 1.25e-05 per hour = 3.0 bp/day, paid when the premium is inside the clamp
DESIGN_RATE = {"onetrading": R_PERIOD, "hyperliquid": HL_FLOOR_H}
DESIGN_GAP_BP = (FULL["onetrading"] * R_PERIOD - FULL["hyperliquid"] * HL_FLOOR_H) * 1e4  # -1.92545 bp/day
TRIALS = 2                             # T1 (decisive) and the T2 label


# ---------------------------------------------------------------- pure functions (tests/test_x_onetrade_fwd.py)
def bounds(t0=START_MS, end=END_MS):
    """Inclusive stamp bounds (ms) of every row the lane may read: One Trading settlements in [t0 + 1 s, end] (the
    settlement at t0 funds the 4 hours before the window); Hyperliquid funding stamps in [t0 + 1 s, end + 999 ms]
    (stamps sit a fraction of a second after the hour; the row at t0 funds the hour before); Hyperliquid 1-day
    candles opened in [t0, end - 1 day] (the last one closes at end)."""
    return {"ot": (t0 + 1000, end), "hl_funding": (t0 + 1000, end + JITTER_MS), "hl_candles": (t0, end - DAY)}


def daily_bp(t_ms, rate, t0, nd):
    """(funding bp/day, settlements per day) on the lab's day axis."""
    f, n = xfund.daily_funding(np.asarray(t_ms, np.float64), np.asarray(rate, np.float64), t0, nd)
    return f * 1e4, n


def gap(fv, nv, fh, nh, full_v=FULL["onetrading"], full_h=FULL["hyperliquid"]):
    """D = One Trading minus Hyperliquid in bp/day, NaN unless both venues settled a full day."""
    ok = (np.asarray(nv) == full_v) & (np.asarray(nh) == full_h)
    return np.where(ok, np.asarray(fv, float) - np.asarray(fh, float), np.nan)


def day_mean(panel):
    """Cross-coin mean per day of a coins x days array (NaN on days with no coin)."""
    p = np.asarray(panel, float)
    cnt = np.isfinite(p).sum(axis=0)
    return np.where(cnt > 0, np.nansum(p, axis=0) / np.maximum(cnt, 1), np.nan)


def week_t(x, dates):
    """(mean, SE, t, weeks) of a daily series with week-clustered SE (CR1, ISO weeks from Monday), as R877."""
    x = np.asarray(x, float)
    d = pd.DatetimeIndex(pd.to_datetime(dates))
    n = len(x)
    if n < 2:
        return float("nan"), float("nan"), float("nan"), 0
    m = float(x.mean())
    wk = ((d - pd.Timestamp("2025-01-06")).days // 7).to_numpy()
    g = pd.Series(x - m).groupby(wk).sum().to_numpy()
    G = len(g)
    se = math.sqrt(float((g ** 2).sum()) * G / (G - 1)) / n if G > 1 else float("nan")
    return m, se, (m / se if se and se > 0 else float("nan")), int(G)


def net_bp(rows, k, cost_bp):
    """R275's daily net per unit of book capital (2 legs x k slots at 1x), bp/day, at cost_bp per leg-side."""
    return (rows["gross"] - cost_bp * 1e-4 * rows["legs"]) / (2.0 * k) * 1e4


def decide_t1(excess_mean, t_nw, t_week, n_days, n_coins, min_days=MIN_DAYS, min_coins=MIN_COINS):
    """T1's frozen verdict on the 2x net minus cash. INCONCLUSIVE under min_days scored days or min_coins coins with
    both legs on min_days days; PASS if the excess > 0 with both the NW (lag 10) and the week-clustered t >= 2."""
    if n_days < min_days or n_coins < min_coins:
        return "INCONCLUSIVE"
    ok = (np.isfinite(excess_mean) and excess_mean > 0 and np.isfinite(t_nw) and t_nw >= T_MIN
          and np.isfinite(t_week) and t_week >= T_MIN)
    return "PASS" if ok else "FAIL"


def design_funding(u, trades, design_rate=DESIGN_RATE):
    """The book's funding if each leg paid only its design rate per settlement (One Trading r inside its dead zone,
    Hyperliquid's floor), on the book's own positions and days: sum over trades and days d in [entry, exit) of
    (val_h[d] / ph_e) n_h(d + 1) rate_h - (val_l[d] / pl_e) n_l(d + 1) rate_l, per unit of one leg's notional
    (the weights lab.xfund_v3 applies to the settled funding)."""
    total = 0.0
    for tr in trades:
        c = u.keys.index(tr["coin"])
        lo, hi = u.names.index(tr["long"]), u.names.index(tr["short"])
        a, h = u.series[c][lo], u.series[c][hi]
        e, x = int(tr["entry_day"]), int(tr["exit_day"])
        pl, ph = float(a.val[e]), float(h.val[e])
        for d in range(e, x):
            na = float(a.cumn[d + 1] - a.cumn[d])
            nh = float(h.cumn[d + 1] - h.cumn[d])
            f = (h.val[d] / ph) * nh * design_rate[u.names[hi]] - (a.val[d] / pl) * na * design_rate[u.names[lo]]
            total += f if math.isfinite(f) else 0.0
    return total


def share(part, whole):
    """part / whole, NaN unless whole > 0 (a book whose funding is not positive has no share to explain)."""
    return float(part / whole) if whole > 0 and math.isfinite(part) else float("nan")


def build_universe(ot, hl, coins, t0, nd):
    """xfund.Universe over coins with [onetrading, hyperliquid] Daily series. ot[c] = (t, rate, mark) settlements:
    the mark at each settlement is a 4-hour bar ending there (volume 1 = a settlement happened, R878's convention);
    hl[c] = (funding (t, rate), candles (t open, close, volume)) with 1-day candles."""
    f64 = lambda s: np.asarray(s, np.float64)  # noqa: E731
    series = []
    for c in coins:
        row = []
        x = ot.get(c)
        if x is not None and len(x):
            close, fresh = v2.daily_prices(f64(x.t - 4 * H), f64(x.mark), np.ones(len(x)), 4 * H, t0, nd)
            f, n = xfund.daily_funding(f64(x.t), f64(x.rate), t0, nd)
            row.append(v2.Daily.build(close, fresh, f, n))
        else:
            row.append(None)
        fh, ch = hl.get(c, (None, None))
        if fh is not None and ch is not None and len(fh) and len(ch):
            close, fresh = v2.daily_prices(f64(ch.t), f64(ch.close), f64(ch.volume), 24 * H, t0, nd)
            f, n = xfund.daily_funding(f64(fh.t), f64(fh.rate), t0, nd)
            row.append(v2.Daily.build(close, fresh, f, n))
        else:
            row.append(None)
        series.append(row)
    return xfund.Universe(list(coins), list(NAMES), series, t0, nd, 30, 0.9, 20)


def run_book(u, k):
    """R275's rule (lab.xfund_v3, unchanged) with k slots from the first eligible day: (rows, trades, w0)."""
    w0 = v3.window_start(u, [0, 1], L)
    rows, trades = v3.replay(u, v3.Book([0, 1], L, TH, k), w0)
    if len(rows):
        rows["date"] = pd.to_datetime(u.t0 + rows["day"].astype(np.int64) * DAY, unit="ms")
    return rows, trades, w0


# ---------------------------------------------------------------- loaders (the fetched window only)
def _stamp_ms(r):
    """A One Trading row's settlement time in ms: `time` (ms string, deprecated) or `timestamp` (ISO 8601)."""
    if r.get("time") not in (None, ""):
        return int(float(r["time"]))
    return int(pd.Timestamp(str(r["timestamp"])).value // 10**6)


def _inside(t, lo, hi, what):
    t = np.asarray(t, np.int64)
    if len(t) and (int(t.min()) < lo or int(t.max()) > hi):
        raise RuntimeError(f"{what}: a row outside the window reached the reader")


def ot_rows(data, coin, b):
    rows = []
    for f in sorted(glob.glob(str(Path(data) / "raw" / "ot_frh" / f"{coin}_USD_P_p*.json"))):
        d = json.loads(Path(f).read_text())
        rows += [(_stamp_ms(r), float(r["funding_rate"]), float(r["mark_price"])) for r in d.get("funding_rates", [])]
    x = pd.DataFrame(rows, columns=["t", "rate", "mark"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    _inside(x.t, *b["ot"], f"onetrading {coin}")
    return x


def hl_rows(data, coin, b):
    pf = Path(data) / "raw" / "hl_funding" / f"{coin}.json"
    pc = Path(data) / "raw" / "hl_candles" / f"{coin}.json"
    if not pf.exists() or not pc.exists():
        return None, None
    f = pd.DataFrame([(int(r["time"]), float(r["fundingRate"])) for r in json.loads(pf.read_text())],
                     columns=["t", "rate"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    c = pd.DataFrame([(int(r["t"]), float(r["c"]), float(r["v"])) for r in json.loads(pc.read_text())],
                     columns=["t", "close", "volume"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    _inside(f.t, *b["hl_funding"], f"hyperliquid funding {coin}")
    _inside(c.t, *b["hl_candles"], f"hyperliquid candles {coin}")
    return f, c


# ---------------------------------------------------------------- modes
def _cells(rows, k, costs):
    out = {}
    for name, c in costs.items():
        x = net_bp(rows, k, c).to_numpy()
        _, mu, t_nw = newey_west_t(x, NW_LAG)
        m, se, t_wk, weeks = week_t(x, rows["date"])
        out[name] = {"cost_bp_leg_side": c, "net_bp_day": float(mu), "t_nw10": float(t_nw), "t_week": float(t_wk),
                     "weeks": weeks}
    return out


def read(data=DATA, out=RES, now_ms=None, coins=COINS, k=K, t0=START_MS, end=END_MS, read_from=READ_FROM_MS,
         min_days=MIN_DAYS, min_coins=MIN_COINS, check_prereg=True):
    """T1 and T2 on the fetched window, once. Returns the result dict written to out/read.json."""
    if check_prereg:
        prereg.verify(PREREG)
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if now_ms < read_from:
        raise SystemExit(f"R922 reads on or after {pd.Timestamp(read_from, unit='ms')} UTC; not before")
    out = Path(out)
    flag = out / ".read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: R922 is read once")
    if not (Path(data) / "fetch_done.json").exists():
        raise SystemExit(f"{Path(data) / 'fetch_done.json'} missing: run scripts/onetrade_fwd_fetch.py first")
    out.mkdir(parents=True, exist_ok=True)
    flag.write_text(str(now_ms) + "\n")
    nd = (end - t0) // DAY + 1
    b = bounds(t0, end)
    ot = {c: ot_rows(data, c, b) for c in coins}
    hl = {c: hl_rows(data, c, b) for c in coins}
    days = pd.to_datetime(t0 + np.arange(nd) * DAY, unit="ms")
    # gap panel on full days
    D = {}
    for c in coins:
        fh, _ = hl[c]
        if not len(ot[c]) or fh is None or not len(fh):
            continue
        fo, no = daily_bp(ot[c].t, ot[c].rate, t0, nd)
        fhh, nh = daily_bp(fh.t, fh.rate, t0, nd)
        D[c] = gap(fo, no, fhh, nh)
    gcoins = sorted(c for c in D if np.isfinite(D[c]).any())
    if gcoins:
        m = day_mean(np.vstack([D[c] for c in gcoins]))
        n_obs, G, tG = newey_west_t(m, NW_LAG)
    else:
        n_obs, G, tG = 0, float("nan"), float("nan")
    full_days = {c: int(np.isfinite(D[c]).sum()) for c in gcoins}
    n_coins = sum(v >= min_days for v in full_days.values())
    # book
    u = build_universe(ot, hl, coins, t0, nd)
    rows, trades, w0 = run_book(u, k)
    res = {"read_utc": pd.Timestamp(now_ms, unit="ms").strftime("%Y-%m-%dT%H:%M:%SZ"), "k": k, "coins": list(coins),
           "window": [str(pd.Timestamp(t0, unit="ms")), str(pd.Timestamp(end, unit="ms"))],
           "gap": {"G_bp_day": float(G), "t_nw10": float(tG), "days": int(n_obs), "coins": len(gcoins),
                   "full_days_by_coin": full_days, "design_gap_bp_day": DESIGN_GAP_BP,
                   "flow_part_bp_day": float(G - DESIGN_GAP_BP) if np.isfinite(G) else float("nan"),
                   "per_coin_mean_bp": {c: float(np.nanmean(D[c])) for c in gcoins}},
           "book": {"w0": str(days[w0].date()) if w0 < nd else None, "scored_days": int(len(rows)),
                    "trades": len(trades)}}
    if len(rows):
        res["book"]["cells"] = _cells(rows, k, COSTS_BP)
        res["book"]["cells_lab_grid"] = _cells(rows, k, LAB_COSTS_BP)
        x2 = net_bp(rows, k, COSTS_BP["2x"]).to_numpy() - CASH_BP
        _, ex, t_nw = newey_west_t(x2, NW_LAG)
        _, _, t_wk, _ = week_t(x2, rows["date"])
        res["T1"] = {"excess_2x_bp_day": float(ex), "t_nw10": float(t_nw), "t_week": float(t_wk),
                     "net_2x_minus_stake_bar_bp_day": float(ex + CASH_BP - STAKE_BAR_BP)}
        fund = float(rows["funding"].sum())
        des = design_funding(u, trades)
        res["T2"] = {"book_funding_bp_capital_day": fund / (2 * k) / len(rows) * 1e4,
                     "design_funding_bp_capital_day": des / (2 * k) / len(rows) * 1e4,
                     "flow_funding_bp_capital_day": (fund - des) / (2 * k) / len(rows) * 1e4,
                     "design_share": share(des, fund)}
        res["book"].update({"held_mean": float(rows["held"].mean()),
                            "funding_bp_capital_day": fund / (2 * k) / len(rows) * 1e4,
                            "mean_hold_days": float(np.mean([t["exit_day"] - t["entry_day"] for t in trades]))
                            if trades else float("nan"),
                            "short_onetrading_share": float(np.mean([t["short"] == "onetrading" for t in trades]))
                            if trades else float("nan")})
    else:
        res["T1"] = {"excess_2x_bp_day": float("nan"), "t_nw10": float("nan"), "t_week": float("nan")}
        res["T2"] = {"design_share": float("nan")}
    T1 = res["T1"]
    res["T1"]["verdict"] = decide_t1(T1["excess_2x_bp_day"], T1["t_nw10"], T1["t_week"], len(rows), n_coins,
                                     min_days, min_coins)
    res["coverage"] = {"scored_days": int(len(rows)), "coins_with_min_full_days": n_coins, "min_days": min_days,
                       "min_coins": min_coins}
    # dead-zone description: share of settlements at the design rate (within 1%)
    dz = {}
    for c in coins:
        if len(ot[c]):
            dz[f"onetrading:{c}"] = float((np.abs(ot[c].rate / R_PERIOD - 1.0) < 0.01).mean())
        fh, _ = hl[c]
        if fh is not None and len(fh):
            dz[f"hyperliquid:{c}"] = float((np.abs(fh.rate / HL_FLOOR_H - 1.0) < 0.01).mean())
    res["design_rate_shares"] = dz
    res["registry_verdict"] = {"PASS": "CONFIRMED", "FAIL": "NULL", "INCONCLUSIVE": "NULL"}[res["T1"]["verdict"]]
    (out / "read.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    if len(rows):
        rows.to_csv(out / "read_book.csv", index=False)
        pd.DataFrame(trades).to_csv(out / "read_trades.csv", index=False)
    return res


def mode_power(n_days=None):
    """MDE of T1 from R878's seen gate-0 One Trading book (rows < 2026-10-01), and the design-gap arithmetic."""
    b = pd.read_csv(GATE0_BOOKS)
    b = b[b.venue == "onetrading"].sort_values("day").reset_index(drop=True)
    b["date"] = pd.to_datetime(b["date"])
    nd = (END_MS - START_MS) // DAY + 1
    w0 = 21                                    # first eligible day of the window (lookback 14, 20 return pairs)
    n_days = n_days or (nd - 1 - w0)           # 167 scored intervals
    x = net_bp(b, K, COSTS_BP["2x"]).to_numpy() - CASH_BP
    z = x - x.mean()
    lrv = float(z @ z) / len(z)
    for lag in range(1, NW_LAG + 1):
        lrv += 2 * (1 - lag / (NW_LAG + 1)) * float(z[lag:] @ z[:-lag]) / len(z)
    sd_nw = math.sqrt(max(lrv, 0.0))
    _, se_wk, _, weeks = week_t(x, b["date"])
    sd_wk = se_wk * math.sqrt(len(x))
    sd = max(sd_nw, sd_wk)
    mde = lp.mde(sd, n_days, 1.0, sided=1, crit=T_MIN)
    se = sd / math.sqrt(n_days)
    pw = lambda eff: float(lp.cdf(eff / se - T_MIN))  # noqa: E731
    full_slots_design = K * DESIGN_GAP_BP * -1 / (2 * K)          # 3 pairs at the design gap, per capital
    cost_2x = K * 4 * COSTS_BP["2x"] / (2 * K) / n_days           # one entry and one exit per slot
    out = {"made_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "source": "experiments/x_euperps_v1/results/gate0_books.csv (venue onetrading, seen rows < 2026-10-01)",
           "gate0_days": int(len(b)), "gate0_first": str(b.date.iloc[0].date()),
           "gate0_last": str(b.date.iloc[-1].date()),
           "gate0_net_2x_at_24p5_minus_cash_bp": float(x.mean()), "sd_nw10_bp": sd_nw, "sd_week_bp": sd_wk,
           "sd_used_bp": sd, "forward_scored_days": n_days, "crit": T_MIN,
           "mde80_excess_bp_day": mde, "mde80_net_2x_bp_day": mde + CASH_BP,
           "power_at_gate0_level": pw(float(x.mean())), "power_at_half_gate0_level": pw(float(x.mean()) / 2),
           "design": {"r_period": R_PERIOD, "onetrading_design_bp_day": FULL["onetrading"] * R_PERIOD * 1e4,
                      "hl_floor_bp_day": FULL["hyperliquid"] * HL_FLOOR_H * 1e4, "design_gap_bp_day": DESIGN_GAP_BP,
                      "design_only_book_funding_bp_capital_day": full_slots_design,
                      "cost_2x_one_round_trip_per_slot_bp_capital_day": cost_2x,
                      "design_only_net_2x_bp_capital_day": full_slots_design - cost_2x,
                      "design_only_excess_vs_cash": full_slots_design - cost_2x - CASH_BP}}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "power"
    if mode == "power":
        mode_power()
    elif mode == "read":
        print(json.dumps(read(), indent=1, default=float))
    else:
        raise SystemExit("usage: python scripts/run_x_onetrade_fwd.py power|read")
