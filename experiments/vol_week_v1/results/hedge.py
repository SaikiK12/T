"""On weeks already read (R595): does the coin's own perpetual take risk out of the volatility contract? Descriptive, for the design of a later page; one hedge ratio, fixed before the look:
beta = slope of the index's hourly change of log on the coin's over the 90 days before each leg, held through the leg, coin sold with the volatility and bought with it; 0.3 bp a side for the coin (Lighter), its payments left out (they cancel between the two legs)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_week as W  # noqa: E402

H = pd.Timedelta(hours=1)
t = lambda x: W.M.nw(x.to_numpy(), 2)
q = pd.date_range(W.FIRST, W.LAST, freq="7D") + 9 * H


def line(lab, g):
    n = g - 4 * W.SIDE
    c = n.cumsum()
    print(f"  {lab:12s} before costs {1e4 * g.mean():+.0f} (t {t(g):+.2f}), after {1e4 * n.mean():+.0f} (t {t(n):+.2f}), 2026 {1e4 * n['2026':].mean():+.0f}; deviation {1e4 * n.std():.0f}, worst week {1e4 * n.min():.0f}, largest fall of the sum {1e4 * (c.cummax() - c).max():.0f}")


bare, covered = [], []
for name, coin in (("BVIV", "BTC"), ("EVIV", "ETH")):
    x = W.load(name)
    k = pd.read_parquet(ROOT / f"data/klines_1h/{coin}USDT.parquet")
    p = np.log(pd.Series(k.close.to_numpy(float), pd.to_datetime(k.t, unit="ms") + H))                          # stamped at the close
    i = np.log(x["index"].resample("1h").last()).diff().reindex(p.index)
    i = i.where(i.abs() < .15)                                                                                  # a wrong print of the index is no move
    r = p.diff()
    g = W.weeks(x)
    legs, betas = [], []
    for a, side in ((q, -1), (q + 48 * H, 1)):
        b = pd.Series([np.polyfit(*pd.concat([r[s - 90 * 24 * H:s], i[s - 90 * 24 * H:s]], axis=1).dropna().to_numpy().T, 1)[0] if i[s - 90 * 24 * H:s].count() > 500 else np.nan for s in a], g.index)
        move = np.expm1(p.reindex(a + 48 * H).to_numpy() - p.reindex(a).to_numpy())
        legs.append(-side * b * move - 2 * 3e-5 * b.abs())                                                     # volatility sold (-1): the coin is sold b times, b being negative
        betas.append(b)
    h = legs[0] + legs[1]
    own = g.sum(axis=1, min_count=2)
    ok = own.notna() & h.notna()
    print(f"{name}: {ok.sum()} weeks, beta {pd.concat(betas).median():.2f} (quarters {pd.concat(betas).quantile(.25):.2f} to {pd.concat(betas).quantile(.75):.2f}); correlation of the week's gain with the cover's {np.corrcoef(own[ok], h[ok])[0, 1]:+.2f}; the cover alone {1e4 * h[ok].mean():+.0f} bp a week (error {1e4 * h[ok].std() / ok.sum() ** .5:.0f})")
    line("bare", own[ok])
    line("covered", (own + h)[ok])
    bare.append(own.where(ok))
    covered.append((own + h).where(ok))
print("both, half each")
line("bare", pd.concat(bare, axis=1).mean(axis=1).dropna())
line("covered", pd.concat(covered, axis=1).mean(axis=1).dropna())
