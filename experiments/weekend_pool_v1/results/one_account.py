"""Description only, week-ends already read (1 May to 6 November 2026): the four Sunday books on one account of 2,000 euros, copper (R1417) added to R1411's three.
Amounts written before the run, times the capital: shares 2.9 in all and 0.15 a contract (R1415's), twins 1, funds 1, copper 0.5. python experiments/weekend_pool_v1/results/one_account.py"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_copper_weekend as c  # noqa: E402
import run_weekend_pool as p  # noqa: E402
import run_weekend_size as z  # noqa: E402

import run_xyzwinter as x4  # noqa: E402

s = p.seen()
late = x4.DATA / "autumn.parquet"
if not late.exists():                                                       # October and November to Monday 9 November 04:00 UTC: weeks R462 has read
    at = lambda d: int(pd.Timestamp(d).value // 10 ** 6)  # noqa: E731
    rows = []
    for coin in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
        rows += x4.candles(coin, at("2026-09-15"), at("2026-11-09 04:00") - 1)
        time.sleep(.3)
    pd.DataFrame(rows, columns="coin t o h l c v n".split()).to_parquet(late, index=False)
moved = pd.concat([x4.moves(pd.read_parquet(x4.DATA / "seen.parquet"), x4.days("2026-05-01", "2026-09-18")), x4.moves(pd.read_parquet(late), x4.days("2026-09-25", "2026-11-06"))])
bets = z.trades(moved.rename(columns={"after": "last", "after_next": "after"}))  # filled at the next trade after the hour
stock = z.weekends(bets).acc_equal
held = bets.groupby("friday").side.agg(lambda q: min(z.WHOLE, 2 * z.ONE * min((q > 0).sum(), (q < 0).sum())))  # the shares' legs, times the capital
stock.index = pd.to_datetime(stock.index)
k = c.trades(c.candles(c.utc(pd.Timestamp(c.SEEN[0]), 0), c.utc(pd.Timestamp("2026-11-09"), 4)), *c.SEEN)
metal = pd.Series((k.back - c.COST).where(k.traded).to_numpy(), pd.to_datetime(k.friday))
days = pd.date_range("2026-05-01", "2026-11-06", freq="W-FRI")
w = .2 * pd.DataFrame({"shares": stock, "twins": s["twins"] - p.COST["twins"], "funds": s["funds"] - p.COST["funds"], "copper": .5 * metal}).reindex(days)
traded = w.notna().sum()
w["funds"] = w["funds"].where(days >= "2026-06-12")
x = w.fillna(0.)
x.loc[days < "2026-06-12", "funds"] = np.nan                                 # MEXC's records start there: unknown, not zero
print("euros a week-end on 2,000, after costs; Fridays", len(x), "traded", traded.to_dict())
for b in x:
    v = x[b].dropna()
    print(f"  {b:7s} {v.mean():+5.2f} ({v.mean() / 7:+.2f} a day), deviation {v.std():.2f}, worst {v.min():+.1f}, best {v.max():+.1f}, above zero {np.mean(v > 0):.0%}, skew {v.skew():+.1f}")
print("links:\n" + x.corr().round(2).to_string())
both = x.dropna()
f = both.sum(axis=1)
print(f"the four together, {len(f)} Fridays from 12 June: {f.mean():+.2f} a week-end, {f.mean() / 7:+.2f} a day (deviation {f.std():.1f}), worst {f.min():+.1f}, best {f.max():+.1f}, above zero {np.mean(f > 0):.0%}, skew {f.skew():+.1f}; without the best Friday {f.drop(f.idxmax()).mean() / 7:+.2f}")
m = f.groupby(f.index.to_period("M")).sum()
print("since September %+.2f a day; without the shares %+.2f; by month:" % (f["2026-09-01":].mean() / 7, both.drop(columns="shares").sum(axis=1).mean() / 7), {str(a): round(b) for a, b in m.items()})
g, cost = np.random.default_rng(4), .2 * (p.COST["twins"] * both["twins"].ne(0) + p.COST["funds"] * both["funds"].ne(0)).to_numpy()
cost = cost + .2 * .5 * c.COST * both["copper"].ne(0).to_numpy() + .2 * z.COST * held.reindex(both.index).fillna(0.).to_numpy()   # what the costs take; only the gain before costs is cut
gross = f.to_numpy() + cost
cash = .0121 / 100 * 2000 * 7
for part in (1, .5, .25, 0):
    a = gross - (1 - part) * gross.mean() - cost
    four = np.array([np.roll(a, -i)[:4].sum() for i in range(len(a))])         # weeks drawn four in a row: they are not independent
    out = [f"{np.mean(four[g.integers(len(a), size=(40000, n))].sum(1) > cash * 4 * n):.0%} after {name}" for n, name in ((1, "4 week-ends"), (3, "12"), (6, "24"), (13, "52"))]
    print(f"  replayed with {part:.0%} of the gain before costs: {a.mean() / 7:+.2f} a day; draws ahead of cash: {', '.join(out)}")
print("These 22 week-ends wrote the rules: a replay, not odds on the future. The rules on weeks they had never seen: fresh_sum.txt")
