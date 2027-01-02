"""After look 1 (82 days, +2.56 a day, t 0.96): the chance of look 2's words, true gain between nothing and the read year's, weighed by look 1. Usage: python then.py DIR_OF_THE_READ_WEEKS DIR_OF_LOOK_1"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts import run_catch_push as r  # noqa: E402


def daily(src):
    p, c = r.load(src)
    return r.account(r.orders(p, c), (int(c.index[0] // 24), int(c.index[-1] // 24)))[0]


old, new = daily(sys.argv[1]), daily(sys.argv[2])
rng, w, se = np.random.default_rng(0), (old - old.mean()).to_numpy().reshape(-1, 7), new.std() / len(new) ** .5
gains, prior = np.array([0., 1., 2., 3., 4.]), np.array([.25, .3, .25, .1, .1])
post = prior * np.exp(-.5 * ((new.mean() - gains) / se) ** 2)
post /= post.sum()
pays = above = 0.
for g, q in zip(gains, post):
    x = np.concatenate([np.tile(new.to_numpy(), (20000, 1)), w[rng.integers(0, len(w), (20000, 15))].reshape(20000, -1)[:, :101] + g], 1)
    a, b = (x.mean(1) / x.std(1, ddof=1) * 183 ** .5 >= 1.75).mean(), (x.mean(1) > 0).mean()
    pays, above = pays + q * a, above + q * b
    print(f"true gain {g:.0f} euros a day (weight {q:.2f}): PAYS {a:.2f}, above zero {b:.2f}")
print(f"together: PAYS {pays:.2f}, above zero {above:.2f}")
