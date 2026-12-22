"""Design-gap map on the 2021-2026 funding panel (FUNDMATH, 2026-12-22). Descriptive only: 0 trials, no rule, no PnL.

For each venue pair it splits the realized daily funding differential (short leg's rate minus long leg's rate, per
unit of notional on each leg) into:
- the structural part, the differential both venues' formulas pay at zero premium (lab.funding_math.structural_gap):
  3 bp a day when the short venue charges the 0.01%/8 h interest term and the long venue charges none, else 0;
- the premium-driven part, the rest (realized mean minus structural).
Orientation: when the formulas differ, long the venue without the interest term and short the one with it (the
structural sign is then +3 bp). Same-type pairs are oriented alphabetically and have a structural part of 0.

Data: data/allvenue_funding/panel_funding_hourly.parquet (Track A; provenance docs/provenance/allvenue_funding.json),
rows with identity guard 'ref' or 'pass' only, complete UTC days (24 hourly rows) only, cut before 2026-10-22 00:00
UTC, the first day of the earliest forward carry window (R278/R279). Later days are never read.

Also writes each venue's pin share: the share of its settlements that print exactly the interest floor
(1.25e-5 an hour, i.e. 0.01% per 8 h scaled to the interval), the empirical signature of the P + clamp(I - P) form;
and `selected.csv`, the same split for a 14-day trailing-sign selection (descriptive, no costs; see selected_map).

Usage: python scripts/funding_gap_map.py [--out docs/reviews/funding_math_20261222]
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from lab import funding_math as fm  # noqa: E402

PANEL = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
CUT_MS = 1792627200000          # 2026-10-22 00:00 UTC
DAY = 86_400_000
TYPE = {"binance": "interest", "okx": "interest", "okx_xperp": "interest", "gate": "interest", "mexc": "interest",
        "kucoin": "interest", "bitget": "interest", "hyperliquid": "interest", "lighter": "interest",
        "kraken": "zero", "deribit": "zero", "bitfinex": "zero", "dydx": "zero"}
FORMULA_NAME = {"okx_xperp": "okx"}


def load_daily():
    t = pq.read_table(PANEL, columns=["asset", "venue", "hour", "rate_per_hour", "settled", "guard"])
    keep = pc.and_(pc.less(t["hour"], CUT_MS), pc.is_in(t["guard"], value_set=pa.array(["ref", "pass"])))
    t = t.filter(keep)
    pins = []
    for v in pc.unique(t["venue"]).to_pylist():
        s = t.filter(pc.and_(pc.equal(t["venue"], v), t["settled"]))
        r = s["rate_per_hour"].to_numpy()
        pins.append({"venue": v, "settlements": int(len(r)),
                     "pin_share": float(np.mean(np.abs(r - 0.0000125) < 1e-10)) if len(r) else float("nan"),
                     "zero_share": float(np.mean(r == 0.0)) if len(r) else float("nan"),
                     "median_bp_day": float(np.median(r) * 24 / fm.BP) if len(r) else float("nan")})
    t = t.append_column("day", pc.cast(pc.floor(pc.divide(pc.cast(t["hour"], "float64"), float(DAY))), "int64"))
    g = t.group_by(["venue", "asset", "day"]).aggregate([("rate_per_hour", "sum"), ("rate_per_hour", "count")])
    d = g.to_pandas()
    d = d[d["rate_per_hour_count"] == 24].drop(columns="rate_per_hour_count")
    d = d.rename(columns={"rate_per_hour_sum": "r"})
    return d, pd.DataFrame(pins)


def pair_map(d):
    venues = sorted(d.venue.unique())
    by_v = {v: d[d.venue == v][["asset", "day", "r"]] for v in venues}
    out = []
    for a, b in itertools.combinations(venues, 2):
        ta, tb = TYPE.get(a), TYPE.get(b)
        if ta is None or tb is None:
            continue
        if ta == "zero" and tb == "interest":
            lo, sh = a, b
        elif ta == "interest" and tb == "zero":
            lo, sh = b, a
        else:
            lo, sh = a, b
        s = fm.structural_gap(FORMULA_NAME.get(lo, lo), FORMULA_NAME.get(sh, sh))
        m = by_v[lo].merge(by_v[sh], on=["asset", "day"], suffixes=("_l", "_s"))
        if m.empty:
            continue
        m["diff"] = m.r_s - m.r_l
        m["year"] = pd.to_datetime(m.day * DAY, unit="ms").dt.year
        for yr, g in itertools.chain(m.groupby("year"), [("all", m)]):
            if len(g) < 30:
                continue
            daily = g.groupby("day")["diff"].mean()          # equal-weight across coins, one value per day
            mu = float(g["diff"].mean())
            out.append({
                "long": lo, "short": sh, "pair_type": f"{TYPE[lo]}/{TYPE[sh]}", "year": yr,
                "coin_days": int(len(g)), "coins": int(g.asset.nunique()), "days": int(g.day.nunique()),
                "mean_bp_day": mu / fm.BP, "median_bp_day": float(g["diff"].median()) / fm.BP,
                "structural_bp_day": s / fm.BP, "premium_bp_day": (mu - s) / fm.BP,
                "structural_share": (s / mu) if mu > 0 else float("nan"),
                "pos_share": float((g["diff"] > 0).mean()),
                "daily_sd_bp": float(daily.std()) / fm.BP,
                "short_leg_bp_day": float(g.r_s.mean()) / fm.BP, "long_leg_bp_day": float(g.r_l.mean()) / fm.BP,
            })
    return pd.DataFrame(out)


def selected_map(d, lookback=14, threshold_bp=0.05 / 365 / fm.BP):
    """The same split for a carry-style selection, still descriptive: on each coin-day, hold the direction of the
    trailing `lookback`-day mean differential (days t-14..t-1, all present) when its size is at least `threshold_bp`
    (5% a year per unit of notional, R275's th5%). The held differential is diff x sign and its structural part is
    structural x sign. No costs, no top-K cap, equal weight over held coin-days."""
    venues = sorted(d.venue.unique())
    by_v = {v: d[d.venue == v][["asset", "day", "r"]] for v in venues}
    out = []
    for a, b in itertools.combinations(venues, 2):
        ta, tb = TYPE.get(a), TYPE.get(b)
        if ta is None or tb is None or ta == tb == "zero":
            continue
        if ta == tb == "interest" and {a, b} != {"binance", "hyperliquid"} and {a, b} != {"gate", "hyperliquid"}:
            continue
        lo, sh = (a, b) if (ta == "zero" or ta == tb) else (b, a)
        s = fm.structural_gap(FORMULA_NAME.get(lo, lo), FORMULA_NAME.get(sh, sh))
        m = by_v[lo].merge(by_v[sh], on=["asset", "day"], suffixes=("_l", "_s"))
        if m.empty:
            continue
        m["diff"] = m.r_s - m.r_l
        w = m.pivot_table(index="day", columns="asset", values="diff")
        w = w.reindex(range(int(w.index.min()), int(w.index.max()) + 1))
        sig = w.rolling(lookback, min_periods=lookback).mean().shift(1)
        held = sig.abs() * 1.0 / fm.BP >= threshold_bp
        sign = np.sign(sig).where(held)
        pnl = (w * sign).stack().rename("held").reset_index()
        st = (sign * s).stack().rename("struct").reset_index()
        x = pnl.merge(st, on=["day", "asset"])
        if x.empty:
            continue
        x["year"] = pd.to_datetime(x.day * DAY, unit="ms").dt.year
        for yr, g in itertools.chain(x.groupby("year"), [("all", x)]):
            if len(g) < 30:
                continue
            mu, sp = float(g.held.mean()), float(g.struct.mean())
            out.append({"long": lo, "short": sh, "pair_type": f"{TYPE[lo]}/{TYPE[sh]}", "year": yr,
                        "held_coin_days": int(len(g)), "days": int(g.day.nunique()),
                        "held_bp_day": mu / fm.BP, "structural_bp_day": sp / fm.BP,
                        "premium_bp_day": (mu - sp) / fm.BP,
                        "structural_share": (sp / mu) if mu > 0 else float("nan"),
                        "long_zero_share": float((g.struct > 0).mean()) if s else float("nan"),
                        "pos_share": float((g.held > 0).mean())})
    return pd.DataFrame(out)


def curves():
    ps = [-0.002, -0.001, -0.0005, -0.0004, -0.0002, 0.0, 0.0001, 0.0003, 0.0006, 0.001, 0.002]
    pairs = [("kraken", "hyperliquid"), ("deribit", "hyperliquid"), ("bitfinex", "binance"), ("dydx", "hyperliquid"),
             ("kraken", "binance"), ("binance", "hyperliquid"), ("kraken", "deribit"), ("deribit", "bitfinex")]
    rows = []
    for lo, sh in pairs:
        for p, g in fm.gap_curve(lo, sh, ps):
            rows.append({"long": lo, "short": sh, "premium_8h_bp": p / fm.BP, "gap_bp_day": g / fm.BP})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "reviews" / "funding_math_20261222"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d, pins = load_daily()
    pins.sort_values("venue").to_csv(out / "pins.csv", index=False, float_format="%.6g")
    gm = pair_map(d)
    gm.to_csv(out / "gapmap.csv", index=False, float_format="%.6g")
    selected_map(d).to_csv(out / "selected.csv", index=False, float_format="%.6g")
    curves().to_csv(out / "gap_curves.csv", index=False, float_format="%.6g")
    meta = {"panel": str(PANEL.relative_to(ROOT)), "cut_utc": "2026-10-22T00:00:00Z", "daily_rows": int(len(d)),
            "first_day": str(pd.to_datetime(d.day.min() * DAY, unit="ms").date()),
            "last_day": str(pd.to_datetime(d.day.max() * DAY, unit="ms").date()), "pairs": int(len(gm))}
    (out / "gapmap_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))
    print(pins.to_string())


if __name__ == "__main__":
    main()
