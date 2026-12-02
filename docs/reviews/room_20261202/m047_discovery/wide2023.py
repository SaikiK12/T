import json, sys, numpy as np, pandas as pd
src = open('/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/m047/fermi.py').read()
exec(src.split("syms = sys.argv")[0].replace("A, B = pd.Timestamp('2021-01-01'), pd.Timestamp('2024-01-01')", "A, B = pd.Timestamp('2022-01-01'), pd.Timestamp('2024-01-01')"))
exec(src[src.index('def trades_lag'):src.index("print('--- with")])
pairs = json.load(open('/home/user/T/data/spot_pairs.json'))
res = {2022: [], 2023: []}; per = []
for perp, v in pairs.items():
    spot = v['spot'] if isinstance(v, dict) else v
    if spot != perp:
        continue                          # keep same-symbol pairs only (simple loader)
    try:
        d = load(perp)
    except Exception:
        continue
    for y in (2022, 2023):
        dy = d[d.index.year == y]
        if len(dy) < 2000:
            continue
        t = trades_lag(dy, 0.003, 0.0019)
        res[y].extend(t.tolist())
        if y == 2023 and len(t):
            per.append((perp, len(t), t.mean() * 1e4, np.median(dy.quote_volume_p) / 1e6))
for y, t in res.items():
    t = np.array(t)
    print(y, 'coins-years traded', 'trades', len(t), 'mean bp %+.1f' % (t.mean() * 1e4 if len(t) else 0), 'median %+.1f' % (np.median(t) * 1e4 if len(t) else 0), 'hit %.2f' % (np.mean(t > 0) if len(t) else 0))
per.sort(key=lambda x: -x[1])
print('2023 top coins by trades (perp, n, mean bp, median hourly perp $M):')
for p in per[:15]:
    print('  ', p[0], p[1], '%+.1f' % p[2], '%.2f' % p[3])
print('coins with any 2023 trade:', len(per))
