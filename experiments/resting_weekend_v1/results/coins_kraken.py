"""Pilot, 28 December 2026: waiting orders a bp from the mark of the minute before, Kraken coin contracts, one-minute candles
(charts API, trade and mark), 1-14 July 2026, 145 coins (no reserved one). usage: coins_kraken.py FILE.parquet. Not a frozen test."""
import sys,numpy as np,pandas as pd
def events(d,a,quiet=60):
    out=[]
    for n,g in d.groupby("coin"):
        o,h,l,c,v,m=(g[x].to_numpy(float) for x in ("o","h","l","c","v","mc")); T=g.t.to_numpy()
        for side in (1,-1):
            B=np.r_[np.nan,m[:-1]]*(1-side*a/1e4); ext=l if side>0 else h
            hit=(v>0)&(side*(ext/B-1)<-5e-4)&(side*(ext/o-1)<0)&(side*(o/B-1)>0)
            last=-10**9
            for i in np.flatnonzero(hit):
                if i-last<quiet or i+61>=len(m): continue
                last=i; r=lambda k: side*(m[i+k]/B[i]-1)*1e4
                # exit by a waiting order at the mark of the minute before, real trades 5 bp beyond, within an hour; else last trade at the hour
                ex=np.nan
                for k in range(1,61):
                    P=m[i+k-1]; e=h[i+k] if side>0 else l[i+k]
                    if v[i+k]>0 and side*(e/P-1)>5e-4 and side*(e/o[i+k]-1)>0: ex=side*(P/B[i]-1)*1e4; break
                w=k if ex==ex else 60
                if ex!=ex: ex=side*(c[i+60]/B[i]-1)*1e4
                out.append((n,side,T[i],v[i]*B[i],side*(m[i]/m[i-1]-1)*1e4,r(0),r(1),r(5),r(15),r(60),ex,w))
    return pd.DataFrame(out,columns="coin side t usd mark_move g0 g1 g5 g15 g60 exit wait".split())
def main():
    global d
    d=pd.read_parquet(sys.argv[1]).sort_values(["coin","t"]); print(d.coin.nunique(),"coins",len(d)/1440/d.coin.nunique(),"days each")
    days=(d.t.max()-d.t.min())/864e5
    for a in (50,75,100,150,200,300,500):
        e=events(d,a)
        if len(e)<3: print(a,len(e)); continue
        q=e.groupby("coin").size()
        print(f"{a} bp: {len(e)} fills, {len(e)/days:.1f} a day, {len(q)} coins (top5 {q.nlargest(5).sum()/len(e):.0%}) | minute's dollars, 25/50/75%: {e.usd.quantile([.25,.5,.75]).round().astype(int).tolist()} | mark moved our way against us {e.mark_move.mean():+.0f} | worth at the mark after 0,1,5,15,60 min: {[round(e[x].mean()) for x in ('g0','g1','g5','g15','g60')]} | exit waiting at the mark {e.exit.mean():+.0f} (median {e.exit.median():+.0f}, {(e.exit>0).mean():.0%}>0, wait {e.wait.median():.0f} min) | dollars-capped-300 net at 7 bp: {((e.exit-7)/1e4*e.usd.clip(upper=300)).sum()/days:+.2f} $ a day")
    e=events(d,500); n=(e.exit-7)
    print("500 bp by coin:",e.groupby("coin").exit.agg(["size","sum"]).sort_values("sum").round(0).iloc[[0,1,2,-5,-4,-3,-2,-1]].T.to_string())
    print("by day:",(e.assign(day=pd.to_datetime(e.t,unit='ms').dt.date).groupby("day").exit.agg(["size","mean"]).round(0)).T.to_string())
    top=e.groupby("coin").exit.sum().nlargest(5).index; print("without the five best coins:",round(n[~e.coin.isin(top)].mean()),"on",(~e.coin.isin(top)).sum(),"| worst fill",round(n.min()),"| most fills in one minute",e.groupby("t").size().max())
    for a in (200,300,500):
        e=events(d,a); N=d.coin.nunique()*2
        for lev in (1,10):
            q=2000*lev/N; g=(e.exit-7)/1e4*e.usd.clip(upper=q); day=g.groupby(pd.to_datetime(e.t,unit='ms').dt.date).sum()
            print(f"{a} bp, 2,000 $ x{lev} over {N} orders = {q:.0f} $ each: {g.sum()/days:+.2f} $ a day, worst day {day.min():+.0f}, share of days won {(day>0).mean():.0%}, largest coin's share {g.groupby(e.coin).sum().max()/g.sum():.0%}")
if __name__=="__main__": main()
