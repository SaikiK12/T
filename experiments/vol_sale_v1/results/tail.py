"""What a week can cost: the same sale on the Fridays of 2021 to November 2024, when these options did not trade here. The volatility sold is assumed: the forecast of the last day, week and month (scripts/run_vol_sale.py `expected`), so the mean says nothing about the premium; only the bad weeks matter."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "experiments/vol_sale_v1/results"), str(ROOT)]
import run_vol_sale as M

for c in ("SOL", "XRP", "BTC", "ETH"):
    S, F_t, F_r = M.prices(c)
    x = pd.read_parquet(ROOT / f"data/klines_1h/{c}USDT.parquet")
    k = ((x.t.to_numpy() - M.T0) // M.HOUR + 1).astype(int)
    hi, lo = np.full(len(S), np.nan), np.full(len(S), np.nan)
    ok = (k >= 0) & (k < len(S))
    hi[k[ok]], lo[k[ok]] = x.high.to_numpy()[ok], x.low.to_numpy()[ok]
    out = []
    for D in pd.date_range("2021-07-02", "2026-09-18", freq="W-FRI"):
        d = int(D.value // 10 ** 6)
        te, E = d + 9 * M.HOUR, d + 176 * M.HOUR
        a, b = (te - M.T0) // M.HOUR, (E - M.T0) // M.HOUR
        if not np.isfinite(S[a:b + 1]).all():
            continue
        iv = M.expected(S, te)
        w = M.V.straddle(S, S[a], iv, 0., 1, F_t, F_r, te, E, M.T0)
        out.append((f"{D:%Y-%m-%d}", 1e4 * (w["net"] + w["opt_fee"] + w["hedge_fee"] + w["delivery"]) / w["S0"], iv, w["ST"] / w["S0"] - 1, hi[a + 1:b + 1].max() / S[a] - 1, lo[a + 1:b + 1].min() / S[a] - 1, np.abs(np.diff(np.log(S[a:b + 1]))).max()))
    o = pd.DataFrame(out, columns="friday gain iv end high low hour".split())
    for lab, z in (("before December 2024", o[o.friday < "2024-12"]), ("since", o[o.friday >= "2024-12"])):
        s = z.sort_values("gain")
        print(f"{c} {lab:20s} {len(z)} weeks, mean {z.gain.mean():+.0f}, deviation {z.gain.std():.0f}; worst: " + "; ".join(f"{r.friday} {r.gain:+.0f} (sold {r.iv:.0f}, largest hour {r.hour:.0%}, range {r.low:+.0%} to {r.high:+.0%})" for r in s.head(4).itertuples()))
