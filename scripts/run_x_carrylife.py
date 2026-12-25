"""x_carrylife_v1 (R943): a birth-death model of CARRY_KHL's paying coins on Kraken + Hyperliquid.

CARRY_KHL is R275's book (L14d th5% K20) on R508's 111-coin table (R508 gate 1, R509 forward paper). This lane asks
how long it lives: the age profile of a coin's Kraken-HL gap (T1), the hazard of a held coin's gap dying with cause
covariates (T2), and a slot-aware renewal projection of the book's income under Kraken's listing pace (T3), with a
kill rule frozen on those causes and a forward read (T-FWD). Pure functions: lab/carrylife.py.

Modes
- power (before the freeze): coverage counts, Kraken listings and venue exits per month (births are a gauge), the
  age mix of coin-weeks (listing dates only), D's dispersion and the MDEs. Writes experiments/x_carrylife_v1/
  power.json. It computes no statistic of D by age, no hazard, no projection and runs no book.
- gate0 (once, after the freeze; prereg.verify() first; marker results/.read_started): T1-T3, the "until when"
  table, the kill rule's states on the window, the older-history labels. results/gate0.json, coin_weeks.csv.gz.
- forward (once, on or after 2027-06-30T01:00Z; marker results/.forward_read_started, written after a preflight of
  R509's root): births, deaths and income on 2026-10-01..2027-06-29 from R509's root (carrylane layout) spliced to
  seen warm-up rows from 2026-08-15 (as R877 and R923 read it), against the frozen projection and the kill rule's
  path. results/forward.json.

Data (seen, every row < 2026-10-01, filtered at read time): R926's readers (scripts/run_x_position.py: the funding
panel with `hour` and `settle_ms` < cut, guard pass, HL main dex; pool daily bars; Kraken analytics long/short
counts) and R877's book helpers (scripts/run_x_shortsel.py), both imported read-only. Listing dates from
data/kraken_analytics_20261222/universe.csv and tests/fixtures/kraken_contracts_20261221.csv, used only when before
the cut; neither file's presence or status is used for a death (deaths come from the panel only).

usage: python scripts/run_x_carrylife.py power|gate0
       python scripts/run_x_carrylife.py forward [--root data/xfund_eea_fwd] [--layout carrylane]
"""
import argparse
import importlib.util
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
from lab import carrylife as cl  # noqa: E402
from lab import prereg, xfund  # noqa: E402
from lab.venues import hl_base  # noqa: E402
import run_x_position as rp  # noqa: E402  (R926's frozen readers and per-trade replay, imported unchanged)
import run_x_shortsel as ss  # noqa: E402  (R877's frozen book helpers, imported unchanged)

LANE = ROOT / "experiments" / "x_carrylife_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
POOL = ROOT / "data" / "allvenue_funding"
FUND = POOL / "panel_funding_hourly.parquet"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
ANALYTICS = ROOT / "data" / "kraken_analytics_20261222"
UNIVERSE = ANALYTICS / "universe.csv"
FIXTURE = ROOT / "tests" / "fixtures" / "kraken_contracts_20261221.csv"

DAY, H, WEEK = cl.DAY, cl.H, cl.WEEK
ms = ss.ms
CUT = 1_790_812_800_000                       # 2026-10-01 00:00 UTC: no row at or after is read in power/gate0
assert CUT == ms("2026-10-01")
PANEL_START = ms("2025-12-17")                # Kraken's first panel row is 2025-12-17 08:00
K, L, TH = 20, 14, 0.05                       # R275 / R508: L14d th5% K20 on the 111-coin table
BOOK_FIRST_WEEK = ms("2026-01-05")            # the first Monday week whose 7 days all have book rows (book 12-31)
FIT_END = ms("2026-06-01")                    # T2/T3: fit on weeks before, score from
LAST_WEEK = ms("2026-09-21")                  # the last full week before the cut
TRAIL_WEEKS = 13                              # kill rule: profile on the 13 latest book weeks (one quarter)
PACE_MONTHS = 6                               # kill rule: births pace = eligible listings of the last 6 months / 6
KILL_H = 3                                    # kill rule: projected income = mean of the next 3 months
HALF_LIFE = 5.6                               # months, AB-D: mean of R923's 5.1 and R883's 6.1 (published)
LAG_M = TRAIL_WEEKS * 7 / 2.0 / cl.MONTH_DAYS  # the 13-week window's centre before its origin, months
HORIZON = 60                                  # months projected for "until when"
WINS_Q = 0.99                                 # |D| winsorized at its pooled 99th percentile (T1 slope)
RIDGE = 1.0                                   # T2: ridge on standardized covariates (not tuned)
B = 2000
SEED = 20261225
MIN_HOURS = 84                                # a coin-week's D needs half its 168 hours matched and settled
COVS = ["log_age", "log_oi", "d_log_oi_4w", "z_lsr", "log_kraken_vol", "n_other_venues", "log_hl_vol"]
BASE = ["trail_signed_D"]
FWD_WARM = ss.FWD_WARM                        # 2026-08-15: seen rows spliced in for the lookback and the guard
FWD_END = ms("2027-06-30")                    # the last close and settlement of the forward window
READ_FROM = FWD_END + H                       # 2027-06-30T01:00Z
FWD_FIRST_WEEK = ms("2026-10-05")
FWD_LAST_WEEK = ms("2027-06-21")
PREFLIGHT_EXIT = 3


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R508 = _load("run_xfund_eea_r508", ROOT / "scripts" / "run_xfund_eea.py")   # R508's symbol rule (read-only)


def utc(t):
    return pd.Timestamp(int(t), unit="ms").strftime("%Y-%m-%d")


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- listing dates, births gauge, venue exits
def kraken_base(sym):
    b = sym[3:-3] if sym.startswith("PF_") and sym.endswith("USD") else sym
    return "BTC" if b == "XBT" else b


def panel_spans(cut=CUT):
    """Per (venue, symbol, asset) of Kraken and HL main dex: first and last `hour` (rows < cut on both columns)."""
    t = pq.read_table(FUND, columns=["venue", "symbol", "asset", "hour"],
                      filters=[("venue", "in", ["kraken", "hyperliquid"]), ("hour", "<", cut),
                               ("settle_ms", "<", cut)]).to_pandas()
    assert t["hour"].max() < cut
    t = t[~((t.venue == "hyperliquid") & t.symbol.str.contains(":"))]
    return t.groupby(["venue", "symbol", "asset"])["hour"].agg(["min", "max"]).reset_index()


def listing_dates(spans):
    """{kraken symbol: (listed_ms, source)}: universe.csv, else the fixture (only dates < cut), else the first panel
    row. No file's presence or status is used for anything else."""
    u = pd.read_csv(UNIVERSE)
    f = pd.read_csv(FIXTURE)
    f = f[f.listed_ms < CUT]
    out = {}
    for _, r in spans[spans.venue == "kraken"].iterrows():
        a = u[u.symbol == r.symbol]
        b = f[f.symbol == r.symbol]
        if len(a) and int(a.listed_ms.iloc[0]) < CUT:
            out[r.symbol] = (int(a.listed_ms.iloc[0]), "universe.csv")
        elif len(b):
            out[r.symbol] = (int(b.listed_ms.iloc[0]), "fixture<cut")
        else:
            out[r.symbol] = (int(r["min"]), "first_panel_row")
    return out


