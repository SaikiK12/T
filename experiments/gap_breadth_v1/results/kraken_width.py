"""Pilot, costs only, September 2026: width of the Kraken book for 1,000 dollars by hour, 60 coin contracts drawn at random. python experiments/gap_breadth_v1/results/kraken_width.py"""
import json,urllib.request,time
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
c=pd.read_csv("data/kraken_hist/contracts.csv"); x=c[c.hyper.notna()] if "hyper" in c else c
S=[s for s in x.symbol if s.startswith("PF_")]; np.random.default_rng(3).shuffle(S); S=S[:60]
a,z=1788220800,1790640000   # 1 to 28 September 2026
def g(s):
    u=f"https://futures.kraken.com/api/charts/v1/analytics/{s}/orderbook?interval=3600&since={a}&to={z-1}"
    for k in range(4):
        try: r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research"}),timeout=30))["result"]; break
        except Exception as e: time.sleep(2*(k+1))
    else: return None
    A,B=r["data"]["ask"]["slippage1k"],r["data"]["bid"]["slippage1k"]
    v=[1e4*(float(p)/float(q)-1) if p and q and float(q)>0 else np.nan for p,q in zip(A,B)]
    return pd.Series(v,index=pd.to_datetime(r["timestamp"],unit="s"),name=s)
with ThreadPoolExecutor(4) as ex: R=[r for r in ex.map(g,S) if r is not None and len(r)]
d=pd.concat(R,axis=1); print(d.shape,"median width by coin: quartiles",d.median().quantile([.25,.5,.75]).round(1).to_dict())
n=d/d.median(); h=n.groupby(d.index.hour).median().median(axis=1); print("width by UTC hour, 1 = the coin's own median:",h.round(2).to_dict()); w=n.groupby(d.index.dayofweek).median().median(axis=1); print("by day, Monday first:",w.round(2).to_dict())
print("best 10%% of the hours of each coin against its median: %.2f"%(d.quantile(.1)/d.median()).median())
