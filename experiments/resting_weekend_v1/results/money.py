"""The money rule (lab.money.decide) on R1422's and R1423's own frozen rule and unseen week-ends, with several imagined worst losses. usage: python experiments/resting_weekend_v1/results/money.py"""
import sys; sys.path[:0]=["scripts","."]
import glob, pandas as pd, numpy as np
import run_resting_weekend as rest, run_busy_weekend as busy, run_resting_lighter as L, run_late_hours as late
from lab.money import decide
xyz,ask=busy.panel("ask")[:2]; lit=pd.read_parquet("data/lighter_4h/bars.parquet"); days=[f for f in busy.weekends(L.FIRST,L.LAST) if not busy.LEARN[0]<=str(f)<=busy.LEARN[1]]
for n,p,d in (("trade.xyz R1422",xyz,ask),("Lighter R1423",lit,days)):
    q=rest.fills(rest.panel(p,d)); x=rest.account(q,d); x=pd.Series(np.asarray(x,float))
    print(n,len(x),f"mean {x.mean():+.1f} t {x.mean()/x.std()*len(x)**.5:+.2f} worst {x.min():+.0f}")
    for w in (.03,.06,.12): m=decide(x/1e4,w); print("   imagined worst",w,{k:(round(float(v),3) if not isinstance(v,(bool,str)) else v) for k,v in m.items()})
