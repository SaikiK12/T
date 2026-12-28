import sys; sys.path[:0]=["scripts","."]
import numpy as np,pandas as pd,run_busy_weekend as busy,run_resting_weekend as r
H=r.HOUR; B=r.BAR
out=[]
for part in ("learn","ask"):
    p,days=busy.panel(part); w=r.panel(p,days); weeks=sorted(w); q=r.fills(w); px=p.set_index(["coin","t"])
    q["t"]=[int(pd.Timestamp(f).value//10**6)+24*H+(k-1)*B for f,k in zip(q.friday,q.bar)]
    b=px.loc[list(zip(q.coin,q.t))]; q["usd"]=(b.v*b.c).to_numpy(); q["n"]=b.n.to_numpy(); q["rng"]=(1e4*np.log(b.h/b.l)).to_numpy(); q["part"]=part
    print("\n=====",part,len(weeks),"week-ends"); print("dollars in the bar of the fill: 1%, 5%, 10%, 25%, 50%",q.usd.quantile([.01,.05,.1,.25,.5]).round(0).tolist(),"; trades 5% ",q.n.quantile(.05),"median",q.n.median())
    for m in (0,3e3,3e4,3e5): print(r.line(f"  only bars with {m:,.0f} dollars or more ({(q.usd>=m).sum()} fills)",r.account(q[q.usd>=m],weeks)))
    a=r.account(q,weeks); rng=np.random.default_rng(3); z=[]
    for s in range(200):
        x=q.sample(frac=1,random_state=int(rng.integers(1e9))).sort_values(["friday","bar"],kind="stable").groupby("friday").head(19); z.append((.15*(x.bare-7.85)).groupby(x.friday).sum().reindex(weeks,fill_value=0).mean())
    print("  first 19 in random order inside a bar: mean",round(np.mean(z),1),"5%",round(np.quantile(z,.05),1),"95%",round(np.quantile(z,.95),1))
    k=q.sort_values(["friday","bar","coin","side"]).groupby("friday").head(19); net=k.groupby("friday").side.sum()*.15; print("  net long(+)/short(-) in capital: median",net.median(),"extremes",net.min(),net.max(),"; gross median",(k.groupby("friday").size()*.15).median())
    for c in ("bar",): print(k.groupby("bar").agg(n=("bare","size"),bare=("bare","mean"),hedged=("gain","mean")).round(0).T.to_string())
    print("  bars holding 10 fills or more:",(q.groupby(["friday","bar"]).size()>=10).sum(),"biggest",q.groupby(["friday","bar"]).size().nlargest(4).to_dict())
    print("  worst five",q.nsmallest(5,"bare")[["friday","coin","side","bar","bare","gain","usd"]].round(0).to_string(header=False)); print("  best five",q.nlargest(5,"bare")[["friday","coin","side","bar","bare","gain","usd"]].round(0).to_string(header=False))
    out.append(q)

