"""Chance of each word: 82 then 183 days drawn by whole weeks from the read year (its daily euros), the gain kept whole, halved, at the last quarter's level, or none. Usage: python power.py DIR_OF_THE_READ_WEEKS"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts import run_catch_push as r  # noqa: E402

p, c = r.load(sys.argv[1])
days = int(c.index[0] // 24), int(c.index[-1] // 24)
d, n = r.account(r.orders(p, c), days)
rng, w = np.random.default_rng(0), d.to_numpy().reshape(-1, 7)
print(f"read year: {d.mean():.2f} euros a day, t {r.t(d):.2f}; by quarter", [round(float(x.mean()), 2) for _, x in d.groupby((d.index - days[0]) // 79)], "; pushes a day", round(len(p) / len(d)), "orders served and taken", n)
for name, keep in (("whole", 1), ("half", .5), ("the last quarter's level", 1.82 / d.mean()), ("a quarter", .25), ("none", 0)):
    x = w[rng.integers(0, len(w), (20000, 27))].reshape(20000, -1)[:, :183] - d.mean() * (1 - keep)
    a, b = x[:, :82], x
    t = lambda z: z.mean(1) / z.std(1, ddof=1) * z.shape[1] ** .5              # noqa: E731
    one, lose, two = t(a) >= 2, t(a) <= -1, t(b) >= 1.75
    go = ~one & ~lose
    print(f"{name}: look 1 PAYS {one.mean():.2f} LOSES {lose.mean():.2f} CONTINUE {go.mean():.2f}; then PAYS {(go & two).mean():.2f} UNDECIDED {(go & ~two & (b.mean(1) > 0)).mean():.2f} LOSES {(go & (b.mean(1) <= 0)).mean():.2f}; ever PAYS {(one | go & two).mean():.2f}; first 82 days above zero {(a.mean(1) > 0).mean():.2f}")
