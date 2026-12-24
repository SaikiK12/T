"""Does volatility bought for the week-end insure the weekly sale of options? Weeks already read by R592 (sale on SOL and XRP) and R595; description, no rule chosen here.
A sale runs from Friday 09:00 to the next Friday; the purchase (BVIV and EVIV, half each, Saturday to Monday 09:00) sits inside it. bp of the amount of each, after costs (sale: R592's; purchase: 94 for the two crossings).

usage: python experiments/vol_week_v1/results/pair_sale.py"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
r = pd.read_csv(ROOT / "experiments/vol_sale_v1/results/weeks.csv", parse_dates=["friday"])
sale = (r[r.coin.isin(["SOL", "XRP"])].assign(net=lambda x: x.gross - x.cost).pivot(index="friday", columns="coin", values="net").mean(axis=1, skipna=False).dropna())
w = pd.read_csv(ROOT / "experiments/vol_week_v1/results/weeks.csv", header=[0, 1], index_col=0, parse_dates=True)
buy = 1e4 * w.xs("long", axis=1, level=1).mean(axis=1, skipna=False).dropna() - 94
buy.index = buy.index + pd.Timedelta(days=1)                                          # its Friday
d = pd.concat({"sale": sale, "buy": buy}, axis=1).dropna()
rng = np.random.default_rng(0)
boot = [np.corrcoef(d.to_numpy()[rng.integers(0, len(d), len(d))].T)[0, 1] for _ in range(4000)]
print(f"{len(d)} weeks, {d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}; correlation {d.sale.corr(d.buy):+.2f} (95%: {np.quantile(boot, .025):+.2f} to {np.quantile(boot, .975):+.2f}), by rank {d.sale.corr(d.buy, method='spearman'):+.2f}")
bad = d.sort_values("sale")[:10]
print("the sale's ten worst weeks (sale, purchase): " + ", ".join(f"{i:%m-%d} {a:+.0f} {b:+.0f}" for i, (a, b) in zip(bad.index, bad.to_numpy())))
print(f"  purchase in them {bad.buy.mean():+.0f} (error {bad.buy.std() / 10 ** .5:.0f}), in the other weeks {d.buy.drop(bad.index).mean():+.0f}")
for k in (0, .25, .5, 1):
    x = d.sale + k * d.buy
    c = x.cumsum()
    print(f"  sale 1 + purchase {k:<4}: {x.mean():+5.0f} bp a week, deviation {x.std():.0f}, ratio a year {x.mean() / x.std() * 52 ** .5:.2f}, skew {x.skew():+.1f}, worst week {x.min():+.0f}, largest fall of the sum {(c.cummax() - c).max():.0f}, last 26 weeks {x[-26:].mean():+.0f}")
