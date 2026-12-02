import numpy as np, pandas as pd
D='/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/kappa/'
a=int(pd.Timestamp('2023-01-01',tz='UTC').value//1e6); b=int(pd.Timestamp('2024-01-01',tz='UTC').value//1e6)
q=lambda s: s.quantile([.01,.1,.5,.9,.99]).round(4).tolist()
for c in ('BTC','ETH'):
    d=pd.read_parquet(D+f'feat_{c}.parquet'); d=d[(d.t>=a)&(d.t<b)]
    print('=====',c,len(d),'hours of 2023 (features only)')
    print('lambda bp per $1M  q01..q99', q(d.lam*1e6*1e4))
    print('gex1 $M per 1%     ', q(d.gex1/1e6), ' share<0', round((d.gex1<0).mean(),3))
    print('kappa              ', q(d.kappa), ' share kappa>0.1', round((d.kappa>0.1).mean(),4), ' >0.05', round((d.kappa>0.05).mean(),4))
    print('|D_usd| $M         ', q(d.D_usd.abs()/1e6))
    print('|D_usd|/qv         ', q(d.D_usd.abs()/d.qv))
    print('|Z| bp             ', q(d.Z.abs()*1e4))
    print('|impulse-Z| bp     ', q((d.impulse-d.Z).abs()*1e4))
    print('sd hourly r bp     ', round(d.r.std()*1e4,1))
    print('dropped share med  ', round(d.dropped_share.median(),4), ' traded no delta share', round(d.traded_nodelta.sum()/d.traded.sum(),4))
    # time-flow identity: expected hedge flow per hour = sigma^2 * S * G (coins/yr) -> $ per hour
    sig=0.5; tf=sig**2*d.S*d.G*d.S/8766
    print('time flow $M/h (sigma .5)', q(tf/1e6))
