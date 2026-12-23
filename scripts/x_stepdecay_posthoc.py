"""Post hoc labels for x_stepdecay_v1 (R923), not in the frozen PREREG; reads only the lane's committed results.

P1: the frozen half-life label fits ln(monthly 2x net) on the month index over every month with net > 0, and the
    rebuilt book's first month (2025-12) holds a single day (first book day 2025-12-31), so the fit is driven by it.
    P1 refits on the full months 2026-01..2026-09 and reports the share of the pre-to-post fall each model implies.
P2: the money split around the event on the book's full months (results/book_daily.csv).
P3: S1 restricted to the gap the book's 20 slots can hold: per day the mean of the 20 largest |trailing 14-day mean D|
    (SEGMENT P5's top-20 statistic), the frozen break model, donut, placebo and Monte Carlo calibration (run here on
    this series' own whole-window AR(1)); seen rows < 2026-10-01 re-read through the lane's frozen readers.

usage: python scripts/x_stepdecay_posthoc.py   -> experiments/x_stepdecay_v1/results/posthoc.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg, stepdecay as sd  # noqa: E402

LANE = ROOT / "experiments" / "x_stepdecay_v1"
RES = LANE / "results"


def main():
    digest = prereg.verify(LANE / "PREREG.md")
    b = pd.read_csv(RES / "book_daily.csv", parse_dates=["date"])
    mo = b["date"].dt.strftime("%Y-%m")
    days = b.groupby(mo).size()
    path = b.groupby(mo)["net_2x"].mean()
    full = path[days >= 28]
    hl = sd.monthly_half_life(full.to_numpy())
    pre = full[full.index < "2026-06"]
    post = full[full.index >= "2026-06"]
    out = {"prereg_sha256": digest, "days_per_month": {k: int(v) for k, v in days.items()},
           "P1_half_life_full_months": {**hl, "month_labels": list(full.index),
                                        "ci95_half_life_months": _ci(hl)},
           "P2_monthly_means": {"pre_full_months_2x": float(pre.mean()), "post_months_2x": float(post.mean()),
                                "post_over_pre": float(post.mean() / pre.mean())}}
    out["P3_top20_persistent_gap"] = top20()
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


def top20():
    import numpy as np
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_x_stepdecay as r
    table = pd.read_csv(r.SYMBOLS)
    g = r.daily_sums(r.hourly_funding())
    D, _ = r.gap_matrix(table, g)
    a = D.rolling(r.TRAIL, min_periods=r.TRAIL_MIN).mean().abs()
    n = a.notna().sum(axis=1)
    y = a.apply(lambda row: row.dropna().nlargest(20).mean(), axis=1).where(n >= r.MIN_COINS).dropna()
    day = y.index.to_numpy(np.int64)
    X = np.column_stack([np.ones(len(y)), day - day[0]])
    e = y.to_numpy() - X @ np.linalg.lstsq(X, y.to_numpy(), rcond=None)[0]
    phi = float(np.corrcoef(e[1:], e[:-1])[0, 1])
    mc = sd.ar1_power(phi, float(np.std(e[1:] - phi * e[:-1])), len(y), int(r.E_DAY - day[0]), r.DONUT, r.LAG_SERIES)
    cal = {"b": mc["true_se_b"], "c": mc["true_se_c"], "d": mc["true_se_d"]}
    pl = sd.placebo(y.to_numpy(), day, r.E_DAY, r.LAG_SERIES, r.DONUT)
    fit = pl["event"]
    fall = sd.fall_parts(fit, r.ms(r.FALL[0]) // r.DAY, r.ms(r.FALL[1]) // r.DAY, r.E_DAY)
    mo = pd.Series(y.to_numpy(), index=pd.to_datetime(day * r.DAY, unit="ms")).groupby(lambda t: t.strftime("%Y-%m")).mean()
    return {"days": int(len(y)), "monthly": {k: float(v) for k, v in mo.items()}, "fit": fit, "fall": fall,
            "power": mc, "t_calibrated": sd.calibrated_t(fit, cal), "placebo_n": pl["n_placebo"],
            "placebo_p": pl["p_one_sided"], "placebo_rank": pl["rank_most_negative"],
            "verdict": sd.classify(fit, pl["p_one_sided"], fall, se_cal=cal)}


def _ci(hl):
    lam, se = hl["lambda"], hl["se"]
    import math
    lo, hi = lam - 1.96 * se, lam + 1.96 * se
    f = lambda x: (math.log(2.0) / x) if x > 0 else None
    return {"lambda_lo": lo, "lambda_hi": hi, "half_life_at_lambda_hi": f(hi), "half_life_at_lambda_lo": f(lo)}


if __name__ == "__main__":
    main()
