"""R543 maker_latency_v1: does R513's resting-order saving on Kraken's thin perps rest on fills in the first minutes
after the decision, where a stale decision price or latency would act? And is the half-spread the right placement?

    python scripts/run_maker_latency.py      # once, after the freeze

R513 (`experiments/passive_kraken_v1`) places a limit at mark x (1 -/+ hs) at the decision time t0 (the hourly mark's
open) and fills it when a 5-minute trade candle closing inside (t0, t0 + H] goes strictly through the limit. Under
price-time priority a print through the limit means every order at the limit was filled, so queue position does not
enter (the room's reader, `docs/reviews/room_20261203/reader_limit_fills.md` B2). Two things can still mislead:
  - latency and the decision price: only candles starting at t0 + lat or later count here;
  - the placement: the limit sits at k x hs from the mark, and a filled order is charged -k x hs + the maker fee.
lat 0 and k 1 reproduce R513 row by row. A measurement lane on R513's held data.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import run_passive_kraken as R513  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "maker_latency_v1"
R513_ROWS = ROOT / "experiments" / "passive_kraken_v1" / "results" / "rows.parquet"
LATS_MIN = (0, 5, 15)
OFFSETS = (0.5, 1.0, 1.5, 2.0)          # the limit's distance from the mark, in half-spreads
HORIZONS = (1, 6)
PRIMARY = {"lat": 5, "k": 1.0, "h": R513.PRIMARY_H}
BASE = {**PRIMARY, "lat": 0}           # R513's own cell
HALF_BP = 2.46                         # half of R513's decided +4.91 bp
Z95 = 1.96
REPRO_TOL_BP = 1e-9
RECEIPTS = LANE / "receipts.sha256"


def simulate(trade, mark, hs_bp, cost_bp, days, lats=LATS_MIN, offsets=OFFSETS, horizons=HORIZONS):
    """Rows per (day, side, horizon, latency, offset). The first-candle columns describe the candle starting at t0."""
    m = dict(zip(mark.t, mark.open))
    tr = trade[trade.volume > 0]
    tt, lo, hi, op = tr.t.to_numpy(), tr.low.to_numpy(), tr.high.to_numpy(), tr.open.to_numpy()
    first = {int(a): i for i, a in enumerate(tt)}
    taker = cost_bp + R513.TAKER_BP
    out = []
    for t0 in days:
        mid = m.get(t0)
        if mid is None or not mid > 0:
            continue
        i0 = first.get(int(t0))
        gap_bp = (op[i0] / mid - 1) * 1e4 if i0 is not None else np.nan
        for side, sgn in (("buy", 1), ("sell", -1)):
            for h in horizons:
                end = t0 + h * R513.H_MS
                mid_h = m.get(end)
                if mid_h is None or not mid_h > 0:
                    continue
                miss = sgn * (mid_h / mid - 1) * 1e4 + taker
                inside = tt + R513.M5_MS <= end
                for k in offsets:
                    limit = mid * (1 - sgn * k * hs_bp / 1e4)
                    through = (lo < limit) if sgn == 1 else (hi > limit)
                    first_fill = bool(through[i0]) if i0 is not None else False
                    for lat in lats:
                        sel = inside & (tt >= t0 + lat * 60_000)
                        fill = bool(through[sel].any())
                        p = -k * hs_bp + R513.MAKER_BP if fill else miss
                        out.append({"t": t0, "side": side, "h": h, "lat": lat, "k": k, "fill": fill,
                                    "first_candle_fill": first_fill, "gap_bp": gap_bp, "passive_bp": p,
                                    "taker_bp": taker, "saving_bp": taker - p})
    return pd.DataFrame(out)


def verdict(level, drop):
    """level: the decided cell's daily test; drop: the paired daily drop, R513's cell minus the decided cell."""
    if min(level.get("days", 0), drop.get("days", 0)) < 30:
        return "UNREADABLE"
    if not (math.isfinite(drop.get("mean_bp", float("nan"))) and math.isfinite(drop.get("se_bp", float("nan")))):
        return "UNDEFINED"
    lo, hi = drop["mean_bp"] - Z95 * drop["se_bp"], drop["mean_bp"] + Z95 * drop["se_bp"]
    if level["mean_bp"] <= 0 or lo > HALF_BP:
        return "FRAGILE"
    if hi < HALF_BP:
        return "ROBUST"
    return "UNSETTLED"


def paired(rows, a, b):
    """Daily mean of saving(a) - saving(b) for two cells given as {lat, k, h}, over the orders both cells hold;
    NW at lag 5. se_bp is mean / t, or 0 when every day's difference is the same."""
    def cell(c):
        g = rows[(rows.lat == c["lat"]) & (rows.k == c["k"]) & (rows.h == c["h"])]
        return g.set_index(["t", "key", "side"]).saving_bp
    d = (cell(a) - cell(b)).dropna().groupby(level="t").mean().sort_index().to_numpy(float)
    if len(d) < 10:
        return {"days": int(len(d))}
    if np.allclose(d, d[0]):
        return {"days": int(len(d)), "mean_bp": float(d.mean()), "nw_t": float("nan"), "se_bp": 0.0}
    _, mu, t = newey_west_t(d, 5)
    return {"days": int(len(d)), "mean_bp": float(mu), "nw_t": float(t),
            "se_bp": float(abs(mu / t)) if t else float("nan")}


