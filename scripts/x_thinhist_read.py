"""R925 x_thinhist_v1 read (written after the freeze, before the read; PREREG section "Order" steps 3-5).

    python scripts/x_thinhist_read.py t0    # once: the frozen gate on the validation months, pooled and by tercile
    python scripts/x_thinhist_read.py t2    # capacity label (daily trade bars only, no funding)

T1 (`run`) exists only if T0 passes (PREREG): the out-of-time fetch and the book are not run otherwise.
Each step calls lab.prereg.verify first and writes its own sha256 into its result file.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab import thinhist as th  # noqa: E402
import run_x_krakenhist as rk  # noqa: E402
import run_x_thinhist as rt  # noqa: E402

LANE = rt.LANE
RES = LANE / "results"
DAY = rt.DAY
ms = rt.ms
SELF = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
STAKES_EUR, LEVS, EUR_USD, SLOTS = (2_000, 10_000, 50_000), (1, 2, 3), 1.0699, 20
COST_A_BP, COST_Y, COST_SIGMA = 9.6, 0.076, 0.044      # thin-class fit, docs/reviews/kraken_capacity_20261223.md:51


def thin_cost_bp(q_usd, v_usd, a_bp=COST_A_BP, y=COST_Y, sigma=COST_SIGMA):
    """Thin-class cost of one leg-side order of q_usd on a coin trading v_usd a day: a + Y sigma sqrt(Q/V), in bp."""
    return a_bp + y * sigma * math.sqrt(q_usd / v_usd) * 1e4


def leg_usd(stake_eur, lev, slots=SLOTS, eur_usd=EUR_USD):
    """Per-coin, per-leg notional in USD: stake x L / (2 slots-legs x K) at the review's 1.0699 $/EUR."""
    return th.stake_notional_per_leg(stake_eur * lev, slots, eur_usd)


def t0():
    sha = prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    if (RES / ".t0_started").exists():
        raise SystemExit("T0 already read: read once")
    (RES / ".t0_started").write_text(pd.Timestamp.now(tz="UTC").isoformat() + "\n")
    cal = json.loads((LANE / "calibration.json").read_text())
    name, coef = cal["chosen"]["name"], tuple(cal["chosen"]["coef"])
    cuts = tuple(cal["terciles"]["cuts_usd_per_day"])
    fr = rt.frames(rt.FIT1, rt.VAL1)
    elig = {}
    for k, v in fr.items():
        r, f, hl, vol = v
        days = set((f.index.to_numpy() // DAY) * DAY)
        if int(((vol < rt.V_STAR) & vol.index.isin(days)).sum()) >= rt.MIN_VAL_DAYS:
            elig[k] = v
    out = {"read_script_sha256": SELF, "prereg_sha256": sha, "proxy": name, "coef": coef, "cuts": cuts,
           "coins_eligible": len(elig), "cells": {}}
    pooled, rows = rt.score(elig, name, coef, rt.FIT1, rt.VAL1)
    out["cells"]["pooled"] = {**pooled, "gate": rt.gate(pooled)}
    for t in (1, 2, 3):
        p, _ = rt.score(elig, name, coef, rt.FIT1, rt.VAL1, {"cuts": cuts, "t": t})
        out["cells"][f"tercile_{t}"] = {**p, "gate": rt.gate(p)}
    out["T0_verdict"] = "PASS" if all(c["gate"]["pass"] for c in out["cells"].values()) else "FAIL"
    pd.DataFrame(rows).to_csv(RES / "t0_coin.csv", index=False)
    # post hoc (not decisive): every calibration candidate on the same validation cells
    ph = {}
    for n in rt.SPECS:
        c = tuple(cal["candidates"][n]["coef"])
        p, _ = rt.score(elig, n, c, rt.FIT1, rt.VAL1)
        ph[n] = {"pooled": {"corr": p["daily"]["corr"], "me": p["daily"]["me"], "mae": p["daily"]["mae"],
                            "sign_D": p["sign_D_daily"], "n": p["daily"]["n"]}, "gate": rt.gate(p)["pass"]}
    out["posthoc_all_candidates_validation"] = ph
    (RES / "t0.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"T0": out["T0_verdict"], "coins": len(elig),
                      "cells": {k: {"corr": v["daily"]["corr"], "me": v["daily"]["me"], "mae": v["daily"]["mae"],
                                    "signD": v["sign_D_daily"], "n": v["daily"]["n"], "gate": v["gate"]}
                                for k, v in out["cells"].items()},
                      "posthoc": {k: (round(v["pooled"]["corr"] or 0, 3), round(v["pooled"]["mae"], 2), v["gate"])
                                  for k, v in ph.items()}}, default=float))
    return out


