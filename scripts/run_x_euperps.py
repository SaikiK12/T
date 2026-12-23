"""x_euperps_v1 (R878): EU-regulated perp books as the next instance of CARRY_KHL (M1263 generalised).

Modes
- power  (before the freeze): history depth of each new venue (row counts only, no funding value) and the power of
  the forward test T2, calibrated on Kraken-minus-Hyperliquid funding (a venue pair the lab has already read) on the
  coins Bitstamp lists. Writes experiments/x_euperps_v1/power.json.
- gate0  (after the freeze; verify() first): T1 gate 0 on seen rows (< 2026-10-01) and T3's design table. Writes
  experiments/x_euperps_v1/results/gate0.json, gate0_coins.csv, gate0_books.csv.
- read   (T2, forward): refuses to run before 2027-07-01 (Kraken and Hyperliquid rows 2026-10-01..2027-06-30 are
  reserved by R569 until then). Fetches the window with bounded requests and applies the frozen rule.

Units: funding in bp/day of notional (1e4 x the sum of the settlements of the day). Day d is the instant t0 + d days,
00:00 UTC; settlements in (day d - 1, day d] belong to day d (lab.xfund.daily_funding). D_V = venue minus
Hyperliquid, on coin-days where both venues settled a full day (Bitstamp 3, One Trading 6, Hyperliquid and Kraken 24).
Books: R275's rule (lab.xfund_v3.Book, lookback 14 days, threshold 5%/yr, exit below half), K slots scaled to the
universe, net = (gross - cost x legs) / (2 K) per unit of capital at 1x, cost per leg-side.

usage: python scripts/run_x_euperps.py power|gate0|read
"""
import glob
import json
import math
import sys
from datetime import datetime, timezone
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

LANE = ROOT / "experiments" / "x_euperps_v1"
RES = LANE / "results"
DATA = ROOT / "data" / "euperps_20261223"
RAW = DATA / "raw"
POOL = ROOT / "data" / "allvenue_funding"
DAY, H = xfund.DAY, xfund.H
CUT_MS = 1790812800000                              # 2026-10-01 00:00 UTC; nothing at or after is read
T0 = int(datetime(2025, 2, 1, tzinfo=timezone.utc).timestamp() * 1000)
ND = (CUT_MS - T0) // DAY                           # last day index = 2026-09-30 00:00 (complete days only)
RETAIL = datetime(2026, 4, 9, tzinfo=timezone.utc)  # Bitstamp's general (retail) launch
FULL = {"bitstamp": 3, "onetrading": 6, "hyperliquid": 24, "kraken": 24}
COSTS_BP = {"1x": 7.0, "2x": 14.0, "3x": 21.0}
# taker fee per leg-side, fees only (no impact): Bitstamp 1.5 bp, One Trading tier 0 20 bp, Hyperliquid tier 0 4.5 bp
VENUE_FEE_BP = {"bitstamp": (1.5 + 4.5) / 2.0, "onetrading": (20.0 + 4.5) / 2.0}
CASH_BP, STAKE_BAR_BP = 1.13, 1.52
R508_COINS = 111

BS_COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "HYPE", "SUI", "AVAX", "ENA", "TAO", "ASTER", "PAXG",
            "NEAR", "ZEC", "LIT"]
OT_USD = ["BTC", "ETH", "XRP", "SOL", "LTC", "SUI", "TAO", "DOGE", "LINK", "ADA"]
OT_EUR = ["BTC", "ETH", "XRP", "SOL"]


# ---------------------------------------------------------------- pure functions (tests/test_x_euperps.py)
def k_slots(n_coins):
    """R275's K20 scaled to the universe: K = max(3, round(20 n / 111)), 111 = R508's Kraken universe."""
    return max(3, int(round(20.0 * n_coins / R508_COINS)))


def daily_bp(t_ms, rate, t0=None, nd=None):
    """(funding bp/day, settlements per day) on the lab's day axis (the module window unless given)."""
    t0, nd = T0 if t0 is None else t0, ND if nd is None else nd
    f, n = xfund.daily_funding(np.asarray(t_ms, np.float64), np.asarray(rate, np.float64), t0, nd)
    return f * 1e4, n


