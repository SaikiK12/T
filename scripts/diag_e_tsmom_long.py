"""Post-run diagnostics for e_tsmom_long (R800). Written after the frozen run; they cannot change its verdict.

  - W1 sub-periods: 2013-2014 (BTC single-source until 2014-09-16), 2015-2019, 2016-2019;
  - source swap: BTC from Coinbase (2015-07 on) instead of Bitstamp, 2016-2019;
  - alts only (BTC and ETH out: leave-two-coins-out), W1 and W2;
  - circular block bootstrap (30-day blocks, 2,000 draws, seed 20261222) of the alpha against VTBH at 2x.
Writes experiments/e_tsmom_long/results/diagnostics.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab.e_tsmom import book, coin_inputs, eligible, nw_ols_alpha, raw_weights  # noqa: E402
import run_e_tsmom_long as run  # noqa: E402


def block_boot(x, y, block=30, reps=2000, seed=20261222):
    rng = np.random.default_rng(seed)
    n = len(x)
    k = int(np.ceil(n / block))
    out = np.empty(reps)
    for j in range(reps):
        starts = rng.integers(0, n, k)
        idx = ((starts[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]
        out[j] = nw_ols_alpha(x[idx], y[idx], 0)[0]
    return out


def series(close, coins, cost):
    r, sig, v = coin_inputs(close[coins])
    el = eligible(r, sig, v)
    p = book(r, raw_weights(sig, v, "BLEND_LF"), el, cost)
    c = book(r, raw_weights(sig, v, "VTBH_LF"), el, cost)
    return p, c


def row(name, p, c, lo, hi, boot=False):
    m = (p.index >= lo) & (p.index <= hi) & (p["n"] > 0)
    x, y = p.loc[m, "net"].values, c.loc[m, "net"].values
    a, t, b = nw_ols_alpha(x, y, run.LAG)
    out = {"diag": name, "first": str(p.index[m].min().date()), "last": str(p.index[m].max().date()),
           "days": int(m.sum()), "P_net_bp": 1e4 * x.mean(), "VTBH_net_bp": 1e4 * y.mean(), "alpha_bp": 1e4 * a,
           "alpha_nw_t": t, "beta": b}
    if boot:
        bs = block_boot(x, y)
        out.update(boot_lo95_bp=1e4 * np.quantile(bs, 0.025), boot_hi95_bp=1e4 * np.quantile(bs, 0.975),
                   boot_share_le0=float((bs <= 0).mean()))
    return out


def main():
    close = run.load_closes()
    c2 = run.SPOT_COST["2x"]
    allc = list(run.FILES)
    rows = []
    p, c = series(close, allc, c2)
    rows.append(row("W1 ALL (primary)", p, c, "2013-01-01", "2019-12-31", boot=True))
    rows.append(row("W1 2013-2014 (BTC single-source)", p, c, "2013-01-01", "2014-12-31"))
    rows.append(row("W1 2015-2019", p, c, "2015-01-01", "2019-12-31", boot=True))
    rows.append(row("W1 2016-2019", p, c, "2016-01-01", "2019-12-31"))
    rows.append(row("W2 ALL", p, c, "2021-01-01", "2026-09-30", boot=True))
    cb = pd.read_parquet(run.DATA / "coinbase_BTCUSD.parquet").set_index("day")["close"].astype(float)
    cb.index = pd.to_datetime(cb.index)
    swap = close.copy()
    swap["BTC"] = cb.reindex(swap.index)
    swap.loc[swap.index.year == 2020] = np.nan
    ps, cs = series(swap, allc, c2)
    rows.append(row("W1 2016-2019, BTC from Coinbase", ps, cs, "2016-01-01", "2019-12-31"))
    alts = [x for x in allc if x not in ("BTC", "ETH")]
    pa, ca = series(close, alts, c2)
    rows.append(row("W1 alts only (BTC, ETH out)", pa, ca, "2013-01-01", "2019-12-31", boot=True))
    rows.append(row("W2 alts only (BTC, ETH out)", pa, ca, "2021-01-01", "2026-09-30"))
    df = pd.DataFrame(rows)
    df.to_csv(run.LANE / "results" / "diagnostics.csv", index=False, float_format="%.6g")
    print(df.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
