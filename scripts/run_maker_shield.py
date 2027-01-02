"""What does the average resting order keep on Kraken's contracts, before and after a rule that delays the takers by 20 milliseconds?
Kraken calls it Maker Protection and switched it on by waves (24 September, 8 and 29 October, 3 and 17 December 2026;
https://docs.kraken.com/exchange/guides/futures/maker-protection), so contracts not yet covered are the comparison.

For every public trade: s = +1 when the resting order bought. half = s x (mark / price - 1), what the order seems to earn;
keep = s x (mark one, or five, full minutes later / price - 1), what is left once the news has come. In bp, before the maker's fee of 2.
Weights: min(dollars, SMALL), what a small account could have had of it.

usage: python scripts/run_maker_shield.py fetch [seconds] | pilot"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402
from lab import sealed  # noqa: E402

DATA, WAVES = R / "data/kraken_makers", R / "experiments/maker_shield_v1/waves.csv"
SMALL, FEE = 500.0, 2.0
PILOT = [f"2026-09-{d:02d}" for d in range(10, 31) if d != 24]               # the switch day is left out


def waves():
    """Contracts and their switch day, shares, metals, currencies and reserved contracts left out."""
    w = pd.read_csv(WAVES); keep = set(sealed.open_only("kraken", w.coin)); assert "PF_CROUSD" not in keep, "the lock does not know these names"
    return w[[c in keep and c not in a.OUT for c in w.coin]].reset_index(drop=True)


def marks(c, day):
    """Open of each minute's mark from this day to six minutes after it."""
    t = int(pd.Timestamp(day, tz="UTC").timestamp()); o = {}
    for x in range(t, t + 86400 + 600, 43200):
        for k in a.ask_json(f"{a.API}/charts/v1/mark/{c}/1m?from={x}&to={min(x + 43200, t + 86400 + 600)}")["candles"]: o[int(k["time"]) // 60000] = float(k["open"])
    return pd.Series(o, dtype=float)


def fills(d, m):
    """The book trades of one contract and one day with half, keep1 and keep5."""
    d = d[~d.maker.isin(["Assignment", "Unwind"])].copy(); s = d.side.map({"Buy": 1.0, "Sell": -1.0}); k = d.t // 60000
    d["half"] = 1e4 * s * (d.mark / d.price - 1)
    for n in (1, 5): d[f"keep{n}"] = 1e4 * s * ((k + n + 1).map(m) / d.price - 1)
    return d[["t", "side", "maker", "taker", "usd", "price", "mark", "half", "keep1", "keep5"]]


def fetch(limit, days, coins):
    DATA.mkdir(parents=True, exist_ok=True); t0 = time.time(); jobs = [(c, d) for d in days for c in coins]
    def one(j):
        c, d = j; f = DATA / f"{c}_{d}.parquet"
        if f.exists() or time.time() - t0 > limit: return
        t = int(pd.Timestamp(d, tz="UTC").timestamp()); fills(a.trades(c, t * 1000, (t + 86400) * 1000), marks(c, d)).to_parquet(f, index=False)
    with ThreadPoolExecutor(16) as p: list(p.map(one, jobs))
    print(f"{sum((DATA / f'{c}_{d}.parquet').exists() for c, d in jobs)} of {len(jobs)} contract-days", flush=True)


def load(days, coins):
    o = [pd.read_parquet(f).assign(coin=c, day=d) for c in coins for d in days if (f := DATA / f"{c}_{d}.parquet").exists()]
    return pd.concat([x for x in o if len(x)], ignore_index=True)


def cells(d):
    """One line a contract and day: capped dollars and the capped-dollar means of half, keep1 and keep5."""
    d = d.dropna(subset=["half", "keep1", "keep5"]).copy(); d["w"] = d.usd.clip(upper=SMALL); g = d.groupby(["coin", "day"]); o = pd.DataFrame(dict(w=g.w.sum(), usd=g.usd.sum(), n=g.size()))
    for k in ("half", "keep1", "keep5"): o[k] = (d[k] * d.w).groupby([d.coin, d.day]).sum() / o.w
    return o.reset_index()


def mean(x, k): return float(np.average(x[k], weights=x.w)) if len(x) else np.nan


def switch(c, k, covered, since):
    """After less before, covered contracts less the others: from each contract's own change, error between contracts."""
    after = c.day >= since; g = c.assign(v=c[k] * c.w)
    b, e = (x.groupby("coin")[["v", "w"]].sum() for x in (g[~after], g[after])); z = pd.DataFrame(dict(d=e.v / e.w - b.v / b.w, w=1 / (1 / b.w + 1 / e.w))).dropna(); t = z.index.isin(covered); o = []
    for x in (z[t], z[~t]): m = np.average(x.d, weights=x.w); o += [m, (x.w ** 2 * (x.d - m) ** 2).sum() ** .5 / x.w.sum()]
    return o[0] - o[2], (o[1] ** 2 + o[3] ** 2) ** .5, int(t.sum()), int((~t).sum())


def pilot():
    w = waves(); first = set(w.coin[w["from"] == "2026-09-24"]); d = load(PILOT, list(w.coin)); c = cells(d); o = [f"{len(d):,} trades, {d.usd.sum():,.0f} dollars, {c.coin.nunique()} contracts, {c.day.nunique()} days"]
    for name, x in (("first wave", c[c.coin.isin(first)]), ("the others", c[~c.coin.isin(first)])):
        for when, y in (("before", x[x.day < "2026-09-24"]), ("after", x[x.day > "2026-09-24"])): o.append(f"{name}, {when}: {y.usd.sum() / y.day.nunique():,.0f} dollars a day; half {mean(y, 'half'):+.2f}, kept after a minute {mean(y, 'keep1'):+.2f}, after five {mean(y, 'keep5'):+.2f}")
    for k in ("half", "keep1", "keep5"): m, e, a1, b1 = switch(c, k, first, "2026-09-24"); o.append(f"change of {k} due to the switch: {m:+.2f} bp, error {e:.2f} ({a1} contracts against {b1})")
    return "\n".join(o)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch": fetch(float(sys.argv[2]) if len(sys.argv) > 2 else 3000, PILOT, list(waves().coin))
    elif what == "pilot": print(pilot())
    else: sys.exit(__doc__)
