"""M588 (IDXRES1): when the Nasdaq 100's last 5 minutes sit far from what the S&P 500 implies, does the gap close?

Every 5 minutes in New York hours, the Nasdaq's 5-minute return is fitted on the S&P 500's over the 663 rows before (no intercept). When the gap is at or above the 90th
percentile of the window's own gaps, sell the gap: against the Nasdaq, with the S&P 500 as the hedge, for 5 minutes, entered 0, 1 or 2 minutes later. Gross, in bp of the
Nasdaq leg; a hedged micro round trip costs about 1.43 bp (experiments/idx_residual_v1/PREREG.md). Free one-minute bid quotes (HistData.com).

usage: python scripts/measure_index_residual.py FOLDER [START END]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_noise_area as noise  # noqa: E402

WIN = 663


def main():
    folder, start, end = sys.argv[1], *(sys.argv[2:4] or ("2011-01-01", "2022-01-01"))
    a, b = (noise.bars(folder, p, start, end) for p in ("NSXUSD", "SPXUSD"))
    days = a[0].intersection(b[0])
    n, s = (np.log(x[1][x[0].get_indexer(days)]) * 1e4 for x in (a, b))
    marks = np.arange(4, 390, 5)                                    # the minute ending at 9:35, 9:40, ...
    rn, rs = np.diff(n[:, marks], axis=1).ravel(), np.diff(s[:, marks], axis=1).ravel()
    day, m = np.repeat(np.arange(len(days)), len(marks) - 1), np.tile(marks[1:], len(days))
    cx, xy = np.r_[0, np.cumsum(rs * rs)], np.r_[0, np.cumsum(rs * rn)]
    i = np.arange(WIN, len(rn))
    beta = (xy[i] - xy[i - WIN]) / (cx[i] - cx[i - WIN])
    out = []
    for j, bt in zip(i, beta):
        res = np.abs(rn[j - WIN:j] - bt * rs[j - WIN:j])
        gap = rn[j] - bt * rs[j]
        if abs(gap) >= np.partition(res, int(0.9 * (WIN - 1)))[int(0.9 * (WIN - 1))] and m[j] <= 380:
            d, t = day[j], m[j]
            out.append((days[d], abs(gap), *(-np.sign(gap) * ((n[d, t + k + 5] - n[d, t + k]) - bt * (s[d, t + k + 5] - s[d, t + k])) for k in (0, 1, 2))))
    t = pd.DataFrame(out, columns=["day", "gap", "at once", "1 min later", "2 min later"])
    w = t.day.dt.strftime("%G-%V")
    print(f"{len(days)} days {days[0].date()} to {days[-1].date()}, {len(t)} trades, mean gap {t.gap.mean():.2f} bp, median hedge {np.median(beta):.2f}")
    for k in ("at once", "1 min later", "2 min later"):
        g = t[k].groupby(w).agg(["sum", "count"])
        mean = g["sum"].sum() / g["count"].sum()
        se = np.sqrt(((g["sum"] - mean * g["count"]) ** 2).sum()) / g["count"].sum()
        print(f"  {k:12s} gross {mean:+.2f} bp, t {mean / se:5.1f} | by year", " ".join(f"{y}: {v:+.2f}" for y, v in t[k].groupby(t.day.dt.year).mean().items()))


if __name__ == "__main__":
    main()
