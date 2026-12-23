"""R925 x_thinhist_v1 post hoc (after T0; not decisive, no carry P&L): where the frozen proxy's T0 failure comes from.

On the validation months' thin coin-days (T0's eligible coins, the frozen raw_mark proxy): pooled corr without capped
hours, pooled corr of within-coin demeaned daily rates (dynamics against level), and the share of the absolute error
held by the 5 worst coins.

    python scripts/x_thinhist_posthoc.py    -> experiments/x_thinhist_v1/results/posthoc.json
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import krakenhist as kh  # noqa: E402
from lab import prereg  # noqa: E402
from lab import thinhist as th  # noqa: E402
import run_x_thinhist as rt  # noqa: E402

DAY = rt.DAY


def main():
    sha = prereg.verify(rt.LANE / "PREREG.md")
    fr = rt.frames(rt.FIT1, rt.VAL1)
    recs = []
    for k, (r, f, hl, vol) in fr.items():
        rec = th.rate(f, ("one", "mark"), (0.0, 1.0))
        day = (f.index.to_numpy() // DAY) * DAY
        cap = pd.Series((np.abs(f.pub.to_numpy()) >= 0.0025 * 0.999).astype(float), index=day).groupby(level=0).max()
        j = pd.concat([kh.daily_mean_bp(f.index.to_numpy(), rec).rename("r"),
                       kh.daily_mean_bp(f.index.to_numpy(), f.pub.to_numpy()).rename("p"), vol.rename("vol"),
                       cap.rename("cap")], axis=1).dropna(subset=["r", "p", "vol"])
        j = j[j.vol < rt.V_STAR]
        if len(j) >= rt.MIN_VAL_DAYS:
            recs.append(j.assign(key=k))
    z = pd.concat(recs)
    nocap = z[z.cap == 0]
    dm = z.assign(r=z.r - z.groupby("key").r.transform("mean"), p=z.p - z.groupby("key").p.transform("mean"))
    err = z.assign(e=(z.r - z.p).abs()).groupby("key").e.sum().sort_values(ascending=False)
    lvl = z.groupby("key")[["r", "p"]].mean()
    out = {"prereg_sha256": sha, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "coin_days": int(len(z)), "coins": int(z.key.nunique()),
           "days_with_a_capped_hour_share": float(z.cap.mean()),
           "pooled_without_capped_days": kh.metrics(nocap.r, nocap.p) | {"days": int(len(nocap))},
           "pooled_within_coin_demeaned": kh.metrics(dm.r, dm.p),
           "coin_level_means_corr": kh.metrics(lvl.r, lvl.p),
           "worst5_coins_abs_error_share": float(err.head(5).sum() / err.sum()), "worst5": err.head(5).index.tolist(),
           "worst5_pub_minus_rec_mean_bp_day": {k: float((z[z.key == k].p - z[z.key == k].r).mean())
                                                for k in err.head(5).index}}
    rest = z[~z.key.isin(err.head(5).index)]
    out["pooled_without_worst5"] = kh.metrics(rest.r, rest.p)
    (rt.LANE / "results" / "posthoc.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
