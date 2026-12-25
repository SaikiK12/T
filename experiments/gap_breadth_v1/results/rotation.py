"""Pilot, on days already seen (owner 2026-12-25: rotate to the pair with the best month, but when?): all the money in the best carry pair, by look, rhythm and band."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
r=pd.read_csv("experiments/gap_breadth_v1/results/pair_daily_net_1x.csv"); r.index=pd.to_datetime(r.iloc[:,0]); r=r.iloc[:,1:]
print({c:(str(r[c].first_valid_index().date()),str(r[c].last_valid_index().date()),round(1e4*r[c].mean(),2)) for c in r})
CASH=1.21e-4
def play(p,look,every,band,sw=.0035,cash=True,lag=1,start=None):
    """each `every` days: the book with the best sum over `look` days; move only if it leads the held one by more than `band`; one day late."""
    s=p.rolling(look,min_periods=look).sum().shift(lag); held=None; out=[]; moves=0
    for i,(t,row) in enumerate(p.iterrows()):
        c=0.
        a=s.loc[t][row.notna()].dropna()
        if len(a)>=2 and i%every==0:
            best=a.idxmax(); 
            if cash and a[best]<look*CASH: best="cash"
            cur=(look*CASH if held=="cash" else a.get(held,-9)) if held is not None else -9
            new=look*CASH if best=="cash" else a[best]
            if best!=held and new-cur>band: c=(sw/2 if "cash" in (best,held) or held is None else sw); held=best; moves+=1
        if held is not None: out.append((t,(CASH if held=="cash" else row.get(held) if row.notna().get(held,False) else 0.)-c))
    d=pd.Series(dict(out)); return d if start is None else d[start:],moves
def show(lab,d,mv,base):
    b=base.reindex(d.index); x=(d-b); w=x.resample("W").sum(); t=w.mean()/w.std()*len(w)**.5; m=2000*d.resample("MS").sum()
    print("%-44s %.2f €/day (equal %.2f; diff t %+.1f)  worst month %+5.0f  months>0 %3.0f%%  deepest fall %4.0f €  moves a year %.1f"%(lab,2000*d.mean(),2000*b.mean(),t,m.min(),100*(m>0).mean(),2000*(d.cumsum()-d.cumsum().cummax()).min(),mv/len(d)*365))
hl=[c for c in r if "yperliquid" in c.lower() or c.lower().endswith("hl")]; print(hl)
for name,cols in (("ALL TWELVE",list(r)),("THE THREE WITH HYPERLIQUID",hl)):
    p=r[cols].dropna(how="all"); p=p[p.notna().sum(1)>=2]; base=p.mean(axis=1); print("\n"+name,len(cols),p.index[0].date(),p.index[-1].date())
    for look,every,band in ((30,30,0),(30,30,.0035),(90,30,0),(90,30,.0035),(90,7,.0035),(180,30,.0035),(30,7,.0035),(7,7,0)):
        d,mv=play(p,look,every,band); show("look %d days, check every %d, band %.0f bp"%(look,every,1e4*band),d,mv,base)
    d,mv=play(p,90,30,.0035); 
    for y in sorted(set(d.index.year)): print("   ",y,"rotation %.2f, equal %.2f €/day; "%(2000*d[str(y)].mean(),2000*base[d.index][str(y)].mean())+", ".join("%s %.2f"%(c,2000*p[c][d.index][str(y)].mean()) for c in cols if len(cols)<5))
