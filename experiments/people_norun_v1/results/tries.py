"""What was tried on days already seen before R1438's page: why the waiting order loses, and which repair acts on it.

usage: python experiments/people_norun_v1/results/tries.py bitcoin | coins | kraken DIR | weekend      (DIR: Binance's one-minute archives, BTC_*.zip and ETH_*.zip)"""
import glob
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_only as r  # noqa: E402


def lots(d,b,m,k,block=None,cap=2000.,wait=5):
    n=len(b); o=[]; rat=pd.Series(m/b[np.maximum(np.arange(len(m))*60-1,0)]).rolling(10,min_periods=3).mean().to_numpy()
    fa=lambda s: b[np.minimum(max(int(s),0),n-1)]*rat[min(int(s)//60,len(rat)-1)]
    for side,s in r.SIDES.items():
        x=d[d.side==side]; sec=np.floor(x.s.to_numpy()).astype(int); f=r.fair(sec,b,m); t,p,u=x.s.to_numpy(),x.price.to_numpy(),x.usd.to_numpy(); rpi=(x.kind=="RPI").to_numpy(); q=f*(1-s*k/1e4); cu,cp,free=np.r_[0,u.cumsum()],np.r_[0,(u*p).cumsum()],-1.
        for i in np.where(rpi&(s*(q-p)>0))[0]:
            if t[i]<=free or (block is not None and block(int(t[i]),s)): continue
            j=np.arange(i,np.searchsorted(t,t[i]+1,"right")); got=min(cap,u[j[rpi[j]&(s*(q[i]-p[j])>0)]].sum()); px,free=r.resale(t,p,u,cu,cp,t[i]+wait,3*got,s,q[i]); g=fa(free)
            o.append((t[i],side,got,1e4*s*(px/q[i]-1)-.5,free,1e4*s*(g/f[i]-1),1e4*s*(g/px-1)))
    q=pd.DataFrame(o,columns="s side usd net free drift disc".split()); q["gain"]=q.usd*q.net/1e4; q["day"]=(q.s//86400).astype(int); return q
def say(name,q,days):
    y=q.groupby("day").gain.sum().reindex(range(days),fill_value=0.); print(f"{name:34} {y.mean():+6.2f} $/d t {y.mean()/y.std()*days**.5:+5.2f} lots {len(q):5} worst {y.min():+7.1f} best {y.max():+6.1f} skew {y.skew():+5.1f}")


def bitcoin():
    d,b,m=r.load("2026-09-01","2026-12-27",tail="2026-12-28"); n=len(b); N=n//86400
    def mv(L):
        return lambda i,s: 1e4*s*(b[max(i-2,0)]/b[max(i-2-L,0)]-1)
    for k in (10,20,30,50):
        q=lots(d,b,m,k); print(f"== {k} bp"); say("as it is",q,N)
        w=q[q.gain<0]; print(f"   losing lots {len(w)}: by dollars, the fair price moved {np.average(w.drift,weights=w.usd):+.1f} bp, exit under fair {np.average(w.disc,weights=w.usd):.1f}; winners: {np.average(q[q.gain>=0].drift,weights=q[q.gain>=0].usd):+.1f} and {np.average(q[q.gain>=0].disc,weights=q[q.gain>=0].usd):.1f}; hold median {(q.free-q.s).median():.0f}s")
        h=q.assign(net=q.net-q.drift*(1-k/1e4)-6); h["gain"]=h.usd*h.net/1e4; say("hedged elsewhere, 6 bp both ways",h,N)
        for L,x in ((60,10),(60,20),(300,15),(300,30),(300,50),(900,30),(900,50)):
            z=mv(L); say(f"no order against a {L//60}-min move > {x}",lots(d,b,m,k,lambda i,s:z(i,s)<-x),N)


def coins():
    D=f"{R}/data/"; t0=r.day_ms("2026-09-01")//1000; days=pd.date_range("2026-09-01","2026-09-30").strftime("%Y-%m-%d"); S={}
    for c in ("BTC","ETH","SOL","BNB","ZEC","DOGE","PAXG"):
        b=pd.Series(np.concatenate([np.load(f"{D}binance_1s_sept/{c}_{x}.npy") for x in days])).ffill().bfill().to_numpy()
        m=pd.read_parquet(f"{D}paradex_sept/{c}-USD-PERP.marks.parquet"); mc=m.columns[-1]; k=m.minute.astype("int64")*60; m=pd.Series(m[mc].astype(float).to_numpy(),index=k); m=m[~m.index.duplicated()].reindex(range(t0,t0+len(b),60)).ffill().bfill().to_numpy()
        d=pd.read_parquet(f"{D}paradex_sept/{c}-USD-PERP.trades.parquet"); d=d[d.trade_type.isin(["RPI","FILL","LIQUIDATION"])]; d=pd.DataFrame(dict(id=d.id.astype(str),t=d.created_at.astype("int64"),side=d.side,kind=d.trade_type,price=d.price.astype(float),q=d["size"].astype(float))); d=d.assign(s=d.t/1000-t0,usd=d.price*d.q); d=d[(d.s>=0)&(d.s<len(b))].sort_values(["s","id"]).reset_index(drop=True)
        for k in (20,30,50):
            a=lots(d,b,m,k); z=lots(d,b,m,k,lambda i,s: 1e4*s*(b[max(i-2,0)]/b[max(i-302,0)]-1)<-k); S.setdefault((k,"as it is"),[]).append((c,a)); S.setdefault((k,"repaired"),[]).append((c,z))
    for (k,w),v in S.items():
        print(f"== {k} {w}: "+", ".join(f"{c} {q.gain.sum()/30:+.2f} ({len(q)})" for c,q in v)); say("   without BTC, together",pd.concat([q for c,q in v if c!="BTC"]),30)


def kraken(folder):
    import run_assignee as a
    P={}
    for c,k in (("BTC","PF_XBTUSD"),("ETH","PF_ETHUSD")):
        o=[]
        for f in sorted(glob.glob(f"{folder}/{c}_*.zip")):
            z=zipfile.ZipFile(f); x=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,4]); t=x[0].to_numpy(); t=t//1000 if t[0]>1e14 else t; o.append(pd.Series(x[4].to_numpy(float),index=t//60000))
        P[k]=pd.concat(o).sort_index()
    q=pd.read_csv(R/"data/kraken_assign/lots.csv"); q=q[q.coin.isin(P)&(q.before<=a.GAP)].copy()
    x=a.cap_open(q.assign(after=q.after5,end=q.end5)); x["gain"]=a.money(x); x["net"]=1e4*x.gain/x.part
    def mv(e,L): s=1 if e.side=="Buy" else -1; i=int(e.t0//60000); p=P[e.coin]; return 1e4*s*(p.get(i-1,np.nan)/p.get(i-1-L,np.nan)-1)
    for L in (5,15): x[f"m{L}"]=[mv(e,L) for e in x.itertuples()]
    print(len(x), "lots BTC and ETH, gain", round(x.gain.sum(),0), "missing", x.m5.isna().sum())
    for c,b in (("m5",[-1e9,-100,-60,-30,-15,1e9]),("m15",[-1e9,-150,-100,-50,-20,1e9])): print(x.groupby(pd.cut(x[c],b),observed=True).agg(lots=("gain","size"),usd=("part","sum"),gain=("gain","sum"),worst=("gain","min"),net=("net","median")).round(1).to_string())


def weekend():
    import run_busy_weekend as busy
    import run_resting_weekend as w
    o=[]
    for part in ("learn","ask"):
        p,days=busy.panel(part); W=w.panel(p,days)
        for f,(names,c,h,lo,m) in W.items():
            rel=c-m
            for i,n in enumerate(names):
                for side in (1,-1):
                    for k in range(1,13):
                        at=m[k-1]-side*200.
                        if side*(c[i,k-1]-at)<=0: at=c[i,k-1]
                        if side*((lo if side>0 else h)[i,k]-at)<-5.:
                            o.append((part,f,n,side,k,side*(c[i,13]-at)-7.85, side*(rel[i,k-1]-rel[i,max(k-2,0)]), side*rel[i,k-1])); break
    q=pd.DataFrame(o,columns="part friday coin side bar net run4 dist".split()); print(len(q))
    for c,b in (("run4",[-1e9,-100,-50,-20,20,1e9]),("dist",[-1e9,-150,-100,-50,0,1e9])):
        g=q.groupby(["part",pd.cut(q[c],b)],observed=True).net.agg(["size","mean","median",lambda x:x.sum()]).round(0); print(c); print(g.unstack(0).to_string())


if __name__ == "__main__":
    {"bitcoin": bitcoin, "coins": coins, "kraken": kraken, "weekend": weekend}[sys.argv[1]](*sys.argv[2:])
