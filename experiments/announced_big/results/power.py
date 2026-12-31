"""Chances of each word on 1 October to 27 December, from the days of April to September 2026 of the past replay, weeks drawn whole, swings and gain scaled to the number of orders counted. usage: python experiments/announced_big/results/power.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_announced_big as big  # noqa: E402

ann = big.ann; big.use("2025-10-01", "2026-12-27"); p, cost = big.orders(); d = pd.to_datetime(p.start, unit="ms").dt.strftime("%Y-%m-%d"); n = (d >= big.FIRST).sum() / 88 / (((d >= "2026-04-01") & (d <= "2026-09-30")).sum() / 183)
big.use("2026-04-01", "2026-09-30"); q, cost = big.orders(); x = pd.read_parquet(big.DATA / "binance_minutes.parquet"); px = {s: {int(t): (v, 1.) for t, v in zip(g.t, g.o)} for s, g in x.groupby("sym")}
r, _ = ann.play(q, lambda z: px[z.sym], cost); g = ann.daily_gain(r); c = g.to_numpy() - g.mean(); rng = np.random.default_rng(1446)
print(f"April to September 2026: {g.mean():+.2f} $ a day, swing {g.std():.1f} a day; orders a day in the read x{n:.2f}")
for keep in (1., .75, .5, .25, 0.):
    W = []
    for _ in range(4000):
        i = np.concatenate([np.arange(k, k + 7) % len(c) for k in rng.integers(0, len(c), 13)])[:88]; W.append(ann.word(pd.Series(c[i] * n ** .5 + keep * g.mean() * n)))
    print(f"  {keep:.0%} kept ({keep * g.mean() * n:+.2f} $ a day): " + ", ".join(f"{k} {W.count(k) / 4000:.0%}" for k in ("PAYS", "UNDECIDED", "GONE", "LOSES")))
