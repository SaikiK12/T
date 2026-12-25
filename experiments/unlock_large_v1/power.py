"""Odds of each word of R1412: whole weeks of the seen large events (R265, coin sold against bitcoin, 40 bp off) drawn at random, their mean moved to the size
said, the runner's own word(). usage: python experiments/unlock_large_v1/power.py > experiments/unlock_large_v1/results/power.txt"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import run_unlock_large as R  # noqa: E402

g = pd.read_csv(ROOT / "experiments/unlocks_v1/results/events_priced.csv")
g = g[g.V >= R.VMIN]
x, coin = (g.net1x + g.btc - 0.002).to_numpy(), g.perp.to_numpy()       # net1x has 20 bp off for the coin's leg; 20 more for bitcoin's
weeks = [i.to_numpy() for _, i in pd.Series(range(len(g))).groupby(g.week.to_numpy())]
N1, N2 = R.LOOKS[1][0], R.LOOKS[2][0]


def odds(mu, draws=6000, seed=3):
    rng, c = np.random.default_rng(seed), dict.fromkeys(["PAYS at 20", "PAYS by 45", "FADED", "UNDECIDED"], 0)
    for _ in range(draws):
        idx, wk, k = [], [], 0
        while len(idx) < N2:
            for j in weeks[rng.integers(len(weeks))]:
                idx.append(j)
                wk.append(k)
            k += 1
        idx, wk = np.array(idx[:N2]), np.array(wk[:N2])
        y, france = x[idx] - x.mean() + mu, rng.random(N2) < 0.55
        w = R.word(y[:N1], wk[:N1], coin[idx[:N1]], france[:N1], R.LOOKS[1][1])
        c["PAYS at 20"] += w == "PAYS"
        if w == "CONTINUE":
            w = R.word(y, wk, coin[idx], france, R.LOOKS[2][1])
        c["PAYS by 45" if w == "PAYS" else w] += 1
    return {k: round(100 * v / draws, 1) for k, v in c.items()}


print("seen events", len(x), "mean", round(100 * x.mean(), 2), "deviation", round(100 * x.std(ddof=1), 1))
for name, f in (("all of the seen gain", 1), ("half", 1 / 2), ("a third", 1 / 3), ("a quarter", 1 / 4), ("nothing", 0)):
    print(f"{name} ({100 * f * x.mean():+.2f}% an event):", odds(f * x.mean()))
