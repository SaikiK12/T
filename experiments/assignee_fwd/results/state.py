"""Learning table, spent days only: every BTC and ETH lot with its trades at hand; what was known 2 s before it, and the resale gap.
usage: python -W ignore experiments/assignee_fwd/results/state.py"""
import sys, pathlib; H=pathlib.Path(__file__).resolve().parents[3]; sys.path[:0]=[str(H),str(H/"scripts")]; import run_assignee as a, pandas as pd, numpy as np
R=H/"data"; O=[]
for n,A,B in (("kraken_assign_sept",1787814000,1790812800),("kraken_assign",a.A,a.B),("kraken_assign_crash",1759276800,1787788800)):
    a.DATA,a.A,a.B=R/n,A,B; d=a.rows(); d=d[d.coin.isin(a.DEEP)]
    for _,x in a.lots(d).groupby("lot"):
        t0,t1=int(x.t.iloc[0]),int(x.t.iloc[-1]); c,s=x.coin.iloc[0],x.side.iloc[0]; f=a.DATA/"around"/f"{c}_{s}_{t0}.parquet"
        if not f.exists(): continue
        y=pd.read_parquet(f); sg=1 if s=="Buy" else -1; k=y[y.t<=t0-2000]; b=k[~k.maker.isin(["Assignment","Unwind"])]
        if len(b)<5: continue
        m=float(x.mark.iloc[0]); r=dict(sample=n[14:] or "autumn",coin=c,side=s,t0=t0,usd=x.usd.sum(),before=a.gap_before(y,t0,s))
        for w in (10,30,60): r[f"v{w}"]=sg*1e4*(b.mark[b.t<=t0-w*1000].iloc[-1]/b.mark.iloc[-1]-1) if (b.t<=t0-w*1000).any() else np.nan     # adverse move of the mark over w seconds, bp
        r["liq60"]=k.usd[k.taker.str.contains("Liquidation",na=False)].sum(); r["vol60"]=b.usd.sum(); p=b.price; r["range60"]=1e4*(p.max()/p.min()-1)
        r["after5"],_=a.gap_after(y,t1,s,m,6000.,5); r["after30"],_=a.gap_after(y,t1,s,m,6000.,30); r["now"]=a.gap_after(y,t0-2000,s,m,6000.,0)[0]; O.append(r)
q=pd.DataFrame(O); print(q.groupby("sample")[["after5","after30","before","v10","v30","v60","range60","liq60"]].agg(["mean","median"]).round(1).T.to_string()); print(q.groupby("sample").size())
print("rank correlation with the gap 5 s after:"); F=["before","v10","v30","v60","range60","liq60","vol60","usd"]
print(pd.DataFrame({n:x[F].corrwith(x.after5,method="spearman") for n,x in q.groupby("sample")}).round(2).to_string())
