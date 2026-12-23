"""x_points_v1 (R921, POINTS): did farming perp-DEX points programmes pay more than a hedged farm cost?

Commands:
  frame  build the point-in-time universe from two Wayback captures of DefiLlama's airdrops page (static facts)
  power  MDE of the pooled mean log ratio for the frame sizes (counts only, no reward or price read)
  run    (after the freeze) verify the PREREG, read facts.csv, bounded prices and the pre-cut volume capture,
         compute reward / cost per programme and the frozen tests

Money formulas live in small functions with known-answer tests (tests/test_x_points.py).
Data: data/points_20261223 (raw bodies + fetch_log.jsonl, see scripts/points_fetch.py).
"""
import csv
import gzip
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LANE = ROOT / "experiments" / "x_points_v1"
DATA = ROOT / "data" / "points_20261223"
CUT = datetime(2026, 10, 1, tzinfo=timezone.utc)
CAPTURES = ("wb_airdrops_20240521000426.html", "wb_airdrops_20250328090335.html")
TVL_MIN = 10e6
# Frame names that are one programme (same parent or a rebrand), fixed before any outcome.
MERGE = {"Blitz": "Blitz", "Blitz Perps": "Blitz", "Astherus Perps": "Aster"}

# Cost model (frozen in the PREREG): basis points per dollar of venue volume.
HEDGE_TAKER_BP = 4.5   # Hyperliquid tier 0 taker
HEDGE_MAKER_BP = 1.5   # Hyperliquid tier 0 maker
DEFAULT_TAKER_BP = 5.0  # venue base-tier fee when its docs were not read
DEFAULT_MAKER_BP = 2.0
TBILL_BP_DAY = 1.13
LEVERAGE = 3.0
FUND_SPREAD_BP_DAY = 1.0
TURNS_PER_DAY = 1.0
LOG_FLOOR_RATIO = 0.01  # reward-0 programmes enter the log pool at log(0.01): generous to H-POINTS


def raw(name):
    b = (DATA / "raw" / name).read_bytes()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def next_props(html):
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))["props"]["pageProps"]


# ---------- money formulas ----------
def drag_bp(tbill_bp_day=TBILL_BP_DAY, leverage=LEVERAGE, spread_bp_day=FUND_SPREAD_BP_DAY, turns=TURNS_PER_DAY):
    """Carry drag per dollar of venue volume for a two-leg hedged farm.
    Each turn opens and closes notional N on the venue (venue volume 2N per turn); both legs post N/leverage margin
    earning nothing (opportunity cost at the T-bill) and the pair pays an adverse funding spread on N per day."""
    vol_per_day = 2.0 * turns  # venue volume per unit notional per day
    capital = 2.0 / leverage  # margin per unit notional, both legs
    return (capital * tbill_bp_day + spread_bp_day) / vol_per_day


def cost_per_dollar(venue_bp, hedge_bp, drag, mult=1.0):
    """Cost of one dollar of venue volume, as a fraction (not bp), scaled by the cost multiple."""
    return mult * (venue_bp + hedge_bp + drag) / 1e4


def reward_per_dollar(tokens, price, volume):
    """Value delivered to points users per dollar of season volume."""
    return tokens * price / volume


def ratio(reward_pd, cost_pd):
    return reward_pd / cost_pd


def log_ratio(r, floor=LOG_FLOOR_RATIO):
    return math.log(max(r, floor))


def t_lower95(x):
    """Two-sided 95% lower bound of the mean (Student t)."""
    from scipy import stats
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    return float(x.mean() - stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / math.sqrt(n))


