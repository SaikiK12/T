import numpy as np, pandas as pd
D='/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/kappa/'
a=int(pd.Timestamp('2023-01-01',tz='UTC').value//1e6); b=int(pd.Timestamp('2024-01-01',tz='UTC').value//1e6)
def hac(y,X,lag):
    X=np.column_stack([np.ones(len(y))]+X); m=np.isfinite(y)&np.isfinite(X).all(1); X,y=X[m],y[m]
    XtXi=np.linalg.inv(X.T@X); beta=XtXi@X.T@y; u=y-X@beta; g=X*u[:,None]
    S=g.T@g
    for l in range(1,lag+1):
        w=1-l/(lag+1); G=g[l:].T@g[:-l]; S+=w*(G+G.T)
    V=XtXi@S@XtXi; return beta,beta/np.sqrt(np.diag(V)),m.sum()
def ols(y,X,names,lag=24):
    be,t,n=hac(np.asarray(y,float),[np.asarray(x,float) for x in X],lag)
    return ' '.join(f'{nm} {c:+.3f} (t {tt:+.2f})' for nm,c,tt in zip(['c']+names,be,t))+f' n {n}'
for c in ('BTC','ETH'):
    d=pd.read_parquet(D+f'feat_{c}.parquet').sort_values('t').reset_index(drop=True)
    d['r1']=d.r.shift(-1); d['r4']=d.r.shift(-1).rolling(4).sum().shift(-3)
    k=d.kappa.clip(-1,0.9); d['k']=k
    d['Zk']=d.Z*k; d['imp']=d.Z/(1-k)
    s=d[(d.t>=a)&(d.t<b)]
    print('=====',c,'discovery 2023')
    print('contemp r ~ Z, Z*k     :', ols(s.r,[s.Z,s.Zk],['Z','Zk']))
    print('contemp r ~ Zex, Zex*k :', ols(s.r,[s.Z_ex,s.Z_ex*s.k],['Z','Zk']))
    print('next 1h  ~ Z, Z*k      :', ols(s.r1,[s.Z,s.Zk],['Z','Zk']))
    print('next 1h  ~ imp         :', ols(s.r1,[s.imp],['imp']))
    print('next 4h  ~ Z, Z*k      :', ols(s.r4,[s.Z,s.Zk],['Z','Zk'],lag=30))
    q1,q2=s.kappa.quantile([1/3,2/3])
    for lo,hi in [(-9,q1),(q1,q2),(q2,9)]:
        u=s[(s.kappa>lo)&(s.kappa<=hi)]
        print(f'   kappa ({lo:.3f},{hi:.3f}] contemp:', ols(u.r,[u.Z],['Z']), '| next1h:', ols(u.r1,[u.Z],['Z']))
print('\n######## parameterizations free of the lambda-squared term (discovery 2023)')
for c in ('BTC','ETH'):
    d=pd.read_parquet(D+f'feat_{c}.parquet').sort_values('t').reset_index(drop=True)
    d['r1']=d.r.shift(-1)
    s=d[(d.t>=a)&(d.t<b)].copy()
    nf=s.nf/1e8; Dm=s.D_usd/1e8; Gs=-s.gex1/1e7; L=s.lam*1e10   # Gs>0: dealers short gamma, in $10M per 1%
    print('=====',c,' mean Gs',round(Gs.mean(),2),'sd',round(Gs.std(),2))
    print('T1 r ~ nf, nf*Gs, nf*L         :', ols(s.r,[nf,nf*Gs,nf*L],['nf','nfG','nfL']))
    print('T2 r ~ D, D*Gs, D*L (+nf)      :', ols(s.r,[nf,Dm,Dm*Gs,Dm*L],['nf','D','DG','DL']))
    print('   r ~ D, D*short (+nf)        :', ols(s.r,[nf,Dm,Dm*(Gs>0)],['nf','D','Dshort']))
    print('   r ~ nf, nf*short            :', ols(s.r,[nf,nf*(Gs>0),nf*L],['nf','nfshort','nfL']))
    print('P  r1 ~ D, D*Gs (+nf)          :', ols(s.r1,[nf,Dm,Dm*Gs],['nf','D','DG']))
    print('P  r1 ~ nf, nf*Gs              :', ols(s.r1,[nf,nf*Gs],['nf','nfG']))
print('\n######## T1 lambda-free: g = -gex1 / trailing 30-day mean hourly quote volume (discovery 2023)')
fr=[]
for c in ('BTC','ETH'):
    d=pd.read_parquet(D+f'feat_{c}.parquet').sort_values('t').reset_index(drop=True)
    d['qv30']=d.qv.shift(1).rolling(720,min_periods=600).mean()
    d['g']=-d.gex1/d.qv30; d['f']=d.nf/d.qv30; d['fD']=d.D_usd/d.qv30; d['coin']=c
    s=d[(d.t>=a)&(d.t<b)].copy(); fr.append(s)
    print(c,'g q10/50/90',s.g.quantile([.1,.5,.9]).round(4).tolist(),' sd r',round(s.r.std()*1e4,1),'bp')
    print('  r ~ f, f*g           :', ols(s.r*1e4,[s.f,s.f*s.g],['f','fg']))
    print('  r ~ f, f*g, fD, fD*g :', ols(s.r*1e4,[s.f,s.f*s.g,s.fD,s.fD*s.g],['f','fg','fD','fDg']))
    print('  r1 ~ fD, fD*g, f     :', ols(s.r1*1e4 if 'r1' in s else s.r.shift(-1)*1e4,[s.f,s.fD,s.fD*s.g],['f','fD','fDg']))
