"""How often would the program's own word come out over 88 days, if they were drawn from September's days (whole days, with replacement)?"""
import sys; from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(R),str(R/"scripts")]
import run_people_only as r
d,b,m=r.load("2026-09-01","2026-09-30"); q,_=r.follow({k:r.lots(d,b,m,k) for k in r.ASKS},"2026-09-01","2026-09-07","2026-09-30"); q["g"]=q.usd*q.net/1e4; days=pd.date_range("2026-09-07","2026-09-30").strftime("%Y-%m-%d"); rng=np.random.default_rng(1)
def run(pool,shift=0.,thin=1.,n=4000,live=88):
    P=[q[q.day==x] for x in pool]; P=[(x.g.to_numpy()-shift*x.usd.to_numpy()/1e4) for x in P]; W={}; T=[]
    for _ in range(n):
        g=[P[i][rng.random(len(P[i]))<thin] for i in rng.integers(0,len(P),live)]+[np.empty(0)]*(88-live); y=pd.Series([x.sum() for x in g]); z=np.concatenate(g); t=y.mean()/(y.std(ddof=1)/88**.5) if y.std()>0 else 0.; w=r.verdict(len(z),y,y.mean(),t,min(z.sum()-np.sort(z)[-5:].sum(),z.sum()-y.max())); W[w]=W.get(w,0)+1/n; T.append((y.mean(),t,len(z)))
    T=np.array(T); return f"mean {T[:,0].mean():+.2f} $ a day, t {T[:,1].mean():+.2f}, lots {T[:,2].mean():.0f}: "+", ".join(f"{k} {v:.2f}" for k,v in sorted(W.items(),key=lambda x:-x[1]))
no=[x for x in days if x!="2026-09-21"]; early=[x for x in days if x<"2026-09-21"]; E=q.g.sum()/q.usd.sum()*1e4; Eno=q[q.day!="2026-09-21"].g.sum()/q[q.day!="2026-09-21"].usd.sum()*1e4
print("September's days as they were:",run(days)); print("without 21 September:",run(no)); print("only 7 to 20 September, before the makers left:",run(early)); print("without the 21st, half the gain a dollar:",run(no,Eno/2)); print("without the 21st, a quarter of the lots:",run(no,0,.25)); print("no gain a dollar, all days:",run(days,E)); print("no gain a dollar, without the 21st:",run(no,Eno)); late=[x for x in days if x>"2026-09-21"]
for k in (14,21,45): print(f"22 to 30 September for {k} days, then nothing:",run(late,live=k))
print("only 26 to 30 September, the last five days:",run([x for x in days if x>"2026-09-25"]))
