import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own import *
p=load()
R={}
P=[]
for w in W:
    s,b=bars(p,w); names=sorted(b)
    F,m,l=trade(b)
    F['w']=w
    F['c13']=[sd*l[c][13]-sd*o for c,sd,o in zip(F.coin,F.side,F.order)]
    F['c12']=[sd*l[c][12]-sd*o for c,sd,o in zip(F.coin,F.side,F.order)]
    F['c14']=[sd*l[c][14]-sd*o if 14<=15 else np.nan for c,sd,o in zip(F.coin,F.side,F.order)]
    F['has14']=[14 in b[c] for c in F.coin]
    F['m_k']=[m[k] for k in F.bar]; F['m13']=m[13]; F['m12']=m[12]
    F['after']=F.side*np.array([l[c][13]-l[c][k] for c,k in zip(F.coin,F.bar)])      # enter at the close of the fill bar instead
    F['after_h']=F.after-F.side*(F.m13-F.m_k)
    F['w13']=[ (1e4*np.log((b[c][13][2] if sd>0 else b[c][13][1])/b[c][0][3])*sd-sd*o) if 13 in b[c] else sd*(l[c][13]-o) for c,sd,o in zip(F.coin,F.side,F.order)]
    F['ntl4h']=0.
    P.append(F)
F=pd.concat(P); F.to_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/f2.pkl')
def show(n,col,cost=7.85): 
    x=[acct(g,cost,col) for w,g in F.groupby('w')]; print(f'{n:55s} acct {T(x)[0]:+.0f} dev {T(x)[1]:.0f} t {T(x)[2]:+.2f}  per fill {F[col].mean():+.0f}')
show('frozen','raw'); show('exit Mon 00:00 (bar 12)','c12'); show('exit Mon 08:00 (bar 14)','c14'); print('bar14 present',F.has14.groupby(F.w).mean().min())
show('exit cost 25 (in 3 + out 25)','raw',28); show('50','raw',53); show('100','raw',103)
show('worst price of bar 13','w13'); show('enter at close of fill bar (taker)','after',15.7); 
print('exit bar 13 no trade',(F.exitn==0).sum(),'n<5',(F.exitn<5).sum(),'n<20',(F.exitn<20).sum())
print('hedged after close',F.after_h.mean(), T(F.groupby('w').after_h.mean()))
F['pos']=pd.qcut(F.barn,3); print(F.groupby('pos',observed=True)[['raw','hed','close','after_h']].mean().round())
F['bk']=F.bar; print(F.groupby('bk')[['raw','hed','close','after_h']].mean().round().T.to_string()); print(F.groupby('bk').size().to_list())
# hourly
q=pd.read_parquet(D+'xyz_1h_autumn/candles.parquet').sort_values(['coin','t'])
o=[]
for r in F[F.w>='2026-09'].itertuples():
    s=int(pd.Timestamp(r.w).value//10**6)+24*H; g=q[(q.coin==r.coin)&(q.t>=s-8*H)&(q.t<s+60*H)].set_index('t'); g=g[g.n>0]
    e=s+52*H; h=g[g.index<e]; p0=np.nan
    b0=p[(p.coin==r.coin)&(p.t==s-4*H)].c.iloc[0]
    f=lambda x:1e4*np.log(x/b0)
    lastt=h.index.max(); st=(e-lastt)/H-1
    two=g[(g.index>=e-H)&(g.index<e+H)]; worst=(two.l.min() if r.side>0 else two.h.max()) if len(two) else np.nan
    # fill hour
    fb=g[(g.index>=s+(r.bar-1)*4*H)&(g.index<s+r.bar*4*H)]
    hit=fb[(1e4*np.log(fb.l/b0)<r.order-5)] if r.side>0 else fb[(1e4*np.log(fb.h/b0)>r.order+5)]
    fh=hit.iloc[0] if len(hit) else None
    o.append((r.w,r.coin,r.side,r.raw,st,r.side*(f(worst)-r.order) if len(two) else np.nan, h.iloc[-1].n, h.iloc[-1].n and h.iloc[-1].v*h.iloc[-1].c, len(hit), fh.v*fh.c if fh is not None else np.nan, fh.n if fh is not None else np.nan, r.side*(f(fh.c)-r.order) if fh is not None else np.nan, r.side*(f(g[g.index<e+H].iloc[-1].c)-r.order), r.bar))
O=pd.DataFrame(o,columns='w coin side raw stale worst2h exn exv hits fillusd filln closehr nexth bar'.split())
O.to_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/o.pkl')
print('hourly: fills',len(O),'stale hours>=1',(O.stale>=1).sum(),'worst2h per fill',O.worst2h.mean(),'raw',O.raw.mean(),'exit +1h',O.nexth.mean(), 'exit-hour usd q',O.exv.quantile([.05,.25,.5]).round().tolist(),'n',O.exn.quantile([.05,.25,.5]).tolist())
print('fill hour usd quantiles',O.fillusd.quantile([.05,.1,.25,.5,.75]).round().tolist(),'n',O.filln.quantile([.05,.25,.5]).tolist(),'less than 3000 usd',(O.fillusd<3000).mean(),'close of fill hour',O.closehr.mean())
O['worst2']=O.worst2h
print('acct worst 2h autumn',T([ .15*(g.sort_values(['bar','coin','side']).head(19).worst2h.fillna(-50)-7.85).sum() for w,g in O.groupby('w')]), 'frozen', T([ .15*(g.sort_values(['bar','coin','side']).head(19).raw-7.85).sum() for w,g in O.groupby('w')]))
