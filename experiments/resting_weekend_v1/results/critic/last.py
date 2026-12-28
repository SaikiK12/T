import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own import *
p=load(); g0={c:g.set_index('t') for c,g in p.groupby('coin')}
F=pd.read_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/f2.pkl').reset_index(drop=True); F['aut']=F.w>='2026-09'
K=F.sort_values(['w','bar','coin','side']).groupby('w').head(19); F['held']=F.index.isin(K.index)
print(F[(F.raw.abs()>900)][['w','coin','side','bar','raw','held']].to_string())
print('dropped by cap mean raw',F[~F.held].raw.mean(),len(F[~F.held]),F[~F.held].groupby('w').raw.agg(['mean','size']))
rng=np.random.default_rng(1)
G=F[F.w=='2026-10-23']; h=[]; a=[]
for i in range(2000):
    q=G.assign(u=rng.random(len(G))).sort_values(['bar','u']).head(19); h.append((q.coin=='EWZ').any()); a.append(.15*(q.raw-7.85).sum())
print('23 Oct: EWZ held in',np.mean(h),'account mean',np.mean(a),np.quantile(a,[.05,.95]))
# spread proxy: |next trade - last trade| between bars, week-end bars, contracts with a fill; at exit
r=[]
for x in F.itertuples():
    s=int(pd.Timestamp(x.w).value//10**6)+24*H; g=g0[x.coin]
    for k,l in [(x.bar,'fill bar'),(13,'exit')]:
        t=s+(k-1)*4*H
        if t in g.index and t+4*H in g.index and g.n[t+4*H]>0 and g.n[t]>0: r.append((l,x.aut,abs(1e4*np.log(g.o[t+4*H]/g.c[t])),x.side*1e4*np.log(g.o[t+4*H]/g.c[t])))
r=pd.DataFrame(r,columns='l aut gap signed'.split()); print(r.groupby(['l','aut']).gap.agg(['mean','median','size',lambda z:z.quantile(.9)]).round(1), r.groupby(['l','aut']).signed.mean().round(1))
print('gap known for exit by w-e', r[r.l=='exit'].groupby('aut').size())
# if waiting orders tie margin: only L lines (both sides), chosen at random
for lines in (152,66,33,15):
    m=[];tt=[]
    for i in range(300):
        A=[]
        for w in W:
            n=len(bars_n[w]) if 'bars_n' in globals() else None
            q=F[F.w==w]; N=2*CN[w] if 'CN' in globals() else 0
        break
    break
CN={w:len(bars(p,w)[1]) for w in W}
for lines in (152,66,33,15):
    M=[]
    for i in range(200):
        A=[]
        for w in W:
            q=F[F.w==w]; q=q[rng.random(len(q))<min(1,lines/(2*CN[w]))]; A.append(acct(q))
        M.append(A)
    M=np.array(M); print('lines',lines,'all w-e',M.mean().round(),'t',np.mean([T(x)[2] for x in M]).round(2),'autumn',M[:,18:].mean().round())
a=np.array([acct(F[F.w==w]) for w in W]); print('without 16 Oct',T(np.delete(a,22)),'share of total',a[22]/a.sum(),'top3',np.sort(a)[-3:].sum()/a.sum())
# leave-out clusters: drop 34-fill bar only
print('without the 34-fill bar',T([acct(F[(F.w==w)&~((F.w=='2026-10-16')&(F.bar==6))]) for w in W]))
hw=F.groupby('w').hed.mean(); x=(pd.to_datetime(hw.index)-pd.Timestamp('2025-12-05')).days; b=np.polyfit(x,hw,1); print('hedged fill trend per 100 days',b[0]*100, 'last 6 w-e',hw[-6:].mean(),'fills weighted autumn',F[F.aut].hed.mean())
