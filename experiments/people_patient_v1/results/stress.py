"""After the read, days now spent: the rule at a constant 300 ms with half the printed size, only what printed 2 bp beyond, a hedge at 5 bp each way; what openings and closes bring; time spent holding. usage: python experiments/people_patient_v1/results/stress.py winter ether (needs the copy of clock.py)"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import clock as k, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
g,n,r=k.g,k.n,k.r; k.LS=(300,)
import types
srch=k.src.replace(k.old,"fair = age"); half=types.ModuleType("half"); half.__file__=g.__file__; a="usd[j[(s[j] == s[i]) & (s[i] * (q - p[j]) > 0)]].sum()"; assert srch.count(a)==1; exec(compile(srch.replace(a,"0.5*"+a),"half","exec"),half.__dict__)
bey=types.ModuleType("bey"); bey.__file__=g.__file__; c1="s[i] * (q - p[i]) <= 0"; c2="(s[i] * (q - p[j]) > 0)"; assert srch.count(c1)==1 and srch.count(c2)==1; exec(compile(srch.replace(c1,"s[i] * (q - p[i]) <= 2e-4 * q").replace(c2,"(s[i] * (q - p[j]) > 2e-4 * q)"),"bey","exec"),bey.__dict__)
def one(j):
    c,d,fo=j; x,b,m=n.day(c,d,fo); o={}
    for name,mod in (("rule",None),("half",half),("beyond 2 bp",bey)):
        keep=k.h.play
        if mod: k.h.play=mod.play
        _,f=next(k.runs(j,x,b,m)); k.h.play=keep
        o[name]=g.money(f,b,m)[0]
        if name=="rule":
            o["hedge 5 bp"]=g.money(f,b,m,hedge=5.)[0]; sgn=np.cumsum((f.s*f.usd/f.q).to_numpy()) if len(f) else np.array([]); hold=[(t,(sgn[i]*f.q.iloc[i])) for i,t in enumerate(f.t)]
            back=[]; h=0.
            for e in f.itertuples(): back.append(h*e.s<0 and abs(h)*e.q>=50); h+=e.s*e.usd/e.q
            v=(f.s*f.usd/f.q*(f.h-f.q)) if len(f) else pd.Series(dtype=float); bk=np.array(back,bool); o["open"]=v[~bk].sum() if len(f) else 0; o["close"]=v[bk].sum() if len(f) else 0; o["n"]=len(f); o["usd"]=f.usd.sum()
    return c,d,o,hold
if __name__=="__main__":
    for w in sys.argv[1:]:
        with ProcessPoolExecutor(3) as p: R=list(p.map(one,k.JOBS[w],chunksize=8))
        q=pd.DataFrame([dict(c=c,d=d,**o) for c,d,o,_ in R]); y=q.drop(columns="c").groupby("d").sum(); print(w,"at a constant 300 ms,",len(y),"days")
        for z in ("rule","half","beyond 2 bp","hedge 5 bp"): v=y[z]; print(f"  {z:12} {v.mean():+.2f} a day, t {v.mean()/v.std()*len(v)**.5:+.2f}, worst {v.min():+.0f}")
        print("  openings",round(y.open.sum()),"closes",round(y.close.sum()),"dollars served a day",round(y.usd.mean()),"by coin",q.groupby("c").rule.sum().div(len(y)).round(2).to_dict(),"by month",y.rule.groupby(y.index.str[:7]).sum().round(0).to_dict())
        both=worst=0; H={}
        for c,d,_,h in R:
            a=np.zeros(86400)
            for i,(t,v) in enumerate(h): a[int(t):(int(h[i+1][0]) if i+1<len(h) else n.SHUT)]=v
            H.setdefault(d,[]).append(a)
        tot=[np.abs(a[0]+a[1]) if len(a)>1 else np.abs(a[0]) for a in H.values()]; gross=[sum(np.abs(z) for z in a) for a in H.values()]
        G=np.array(gross); print("  seconds holding something %.2f%%, over 2,000 dollars gross (both coins) %.3f%%, largest gross %.0f"%(100*(G>50).mean(),100*(G>2050).mean(),G.max()))
