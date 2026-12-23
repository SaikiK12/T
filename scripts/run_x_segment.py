#!/usr/bin/env python3
"""x_segment_v1 (R883): is CARRY_KHL's Kraken-minus-Hyperliquid funding level set by a segmented EU population?

Subcommands
- `power`: counts and dispersion only (event dates inside each sample, coin-days, SD and AR(1) of the daily EU-hours
  contrast, MDE). It never computes or prints a mean of an outcome. Run before the freeze.
- `run`: verifies the frozen PREREG, then reads once: H2 clock test (the only deciding test), H1 promotion windows and
  H3 regulatory dates (descriptive, placebo percentiles). Writes experiments/x_segment_v1/results/.

Data rule: every funding read filters t < 2026-10-01 00:00 UTC inside pyarrow (research/discovery/radar/denylist.csv);
Kraken analytics JSON buckets with timestamp + interval > the cut are skipped while parsing (none are on disk:
docs/provenance/kraken_analytics_20261222.json, dropped 0).
"""
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_segment_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"     # CARRY_KHL's 111 frozen pairs (R508)
FUND = ROOT / "data" / "allvenue_funding"
ANALYTICS = ROOT / "data" / "kraken_analytics_20261222" / "daily"

HOUR, DAY = 3_600_000, 86_400_000
CUT_MS = 1_790_812_800_000                   # 2026-10-01 00:00 UTC
EU_HOURS = frozenset(range(7, 16))           # covered hour [h, h+1) UTC, h = 7..15 -> 07:00-16:00
MIN_EU, MIN_OFF = 6, 10                      # hours present in a coin-day (of 9 and 15)
MIN_COINS = 20                               # coins in a day's cross-section
MIN_DAY_HOURS = 20                           # hours present for a coin's daily mean
W = 14                                       # event window, days before / after
NW_LAG = 7

# Event day e = the first day of the new regime (a start date, or the day after an end date), UTC.
EVENTS = [
    # id, date, kind, predicted sign of the change (+1 = Kraken gap up), label
    ("E1", "2025-11-18", "promo_start", +1, "EU launch KFEE credit promotion starts (crypto-collateral perps EU launch)"),
    ("E2", "2025-12-17", "promo_end", -1, "EU launch KFEE credit promotion ended 2025-12-16"),
    ("E3", "2026-06-19", "promo_start", +1, "Europe Switch: EEA deposit sweepstakes and new-account futures fee waiver"),
    ("E4", "2026-06-29", "promo_start", +1, "TradingView launch KFEE credit (EEA, US, CA and others)"),
    ("E5", "2026-07-20", "promo_end", -1, "EEA futures fee waiver for new accounts ended 2026-07-19"),
    ("E6", "2026-08-01", "promo_end", -1, "Europe Switch deposit sweepstakes ended 2026-07-31"),
    ("E7", "2026-09-01", "promo_end", -1, "TradingView KFEE credit ended 2026-08-31"),
    ("G1", "2024-12-30", "regulatory", +1, "MiCA applies in full (CASP regime)"),
    ("G2", "2025-05-20", "regulatory", +1, "Kraken launches MiFID II derivatives for EEA clients"),
    ("G3", "2026-07-01", "regulatory", +1, "MiCA transition ends EEA-wide, France included"),
]


