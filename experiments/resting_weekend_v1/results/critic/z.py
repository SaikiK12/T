import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own import *
import re
p=load(); g0={c:g.set_index('t') for c,g in p.groupby('coin')}
F=pd.read_pickle('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/f2.pkl').reset_index(drop=True)
def m_(r):
    s=int(pd.Timestamp(r.w).value//10**6)+24*H; g=g0[r.coin]; b0=g.c[s-4*H]; q=g[(g.index>=s+(r.bar-1)*4*H)&(g.index<s+52*H)]
    return r.side*(1e4*np.log((q.l.min() if r.side>0 else q.h.max())/b0)-r.order)
F['mae']=[m_(r) for r in F.itertuples()]
for lim in (500,1000,1500):
    F['liq']=np.where(F.mae<-lim,-600. if lim==500 else -lim*4/3,F.raw)
    x=[acct(F[F.w==w],7.85,'liq') for w in W]; print('stopped out at -',lim,(F.mae<-lim).sum(),'acct if margin lost',T(x))
a=[acct(F[F.w==w]) for w in W]
s=[float(x) for x in re.findall(r"today's rule\s+([+-]\d+)",open('/home/user/T/experiments/resting_weekend_v1/results/read.txt').read())][:26]
print('corr with Sunday rule',np.corrcoef(a,s)[0,1],np.corrcoef(a[:18],s[:18])[0,1],np.corrcoef(a[18:],s[18:])[0,1])
print('without EWZ',T([acct(F[(F.w==w)&(F.coin!='EWZ')]) for w in W]))
hm=F.groupby('w').raw.mean(); print('raw per fill w-e mean',T(hm))
x=np.array(a); rng=np.random.default_rng(0)
# shrink: normal prior on true mean: null .25 etc as page
from scipy.stats import norm
se=237/26**.5
pri={160:.15,80:.35,40:.25,0:.25}; L={k:v*norm.pdf((169-k)/se) for k,v in pri.items()}; z=sum(L.values()); print({k:round(v/z,3) for k,v in L.items()},'post mean',sum(k*v for k,v in L.items())/z)