def gap(fv, nv, fh, nh, full_v, full_h):
    """D = venue minus Hyperliquid in bp/day, NaN unless both venues settled a full day."""
    ok = (np.asarray(nv) == full_v) & (np.asarray(nh) == full_h)
    return np.where(ok, np.asarray(fv, float) - np.asarray(fh, float), np.nan)


def sign_runs(x):
    """Lengths of the runs of equal sign over consecutive observed days; a NaN or an exact zero ends a run."""
    runs, cur, last = [], 0, 0
    for v in np.asarray(x, float):
        s = 0 if not np.isfinite(v) or v == 0 else (1 if v > 0 else -1)
        if s != 0 and s == last:
            cur += 1
        else:
            if cur:
                runs.append(cur)
            cur = 1 if s != 0 else 0
        last = s
    if cur:
        runs.append(cur)
    return runs


def ar1(x):
    """Lag-1 autocorrelation over pairs of consecutive days that are both observed (NaN under 10 pairs)."""
    x = np.asarray(x, float)
    a, b = x[:-1], x[1:]
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 10 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        return float("nan")
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def day_mean_series(panel):
    """Cross-coin mean of a coins x days array per day (NaN on days with no coin)."""
    p = np.asarray(panel, float)
    cnt = np.isfinite(p).sum(axis=0)
    s = np.nansum(p, axis=0)
    return np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan)


def decide_t2(g_mean, g_t, gate0_sign, net2x_mean, net2x_t, net1x_mean, n_days=273):
    """T2's frozen verdict (PREREG 'Decision'). INCONCLUSIVE under 180 days with a full Bitstamp settlement day.
    CONFIRMED: |G| >= 1 bp/day, |t_G| >= 2.5, sign(G) = gate 0's sign, R275 book 2x net > 0 with NW t >= 2.5.
    PARTIAL: the gap leg passes and the book's 2x net > 0 (t below 2.5), or the book passes without the gap leg.
    NULL: otherwise (including 1x net <= 0)."""
    if n_days < 180:
        return "INCONCLUSIVE"
    gap_ok = (np.isfinite(g_mean) and abs(g_mean) >= 1.0 and np.isfinite(g_t) and abs(g_t) >= 2.5
              and np.sign(g_mean) == np.sign(gate0_sign) and gate0_sign != 0)
    book_ok = np.isfinite(net2x_mean) and net2x_mean > 0 and np.isfinite(net2x_t) and net2x_t >= 2.5
    if not (np.isfinite(net1x_mean) and net1x_mean > 0):
        return "NULL"
    if gap_ok and book_ok:
        return "CONFIRMED"
    if (gap_ok and np.isfinite(net2x_mean) and net2x_mean > 0) or book_ok:
        return "PARTIAL"
    return "NULL"


# ---------------------------------------------------------------- data (rows < 2026-10-01 only)
def _assert_before_cut(t_ms, what):
    if len(t_ms) and int(np.max(t_ms)) >= CUT_MS:
        raise RuntimeError(f"{what}: a row at or after 2026-10-01 reached the reader")


def bs_funding(coin):
    rows = []
    for f in sorted(glob.glob(str(RAW / "bs_frh" / f"{coin.lower()}usd-perp_*.json"))):
        d = json.loads(Path(f).read_text())
        rows += [(int(r["timestamp"]) * 1000, float(r["funding_rate"])) for r in d.get("funding_rate_history", [])]
    x = pd.DataFrame(rows, columns=["t", "rate"]).drop_duplicates("t").sort_values("t")
    _assert_before_cut(x.t.to_numpy(), f"bitstamp {coin}")
    return x


def bs_bars(coin):
    p = RAW / "bs_ohlc" / f"{coin.lower()}usd-perp_1d.json"
    if not p.exists():
        return pd.DataFrame(columns=["t", "close", "volume"])
    d = json.loads(p.read_text()).get("data", {}).get("ohlc", [])
    x = pd.DataFrame([(int(r["timestamp"]) * 1000, float(r["close"]), float(r["volume"])) for r in d],
                     columns=["t", "close", "volume"]).drop_duplicates("t").sort_values("t")
    _assert_before_cut(x.t.to_numpy(), f"bitstamp bars {coin}")
    return x


