"""Deribit perpetual funding rule, read from the held hourly prints (data/deribit_perps/funding), to 2026-11-18.

The question: does Deribit's funding pin at an interest level (Binance's 0.01% per 8 h = 1.25e-5 an hour) the way
Binance's does, or at another value? Deribit's own pages refuse automated fetches (HTTP 403, 2026-12-08 and 12-09);
a search summary describes a damper "Maximum (0.025%, Premium Rate) + Minimum (-0.025%, Premium Rate)", which would
put every hour whose premium stays inside the band at exactly zero. Rows from 2026-11-19 on are never loaded (the
forward lanes' window): the parquet filter drops them at read time. Prints; writes nothing.
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FUND = ROOT / "data" / "deribit_perps" / "funding"
CUT = "2026-11-19"
LEVEL = 1e-4 / 8


def load(cut=CUT):
    cut_ms = int(pd.Timestamp(cut, tz="UTC").timestamp() * 1000)
    rows = []
    for f in sorted(glob.glob(str(FUND / "*.parquet"))):
        d = pd.read_parquet(f, columns=["t", "rate"], filters=[("t", "<", cut_ms)])
        d["c"] = Path(f).stem
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    d = d[np.isfinite(d.rate)]
    d["ts"] = pd.to_datetime(d.t, unit="ms", utc=True)
    return d


def share(r, v, tol):
    return float((np.abs(r - v) <= tol).mean() * 100)


def main():
    d = load()
    print(f"{d.c.nunique()} contracts, {len(d):,} hourly prints, {d.ts.min()} .. {d.ts.max()}")
    for name, s in [("all", d), ("BTC", d[d.c == "BTC"]), ("ETH", d[d.c == "ETH"])]:
        r = s.rate.to_numpy()
        print(f"{name}: n {len(r):,}; exactly 0 {share(r, 0, 0):.2f}%; |r| <= 1e-9 {share(r, 0, 1e-9):.2f}%; "
              f"within 1e-9 of 1.25e-5 {share(r, LEVEL, 1e-9):.3f}%; within 1e-7 {share(r, LEVEL, 1e-7):.3f}%; "
              f"median {np.median(r):.2e}; max |r| {np.abs(r).max():.2e}")
    h, _ = np.histogram(d.rate.to_numpy(), bins=np.arange(0, 3.01e-5, 1e-6))
    print("prints per 1e-6 bin from 0 to 3e-5:", h.tolist())
    z = d.assign(zero=d.rate == 0).groupby(d.ts.dt.year).zero.mean() * 100
    print("share of exact zeros by year (%):", z.round(2).to_dict())
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_kraken_funding_rule import mass_points
    mp = mass_points(d)
    print(f"repeated values >= 2% of a contract's prints (not 0): {len(mp)} on {mp.c.nunique()} contracts")
    if len(mp):
        print(mp.to_string(index=False))


if __name__ == "__main__":
    main()
