"""Precedent for R1416's guard: gold (from 24 July 2026) and silver (from 11 September) got a deep market open at week-ends. What happened to trade.xyz's week-end move and to the jump when the usual week opens?
Week-ends 5 June to 6 November 2026, already read by R464 and R1402: descriptive only. Controls: contracts whose market still shuts."""
import json
import time
import urllib.request

import numpy as np
import pandas as pd

OPEN={"xyz:GOLD":"2026-07-24","xyz:SILVER":"2026-09-11"}
C=["xyz:GOLD","xyz:SILVER","xyz:CL","xyz:BRENTOIL","xyz:SP500","xyz:XYZ100","xyz:PLATINUM","xyz:COPPER"]
def candles(c,a,b):
    for k in range(6):
        try:
            r=urllib.request.Request("https://api.hyperliquid.xyz/info",json.dumps({"type":"candleSnapshot","req":{"coin":c,"interval":"1h","startTime":a,"endTime":b}}).encode(),{"Content-Type":"application/json"})
            d=json.load(urllib.request.urlopen(r,timeout=30))
            if d is not None: return d
        except Exception as e: pass
        time.sleep(3*(k+1))
ms=lambda s:int(pd.Timestamp(s,tz="America/New_York").timestamp()*1000)
R=[]
for c in C:
    d=candles(c,ms("2026-05-29"),ms("2026-11-09 22:00")); time.sleep(1)
    if not d: print(c,"nothing"); continue
    s=pd.Series({x["t"]+3600000:float(x["c"]) for x in d})   # price at the end of the hour
    for f in pd.date_range("2026-06-05","2026-11-06",freq="W-FRI"):
        t=[ms(f"{f+pd.Timedelta(days=k):%Y-%m-%d} {h}:00") for k,h in ((0,17),(2,17),(2,20))]
        p=[s.get(x,np.nan) for x in t]
        if all(np.isfinite(p)): R.append((c,f,1e4*np.log(p[1]/p[0]),1e4*np.log(p[2]/p[1])))
t=pd.DataFrame(R,columns=["c","f","W","X"]); print(t.groupby("c").f.agg(["min","max","size"]).to_string())
def fade(g):
    return (-np.sign(g.W) * g.X)[g.W.abs() >= 20]


def show(n, g):
    f = fade(g)
    print(f"{n:28s} {len(g):3d} week-ends: size of the week-end move {g.W.abs().median():4.0f} bp, jump at the opening {g.X.abs().median():3.0f}, selling a rise and buying a fall of 20 bp or more {f.mean():+4.0f} bp a trade before costs (t {f.mean() / f.std() * len(f) ** .5:+.1f}, {len(f)} trades)")


for c in C:
    g=t[t.c==c]
    if c in OPEN: show(c+" before",g[g.f<OPEN[c]]); show(c+" after",g[g.f>=OPEN[c]])
    else:
        show(c+" before 24 July",g[g.f<"2026-07-24"]); show(c+" after",g[g.f>="2026-07-24"])
after = t[[c in OPEN and f >= pd.Timestamp(OPEN[c]) for c, f in zip(t.c, t.f)]]
shut = t[(~t.c.isin(OPEN)) & (t.f >= "2026-07-24")]
show("gold and silver, once open", after)
show("the six others, same months", shut)