def ot_rows(code):
    rows = []
    for f in sorted(glob.glob(str(RAW / "ot_frh" / f"{code}_*.json"))):
        d = json.loads(Path(f).read_text())
        rows += [(int(r["time"]), float(r["funding_rate"]), float(r["mark_price"])) for r in d.get("funding_rates", [])]
    x = pd.DataFrame(rows, columns=["t", "rate", "mark"]).drop_duplicates("t").sort_values("t")
    _assert_before_cut(x.t.to_numpy(), f"onetrading {code}")
    return x


def ot_funding(coin, book=False):
    """One Trading funding per coin: the USD dated future (from 2026-01-20); for the gap panel only, the closed EUR
    perp before it (the two never overlap). The book uses the USD contract alone (no EUR/USD jump in the price leg)."""
    parts = [ot_rows(f"{coin}_USD_P")] if coin in OT_USD else []
    if not book and coin in OT_EUR:
        e = ot_rows(f"{coin}_EUR_P")
        if parts and len(parts[0]):
            e = e[e.t < parts[0].t.min()]
        parts.append(e)
    parts = [p for p in parts if len(p)]
    return pd.concat(parts).sort_values("t") if parts else pd.DataFrame(columns=["t", "rate", "mark"])


def contract(venue, coin):
    c = pd.read_csv(POOL / venue / "contracts.csv")
    if "dex" in c.columns:
        c = c[c.dex.isna()]
    c = c[c.asset == f"{coin}USDT"]
    return None if c.empty else str(c.symbol.iloc[0])


HL_SOURCE = "pool"                                  # "raw" in the forward read: Hyperliquid rows fetched for T2


def hl_raw(coin, kind):
    """Forward read: Hyperliquid fundingHistory / 1d candleSnapshot rows fetched by euperps_fetch.forward."""
    p = RAW / ("hl_funding" if kind == "funding" else "hl_candles") / f"{coin}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    if kind == "funding":
        x = pd.DataFrame([(int(r["time"]), float(r["fundingRate"])) for r in d], columns=["t", "rate"])
    else:
        x = pd.DataFrame([(int(r["t"]), float(r["c"]), float(r["v"])) for r in d], columns=["t", "close", "volume"])
    x = x.drop_duplicates("t").sort_values("t")
    _assert_before_cut(x.t.to_numpy(), f"hyperliquid {coin} {kind}")
    return x[x.t >= T0 - 30 * DAY] if kind == "funding" else x


def pool_rows(venue, coin, kind):
    if venue == "hyperliquid" and HL_SOURCE == "raw":
        return hl_raw(coin, kind)
    sym = contract(venue, coin)
    if sym is None:
        return None
    p = POOL / venue / kind / f"{sym}.parquet"
    if not p.exists():
        return None
    cols = ["t", "rate"] if kind == "funding" else ["t", "close", "volume"]
    x = pd.read_parquet(p, columns=cols, filters=[("t", "<", CUT_MS)])     # filtered at read time
    _assert_before_cut(x.t.to_numpy(), f"{venue} {coin} {kind}")
    return x


def panel(venue, coins):
    """{coin: (bp/day, count)} for a venue."""
    out = {}
    for c in coins:
        if venue == "bitstamp":
            x = bs_funding(c)
        elif venue == "onetrading":
            x = ot_funding(c)
        else:
            x = pool_rows(venue, c, "funding")
        if x is not None and len(x):
            out[c] = daily_bp(x.t, x.rate)
    return out


