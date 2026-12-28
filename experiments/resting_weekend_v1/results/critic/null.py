import sys,time; sys.path[:0]=['/home/user/T','/home/user/T/scripts']
import numpy as np,pandas as pd
import run_resting_weekend as R, run_busy_weekend as busy
p,days=busy.panel('ask'); w=R.panel(p,days); weeks=sorted(w)
T=lambda x:(x.mean(),x.std(ddof=1),x.mean()/x.std(ddof=1)*len(x)**.5)
def score(w):
    q=R.fills(w); 
    a=R.account(q,weeks); g=q.groupby('friday').gain.mean()
    return len(q),*T(a),q.gain.mean(),*T(g)[::2],(g>0).mean(),q.bare.mean()
print('real',np.round(score(w),2))
rng=np.random.default_rng(3); t0=time.time(); out=[]
# B: sign flip of each four-hour column, all contracts together
def flip(w,rng,rel=False):
    o={}
    for f,(names,c,h,lo,m) in w.items():
        r=np.diff(c,axis=1); up=h[:,1:]-c[:,:-1]; dn=lo[:,1:]-c[:,:-1]
        s=rng.choice([-1,1],r.shape[1]) if not rel else rng.choice([-1,1],r.shape)
        r2=r*s; u2=np.where(s>0,up,-dn); d2=np.where(s>0,dn,-up)
        c2=np.concatenate([c[:,:1],c[:,:1]+np.cumsum(r2,1)],1)
        o[f]=names,c2,np.concatenate([h[:,:1],c2[:,:-1]+u2],1),np.concatenate([lo[:,:1],c2[:,:-1]+d2],1),np.median(c2,0)
    return o
B=np.array([score(flip(w,rng)) for _ in range(300)])
print('flip n=300: fills %.0f, account mean %.0f (sd of mean %.0f) dev %.0f t %.2f; hedged fill %.0f, w-e t %.2f, share w-e>0 %.2f, bare %.0f'%(B[:,0].mean(),B[:,1].mean(),B[:,1].std(),B[:,2].mean(),B[:,3].mean(),B[:,4].mean(),B[:,5+1].mean(),B[:,7].mean(),B[:,8].mean()),'P(acct>=real)',(B[:,1]>=168.8).mean(),'P(t>=3.63)',(B[:,3]>=3.63).mean(),'P(PAYS)',(B[:,3]>=1.708).mean(),'P(we t>=10)',(B[:,6]>=10.17).mean(),'max',B[:,6].max(), 'P(we mean>=129)',(B[:,5]>=129.3).mean(),B[:,5].mean(),'t',time.time()-t0)
np.save('/tmp/claude-0/s/502728273239/scratchpad/conf/crit3/B.npy',B)
