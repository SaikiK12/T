"""False alarms and power of the frozen decision, on simulated paired differences run through decide()."""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
import numpy as np, pandas as pd
from scripts import run_carry_band as r
rng=np.random.default_rng(11); N=int(sys.argv[1])
d1=pd.date_range('2026-02-15','2026-09-29'); d2=pd.date_range('2022-07-01','2026-09-29')
def sim(e1,e2,sd1=20.,sd2=5.,share=.15):
    """bp a day; daily t(5) noise with ac -0.2 is ignored; `share` of the variance is a shock common to a calendar month"""
    out={}
    for ds,names,e,sd in ((d1,r.KRAKEN,e1,sd1),(d2,r.GENERAL,e2,sd2)):
        mon=ds.year*12+ds.month; u=np.unique(mon); shock=pd.Series(rng.normal(0,1,len(u)),index=u).loc[mon].to_numpy()*np.sqrt(share)
        com=rng.standard_t(5,len(ds))/np.sqrt(5/3)*np.sqrt(1-share); x=(e+sd*(shock*np.sqrt(1/15)+com))/1e4
        z=np.zeros(len(ds)); one=pd.DataFrame({'date':ds,'fixed_net_2x':z,'band_net_2x':x})
        for p in names: out['+'.join(p)]=one
    return r.decide(out)
for e1,e2 in ((0,0),(3.2,1.0),(3.2,.5),(1.6,.5),(1.6,.25),(3.2,0),(0,.5)):
    v=[sim(e1,e2) for _ in range(N)]; vs=[x['verdict'] for x in v]
    print(f"effect Kraken {e1} other {e2}: PASS {vs.count('PASS')/N:.2f} HARM {vs.count('HARM')/N:.2f} | T1 t>=2 {np.mean([x['T1_kraken']['nw_t']>=2 for x in v]):.2f} T2 t>=2 {np.mean([x['T2_general']['nw_t']>=2 for x in v]):.2f}",flush=True)