# ---------------------------------------------------------------- summaries
def gap_stats(D, days):
    """Pooled and per-coin gap statistics of {coin: D array}."""
    coins = sorted(c for c in D if np.isfinite(D[c]).any())
    if not coins:
        return {"coin_days": 0}
    P = np.vstack([D[c] for c in coins])
    m = day_mean_series(P)
    n_obs, mu, t_nw = newey_west_t(m, 10)
    ok = np.isfinite(m)
    t_day = mu / (np.nanstd(m[ok], ddof=1) / math.sqrt(ok.sum())) if ok.sum() > 2 else float("nan")
    runs = [r for c in coins for r in sign_runs(D[c])]
    per = []
    for c in coins:
        x = D[c][np.isfinite(D[c])]
        per.append({"coin": c, "days": int(len(x)), "mean_bp": float(x.mean()), "mean_abs_bp": float(np.abs(x).mean()),
                    "ar1": ar1(D[c]), "mean_run": float(np.mean(sign_runs(D[c]))) if len(x) else float("nan"),
                    "share_pos": float((x > 0).mean())})
    allx = P[np.isfinite(P)]
    return {"coins": len(coins), "coin_days": int(np.isfinite(P).sum()), "days": int(ok.sum()),
            "first": str(days[np.flatnonzero(ok)[0]].date()), "last": str(days[np.flatnonzero(ok)[-1]].date()),
            "mean_bp": float(allx.mean()), "mean_abs_bp": float(np.abs(allx).mean()),
            "sd_coin_day_bp": float(allx.std(ddof=1)),
            "day_mean_bp": float(mu), "t_nw10": float(t_nw), "t_day_cluster": float(t_day),
            "abs_mean_of_coin_means_bp": float(np.mean([abs(p["mean_bp"]) for p in per])),
            "mean_run_days": float(np.mean(runs)) if runs else float("nan"),
            "median_coin_ar1": float(np.nanmedian([p["ar1"] for p in per])),
            "pooled_ar1": ar1(m), "per_coin": per}


def universe(venue, coins):
    """xfund.Universe over coins with [venue, hyperliquid] Daily series (None where a leg lacks prices or funding)."""
    f64 = lambda s: np.asarray(s, np.float64)
    keys, series = [], []
    for c in coins:
        if venue == "bitstamp":
            b, f, bar_h = bs_bars(c), bs_funding(c), 24
        elif venue == "kraken":
            b, f, bar_h = pool_rows("kraken", c, "bars"), pool_rows("kraken", c, "funding"), 24
        else:
            x = ot_funding(c, book=True)
            b = pd.DataFrame({"t": x.t - 4 * H, "close": x.mark, "volume": 1.0}) if len(x) else None
            f, bar_h = x, 4
        hb, hf = pool_rows("hyperliquid", c, "bars"), pool_rows("hyperliquid", c, "funding")
        row = []
        for bb, ff, bh in ((b, f, bar_h), (hb, hf, 24)):
            if bb is None or ff is None or not len(bb) or not len(ff):
                row.append(None)
                continue
            close, fresh = v2.daily_prices(f64(bb.t), f64(bb.close), f64(bb.volume), bh * H, T0, ND)
            fs, n = xfund.daily_funding(f64(ff.t), f64(ff.rate), T0, ND)
            row.append(v2.Daily.build(close, fresh, fs, n))
        keys.append(c)
        series.append(row)
    return xfund.Universe(keys, [venue, "hyperliquid"], series, T0, ND, 30, 0.9, 20)


def run_book(u, k, fee_bp):
    book = v3.Book([0, 1], 14, 0.05, k)
    w0 = v3.window_start(u, [0, 1], 14)
    rows, trades = v3.replay(u, book, w0)
    out = {"k": k, "w0": str(pd.Timestamp(T0 + w0 * DAY, unit="ms").date()), "days": int(len(rows)),
           "trades": len(trades)}
    if not len(rows):
        return out, rows, trades
    costs = dict(COSTS_BP, fees=fee_bp)
    for name, c in costs.items():
        x = v3.net(rows, k, c / 1e4).to_numpy() * 1e4
        n, mu, t = newey_west_t(x, 10)
        out[f"net_{name}_bp"], out[f"net_{name}_t"] = float(mu), float(t)
        rows[f"net_{name}_bp"] = x
    out["funding_bp"] = float((rows.funding / (2 * k)).mean() * 1e4)
    out["held_mean"] = float(rows.held.mean())
    hold = [t["exit_day"] - t["entry_day"] for t in trades if t.get("exit_day") is not None]
    out["mean_hold_days"] = float(np.mean(hold)) if hold else float("nan")
    out["short_venue_share"] = float(np.mean([t["short"] == u.names[0] for t in trades])) if trades else float("nan")
    return out, rows, trades