def boot_lower95(x, b=20000, seed=921):
    """Percentile-bootstrap 2.5% bound of the arithmetic mean (resampling programmes)."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(b, len(x)), replace=True).mean(axis=1)
    return float(np.quantile(means, 0.025))


def mde80(n, sd):
    """One-sided 2.5% / power 80% MDE of a mean with Student t, df n-1."""
    from scipy import stats
    return float((stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)) * sd / math.sqrt(n))


# ---------- frame ----------
def frame():
    rows = {}
    for cap in CAPTURES:
        props = next_props(raw(cap).decode("utf-8", "replace"))
        when = cap.split("_")[2][:8]
        for p in props["protocols"]:
            if p.get("category") != "Derivatives" or (p.get("tvl") or 0) < TVL_MIN:
                continue
            prog = MERGE.get(p["name"], p["name"])
            r = rows.setdefault(prog, {"programme": prog, "names": set(), "captures": set(), "tvl_max_musd": 0.0})
            r["names"].add(p["name"])
            r["captures"].add(when)
            r["tvl_max_musd"] = max(r["tvl_max_musd"], round(p["tvl"] / 1e6, 2))
    out = sorted(rows.values(), key=lambda r: -r["tvl_max_musd"])
    LANE.mkdir(parents=True, exist_ok=True)
    with open(LANE / "frame.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["programme", "defillama_names", "captures", "tvl_max_musd"])
        for r in out:
            w.writerow([r["programme"], ";".join(sorted(r["names"])), ";".join(sorted(r["captures"])), r["tvl_max_musd"]])
    print(f"frame: {len(out)} programmes -> {LANE / 'frame.csv'}")
    return out


def power():
    fr = list(csv.DictReader(open(LANE / "frame.csv")))
    out = {"frame_n": len(fr), "test": "pooled mean log(reward/cost), one-sided 2.5% / power 80%, Student t",
           "mde80": {}}
    for n in sorted({len(fr), 20, 16, 12, 8}):
        out["mde80"][str(n)] = {str(sd): round(mde80(n, sd), 3) for sd in (1.0, 1.5, 2.0, 3.0)}
    out["drag_bp_per_dollar"] = round(drag_bp(), 4)
    out["cost_taker_default_bp"] = round(DEFAULT_TAKER_BP + HEDGE_TAKER_BP + drag_bp(), 3)
    (LANE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def facts():
    return list(csv.DictReader(open(LANE / "facts.csv")))


def tge_ts(d, k_days):
    t = datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=k_days, hours=12)
    return t


def prices():
    """Point queries on coins.llama.fi at TGE + 0/30/90 days, 12:00 UTC; only timestamps before the cut."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import points_fetch as pf
    out = []
    for f in facts():
        if f["status"] != "TGE":
            continue
        for k in (0, 30, 90):
            t = tge_ts(f["tge_date"], k)
            row = {"programme": f["programme"], "k": k, "ts_utc": t.strftime("%Y-%m-%dT%H:%MZ"), "price": "",
                   "llama_ts": "", "status": "censored"}
            if t < CUT:
                name = f"px_{f['price_id'].replace(':', '_')}_{k}.json"
                st, body = pf.llama_price(f["price_id"], int(t.timestamp()), name)
                row["status"] = st
                try:
                    c = json.loads(body)["coins"].get(f["price_id"])
                    if c:
                        row["price"], row["llama_ts"] = c["price"], c["timestamp"]
                except Exception:
                    pass
            out.append(row)
    with open(LANE / "prices.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"prices: {len(out)} rows -> {LANE / 'prices.csv'}")


def volumes(fs):
    ov = json.loads(raw("wb_overview_derivatives_20260301062912.json"))
    chart = ov["totalDataChartBreakdown"]
    last_ts = max(ts for ts, _ in chart)
    assert datetime.fromtimestamp(last_ts, timezone.utc) < CUT
    out = {}
    for f in fs:
        names = [n for n in f["volume_names"].split(";") if n]
        if f["status"] != "TGE" or not names:
            continue
        end = datetime.strptime(f["tge_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
        days = [(ts, sum(float(dd.get(n, 0) or 0) for n in names)) for ts, dd in chart if ts < end]
        first = next((ts for ts, v in days if v > 0), None)
        vol = sum(v for ts, v in days if first is not None and ts >= first)
        out[f["programme"]] = {"volume_usd": vol, "first_day": datetime.fromtimestamp(first, timezone.utc).date().isoformat()
                               if first else "", "n_days": sum(1 for ts, v in days if first is not None and ts >= first)}
    return out


def _stats(x):
    x = np.asarray(x, float)
    from scipy import stats
    n = len(x)
    m, sd = float(x.mean()), float(x.std(ddof=1)) if n > 1 else float("nan")
    half = float(stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)) if n > 1 else float("nan")
    return {"n": n, "mean": round(m, 4), "sd": round(sd, 4), "lo95": round(m - half, 4), "hi95": round(m + half, 4),
            "t": round(m / (sd / math.sqrt(n)), 3) if n > 1 and sd > 0 else None}


def run():
    from lab import prereg
    sha = prereg.verify(LANE / "PREREG.md")
    fs = facts()
    px = {(r["programme"], int(r["k"])): (float(r["price"]) if r["price"] else None) for r in csv.DictReader(open(LANE / "prices.csv"))}
    vols = volumes(fs)
    drag = drag_bp()
    rows = []
    for f in fs:
        if f["status"] != "TGE":
            continue
        v = vols.get(f["programme"], {})
        tk = float(f["venue_taker_bp"]) if f["venue_taker_bp"] else DEFAULT_TAKER_BP
        mk = float(f["venue_maker_bp"]) if f["venue_maker_bp"] else DEFAULT_MAKER_BP
        a = float(f["supply"]) * float(f["share"])
        r = {"programme": f["programme"], "tge_date": f["tge_date"], "source_kind": f["source_kind"],
             "earned_by": f["earned_by"], "tokens": a, "volume_usd": v.get("volume_usd"), "first_day": v.get("first_day"),
             "venue_taker_bp": tk, "venue_maker_bp": mk, "fee_default": f["fee_source"] == "default"}
        for k in (0, 30, 90):
            p = px.get((f["programme"], k))
            r[f"p{k}"] = p
            r[f"reward_usd_{k}"] = a * p if p else None
        c_t = cost_per_dollar(tk, HEDGE_TAKER_BP, drag)
        c_m = cost_per_dollar(mk, HEDGE_MAKER_BP, drag)
        r["cost_taker_bp"], r["cost_maker_bp"] = round(c_t * 1e4, 4), round(c_m * 1e4, 4)
        if r["volume_usd"] and r["p30"]:
            rpd = reward_per_dollar(a, r["p30"], r["volume_usd"])
            r["reward_bp_per_dollar"] = round(rpd * 1e4, 4)
            r["ratio"] = ratio(rpd, c_t)
            r["ln_ratio"] = log_ratio(r["ratio"])
        rows.append(r)
    ok = [r for r in rows if r.get("ratio") is not None]
    no_tge = [f["programme"] for f in fs if f["status"] == "NO_TGE"]
    zfill = [math.log(LOG_FLOOR_RATIO)] * len(no_tge)

    def pool(fn):
        c = [fn(r) for r in ok if fn(r) is not None]
        return {"C": _stats(c), "Z": _stats(c + zfill)}

    res = {"prereg_sha256": sha, "n_frame": len(fs), "status_counts": {}, "no_tge": no_tge,
           "drag_bp": round(drag, 4), "excluded_missing_volume_or_price": [r["programme"] for r in rows if r.get("ratio") is None]}
    for f in fs:
        res["status_counts"][f["status"]] = res["status_counts"].get(f["status"], 0) + 1
    t1 = pool(lambda r: r["ln_ratio"])
    verdict = "PASS" if t1["C"]["lo95"] > 0 and t1["Z"]["lo95"] > 0 else (
        "FAIL" if t1["C"]["hi95"] < 0 and t1["Z"]["hi95"] < 0 else "NULL")
    res["T1"] = {"taker_1x_tge30": t1, "verdict": verdict}
    lab_ = {}
    for m in (2.0, 3.0):
        lab_[f"L1_cost_{int(m)}x"] = pool(lambda r, m=m: log_ratio(r["ratio"] / m))
    lab_["L2_maker"] = pool(lambda r: log_ratio(r["ratio"] * r["cost_taker_bp"] / r["cost_maker_bp"]))
    for k in (0, 90):
        lab_[f"L3_tge{k}"] = pool(lambda r, k=k: log_ratio(r["ratio"] * r[f"p{k}"] / r["p30"]) if r.get(f"p{k}") else None)
    lab_["L4_both_sides"] = pool(lambda r: log_ratio(r["ratio"] / 2))
    from scipy import stats as st
    early = [r["ln_ratio"] for r in ok if r["tge_date"] < "2025-01-01"]
    late = [r["ln_ratio"] for r in ok if r["tge_date"] >= "2025-01-01"]
    w = st.ttest_ind(early, late, equal_var=False) if len(early) > 1 and len(late) > 1 else None
    lab_["L5_crowding"] = {"tge2024": _stats(early), "tge2025_26": _stats(late),
                           "diff": round(float(np.mean(early) - np.mean(late)), 4) if early and late else None,
                           "welch_t": round(float(w.statistic), 3) if w else None}
    low = [r["ln_ratio"] for r in ok if r["venue_taker_bp"] <= 2.5]
    lab_["L6_fee_low"] = {"low_fee": _stats(low) if len(low) > 1 else {"n": len(low)},
                          "rest": _stats([r["ln_ratio"] for r in ok if r["venue_taker_bp"] > 2.5]),
                          "note": "venue fees are the 5.0 bp default except where read; see facts.csv"}
    vonly = [r["ln_ratio"] for r in ok if r["earned_by"] == "volume"]
    vmore = [r["ln_ratio"] for r in ok if r["earned_by"] != "volume"]
    lab_["L7_earned_by"] = {"volume_only": _stats(vonly), "volume_plus": _stats(vmore)}
    rat = sorted(((r["ratio"], r["programme"]) for r in ok), reverse=True)
    tot_c = sum(x for x, _ in rat)
    lab_["L8_best_share"] = {"best": rat[0][1], "best_ratio": round(rat[0][0], 3),
                             "C": round(rat[0][0] / tot_c, 4), "Z": round(rat[0][0] / tot_c, 4),
                             "note": "Z adds zeros, so the share is the same as C"}
    xs_c = [x for x, _ in rat]
    xs_z = xs_c + [0.0] * len(no_tge)
    lab_["L9_book"] = {"C": {"n": len(xs_c), "mean_ratio": round(float(np.mean(xs_c)), 4), "boot_lo95": round(boot_lower95(xs_c), 4),
                             "median": round(float(np.median(xs_c)), 4)},
                       "Z": {"n": len(xs_z), "mean_ratio": round(float(np.mean(xs_z)), 4), "boot_lo95": round(boot_lower95(xs_z), 4),
                             "median": round(float(np.median(xs_z)), 4)},
                       "without_best_Z": round(float(np.mean(xs_z[1:])), 4)}
    prim = [r["ln_ratio"] for r in ok if r["source_kind"] == "primary"]
    lab_["L10_primary_only"] = _stats(prim)
    lab_["L11_candidates"] = "NOT RUN (facts for programmes outside the frame not read in the time box)"
    res["labels"] = lab_
    (LANE / "results").mkdir(exist_ok=True)
    with open(LANE / "results" / "programmes.csv", "w", newline="") as fh:
        keys = list(rows[0])
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        wr = csv.DictWriter(fh, keys, lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    (LANE / "results" / "summary.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    {"frame": frame, "power": power, "prices": prices, "run": run}[sys.argv[1]]()
