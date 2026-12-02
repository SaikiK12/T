import sys
sys.argv = ['x', 'BTCUSDT']
exec(open('/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/m047/fermi.py').read().split("syms = sys.argv")[0])
src = open('/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/m047/fermi.py').read()
exec(src[src.index('def trades_lag'):src.index("print('--- with")])
import numpy as np, pandas as pd
syms = 'BTCUSDT,ETHUSDT,BNBUSDT,DOGEUSDT,ADAUSDT,SOLUSDT,XRPUSDT,LINKUSDT,LTCUSDT,AVAXUSDT'.split(',')
tab = {}
for sym in syms:
    d = load(sym)
    for y in (2021, 2022, 2023):
        dy = d[d.index.year == y]
        t = trades_lag(dy, 0.003, 0.0019)
        r = tab.setdefault(y, [0, 0.0, 0])
        r[0] += len(t); r[1] += t.sum(); r[2] += int((t > 0).sum())
for y, (n, s, w) in tab.items():
    print(y, 'trades', n, 'mean bp %+.1f' % (s / n * 1e4 if n else 0), 'hit %.2f' % (w / n if n else 0), 'sum over 10 coins %+.1f%%' % (s * 100))
