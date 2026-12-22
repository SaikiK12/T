"""Power of R568's two decisions: months redrawn from the development contrast, noise stretched, effect scaled."""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import run_carry_habits as h  # noqa: E402

tables = {f"{a}+{b}": h.pair(a, b, True)[0] for a, b in h.PAIRS}
rng = np.random.default_rng(568)
for name, d in (("T1", h.diff(tables, "habits20_2x", "fixed20_2x")), ("T2", h.diff(tables, "habits5_3x", "habits20_3x"))):
    m = d.groupby([d.index.year, d.index.month]).mean().to_numpy() * 1e4
    n, crit = len(m), student.ppf(0.975, len(m) - 1)
    print(f"{name}: mean {m.mean():.2f} bp a day, sd of a month's mean {m.std(ddof=1):.2f}, {n} months, needs {crit:.2f}")
    for stretch in (1.0, 1.6, 2.5):
        line = []
        for share in (0.0, 0.25, 0.5, 1.0):
            x = rng.choice(m - m.mean(), (20000, n)) * stretch + share * m.mean()
            t = x.mean(1) / (x.std(1, ddof=1) / np.sqrt(n))
            line.append(f"{share:.2f} of it: {np.mean(t >= crit):.3f} (loss side {np.mean(t <= -crit):.3f})")
        print(f"  noise x{stretch}: " + "; ".join(line))