def t2():
    sha = prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    cal = json.loads((LANE / "calibration.json").read_text())
    cuts = tuple(cal["terciles"]["cuts_usd_per_day"])
    windows = {"oot_2024-01-01_2025-12-16": (ms("2024-01-01"), ms("2025-12-17")),
               "seen_2025-12-17_2026-09-30": (ms("2025-12-17"), rk.CUT)}
    out = {"read_script_sha256": SELF, "prereg_sha256": sha, "eur_usd": EUR_USD, "slots": SLOTS,
           "cost_curve": {"a_bp": COST_A_BP, "Y": COST_Y, "sigma": COST_SIGMA, "source":
                          "docs/reviews/kraken_capacity_20261223.md:51 (thin class, delta 0.5)"},
           "r510_measured_bp": 18.0, "windows": {}}
    for wname, (lo, hi) in windows.items():
        assert hi <= rk.CUT
        recs = []
        for _, r in rk.symbols().iterrows():
            p = rk.POOL / "kraken" / "bars" / f"{r.kraken}.parquet"
            if not p.exists():
                continue
            b = pq.read_table(p, columns=["t", "close", "volume"], filters=[("t", ">=", lo - 32 * DAY),
                                                                           ("t", "<", hi)]).to_pandas()
            if b.empty:
                continue
            s = pd.Series((b.close * b.volume).to_numpy(), index=(b.t.to_numpy() // DAY) * DAY).groupby(level=0).sum()
            idx = pd.RangeIndex(int((lo - 32 * DAY) // DAY), int(hi // DAY)) * DAY
            s = s.reindex(idx).fillna(0.0)
            med = s.rolling(30, min_periods=30).median().shift(1)
            mean = s.rolling(30, min_periods=30).mean().shift(1)
            z = pd.DataFrame({"med": med, "mean": mean})
            listed = int(b.t.min()) // DAY * DAY + 30 * DAY   # trailing window fully after the first daily bar
            z = z[(z.index >= max(lo, listed)) & (z.index < hi)].dropna()
            z = z[z.med < rt.V_STAR]
            if len(z):
                recs.append(z.assign(key=r.key))
        z = pd.concat(recs)
        z["tercile"] = th.tercile_of(z.med.to_numpy(), *cuts)
        cell = {"thin_coin_days": int(len(z)), "coins": int(z.key.nunique()),
                "median_trailing_mean_usd_per_day": float(z["mean"].median()),
                "by_tercile_median_usd_per_day": {str(t): float(g["mean"].median()) for t, g in z.groupby("tercile")},
                "zero_volume_share": float((z["mean"] <= 0).mean()), "stakes": {}}
        v = z["mean"].to_numpy()
        pos = v > 0
        for st in STAKES_EUR:
            for L in LEVS:
                q = leg_usd(st, L)
                qv = q / v[pos]
                cell["stakes"][f"{st}eur_{L}x"] = {
                    "leg_usd": q, "median_QV": float(np.median(qv)), "share_QV_gt_1pct": float(np.mean(qv > 0.01)),
                    "share_QV_gt_5pct": float(np.mean(qv > 0.05)),
                    "cost_bp_at_median_QV": thin_cost_bp(q, q / float(np.median(qv))),
                    "by_tercile_median_QV": {str(t): float(np.median(q / g["mean"].to_numpy()[g["mean"].to_numpy() > 0]))
                                             for t, g in z.groupby("tercile") if (g["mean"] > 0).any()}}
        out["windows"][wname] = cell
    (RES / "t2.json").write_text(json.dumps(out, indent=1, default=float))
    brief = {w: {"days": c["thin_coin_days"], "coins": c["coins"], "medV": round(c["median_trailing_mean_usd_per_day"]),
                 "terc": {k: round(x) for k, x in c["by_tercile_median_usd_per_day"].items()},
                 "stakes": {k: (round(x["leg_usd"]), round(x["median_QV"], 4), round(x["share_QV_gt_1pct"], 3),
                                round(x["share_QV_gt_5pct"], 3), round(x["cost_bp_at_median_QV"], 1))
                            for k, x in c["stakes"].items()}} for w, c in out["windows"].items()}
    print(json.dumps(brief))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("t0", "t2"):
        raise SystemExit(__doc__)
    {"t0": t0, "t2": t2}[cmd]()
