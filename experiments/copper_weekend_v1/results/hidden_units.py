"""In rounds already closed, one unit (coin, pair, market) far better than chance while the sum says nothing? results/ of DONE rounds only."""
import csv
import glob
import os
import warnings

import numpy as np
import pandas as pd
from math import lgamma

warnings.filterwarnings("ignore")
try:
    from scipy import stats; sf=lambda t,d:stats.t.sf(t,d)
except Exception:
    def sf(t,d):
        x=np.linspace(t,t+200,400001); c=np.exp(lgamma((d+1)/2)-lgamma(d/2))/np.sqrt(d*np.pi); y=c*(1+x*x/d)**(-(d+1)/2); return float(np.trapezoid(y,x))
done={}
for r in csv.DictReader(open("registry/rounds.csv")):
    if r["status"]=="DONE": done[r["path"].rstrip("/")]=(r["id"],r["verdict"])
UNIT={"coin","symbol","pair","market","name","asset","ticker","contract","series","code","isin","base","underlying"}
VAL=("net","gross","pnl","ret","gain","back","g_x1","g_x2","g_1h","r_net","bp","y","pay","edge","fade","excess")
out=[]
for path,(rid,v) in done.items():
    for f in glob.glob(path+"/results/*.csv")+glob.glob(path+"/results/*.csv.gz"):
        if os.path.getsize(f)>40e6: continue
        try: d=pd.read_csv(f,low_memory=False)
        except Exception: continue
        if len(d)<40: continue
        us=[c for c in d.columns if c.lower() in UNIT]
        vs=[c for c in d.columns if any(k==c.lower() or c.lower().startswith(k+"_") or c.lower().endswith("_"+k) for k in VAL) and pd.api.types.is_numeric_dtype(d[c])]
        for u in us[:1]:
            for c in vs[:6]:
                x=d[[u,c]].dropna(); g=x.groupby(u)[c].agg(["size","mean","std"]); g=g[(g["size"]>=10)&(g["std"]>0)]
                if len(g)<3: continue
                t=g["mean"]/g["std"]*g["size"]**.5; pool=x[c].mean()/x[c].std()*len(x)**.5
                k=t.abs().idxmax(); p=min(1,2*sf(abs(t[k]),g["size"][k]-1)*len(g))
                if abs(pool)<2.5 and p<.02: out.append((p,rid,v,os.path.basename(f),c,k,int(g["size"][k]),g["mean"][k],t[k],len(g),pool,path))
out.sort(); seen=set()
for o in out:
    if (o[1],o[5],o[4]) in seen: continue
    seen.add((o[1],o[5],o[4])); print(f"p {o[0]:.1e} {o[1]} {o[2]} {o[3]}:{o[4]} {o[5]} n {o[6]} mean {o[7]:+.3g} t {o[8]:+.1f} of {o[9]} units, all together t {o[10]:+.1f}  {o[11]}")
print(len(done),"closed rounds")
