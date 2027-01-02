"""Power of R1435's word: the 91 spent days of the rehearsal drawn by whole weeks, their edge kept, halved or removed, their lots
all kept or halved, through R1434's own word(). usage: python -W ignore experiments/assignee_fwd/results/power.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee_fwd as f  # noqa: E402

a = f.a; rows, trades = f.store([(f.SPENT[0], 1787814000, 1790812800), (f.SPENT[1], 1790812800, 1798416000)])
q = f.sell(f.follow(f.lots(rows, trades), "2026-09-28", "2026-12-27")[0], trades); x = a.cap_open(q.assign(after=q.after5, end=q.end5)); x["m"] = a.money(x); net = x.m.sum() / x.part.sum(); D = pd.date_range("2026-09-28", "2026-12-27")
W = [[(x.m[x.day == d.strftime("%Y-%m-%d")].to_numpy(), x.part[x.day == d.strftime("%Y-%m-%d")].to_numpy()) for d in D[i:i + 7]] for i in range(0, 91, 7)]; g = np.random.default_rng(1)
print(f"rehearsal: {len(x)} lots, {x.m.sum() / 91:+.2f} dollars a day, {net * 1e4:+.1f} bp a dollar")
for share in (1.0, 0.5, 0.0):
    for keep in (1.0, 0.5):
        o, words = [], []
        for _ in range(3000):
            d, m = [], []
            for w in g.choice(13, 14):
                for v, p in W[w]: u = g.random(len(v)) < keep; v = v[u] - p[u] * net * (1 - share); d.append(v.sum()); m.extend(v)
            d = np.array(d[:92]); m = np.sort(m); t = d.mean() / d.std(ddof=1) * 92 ** .5 if d.std() else 0.0; o.append((d.mean(), t)); words.append(a.word(len(m), d.mean(), t, min(m.sum() - m[-5:].sum(), d.sum() - d.max()), d.min()))
        o = np.array(o); print(f"edge x {share}, lots x {keep}: {o[:, 0].mean():+.2f} dollars a day (error {o[:, 0].std():.2f}), t {np.median(o[:, 1]):+.2f};", {k: round(v / 3000, 2) for k, v in pd.Series(words).value_counts().items()})
