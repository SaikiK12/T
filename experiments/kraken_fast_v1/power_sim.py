"""Power of R569 through its own decide(): blocks of 14 days redrawn from R565's days, effect scaled, a shock by month added."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import run_kraken_fast as k  # noqa: E402

rb = k.rb
seen = {}
for p in rb.KRAKEN:
    u = k.load(*p, "2021-01-01", "2026-09-30")
    vset = [u.names.index(x) for x in p]
    seen["+".join(p)] = k.pair(u, *p, rb.first_fit_day(u, vset, rb.gaps(u, vset)))[0]
idx, days = seen["kraken+binance"].index, pd.date_range(k.FIRST, k.LAST)
rng = np.random.default_rng(569)
for name, x, y, key in (("T1", "band20_2x", "fixed20_2x", "T1"), ("T2", "fixed5_3x", "fixed20_3x", "T2")):
    d = {n: (t[x] - t[y]).to_numpy() for n, t in seen.items()}
    mu = {n: v.mean() for n, v in d.items()}
    for shock in (0.0, 1.0):
        for share in (0.0, 0.5, 1.0):
            got = []
            for _ in range(1500):
                pick = np.concatenate([np.arange(s, s + 14) for s in rng.integers(0, len(idx) - 14, 20)])[:len(days)]
                m = pd.Series(rng.normal(0, shock * 1e-4, 12))[days.month - 1].to_numpy()
                t = {n: pd.DataFrame({c: 0.0 for c in ("band20_2x", "fixed20_2x", "fixed5_3x", "fixed20_3x")}, index=days).assign(
                    **{x: d[n][pick] - mu[n] * (1 - share) + m}) for n in d}
                got.append(k.decide(t)[key])
            print(f"{name}, month shock sd {shock:.0f} bp a day, {share:.1f} of the seen gain: PASS {np.mean([g == 'PASS' for g in got]):.3f}, HARM {np.mean([g == 'HARM' for g in got]):.3f}")
