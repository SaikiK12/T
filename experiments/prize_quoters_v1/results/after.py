"""After the read of R1432, descriptive: the page counted only the money on the contracts accounts; some small ones keep more in spot or staked LIT. The same class with all the money of the address.
usage: python experiments/prize_quoters_v1/results/after.py > experiments/prize_quoters_v1/results/after.txt"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_prize_quoters as t  # noqa: E402

s, prize, lit = t.load()
d = t.weeks(s, prize, lit, t.ASK)
s = s.assign(day=pd.to_datetime(s.timestamp, unit="s"), spot=s.spot_inflow - s.spot_outflow + s.trade_spot_pnl, stake=s.staking_inflow - s.staking_outflow + s.staking_pnl, pool=s.pool_inflow - s.pool_outflow + s.pool_pnl)
owner = s.groupby("account").who.first()
other = sum(s.pivot_table(index="day", columns="account", values=c, aggfunc="last").ffill().fillna(0.).T.groupby(owner).sum().T.clip(lower=0) for c in ("spot", "stake", "pool"))
traded = s.pivot_table(index="day", columns="account", values="volume", aggfunc="last").fillna(0.).T.groupby(owner).sum().T
day = lambda w, k: pd.Timestamp(w) + pd.Timedelta(days=k)
d["other"] = [other.loc[(other.index >= day(w, 1)) & (other.index <= day(w, 8)), k].max() for w, k in zip(d.week, d.who)]
d["other0"] = [other.loc[other.index <= day(w, 1), k].iloc[-1] for w, k in zip(d.week, d.who)]
d["vol"] = [traded.loc[(traded.index > day(w, 1)) & (traded.index <= day(w, 8)), k].sum() for w, k in zip(d.week, d.who)]


def show(name, x):
    a, low, by = t.line(x), np.quantile(t.draws(x), [.05, .95]), x.assign(net=x.made + x.prize).groupby("who")[["net", "had"]].sum()
    each, lo = by.net / by.had / 7 * 1e4, t.by_week(x)
    print(f"{name}: {len(x)} account-weeks of {x.who.nunique()} addresses | net {a[0]:+.1f} bp a day = prize {a[1]:+.1f} and trading {a[2]:+.1f}; bounds by address {low[0]:+.1f} to {low[1]:+.1f}, by week {lo[1]:+.1f} to {lo[2]:+.1f} | the middle account-week {a[3]:+.1f}, {a[4]:.0%} over zero; the middle address {each.median():+.1f}, {(each > 0).mean():.0%} | the five that made most: {by.net.nlargest(5).sum() / by.net.sum():.0%} of the net, the five that lost most: {by.net.nsmallest(5).sum() / by.net.sum():.0%}")


as_read = d[(d.start >= t.SMALL[0]) & (d.start <= t.SMALL[1])]
show("as read", as_read)
print("their money elsewhere on the platform:", f"{(as_read.other > as_read.had).mean():.0%} of the account-weeks had more of it than on the contracts")
one = as_read.assign(net=as_read.made + as_read.prize).groupby("who")[["net", "prize", "made"]].sum().sort_values("net", ascending=False)
for i in (0, 1):
    k = one.index[i]
    x = as_read[as_read.who == k]
    print(f"  made most, number {i + 1}: {one.net.iloc[i] / one.net.sum():.0%} of the net, prize {one.prize.iloc[i] / one.net.iloc[i]:.0%} of it, {len(x)} weeks, contracts money {x.start.median():,.0f} at the start and {x.had.max():,.0f} at most, elsewhere {x.other.median():,.0f} dollars")
a = as_read.assign(had=as_read.had + as_read.other)
a = a[a.start + a.other0 <= t.SMALL[1]]
show("REPAIR A, all their money 10,000 dollars at most when the week starts", a)
print("the page's word on it:", t.word(a))
top = a.assign(net=a.made + a.prize).groupby("who").net.sum().nlargest(5).index
show("  without the one that made most", a[a.who != top[0]])
show("  without the five that made most", a[~a.who.isin(top)])
z = as_read.assign(had=as_read.had + as_read.other)
z = z[z.had <= t.SMALL[1]].copy()
show("REPAIR B, all their money 10,000 dollars at most on every day of the week", z)
print("the page's word on it:", t.word(z))
by = z.assign(net=z.made + z.prize).groupby("who")[["net", "made", "prize", "had"]].sum()
for c in ("net", "made", "prize"):
    print(f"  {c}, bp a day by address, 10/25/50/75/90%:", (by[c] / by.had / 7 * 1e4).quantile([.1, .25, .5, .75, .9]).round(1).tolist())
rank = by.net.sort_values(ascending=False).index
show("  without the one that made most", z[z.who != rank[0]])
show("  without the five that made most", z[~z.who.isin(rank[:5])])
show("  without the five that lost most", z[~z.who.isin(rank[-5:])])
show("  without both", z[~z.who.isin(rank[:5]) & ~z.who.isin(rank[-5:])])
r = (z.made + z.prize) / z.had / 7 * 1e4
for cut in (100, 300, 1000):
    c = r.clip(-cut, cut)
    m = c.mean()
    print(f"  every account-week weighs the same, cut at {cut} bp a day: {m:+.1f}, error {np.sqrt(((c - m).groupby(z.who).sum() ** 2).sum()) / len(z):.1f} (by address), {(c - m).groupby(z.week).sum().pow(2).sum() ** .5 / len(z):.1f} (by week)")
first = {k: min(w for w in t.WEEKS if prize[w].get(k, 0) > 0) for k in by.index}
new = np.array([day(first[k], 7) == pd.Timestamp(w) for w, k in zip(z.week, z.who)])
show("  the week after their first prize ever", z[new])
show("  later weeks", z[~new])
print("  still paid in the week followed:", f"{(z.prize > 0).mean():.0%}; dollars traded a day for one owned, 25/50/75%:", (z.vol / z.had / 7).quantile([.25, .5, .75]).round(1).tolist(), f"; for each dollar traded, bp: trading {z.made.sum() / z.vol.sum() * 1e4:+.2f}, prize {z.prize.sum() / z.vol.sum() * 1e4:+.2f}")
