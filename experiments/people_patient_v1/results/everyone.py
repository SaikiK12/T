"""After R1439's read, on the spent autumn (1 October to 27 December 2026, Bitcoin and Ether): what if the opening order were open to everyone, robots included? usage: python experiments/people_patient_v1/results/everyone.py
A robot is made to hit it each time Binance goes more than 21.75 bp in one second (our 20 bp and the smallest fee of a taker): an upper bound for a price 300 ms old. Prices 0 to 1 s old, as on R1439's page."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R / "scripts"), str(R)]
import run_people_patient as g  # noqa: E402

n, r, ALL = g.n, g.r, ("RPI", "FILL", "LIQUIDATION")
JOBS = [("BTC", d, g.AUTUMN) for d in g.FALL] + [("ETH", d, g.DATA) for d in g.FALL]


def play(x,b,f,A,Z,wait=2):
    t,p,usd=x.s.to_numpy(),x.price.to_numpy(),x.usd.to_numpy(); s=np.where(x.side=="SELL",1.,-1.); sec=np.floor(t).astype(int); gap=1e4*s*(1-p/f); held,free,out=0.,-1.,[]
    for i in np.where((sec>=n.OPEN)&(sec<n.SHUT)&(gap>g.NEAR-1e-6)&(A|Z))[0]:
        worth=abs(held)*f[i]; back=held*s[i]<0 and worth>=g.DUST
        E=Z if back else A
        if not E[i]: continue
        q=f[i]*(1-s[i]*(g.NEAR if back else g.FAR)/1e4); room=abs(held)*q if back else g.LOT-(worth if held*s[i]>0 else 0)
        if t[i]<=free or s[i]*(q-p[i])<=0 or room<g.DUST: continue
        j=np.arange(i,np.searchsorted(t,t[i]+1,"right")); got=min(room,usd[j[E[j]&(s[j]==s[i])&(s[i]*(q-p[j])>0)]].sum()); out.append((t[i],s[i],got,q,b[min(sec[i]+wait,86399)],back)); held+=s[i]*got/q; free=t[i]+1
    return pd.DataFrame(out,columns="t s usd q h back".split())


def one(j):
    c,d,fo=j; x,b,m=n.day(c,d,fo); x=x[x.kind.isin(ALL)].reset_index(drop=True); q={"day":d,"coin":c}
    sec=np.arange(n.OPEN,n.SHUT); ret=1e4*(b[sec]/b[sec-1]-1); hit=sec[np.abs(ret)>21.75]; q["hits"]=len(hit); rr=r.fair(hit,b,m,1) if len(hit) else np.array([])
    k=pd.DataFrame({"s":hit+.99,"side":np.where(b[hit]<b[hit-1],"SELL","BUY"),"price":rr*b[hit]/b[np.maximum(hit-1,0)] if len(hit) else [],"usd":1e6,"kind":"SNIPE"}); y=pd.concat([x[["s","side","price","usd","kind"]],k]).sort_values("s",kind="stable").reset_index(drop=True); F=r.fair(np.floor(y.s.to_numpy()).astype(int),b,m,1)
    Y=y[y.kind!="SNIPE"].reset_index(drop=True); G=r.fair(np.floor(Y.s.to_numpy()).astype(int),b,m,1); P,E=(Y.kind=="RPI").to_numpy(),np.ones(len(Y),bool); PP,EE=(y.kind=="RPI").to_numpy(),np.ones(len(y),bool)
    for name,(X,f,A,Z) in {"people open, people close":(Y,G,P,P),"everyone opens, people close":(Y,G,E,P),"everyone opens and closes":(Y,G,E,E),"everyone and the made-up robots open, people close":(y,F,EE,PP)}.items():
        v=play(X,b,f,A,Z); q[name]=g.money(v,b,m)[0]; q["n "+name]=len(v)
    return q


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as p: q=pd.DataFrame(p.map(one,JOBS,chunksize=6))
    y=q.drop(columns="coin").groupby("day").sum(); N=len(y); print(f"{N} days; seconds with a move over 21.75 bp: {int(y.hits.sum())}, on {(y.hits>0).sum()} days; the three largest days: {y.hits.nlargest(3).to_dict()}")
    for k in [k for k in y if k!="hits" and not k.startswith("n ")]: v=y[k]; print(f"{k:52} {v.mean():+.2f} $ a day, t {v.mean()/v.std()*N**.5:+.2f}, worst {v.min():+.1f}, five worst {v.nsmallest(5).mean():+.1f}, services {int(y['n '+k].sum())}")
