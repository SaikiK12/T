import sys; sys.path[:0]=["/home/user/T","/home/user/T/scripts"]
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, run_people_patient as g
n,r=g.n,g.r
def play(x,b,m,age=1,L=None,share=1.0,margin=0.0,wait=2):
    z=x[x.kind=="RPI"]; t,p,usd=z.s.to_numpy(),z.price.to_numpy(),z.usd.to_numpy(); s=np.where(z.side=="SELL",1.0,-1.0); sec=np.floor(t).astype(int); fr=t-sec
    fair=r.fair(sec,b,m,age)
    if L is not None: fair=np.where(fr>=L,r.fair(sec,b,m,1),r.fair(sec,b,m,2))
    gap=1e4*s*(1-p/fair); held,free,out=0.0,-1.0,[]
    for i in np.where((sec>=n.OPEN)&(sec<n.SHUT)&(gap>2-1e-6))[0]:
        worth=abs(held)*fair[i]; back=held*s[i]<0 and worth>=g.DUST; q=fair[i]*(1-s[i]*(2 if back else 20)/1e4); room=abs(held)*q if back else 2000-(worth if held*s[i]>0 else 0)
        if t[i]<=free or s[i]*(q-p[i])<=margin*q/1e4 or room<g.DUST: continue
        j=np.arange(i,np.searchsorted(t,t[i]+1,"right")); got=min(room,share*usd[j[(s[j]==s[i])&(s[i]*(q-p[j])>margin*q/1e4)]].sum())
        k=np.searchsorted(t,t[i]-1.0); first=not (s[k:i]==s[i]).any()
        out.append((t[i],s[i],got,q,b[min(sec[i]+wait,86399)],back,first,fr[i])); held+=s[i]*got/q; free=t[i]+1
    return pd.DataFrame(out,columns="t s usd q h back first fr".split())
V={"age1":{},"lat0.3":dict(L=.3),"lat0.5":dict(L=.5)}
def chk(c,d,x,b,m):
    v=g.money(g.play(x,b,m),b,m)[0]
    if not np.isfinite(v): print("NONFINITE",c,d,flush=True)
def one(j):
    c,d,f_=j; x,b,m=n.day(c,d,f_); o={}; base=None; chk(c,d,x,b,m)
    for k,v in V.items():
        f=play(x,b,m,**v); gain,tail=g.money(f,b,m); o[k]=(gain,len(f),f.usd.sum())
        if k=="age1": base=f; bt=tail
    pass
    f=base.assign(c=c,d=d); f["pnl"]=f.s*f.usd*(f.h/f.q-1)-f.usd*1.5e-4
    held=0;since=None;tot=0;iv=[]
    for t,s,u,q in zip(f.t,f.s,f.usd,f.q):
        held+=s*u/q; now=abs(held)*q>=50
        if now and since is None: since=t
        if not now and since is not None: tot+=t-since; since=None
    if since is not None: tot+=n.SHUT-since
    return (c,d,f_==g.DATA and len(d)>0,o,f,tot/3600,o["age1"][0]-f.pnl.sum())
if __name__=="__main__":
    for name,J in (("ETH 2026",g.ETHER),):
        with ProcessPoolExecutor(3) as p: R=list(p.map(one,J,chunksize=4))
        days=sorted({z[1] for z in R}); D=len(days)
        def ser(k,i=0): return pd.Series([z[3][k][i] for z in R],index=[z[1] for z in R]).groupby(level=0).sum()
        print("=====",name,D,"days")
        for k in V: y=ser(k); a,t=g.stat(y); print(f"{k:15} {a:+.2f} t {t:+.2f} services {int(ser(k,1).sum())} usd/day {ser(k,2).sum()/D:.0f} no5best {(y.sum()-y.nlargest(5).sum())/D:+.2f}")
        y=ser("age1"); mo=y.index.str[:7]
        ms=y.groupby(mo).sum(); print("months",ms.round(0).to_dict())
        for m_ in ms.index: v=y[mo!=m_]; a,t=g.stat(v); print(f" without {m_}: {a:+.2f} t {t:+.2f}",end="")
        print()
        for k in (5,10): v=y.sort_values()[:-k]; a,t=g.stat(v); print(f"without {k} best days: per day of all {v.sum()/D:+.2f} t {t:+.2f}; top{k} share {y.nlargest(k).sum()/y.sum():.2f}")
        f=pd.concat([z[4] for z in R]); f["day"]=f.d; tot=f.pnl.sum(); print("sum fills pnl",round(tot),"residual(leftover)",round(sum(z[6] for z in R),1),"total",round(y.sum()))
        def show(lbl,key): a=f.groupby(key,observed=True).agg(n=("pnl","size"),usd=("usd","sum"),pnl=("pnl","sum")); a["bp"]=a.pnl/a.usd*1e4; print(lbl); print(a.round(1).to_string())
        show("by fraction of second",pd.cut(f.fr,[-.001,.1,.2,.3,.5,.7,1.0]))
        show("by lot size",pd.cut(f.usd,[0,100,500,1500,2001]))
        show("opening/closing",f.back); show("first print of sweep (no same side in prior 1 s)",f["first"])
        ep=f.sort_values(["c","d","t"]).copy(); ep["burst"]=((ep.t.diff()>60)|(ep.c!=ep.c.shift())|(ep.d!=ep.d.shift())).cumsum(); bb=ep.groupby("burst").pnl.sum().sort_values(ascending=False); print("bursts (60s gaps)",len(bb),"top5 share",round(bb.head(5).sum()/tot,2),"top20 share",round(bb.head(20).sum()/tot,2),"days with a service",f.groupby("d").ngroups)
        print("hours held per coin-day mean",round(np.mean([z[5] for z in R]),2),"max",round(max(z[5] for z in R),1))
