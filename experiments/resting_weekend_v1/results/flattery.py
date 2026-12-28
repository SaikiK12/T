"""How much a candle flatters a waiting order, 29 December 2026 (after R1427's read and the July pilot; descriptive).
flattery (bp a fill) = share of the candle's fills that real trades did not meet x (their gain - the gain of those that were met).
"Not met" means: in the bar in which the candle passes the order, real trades crossing towards it did not add up to the dollars named; ten of the 36 shares were met later in the week-end.
Coins: flattery_coins.csv, made by `flattery.py join` from the minutes (coins_kraken.py's 107 fills at 500 bp, way out on candles for both groups, before fees)
and from the real fills written by coins_kraken_trades.py: `met` when the same coin, side and minute is there. So only the entry's flattery is measured. Shares: data/kraken_weekend/after_ghosts.csv, private
(experiments/resting_kraken_v1/results/after_ghosts.py). R1425's past: experiments/resting_fwd/PREREG.md, 49 closures, 265 fills, +195.6 bp a closure at 30% a line, 4.82 euros a day."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if sys.argv[1:] == ["join"]:
    import coins_kraken as ck
    raw = HERE.parents[2] / "data/kraken_coins_jul"
    e, f = ck.events(pd.read_parquet(raw / "minutes.parquet").sort_values(["coin", "t"]), 500), pd.read_csv(raw / "real_fills.csv")
    real = set(zip(f.coin, f.side, f.t))
    e["met"] = [int((c, s, t // 1000) in real) for c, s, t in zip(e.coin, e.side, e.t)]
    e[["coin", "side", "t", "usd", "exit", "met"]].round(1).to_csv(HERE / "flattery_coins.csv", index=False)


def again(x, by, n=4000):
    """The error of the difference with coins (or week-ends) drawn again, each with all its fills."""
    r, g, out = np.random.default_rng(178), [z for _, z in x.groupby(by)], []
    for _ in range(n):
        z = pd.concat([g[i] for i in r.integers(0, len(g), len(g))])
        out.append(z.exit[z.met == 0].mean() - z.exit[z.met == 1].mean())
    return np.nanstd(out)


G, EUR = 195.6 * 49 / 265 / .30, 4.82
e = pd.read_csv(HERE / "flattery_coins.csv")
s = pd.read_csv(HERE.parents[2] / "data/kraken_weekend/after_ghosts.csv").dropna(subset=["bare"])
s = s.assign(met=(s.mine >= 1000).astype(int), exit=s.bare)
print(f"R1425's past: {G:.0f} bp a fill")
for n, x in (("coins, one-minute candles, 35 dollars past", e), ("  only minutes of 3,000 dollars or more", e[e.usd >= 3000]), ("shares at week-ends, four-hour candles, 1,000 dollars past", s)):
    a, b = x[x.met == 1].exit, x[x.met == 0].exit
    q, dif = len(b) / len(x), b.mean() - a.mean()
    print(f"{n}: {len(x)} fills, {len(b)} not met ({q:.0%}); {x.exit.mean():+.0f} bp = met {a.mean():+.0f}, not met {b.mean():+.0f}; difference {dif:+.0f}, error {again(x, 'coin'):.0f} by coin; flattery {q * dif:+.0f}")
    print(f"    the same on R1425's past: {G - q * dif:+.0f} bp a fill on {1 - q:.0%} of the fills, {EUR * (G - q * dif) / G * (1 - q):.2f} euros a day instead of {EUR}")
