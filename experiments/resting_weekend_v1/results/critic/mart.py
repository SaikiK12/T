import sys,time; sys.path[:0]=['/home/user/T','/home/user/T/scripts','/tmp/claude-0/s/502728273239/scratchpad/conf/crit3']
import numpy as np,pandas as pd
import run_resting_weekend as R, run_busy_weekend as busy
p,days=busy.panel('ask'); w=R.panel(p,days); weeks=sorted(w)
T=lambda x:(x.mean(),x.std(ddof=1),x.mean()/x.std(ddof=1)*len(x)**.5)
def score(w):
    q=R.fills(w); a=R.account(q,weeks); g=q.groupby('friday').gain.mean()
    cl=[q2 for q2 in ()]
    return len(q),*T(a),q.gain.mean(),g.mean(),T(g)[2],(g>0).mean(),q.bare.mean()
px={c:g.set_index('t').n for c,g in p.groupby('coin')}
H=3600_000
N={}
for f,(names,c,h,lo,m) in w.items():
    s=int(f.value//10**6)+24*H
    N[f]=np.stack([px[n].reindex([s+(k-1)*4*H for k in range(14)]).fillna(0).to_numpy(float) for n in names])
def world(rng,hs,scale=1.):
    """1-minute martingale, Student 3 steps, common + own part with each contract's and week-end's real size; trades at the mid +- half spread, a minute trades with prob 1-exp(-n/240)"""
    o={}
    for f,(names,c,h,lo,m) in w.items():
        n=len(names); M=14*240
        rel=c-m; sd=np.sqrt(np.clip(np.mean(np.diff(rel,axis=1)**2,1),1,None)); sd=np.minimum(sd,400)*scale; sc=np.sqrt(np.mean(np.diff(m)**2))
        e=rng.standard_t(3,(n,M))/3**.5; k=rng.standard_t(3,M)/3**.5
        x=np.cumsum(e*(sd/240**.5)[:,None]+k*sc/240**.5,1)
        lam=1-np.exp(-np.repeat(N[f],240,1)/240); tr=rng.random((n,M))<lam
        tr[:,239]=True
        z=x+hs*rng.choice([-1,1],(n,M))
        z=np.where(tr,z,np.nan).reshape(n,14,240)
        with np.errstate(all='ignore'):
            import warnings; warnings.simplefilter('ignore')
            hh,ll=np.nanmax(z,2),np.nanmin(z,2)
        full=pd.DataFrame(z.reshape(n,-1)).ffill(axis=1).to_numpy()[:,239::240]
        hh=np.where(np.isnan(hh),full,hh); ll=np.where(np.isnan(ll),full,ll); b=full[:,:1]
        full,hh,ll=full-b,hh-b,ll-b
        o[f]=names,full,hh,ll,np.median(full,0)
    return o
hs=float(sys.argv[1]); sc=float(sys.argv[2]); rng=np.random.default_rng(int(hs*10+1)); t0=time.time(); A=[]
while time.time()-t0<70 and len(A)<40: A.append(score(world(rng,hs,sc)))
A=np.array(A)
print('half spread %.0f scale %.1f, %d worlds: fills %.0f acct %+.0f (se %.0f) t %+.2f P(PAYS) %.2f | hedged a fill %+.0f, w-e mean %+.0f t %+.2f, w-e>0 %.2f | bare %+.0f'%(hs,sc,len(A),A[:,0].mean(),A[:,1].mean(),A[:,1].std()/len(A)**.5,A[:,3].mean(),(A[:,3]>=1.708).mean(),A[:,4].mean(),A[:,5].mean(),A[:,6].mean(),A[:,7].mean(),A[:,8].mean()))
