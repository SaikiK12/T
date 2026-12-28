import pandas as pd,numpy as np
D='/home/user/T/data/'; H=3600_000
F=pd.read_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/f2.pkl'); F=F[F.w=='2026-11-06']
q=pd.read_parquet(D+'xyz_15m_nov/candles.parquet'); p=pd.read_parquet(D+'xyz_4h/autumn.parquet'); s=int(pd.Timestamp('2026-11-06').value//10**6)+24*H
o=[]
for r in F.itertuples():
    b0=p[(p.coin==r.coin)&(p.t==s-4*H)].c.iloc[0]; px=b0*np.exp(r.order/1e4); g=q[(q.coin==r.coin)&(q.t>=s+(r.bar-1)*4*H)&(q.t<s+r.bar*4*H)&(q.n>0)]
    x=g[g.l<px*(1-5e-4)] if r.side>0 else g[g.h>px*(1+5e-4)]
    x=x[ (x[['o','c']].min(axis=1)<=px) if r.side>0 else (x[['o','c']].max(axis=1)>=px)] if False else x
    y=x.iloc[0]; o.append((r.coin,r.bar,r.raw,(y.t-s)/H,y.v*y.c,y.n,r.side*1e4*np.log(y.c/px),(x.v*x.c).sum()))
o=pd.DataFrame(o,columns='coin bar raw hour usd n close15 usd_all'.split()); print(o.describe().round(0)); print(o.hour.value_counts().head(5))
