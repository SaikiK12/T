"""What the page can answer, and which account to choose: made-up years drawn from the 42 closures already read (experiments/companion_v1/results/desk_days.csv), the gain cut, the swings never. Five scenarios and
their weights are guesses, R1425's. Every account is read by `lab.money.decide` with ITS OWN imagined worst: two week-end lines lost whole, plus the whole loss of a people-only lot of 1,000 dollars left without its
hedge in a fall of 12% where there is one. People-only orders leave after 13 weeks unless R1440 says PAYS (its page's power). usage: python experiments/account_v1/results/power.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_weekend_account as acc  # noqa: E402

d = pd.read_csv(R / "experiments/companion_v1/results/desk_days.csv", index_col="day", parse_dates=True); W = d.dropna(subset=["W8"])
P = d.P.reindex(pd.date_range("2025-12-09", "2026-11-09")); P = (P.fillna(0) * (P.mean() / P.fillna(0).mean())).rolling(7).sum().reindex(W.index).bfill()      # the seven days that end with the closure
CASES = [(.10, 1, .99, "all of the gain"), (.20, .7, .75, "70%"), (.30, .5, .5, "half"), (.20, .25, .15, "a quarter"), (.20, 0, .025, "nothing")]; IX, N = pd.date_range("2027-01-02", periods=39, freq="W-SAT"), 2000


def years(x, keep, p=None, stay=0., seed=1444):
    g = np.random.default_rng(seed); x = x - x.mean() * (1 - keep); q = 0 * x if p is None else p - p.mean() * (1 - keep)
    for _ in range(N):
        i = g.integers(0, len(x), 39); y = q[i].copy(); y[13:] *= g.random() < stay; yield x[i] + y


print(f"{len(W)} closures; dollars a closure, mean and swing: 5x {W.W5.mean():.1f}, {W.W5.std():.1f}; 8x {W.W8.mean():.1f}, {W.W8.std():.1f}; people-only in the same week {P.mean():.1f}, {P.std():.1f}")
print("THIS PAGE, its own words"); tot = {}
for w, keep, stay, name in CASES:
    c = {}
    for y in years(W.W8.to_numpy(), keep):
        a = pd.Series(y * 5, IX); k = acc.word(a[:23], 1); k = f"{k} at look 1" if k != "GO ON" else f"{acc.word(a, 2)} at look 2"; c[k] = c.get(k, 0) + 1 / N
    for k, v in c.items(): tot[k] = tot.get(k, 0) + w * v
    print(f"  {name:16s} weight {w:.0%}: " + ", ".join(f"{k} {v:.1%}" for k, v in sorted(c.items())))
print("  weighted: " + ", ".join(f"{k} {v:.1%}" for k, v in sorted(tot.items())))
print("THE CHOICE: chance to pass the money rule by the 39th closure, each account with its own imagined worst")
for name, x, p, worst in (("week-end orders at 5x (R1425)", W.W5, None, .12), ("week-end orders at 8x (this page)", W.W8, None, .075), ("  the same, the loss counted twice", W.W8, None, .15), ("8x and people-only orders, one lot at a time", W.W8, P, .135), ("8x and people-only orders, two lots at a time", W.W8, P, .195)):
    s = gain = 0.
    for w, keep, stay, _ in CASES:
        for y in years(x.to_numpy(), keep, None if p is None else p.to_numpy(), stay):
            r = y / 2000; s += w / N * (acc.money.decide(r[:23], worst)["pass"] or r[:23].mean() > 0 and acc.money.decide(r, worst)["pass"]); gain += w / N * y.mean() / 7
    print(f"  {name:48s} worst {worst:.1%}: {s:.1%}; mean gain over the scenarios {gain:+.2f} $ a day")
