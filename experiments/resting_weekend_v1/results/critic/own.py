import pandas as pd,numpy as np,pickle
D='/home/user/T/data/'
H=3600_000
W=['2025-12-05','2025-12-12','2025-12-19','2025-12-26','2026-01-02','2026-01-09','2026-01-23','2026-01-30','2026-02-06','2026-02-20','2026-02-27','2026-03-06','2026-03-13','2026-03-20','2026-03-27','2026-04-10','2026-04-17','2026-04-24','2026-09-18','2026-09-25','2026-10-02','2026-10-09','2026-10-16','2026-10-23','2026-10-30','2026-11-06']
def load():
    a=[pd.read_parquet(D+f'xyz_4h/{x}.parquet') for x in ('winter','seen','autumn')]
    p=pd.concat(a).drop_duplicates(['coin','t'],keep='last').sort_values(['coin','t'])
    return p
def bars(p,friday,off=1,shift=0):
    """dict coin-> list of 14 bars (o,h,l,c,n), None if missing"""
    s=int(pd.Timestamp(friday).value//10**6)+off*24*H
    out={}
    q=p[(p.t>=s-4*H)&(p.t<s+56*H)]
    first=p.groupby('coin').t.min()
    for c,g in q.groupby('coin'):
        d={int((r.t-s)//(4*H))+1:(r.o,r.h,r.l,r.c,r.n) for r in g.itertuples()}
        if 0 not in d or d[0][4]<=0 or first[c]>s-7*24*H: continue
        out[c]=d
    return s,out
def trade(b,X=200.,thr=5.,exitbar=13):
    names=sorted(b)
    last={c:np.zeros(16) for c in names}
    for c in names:
        p0=b[c][0][3]; cur=0.
        for k in range(0,16):
            if k in b[c] and b[c][k][4]>0: cur=1e4*np.log(b[c][k][3]/p0)
            last[c][k]=cur
    med=np.array([np.median([last[c][k] for c in names]) for k in range(16)])
    F=[]
    for c in names:
        p0=b[c][0][3]
        for sd in ('buy','sell'):
            for k in range(1,13):
                prev=last[c][k-1]
                if sd=='buy': o=min(med[k-1]-X,prev) 
                else: o=max(med[k-1]+X,prev)
                beyond = (prev<=med[k-1]-X) if sd=='buy' else (prev>=med[k-1]+X)
                if k not in b[c] or b[c][k][4]<=0: continue
                lo,hi=1e4*np.log(b[c][k][2]/p0),1e4*np.log(b[c][k][1]/p0)
                hit = lo<o-thr if sd=='buy' else hi>o+thr
                if hit:
                    s=1 if sd=='buy' else -1
                    raw=s*(last[c][exitbar]-o)
                    F.append(dict(coin=c,side=s,bar=k,raw=raw,hed=raw-s*(med[exitbar]-med[k]),order=o,beyond=beyond,close=s*(last[c][k]-o),nx=s*(last[c][min(k+1,15)]-o),exitn=b[c].get(exitbar,(0,)*5)[4],barn=b[c][k][4]))
                    break
    return pd.DataFrame(F),med,last
def acct(F,cost=7.85,col='raw',most=19):
    if not len(F): return 0.
    f=F.sort_values(['bar','coin','side']).head(most)
    return .15*(f[col]-cost).sum()
def T(x):
    x=np.asarray(x,float); return x.mean(),x.std(ddof=1),x.mean()/x.std(ddof=1)*len(x)**.5
if __name__=='__main__':
    p=load(); A=[];N=0;ALL=[]
    for w in W:
        s,b=bars(p,w); F,m,l=trade(b); A.append(acct(F)); N+=len(F); F['w']=w; ALL.append(F)
        print(w,len(b),len(F),round(A[-1]))
    print('account mean dev t',T(A),'fills',N)
    F=pd.concat(ALL); F.to_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/fills.pkl')
    print('hedged acct',T([acct(g,11.85,'hed') for w,g in F.groupby('w')]))
    print('hedged/fill w-e mean',T(F.groupby('w').hed.mean()))
    print('beyond share',F.beyond.mean(),F.groupby('beyond').hed.agg(['mean','size']))
    print('mark at close of the fill bar',F.close.mean(),'raw',F.raw.mean(),'hed',F.hed.mean())
    both=F.groupby(['w','coin']).side.nunique(); print('both sides',(both==2).sum(), 'same bar',(F.groupby(['w','coin','bar']).side.nunique()==2).sum())
    print(F.groupby('w').apply(lambda g:g.bar.value_counts().iloc[0]).sort_values().tail(4))
