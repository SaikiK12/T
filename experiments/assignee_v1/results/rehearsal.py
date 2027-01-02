"""R1434's program, unchanged, on the first weeks of the present queue (27 August 07:00 to 30 September 2026), then the power of
the autumn's read drawn from it. usage: python -W ignore experiments/assignee_v1/results/rehearsal.py fetch|read|power"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402

LOTS = 203                                       # lots of the autumn that pass the presence rule (design.txt)
a.A, a.B, a.DATA = 1787814000, 1790812800, R / "data/kraken_assign_sept"


def power():
    _, q = a.table(True); x = a.cap_open(q[q.before <= a.GAP].assign(after=lambda k: k.after5, end=lambda k: k.end5))
    D = pd.date_range("2026-08-27", "2026-09-30").strftime("%Y-%m-%d"); g = np.random.default_rng(1); keep = LOTS / (len(x) * 88 / len(D)); net = float(a.money(x).sum() / x.part.sum() * 1e4)
    by = {d: (a.money(x[x.day == d]).to_numpy(), x.part[x.day == d].to_numpy()) for d in D}
    for name, share in (("September's edge", 1.0), ("half of it", 0.5), ("no edge", 0.0)):
        W, T = [], []
        for _ in range(4000):
            d, m = [], []
            for k in g.choice(len(D), 88):
                v, p = by[D[k]]; u = g.random(len(v)) < keep; v = v[u] - p[u] * net * (1 - share) / 1e4; d.append(v.sum()); m.extend(v)
            d = np.array(d); m = np.sort(m); t = d.mean() / (d.std(ddof=1) / 88 ** .5); T.append((d.mean(), t)); W.append(a.word(len(m), d.mean(), t, min(m.sum() - m[-5:].sum(), d.sum() - d.max()), d.min()))
        T = np.array(T); print(f"{name}, net {net * share:.1f} bp a dollar: mean {T[:, 0].mean():+.2f} $ a day, error {T[:, 0].std():.2f}, t {T[:, 1].mean():+.2f};", {k: round(v / 4000, 2) for k, v in pd.Series(W).value_counts().items()})


if __name__ == "__main__":
    if sys.argv[1] == "fetch": a.fetch(3000)
    if sys.argv[1] == "read": n, q = a.table(True); print(a.report(n, q, a.table(True, unwinds=False)[1]))
    if sys.argv[1] == "power": power()