def reproduce(rows, r513):
    """lat 0, k 1 must equal R513's rows (thin coins): same fill and saving on every (key, t, side, h)."""
    a = rows[(rows.lat == 0) & (rows.k == 1.0)].set_index(["key", "t", "side", "h"]).sort_index()
    b = r513[r513.thin & r513.h.isin(HORIZONS)].set_index(["key", "t", "side", "h"]).sort_index()
    if len(a) != len(b) or not a.index.equals(b.index):
        return {"ok": False, "rows": [int(len(a)), int(len(b))]}
    fill_ok = bool((a.fill.to_numpy() == b.fill_cons.to_numpy()).all())
    dev = float(np.max(np.abs(a.saving_bp.to_numpy() - b.saving_bp.to_numpy())))
    return {"ok": fill_ok and dev <= REPRO_TOL_BP, "rows": int(len(a)), "max_dev_bp": dev}


def describe(rows, coins):
    """Diagnostics on the R513 cell (lat 0, k 1, H 6): where the fills come from, and the decision-price gap."""
    g = rows[(rows.lat == 0) & (rows.k == 1.0) & (rows.h == R513.PRIMARY_H)].merge(coins[["key", "hs_bp"]], on="key")
    f = g[g.fill]
    gap = g.drop_duplicates(["key", "t"])
    gap = gap[gap.gap_bp.notna()]
    sgap = np.where(g.side == "buy", -g.gap_bp, g.gap_bp)     # > 0: the first print sits on the side where the limit is
    first = g.first_candle_fill.to_numpy()

    def mean_or_none(x):
        x = x[np.isfinite(x)]
        return float(x.mean()) if len(x) else None
    return {
        "fill_rate": float(g.fill.mean()),
        "share_of_fills_in_first_candle": float(f.first_candle_fill.mean()) if len(f) else None,
        "gap_bp": {"mean": float(gap.gap_bp.mean()), "median": float(gap.gap_bp.median()),
                   "mean_abs": float(gap.gap_bp.abs().mean()),
                   "share_abs_above_hs": float((gap.gap_bp.abs() > gap.hs_bp).mean()),
                   "coin_days": int(len(gap))} if len(gap) else None,
        "signed_gap_on_first_candle_fills_bp": mean_or_none(sgap[first]),
        "signed_gap_other_orders_bp": mean_or_none(sgap[~first]),
    }


def check_receipts():
    """Every receipt check_data trusts must still hash to the manifest frozen with the PREREG."""
    want = dict(line.split()[::-1] for line in RECEIPTS.read_text().strip().splitlines())
    bad = [rel for rel, h in want.items() if prereg.sha256_file(ROOT / rel) != h]
    if bad:
        raise SystemExit(f"{len(bad)} receipts differ from the frozen manifest, e.g. {bad[:3]}")
    return len(want)


def write_manifest(coins):
    """Before the freeze only: the sha256 of each thin coin's receipt."""
    lines = []
    for s in sorted(coins.kraken):
        rel = (R513.DATA / "receipts" / f"{s}.json").relative_to(ROOT)
        lines.append(f"{prereg.sha256_file(ROOT / rel)} {rel}")
    RECEIPTS.write_text("\n".join(lines) + "\n")


def run():
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res = LANE / "results"
    if (res / "started.json").exists():
        raise SystemExit("this lane was started once already: it is read once")
    print(f"receipts: {check_receipts()} matched")
    coins = R513.coin_table()
    R513.check_data(coins)
    coins = coins[coins.thin]
    res.mkdir(parents=True, exist_ok=True)
    (res / "started.json").write_text(json.dumps({"started": pd.Timestamp.utcnow().isoformat()}) + "\n")
    days = list(range(R513.ms(R513.START), R513.ms(R513.END) + R513.DAY, R513.DAY))
    parts = []
    for _, r in coins.iterrows():
        tr = pd.read_parquet(R513.DATA / "trade5m" / f"{r.kraken}.parquet")
        mk = pd.read_parquet(R513.DATA / "mark1h" / f"{r.kraken}.parquet")
        df = simulate(tr, mk, r.hs_bp, r.cost_1000_bp, days)
        if len(df):
            parts.append(df.assign(key=r.key))
    rows = pd.concat(parts, ignore_index=True)
    rep = reproduce(rows, pd.read_parquet(R513_ROWS))
    if not rep["ok"]:
        (res / "summary.json").write_text(json.dumps({"verdict": "NOT_REPRODUCED", "reproduces_r513": rep}) + "\n")
        raise SystemExit(f"lat 0, k 1 does not reproduce R513 row by row: {rep}")
    out = {"thin_coins": int(coins.shape[0]), "reproduces_r513": rep, "cells": {}}
    for (h, lat, k), g in rows.groupby(["h", "lat", "k"]):
        out["cells"][f"H{h} lat{lat} k{k}"] = {**R513.daily_test(g), "fill": float(g.fill.mean()),
                                              "orders": int(len(g))}
    p = PRIMARY
    prim = out["cells"][f"H{p['h']} lat{p['lat']} k{p['k']}"]
    drop = paired(rows, BASE, p)
    out["decided"] = {"level": prim, "drop": drop, "half_bp": HALF_BP, "verdict": verdict(prim, drop)}
    out["drop_by_side"] = {s: paired(rows[rows.side == s], BASE, p) for s in ("buy", "sell")}
    out["by_side"] = {s: R513.daily_test(rows[(rows.side == s) & (rows.h == p["h"]) & (rows.lat == p["lat"])
                                              & (rows.k == p["k"])]) for s in ("buy", "sell")}
    out["diagnostics"] = describe(rows, coins)
    rows[rows.h == p["h"]].to_parquet(res / "rows_h6.parquet", index=False)
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"decided": out["decided"]}, indent=1, default=float))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["manifest"]:
        c = R513.coin_table()
        write_manifest(c[c.thin])
    else:
        run()
