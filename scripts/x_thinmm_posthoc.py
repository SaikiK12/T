"""Post-hoc reads of x_thinmm_v1 (R865), after the frozen read; none of this changes the verdict.

(1) Second source for the world mid: Binance USD-M 1m open (USD) against Kraken's own index (charts v1 spot 1h,
    data/index_gap_20261223/kraken_spot_1h) at each hour of the sampled coin-days.
(2) Where the loss comes from: fills bucketed by the world's move over the quote minute, signed for our side
    (entry_bp - k = side x (W_{t+1} - W_t) / W_t, up to second order): with us, against us by less than k, against us
    by more than k (the stale quote was run over). Mean net at 1x and share of fills per bucket, thin coins.
(3) The forced-unwind leg: entry edge, unwind basis and net for fills that netted fully vs fills force-unwound.
usage: python scripts/x_thinmm_posthoc.py   -> experiments/x_thinmm_v1/results/posthoc.json
"""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import thinmm as run  # noqa: E402
from lab import thinmm as tm  # noqa: E402

RES = ROOT / "experiments" / "x_thinmm_v1" / "results"
IDX = ROOT / "data" / "index_gap_20261223" / "kraken_spot_1h"


def world_vs_index():
    out = {}
    for g in ("thin", "liquid"):
        d = []
        for r in [x for x in run.sample() if x["group"] == g]:
            p = IDX / f"{r['kraken']}.json"
            w = run.load_world(r)
            if not p.exists() or not w:
                continue
            ser = {int(c["time"]): float(c["open"]) for c in json.loads(p.read_text())["candles"]
                   if int(c["time"]) < run.CUT_MS}
            t0 = int(datetime.fromisoformat(r["day"]).replace(tzinfo=timezone.utc).timestamp() * 1000)
            vals = [(ser.get(t0 + h * 3_600_000), w[h * 60]) for h in range(24)]
            vals = [(a, b) for a, b in vals if a and b]
            if not vals:
                continue
            f = 10.0 ** round(float(np.median([math.log10(a / b) for a, b in vals])))
            d += [1e4 * math.log(b * f / a) for a, b in vals]
        v = np.array(d)
        if len(v):
            out[g] = {"n_hours": int(len(v)), "median_bp": round(float(np.median(v)), 2),
                      "median_abs_bp": round(float(np.median(np.abs(v))), 2),
                      "p95_abs_bp": round(float(np.percentile(np.abs(v), 95)), 2),
                      "share_abs_gt_100bp": round(float(np.mean(np.abs(v) > 100)), 4)}
    return out


def buckets(F):
    out = {}
    for k in run.KS:
        x = F[(F.group == "thin") & (F.k == k)].copy()
        x["move"] = x.entry_bp - k
        lab = np.where(x.move >= 0, "with_us", np.where(x.move > -k, "against_lt_k", "against_gt_k"))
        res = {}
        for b in ("with_us", "against_lt_k", "against_gt_k"):
            y = x[lab == b]
            if len(y):
                mu, se, t, G = tm.clustered_mean(list(y.net_bp_1x), list(y.usd), list(y.day))
                res[b] = {"share_fills": round(len(y) / len(x), 3), "mean_net_bp_1x": round(mu, 2), "t": round(t, 2),
                          "mean_entry_bp": round(float(np.average(y.entry_bp, weights=y.usd)), 2)}
        full = x[x.unwound_usd <= 1e-9]
        forced = x[x.unwound_usd > 1e-9]
        res["netted_fully"] = {"share_fills": round(len(full) / len(x), 3),
                               "mean_net_bp_1x": round(float(np.average(full.net_bp_1x, weights=full.usd)), 2)}
        res["force_unwound"] = {"share_fills": round(len(forced) / len(x), 3),
                                "mean_net_bp_1x": round(float(np.average(forced.net_bp_1x, weights=forced.usd)), 2),
                                "mean_unwind_basis_bp": round(float(np.average(forced.unwind_basis_bp,
                                                                                 weights=forced.usd)), 2)}
        out[str(k)] = res
    return out


def main():
    F = pd.read_csv(RES / "fills.csv.gz")
    out = {"note": "post hoc, after the frozen read; does not change R865's verdict",
           "world_vs_kraken_index_1h": world_vs_index(), "loss_buckets_thin": buckets(F)}
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
