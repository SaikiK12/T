"""R1430's question on closures already read: with every real trade of trade.xyz (Hydromancer's free copy), would R1425's orders have been served, and does the gain hold?"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(ROOT),str(ROOT/"scripts")]
import numpy as np,pandas as pd,glob
from concurrent.futures import ProcessPoolExecutor
import run_resting_fwd as F, check_resting_served as C, run_resting_weekend as rest
from lab import money
U=set(pd.read_csv(ROOT/"experiments/xyzwknd_v1/universe.csv").coin)
P=pd.concat([pd.read_parquet(f) for f in glob.glob(str(ROOT/"data/xyz_4h/*.parquet"))]).drop_duplicates(["coin","t"]); P=P[P.coin.isin(U)&(P.n>0)]
def one(job):
    start,b=job; s=int(pd.Timestamp(start).value//10**6); O=C.orders(P,start,b); out=[]
    if not O: return out
    D=pd.concat([pd.read_parquet(ROOT/f"data/xyz_fills/{pd.Timestamp(start)+pd.Timedelta(days=k):%Y-%m-%d}.parquet",columns="t coin price size buy taker forced".split()) for k in range(b//6)]); D=D[D.taker]
    for n,side,k,bare,price in O:
        lo=s+(k-1)*F.BAR; z=D[(D.coin==n)&(D.t>=lo)&(D.t<lo+F.BAR)&(D.buy==(side<0))]; usd=z.price*z["size"]; past=side*(z.price/price-1); far=past<-1e-9; mid=usd[far]
        t=z.t[far]; cum=mid.cumsum(); at=lambda v: (t[cum>=v].iloc[0]-lo)/6e4 if (cum>=v).any() else np.nan
        out.append((start,n,side,k,bare,price,mid.sum(),usd[abs(past)<=1e-9].sum(),(mid*z.forced[far]).sum(),at(700.),1e4*(past.min() if len(past) else 0)))
    return out
if __name__=="__main__":
    J=F.closures("2025-12-05","2026-11-06")
    with ProcessPoolExecutor(3) as p: R=[x for r in p.map(one,J) for x in r]
    q=pd.DataFrame(R,columns="start coin side bar bare price beyond atp forced minute deepest".split());
    idx=pd.DatetimeIndex([pd.Timestamp(a) for a,_ in J]); acc=lambda z,c=F.COST: (F.SHARE*(z.bare-c)).groupby(z.start).sum().reindex(idx,fill_value=0.)
    a0,_=F.account(P,J); print("R1425 as frozen, same candles:",rest.line("",a0)); print(rest.line("rebuilt",acc(q)))
    for size in (100,700,2000,7000): z=q[q.beyond>=size]; a=acc(z); print(size,"$ served",len(z),"of",len(q),f"{len(z)/len(q):.0%}",rest.line("",a),"| not served earned",round(q[q.beyond<size].bare.mean()) if len(z)<len(q) else "-", "served earned",round(z.bare.mean()))
    z=q[q.beyond>=700]; a=acc(z); g=money.decide(a.to_numpy()/1e4,.12); print("money rule",g)
    print("by month"); print((acc(z).groupby(idx.to_period("Q")).agg(["mean","size"]).round(0)).T.to_string()); print(q[["beyond","atp","forced","minute","deepest"]].describe().round(1).to_string())
    print("nothing beyond",(q.beyond==0).sum())