def day_of(date):
    return int(pd.Timestamp(date, tz="UTC").value // 10**6 // DAY)


# ---------------------------------------------------------------- pure helpers (KATs in tests/test_x_segment.py)
def bp_day(rate_per_hour):
    """Hourly rate (fraction of notional, paid by longs) -> bp/day of notional."""
    return np.asarray(rate_per_hour, dtype=float) * 24.0 * 1e4


def nw_t(x, lag=NW_LAG):
    """Mean, Newey-West (Bartlett) standard error and t of a daily series (each day one cluster)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    m = x.mean()
    e = x - m
    lrv = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        lrv += 2.0 * (1.0 - k / (lag + 1.0)) * (e[k:] @ e[:-k]) / n
    se = math.sqrt(max(lrv, 0.0) / n)
    return m, se, (m / se if se > 0 else float("nan")), n


def eu_contrast(frame):
    """frame: columns coin, day, hod, y (one row per coin-hour). Returns coin-day rows of mean(EU) - mean(off)."""
    f = frame.assign(eu=frame.hod.isin(EU_HOURS))
    g = f.groupby(["coin", "day", "eu"]).y.agg(["mean", "count"]).unstack("eu")
    g = g.dropna()
    ok = (g[("count", True)] >= MIN_EU) & (g[("count", False)] >= MIN_OFF)
    g = g[ok]
    return pd.DataFrame({"d": g[("mean", True)] - g[("mean", False)]}).reset_index()


def daily_cross_section(coin_day, col, min_coins=MIN_COINS):
    """Equal-weight cross-coin mean per day, days with at least min_coins coins."""
    g = coin_day.groupby("day")[col].agg(["mean", "count"])
    return g[g["count"] >= min_coins]["mean"]


def window_change(series, e, w=W):
    """mean over [e, e+w-1] minus mean over [e-w, e-1]; series indexed by integer day. NaN if a side has < w/2 days."""
    pre = series[(series.index >= e - w) & (series.index < e)]
    post = series[(series.index >= e) & (series.index < e + w)]
    if len(pre) < w / 2 or len(post) < w / 2:
        return float("nan")
    return float(post.mean() - pre.mean())


def placebo(series, event_days, w=W):
    """Window changes at every day with full windows that lies more than w days from every event day."""
    out = []
    lo, hi = series.index.min() + w, series.index.max() - w + 1
    ev = np.asarray(sorted(event_days))
    for p in range(int(lo), int(hi) + 1):
        if len(ev) and np.min(np.abs(ev - p)) <= w:
            continue
        v = window_change(series, p, w)
        if np.isfinite(v):
            out.append(v)
    return np.asarray(out)


def placebo_read(value, pl):
    """Percentile of value among placebo changes and the two-sided share at least as large in magnitude."""
    if not np.isfinite(value) or len(pl) == 0:
        return float("nan"), float("nan")
    return float((pl < value).mean() * 100.0), float((np.abs(pl) >= abs(value)).mean())


def holm(pvals):
    """Holm step-down adjusted p-values."""
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    run = 0.0
    m = len(p)
    for r, i in enumerate(order):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


def norm_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def block_contrast(frame, start):
    """Same contrast as eu_contrast for the cyclic 9-hour block starting at hour `start` (placebo blocks)."""
    hours = frozenset((start + i) % 24 for i in range(9))
    f = frame.assign(eu=frame.hod.isin(hours))
    g = f.groupby(["coin", "day", "eu"]).y.agg(["mean", "count"]).unstack("eu").dropna()
    g = g[(g[("count", True)] >= MIN_EU) & (g[("count", False)] >= MIN_OFF)]
    d = pd.DataFrame({"d": g[("mean", True)] - g[("mean", False)]}).reset_index()
    return float(daily_cross_section(d, "d").mean())


def block_placebo(panel):
    """Gap contrast for all 24 cyclic 9-hour blocks; rank of the EU block (start 7) from the top (1 = largest)."""
    fr = panel.rename(columns={"g": "y"})[["coin", "day", "hod", "y"]]
    vals = {s: block_contrast(fr, s) for s in range(24)}
    order = sorted(vals, key=lambda s: -vals[s])
    return {"by_start_hour": {str(s): round(v, 4) for s, v in vals.items()}, "eu_rank_from_top": order.index(7) + 1}


# ---------------------------------------------------------------- readers
def pairs():
    with open(SYMBOLS, newline="") as f:
        rows = list(csv.DictReader(f))
    return [(r["key"], r["kraken"], r["hyperliquid"]) for r in rows]


def read_hourly(path):
    """Hourly settlements before the cut, keyed by the covered hour's start (settlement time - 1 h)."""
    if not path.exists():
        return None
    t = pq.read_table(path, columns=["t", "rate_per_hour", "interval_h"], filters=[("t", "<", CUT_MS)]).to_pandas()
    t = t[t.interval_h == 1.0]
    settle = (t.t.to_numpy() + HOUR // 2) // HOUR * HOUR
    s = pd.Series(t.rate_per_hour.to_numpy(), index=settle - HOUR)
    return s[~s.index.duplicated(keep="last")]


def hourly_panel(shift_h=0):
    """Coin-hour rows: gap g = Kraken - HL (bp/day), Kraken level k, HL level h. shift_h moves Kraken's stamps."""
    frames, used = [], []
    for key, ks, hs in pairs():
        k = read_hourly(FUND / "kraken" / "funding" / f"{ks}.parquet")
        h = read_hourly(FUND / "hyperliquid" / "funding" / f"{hs}.parquet")
        if k is None or h is None or len(k) == 0:
            continue
        if shift_h:
            k = pd.Series(k.to_numpy(), index=k.index + shift_h * HOUR)
            k = k[k.index < CUT_MS]
        j = pd.concat({"k": k, "h": h}, axis=1, join="inner")
        if len(j) == 0:
            continue
        idx = j.index.to_numpy()
        frames.append(pd.DataFrame({"coin": key, "day": idx // DAY, "hod": (idx % DAY) // HOUR,
                                    "k": bp_day(j.k), "h": bp_day(j.h), "g": bp_day(j.k - j.h)}))
        used.append(key)
    return pd.concat(frames, ignore_index=True), used


def analytics_daily():
    """Coin-day rows from Kraken analytics: accounts with positions, long share, USD trade volume."""
    rows = []
    for p in sorted((ANALYTICS / "long-short-info").glob("PF_*.json")):
        sym = p.stem
        d = json.loads(p.read_text())
        ts = d["timestamp"]
        keep = [i for i, s in enumerate(ts) if (s + d["interval"]) * 1000 <= CUT_MS]
        lc, sc = d["data"]["longCount"], d["data"]["shortCount"]
        df = pd.DataFrame({"day": [ts[i] * 1000 // DAY for i in keep],
                           "accounts": [float(lc[i]) + float(sc[i]) for i in keep],
                           "long_share": [float(lc[i]) / max(float(lc[i]) + float(sc[i]), 1.0) for i in keep]})
        tv_p = ANALYTICS / "trade-volume" / p.name
        bars_p = FUND / "kraken" / "bars" / p.name.replace(".json", ".parquet")
        if tv_p.exists() and bars_p.exists():
            tv = json.loads(tv_p.read_text())
            keep_v = [i for i, s in enumerate(tv["timestamp"]) if (s + tv["interval"]) * 1000 <= CUT_MS]
            vol = pd.Series([float(tv["data"][i]) for i in keep_v], index=[tv["timestamp"][i] * 1000 // DAY for i in keep_v])
            b = pq.read_table(bars_p, columns=["t", "close"], filters=[("t", "<", CUT_MS)]).to_pandas()
            close = pd.Series(b.close.to_numpy(), index=b.t.to_numpy() // DAY)
            usd = (vol * close.reindex(vol.index)).rename("usd")
            df = df.merge(usd, left_on="day", right_index=True, how="left")
        else:
            df["usd"] = np.nan
        df["coin"] = sym
        rows.append(df)
    a = pd.concat(rows, ignore_index=True)
    a = a[a.accounts > 0]
    a["log_accounts"] = np.log(a.accounts)
    a["log_usd"] = np.log(a.usd.where(a.usd > 0))
    return a


def daily_levels(panel):
    """Coin-day mean gap and Kraken level (bp/day) from hourly rows, coin-days with >= MIN_DAY_HOURS hours."""
    g = panel.groupby(["coin", "day"]).agg(g=("g", "mean"), k=("k", "mean"), n=("g", "size")).reset_index()
    return g[g.n >= MIN_DAY_HOURS]


def iso(day):
    return str(pd.Timestamp(int(day) * DAY, unit="ms").date())


# ---------------------------------------------------------------- power (no outcome mean is computed)
def power():
    panel, used = hourly_panel()
    cd = eu_contrast(panel.rename(columns={"g": "y"})[["coin", "day", "hod", "y"]])
    dd = daily_cross_section(cd, "d")
    x = dd.to_numpy()
    e = x - x.mean()                      # demeaning only for the dispersion; the mean is not reported
    sd = float(np.sqrt(e @ e / len(e)))
    ar1 = float((e[1:] @ e[:-1]) / (e @ e))
    lrv = e @ e / len(e)
    for k in range(1, NW_LAG + 1):
        lrv += 2.0 * (1.0 - k / (NW_LAG + 1.0)) * (e[k:] @ e[:-k]) / len(e)
    se = math.sqrt(lrv / len(e))
    days_k = sorted(set(panel.day))
    first, last = days_k[0], days_k[-1]
    in_fund = [ev[0] for ev in EVENTS if first + W <= day_of(ev[1]) <= last - W + 1]
    a = analytics_daily()
    afirst, alast = int(a.day.min()), int(a.day.max())
    in_an = [ev[0] for ev in EVENTS if afirst + W <= day_of(ev[1]) <= alast - W + 1]
    out = {
        "coins_with_hourly_pairs": len(used), "coin_hours": int(len(panel)),
        "funding_days": [iso(first), iso(last)], "contrast_coin_days": int(len(cd)),
        "contrast_days": int(len(dd)), "coins_per_day_median": float(cd.groupby("day").size().median()),
        "daily_contrast_sd_bp_day": round(sd, 4), "daily_contrast_ar1": round(ar1, 3),
        "nw_se_bp_day": round(se, 4), "mde80_two_sided_5pct_bp_day": round(2.80 * se, 4),
        "events_with_full_funding_windows": in_fund, "analytics_days": [iso(afirst), iso(alast)],
        "events_with_full_analytics_windows": in_an,
        "promotion_events_in_funding_sample": sum(1 for ev in EVENTS if ev[0] in in_fund and ev[0].startswith("E")),
        "note": "dispersion of the daily cross-coin EU-hours contrast of the gap; its mean was not computed",
    }
    print(json.dumps(out, indent=1))
    return out


# ---------------------------------------------------------------- run (one read after the freeze)
def run():
    sha = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    marker = RES / ".read_started"
    if marker.exists():
        raise SystemExit("x_segment_v1 was already read once (results/.read_started)")
    marker.write_text("started\n")
    res = {"prereg_sha256": sha, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}

    # H2: clock segmentation (deciding)
    panel, used = hourly_panel()
    res["coins"] = len(used)
    h2 = {}
    for name, col in (("gap", "g"), ("kraken", "k"), ("hl", "h")):
        cd = eu_contrast(panel.rename(columns={col: "y"})[["coin", "day", "hod", "y"]])
        dd = daily_cross_section(cd, "d")
        m, se, t, n = nw_t(dd.to_numpy())
        months = pd.Series(dd.to_numpy(), index=[iso(d)[:7] for d in dd.index]).groupby(level=0).mean()
        h2[name] = {"mean_bp_day": m, "nw_se": se, "t": t, "days": n,
                    "p_one_sided_pos": norm_sf(t), "months_positive": int((months > 0).sum()),
                    "months": int(len(months)), "by_month": {k: round(v, 4) for k, v in months.items()}}
    adj = holm([h2["gap"]["p_one_sided_pos"], h2["kraken"]["p_one_sided_pos"]])
    h2["gap"]["holm_p"], h2["kraken"]["holm_p"] = float(adj[0]), float(adj[1])
    rob = {}
    for s in (+1, -1):
        p_s, _ = hourly_panel(shift_h=s)
        cd = eu_contrast(p_s.rename(columns={"g": "y"})[["coin", "day", "hod", "y"]])
        m, se, t, n = nw_t(daily_cross_section(cd, "d").to_numpy())
        rob[f"kraken_shift_{s:+d}h"] = {"mean_bp_day": m, "nw_se": se, "t": t, "days": n}
    h2["robustness"] = rob
    prof = panel.groupby("hod")[["g", "k", "h"]].mean()
    prof.to_csv(RES / "hour_profile.csv", float_format="%.5f")
    h2["block_placebo_gap"] = block_placebo(panel)

    def verdict(r):
        if r["t"] < -2.0:
            return "REVERSED"
        return "PASS0" if r["holm_p"] < 0.05 and r["mean_bp_day"] > 0 else "NULL0"
    h2["gap"]["verdict"], h2["kraken"]["verdict"] = verdict(h2["gap"]), verdict(h2["kraken"])
    res["H2"] = h2

    # H1 and H3: windows (descriptive)
    lev = daily_levels(panel)
    series = {"gap": daily_cross_section(lev, "g"), "kraken": daily_cross_section(lev, "k")}
    a = analytics_daily()
    for col in ("log_accounts", "long_share", "log_usd"):
        series[col] = daily_cross_section(a.dropna(subset=[col]), col)
    ev_days = [day_of(e[1]) for e in EVENTS]
    rows = []
    for name, s in series.items():
        pl = placebo(s, ev_days)
        for eid, date, kind, sign, label in EVENTS:
            v = window_change(s, day_of(date))
            pct, p2 = placebo_read(v, pl)
            rows.append({"event": eid, "date": date, "kind": kind, "predicted_sign": sign, "outcome": name,
                         "change": v, "placebo_pct": pct, "placebo_p_two_sided": p2, "placebo_n": len(pl),
                         "placebo_sd": float(pl.std()) if len(pl) else float("nan"),
                         "sign_as_predicted": (bool(np.sign(v) == sign) if np.isfinite(v) else None), "label": label})
    win = pd.DataFrame(rows)
    win.to_csv(RES / "windows.csv", index=False, float_format="%.5f")
    res["windows_computed"] = int(win.change.notna().sum())
    res["windows_as_predicted"] = int(win.sign_as_predicted.fillna(False).astype(bool).sum())
    res["windows_placebo_p_lt_0.10"] = int((win.placebo_p_two_sided < 0.10).sum())
    series_out = pd.DataFrame({k: v for k, v in series.items()})
    series_out.index = [iso(d) for d in series_out.index]
    series_out.to_csv(RES / "daily_series.csv", index_label="day", float_format="%.5f")
    (RES / "summary.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["power", "run"])
    a = ap.parse_args()
    power() if a.cmd == "power" else run()
