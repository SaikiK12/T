# from the page's words only
import sys; sys.path.insert(0,'/tmp/claude-0/s/502728273239/scratchpad/conf/crit3')
from own import *
HOL={'2026-01-17':18,'2026-02-14':18,'2026-04-03':18,'2026-05-23':18,'2026-06-19':18,'2026-07-03':18,'2026-09-05':18}
L=['2026-05-01','2026-05-08','2026-05-15','2026-05-29','2026-06-05','2026-06-12','2026-06-26','2026-07-10','2026-07-17','2026-07-24','2026-07-31','2026-08-07','2026-08-14','2026-08-21','2026-08-28','2026-09-11']
D49=sorted([(str((pd.Timestamp(x)+pd.Timedelta(days=1)).date()),12) for x in W+L]+list(HOL.items()))
p=load(); p=p[p.n>0]; CL=p.pivot(index='t',columns='coin',values='c'); first=p.groupby('coin').t.min(); g0={c:g.set_index('t') for c,g in p.groupby('coin')}
def closure(d,B,vol='bar',through=5.,minv=3000.,nobar=None,knock=1500.,rank='du',liqmode='page',slip=0.,exitw=False):
    s=int(pd.Timestamp(d).value//10**6); S4=4*H; end=B+1
    names=[c for c in g0 if first[c]<=s-168*H and (s-S4) in g0[c].index]
    R=1e4*np.log(CL.loc[(CL.index>=s-28*24*H-S4)&(CL.index<s)]).diff(); u=R.sub(R.median(axis=1),axis=0).abs().mean()
    C={};HI={};LO={};DO={}
    for c in names:
        g=g0[c]; b=g.c[s-S4]; cur=0.; C[c]=[];HI[c]=[];LO[c]=[];DO[c]=[]
        for k in range(end+1):
            t=s+(k-1)*S4
            if t in g.index:
                x=g.loc[t]; cur=1e4*np.log(x.c/b); hi,lo,do=1e4*np.log(x.h/b),1e4*np.log(x.l/b),x.v*x.c
            else: hi=lo=cur; do=0.
            C[c].append(cur);HI[c].append(hi);LO[c].append(lo);DO[c].append(do)
    med=[np.median([C[c][k] for c in names]) for k in range(end+1)]
    held=[];net=0;taken=set()
    for k in range(1,end):
        got=[]
        for side in (1,-1):
            want=1-side*net
            if want<=0: continue
            cand=[]
            for c in names:
                if (c,side) in taken or not u[c]>0: continue
                fair=med[k-1]; last=C[c][k-1]
                order=min(fair-200,last) if side>0 else max(fair+200,last)
                cand.append((abs(last-order)/u[c],c,order))
            for q,c,order in sorted(cand)[:want]:
                ex=LO[c][k]<order-through if side>0 else HI[c][k]>order+through
                money=DO[c][k] if vol=='bar' else (DO[c][k-1] if vol=='prev' else np.mean(DO[c][max(0,k-3):k]))
                if ex and money>=minv: got.append((c,side,order,k,q))
        for c,side,order,k_,q in sorted(got)[:16-len(held)]:
            taken.add((c,side)); net+=side
            adv=max((order-LO[c][j]) if side>0 else (HI[c][j]-order) for j in range(k_,end+1))
            raw=side*(C[c][end]-order)
            held.append((d,c,side,k_,-2000. if adv>=knock else raw,q==0,side*(C[c][k_]-order),order,adv,u[c]))
    # worst mark of the account at closes
    mtm=[.3*sum(sd*(C[c][j]-o) for _,c,sd,k,_,_,_,o,_,_ in held if k<=j) for j in range(end+1)]
    return .3*sum(x[4]-7.85 for x in held),held,min(mtm)
def run(**k):
    o=[closure(d,b,**k) for d,b in D49]; a=np.array([x[0] for x in o]); f=[y for x in o for y in x[1]]; return a,f,min(x[2] for x in o)
if __name__=='__main__':
    a,f,w=run(); print('page words: ',T(a),len(f),'worst mark at 4h closes',w)
    q=pd.DataFrame(f,columns='d c side bar raw past close order adv u'.split())
    print('past already',q.past.mean(),q.groupby('past').raw.agg(['mean','size'])); print('gain at close of fill bar',q.close.mean(),'after',(q.raw-q.close).mean())
    q['aut']=pd.cut(pd.to_datetime(q.d),pd.to_datetime(['2025-01-01','2026-04-30','2026-09-14','2027-01-01']),labels=['win','sum','aut']); print(q.groupby('aut')[['raw','close']].agg(['mean','size']))
    for v in ('prev','mean3'): 
        x,ff,_=run(vol=v); print('volume before:',v,T(x),len(ff))
    x,ff,_=run(minv=0); print('no volume condition',T(x),len(ff))
    x,ff,_=run(through=50); print('50 beyond',T(x),len(ff))
    x,ff,_=run(knock=1000.); print('knock at 1000',T(x),sum(z[4]==-2000 for z in ff))
    x,ff,_=run(knock=1e9); print('no liquidation',T(x))
    # lines lost and adverse
    print('adv>1000',(q.adv>1000).sum(),'>1500',(q.adv>1500).sum(), 'worst pair in a closure (two largest adverse sums x .3)',max(.3*sum(sorted(g.adv)[-2:]) for _,g in q.groupby('d')))
    print(q[q.adv>900][['d','c','side','bar','raw','adv']])
    ew=q.groupby('c').raw.sum(); print('EWZ lines',q[q.c=='EWZ'][['d','side','bar','raw']].to_string())
    print('n lines 16',(q.groupby('d').size()==16).sum(),'max gross',q.groupby('d').size().max()*.3)
