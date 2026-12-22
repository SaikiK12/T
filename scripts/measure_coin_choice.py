"""M585: the 203 coins of data/klines_1h were chosen in 2026. How much better did they do than the other coins of the archive on the
same days? Daily equal-weight mean return of the liquid coins of each group (liquid as in R571, known at the start of the day).

A second table keeps only the coins up more than 20% in 30 days at the start of the day: the size of the same hindsight in a rule that buys strength.

usage: python scripts/measure_coin_choice.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_squeeze_up as r

MAJORS = {"BTCUSDT", "ETHUSDT"}


def main():
    grid, names, old, c, v, f = r.load([r.OLD, r.FRESH], "2020-11-01", "2026-10-01")
    ok = r.eligible(c, v)
    px = pd.DataFrame(c).ffill().to_numpy()
    days = np.arange(744, len(grid) - 24, 24)
    ret = px[days + 24] / px[days] - 1
    ret[~ok[days] | ~np.isfinite(ret)] = np.nan
    cf = np.vstack([np.zeros(c.shape[1]), np.cumsum(f, 0)])
    fund = np.where(np.isfinite(ret), cf[days + 25] - cf[days + 1], np.nan)
    when = pd.to_datetime(grid[days], unit="ms")
    keep = np.array([s not in MAJORS for s in names])
    lp = np.log(px)
    up = lp[days] - lp[days - 720] > r.UP
    table("every liquid coin", ret, fund, when, old, keep, 10)
    table("coins up more than 20% in 30 days", np.where(up, ret, np.nan), fund, when, old, keep, 3)


def table(title, ret, fund, when, old, keep, least):
    print(title)
    out = pd.DataFrame({"n_203": np.isfinite(ret[:, old & keep]).sum(1), "n_other": np.isfinite(ret[:, ~old]).sum(1),
                        "chosen": np.nanmean(ret[:, old & keep], 1), "other": np.nanmean(ret[:, ~old], 1),
                        "fund_chosen": np.nanmean(fund[:, old & keep], 1), "fund_other": np.nanmean(fund[:, ~old], 1)}, index=when)
    out = out[(out.n_203 >= least) & (out.n_other >= least)]
    out["gap"] = out.chosen - out.other
    wk = (out.index.astype("datetime64[ns]").astype("int64") // (7 * 86400 * 10**9)).to_numpy()

    def line(tag, z, w):
        m, t, _, g = r.tstat(z.gap, w)
        print(f"{tag:12s} days {len(z):5d} coins {z.n_203.mean():4.0f} / {z.n_other.mean():4.0f} | bp a day: chosen {1e4 * z.chosen.mean():6.1f} other {1e4 * z.other.mean():6.1f}"
              f" gap {1e4 * m:6.1f} t {t:5.2f} | gap a year {365 * m:6.1%} | funding gap {1e4 * (z.fund_chosen - z.fund_other).mean():5.2f}")

    line("all", out, wk)
    for y in sorted(set(out.index.year)):
        k = out.index.year == y
        line(str(y), out[k], wk[k])
    k = out.index < "2025-01-01"
    line("before 2025", out[k], wk[k])


if __name__ == "__main__":
    main()
