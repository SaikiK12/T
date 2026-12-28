import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own2 import *
a,f,_=run(); q=pd.DataFrame(f,columns='d c side bar raw past close order adv u'.split())
B=dict(D49); nx=[]; gapabs=[]; n_exit=[]
for r in q.itertuples():
    s=int(pd.Timestamp(r.d).value//10**6); g=g0[r.c]; b=g.c[s-4*H]; e=s+B[r.d]*4*H; 
    t=e+4*H; last=g.c[g.index<=e].iloc[-1]
    n_exit.append(g.n.get(e,0))
    if t in g.index: gp=r.side*1e4*np.log(g.o[t]/last); nx.append(min(gp,0) if r.raw!=-2000 else 0); gapabs.append(abs(gp))
    else: nx.append(0)
q['wrong']=q.raw+nx
def ac(col,cost): x=(.3*(q[col]-cost)).groupby(q.d).sum().reindex([d for d,_ in D49],fill_value=0.).to_numpy(); return T(x)
print('exit gap mean/med/90',np.mean(gapabs),np.median(gapabs),np.quantile(gapabs,.9),len(gapabs),'exit bar without trade',(np.array(n_exit)==0).sum())
print('worse of last&next',ac('wrong',7.85),' +25bp',ac('wrong',28),' last,+25',ac('raw',28))
x=(.3*(q.raw-7.85)).groupby(q.d).sum().reindex([d for d,_ in D49],fill_value=0.)
print('winter fills',x[:x.index.get_loc('2026-05-02')].mean(),T(x[:x.index.get_loc('2026-05-02')].to_numpy()),'summer',T(x['2026-05-02':'2026-09-12'].to_numpy()),'autumn',T(x['2026-09-19':].to_numpy()),'wo June',T(x[~x.index.str.startswith('2026-06')].to_numpy()))
E1=q[(q.c=='EWZ')&(q.d=='2026-10-24')].index; y=(.3*(q.drop(E1).raw-7.85)).groupby(q.d).sum().reindex(x.index,fill_value=0.); print('without the EWZ line',T(y.to_numpy()),'autumn',T(y['2026-09-19':].to_numpy()))
# waiting+held margin
print('u of chosen median',q.u.median(),'by coin',q.c.value_counts().head(6).to_dict())
# how many contracts lines on opposite sides same coin
print('same coin both sides',(q.groupby(['d','c']).side.nunique()==2).sum())
# simulate split inflation: chance chosen if one name has u + 124
