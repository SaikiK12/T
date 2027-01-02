"""The week-end orders of R1425 placed by hand: at 9 h and 21 h in Paris (winter time), out on Monday at 9 h, one purchase and one sale at a time, 200 bp from the fair price, on days already read (not a proof).
usage: python -W ignore experiments/account_v1/results/hand.py"""
import sys; sys.path[:0]=["scripts","."]
import numpy as np,pandas as pd,glob,warnings
import run_resting_fwd as F, run_resting_holiday as hol
def play(start,bars,visits,exit_hours,most=14):
    names,c,h,lo,m=hol.panel(xyz,start,bars); us=F.steps(xyz,start,names); tr=F.dollars(xyz,start,names,bars+1); end=c.shape[1]-1
    t0=int(pd.Timestamp(start).value//10**6); mon=pd.Timestamp(start)+pd.Timedelta(hours=4*bars+exit_hours); k=int(mon.value//10**6)-F.BAR
    ref=[np.nan]*len(names)
    done,net,out,live=set(),0,[],[]
    for b in range(1,end):
        utc=(pd.Timestamp(start)+pd.Timedelta(hours=4*(b-1))).hour
        if visits is None or utc in visits:
            live=[]
            for side in (1,-1):
                near=[]
                for i,n in enumerate(names):
                    if (i,side) in done or not us[i]>0: continue
                    gap=max(side*(c[i,b-1]-m[b-1])+200.,0.); near.append((gap/us[i],n,i,c[i,b-1]-side*gap))
                live+=[(n,side,i,at) for _,n,i,at in sorted(near)[:max(1-side*net,0)]]
        for o in list(live):
            n,side,i,at=o
            if side*((lo if side>0 else h)[i,b]-at)<-5 and tr[i,b]>=3000 and len(out)<most:
                live.remove(o); done.add((i,side)); net+=side
                # later exit: move of the contract from the panel's last price (end) to the last bar before the exit hour
                a=last[n].reindex([t0+(bars)*F.BAR]).iloc[0]; z=last[n].reindex([k]).iloc[0]
                extra=1e4*np.log(z/a) if exit_hours>4 and a==a and z==z else 0.
                worst=max((at-lo[i,b:end+1]).max() if side>0 else (h[i,b:end+1]-at).max(),0.)
                out.append((n,side,b,-2000. if worst>=1500 else side*(c[i,end]+extra-at)))
    return out,end
def load(v):
    if v=="xyz":
        x=pd.concat([pd.read_parquet(f) for f in glob.glob("data/xyz_4h/*.parquet")]).drop_duplicates(["coin","t"]); u=pd.read_csv("experiments/xyzwknd_v1/universe.csv").coin; return x[x.coin.isin(u)&(x.n>0)],7.85
    x=pd.read_parquet("data/lighter_4h/bars.parquet"); return x[x.n>0],7.85
rng=np.random.default_rng(0); S={}
for v in ("xyz","lighter"):
    p,c=load(v); xyz=p; last=p.pivot_table(index="t",columns="coin",values="c"); t=[];n=[]
    for start,bars in F.closures("2025-12-05","2026-11-06"):
        try: f,_=play(start,bars,(8,20),8)
        except Exception as e: print(v,start,e); continue
        n.append(len(f)); t.append(sum((q[3]-c)/1e4 for q in f))
    t=np.array(t); S[v]=t; print(f"{v}: {len(t)} closures, {np.mean(n):.1f} fills, most {max(n)}, none {np.mean(np.array(n)==0):.0%}; gain per 100 $ an order {100*t.mean():+.2f} $ a closure (t {t.mean()/t.std(ddof=1)*len(t)**.5:.1f}), sd {100*t.std(ddof=1):.2f}, worst {100*t.min():+.1f}, best {100*t.max():+.1f}, above 0 {(t>0).mean():.0%}, skew {pd.Series(t).skew():+.1f}")
    for keep in (1,.5,0):
        z=t-(1-keep)*t.mean()
        for size in (100,150):
            path=size*rng.choice(z,(20000,12)).cumsum(1); low=np.minimum.accumulate(path,1)[:,-1]; out=(low<=-50); i=np.argmax(path<=-50,1); end=np.where(out,path[np.arange(len(path)),i],path[:,-1]); print(f"   keeps {keep:.0%} of the gain, {size} $ an order, 12 closures, out at -50 $: end {end.mean():+.0f} $ on average, purse lost {out.mean():.0%}, ahead {(end>0).mean():.0%}, worst 5% {np.quantile(end,.05):+.0f}, best 5% {np.quantile(end,.95):+.0f}")
