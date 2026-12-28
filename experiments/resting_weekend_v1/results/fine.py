"""The fills of 18 September to 6 November on finer candles: how much money traded beyond the order after it was reached?"""
import sys; sys.path[:0]=["scripts","."]
import numpy as np,pandas as pd,run_busy_weekend as busy,run_resting_weekend as r
H=r.HOUR; B=r.BAR
p,days=busy.panel("ask"); days=[d for d in days if str(d)>"2026-09-01"]; w=r.panel(p,days); q=r.fills(w); weeks=sorted(w)
px=p.set_index(["coin","t"]).c
def level(x):
    names,c,h,lo,m=w[x.friday]; i=names.index(x.coin); at=m[x.bar-1]-x.side*200
    if x.side*(c[i,x.bar-1]-at)<=0: at=c[i,x.bar-1]
    s=int(x.friday.value//10**6)+24*H; return px[(x.coin,s-B)]*np.exp(at/1e4),s+(x.bar-1)*B
q[["px","t0"]]=[level(x) for x in q.itertuples()]
for name,f,step in (("1 h","data/xyz_1h_autumn/candles.parquet",H),("15 min","data/xyz_15m_nov/candles.parquet",H//4)):
    g={c:x.sort_values("t") for c,x in pd.read_parquet(f).groupby("coin")}; R=[]
    for x in q.itertuples():
        if step<H and x.friday<pd.Timestamp("2026-11-01"): continue
        d=g[x.coin]; b=d[(d.t>=x.t0)&(d.t<x.t0+B)]; hit=b[(b.l<x.px*(1-5e-4))] if x.side>0 else b[(b.h>x.px*(1+5e-4))]
        if not len(hit): R.append((x.friday,x.coin,x.side,0,0,0,np.nan,x.bare)); continue
        beyond=b[(b.h<x.px)] if x.side>0 else b[(b.l>x.px)]                      # candles wholly beyond the order: every dollar there would have filled it
        R.append((x.friday,x.coin,x.side,len(hit),float((hit.v*hit.c).iloc[0]),float((beyond.v*beyond.c).sum()),float((hit.v*hit.c).sum()),x.bare))
    R=pd.DataFrame(R,columns="friday coin side hits first beyond allhit bare".split()); print(f"\n{name}: {len(R)} fills, {(R.hits==0).sum()} not seen on the finer candles")
    print("dollars in the first candle that goes beyond the order: 5%, 10%, 25%, 50%",R["first"].quantile([.05,.1,.25,.5]).round(0).tolist()); print("candles touched, median",R.hits.median(),"; fills with at least one candle wholly beyond the order:",(R.beyond>0).sum(),"; dollars there, median of those",R.beyond[R.beyond>0].median().round(0)); 
    for m in (300,3000,30000): k=R[R["first"]>=m]; print(f"  first candle {m}+ dollars: {len(k)} fills, mean {k.bare.mean():+.0f} bp")
    k=R[R.beyond>300]; print(f"  over 300 dollars in candles wholly beyond: {len(k)} fills, mean {k.bare.mean():+.0f}; the others {R[R.beyond<=300].bare.mean():+.0f}")
