"""The six ways of sharing the money of the week-end book looked at on 2026-12-25, on week-ends already read: python experiments/weekend_size_fwd/results/ways.py"""
import sys; sys.path[:0]=[".","scripts"]
import numpy as np, pandas as pd, run_xyzwinter as W
e=pd.read_csv("experiments/xyzwknd_v1/results/events.csv").dropna(subset=["W","c_x1"]); e["friday"]=pd.to_datetime(e.F); e["after"]=e.s*0-np.sign(e.W)*0+e.s*e.c_x1
w=W.moves(pd.read_parquet("data/xyz_4h/winter.parquet"),W.days("2025-12-05","2026-04-24"))
C=7.85
def prep(d):
    d=d.copy(); d["rel"]=d.move-d.groupby("friday").move.transform("median"); d["gain"]=-np.sign(d.rel)*d.after; d["size"]=d.rel.abs(); return d[d.groupby("friday").move.transform("size")>=5]
S={"A May-Sep":prep(e[e["sample"]=="A"].rename(columns={"W":"move"})),"B Oct-Nov":prep(e[e["sample"]=="B"].rename(columns={"W":"move"})),"winter":prep(w)}
print("\ngain before costs by size of the relative move"); 
for n,d in S.items():
    d["bin"]=pd.cut(d["size"],[0,25,50,75,100,150,250,5000]); print(n,d.groupby("bin",observed=True).gain.agg(["size","mean"]).round(0).astype(int).apply(tuple,axis=1).to_dict())
def bal(d,wt):
    out={}
    for f,g in d.groupby("friday"):
        x=wt(g); r=[]; 
        for sd in (1,-1):
            m=(np.sign(-g.rel)==sd)&(x>0)
            if m.any(): r.append(np.average(g.gain[m],weights=x[m]))
        if len(r)==2: out[f]=np.mean(r)-C
    return pd.Series(out)
R={"50 bp, equal (R530)":lambda g:(g["size"]>=50)*1.,"100 bp, equal":lambda g:(g["size"]>=100)*1.,"150 bp, equal":lambda g:(g["size"]>=150)*1.,"50 bp, by size":lambda g:g["size"].where(g["size"]>=50,0),"50 bp, by size capped at 200":lambda g:g["size"].clip(upper=200).where(g["size"]>=50,0),"top quarter each side":lambda g:(g["size"]>=g["size"].quantile(.75))*1.}
print("\nnet a week-end, both sides, bp of the gross amount")
for n,f in R.items(): 
    print("%-30s"%n,"  ".join("%s %+5.1f dev %3.0f t %.1f n %d |"%(m,r.mean(),r.std(),r.mean()/r.std()*len(r)**.5,len(r)) for m,d in S.items() for r in [bal(d,f)]),"  names a week-end %.0f"%np.mean([ (f(g)>0).sum() for d in S.values() for _,g in d.groupby("friday")]))