def births_gauge(spans):
    """Kraken symbols first seen after the panel's first day, by month and by R508's rule (eligible: base not in
    NOT_CRYPTO and HL main dex lists it by the symbol rule); the gauge of Kraken's listing pace."""
    k, h = spans[spans.venue == "kraken"], spans[spans.venue == "hyperliquid"]
    hl = {R508.norm(hl_base(c)) for c in h.symbol}
    new = k[k["min"] > PANEL_START + DAY].copy()
    new["base"] = new.symbol.map(kraken_base)
    new["eligible"] = new.base.map(lambda b: b not in R508.NOT_CRYPTO and R508.norm(b) in hl)
    new["month"] = pd.to_datetime(new["min"], unit="ms").dt.strftime("%Y-%m")
    months = (CUT - PANEL_START) / DAY / cl.MONTH_DAYS
    return new, months


def eligible_births_ms(spans):
    new, _ = births_gauge(spans)
    return np.sort(new[new.eligible]["min"].to_numpy(np.int64))


def pace_at(origin_ms, birth_ms, months=PACE_MONTHS):
    lo = origin_ms - months * cl.MONTH_DAYS * DAY
    return float(((birth_ms >= lo) & (birth_ms < origin_ms)).sum()) / months


# ---------------------------------------------------------------- the coin-week panel
def gap_hours(table, lo, hi):
    """{key: frame(hour, rk, rh)} of hours where both venues settled a guard-pass row (hour and settle_ms < hi)."""
    t = pq.read_table(FUND, columns=["venue", "symbol", "hour", "settle_ms", "rate_per_hour", "settled"],
                      filters=[("venue", "in", ["kraken", "hyperliquid"]), ("hour", ">=", lo), ("hour", "<", hi),
                               ("settle_ms", "<", hi), ("guard", "=", "pass"), ("settled", "=", True)]).to_pandas()
    assert not len(t) or (t["hour"].max() < hi and t["settle_ms"].max() < hi)
    t = t[~((t.venue == "hyperliquid") & t.symbol.str.contains(":"))]
    k = {s: g.drop_duplicates("hour").set_index("hour")["rate_per_hour"]
         for s, g in t[t.venue == "kraken"].groupby("symbol")}
    h = {s: g.drop_duplicates("hour").set_index("hour")["rate_per_hour"]
         for s, g in t[t.venue == "hyperliquid"].groupby("symbol")}
    out = {}
    for _, r in table.iterrows():
        if r.kraken not in k or r.hyperliquid not in h:
            continue
        j = pd.concat([k[r.kraken].rename("rk"), h[r.hyperliquid].rename("rh")], axis=1, join="inner").sort_index()
        out[r.key] = pd.DataFrame({"hour": j.index.to_numpy(np.int64), "rk": j.rk.to_numpy(), "rh": j.rh.to_numpy()})
    return out


def gap_panel(keys, gh, weeks):
    """(D, side) coins x weeks: D = weekly mean gap (bp/day), side from the matched hours of the 14 days before the
    week's start (>= 168 hours, half of 336)."""
    C, W = len(keys), len(weeks)
    D, side = np.full((C, W), np.nan), np.full((C, W), np.nan)
    for i, c in enumerate(keys):
        g = gh.get(c)
        if g is None or not len(g):
            continue
        D[i] = cl.weekly_gap(g.hour, g.rk, g.rh, weeks, MIN_HOURS)
        d = (g.rk - g.rh).to_numpy()
        hh = g.hour.to_numpy(np.int64)
        for j, s in enumerate(weeks):
            m = (hh >= s - 14 * DAY) & (hh < s)
            if m.sum() >= 168:
                side[i, j] = float(np.sign(d[m].sum()))
    return D, side


def other_venues(assets, weeks, cut):
    """coins x weeks: the number of panel venues other than Kraken, Hyperliquid (and spot or dated series) with a row
    for the coin's asset in the week."""
    t = pq.read_table(FUND, columns=["venue", "asset", "hour"],
                      filters=[("hour", ">=", int(weeks[0])), ("hour", "<", min(cut, int(weeks[-1]) + WEEK)),
                               ("settle_ms", "<", cut), ("asset", "in", sorted(set(assets)))]).to_pandas()
    assert not len(t) or t["hour"].max() < cut
    t = t[~t.venue.isin(["kraken", "hyperliquid"]) & ~t.venue.str.contains("spot|dated|xperp")]   # exchanges
    t["w"] = np.searchsorted(np.asarray(weeks), t["hour"].to_numpy(np.int64), side="right") - 1
    n = t.groupby(["asset", "w"]).venue.nunique()
    out = np.zeros((len(assets), len(weeks)))
    for i, a in enumerate(assets):
        if a in n.index.get_level_values(0):
            s = n.loc[a]
            out[i, s.index.to_numpy()] = s.to_numpy()
    return out


def bars_weekly_usd(prices, syms, weeks):
    """coins x weeks: log1p of the mean daily USD volume (volume x close, daily bars opening in the week)."""
    out = np.full((len(syms), len(weeks)), np.nan)
    for i, s in enumerate(syms):
        b = prices.get(s)
        if b is None or not len(b):
            continue
        t = b["t"].to_numpy(np.int64)
        usd = (b["volume"] * b["close"]).to_numpy(np.float64)
        j = np.searchsorted(np.asarray(weeks), t, side="right") - 1
        ok = (j >= 0) & (t < np.asarray(weeks)[j.clip(0)] + WEEK)
        if ok.any():
            s_ = np.bincount(j[ok], weights=usd[ok], minlength=len(weeks))
            n_ = np.bincount(j[ok], minlength=len(weeks))
            out[i] = np.where(n_ > 0, np.log1p(s_ / np.maximum(n_, 1)), np.nan)
    return out


def open_interest(syms, kprices, weeks, cut_s):
    """coins x weeks: log of Kraken's USD open interest at the week's end (the last daily bucket ending at or before
    it: OI close x that day's Kraken close); buckets end at or before the fetch cut (asserted)."""
    out = np.full((len(syms), len(weeks)), np.nan)
    for i, s in enumerate(syms):
        p = ANALYTICS / "daily" / "open-interest" / f"{s}.json"
        b = kprices.get(s)
        if not p.exists() or b is None or not len(b):
            continue
        d = json.loads(p.read_text())
        ts = np.asarray(d["timestamp"], np.int64)
        if not len(ts):
            continue
        assert int(ts.max()) + int(d["interval"]) <= cut_s, f"{s}: an OI bucket ends after the cut"
        oi = np.array([float(x[3]) for x in d["data"]])
        px = pd.Series(b["close"].to_numpy(), index=b["t"].to_numpy(np.int64))
        px = px[~px.index.duplicated(keep="first")]
        usd = oi * px.reindex(ts * 1000).to_numpy()
        end = (ts + 86400) * 1000
        for j, w in enumerate(weeks):
            m = np.flatnonzero(end <= w + WEEK)
            if len(m) and np.isfinite(usd[m[-1]]) and usd[m[-1]] > 0:
                out[i, j] = math.log(usd[m[-1]])
    return out


def universe_mask(table, spans, weeks):
    """coins x weeks: both legs have panel rows spanning part of the week (first row before its end, last row at or
    after its start); the venue-exit rule of a death."""
    k = spans[spans.venue == "kraken"].set_index("symbol")
    h = spans[spans.venue == "hyperliquid"].set_index("symbol")
    out = np.zeros((len(table), len(weeks)), bool)
    for i, r in enumerate(table.itertuples()):
        if r.kraken not in k.index or r.hyperliquid not in h.index:
            continue
        first = max(int(k.loc[r.kraken, "min"]), int(h.loc[r.hyperliquid, "min"]))
        last = min(int(k.loc[r.kraken, "max"]), int(h.loc[r.hyperliquid, "max"]))
        out[i] = (first < weeks + WEEK) & (last >= weeks)
    return out


