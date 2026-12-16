"""R562 power: synthetic first passages through the runner's own day_t, diff_t and decide (written before the run).

Each of 50 days holds 135 round and 135 control fades (one half-step grid, the primary's control) at (s, T) = (20, 20)
points with NQ at 25,000 (1 point = 0.4 bp). A trade wins +T (or loses -s) with probability 0.5 + delta (round) or 0.5 (placebo) plus a day shock u_d
shared by every trade of that day (a trend day hurts all fades), u_d ~ N(0, SIGMA_DAY), and a level shock shared by
the fades of one grid that day, N(0, SIGMA_GRID), plus (third block) a grid shock shared by a whole week, N(0,
SIGMA_WEEK): dependence one level above the day pairing the decision blocks on (CLAUDE.md step 4, L118). Cost: the MNQ fee 0.603 points = 0.24 bp and one spread per round trip, 0.75 points = 0.30 bp (the mean quoted spread
of the 11-30 week; 0.5 and 1.16 points in the 01-05 and 06-22 weeks).
Prints P(PROMISING), P(MECHANISM or better) and the false-alarm rate (delta 0).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402

PT_BP, FEE_BP, SPREAD_BP = 0.4, 0.24, 0.30
DAYS, PER_DAY, NPLAC = 50, 135, 1


def one(delta, sigma_day, sigma_grid, rng, s=20.0, T=20.0, sigma_week=0.0):
    day = np.repeat(np.arange(DAYS), PER_DAY)
    u = rng.normal(0, sigma_day, DAYS)
    rows = []
    for g in range(NPLAC + 1):
        v = rng.normal(0, sigma_grid, DAYS) + np.repeat(rng.normal(0, sigma_week, DAYS // 5), 5)
        p = np.clip(0.5 + (delta if g == 0 else 0.0) + u[day] + v[day], 0, 1)
        win = rng.random(len(day)) < p
        gross = np.where(win, T, -s) * PT_BP - SPREAD_BP
        rows.append(pd.DataFrame({"grid": "round" if g == 0 else f"p{g}", "day": day, "gross_bp": gross,
                                  "fee_bp": FEE_BP}))
    ev = pd.concat(rows, ignore_index=True)
    r, pl = ev[ev.grid == "round"], ev[ev.grid != "round"]
    m, se, t = R.day_t(r.gross_bp - r.fee_bp, r.day)
    dm, dse, dt, nd = R.diff_t(r, pl)
    return R.decide({"net1_bp": m, "net1_t": t, "diff_bp": dm, "diff_t": dt})


def main(n=1000):
    rng = np.random.default_rng(562)
    print("delta  sigma_day sigma_grid  P(PROMISING)  P(MECHANISM or PROMISING)  P(NULL)")
    for sd, sg, sw in ((0.05, 0.02, 0.0), (0.10, 0.04, 0.0), (0.10, 0.04, 0.02)):
        for delta in (0.0, 0.0225, 0.045, 0.09):
            out = pd.Series([one(delta, sd, sg, rng, sigma_week=sw) for _ in range(n)]).value_counts(normalize=True)
            print(f"{delta:6.4f} {sd:9.2f} {sg:10.2f} week {sw:4.2f}  {out.get('PROMISING', 0):12.3f}  "
                  f"{out.get('PROMISING', 0) + out.get('MECHANISM', 0):25.3f}  {out.get('NULL', 0):7.3f}", flush=True)


if __name__ == "__main__":
    main()
