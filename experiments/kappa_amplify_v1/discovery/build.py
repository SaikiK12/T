import sys, time
sys.path.insert(0, '/home/user/T')
import numpy as np, pandas as pd
from scripts import kappa_flow as K
from scripts.run_dealerflow import load_flow
OUT = '/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/kappa/'
t0 = int(pd.Timestamp('2022-02-01', tz='UTC').value // 1_000_000)
t1 = int(pd.Timestamp('2026-10-01', tz='UTC').value // 1_000_000)   # perp klines end 2026-09-30
for cur, sym in (('BTC', 'BTCUSDT'), ('ETH', 'ETHUSDT')):
    s = time.time()
    fl = load_flow(cur)
    perp = K.perp_hourly(pd.read_parquet(f'data/klines_1h/{sym}.parquet'))
    feat = K.hourly_features(fl, perp.set_index('t').S, t0, t1)
    d = K.assemble(feat, perp, K.kyle_lambda(perp))
    d.to_parquet(OUT + f'feat_{cur}.parquet')
    print(cur, len(d), round(time.time() - s), 's')