# ---------------------------------------------------------------- modes
def counts():
    """History depth per new venue: settlement counts and first/last stamp (no funding value is computed)."""
    out = {}
    for c in BS_COINS:
        x = bs_funding(c)
        out[f"bitstamp:{c}"] = {"settlements": int(len(x)),
                                "first": str(pd.Timestamp(x.t.min(), unit="ms")) if len(x) else None,
                                "last": str(pd.Timestamp(x.t.max(), unit="ms")) if len(x) else None,
                                "bars": int(len(bs_bars(c)))}
    for c in sorted(set(OT_USD) | set(OT_EUR)):
        x = ot_funding(c)
        out[f"onetrading:{c}"] = {"settlements": int(len(x)),
                                  "first": str(pd.Timestamp(x.t.min(), unit="ms")) if len(x) else None,
                                  "last": str(pd.Timestamp(x.t.max(), unit="ms")) if len(x) else None}
    return out


def mode_power():
    """Calibration on Kraken - Hyperliquid (seen by R508/R894/R895) on Bitstamp's coins; counts for the new venues."""
    days = pd.to_datetime(T0 + np.arange(ND) * DAY, unit="ms")
    hl = panel("hyperliquid", BS_COINS)
    kr = panel("kraken", BS_COINS)
    D = {c: gap(*kr[c], *hl[c], 24, 24) for c in BS_COINS if c in kr and c in hl}
    g = gap_stats(D, days)
    P = np.vstack([D[c] for c in sorted(D)])
    m = day_mean_series(P)
    ok = np.isfinite(m)
    z = np.where(ok, m - np.nanmean(m), 0.0)
    lrv = float(z @ z) / ok.sum()
    for l in range(1, 11):
        lrv += 2 * (1 - l / 11) * float(z[l:] @ z[:-l]) / ok.sum()
    sd_lr = math.sqrt(lrv)
    fwd_days = 273                                  # 2026-10-01 .. 2027-06-30
    crit = 2.5
    mde_gap = lp.mde(sd_lr, fwd_days, 1.0, sided=2, crit=crit)
    # book noise: R275's rule on Kraken + Hyperliquid over the same coins, K scaled to the 14-coin universe
    k = k_slots(14)
    u = universe("kraken", [c for c in BS_COINS if c in kr])
    bk, rows, _ = run_book(u, k, 7.0)
    x = rows["net_2x_bp"].to_numpy() if len(rows) else np.array([np.nan])
    zx = x - np.nanmean(x)
    lrv_b = float(zx @ zx) / len(zx)
    for l in range(1, 11):
        lrv_b += 2 * (1 - l / 11) * float(zx[l:] @ zx[:-l]) / len(zx)
    sd_b = math.sqrt(max(lrv_b, 0.0))
    scored = fwd_days - 14
    mde_book = lp.mde(sd_b, scored, 1.0, sided=1, crit=crit)
    out = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "note": "Calibration on Kraken - Hyperliquid only (venues already read by the lab); new venues: counts only",
           "kraken_hl_gap": {k_: g[k_] for k_ in ("coins", "coin_days", "days", "first", "last", "sd_coin_day_bp")},
           "kraken_hl_day_mean_lr_sd_bp": sd_lr, "forward_days": fwd_days, "crit": crit,
           "mde80_gap_bp_day": mde_gap, "mendeleev2_expected_bp_day": 1.5, "falsifier_bp_day": 1.0,
           "power_at_1p5": float(lp_power(1.5, sd_lr, fwd_days, crit)),
           "power_at_1p0": float(lp_power(1.0, sd_lr, fwd_days, crit)),
           "book_calibration": {"k": k, "venue_pair": "kraken+hyperliquid", "net_2x_lr_sd_bp": sd_b,
                                "scored_days": scored, "mde80_book_2x_bp_day": mde_book,
                                "days": bk.get("days"), "w0": bk.get("w0")},
           "counts": counts()}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k_: v for k_, v in out.items() if k_ != "counts"}, indent=1, default=float))


def lp_power(effect, sd, n, crit):
    """Two-sided power at |t| >= crit for a mean `effect` with long-run sd `sd` over n days (normal)."""
    se = sd / math.sqrt(n)
    return lp.cdf(effect / se - crit) + lp.cdf(-effect / se - crit)


