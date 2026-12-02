import sys, numpy as np
sys.argv = ['x', 'BTCUSDT']
src = open('/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/m047/fermi.py').read()
exec(src.split("syms = sys.argv")[0])
def split_lag(d, c, hold=72, lag=1):
    b, fu = d.b.to_numpy(), d.fund.to_numpy()
    out, i, n = [], 0, len(b)
    while i < n - 2 * lag - 1:
        if b[i] > c:
            e = i + lag; j = e + 1
            while j < n - lag and j - e < hold and b[j] > 0:
                j += 1
            x = min(j + lag, n - 1)
            out.append((b[e] - b[x], fu[e + 1:x + 1].sum(), x - e))
            i = x + 1
        else:
            i += 1
    return np.array(out)
allt = []
for sym in 'BTCUSDT,ETHUSDT,BNBUSDT,DOGEUSDT,ADAUSDT,SOLUSDT,XRPUSDT,LINKUSDT,LTCUSDT,AVAXUSDT'.split(','):
    d = load(sym); d = d[d.index.year == 2021]
    allt.append(split_lag(d, 0.003))
t = np.vstack(allt)
print('2021 ten coins c 30bp: n', len(t), 'basis leg mean %+.1f bp, funding %+.1f bp, net of 19 bp %+.1f bp, median hours held %d' % (t[:,0].mean()*1e4, t[:,1].mean()*1e4, (t[:,0]+t[:,1]).mean()*1e4-19, np.median(t[:,2])))
print('share of trades held to the 72 h cap:', np.mean(t[:,2] >= 72))
