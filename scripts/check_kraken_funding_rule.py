"""Kraken perpetual funding rule, read from the held hourly prints (data/kraken_hist/open/funding, to 2026-11-18).

Two checks of the rule behind the design-gap books (docs/reviews/kraken_funding_check_20261208.md):
1. Interest term: a venue whose funding is premium + clamp(interest - premium) pins at the interest rate whenever the
   premium is small (Binance: 0.01% per 8 h). Kraken's prints are binned around 0.01%/8h per hour (1.25e-5); a pin
   shows as a spike, its absence as a smooth histogram.
2. The cap: the prints exactly at +-0.25% and +-0.5% an hour, by month, and the first and last of each.
Reads only data/kraken_hist/open (never reserved/). Prints; writes nothing.

usage: python scripts/check_kraken_funding_rule.py
"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FUND = ROOT / "data" / "kraken_hist" / "open" / "funding"


def load():
    rows = []
    for f in sorted(glob.glob(str(FUND / "PF_*.parquet"))):
        d = pd.read_parquet(f, columns=["t", "rate"])
        d["c"] = Path(f).stem
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    d = d[np.isfinite(d.rate)]
    d["ts"] = pd.to_datetime(d.t, unit="ms", utc=True)
    return d


def main():
    d = load()
    r = d.rate.to_numpy(float)
    print(f"prints {len(r)}, contracts {d.c.nunique()}, {d.ts.min()} .. {d.ts.max()}")
    lvl = 1e-4 / 8
    print(f"share within 1e-9 of 1.25e-5: {np.mean(np.abs(r - lvl) < 1e-9) * 100:.3f}%; within 1e-7: "
          f"{np.mean(np.abs(r - lvl) < 1e-7) * 100:.2f}%; exactly 0: {np.mean(r == 0) * 100:.3f}%")
    h, b = np.histogram(r, np.linspace(0, 3e-5, 31))
    print("counts per 1e-6 bin from 0 to 3e-5:", h.tolist())
    for k in ("PF_XBTUSD", "PF_ETHUSD"):
        x = d[d.c == k].rate
        print(f"{k}: median {x.median():.2e} per hour; share within 1e-7 of 1.25e-5: "
              f"{(x.sub(lvl).abs() < 1e-7).mean() * 100:.2f}%")
    d["cap25"] = d.rate.abs().sub(0.0025).abs() < 1e-12
    d["cap50"] = d.rate.abs().sub(0.005).abs() < 1e-12
    m = d.groupby(d.ts.dt.strftime("%Y-%m")).agg(prints=("rate", "size"), at_025=("cap25", "sum"),
                                                  at_050=("cap50", "sum"))
    print(m.to_string())
    a, c = d[d.cap25], d[d.cap50]
    print(f"last +-0.25% print {a.ts.max()}; first +-0.5% print {c.ts.min()}; "
          f"+-0.5% prints before 2026-06-01: {int((c.ts < '2026-06-01').sum())} on {sorted(c[c.ts < '2026-06-01'].c.unique())}")


if __name__ == "__main__":
    main()
