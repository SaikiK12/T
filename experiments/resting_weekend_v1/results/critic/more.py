import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own import *
p=load(); g0={c:g.set_index('t') for c,g in p.groupby('coin')}
F=pd.read_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/f2.pkl').reset_index(drop=True)
F['aut']=F.w>='2026-09'
print(F.groupby('aut')[['raw','hed','close','after','after_h']].mean().round())
for n,c in (('close',F.close),('after_h',F.after_h)): print(n,'t by w-e',T(c.groupby(F.w).mean()))
ws=[];mid=[];nxt=[]
for r in F.itertuples():
    s=int(pd.Timestamp(r.w).value//10**6)+24*H; g=g0[r.coin]; b0=g.c[s-4*H]; e=s+52*H
    o14=g.o.get(e,np.nan) if g.n.get(e,0)>0 else np.nan
    f=lambda x:1e4*np.log(x/b0)
    c13=r.raw; n14=r.side*(f(o14)-r.order) if o14==o14 else c13
    nxt.append(n14); ws.append(min(c13,n14)); 
F['next']=nxt; F['wrong']=ws
print('has next',np.mean([a!=b for a,b in zip(F.next,F.raw)]),'mean |next-last|',(F.next-F.raw).abs().mean(), (F.next-F.raw).abs().median())
def show(n,G,col,cost=7.85): 
    x=[acct(G[G.w==w],cost,col) for w in W]; m,d,t=T(x); print(f'{n:50s} acct {m:+.0f} dev {d:.0f} t {t:+.2f} per fill {G[col].mean():+.0f} n {len(G)}')
show('exit next trade after 04:00',F,'next'); show('exit worse of last & next',F,'wrong'); show(' + 25 bp cost',F,'wrong',28)
busyn=F.barn>=F.barn.median(); show('busy half of fills',F[busyn],'raw'); show('thin half',F[~busyn],'raw')
F2=F[F.exitn>=100]; show('exit bar >=100 trades',F2,'raw')
show('without bar 12',F[F.bar<12],'raw')
show('winter',F[~F.aut],'raw')
L=[c for c in F.coin.unique()]; print(F.groupby('coin').raw.agg(['sum','size']).sort_values('sum').tail(6).T.to_string())
# order inside the bar: random tie-break
rng=np.random.default_rng(0); R=[]
for i in range(300):
    G=F.assign(u=rng.random(len(F))); G=G.sort_values(['w','bar','u']).groupby('w').head(19); R.append((.15*(G.raw-7.85)).groupby(G.w).sum().reindex(W,fill_value=0.))
m=[x.mean() for x in R]; t=[T(x)[2] for x in R]; print('random order in bar: mean',np.mean(m),np.quantile(m,[.05,.95]),'t',np.mean(t))
print('16 Oct random',np.quantile([x['2026-10-16'] for x in R],[.05,.5,.95]),'all fills no cap',T([acct(F[F.w==w],7.85,'raw',999) for w in W]))
# net direction, largest cluster
cl=F.groupby(['w','bar']).agg(n=('raw','size'),net=('side','sum'),s=('raw','mean')).sort_values('n').tail(6); print(cl)
a=np.array([acct(F[F.w==w]) for w in W]); print('w-e with 19 held',(F.groupby('w').size()>=19).sum(),'held a w-e',F.sort_values(['w','bar']).groupby('w').head(19).groupby('w').size().sum()/26)
# excursion against after the fill within hold: worst mark by 4h
mae=[]
for r in F.itertuples():
    s=int(pd.Timestamp(r.w).value//10**6)+24*H; g=g0[r.coin]; b0=g.c[s-4*H]; q=g[(g.index>=s+(r.bar-1)*4*H)&(g.index<s+52*H)]
    x=1e4*np.log((q.l.min() if r.side>0 else q.h.max())/b0); mae.append(r.side*(x-r.order))
F['mae']=mae; print('worst adverse move in hold: q01,q05,median',F.mae.quantile([.0,.01,.05,.5]).round().tolist(),'beyond -1000',(F.mae<-1000).sum(),'beyond -1500',(F.mae<-1500).sum())
print(F[F.mae<-1000][['w','coin','side','bar','raw','mae']])
O=pd.read_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/o.pkl'); O['k']=pd.qcut(O.filln,3); print(O.groupby('k',observed=True)[['raw','closehr']].mean())
