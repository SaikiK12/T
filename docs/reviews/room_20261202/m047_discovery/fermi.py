"""M047 / HMRW convergence Fermi, DISCOVERY ONLY (2021-01..2023-12): perp-spot basis on Binance from hourly closes,
entries when basis > c (short perp, long spot), exit when basis <= 0 or after 72 h; funding collected while open."""
import sys, numpy as np, pandas as pd
R = '/home/user/T/data/'
A, B = pd.Timestamp('2021-01-01'), pd.Timestamp('2024-01-01')
def load(sym):
    p = pd.read_parquet(R + f'klines_1h/{sym}.parquet', columns=['t', 'close', 'quote_volume'])
    s = pd.read_parquet(R + f'spot_1h/{sym}.parquet', columns=['t', 'close', 'quote_volume'])
    f = pd.read_parquet(R + f'fundingRate/{sym}.parquet', columns=['t', 'rate'])
    d = p.merge(s, on='t', suffixes=('_p', '_s'))
    d['ts'] = pd.to_datetime(d.t, unit='ms') + pd.Timedelta(hours=1)        # close time
    d = d[(d.ts >= A) & (d.ts < B)].set_index('ts')
    d['b'] = d.close_p / d.close_s - 1
    f['ts'] = pd.to_datetime((f.t // 3_600_000) * 3_600_000, unit='ms')
    d['fund'] = f.set_index('ts').rate.groupby(level=0).sum().reindex(d.index).fillna(0.0)   # paid at that instant
    return d
def trades(d, c, cost, hold=72):
    b, fu = d.b.to_numpy(), d.fund.to_numpy()
    out, i, n = [], 0, len(b)
    while i < n:
        if b[i] > c:
            j = i + 1
            while j < n and j - i < hold and b[j] > 0:
                j += 1
            j = min(j, n - 1)
            out.append((b[i] - b[j]) + fu[i + 1:j + 1].sum() - cost)
            i = j + 1
        else:
            i += 1
    return np.array(out)
syms = sys.argv[1].split(',')
for sym in syms:
    try:
        d = load(sym)
    except Exception as e:
        print(sym, 'skip', e); continue
    q = d.b.quantile([.5, .9, .99]).to_numpy() * 1e4
    line = f'{sym}: hours {len(d)}, basis bp median {q[0]:+.1f} p90 {q[1]:+.1f} p99 {q[2]:+.1f}, share > 20bp {np.mean(d.b > .002):.3f}'
    for c, cost in ((0.002, 0.0019), (0.003, 0.0019), (0.005, 0.0030)):
        t = trades(d, c, cost)
        if len(t):
            line += f' | c {c*1e4:.0f}bp cost {cost*1e4:.0f}: n {len(t)}, mean {t.mean()*1e4:+.1f} bp, sum {t.sum()*100:+.1f}%'
    print(line)

def trades_lag(d, c, cost, hold=72, lag=1):
    """Signal at close i; enter at close i+lag; exit signal at close j (basis <= 0 or held 72 h); exit at close j+lag."""
    b, fu = d.b.to_numpy(), d.fund.to_numpy()
    out, i, n = [], 0, len(b)
    while i < n - 2 * lag - 1:
        if b[i] > c:
            e = i + lag
            j = e + 1
            while j < n - lag and j - e < hold and b[j] > 0:
                j += 1
            x = min(j + lag, n - 1)
            out.append((b[e] - b[x]) + fu[e + 1:x + 1].sum() - cost)
            i = x + 1
        else:
            i += 1
    return np.array(out)

print('--- with one-hour lag on entry and exit')
for sym in syms:
    d = load(sym)
    line = f'{sym}:'
    for c, cost in ((0.002, 0.0019), (0.003, 0.0019), (0.005, 0.0030)):
        t = trades_lag(d, c, cost)
        if len(t):
            line += f' | c {c*1e4:.0f} cost {cost*1e4:.0f}: n {len(t)}, mean {t.mean()*1e4:+.1f} bp (hit {np.mean(t>0):.2f}), sum {t.sum()*100:+.1f}%'
    print(line)