def book_seen(u, zmap):
    """R275's book through R926's per-trade replay (PosBook 'r275' = lab.xfund's Book), checked against R877's
    run_book day by day."""
    w0 = xfund.window_start(u, [0, 1], L)
    rows, trades, _ = rp.run_variant(u, zmap, "r275", w0, K)
    rb, _ = ss.run_book(u, K, w0)
    assert np.allclose(rows.gross.to_numpy(), rb.gross.to_numpy(), atol=1e-12)
    assert (rows.legs.to_numpy() == rb.legs.to_numpy()).all()
    return rows, trades, w0


def coin_weeks_from_book(keys, rows, trades, w0, t0, weeks):
    """held, contributions {cost: coins x weeks} and the daily per-coin net check against the book."""
    day_ms = t0 + rows["day"].to_numpy(np.int64) * DAY
    contrib, held = {}, None
    for c, cv in cl.COSTS.items():
        net, hd = cl.coin_day_net(trades, keys, w0, len(rows), K, cv)
        book = ss.net_bp(rows, K, cv).to_numpy()
        assert np.allclose(net.sum(axis=0), book, atol=1e-9), "per-coin net does not add up to the book"
        contrib[c] = cl.weekly_contribution(net, day_ms, weeks)
        held = cl.held_weekly(hd, day_ms, weeks)
    return held, contrib, day_ms


