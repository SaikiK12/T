# R1425's rule on closures already read (24 April to 6 November 2026), each fill protected by the opposite dollars of an index contract from the end of its bar on
import sys; from pathlib import Path; R=str(Path(__file__).resolve().parents[3]); sys.path[:0]=[R,R+"/scripts"]
import numpy as np, pandas as pd, run_resting_fwd as F, run_busy_weekend as busy, run_resting_holiday as hol
P=pd.concat([busy.panel("ask")[0],busy.panel("learn")[0]]).drop_duplicates(["coin","t"]) ; D=sorted(set(pd.to_datetime(list(busy.panel("ask")[1])+list(busy.panel("learn")[1]))))
print("panel",len(P),P.coin.nunique(),"days",len(D),D[0],D[-1])
days=[(f+pd.Timedelta(days=1),12) if f.dayofweek==4 else (f,12) for f in D]
I={c:pd.read_parquet(f"{R}/data/xyz_index_4h/{c}.parquet").set_index("t").c for c in ("XYZ100","SP500")}
a,q=F.account(P,days); q["start"]=q.friday.map(lambda x:int(x.value//10**6))
lo=min(I["XYZ100"].index); k=a.index[[int(x.value//10**6)>=lo for x in a.index]]; q=q[q.friday.isin(k)].copy(); print(len(a),"closures in all, mean",round(a.mean(),1),"t",round(a.mean()/a.std()*len(a)**.5,2),"|",len(k),"with an index price")
B=F.BAR
def px(s,t): return s.reindex(t.astype("int64")).to_numpy()
end=q.start+11*B                                      # last bar of the closure before Monday 04:00: bar index 12 in panel => check
def say(n,g,cost=0.):
    v=(F.SHARE*(g-F.COST-cost)).groupby(q.friday).sum().reindex(k,fill_value=0.); N=len(v); d=v.std(); print(f"{n:46} {v.mean():+7.1f} bp a closure, t {v.mean()/d*N**.5:+.2f}, spread {d:4.0f}, worst {v.min():+.0f} ({v.idxmin().date()}), 5 worst {v.nsmallest(5).mean():+.0f}, above zero {(v>0).mean():.0%}, skew {v.skew():+.1f}, on 2,000: {v.mean()*.2/7:+.2f} $/day"); return v
print("bars used",sorted(q.bar.unique()))
w=hol.panel(P,*[z for z in days if z[0]==k[0]][0]); print("bars in a panel",w[1].shape[1])
v0=say("as frozen, no protection",q.bare)
nb=w[1].shape[1]
for c in I:
    t1=q.start+(q.bar-1)*B; t2=q.start+(nb-2)*B; m=1e4*(px(I[c],t2)/px(I[c],t1)-1); print(c,"missing",int(np.isnan(m).sum()))
    for b in (.5,1.,1.5): say(f"{c} x{b}, 2 bp a protected fill",q.bare-q.side*b*np.nan_to_num(m),2*b)
m=1e4*(px(I["XYZ100"],q.start+12*B)/px(I["XYZ100"],q.start+(q.bar-1)*B)-1); ok=~np.isnan(m); print("index move from the fill to the exit, sd",round(np.nanstd(m),1),"bp; a fill's own gain, sd",round(q.bare.std(),1),"; corr of side x index move with the gain",round(np.corrcoef((q.side*m)[ok],q.bare[ok])[0,1],3),"; fills",len(q),"; net fills a side at the end, mean",round(q.groupby("friday").side.sum().abs().mean(),2))
