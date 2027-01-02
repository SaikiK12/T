"""Kraken's shares, R1427's 33 week-ends (already read): in each four-hour bar, what part of its dollars crossed past a level, for levels placed anywhere between its middle and its extreme. Private table for resting_weekend_v1/results/past_order.py."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(ROOT/"scripts"),str(ROOT)]
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd,run_resting_kraken as r
H=r.H; F=[pd.Timestamp(x) for x in r.xyz.days(*r.FRIDAYS)]; assert len(F)==33
def one(a):
    f,c=a; s=int(f.timestamp())+24*H; T=r.trades(c,s,s+48*H); out=[]
    for k in range(12):
        g=T[(T.t>=s+4*k*H)&(T.t<s+4*(k+1)*H)]
        if len(g)<2 or g.price.max()<=g.price.min(): continue
        hi,lo,V=g.price.max(),g.price.min(),g.usd.sum()
        for side in (1,-1):
            ext=lo if side>0 else hi
            for depth in (.05,.1,.2,.35,.5):                    # how far from the extreme the level is, part of the bar's range
                L=ext+side*depth*(hi-lo); x=g[side*(L*np.exp(-side*r.THROUGH/1e4)-g.price)>0]
                out.append((f.date(),c,side,k,V,1e4*np.log(hi/lo),depth,x.usd[x.taker==-side].sum(),x.usd.sum()))
    return out
jobs=[(f,c) for f in F for c,o in r.OPENED.items() if pd.Timestamp(o)+pd.Timedelta(days=7)<=f]
with ThreadPoolExecutor(4) as ex: R=[x for z in ex.map(one,jobs) for x in z]
d=pd.DataFrame(R,columns="friday coin side bar V range depth mine all".split()); d.to_csv(r.DATA/"after_depth.csv",index=False); print(len(d),"rows",len(jobs),"contract-week-ends")