def build_seen():
    """Everything T1-T3 read, on the seen window (rows < 2026-10-01)."""
    u, table, prices, tab, pos, zmap = rp.load_seen()
    keys = table["key"].tolist()
    spans = panel_spans()
    lst = listing_dates(spans)
    weeks = cl.week_starts(PANEL_START + 8 * H, CUT)
    rows, trades, w0 = book_seen(u, zmap)
    held, contrib, day_ms = coin_weeks_from_book(keys, rows, trades, w0, rp.T0, weeks)
    inu = universe_mask(table, spans, weeks)
    listed = np.array([lst.get(s, (np.nan, ""))[0] for s in table.kraken], np.float64)
    kspan = spans[spans.venue == "kraken"].set_index("symbol")
    new_listing = np.array([s in kspan.index and int(kspan.loc[s, "min"]) > PANEL_START + DAY for s in table.kraken])
    age_w = cl.age_weeks(weeks[None, :], listed[:, None])
    age_m = cl.age_months(weeks[None, :], listed[:, None])
    bkt = np.where(inu, cl.bucket(age_m), -1)
    gh = gap_hours(table, rp.T0, CUT)
    D, side = gap_panel(keys, gh, weeks)
    sD = side * D
    assets = [str(kspan.loc[s, "asset"]) if s in kspan.index else "" for s in table.kraken]
    cov = {"log_age": cl.log_age(age_w),
           "log_oi": open_interest(table.kraken.tolist(), prices["kraken"], weeks, CUT // 1000),
           "z_lsr": np.array([[float(zmap[k][int((w + WEEK - rp.T0) // DAY)]) if k in zmap and
                               int((w + WEEK - rp.T0) // DAY) < len(zmap[k]) else np.nan for w in weeks]
                              for k in keys]),
           "log_kraken_vol": bars_weekly_usd(prices["kraken"], table.kraken.tolist(), weeks),
           "n_other_venues": other_venues(assets, weeks, CUT),
           "log_hl_vol": bars_weekly_usd(prices["hyperliquid"], table.hyperliquid.tolist(), weeks)}
    lo = cov["log_oi"]
    d4 = np.full_like(lo, np.nan)
    d4[:, 4:] = lo[:, 4:] - lo[:, :-4]
    cov["d_log_oi_4w"] = d4
    cov["trail_signed_D"] = cl.trailing_mean(sD, 4)
    y, typ = cl.death_outcome(held, inu)
    return {"table": table, "keys": keys, "weeks": weeks, "rows": rows, "trades": trades, "w0": w0,
            "held": held, "contrib": contrib, "inu": inu, "listed": listed, "new_listing": new_listing,
            "age_w": age_w, "age_m": age_m, "bkt": bkt, "D": D, "sD": sD, "side": side, "cov": cov, "y": y,
            "typ": typ, "spans": spans, "listing_src": {s: lst.get(s, (None, "none"))[1] for s in table.kraken},
            "day_ms": day_ms}


# ---------------------------------------------------------------- T1
def t1(S):
    wk = S["weeks"]
    book_w = (wk >= BOOK_FIRST_WEEK) & (wk <= LAST_WEEK)
    m = S["inu"] & (S["bkt"] >= 0) & book_w[None, :]
    out = {"coin_weeks": int(m.sum()), "coins": int(m.any(axis=1).sum()), "weeks": int(book_w.sum())}
    out["profile"] = {c: cl.profile(S["bkt"], S["held"], S["contrib"][c], m) for c in cl.COSTS}
    absD, sD = np.abs(S["D"]), S["sD"]
    gap = []
    for j, b in enumerate(cl.BUCKETS):
        s = m & (S["bkt"] == j) & np.isfinite(S["D"])
        gap.append({"bucket": b, "coin_weeks": int(s.sum()), "coins": int(s.any(axis=1).sum()),
                    "mean_abs_D_bp": float(absD[s].mean()) if s.any() else float("nan"),
                    "mean_signed_D_bp": float(np.nanmean(sD[s])) if s.any() else float("nan")})
    out["gap_by_bucket"] = gap
    s = m & np.isfinite(S["D"])
    ci, wi = np.nonzero(s)
    cap = float(np.quantile(absD[s], WINS_Q))
    yv = np.minimum(absD[s], cap)
    x = S["cov"]["log_age"][s]
    r = cl.twoway_fe_slope(yv, x, wi, ci)
    beta, se, t = float(r["beta"][0]), float(r["se"][0]), float(r["t"][0])
    out["slope_absD_log_age"] = {"beta_bp_per_log_week": beta, "se": se, "t": t, "n": r["n"], "weeks": r["weeks"],
                                 "coins": r["coins"], "winsor_cap_bp": cap,
                                 "p_one_sided_neg": cl.norm_sf(-t) if np.isfinite(t) else float("nan")}
    s2 = s & np.isfinite(sD)
    ci2, wi2 = np.nonzero(s2)
    r2 = cl.twoway_fe_slope(np.clip(sD[s2], -cap, cap), S["cov"]["log_age"][s2], wi2, ci2)
    out["label_slope_signedD_log_age"] = {"beta": float(r2["beta"][0]), "se": float(r2["se"][0]),
                                          "t": float(r2["t"][0]), "n": r2["n"]}
    return out


def label_krakenhist(table, listed):
    """Older history: |D| on log age with week FE on KRAKENHIST's 2024-01-01..2025-12-16 rebuild (R920's frozen
    reconstruction, OHLC4 lag 0), coin-days admitted by its T0 (trailing 30-day median Kraken USD volume >= V*)."""
    xr = _load("x_krakenhist_read", ROOT / "scripts" / "x_krakenhist_read.py")
    rk = xr.rk
    v_star = float(json.loads((ROOT / "experiments" / "x_krakenhist_v1" / "results" / "summary.json")
                              .read_text())["v_star"])
    lo, hi = rk.OOS0, rk.OOS1
    weeks = cl.week_starts(lo, hi)
    hl = pq.read_table(FUND, columns=["symbol", "settle_ms", "rate_per_hour"],
                       filters=[("venue", "=", "hyperliquid"), ("hour", ">=", lo - DAY), ("hour", "<", hi),
                                ("settle_ms", "<", hi), ("guard", "=", "pass")]).to_pandas()
    hl = hl.drop_duplicates(["symbol", "settle_ms"])
    rows = []
    for i, r in enumerate(table.itertuples()):
        if not np.isfinite(listed[i]):
            continue
        rec = xr.recon_funding(r.kraken)
        if rec is None or not len(rec):
            continue
        adm = rk.usd_volume_trailing(r.kraken, lo, hi)
        ok_days = set(adm.index[adm >= v_star].tolist())
        if not ok_days:
            continue
        h = hl[hl.symbol == r.hyperliquid]
        j = rec.merge(h, left_on="t", right_on="settle_ms", how="inner")
        hour = j.t.to_numpy(np.int64) - H
        keep = np.isin((hour // DAY) * DAY, list(ok_days))
        if keep.sum() < MIN_HOURS:
            continue
        g = cl.weekly_gap(hour[keep], j.rate.to_numpy()[keep], j.rate_per_hour.to_numpy()[keep], weeks, MIN_HOURS)
        for w in np.flatnonzero(np.isfinite(g)):
            rows.append((i, w, abs(g[w]), float(cl.log_age(cl.age_weeks(weeks[w], listed[i])))))
    if not rows:
        return {"coin_weeks": 0}
    a = np.array(rows)
    keep = cl.age_weeks(weeks[a[:, 1].astype(int)], listed[a[:, 0].astype(int)]) >= 0
    a = a[keep]
    cap = float(np.quantile(a[:, 2], WINS_Q))
    r = cl.twoway_fe_slope(np.minimum(a[:, 2], cap), a[:, 3], a[:, 1].astype(int), a[:, 0].astype(int))
    ages_m = cl.age_months(weeks[a[:, 1].astype(int)], listed[a[:, 0].astype(int)])
    prof = []
    for j, b in enumerate(cl.BUCKETS):
        s = cl.bucket(ages_m) == j
        prof.append({"bucket": b, "coin_weeks": int(s.sum()), "mean_abs_D_bp": float(a[s, 2].mean()) if s.any()
                     else float("nan")})
    return {"window": [utc(lo), utc(hi - DAY)], "v_star_usd": v_star, "coin_weeks": int(len(a)),
            "coins": int(len(set(a[:, 0].astype(int)))), "beta_bp_per_log_week": float(r["beta"][0]),
            "se": float(r["se"][0]), "t": float(r["t"][0]), "winsor_cap_bp": cap, "profile": prof}


def label_euperps():
    """Older history: One Trading's and Bitstamp's gap against HL (R878's frozen loaders) by weeks since the venue's
    first full gap day and since the coin's, in 4-week blocks (venue age is calendar time for one venue)."""
    E = _load("run_x_euperps", ROOT / "scripts" / "run_x_euperps.py")
    out = {}
    for venue, coins in (("bitstamp", E.BS_COINS), ("onetrading", sorted(set(E.OT_USD) | set(E.OT_EUR)))):
        days = E.T0 + np.arange(E.ND) * DAY
        per = {}
        for c in coins:
            x = E.bs_funding(c) if venue == "bitstamp" else E.ot_funding(c)
            hh = E.pool_rows("hyperliquid", c, "funding")
            if x is None or not len(x) or hh is None or not len(hh):
                continue
            fv, nv = E.daily_bp(x.t, x.rate)
            fh, nh = E.daily_bp(hh.t, hh.rate)
            g = E.gap(fv, nv, fh, nh, E.FULL[venue], 24)
            if np.isfinite(g).any():
                per[c] = g
        if not per:
            continue
        first_v = min(int(np.flatnonzero(np.isfinite(g))[0]) for g in per.values())
        blocks_v, blocks_c = {}, {}
        for c, g in per.items():
            fc = int(np.flatnonzero(np.isfinite(g))[0])
            for d in np.flatnonzero(np.isfinite(g)):
                blocks_v.setdefault(int((d - first_v) // 28), []).append(abs(g[d]))
                blocks_c.setdefault(int((d - fc) // 28), []).append(abs(g[d]))
        prof = lambda bl: [{"weeks_from": 4 * k, "coin_days": len(v), "mean_abs_gap_bp": float(np.mean(v))}  # noqa
                           for k, v in sorted(bl.items())]
        out[venue] = {"coins": sorted(per), "venue_first_full_day": utc(days[first_v]),
                      "by_venue_age_4w": prof(blocks_v), "by_coin_age_on_venue_4w": prof(blocks_c)}
    return out


# ---------------------------------------------------------------- T2
def design(S, mask, cols):
    return np.column_stack([S["cov"][c][mask] for c in cols])


def t2(S):
    wk = S["weeks"]
    W = len(wk)
    wmat = np.broadcast_to(np.arange(W), S["held"].shape)
    s_w = np.broadcast_to(wk, S["held"].shape)
    risk = S["held"] & np.isfinite(S["y"]) & (s_w >= BOOK_FIRST_WEEK)
    fit = risk & (s_w <= FIT_END - 5 * WEEK)
    score = risk & (s_w >= FIT_END) & (s_w <= LAST_WEEK - 4 * WEEK)
    out = {"at_risk_weeks": int(risk.sum()), "deaths": int(S["y"][risk].sum()),
           "deaths_gap": int(((S["typ"] == 1) & risk).sum()), "deaths_venue": int(((S["typ"] == 2) & risk).sum()),
           "fit": {"weeks": int(fit.sum()), "deaths": int(S["y"][fit].sum())},
           "score": {"weeks": int(score.sum()), "deaths": int(S["y"][score].sum())}}
    yf, ys = S["y"][fit], S["y"][score]
    groups = wmat[score]

    def model(cols):
        Xf, Xs = cl.standardize(design(S, fit, cols), design(S, score, cols))
        b = cl.logit_fit(Xf, yf, RIDGE)
        return b, cl.logit_predict(Xs, b)

    if yf.sum() < 3 or ys.sum() < 1 or (ys == 0).sum() < 1:
        out["verdict_input"] = "too few events"
        return out
    bb, pb = model(BASE)
    bf, pf = model(BASE + COVS)
    out["baseline"] = {"auc": cl.auc(ys, pb), "brier": cl.brier(ys, pb), "coef": bb.tolist()}
    out["full"] = {"auc": cl.auc(ys, pf), "brier": cl.brier(ys, pf),
                   "coef_standardized": dict(zip(["intercept"] + BASE + COVS, bf.tolist()))}
    d_auc = out["full"]["auc"] - out["baseline"]["auc"]
    d_brier = out["full"]["brier"] - out["baseline"]["brier"]
    da, db = [], []
    for idx in cl.block_draws(groups, B, SEED):
        da.append(cl.auc(ys[idx], pf[idx]) - cl.auc(ys[idx], pb[idx]))
        db.append(cl.brier(ys[idx], pf[idx]) - cl.brier(ys[idx], pb[idx]))
    da, db = np.array(da), np.array(db)
    fin = np.isfinite(da)
    out["d_auc"] = float(d_auc)
    out["d_brier"] = float(d_brier)
    out["d_auc_ci95"] = [float(np.quantile(da[fin], 0.025)), float(np.quantile(da[fin], 0.975))]
    out["d_brier_ci95"] = [float(np.quantile(db, 0.025)), float(np.quantile(db, 0.975))]
    out["p_d_auc_le_0"] = float((da[fin] <= 0).mean())
    single = {}
    for c in COVS:
        _, pc = model(BASE + [c])
        d = []
        for idx in cl.block_draws(groups, 500, SEED + 1):
            d.append(cl.auc(ys[idx], pc[idx]) - cl.auc(ys[idx], pb[idx]))
        d = np.array(d)
        d = d[np.isfinite(d)]
        single[c] = {"d_auc": float(cl.auc(ys, pc) - out["baseline"]["auc"]),
                     "ci95": [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))],
                     "d_brier": float(cl.brier(ys, pc) - out["baseline"]["brier"])}
    out["label_single_cause"] = single
    cnt = {}
    for j in range(W):
        cnt[utc(wk[j])] = {"held": int(S["held"][:, j].sum()), "deaths_after": int(np.nansum(S["y"][:, j]))}
    out["weekly_counts"] = cnt
    return out


# ---------------------------------------------------------------- T3, projections, the kill rule
def month_means(day_ms, x, months):
    """{YYYY-MM: mean of x over the days of that month} for the given months."""
    lab_ = pd.to_datetime(day_ms, unit="ms").strftime("%Y-%m")
    s = pd.Series(np.asarray(x, float), index=lab_)
    return {m: float(s[s.index == m].mean()) if (s.index == m).any() else float("nan") for m in months}


def estimate(S, est_mask_w, cost="2x"):
    """q, g by age bucket and S* (coins held per week) on the chosen weeks' coin-weeks in the universe."""
    m = S["inu"] & (S["bkt"] >= 0) & est_mask_w[None, :]
    prof = cl.profile(S["bkt"], S["held"], S["contrib"][cost], m)
    q = np.array([p["q"] for p in prof])
    g = np.array([p["g"] for p in prof])
    s_star = float(S["held"][:, est_mask_w].sum(axis=0).mean())
    return q, g, s_star, prof


def origin_coins(S, origin):
    """Ages (months) at the origin of the coins in the universe in the last week before it."""
    j = int(np.flatnonzero(S["weeks"] + WEEK <= origin)[-1])
    c = S["inu"][:, j] & np.isfinite(S["listed"])
    return cl.age_months(origin, S["listed"][c])


def kill_path(S, births_ms, origins):
    """The frozen kill rule at each origin (the first day of the month after a month-end): profile on the 13
    latest book weeks ending at or before the origin, births at the last 6 months' eligible pace, projected income =
    mean of the next 3 months (no decay prior); states by lab.carrylife.kill_states."""
    wk = S["weeks"]
    vals = []
    for o in origins:
        done = np.flatnonzero((wk + WEEK <= o) & (wk >= BOOK_FIRST_WEEK) & S["book_week"])
        if len(done) < TRAIL_WEEKS:
            vals.append(float("nan"))
            continue
        est = np.zeros(len(wk), bool)
        est[done[-TRAIL_WEEKS:]] = True
        q, g, s_star, _ = estimate(S, est)
        p = cl.project(origin_coins(S, o), q, g, s_star, pace_at(o, births_ms), KILL_H)
        vals.append(float(p.mean()))
    return vals, cl.kill_states(vals)


def bootstrap_mae(day_ms, x, months, fc_a, fc_b, seed=SEED):
    """MAE over months of forecast a minus forecast b against the monthly means of daily x, and its bootstrap:
    7-day blocks resampled with replacement inside each month. Returns (diff, p of diff >= 0, ci95)."""
    lab_ = pd.to_datetime(day_ms, unit="ms").strftime("%Y-%m").to_numpy()
    x = np.asarray(x, float)
    blocks = {m: [np.flatnonzero(lab_ == m)[i:i + 7] for i in range(0, int((lab_ == m).sum()), 7)] for m in months}
    a, b = np.asarray(fc_a, float), np.asarray(fc_b, float)
    real = np.array([x[lab_ == m].mean() for m in months])
    diff = float(np.mean(np.abs(real - a)) - np.mean(np.abs(real - b)))
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        r = []
        for m in months:
            bl = blocks[m]
            pick = rng.integers(0, len(bl), size=len(bl))
            r.append(np.concatenate([bl[i] for i in pick]).tolist())
        rr = np.array([x[np.array(ix)].mean() for ix in r])
        d.append(np.mean(np.abs(rr - a)) - np.mean(np.abs(rr - b)))
    d = np.array(d)
    return diff, float((d >= 0).mean()), [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))], real.tolist()


def t3(S, births_ms):
    wk = S["weeks"]
    est = (wk >= BOOK_FIRST_WEEK) & (wk + WEEK <= FIT_END) & S["book_week"]
    q, g, s_star, prof = estimate(S, est)
    pace = float(((births_ms >= PANEL_START) & (births_ms < FIT_END)).sum()) / ((FIT_END - PANEL_START) / DAY /
                                                                                cl.MONTH_DAYS)
    ages = origin_coins(S, FIT_END)
    p_ab = cl.project(ages, q, g, s_star, pace, 4)
    p_abd = cl.project(ages, q, g, s_star, pace, 4, HALF_LIFE, LAG_M)
    rows = S["rows"]
    net2 = ss.net_bp(rows, K, cl.COSTS["2x"]).to_numpy()
    dm = S["day_ms"]
    last13 = (dm >= FIT_END - TRAIL_WEEKS * WEEK) & (dm < FIT_END)
    pers = float(net2[last13].mean())
    months = ["2026-06", "2026-07", "2026-08", "2026-09"]
    sel = (dm >= FIT_END) & (dm < CUT)
    diff, p, ci, real = bootstrap_mae(dm[sel], net2[sel], months, p_ab, np.full(4, pers))
    d2, p2, ci2, _ = bootstrap_mae(dm[sel], net2[sel], months, p_abd, np.full(4, pers), SEED + 7)
    by_cost = {}
    for c, cv in cl.COSTS.items():
        qc, gc, sc, _ = estimate(S, est, c)
        nc = ss.net_bp(rows, K, cv).to_numpy()
        by_cost[c] = {"projection_AB": cl.project(ages, qc, gc, sc, pace, 4).tolist(),
                      "realised": [month_means(dm[sel], nc[sel], months)[m] for m in months],
                      "persistence": float(nc[last13].mean())}
    return {"fit_weeks": int(est.sum()), "s_star": s_star, "q": q.tolist(), "g_2x": g.tolist(), "profile_fit": prof,
            "births_pace_per_month": pace, "coins_at_origin": int(len(ages)), "months": months,
            "projection_AB": p_ab.tolist(), "persistence": pers, "realised": real,
            "mae_AB_minus_persistence": diff, "p_one_sided": p, "ci95": ci,
            "label_projection_ABD_contaminated": p_abd.tolist(), "label_mae_ABD_minus_persistence": d2,
            "label_p_ABD": p2, "label_ci95_ABD": ci2, "by_cost": by_cost}


def until_when(S, births_ms):
    """From the window's end: the kill rule's estimator at origin 2026-10-01, three birth paces, AB and AB-D."""
    wk = S["weeks"]
    done = np.flatnonzero((wk + WEEK <= CUT) & (wk >= BOOK_FIRST_WEEK) & S["book_week"])
    est = np.zeros(len(wk), bool)
    est[done[-TRAIL_WEEKS:]] = True
    mean_pace = float(((births_ms >= PANEL_START) & (births_ms < CUT)).sum()) / ((CUT - PANEL_START) / DAY /
                                                                                 cl.MONTH_DAYS)
    ages = origin_coins(S, CUT)
    out = {"origin": utc(CUT), "estimation_weeks": [utc(wk[done[-TRAIL_WEEKS]]), utc(wk[done[-1]])],
           "coins_at_origin": int(len(ages)), "mean_pace_per_month": mean_pace, "paths": {}}
    months = pd.date_range("2026-10-01", periods=HORIZON, freq="MS").strftime("%Y-%m").tolist()
    for c in cl.COSTS:
        q, g, s_star, prof = estimate(S, est, c)
        out.setdefault("profile_last13", {})[c] = prof
        out.setdefault("s_star", {})[c] = s_star
        for pname, pace in (("mean", mean_pace), ("half", mean_pace / 2.0), ("none", 0.0)):
            for model, hl in (("AB", None), ("ABD", HALF_LIFE)):
                p = cl.project(ages, q, g, s_star, pace, HORIZON, hl, LAG_M if hl else 0.0)
                roll = np.array([p[i:i + KILL_H].mean() for i in range(HORIZON - KILL_H + 1)])
                st = cl.kill_states(roll) if c == "2x" else None
                out["paths"][f"{c}_{model}_{pname}"] = {
                    "monthly": p.tolist(), "first_month": months[0],
                    "months_until_watch": cl.months_until(st, "WATCH") if st else None,
                    "months_until_kill": cl.months_until(st) if st else None,
                    "month_below_cash": next((months[i] for i in range(HORIZON) if p[i] < cl.CASH_BP), None)}
    return out


# ---------------------------------------------------------------- power (before the freeze)
def mode_power():
    spans = panel_spans()
    table = pd.read_csv(SYMBOLS)
    new, months = births_gauge(spans)
    lst = listing_dates(spans)
    weeks = cl.week_starts(PANEL_START + 8 * H, CUT)
    book_w = (weeks >= BOOK_FIRST_WEEK) & (weeks <= LAST_WEEK)
    inu = universe_mask(table, spans, weeks)
    listed = np.array([lst.get(s, (np.nan, ""))[0] for s in table.kraken], np.float64)
    age_m = cl.age_months(weeks[None, :], listed[:, None])
    bkt = np.where(inu, cl.bucket(age_m), -1)
    m = inu & (bkt >= 0) & book_w[None, :]
    out = {"made_utc": now_utc(), "cut_ms": CUT,
           "note": "coverage, listing and exit counts, D's dispersion only: no statistic of D by age, no hazard, no "
                   "projection, no book",
           "table_coins": int(len(table)), "table_coins_with_rows_before_cut": int(inu.any(axis=1).sum()),
           "weeks_all": int(len(weeks)), "weeks_book": int(book_w.sum()),
           "first_week": utc(weeks[0]), "last_week": utc(weeks[-1]),
           "coin_weeks_by_bucket": {b: int((m & (bkt == j)).sum()) for j, b in enumerate(cl.BUCKETS)},
           "coins_by_bucket_first_book_week": {b: int((m[:, int(np.argmax(book_w))] & (bkt[:, int(np.argmax(book_w))]
                                                                                     == j)).sum())
                                               for j, b in enumerate(cl.BUCKETS)},
           "listing_date_sources": pd.Series([lst.get(s, (None, "none"))[1] for s in table.kraken]).value_counts()
           .to_dict()}
    kspan = spans[spans.venue == "kraken"]
    out["kraken_symbols"] = {"total": int(len(kspan)), "present_at_start": int((kspan["min"] <= PANEL_START + DAY)
                                                                               .sum()),
                             "new": int(len(new)), "new_eligible_r508_rule": int(new.eligible.sum()),
                             "new_by_month": new.groupby("month").size().to_dict(),
                             "new_eligible_by_month": new[new.eligible].groupby("month").size().to_dict(),
                             "new_symbols": new[["symbol", "month", "eligible"]].values.tolist(),
                             "window_months": months}
    last_week_start = int(weeks[-1])
    out["venue_exits_before_last_week"] = {
        v: int((spans[(spans.venue == v)]["max"] < last_week_start).sum()) for v in ("kraken", "hyperliquid")}
    out["venue_exits_table"] = int((~inu[:, -1] & inu.any(axis=1)).sum())
    # D's dispersion (no age): weekly D across coin-weeks of the book weeks
    gh = gap_hours(table, rp.T0, CUT)
    D, _ = gap_panel(table["key"].tolist(), gh, weeks)
    s = m & np.isfinite(D)
    a = np.abs(D[s])
    ci, wi = np.nonzero(s)
    resid = cl.demean(a, wi)
    coin_mean = pd.Series(a).groupby(ci).mean()
    la = cl.log_age(cl.age_weeks(weeks[None, :], listed[:, None]))[s]
    la_coin = pd.Series(la).groupby(ci).mean()
    n_c = int(len(coin_mean))
    se_beta = float(coin_mean.std(ddof=1) / (la_coin.std(ddof=1) * math.sqrt(max(n_c - 2, 1))))
    out["D_dispersion"] = {"coin_weeks": int(s.sum()), "coins": n_c, "sd_abs_D": float(a.std(ddof=1)),
                           "sd_abs_D_within_week": float(resid.std(ddof=1)), "sd_coin_mean_abs_D": float(
                               coin_mean.std(ddof=1)), "p99_abs_D": float(np.quantile(a, WINS_Q)),
                           "sd_coin_log_age": float(la_coin.std(ddof=1))}
    z = 1.6448536 + 0.8416212
    out["T1_mde80"] = {"se_beta_coin_cluster_approx": se_beta, "mde80_bp_per_log_week": z * se_beta,
                       "note": "coin means as the units (age varies between coins, |D| is persistent within a coin); "
                               "the total sd of coin-mean |D| stands in for the residual sd (conservative)"}
    # T2: planned events from published counts (R926: 180 entries of R275's book in 2026-01..09)
    hm = {}
    for n1 in (10, 20, 30, 40):
        a_, n0 = 0.65, 25 * n1
        q1, q2 = a_ / (2 - a_), 2 * a_ ** 2 / (1 + a_)
        se_auc = math.sqrt((a_ * (1 - a_) + (n1 - 1) * (q1 - a_ ** 2) + (n0 - 1) * (q2 - a_ ** 2)) / (n1 * n0))
        hm[str(n1)] = {"se_auc_hanley_mcneil": se_auc, "mde80_d_auc_r0.5": z * se_auc * math.sqrt(2 * (1 - 0.5))}
    out["T2_power"] = {"published_entries_r926": 180, "scoring_deaths_assumed": [10, 20, 30, 40], "by_events": hm,
                       "note": "AUC 0.65, 25 non-events per event, correlation 0.5 between the two models' AUCs"}
    sd_nw = float(json.loads((ROOT / "experiments" / "x_stepdecay_v1" / "power.json").read_text())["T2"]
                  ["nw_effective_sd"])
    out["book_noise_r923"] = {"nw_effective_sd_2x_bp_day": sd_nw, "se_month_30d": sd_nw / math.sqrt(30),
                              "se_4_months_122d": sd_nw / math.sqrt(122), "se_13_weeks_91d": sd_nw / math.sqrt(91),
                              "se_forward_272d": sd_nw / math.sqrt(272),
                              "T3_mde80_forecast_gap_bp": z * sd_nw / math.sqrt(122),
                              "TFWD_mde80_forecast_gap_bp": z * sd_nw / math.sqrt(272),
                              "kill_false_alarm_one_month_if_true_2x_hurdle": float(
                                  0.5 * math.erfc((2 * cl.CASH_BP - cl.CASH_BP) / (sd_nw / math.sqrt(91)) /
                                                  math.sqrt(2)))}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "kraken_symbols"}, indent=1, default=float))
    print(json.dumps({k: v for k, v in out["kraken_symbols"].items() if k != "new_symbols"}, default=float))


# ---------------------------------------------------------------- gate 0 (once, after the freeze)
def mode_gate0(resume_after_crash=False):
    """Read once. A crash before gate0.json exists (no result printed or written) may be resumed with
    --resume-after-crash; each resume is appended to the marker and disclosed in FINDINGS."""
    prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        if not resume_after_crash or (RES / "gate0.json").exists():
            raise SystemExit(f"{flag} exists: gate 0 is read once")
        with open(flag, "a") as fh:
            fh.write(f"resume after crash {now_utc()}\n")
    else:
        flag.write_text(now_utc() + "\n")
    t_start = time.time()
    S = build_seen()
    wk = S["weeks"]
    full = np.isin(wk[:, None] + np.arange(7)[None, :] * DAY, S["day_ms"]).all(axis=1)
    S["book_week"] = full
    births_ms = eligible_births_ms(S["spans"])
    first, ev = cl.births(S["held"], S["new_listing"])
    res = {"made_utc": now_utc(), "cut_ms": CUT, "book": {
        "first_day": utc(S["day_ms"][0]), "last_day": utc(S["day_ms"][-1]), "days": int(len(S["rows"])),
        "trades": int(len(S["trades"])), "held_mean_days": float(S["rows"].held.mean()),
        "net_bp_day": {c: float(ss.net_bp(S["rows"], K, cv).mean()) for c, cv in cl.COSTS.items()},
        "coins_ever_held": int(S["held"].any(axis=1).sum()), "s_star_window": float(
            S["held"][:, full & (wk >= BOOK_FIRST_WEEK)].sum(axis=0).mean())},
        "births": {"eligible_listings": [utc(t) for t in births_ms], "table_birth_events": int(ev.sum()),
                   "table_birth_coins": [S["keys"][i] for i in np.flatnonzero(ev)],
                   "left_censored_first_held": int(((first >= 0) & ~ev).sum()),
                   "revivals": int(cl.revivals(S["held"]).sum())},
        "listing_sources": pd.Series(list(S["listing_src"].values())).value_counts().to_dict()}
    res["T1"] = t1(S)
    res["T2"] = t2(S)
    res["T3"] = t3(S, births_ms)
    res["until_when"] = until_when(S, births_ms)
    origins = [ms(f"{y}-{m:02d}-01") for y, m in ((2026, 3), (2026, 4), (2026, 5), (2026, 6), (2026, 7), (2026, 8),
                                                   (2026, 9), (2026, 10))]
    vals, st = kill_path(S, births_ms, origins)
    res["kill_path_seen"] = [{"origin": utc(o), "projected_2x": v, "state": s} for o, v, s in zip(origins, vals, st)]
    p = [cl.norm_sf(-res["T1"]["slope_absD_log_age"]["t"]), res["T2"].get("p_d_auc_le_0", 1.0),
         res["T3"]["p_one_sided"]]
    rej, adj = cl.holm(p)
    h1 = bool(rej[0] and res["T1"]["slope_absD_log_age"]["beta_bp_per_log_week"] < 0)
    h2 = bool(rej[1] and res["T2"].get("d_auc", -1) > 0 and res["T2"].get("d_brier", 1) < 0)
    h3 = bool(rej[2] and res["T3"]["mae_AB_minus_persistence"] < 0)
    res["decisive"] = {"p_raw": p, "p_holm": adj.tolist(), "H1_PASS": h1, "H2_PASS": h2, "H3_PASS": h3}
    frozen = {"origin": utc(CUT), "months": pd.date_range("2026-10-01", periods=9, freq="MS").strftime("%Y-%m")
              .tolist(), "ABD_mean_pace_2x": res["until_when"]["paths"]["2x_ABD_mean"]["monthly"][:9],
              "AB_mean_pace_2x": res["until_when"]["paths"]["2x_AB_mean"]["monthly"][:9]}
    dm = S["day_ms"]
    net2 = ss.net_bp(S["rows"], K, cl.COSTS["2x"]).to_numpy()
    frozen["persistence_2x"] = float(net2[(dm >= CUT - TRAIL_WEEKS * WEEK) & (dm < CUT)].mean())
    res["tfwd_frozen"] = frozen
    try:
        res["label_older_krakenhist"] = label_krakenhist(S["table"], S["listed"])
    except Exception as e:  # a label never blocks the decisive read; the failure is recorded
        res["label_older_krakenhist"] = {"error": repr(e)}
    try:
        res["label_older_euperps"] = label_euperps()
    except Exception as e:
        res["label_older_euperps"] = {"error": repr(e)}
    res["runtime_s"] = time.time() - t_start
    (RES / "gate0.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    cw = []
    for i, k in enumerate(S["keys"]):
        for j, w in enumerate(wk):
            if S["inu"][i, j]:
                cw.append({"key": k, "week": utc(w), "held": bool(S["held"][i, j]), "bucket": int(S["bkt"][i, j]),
                           "age_w": float(S["age_w"][i, j]), "D": S["D"][i, j], "signed_D": S["sD"][i, j],
                           "y": S["y"][i, j], "death_type": int(S["typ"][i, j]),
                           **{f"net_{c}": float(S["contrib"][c][i, j]) for c in cl.COSTS},
                           **{c: float(S["cov"][c][i, j]) for c in COVS + BASE}})
    pd.DataFrame(cw).to_csv(RES / "coin_weeks.csv.gz", index=False)
    brief = {"book": res["book"], "births": res["births"], "decisive": res["decisive"],
             "T1": {k: res["T1"][k] for k in ("slope_absD_log_age", "gap_by_bucket")},
             "T2": {k: res["T2"].get(k) for k in ("at_risk_weeks", "deaths", "fit", "score", "baseline", "full",
                                                  "d_auc", "d_auc_ci95", "d_brier", "p_d_auc_le_0")},
             "T3": {k: res["T3"][k] for k in ("projection_AB", "persistence", "realised", "mae_AB_minus_persistence",
                                              "p_one_sided")},
             "kill_path_seen": res["kill_path_seen"]}
    print(json.dumps(brief, indent=1, default=float))


# ---------------------------------------------------------------- the forward read (T-FWD)
def preflight(root, layout, table, end=FWD_END):
    """R509's root must hold both venues with >= 75% of the table's symbols reaching the window's end; else exit 3
    before the marker (a read on a missing root would burn the lane's only read)."""
    sub = {"carrylane": ("prices", "funding"), "archive": ("bars", "funding")}[layout]
    ok = {}
    for v in ss.VENUES:
        n = 0
        for s in table[v]:
            f = Path(root) / v / sub[1] / f"{s}.parquet"
            if f.exists():
                t = pq.read_table(f, columns=["t"], filters=[("t", "<=", end)]).column("t").to_numpy()
                n += int(len(t) > 0 and t.max() >= end - DAY)
        ok[v] = n / len(table)
    return all(x >= 0.75 for x in ok.values()), ok


def mode_forward(root, layout="carrylane", now_ms=None, out_dir=None, check_prereg=True):
    if check_prereg:
        prereg.verify(PREREG)
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if now_ms < READ_FROM:
        raise SystemExit(f"T-FWD reads on or after {pd.Timestamp(READ_FROM, unit='ms')} UTC (2027-06-30T01:00Z); "
                         f"not before")
    out_dir = Path(out_dir or RES)
    flag = out_dir / ".forward_read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: T-FWD is read once")
    table = pd.read_csv(SYMBOLS)
    good, share = preflight(root, layout, table)
    if not good:
        print(f"PREFLIGHT root {root}: symbols reaching the window's end {share}; no read started")
        raise SystemExit(PREFLIGHT_EXIT)
    out_dir.mkdir(parents=True, exist_ok=True)
    flag.write_text(str(now_ms) + "\n")
    try:
        return _forward_read(root, layout, table, out_dir)
    except Exception as e:      # the marker stays (one read); the error is kept for the human who must look
        (out_dir / "forward_error.json").write_text(json.dumps({"error": repr(e), "utc": now_utc()}) + "\n")
        raise


def _forward_read(root, layout, table, out_dir):
    g0 = json.loads((RES / "gate0.json").read_text())
    syms = {v: table[v].tolist() for v in ss.VENUES}
    pa, fa = ss.read_root(POOL, "archive", syms, FWD_WARM, CUT, CUT - 1)
    pb, fb = ss.read_root(root, layout, syms, CUT, FWD_END, FWD_END)
    prices, funding = ss.splice(pa, pb), ss.splice(fa, fb)
    nd = (FWD_END - FWD_WARM) // DAY + 1
    u = ss.build_universe(table, prices, funding, FWD_WARM, nd)
    w0 = (CUT - FWD_WARM) // DAY
    rows, trades, _ = rp.run_variant(u, {}, "r275", w0, K)
    keys = table["key"].tolist()
    weeks = cl.week_starts(FWD_FIRST_WEEK, FWD_END)
    held, contrib, day_ms = coin_weeks_from_book(keys, rows, trades, w0, FWD_WARM, weeks)
    first_k = {s: int(f["t"].min()) for s, f in fb["kraken"].items() if f is not None and len(f)}
    last_k = {s: int(f["t"].max()) for s, f in funding["kraken"].items() if f is not None and len(f)}
    last_h = {s: int(f["t"].max()) for s, f in funding["hyperliquid"].items() if f is not None and len(f)}
    seen_cw = pd.read_csv(RES / "coin_weeks.csv.gz")
    seen_keys = set(seen_cw.key)
    new_listing = np.array([k not in seen_keys and table.kraken[i] in first_k for i, k in enumerate(keys)])
    inu = np.zeros_like(held)
    for i, r in enumerate(table.itertuples()):
        lk, lh = last_k.get(r.kraken), last_h.get(r.hyperliquid)
        fk = first_k.get(r.kraken)
        if lk is None or lh is None or fk is None:
            continue
        inu[i] = (fk < weeks + WEEK) & (min(lk, lh) >= weeks)
    y, typ = cl.death_outcome(held, inu)
    first, ev = cl.births(held, new_listing)
    net2 = ss.net_bp(rows, K, cl.COSTS["2x"]).to_numpy()
    months = g0["tfwd_frozen"]["months"]
    fz = g0["tfwd_frozen"]
    diff, p, ci, real = bootstrap_mae(day_ms, net2, months, fz["ABD_mean_pace_2x"],
                                      np.full(len(months), fz["persistence_2x"]))
    d_ab, p_ab, ci_ab, _ = bootstrap_mae(day_ms, net2, months, fz["AB_mean_pace_2x"],
                                         np.full(len(months), fz["persistence_2x"]), SEED + 3)
    res = {"read_utc": now_utc(), "days": int(len(rows)), "trades": int(len(trades)),
           "first_day": utc(day_ms[0]), "last_day": utc(day_ms[-1]),
           "net_bp_day": {c: float(ss.net_bp(rows, K, cv).mean()) for c, cv in cl.COSTS.items()},
           "monthly_realised_2x": dict(zip(months, real)),
           "births_listing": [keys[i] for i in np.flatnonzero(new_listing)],
           "birth_events": int(ev.sum()), "deaths": int(np.nansum(y)), "deaths_gap": int((typ == 1).sum()),
           "deaths_venue": int((typ == 2).sum()), "revivals": int(cl.revivals(held).sum()),
           "H4_mae_ABD_minus_persistence": diff, "H4_p_one_sided": p, "H4_ci95": ci,
           "H4_PASS": bool(diff < 0 and p <= 0.05),
           "label_mae_AB_minus_persistence": d_ab, "label_p_AB": p_ab, "label_ci95_AB": ci_ab,
           "frozen": fz}
    # the kill rule's path, month by month: the frozen estimator on the seen book weeks (results/coin_weeks.csv.gz)
    # followed by the forward weeks; births pace from the eligible listings of gate 0 and the forward listings
    lst = listing_dates(panel_spans())
    listed = np.array([lst[s][0] if s in lst else first_k.get(s, np.nan) for s in table.kraken], np.float64)
    sw = np.array(sorted({ms(w) for w in seen_cw.week if ms(w) >= BOOK_FIRST_WEEK}), np.int64)
    kidx = {k: i for i, k in enumerate(keys)}
    s_held, s_inu = np.zeros((len(keys), len(sw)), bool), np.zeros((len(keys), len(sw)), bool)
    s_net = np.zeros((len(keys), len(sw)))
    widx = {w: j for j, w in enumerate(sw)}
    for r in seen_cw.itertuples():
        j = widx.get(ms(r.week))
        if j is not None and r.key in kidx:
            s_inu[kidx[r.key], j], s_held[kidx[r.key], j], s_net[kidx[r.key], j] = True, bool(r.held), r.net_2x
    all_w = np.concatenate([sw, weeks])
    S = {"weeks": all_w, "inu": np.concatenate([s_inu, inu], axis=1),
         "held": np.concatenate([s_held, held], axis=1),
         "contrib": {"2x": np.concatenate([s_net, contrib["2x"]], axis=1)},
         "book_week": np.ones(len(all_w), bool), "listed": listed}
    S["bkt"] = np.where(S["inu"], cl.bucket(cl.age_months(all_w[None, :], listed[:, None])), -1)
    births_fwd = np.sort(np.array([first_k[table.kraken[i]] for i in np.flatnonzero(new_listing)], np.int64))
    births_all = np.sort(np.concatenate([np.array([ms(b) for b in g0["births"]["eligible_listings"]], np.int64),
                                         births_fwd]))
    origins = [ms(m + "-01") for m in pd.date_range("2026-10-01", periods=10, freq="MS").strftime("%Y-%m")]
    vals = []
    for o in origins:
        done = np.flatnonzero(all_w + WEEK <= o)
        est = np.zeros(len(all_w), bool)
        est[done[-TRAIL_WEEKS:]] = True
        q, g, s_star, _ = estimate(S, est)
        vals.append(float(cl.project(origin_coins(S, o), q, g, s_star, pace_at(o, births_all), KILL_H).mean()))
    res["kill_path_forward"] = [{"origin": utc(o), "projected_2x": v, "state": s}
                                for o, v, s in zip(origins, vals, cl.kill_states(vals))]
    res["forward_births_pace_source"] = "R509's frozen 111-coin table: new coins are table coins first listed after "\
                                        "the cut (a lower bound on Kraken's eligible listings)"
    (out_dir / "forward.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "frozen"}, indent=1, default=float))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "gate0", "forward"])
    ap.add_argument("--root", default=str(ROOT / "data" / "xfund_eea_fwd"))
    ap.add_argument("--layout", default="carrylane", choices=["carrylane", "archive"])
    ap.add_argument("--resume-after-crash", action="store_true")
    a = ap.parse_args(argv)
    if a.mode == "power":
        mode_power()
    elif a.mode == "gate0":
        mode_gate0(a.resume_after_crash)
    else:
        mode_forward(a.root, a.layout)


if __name__ == "__main__":
    main()
