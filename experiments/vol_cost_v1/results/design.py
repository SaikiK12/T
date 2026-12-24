# design of R596 on the Bitfinex index of 2026 (already read): what waiting would cost if the makers follow the index at 40 bp, and the error of a look
import sys; sys.path[:0]=["scripts"]
import numpy as np,pandas as pd,run_vol_week as W,run_vol_cost as C
x=W.load("BVIV")["index"]["2025-06":"2026-09"]; x=x[(x/x.rolling(61,center=True).median()-1).abs()<.2].resample("1min").last().ffill(limit=5).dropna()
h=40e-4; rec=x[(x.index.minute==37)&x.index.hour.isin([1,5,9,13,16,20,23])]
for lab,need in(("served when the makers' own price reaches the order (index moves 40 bp past the quote's middle)",h),("served only when their price goes a full spread through (80 bp)",2*h),("served by passing orders too, half of the time at once",None)):
    v=x.to_numpy(); ix=x.index.searchsorted(rec.index); rng=np.random.default_rng(1); w=[]
    for i in ix:
        if i+720>=len(v): continue
        m,p=v[i],v[i+1:i+721]; q=p[-1]
        up=(p.max()/m-1>=(need or 2*h)) or (need is None and rng.random()<.5); dn=(1-p.min()/m>=(need or 2*h)) or (need is None and rng.random()<.5)
        s=(1+h)*(1-3e-4) if up else q/m*(1-h)*(1-9e-4); b=(1-h)*(1+3e-4) if dn else q/m*(1+h)*(1+9e-4); w.append((x.index[i],((1-s)+(b-1))/2,up,dn))
    d=pd.DataFrame(w,columns=["t","w","u","d"]); day=d.t.dt.normalize(); m,e=C.estimate(d.w,day); n=day.nunique()
    print(f"{lab}: {len(d)} records, waiting costs {1e4*m:+.0f} bp a side, served {d.u.mean():.0%} and {d.d.mean():.0%}; error of a look of 30 days {1e4*e*(n/30)**.5:.0f}, of 100 days {1e4*e*(n/100)**.5:.0f}")
print("crossing: 40 of half spread and 9 of fee, 49 bp a side")
