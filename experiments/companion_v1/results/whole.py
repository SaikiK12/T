"""The money rule on the whole account against the same rule on its best piece (description on days already read, results/desk_days.csv).
W: week-end orders at 8x; P: people-only orders, lots of 1,000. Weeks (Tuesday to Monday) of 9 December 2025 to 9 November 2026 drawn with replacement, whole weeks,
so that the link between W and P stays; the gain is cut, the swings never change. P leaves after thirteen weeks unless its own page (R1440) says PAYS: its chance to stay is
that page's power. Worst week imagined: 13.5% for the account (two week-end lines lost whole, 7.5%, and one lot without its hedge in a fall of 12%, 6%), 7.5% for W alone.
CORRECTED on 31 December 2026: until then W alone, played at 8x, carried the 12% of R1425's page, which is for 5x; it read 10% where it reads 20%, and the comparison went the wrong way (experiments/account_v1/PREREG.md).
The five scenarios and their weights are my guesses (R1425's), not measures. usage: python experiments/companion_v1/results/whole.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R)]
from lab.money import decide  # noqa: E402

d = pd.read_csv(pathlib.Path(__file__).with_name("desk_days.csv"), index_col="day", parse_dates=True).reindex(pd.date_range("2025-12-09", "2026-11-09"))
full = d.P[d.P.notna()].mean(); w = d.fillna(0.0).resample("W-MON").sum() / 2000; w["P"] *= full / d.P.fillna(0).mean()      # days without Paradex's copy are not days without gain
rng, N, total = np.random.default_rng(5), 3000, 0
print(f"{len(w)} weeks; dollars a week on 2,000, mean and swing: W {2000 * w.W8.mean():.1f}, {2000 * w.W8.std():.1f}; P {2000 * w.P.mean():.1f}, {2000 * w.P.std():.1f}; link {w.W8.corr(w.P):.2f}")
COLS = ["account, 22 weeks", "account, by 39", "W alone, 22", "W alone, by 39", "account under zero at 39"]
for name, weight, keep, kept, stay in (("all of the gain", .10, 1, 1, .99), ("70%", .20, .7, .7, .75), ("half", .30, .5, .5, .5), ("a quarter", .20, .25, .25, .15), ("nothing", .20, 0, 0, .025)):
    W, P, r = (w.W8 - w.W8.mean() * (1 - keep)).to_numpy(), (w.P - w.P.mean() * (1 - kept)).to_numpy(), np.zeros(5)
    for _ in range(N):
        i = rng.integers(0, len(w), 39); x, p = W[i], P[i].copy()
        if rng.random() > stay: p[13:] = 0
        a = x + p; one, alone = decide(a[:22], .135)["pass"], decide(x[:22], .075)["pass"]
        r += [one, one or (a[:22].mean() > 0 and decide(a, .135)["pass"]), alone, alone or (x[:22].mean() > 0 and decide(x, .075)["pass"]), a.mean() <= 0]
    total = total + weight * r / N; print(f"  {name:16s} weight {weight:.0%}: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(COLS, r / N)))
print("  weighted            : " + ", ".join(f"{c} {v:.1%}" for c, v in zip(COLS, total)))
