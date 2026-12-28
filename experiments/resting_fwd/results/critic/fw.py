import sys,time,warnings; warnings.simplefilter('ignore'); sys.path[:0]=['/home/user/T','/home/user/T/scripts']
import numpy as np,pandas as pd
import run_resting_fwd as r, run_resting_holiday as hol, run_busy_weekend as busy
from scipy.stats import t as st
p,ask=busy.panel('ask'); _,learn=busy.panel('learn')
days=sorted([(pd.Timestamp(f)+pd.Timedelta(days=1),12) for f in list(ask)+list(learn)]+[(pd.Timestamp(d),18) for d in hol.SHUT.values()])
P=[]
nn=p.pivot_table(index='coin',columns='t',values='n',aggfunc='sum')
for s,b in days:
    w=hol.panel(p,s,b); t=int(s.value//10**6)
    P.append((w,r.steps(p,s,w[0]),r.dollars(p,s,w[0],b+1),nn.reindex(index=w[0],columns=[t+(k-1)*r.BAR for k in range(b+2)]).fillna(0).to_numpy()))
T=lambda x:x.mean()/x.std(ddof=1)*len(x)**.5
def acc(f): return .30*sum(x[3]-7.85 for x in f)
def world(rng,hs):
    A=[];N=0
    for w,u,d,n in P:
        names,c,h,lo,m=w; K,B=c.shape; M=B*240
        rel=c-m[None]; sd=np.minimum(np.sqrt(np.clip(np.mean(np.diff(rel,axis=1)**2,1),1,None)),400); sc=np.sqrt(np.mean(np.diff(m)**2))
        # usual step inside the world: 168 closes before, drawn with the contract's own real usual size, + bounce
        pre=rng.standard_normal((K,169))*(u*1.2533)[:,None]+rng.standard_normal(169)*sc
        z=np.cumsum(pre,1)+hs*rng.choice([-1,1],(K,169)); dz=np.diff(z,axis=1); uu=np.abs(dz-np.median(dz,0)).mean(1)
        x=np.cumsum(rng.standard_t(3,(K,M))/3**.5*(sd/240**.5)[:,None]+rng.standard_t(3,M)/3**.5*sc/240**.5,1)
        tr=rng.random((K,M))<1-np.exp(-np.repeat(n,240,1)/240); tr[:,239]=True
        y=np.where(tr,x+hs*rng.choice([-1,1],(K,M)),np.nan); q=y.reshape(K,B,240); hh,ll=np.nanmax(q,2),np.nanmin(q,2)
        # last trade ffill
        idx=np.where(tr,np.arange(M),0); np.maximum.accumulate(idx,axis=1,out=idx); cl=np.take_along_axis(y,idx[:,239::240],1)
        hh=np.where(np.isnan(hh),cl,hh); ll=np.where(np.isnan(ll),cl,ll); b=cl[:,:1]; cl,hh,ll=cl-b,hh-b,ll-b
        f=r.book((names,cl,hh,ll,np.median(cl,0)),uu,d); A.append(acc(f)); N+=len(f)
    return np.array(A),N
def flip(rng):
    A=[];N=0
    for w,u,d,n in P:
        names,c,h,lo,m=w; v=np.diff(c,axis=1); up=h[:,1:]-c[:,:-1]; dn=lo[:,1:]-c[:,:-1]; s=rng.choice([-1,1],v.shape[1])
        c2=np.concatenate([c[:,:1],c[:,:1]+np.cumsum(v*s,1)],1); hh=np.concatenate([h[:,:1],c2[:,:-1]+np.where(s>0,up,-dn)],1); ll=np.concatenate([lo[:,:1],c2[:,:-1]+np.where(s>0,dn,-up)],1)
        f=r.book((names,c2,hh,ll,np.median(c2,0)),u,d); A.append(acc(f)); N+=len(f)
    return np.array(A),N
if __name__=='__main__':
    mode=sys.argv[1]; rng=np.random.default_rng(7); t0=time.time(); R=[]; F=[]
    a=np.array([acc(r.book(w,u,d)) for w,u,d,n in P]); 
    if mode=='real': print(len(a),a.mean(),T(a),a[-23:].mean(),T(a[-23:])); sys.exit()
    while time.time()-t0<80 and len(R)<(400 if mode=='flip' else 60):
        x,n=flip(rng) if mode=='flip' else world(rng,float(mode)); R.append(x); F.append(n)
    R=np.array(R); bar=st.ppf(.95,22)
    pay=[T(x[rng.choice(49,23,False)])>=bar for x in R for _ in range(20)]
    print('%s: %d worlds, fills %.0f, mean account %+.0f (sd of the 49-mean %.0f) | PAYS on 23: any %.2f, last 23 %.2f, mean of last 23 %+.0f | P(49-mean>=202) %.3f'%(mode,len(R),np.mean(F),R.mean(),R.mean(1).std(),np.mean(pay),np.mean([T(x[-23:])>=bar for x in R]),R[:,-23:].mean(),(R.mean(1)>=202).mean()))