def mode_gate0():
    prereg.verify(LANE / "PREREG.md")
    days = pd.to_datetime(T0 + np.arange(ND) * DAY, unit="ms")
    coins_all = sorted(set(BS_COINS) | set(OT_USD) | set(OT_EUR))
    hl = panel("hyperliquid", coins_all)
    kr = panel("kraken", coins_all)
    out, coin_rows, book_rows = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, [], []
    for venue, coins in (("bitstamp", BS_COINS), ("onetrading", sorted(set(OT_USD) | set(OT_EUR)))):
        pv = panel(venue, coins)
        D = {c: gap(*pv[c], *hl[c], FULL[venue], 24) for c in coins if c in pv and c in hl}
        DK = {c: gap(*kr[c], *hl[c], 24, 24) for c in D if c in kr}
        both = {c: np.where(np.isfinite(D[c]) & np.isfinite(DK[c]), D[c], np.nan) for c in DK}
        bothK = {c: np.where(np.isfinite(D[c]) & np.isfinite(DK[c]), DK[c], np.nan) for c in DK}
        res = {"T1_gap_vs_hl": gap_stats(D, days), "same_coin_days": {"venue": gap_stats(both, days),
                                                                      "kraken": gap_stats(bothK, days)}}
        if venue == "bitstamp":
            usd = {}
            for c in coins:
                b = bs_bars(c)
                b = b[b.t >= int(pd.Timestamp(RETAIL).timestamp() * 1000)]
                if len(b):
                    usd[c] = float(np.median(b.volume * b.close))
            res["T3_depth_median_usd_day_from_2026-04-09"] = {"per_coin": usd,
                                                               "median": float(np.median(list(usd.values())))}
            pre = {c: np.where(days < pd.Timestamp(RETAIL).tz_localize(None), D[c], np.nan) for c in D}
            post = {c: np.where(days >= pd.Timestamp(RETAIL).tz_localize(None), D[c], np.nan) for c in D}
            res["label_retail_launch"] = {"before_2026-04-09": gap_stats(pre, days),
                                          "from_2026-04-09": gap_stats(post, days)}
        # design facts read from the settlements (T3, descriptive): exact zeros and the modal rate
        rates = pd.concat([(bs_funding(c) if venue == "bitstamp" else ot_funding(c)).rate for c in coins
                           if c in pv], ignore_index=True)
        res["T3_rates"] = {"settlements": int(len(rates)), "share_exact_zero": float((rates == 0).mean()),
                           "modal_rate": float(rates.round(8).mode().iloc[0]),
                           "share_at_mode": float((rates.round(8) == rates.round(8).mode().iloc[0]).mean()),
                           "p01": float(rates.quantile(0.01)), "p99": float(rates.quantile(0.99)),
                           "max_abs": float(rates.abs().max())}
        bcoins = [c for c in coins if c in pv and c in hl]
        k = k_slots(len(bcoins))
        bk, rows, trades = run_book(universe(venue, bcoins), k, VENUE_FEE_BP[venue])
        res["T1_book_r275"] = bk
        if len(rows):
            r = rows.copy()
            r.insert(0, "venue", venue)
            r["date"] = pd.to_datetime(T0 + r.day.to_numpy() * DAY, unit="ms")
            book_rows.append(r)
        g = res["T1_gap_vs_hl"]
        res["falsifier"] = {"abs_mean_gap_lt_1": bool(abs(g.get("day_mean_bp", 0.0)) < 1.0),
                            "abs_mean_of_coin_means_lt_1": bool(g.get("abs_mean_of_coin_means_bp", 0.0) < 1.0),
                            "book_2x_le_0": bool(not (bk.get("net_2x_bp", -1) > 0))}
        for p in g.get("per_coin", []):
            coin_rows.append({"venue": venue, **p})
        out[venue] = res
    # Kraken alone, same coins as Bitstamp, whole seen Kraken window (reference)
    DKb = {c: gap(*kr[c], *hl[c], 24, 24) for c in BS_COINS if c in kr and c in hl}
    out["kraken_reference_bitstamp_coins"] = gap_stats(DKb, days)
    out["kraken_reference_bitstamp_coins"].pop("per_coin", None)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "gate0.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    pd.DataFrame(coin_rows).to_csv(RES / "gate0_coins.csv", index=False)
    if book_rows:
        pd.concat(book_rows).to_csv(RES / "gate0_books.csv", index=False)
    brief = {v: {"gap": {k_: out[v]["T1_gap_vs_hl"].get(k_) for k_ in
                         ("coins", "coin_days", "first", "last", "day_mean_bp", "t_nw10", "mean_abs_bp",
                          "abs_mean_of_coin_means_bp", "mean_run_days", "median_coin_ar1", "pooled_ar1")},
                 "kraken_same_days": {k_: out[v]["same_coin_days"]["kraken"].get(k_) for k_ in
                                      ("coin_days", "day_mean_bp", "mean_abs_bp", "mean_run_days", "median_coin_ar1")},
                 "book": out[v]["T1_book_r275"], "T3_rates": out[v]["T3_rates"], "falsifier": out[v]["falsifier"]}
             for v in ("bitstamp", "onetrading")}
    print(json.dumps(brief, indent=1, default=float))


