"""The nine things tried on the learning week-ends (1 May to 11 September 2026) before the page was written: what follows = a x move + b x move x thing, error by week-end.
python experiments/busy_weekend_v1/results/tries.py > experiments/busy_weekend_v1/results/tries.txt"""
import sys
sys.path[:0] = ["scripts", "."]
import numpy as np, pandas as pd
import run_busy_weekend as b, run_late_hours as r
p, days = b.panel("learn"); px = {c: g.set_index("t") for c, g in p.groupby("coin")}; d = b.table(p, days).reset_index(drop=True); rows = []
for f, c in zip(d.friday, d.coin):
    s = int(f.value // 10 ** 6) + 24 * b.HOUR; g = px[c]; w = g.reindex(range(s - b.BAR, s + 48 * b.HOUR, b.BAR)); k = g[(g.index >= s - 168 * b.HOUR) & (g.index < s)]
    rows.append(list(1e4 * np.diff(np.log(w.c.ffill()))) + [np.log(k.n.median() + 1), np.log(w.n[1:].sum() + 1), np.log((w.v * w.c)[1:].sum() + 1), np.log((1e4 * np.log(k.c).diff()).std())])
q = pd.DataFrame(rows, columns=list(range(12)) + ["usual", "during", "dollars", "swing"]); mid = lambda s: s - s.groupby(d.friday).transform("median")
M = np.stack([mid(q[k]).clip(-500, 500) for k in range(12)], 1); path = np.abs(M).sum(1); R, y = d.rel.clip(-500, 500).to_numpy(), d.after.clip(-800, 800).to_numpy()
def fit(cols, ix=slice(None)):
    x, z = np.stack(cols, 1)[ix], y[ix]; a = np.linalg.inv(x.T @ x); c = a @ x.T @ z; u = pd.DataFrame(x * (z - x @ c)[:, None]).groupby(d.friday.to_numpy()[ix]).sum().to_numpy(); return c, np.sqrt(np.diag(a @ u.T @ u @ a))
def say(name, thing, ix=slice(None)):
    c, e = fit([R, R * np.asarray(thing, float)], ix); print(f"{name:62s} move {c[0]:+.2f} ({e[0]:.2f})   move x thing {c[1]:+.3f} ({e[1]:.3f})")
print("age: what follows on the sum of memory^age x four-hour moves, share of the variance"); [print(f"  memory {m}: {fit([M @ m ** np.arange(11., -1, -1)])[0][0]:+.2f}, {np.corrcoef(M @ m ** np.arange(11., -1, -1), y)[0, 1] ** 2:.4f}") for m in (1., .95, .9, .8, .5)]
say("one jump: largest bar over the path, less 0.27", np.abs(M).max(1) / path - .27); st = np.abs(M.sum(1)) / path; say("straightness: |sum| over the path, less its mean", st - st.mean())
say("usual swing, log", mid(q.swing)); say("usual trades, log", mid(q.usual)); say("week-end trades, log", mid(q.during)); say("dollars, log", mid(q.dollars)); say("week-end trades over usual trades, log", d.busy)
c, e = fit([R, R * mid(q.usual), R * mid(q.during)]); print("  both parts apart: usual %+.3f (%.3f), week-end %+.3f (%.3f); exponent of the ratio %.2f" % (c[1], e[1], c[2], e[2], (lambda v: -v[1] / v[0])(fit([R, R * d.busy])[0])))
d["during"] = q.during; o = d.sort_values(["coin", "friday"]).groupby("coin").during.transform(lambda s: s.shift().expanding(2).mean()); ok = o.notna().to_numpy(); s = mid((q.during - o)); say("against the contract's own past week-ends, log", s.fillna(0), ok)
f = sorted(d.friday.unique()); [say(f"ratio, {n} eight week-ends", d.busy, d.friday.isin(i).to_numpy()) for n, i in (("first", f[:8]), ("last", f[8:]))]
