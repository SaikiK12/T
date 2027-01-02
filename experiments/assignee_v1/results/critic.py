import sys,glob,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/T/scripts');sys.path.insert(0,'/home/user/T')
import run_assignee as r
L=pd.read_csv(r.DATA/'lots.csv'); 
def cap(q,w=5): return r.cap_open(q.assign(after=q[f'after{w}'],end=q[f'end{w}']))
def st(x,m,lab):
    d,mean,t=r.score(x.day,m,'2026-10-01','2026-12-27'); print(f'{lab}: n={len(x)} $/d={mean:.3f} t={t:.2f} tot={m.sum():.0f} no5best={(m.sum()-m.nlargest(5).sum())/88:.2f} nobestday={(d.sum()-d.max())/88:.2f} worstday={d.min():.0f}');return d
x=cap(L[L.before<=25]);m=r.money(x);d=st(x,m,'primary')
for f in (13,15,18): st(x,m-x.part*(f-10)/1e4,f'fee{f}')
deep=x.coin.isin(r.DEEP);print('BTC ETH share',m[deep].sum()/m.sum(),m[deep].sum(),len(x[deep]),x.part[deep].sum(),x.part.sum())
st(x[~deep],m[~deep],'others');st(x[deep],m[deep],'deep')
ds=d.sort_values(ascending=False); print('best5 days',ds.head(5).sum(),'gain without',(d.sum()-ds.head(5).sum()), (d.sum()-ds.head(5).sum())/88, ds.head(5).round(1).to_dict())
rest=d.drop(ds.head(5).index);print('t without best5 days',rest.mean()/(rest.std()/len(rest)**.5))
for w in (1,30,120): y=cap(L[L.before<=25],w); st(y,r.money(y),f'w{w}')
# same-second sales by crowd: cover multiplier
rows=r.rows()
def run(cov=3,wait=5,ask=None,mult=None,share=1.0,cap_=2000,markfirst=False):
    q=r.queue(rows,ask,cap=cap_); q=q[q.left>0].reset_index(drop=True)
    Y=[pd.read_parquet(r.around(e)) for e in q.itertuples()]
    q['before']=[r.gap_before(y,e.t0,e.side) for y,e in zip(Y,q.itertuples())]
    q[['after','end']]=[r.gap_after(y,e.t1,e.side,e.mark,cov*e.part,wait) for y,e in zip(Y,q.itertuples())]
    q['day']=pd.to_datetime(q.t0,unit='ms').dt.strftime('%Y-%m-%d')
    z=r.cap_open(q[q.before<=25]); return z
# others sell ahead of us: skip the first N dollars of bid trades, then sell ours at 3x
q0=L.copy()
Y={}
def get(e):
    k=(e.coin,e.side,e.t0)
    if k not in Y: Y[k]=pd.read_parquet(r.around(e))
    return Y[k]
def ahead(N,frac=None):
    q=q0.copy();res=[]
    for e in q.itertuples():
        y=get(e);s=1 if e.side=='Buy' else -1
        k=y[(y.t>=e.t1+5000)&(y.t<e.t1+900000)&~y.maker.isin(['Assignment','Unwind'])&(y.side==e.side)].sort_values('t',kind='stable')
        n=N if frac is None else min(frac*max(e.usd-e.part,0),N)
        c=k.usd.cumsum(); sel=(c>n)&((c-k.usd)<n+3*e.part)
        if sel.any(): res.append((np.average((1e4*s*(1-k.price/e.mark))[sel],weights=k.usd[sel]),k.t[sel].iloc[-1]))
        elif len(k): res.append(((1e4*s*(1-k.price/e.mark)).max(),e.t1+900000))
        else: res.append((500,e.t1+900000))
    q[['after5','end5']]=res
    x=cap(q[q.before<=25]);st(x,r.money(x),f'ahead N={N} frac={frac}')
for N in (2000,5000,10000,20000): ahead(N)
ahead(1e12,1.0)
p=L[L.before<=25]
print('others dollars in the lot (usd-part) quantiles',(p.usd-p.part).quantile([.25,.5,.75,.9]).to_dict())
x=cap(p);m=r.money(x);d=st(x,m,'p')
w=d.groupby(pd.to_datetime(d.index).isocalendar().week.values).sum();print('week t',w.mean()/(w.std()/len(w)**.5),len(w))
rng=np.random.default_rng(1);b=rng.choice(d.values,(20000,88)).mean(1);print('boot q',np.quantile(b,[.025,.05,.5,.95,.975]),(b<1.2).mean())
print('skew',d.skew(),'pos days',(d>0).sum(),'neg',(d<0).sum(),'days zero',(d==0).sum())
xb=r.cap_open(L[L.before<=25].assign(after=L.after5,end=L.end5));print('mean part',xb.part.mean(),'full2000',(xb.part>=1999).sum())
for a,b in [(23,30),(22,29),(24,31),(27,35),(33,33),(23,33)]:
    r.ASK={True:float(a),False:float(b)}
    q=r.queue(rows);q=q[q.left>0]
    miss=sum(not r.around(e).exists() for e in q.itertuples());q=q[[r.around(e).exists() for e in q.itertuples()]].reset_index(drop=True)
    Ys=[get(e) for e in q.itertuples()]
    q['before']=[r.gap_before(y,e.t0,e.side) for y,e in zip(Ys,q.itertuples())]
    q[['after','end']]=[r.gap_after(y,e.t1,e.side,e.mark,3*e.part,5) for y,e in zip(Ys,q.itertuples())]
    q['day']=pd.to_datetime(q.t0,unit='ms').dt.strftime('%Y-%m-%d');z=r.cap_open(q[q.before<=25]);st(z,r.money(z),f'ask{a}/{b} missing{miss}')
