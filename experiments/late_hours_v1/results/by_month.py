"""Description only, week-ends already read: the rule of run_late_hours.py on R462's 76 contracts, by month, December 2025 to November 2026. python experiments/late_hours_v1/results/by_month.py"""
import sys; sys.path[:0]=["scripts","."]
import run_late_hours as r, numpy as np, pandas as pd
import run_xyzwinter as x
r.LAST="2026-11-06"; days=x.days("2025-12-05","2026-04-24")+x.days("2026-05-01","2026-11-06")
w=pd.read_parquet(r.DATA/"winter.parquet"); l=r.listed(); p=pd.concat([w[w.t<l.t.min()],l]); d=r.moves(p,days); k=r.trades(r.table(d,d)); wk=r.weeks(k); n=k.groupby("friday").size()
print("R462's 76, same rule, before costs, week-ends already read, by month:"); 
m=wk.groupby(wk.index.to_period("M")); print(pd.DataFrame({"weekends":m.size(),"mean":m.mean().round(1),"trades":n.groupby(n.index.to_period("M")).sum(),"abs_rel":k.groupby(k.friday.dt.to_period("M")).rel.apply(lambda v:v.abs().median()).round(0)}).to_string())
a,b=wk["2026-05-01":"2026-09-11"],wk["2026-09-18":]; print("May to 11 Sept %.1f (%d); from 18 Sept %.1f (%d), difference %.1f error %.1f"%(a.mean(),len(a),b.mean(),len(b),b.mean()-a.mean(),(a.var()/len(a)+b.var()/len(b))**.5)); print("winter",round(wk[:"2026-04-24"].mean(),1),len(wk[:"2026-04-24"]))
t=np.arange(len(wk)); c=np.polyfit(t,wk,1,cov=True); print("straight line per ten week-ends %.1f error %.1f"%(10*c[0][0],10*c[1][0,0]**.5))
