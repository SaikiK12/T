"""After R1438's read, days already read only: what an opposite position taken elsewhere would have left, and what the age of the price costs.

usage: python experiments/people_norun_v1/results/after.py hedge | age"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_norun as n  # noqa: E402

r = n.r; AUT = [str(x.date()) for x in pd.date_range("2026-09-01", "2026-12-27")]
KS = (10, 15, 20, 25, 30, 40, 50)
KA = (6, 10, 15, 20, 30, 50)


def hedge_day(j):
    c,d,old=j; D=n.DATA if old else n.OLD; f=D/f"{c}_{d}"; t0=r.day_ms(d)//1000; b=pd.Series(np.load(f"{f}.npy")).ffill().to_numpy(); m=pd.read_parquet(f"{f}.marks.parquet").set_index("t").mark; m=m[~m.index.duplicated()].reindex(range(t0,t0+86400,60)).ffill().to_numpy()
    x=pd.read_parquet(f"{f}.trades.parquet"); x=x[x.kind.isin(["RPI","FILL","LIQUIDATION"])]; x=x.assign(s=x.t/1000-t0,usd=x.price*x.q).sort_values(["s","id"],kind="stable"); o=[]
    for side,s in r.SIDES.items():
        z=x[x.side==side]; sec=np.floor(z.s.to_numpy()).astype(int); f=r.fair(sec,b,m); t,p,u=z.s.to_numpy(),z.price.to_numpy(),z.usd.to_numpy(); rpi=(z.kind=="RPI").to_numpy(); far=n.toward(b,sec,s); cu,cp=np.r_[0,u.cumsum()],np.r_[0,(u*p).cumsum()]
        for k in KS:
            q=f*(1-s*k/1e4); free=-1.
            for i in np.where(rpi&(sec>=n.OPEN)&(sec<n.SHUT)&(s*(q-p)>0))[0]:
                if t[i]<=free: continue
                j=np.arange(i,np.searchsorted(t,t[i]+1,"right")); got=min(2000.,u[j[rpi[j]&(s*(q[i]-p[j])>0)]].sum()); px,free=r.resale(t,p,u,cu,cp,t[i]+5,3*got,s,q[i])
                o.append((c,d,old,k,t[i],side,got,1e4*s*(px/q[i]-1)-.5,far[i],free-t[i],*(1e4*s*(b[min(int(free)+1+g,86399)]/b[min(int(t[i])+1+g,86399)]-1) for g in (0,1,3))))
    return o


def hedge():
    with ProcessPoolExecutor(3) as p: q=pd.DataFrame([z for o in p.map(hedge_day,[(c,d,True) for d in n.DAYS for c in n.COINS]+[("BTC",d,False) for d in AUT]) for z in o],columns="coin day old k s side usd net run hold m1 m2 m4".split())
    def st(g,days): y=g.groupby("day").gain.sum().reindex(days,fill_value=0.); return f"{y.mean():+6.2f} (t {y.mean()/max(y.std(),1e-9)*len(days)**.5:+5.2f}, worst {y.min():+7.1f})"
    for old,days,name in ((True,n.DAYS,"OLD, BTC and ETH, 61 days"),(False,AUT,"AUTUMN, BTC, 118 days")):
        print(name); print(f"{'k':>3} {'lots':>5}  {'as it is':32} {'hedged after 1 s, 2 bp':32} {'after 2 s, 2 bp':32} {'after 2 s, 10 bp':32} {'after 4 s, 4 bp':32}")
        for k in KS:
            g=q[(q.old==old)&(q.k==k)]; f=lambda m,c: st(g.assign(gain=g.usd*(g.net-(g[m] if m else 0)-c)/1e4),days); print(f"{k:3} {len(g):5}  {f(None,0):32} {f('m1',2):32} {f('m2',2):32} {f('m2',10):32} {f('m4',4):32}")


def age_day(j):
    c,d,old=j; D=n.DATA if old else n.OLD; f=D/f"{c}_{d}"; t0=r.day_ms(d)//1000; b=pd.Series(np.load(f"{f}.npy")).ffill().to_numpy(); m=pd.read_parquet(f"{f}.marks.parquet").set_index("t").mark; m=m[~m.index.duplicated()].reindex(range(t0,t0+86400,60)).ffill().to_numpy()
    x=pd.read_parquet(f"{f}.trades.parquet"); x=x[x.kind.isin(["RPI","FILL","LIQUIDATION"])]; x=x.assign(s=x.t/1000-t0,usd=x.price*x.q).sort_values(["s","id"],kind="stable")
    return [(c,d,old,a,k,*z) for a in (1,2,3,5) for k in KA for z in n.lots(x,b,m,run=None,k=k,age=a)[["s","side","usd","net"]].itertuples(index=False,name=None)]


def age():
    with ProcessPoolExecutor(3) as p: q=pd.DataFrame([z for o in p.map(age_day,[(c,d,True) for d in n.DAYS for c in n.COINS]+[("BTC",d,False) for d in AUT]) for z in o],columns="coin day old age k s side usd net".split())
    q["gain"] = q.usd*q.net/1e4
    for old,days,name in ((True,n.DAYS,"OLD, BTC and ETH, 61 days"),(False,AUT,"AUTUMN, BTC, 118 days")):
        print(name)
        for k in KA:
            s=f"{k:3} bp "
            for a in (1,2,3,5): g=q[(q.old==old)&(q.k==k)&(q.age==a)]; y=g.groupby("day").gain.sum().reindex(days,fill_value=0.); s+=f"| age {a}: {y.mean():+7.2f} t {y.mean()/max(y.std(),1e-9)*len(days)**.5:+5.2f} n {len(g):5} worst {y.min():+7.1f} "
            print(s)


if __name__ == "__main__":
    {"hedge": hedge, "age": age}[sys.argv[1]]()
