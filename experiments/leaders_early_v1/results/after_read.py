import sys,io,zipfile; sys.path[:0]=["scripts","."]
import numpy as np, run_leaders as R, run_leaders_early as E
names,c,v=E.build(); ks=E.ny_hours(); b=np.full_like(v,np.nan)
for f in sorted(E.RAW.glob("*.zip")):
    n=f.name.split("-1h-")[0]
    if n in E.NOT_COINS: continue
    z=zipfile.ZipFile(f); t=np.loadtxt(io.StringIO(z.read(z.namelist()[0]).decode()),delimiter=",",usecols=(0,5),ndmin=2); h=((t[:,0]-E.START.astype("datetime64[ms]").astype(int))//3600000).astype(int); ok=(h>=0)&(h<E.STOP*24); b[names.index(n),h[ok]]=t[ok,1]
print("After the read of R591 (nothing here was in the rule).")
avg=np.where(b>0,v/np.where(b>0,b,1),np.nan)
for lab,fine in (("fine steps",E.FINE),("every name",None)):
    r=E.books(c,v,0,fine); rows=[];H=[]
    for x in r:
        d=x[0]; e=d*24+ks[d]-1; i=np.array(x[8]+x[9]); s=np.array([1]*3+[-1]*3)
        p=c[i,e:d*24+24].copy()
        for k in range(1,p.shape[1]): p[:,k]=np.where(np.isfinite(p[:,k])&(v[i,e+k]>0),p[:,k],p[:,k-1])
        a=np.where(np.isfinite(avg[i,e+1]),avg[i,e+1],p[:,0]); g=p[:,-1]/a-1; rows.append((d,(s*g).sum()/3,0,g[:3].mean(),-g[3:].mean()))
        H.append([(s*(p[:,k+1]/p[:,k]-1)).sum()/3 for k in range(9)])
    E.show(f"{lab}: bought at the hour's average",rows); g=np.array([q[1] for q in rows]); print(f"   odds {E.odds(g):.2f}")
    H=np.array(H)*1e4; print("   gain hour by hour after 10:00 New York:"," ".join(f"{a:+.0f}" for a in H.mean(0)),"| t of the first hour",round(R.nw(H[:,0]),2))
