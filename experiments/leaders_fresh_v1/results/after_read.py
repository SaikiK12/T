import sys; sys.path[:0]=["/home/user/T/scripts","/home/user/T"]
import numpy as np, run_leaders as R
from pathlib import Path
C=Path("/tmp/claude-0/s/502728273239/scratchpad/dyn")
files=sorted((R.ROOT/"data/klines_1h").glob("*.parquet"))+sorted((R.ROOT/"data/klines_1h_fresh").glob("*.parquet")); nm=[f.stem for f in {f.stem:f for f in files[::-1]}.values()]
print("After the read of R590, on the 50 names already read by R300 (nothing here was in the rule).")
r=R.books(C,["1-50"])["1-50"]; days=len(r)
v=np.load(C/"dyn_volume.npy",mmap_mode="r"); ks=R.ny_hours()
P=[]
for x in r:
    d=x[0]; e=d*24+ks[d]-1; s=np.nan_to_num(np.array(v[:,max(R.FIRST*24,e-719):e+1],float)).sum(1); s[np.array(v[:,e])<=0]=-1
    rk=(-s).argsort(kind="stable").argsort(kind="stable")
    for j,(i,g) in enumerate(zip(x[8]+x[9],x[10])): P.append((d,i,rk[i],g,j<3))
P=np.array(P,float); w=1e4/3/days
for a,b in ((0,10),(10,25),(25,40),(40,50)):
    m=(P[:,2]>=a)&(P[:,2]<b); print(f"picks ranked {a+1}-{b}: {m.sum()} positions, mean gain {1e4*P[m,3].mean():+.1f} bp a position (error {1e4*P[m,3].std()/m.sum()**.5:.1f}), they make {w*P[m,3].sum():+.1f} of the {w*P[:,3].sum():+.1f} bp a day")
far=np.abs(P[:,3])>=.5; print(f"positions that moved by half or more: {far.sum()} make {w*P[far,3].sum():+.1f} bp a day; without them {w*P[~far,3].sum():+.1f}")
by=np.bincount(P[:,1].astype(int),P[:,3],len(nm))*w; o=np.argsort(-np.abs(by))[:12]; print("largest names:",", ".join(f"{nm[i]} {by[i]:+.1f}" for i in o),"| names picked",int((np.bincount(P[:,1].astype(int))>0).sum()))
o=np.argsort(-by); print(f"without the 5 best names: {by.sum()-by[o[:5]].sum():+.1f}, without the 10 best {by.sum()-by[o[:10]].sum():+.1f}; without the 5 worst {by.sum()-by[o[-5:]].sum():+.1f}")
for lab,g in (("1-25",(0,25)),("26-50",(25,50))):
    R.GROUPS[lab]=g
R.LEAST=20
b=R.books(C,["1-25","26-50","51-100","101-150"])
for k in("1-25","26-50"): R.say(k,b[k])
