"""Stacking clues to size a waiting order, 29 December 2026, descriptive, on R1422's 42 plain week-ends already read (owner: "des preuves de bon truc que tu vas empiler pour affiner tes positions").
Every clue is known when the order is placed (bars before the fill's). Weights are learned on past week-ends only; the first 14 week-ends only teach.
    quant:     forecast = mean + ridge sum of the standardised clues (penalty = number of past fills / 4, chosen before the run)
    chartist:  confluence = number of clues that point the good way (sign learned on the past) less those that point the bad way; forecast = past mean gain by a straight line on that count
    stake = forecast / past mean forecast, between 0 and 2, so that the average stake stays 1.
Our formula for what stacking adds: with mean gain a fill mu, spread sigma, and correlation R between forecast and result, stakes in proportion to the forecast multiply the gain by 1 + (R sigma / mu)^2; K unrelated clues of correlation r give R = r sqrt(K).
Written before the run: I expect R under 0.1 and no gain that can be told from zero (chance of a gain at t 2 or more: 10%)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import run_busy_weekend as busy    # noqa: E402
import run_resting_fwd as fwd      # noqa: E402
import run_resting_weekend as rest  # noqa: E402

TEACH, H = 14, 3600_000
x = pd.concat([pd.read_parquet(ROOT / f"data/xyz_4h/{n}.parquet") for n in ("winter", "seen", "autumn")]).drop_duplicates(["coin", "t"])
w = rest.panel(x, busy.weekends("2025-12-05", "2026-11-06"))
q = rest.fills(w).sort_values(["friday", "bar", "coin", "side"], ignore_index=True)
usd = x.assign(d=x.v * x.c).pivot_table(index="t", columns="coin", values="d", aggfunc="sum").fillna(0)
cnt = x.pivot_table(index="t", columns="coin", values="n", aggfunc="sum").fillna(0)
px = x.pivot_table(index="t", columns="coin", values="c").ffill()
rows, step = [], {}
for r in q.itertuples():
    names, c, h, lo, m = w[r.friday]
    i, k, s = names.index(r.coin), r.bar, r.side
    t0 = int(r.friday.value // 10 ** 6) + 24 * H
    if r.friday not in step:
        step[r.friday] = fwd.steps(x, r.friday + pd.Timedelta(days=1), names)
    at = t0 + (k - 2) * rest.BAR                                                 # the bar that closed just before the order
    lately = usd[r.coin].loc[t0 - 28 * 6 * rest.BAR:t0 - 1]
    day = 1e4 * np.log(px.loc[t0 - rest.BAR, names] / px.loc[t0 - 7 * rest.BAR, names])
    before = q[(q.friday == r.friday) & (q.bar < k) & (q.side == s)]
    rows.append(dict(already=-s * (c[i, k - 1] - m[k - 1]), nervous=step[r.friday][i], hour=k, dollars=np.log1p(lately.mean()), quiet=np.log1p(usd[r.coin].get(at, 0)) - np.log1p(lately.mean()),
                     market=-s * m[k - 1], friday_move=-s * (day[r.coin] - day.median()), crowd=len(before), buy=s, small_trades=-np.log1p(usd[r.coin].get(at, 0) / max(cnt[r.coin].get(at, 0), 1))))
F = pd.DataFrame(rows).fillna(0.)
y, weeks = (q.bare - rest.COST).to_numpy(), sorted(w)
f1, f2 = np.full(len(q), np.nan), np.full(len(q), np.nan)
s1, s2 = f1.copy(), f2.copy()
for n in range(TEACH, len(weeks)):
    a, b = (q.friday < weeks[n]).to_numpy(), (q.friday == weeks[n]).to_numpy()
    if not b.any():
        continue
    A = F[a].clip(F[a].quantile(.02), F[a].quantile(.98), axis=1)
    mu, sd = A.mean(), A.std().replace(0, 1)
    Z, B = ((A - mu) / sd).to_numpy(), ((F[b].clip(A.min(), A.max(), axis=1) - mu) / sd).to_numpy()
    e = np.clip(y[a], *np.quantile(y[a], [.02, .98]))
    g = np.linalg.solve(Z.T @ Z + len(Z) / 4 * np.eye(Z.shape[1]), Z.T @ (e - e.mean()))
    f1[b], p1 = e.mean() + B @ g, e.mean() + Z @ g
    sign = np.sign(Z.T @ (e - e.mean()))
    v = np.sign(Z) @ sign
    l = np.polyfit(v, e, 1)
    f2[b], p2 = np.polyval(l, np.sign(B) @ sign), np.polyval(l, v)
    s1[b], s2[b] = (np.clip(f / f_.clip(0).mean(), 0, 2) for f, f_ in ((f1[b], p1), (f2[b], p2)))
ok = ~np.isnan(f1)
late = weeks[TEACH:]
print(f"{len(q)} fills on {len(weeks)} week-ends; asked on the last {len(late)}: {ok.sum()} fills, {y[ok].mean():+.0f} bp each after costs, spread {y[ok].std():.0f}; to double the gain the forecast needs a correlation of {y[ok].mean() / y[ok].std():.2f}")
print("clue by clue, correlation with the gain (first 14 week-ends / the others):")
for c in F:
    u, v = (np.corrcoef(F[c][z].rank(), pd.Series(y)[z].rank())[0, 1] for z in (~ok, ok))
    print(f"   {c:13s} {u:+.2f} / {v:+.2f}{'' if u * v > 0 else '   changes sign'}")
keep = q[ok].groupby("friday").head(rest.MOST).index
flat = (rest.SHARE * pd.Series(y)[keep]).groupby(q.friday[keep]).sum().reindex(late, fill_value=0.)
print(f"equal stakes: {flat.mean():+.1f} bp of capital a week-end, {flat.mean() * 2000 / 1e4 * 45 / 365:+.2f} a day on 2,000, worst {flat.min():+.0f}")
rng = np.random.default_rng(29)
for name, f, s in (("quant, weighted sum", f1, s1), ("chartist, confluence count", f2, s2)):
    R = np.corrcoef(f[ok], y[ok])[0, 1]
    a = (rest.SHARE * pd.Series(y * s)[keep]).groupby(q.friday[keep]).sum().reindex(late, fill_value=0.)
    d, mean = a - flat, s[keep].mean()
    draws = []
    for _ in range(2000):
        z = np.concatenate([np.flatnonzero((q.friday == late[j]).to_numpy()) for j in rng.integers(0, len(late), len(late))])
        draws.append(np.corrcoef(f[z], y[z])[0, 1])
    print(f"{name}: correlation {R:+.2f} (error {np.std(draws):.2f}); average stake {mean:.2f}; {a.mean():+.1f} bp a week-end, {a.mean() * 2000 / 1e4 * 45 / 365:+.2f} a day; more than equal stakes by {d.mean():+.1f} (error {d.std(ddof=1) / len(d) ** .5:.1f}), at the same average stake {a.mean() / mean - flat.mean():+.1f}; worst {a.min():+.0f}")
    print(f"   the formula says x{1 + (R * y[ok].std() / y[ok].mean()) ** 2:.2f}; stakes under one half {np.mean(s[keep] < .5):.0%}, above one and a half {np.mean(s[keep] > 1.5):.0%}")
