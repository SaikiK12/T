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


if __name__ == "__main__":
    {"frame": frame, "power": power}[sys.argv[1]]()
