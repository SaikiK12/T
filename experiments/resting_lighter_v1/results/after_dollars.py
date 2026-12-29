"""After R1422 and R1423, on their own week-ends already read: how many dollars traded in the four-hour bar of each fill, and what the fills earn by that size (29 December 2026, descriptive).
The dollars of the bar are not the dollars that crossed past the order: R1430 will count those. 45 week-ends a year. usage: python after_dollars.py"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(ROOT/"scripts"),str(ROOT)]
import numpy as np,pandas as pd
import run_resting_weekend as rest, run_busy_weekend as busy, run_resting_lighter as L
H=3600_000; BAR=rest.BAR
def look(name,p,days,cost):
    w=rest.panel(p,days); q=rest.fills(w); P=p.drop_duplicates(["coin","t"]).set_index(["coin","t"])
    s=q.friday.map(lambda f:int(pd.Timestamp(f).value//10**6)+24*H)
    k=pd.MultiIndex.from_arrays([q.coin,s+(q.bar-1)*BAR]); b=P.reindex(k); q["usd"]=(b.v*b.c).to_numpy()
    print(f"{name}: {len(q)} fills on {len(w)} week-ends, {q.bare.mean():+.0f} bp each; dollars in the bar, 5/25/50%: {q.usd.quantile([.05,.25,.5]).round().astype(int).tolist()}")
    for a,z in ((0,700),(700,3000),(3000,20000),(20000,1e9)):
        x=q[(q.usd>=a)&(q.usd<z)]; print(f"   {a:>6,.0f} to {z:,.0f}: {len(x)} fills ({len(x)/len(q):.0%}), {x.bare.mean():+.0f} bp, middle {x.bare.median():+.0f}" if len(x) else f"   {a}: none")
    wk=list(w)
    for lim in (0,3000):
        a=rest.account(q[q.usd>=lim],wk,cost=cost); print(f"   account with at least {lim:,} dollars in the bar: {a.mean():+.1f} bp a week-end (t {a.mean()/(a.std(ddof=1)/len(a)**.5):.2f}), {a.mean()*2000/1e4*45/365:+.2f} a day on 2,000")
p=pd.read_parquet(ROOT/"data/lighter_4h/bars.parquet"); days=busy.weekends(L.FIRST,L.LAST)
look("Lighter, all plain week-ends",p,days,rest.COST); look("Lighter, the unseen ones",p,[f for f in days if not busy.LEARN[0]<=str(f)<=busy.LEARN[1]],rest.COST)
x=pd.concat([pd.read_parquet(ROOT/f"data/xyz_4h/{n}.parquet") for n in ("winter","seen","autumn")]).drop_duplicates(["coin","t"])
print("xyz bars",len(x),pd.to_datetime(x.t.min(),unit="ms"),pd.to_datetime(x.t.max(),unit="ms"))
look("trade.xyz, all plain week-ends",x,days,rest.COST)
