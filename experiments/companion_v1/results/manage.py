"""Whole ways of running the same 2,000 euros, red months included (owner, 30-31 December 2026: « cueillir des mois négatifs… plus de PNL que
par rapport à une autre stratégie »). A description on returns already read (R580, R1442, R1443), before costs: no word, no test.

A desk = four published strategies drawn at random among those that paid over the 60 months known; then 60 months lived. All money:
one strategy at full size swings by 10% of 2,000 euros a year (58 euros a month), its size set on the known months only.
  one        the best of the four over the known months, kept five years
  mix        a quarter of the money on each, never touched                         (swings less: same money as "one")
  mix, same  the same mix at the size that swings as much as "one" did in the known months
  switch 3   each month all the money on the best of the last 3 months; switch 12: of the last 12
  sleep      the "mix, same" where each quarter stops while its last 12 months are red
  red stop   the "mix, same" out of the market the month after a red month
  mix x0.83, x0.77   the mix cut to about the swing of "sleep" and of the red stop: the honest rivals of a stop (added after the first run)
Written before the run: the mix ends ahead of "one" after five years in about 65% of desks; switch 12 beats "one" and loses to the
mix, same; switch 3 is no better than "one"; the red stop earns about a third less than the mix it stops; "sleep" is close to the mix.
Then the same ways on our own four books (carry, week-end, slow trend, sale of options; 2021-2026, in sample; 35 bp each time a book is
bought or left), each sized on its own past.
A month out of the market counts as not red, so the red stop's 22% hide fewer green months too (39% against 61%: critic, 30 December 2026).
usage: python -W ignore experiments/companion_v1/results/manage.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_companion as C  # noqa: E402
import run_world_rules as W  # noqa: E402

KNOWN, LIVED, DESKS, UNIT, LOSS = 60, 60, 60, 2000 * .10 / 12 ** .5, 200.0


def ways(x):
    """x: 120 months x 4 strategies, each divided by its swing over the known months. Euros a month over the lived ones."""
    k, f = x[:KNOWN], x[KNOWN:]; mix = x.mean(1); size = 1 / mix[:KNOWN].std(ddof=1); s = np.vstack([np.zeros(4), x.cumsum(0)])
    past = lambda n: s[KNOWN:KNOWN + LIVED] - s[KNOWN - n:KNOWN - n + LIVED]                       # sum of the n months before each lived one
    pick = lambda n: f[np.arange(LIVED), past(n).argmax(1)]
    return {"one": UNIT * f[:, k.mean(0).argmax()], "mix": UNIT * mix[KNOWN:], "mix, same": UNIT * size * mix[KNOWN:], "switch 3": UNIT * pick(3), "switch 12": UNIT * pick(12),
            "mix x0.83": .83 * UNIT * size * mix[KNOWN:], "mix x0.77": .77 * UNIT * size * mix[KNOWN:], "sleep": UNIT * size * (f * (past(12) > 0)).mean(1), "red stop": UNIT * size * mix[KNOWN:] * (mix[KNOWN - 1:-1] > 0)}


def measure(m, one):
    c = np.cumsum(m); s3 = np.convolve(m, np.ones(3), "valid"); d = np.cumsum(m - one)
    return [m.mean(), m.std(ddof=1), (m < 0).mean(), s3[:10].min() <= -LOSS, s3.min() <= -LOSS, s3.min(), c[11] > 0, c[23] > 0, c[59] > 0, d[11] > 0, d[23] > 0, d[59] > 0]


COLS = ["euros a month", "swing", "red months", "-200 in 3 months, 1st year", "-200, 5 years", "worst 3 months", "up 1y", "up 2y", "up 5y", "ahead of one 1y", "2y", "5y"]


def own():
    """Our four books by month, each at 2% of the capital of swing a month from its own past (12 months at least)."""
    import contextlib
    import io
    here = R / "experiments/four_books_v1/results"; space = {"__name__": "past", "__file__": str(here / "long_past.py")}
    with contextlib.redirect_stdout(io.StringIO()): exec((here / "long_past.py").read_text().split('print("weeks without a value:"')[0], space)
    b = space["b"].fillna(0.0); m = b.groupby(b.index.to_period("M")).sum(); raw = (m / m.expanding(12).std().shift(1) * .02).dropna(); z = 2000 * raw
    s12, s3, cost = z.rolling(12).sum().shift(1), z.rolling(3).sum().shift(1), 2000 * .0035; keep = s12.dropna().index; n = len(keep)
    def book(on): on = on.loc[keep].astype(float); return (z.loc[keep] * on).sum(1) - cost * on.diff().abs().fillna(0).sum(1)
    best = lambda s: pd.DataFrame(np.eye(4)[s.loc[keep].to_numpy().argmax(1)], keep, z.columns)
    mix = z.loc[keep].mean(1); was = z.mean(1).shift(1).loc[keep]; go = (was > 0).astype(float)
    out = {c: z.loc[keep, c] for c in z.columns} | {"mix": mix, "switch 3": book(best(s3)), "switch 12": book(best(s12)), "sleep": book(s12 > 0) / 4, "red stop": mix * go - cost * go.diff().abs().fillna(0)}
    return n, keep, pd.DataFrame({k: [v.mean(), v.std(ddof=1), v.mean() / v.std(ddof=1), (v < 0).mean(), v.min(), v.rolling(3).sum().min(), v.max()] for k, v in out.items()}, ["euros a month", "swing", "gain over swing", "red months", "worst month", "worst 3 months", "best month"]).T


def cell(x, rng, most=1.0):
    """x: 120 months x strategies. `most`: the largest past link allowed inside a desk."""
    k = x[:KNOWN]; sd = k.std(0, ddof=1); ok = np.isfinite(sd) & (sd > 0) & (k.mean(0) / np.where(sd > 0, sd, 1) * 12 ** .5 > C.LEAST); x = x[:, ok] / sd[ok]
    if x.shape[1] < 10: return None
    c = np.corrcoef(x[:KNOWN].T); out = []
    for _ in range(DESKS):
        j = rng.choice(x.shape[1], 4, replace=False)
        if most < 1 and np.max(c[np.ix_(j, j)] - np.eye(4)) > most: continue
        w = ways(x[:, j]); out.append([measure(m, w["one"]) for m in w.values()])
    return np.mean(out, 0) if len(out) >= 10 else None


if __name__ == "__main__":
    t = W.load(R / "data/jkp_202612"); t.pop(W.HOME); t |= C.america(); names = list(ways(np.random.default_rng(0).normal(size=(120, 4))))
    for title, most in (("any four", 1.0), ("four that did not move together (past links of 0.3 at most)", .3)):
        got, rng = {}, np.random.default_rng(1)
        for place, x in t.items():
            for y in range(1965, 2017):
                w = x[(x.index >= y * 12) & (x.index < y * 12 + KNOWN + LIVED)]
                if len(w) == KNOWN + LIVED:
                    r = cell(w.dropna(axis=1).to_numpy(float), rng, most)
                    if r is not None: got[place, y] = r
        a = np.mean(list(got.values()), 0)
        print(f"== {title}: {len(got)} cells of {DESKS} draws, {len({p for p, _ in got})} places, starts {min(y for _, y in got)} to {max(y for _, y in got)}")
        print(pd.DataFrame(a, names, COLS).round({c: 1 for c in ("euros a month", "swing", "worst 3 months")} | {c: 2 for c in COLS if c not in ("euros a month", "swing", "worst 3 months")}).to_string())
        g = {n: pd.Series({k: v[i, 0] / v[i, 1] for k, v in got.items()}).groupby(level=1).mean() for i, n in enumerate(names)}
        for a1, b1 in (("mix, same", "one"), ("sleep", "mix, same"), ("red stop", "mix, same"), ("switch 12", "mix, same"), ("switch 3", "mix, same")):
            d = g[a1] - g[b1]; d = d.groupby((d.index - 1965) // 10).mean(); print(f"gain over swing a month, {a1} less {b1}: {d.mean():+.3f} (t {d.mean() / (d.std(ddof=1) / len(d) ** .5):+.1f} on {len(d)} blocks of ten starts (their lived years barely overlap), {(d > 0).sum()} above zero)")
        late = np.mean([v for (p, y), v in got.items() if y >= 2005], 0); print("lived from 2010 on: euros a month", dict(zip(names, late[:, 0].round(1))), "| ahead of one, 5y", dict(zip(names, late[:, 11].round(2))))
        out = np.mean([v for (p, y), v in got.items() if p != "America"], 0); print("outside America: euros a month", dict(zip(names, out[:, 0].round(1))), "| ahead of one, 5y", dict(zip(names, out[:, 11].round(2))))
    n, k, a = own(); print(f"== our four books, {n} months, {k[0]} to {k[-1]}, in sample"); print(a.round(2).to_string())
