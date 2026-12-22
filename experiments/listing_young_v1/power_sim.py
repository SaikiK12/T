"""Power of R570's own decide(): R516's trades re-centred, on R570's real listing dates; ordinary book = R568's fixed20 daily net (read)."""
import sys,json; sys.path.insert(0,'/home/user/T')
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scripts import run_listing_young as ry
S=sys.argv[1]+'/'                                    # a scratch folder
def prep():
    u=ry.load(); v=[u.names.index(x) for x in ry.rh.VENUES]; la,_=ry.launches(u,v); ry.events(u,v,la).to_pickle(S+'ev570.pkl')
def one(a):
    mean,share,msd,n,seed=a; r=np.random.default_rng(seed); ev=EV; days=pd.date_range('2024-12-01','2026-09-30'); D=len(days); res=[]
    for _ in range(n):
        keep=ev[r.random(len(ev))<share]; k=T.sample(len(keep),replace=True,random_state=int(r.integers(2**31))); x=k.net2.to_numpy()-T.net2.mean()+mean
        mon=(keep.listed.dt.year*12+keep.listed.dt.month).to_numpy(); sh={m:r.normal(0,msd) for m in np.unique(mon)}; x=x+np.array([sh[m] for m in mon])
        ent=((keep.listed-days[0]).dt.days+2).to_numpy(); ex=np.minimum(ent+k.hold.to_numpy(),D-1); net=np.zeros(D); used=np.zeros(D); tr=[]; op=[]
        for i in np.argsort(ent,kind='stable'):
            if ent[i]<0 or ent[i]>=D-1: continue
            op=[e for e in op if e>ent[i]]
            if len(op)>=10: continue
            op.append(ex[i]); used[ent[i]:ex[i]]+=0.1; h=max(ex[i]-ent[i],1); g=x[i]+4*0.0014
            fund=k.funding_pnl.iloc[i]; net[ent[i]]-=2*0.0014/20; net[ex[i]]-=2*0.0014/20
            net[ent[i]:ent[i]+h]+=fund/h/20; net[ent[i]+r.integers(h)]+=(g-fund)/20
            tr.append((keep.coin.iloc[i],x[i],days[ent[i]],g-fund))
        t=pd.DataFrame({'net2':net,'used':used},index=days); tr=pd.DataFrame(tr,columns=['coin','net2','entry','price_pnl'])
        d=ry.decide({'young':(t,tr),'ordinary':(ORD,None)}); alt=[ry.excess(t.loc['2025':],(ORD+[b/1e4,0]).loc['2025':]) for b in (-2.7,3.8)]; res.append((d['T1'],d['T2'],*[('COUNTS' if x['t']>=x['crit'] else 'REVERSED' if x['t']<=-x['crit'] else 'NO') for x in alt],d['T1_read']['t'],d['T1_read']['bp_day'],t.loc['2025':].used.mean(),(tr.entry>='2025').sum(),d['T2_read']['bp_day']))
    return res
def init():
    global EV,T,ORD
    EV=pd.read_pickle(S+'ev570.pkl'); EV=EV[EV.listed>='2024-12-01'].drop_duplicates('coin'); T=pd.read_csv('/home/user/T/experiments/xfund_listing_v1/results/trades.csv'); T['net2']=T.price_pnl+T.funding_pnl-4*.0014; T['hold']=T.exit_day-T.entry_day
    q=pd.read_csv('/home/user/T/experiments/carry_habits_v1/results/daily.csv.gz',parse_dates=['date']); q=q.groupby('date')[['fixed20_2x','fixed20_held']].mean(); ORD=pd.DataFrame({'net2':q.fixed20_2x,'used':q.fixed20_held/20})
if __name__=='__main__':
    prep() ; init(); print('ordinary (R568 fixed20) yield on capital in use from 2025, bp/day:',round(ry.used_yield(ORD.loc['2025':]),2),'used',round(ORD.loc['2025':].used.mean(),2)); print('coins with an event since 2024-12',len(EV))
    G=[(m,s,z) for m in (0,.005,.01,.015,.025) for s,z in ((.8,.01),(.4,.01))]
    with ProcessPoolExecutor(4,initializer=init) as ex:
        out=list(ex.map(one,[(m,s,z,75,1000*i+j) for i,(m,s,z) in enumerate(G) for j in range(4)]))
    for i,(m,s,z) in enumerate(G):
        d=pd.DataFrame(sum(out[4*i:4*i+4],[]),columns=['T1','T2','lo','hi','t','bp','used','n','x']); print(f"mean {m:.3f} share {s} monthly sd {z}: PASS {np.mean(d.T1=='PASS'):.2f} FAIL {np.mean(d.T1=='FAIL'):.2f} t {d.t.mean():.2f} | COUNTS {np.mean(d.T2=='COUNTS'):.2f} REV {np.mean(d.T2=='REVERSED'):.2f} | ordinary at 3.5: COUNTS {np.mean(d.lo=='COUNTS'):.2f} REV {np.mean(d.lo=='REVERSED'):.2f}; at 10: COUNTS {np.mean(d.hi=='COUNTS'):.2f} REV {np.mean(d.hi=='REVERSED'):.2f} | bp {d.bp.mean():.2f} used {d.used.mean():.2f} trades {d.n.mean():.0f} excess {d.x.mean():.1f}")