READ_FROM = datetime(2027, 7, 1, tzinfo=timezone.utc)
FWD_T0 = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
FWD_END = int(READ_FROM.timestamp() * 1000)
FWD_DATA = ROOT / "data" / "euperps_fwd_20270701"


def set_window(t0, end, raw, hl_source):
    """Point the loaders at another window (the forward read)."""
    global T0, ND, CUT_MS, RAW, HL_SOURCE
    T0, CUT_MS, RAW, HL_SOURCE = t0, end, raw, hl_source
    ND = (end - t0) // DAY


def t2_stats(D, days, rows_book, k):
    """T2's two legs from a forward gap panel {coin: D} and the book's daily rows: (G, t_G, net 1x/2x/3x, t)."""
    g = gap_stats(D, days)
    out = {"G_bp_day": g.get("day_mean_bp", float("nan")), "t_G_nw10": g.get("t_nw10", float("nan")),
           "coin_days": g.get("coin_days", 0), "coins": g.get("coins", 0), "days": g.get("days", 0)}
    for name, c in COSTS_BP.items():
        if len(rows_book):
            x = v3.net(rows_book, k, c / 1e4).to_numpy() * 1e4
            _, mu, t = newey_west_t(x, 10)
        else:
            mu, t = float("nan"), float("nan")
        out[f"net_{name}_bp"], out[f"net_{name}_t"] = float(mu), float(t)
    return out


def mode_read():
    """T2, once, from 2027-07-01: Bitstamp vs Hyperliquid on the PREREG's universe, 2026-10-01..2027-06-30."""
    prereg.verify(LANE / "PREREG.md")
    now = datetime.now(timezone.utc)
    if now < READ_FROM:
        raise SystemExit(f"T2 reads from {READ_FROM:%Y-%m-%d}: Kraken/Hyperliquid 2026-10-01..2027-06-30 are "
                         f"reserved by R569 until then (now {now:%Y-%m-%d})")
    out_p = RES / "t2_read.json"
    if out_p.exists():
        raise SystemExit(f"{out_p} exists: T2 is read once")
    gate0 = json.loads((RES / "gate0.json").read_text())
    sign0 = float(np.sign(gate0["bitstamp"]["T1_gap_vs_hl"]["day_mean_bp"]))
    set_window(FWD_T0, FWD_END, FWD_DATA / "raw", "raw")
    days = pd.to_datetime(T0 + np.arange(ND) * DAY, unit="ms")
    hl = panel("hyperliquid", BS_COINS)
    bs = panel("bitstamp", BS_COINS)
    D = {c: gap(*bs[c], *hl[c], FULL["bitstamp"], 24) for c in BS_COINS if c in bs and c in hl}
    bcoins = [c for c in BS_COINS if c in bs and c in hl]
    k = k_slots(len(bcoins))
    bk, rows, trades = run_book(universe("bitstamp", bcoins), k, VENUE_FEE_BP["bitstamp"])
    s = t2_stats(D, days, rows, k)
    s["verdict"] = decide_t2(s["G_bp_day"], s["t_G_nw10"], sign0, s["net_2x_bp"], s["net_2x_t"], s["net_1x_bp"],
                             s["days"])
    s.update({"gate0_sign": sign0, "k": k, "book": bk, "read_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "cash_bp_day": CASH_BP, "stake_bar_bp_day": STAKE_BAR_BP})
    RES.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(s, indent=1, default=float) + "\n")
    print(json.dumps(s, indent=1, default=float))


if __name__ == "__main__":
    {"power": mode_power, "gate0": mode_gate0, "read": mode_read}[sys.argv[1] if len(sys.argv) > 1 else "power"]()
