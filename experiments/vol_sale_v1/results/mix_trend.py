# Weeks already read: does the lab's trend book (R573's rule, BTC and ETH, small losses and rare large gains) help when the volatility sale loses?
import sys
sys.path[:0] = ["scripts", "."]
import numpy as np
import pandas as pd
import run_big_trend as B
import run_vol_sale as M

y = B.seen()[0]
T = 1e4 * (y.gross + y.funding - y.cost)                           # bp of capital a day, after 7 bp a fill and funding; day D runs from 01:00 of D to 01:00 of D + 1


def line(lab, rows, coins):
    d = pd.DataFrame([(r["friday"], r["gross"] - r["cost"]) for r in rows if r["coin"] in coins], columns=["friday", "net"])
    v = d.groupby("friday").net.mean()
    w = pd.Series({f: T[pd.Timestamp(f):pd.Timestamp(f) + pd.Timedelta(days=6)].sum() for f in v.index})
    k = v.std() / w.std()
    w = w * k
    print(f"{lab}: {len(v)} weeks, link {np.corrcoef(v, w)[0, 1]:+.2f}, by rank {v.rank().corr(w.rank()):+.2f}; the trend is scaled {k:.2f} times to swing as much as the sale")
    for a, x in (("sale", v), ("trend", w), ("half and half", (v + w) / 2)):
        m = x.groupby(pd.to_datetime(x.index).to_period("M")).sum()
        print(f"  {a:13s} {x.mean():+6.1f} bp a week (t {M.nw(x.to_numpy()):+.2f}, deviation {x.std():.0f}, worst {x.min():.0f}, skew {((x - x.mean()) ** 3).mean() / x.std() ** 3:+.1f}), yearly gain over swings {x.mean() / x.std() * 52 ** .5:.2f}; months: worst {m.min():.0f}, above zero {np.mean(m > 0):.0%}")
    for a, x, z in (("sale", v, w), ("trend", w, v)):
        b = x <= x.quantile(.1)
        print(f"  the {a}'s worst tenth ({b.sum()} weeks, {x[b].mean():+.0f}): the other makes {z[b].mean():+.0f} (error {z[b].std() / b.sum() ** .5:.0f}), {z[~b].mean():+.0f} the rest of the time")


new = pd.read_csv("experiments/vol_sale_v1/results/weeks.csv").to_dict("records")
line("BTC and ETH, 2021 to September 2026", M.old("2021"), ("BTC", "ETH"))
line("four coins, December 2024 to September 2026", M.old() + new, ("BTC", "ETH", "SOL", "XRP"))
