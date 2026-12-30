"""R1429's names and costs on trade.xyz's bars already read (49 closures to 6 November 2026): what is left of the rule at the hours a person can keep, with orders of 50 dollars. Descriptive, after the choice of the rule; opens no OKX price.
usage: python experiments/resting_okx_fwd/results/by_hand.py"""
import sys; sys.path[:0]=["scripts","."]
import numpy as np, pandas as pd, glob
import run_resting_fwd as F, run_resting_holiday as hol
U=pd.read_csv("experiments/resting_okx_fwd/universe.csv"); cost=dict(zip(U.coin,7+U.half_bp))
xyz=pd.concat([pd.read_parquet(f) for f in glob.glob("data/xyz_4h/*.parquet")]).drop_duplicates(["coin","t"]); xyz=xyz[xyz.coin.isin(U.coin)&(xyz.n>0)]
last=xyz.pivot_table(index="t",columns="coin",values="c")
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
for lab,v,e in (("the page's: every 4 h, out by Mon 04:00 UTC",None,4),("9 h and 21 h in Paris (winter), out by Mon 04:00 UTC",(8,20),4),("9 h and 21 h, out by Mon 08:00 UTC",(8,20),8),("9 h only, out by Mon 08:00 UTC",(8,),8)):
  for a,b in (("2025-12-05","2026-11-06"),("2026-07-03","2026-11-06")):
    t,nf,x=[],[],[]
    for start,bars in F.closures(a,b):
        f,end=play(start,bars,v,e); nf.append(len(f)); x+=[q[3]-cost[q[0]] for q in f]; t.append(sum((q[3]-cost[q[0]])/1e4*50 for q in f))
    t=np.array(t); nf=np.array(nf); r=pd.Series(t).rolling(12).sum()
    print(f"{lab} | {a}: {len(t)} closures end {end}, {nf.mean():.1f} fills, none {(nf==0).mean():.0%}; {np.mean(x):+.0f} bp a fill; {t.mean():+.2f} $ (t {t.mean()/t.std(ddof=1)*len(t)**.5:+.1f}) at 50 $, worst {t.min():+.1f}; twelve: worst {r.min():+.0f} middle {r.median():+.0f}; >0 {(t>0).mean():.0%}")
