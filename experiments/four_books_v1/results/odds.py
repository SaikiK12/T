"""After the freeze, on weeks already read: how far are the dice loaded, and what does a bigger stake do? The four books at R599's shares, at the
harder costs a critic asked for (long_past.py: the sale's hedge at 5 bp a side, the carry at twice its cost, the week-end purchase only since its contracts exist).
Draws of 4 weeks in a row, made again into years; the gain of a week is what the books give, without the interest on idle money.
Perpetual contracts and options borrow no cash: what holding them costs is their funding, already in the books. Weekly closes only: falls inside a week are not seen.
The shares add up to 1.94 times the money, so a stake of 3 is 5.8 times it: no platform's margin was checked for that.
A size of the edge below 1 takes the same swings with a smaller mean. No choice is made here: it describes, it freezes nothing."""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import long_past as L
from stake_kelly import BASE_HAZARD
F = L.F
W, CASH, N, FAIL = pd.Series(F.SHARE), F.CASH, 20000, BASE_HAZARD                # FAIL: yearly chance that a platform fails, the lab's measured base
hard = L.b.assign(weekend=L.real, sale=L.five.reindex(L.b.index), carry=L.dear).fillna(0.0)
SETS = {"April 2021 to September 2026": hard, "April 2024 to September 2026, when the contracts exist": hard[hard.index > L.before.index[-1]]}


def draws(x, weeks, rng):
    s = rng.integers(0, len(x), (N, -(-weeks // 4)))
    return x[(s[..., None] + np.arange(4)) % len(x)].reshape(N, -1)[:, :weeks]


for lab, b in SETS.items():
    w = (b @ W).to_numpy()
    m, sd = w.mean(), w.std(ddof=1)
    print(f"{lab}: {len(w)} weeks, {2000 * m / 7:.2f} euros a day on 2,000, a week swings by {2000 * sd:.0f} euros, skew {pd.Series(w).skew():+.1f}, worst {2000 * w.min():.0f}, best {2000 * w.max():.0f}")
    for k in [*b, "together"]:
        v = b[k] * W[k] if k in b else b @ W
        v = v[v != 0]
        print(f"  {k:9s} weeks won {(v > 0).mean():.0%}; mean gain {2000 * v[v > 0].mean():.0f} euros, mean loss {2000 * v[v < 0].mean():.0f}; edge over swing {v.mean() / v.std():+.2f} a week; best 5% of weeks give {v.nlargest(max(1, round(.05 * len(v)))).sum() / v.sum():.0%} of the total")
    rng = np.random.default_rng(1)
    for f in (1.0, 0.5, 0.0):
        x = w - m + f * m
        z = draws(x, 156, rng)
        print(f"  edge x{f}: chance to be above zero (above cash) after " + ", ".join(f"{t} {(z[:, :n].sum(1) > 0).mean():.0%} ({(z[:, :n].sum(1) > n * CASH).mean():.0%})" for t, n in (("a week", 1), ("a month", 4), ("3 months", 13), ("a year", 52), ("3 years", 156))))
    print(f"  growth-best stake m/s2 = {m / sd ** 2:.1f} times these shares; with half the edge {m / 2 / sd ** 2:.1f}")
    for f in (1.0, 0.5, 0.0):
        z = draws(w - m + f * m, 52, rng)
        week = np.where(rng.random((N, 4)) < FAIL, rng.integers(0, 52, (N, 4)), 99)  # four platforms, a quarter of the money on each: the week one fails
        lost = sum((week == j).sum(1)[:, None] * (np.arange(52) >= j) for j in range(52)) * 0.25
        for k in (1, 2, 3, 5):
            p = np.cumprod(np.maximum(1 + k * z, 0), axis=1)
            fall = lambda v: ((v / np.maximum(np.maximum.accumulate(v, axis=1), 1)).min(1) < .7).mean()  # noqa: E731
            f2 = p * (1 - lost)                                                   # what sat there is gone; the rest goes on
            q = 2000 * (np.quantile(p[:, -1], (.05, .5, .95)) - 1)
            print(f"  edge x{f}, stake x{k}: a year ends at {q[1]:+.0f} euros in the middle case, {q[0]:+.0f} in the worst 5%, {q[2]:+.0f} in the best 5%; above cash {(p[:, -1] > 1 + 52 * CASH).mean():.0%}, falls by 30% or more at some point {fall(p):.0%}; with platform failures {(f2[:, -1] > 1 + 52 * CASH).mean():.0%} and {fall(f2):.0%}")
print("known formula (Thorp; steady small steps): with a stake of c times the growth-best one, the chance ever to fall to a share x of the money is x**(2/c - 1)")
print("  chance ever to lose half: " + ", ".join(f"c {c} {.5 ** (2 / c - 1):.0%}" for c in (.25, .5, 1, 1.5)))
