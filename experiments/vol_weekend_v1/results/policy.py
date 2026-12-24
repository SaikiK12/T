# DESIGN WINDOW ONLY (Deribit's index to 2024-03-31, before the contracts). A dynamic policy: what the index is expected to do from tomorrow on, given the weekday and the distance to its mean, against the cost of a side.
import numpy as np,pandas as pd,sys,time
END=sys.argv[1] if len(sys.argv)>1 else "2024-03-31"
def load(c):
    i=pd.read_parquet(f"data/vol_index/{c}_1h.parquet"); y=np.log(pd.Series(i.close.to_numpy(float),pd.to_datetime(i.t,unit="ms")+pd.Timedelta(hours=1))); return y[y.index.hour==9][:END]
G=np.linspace(-.6,.9,61)
def solve(season,k,sd,c,rho=.995):
    """Best position (-1,0,1) by weekday, distance and position held: value iteration; the distance follows x' = (1-k)x + season-free noise."""
    m=(1-k)*G; P=np.exp(-.5*((G[None]-m[:,None])/sd)**2); P/=P.sum(1,keepdims=True)
    V=np.zeros((7,3,len(G))); pos=np.array([-1,0,1])
    r=np.array([np.exp(season[d]-k*G+sd*sd/2)-1 for d in range(7)])              # expected gain of one unit held a day
    for n in range(1500):
        W=V.copy()
        for d in range(6,-1,-1):
            nx=V[(d+1)%7]@P.T; Q=pos[:,None]*r[d][None]+rho*nx                                  # by next position
            V[d]=np.max(Q[None]-c*np.abs(pos[:,None,None]-pos[None,:,None]),axis=1)
        if np.abs(V-W).max()<1e-6: break
    A=np.array([np.argmax((pos[:,None]*r[d][None]+rho*(V[(d+1)%7]@P.T))[None]-c*np.abs(pos[:,None,None]-pos[None,:,None]),axis=1) for d in range(7)])-1
    return A                                                                                   # [weekday, held+1, grid]
def run(y,L,c,use=("season","mean"),refit=30,start=365):
    d=y.shift(-1)-y; x=y-y.ewm(halflife=L,min_periods=30).mean(); w=y.index.dayofweek.to_numpy(); xv,dv=x.to_numpy(),d.to_numpy(); held=0; out=[]
    for t in range(start,len(y)-1):
        if (t-start)%refit==0:
            a=slice(30,t-1); s=np.array([dv[a][w[a]==k].mean() for k in range(7)]) if "season" in use else np.zeros(7); s=s-s.mean()
            e=dv[a]-s[w[a]]; k=-np.polyfit(xv[a],e,1)[0] if "mean" in use else 0.; k=min(max(k,0),.5); A=solve(s,k,(e+k*xv[a]).std(),c)
        new=A[w[t],held+1,np.abs(G-xv[t]).argmin()]; out.append((new*(np.exp(dv[t])-1),abs(new-held),new)); held=new
    o=pd.DataFrame(out,index=y.index[start:len(y)-1],columns=["gross","sides","pos"]); return o
def show(lab,o,c):
    n=o.gross-c*o.sides; q=n.std()/len(n)**.5
    print(f"{lab:34s} gross {o.gross.mean()*1e4:+6.1f}  net {n.mean()*1e4:+6.1f} bp a day (t {n.mean()/q:+.2f}), sides a week {o.sides.mean()*7:.2f}, long {(o.pos>0).mean():.0%} short {(o.pos<0).mean():.0%}, worst day {n.min()*1e4:.0f}")
if __name__=="__main__":
    t0=time.time()
    for c in(.0050,.0025):
        print("cost a side",c*1e4)
        for coin in("BTC","ETH"):
            y=load(coin)
            for use in(("season",),("mean",),("season","mean")):
                for L in((20,60) if "mean" in use else (20,)): show(f"{coin} {'+'.join(use)} half-life {L}",run(y,L,c,use),c)
    print(round(time.time()-t0),"s")
