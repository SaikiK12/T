"""After R1427's read, on its own spent week-ends: what would the orders have earned that a four-hour candle calls served and that 1,000 dollars of real trades did not reach? Descriptive."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import numpy as np, pandas as pd
import run_resting_kraken as r
H=r.H
def weekend(f):
    s=int(f.timestamp())+24*H; names=[c for c,o in r.OPENED.items() if pd.Timestamp(o)+pd.Timedelta(days=7)<=f]
    with ThreadPoolExecutor(4) as ex: B=dict(zip(names,ex.map(lambda c:r.books(c,s-H,s+53*H),names)))
    mid={}
    for c in names:
        p=[r.before(B[c],s+4*k*H) for k in range(13)]
        if p[0] is not None:
            m=pd.Series([np.nan if x is None else (x.bid+x.ask)/2 for x in p]).ffill(); mid[c]=1e4*np.log(m/m[0]).to_numpy(),m[0],p
    if len(mid)<r.LEAST: return []
    middle=np.median([x[0] for x in mid.values()],0)
    def orders(c):
        _,zero,p=mid[c]; out=[]; T=r.trades(c,s,s+48*H); end=r.after(B[c],s+52*H)
        if end is None: end=r.after(r.books(c,s+53*H,s+76*H),s+53*H,23*H)
        for side in (1,-1):
            for k in range(12):
                if p[k] is None: continue
                at=zero*np.exp((middle[k]-side*r.AWAY)/1e4); at=min(at,p[k].bid) if side>0 else max(at,p[k].ask)
                g=T[(T.t>=s+4*k*H)&(T.t<s+4*(k+1)*H)&(side*(at*np.exp(-side*r.THROUGH/1e4)-T.price)>0)]
                if len(g):
                    mine=g[g.taker==-side].usd.sum()
                    out.append((f,c,side,k+1,mine,g.usd.sum(),np.nan if end is None else side*1e4*np.log((end.bid1k if side>0 else end.ask1k)/at))); break
        return out
    with ThreadPoolExecutor(4) as ex: return [x for g in ex.map(orders,mid) for x in g]
F=[pd.Timestamp(x) for x in r.xyz.days(*r.FRIDAYS)]; assert len(F)==33; R=[]
for f in F: R+=weekend(f); print(f.date(),len(R),flush=True)
pd.DataFrame(R,columns="friday coin side bar mine all bare".split()).to_csv(r.DATA / "after_ghosts.csv",index=False)
