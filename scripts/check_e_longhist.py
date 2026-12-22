"""Second-source check of data/e_longhist closes on overlapping UTC days (price levels only, no rule statistic).

For every pair of sources of the same coin: overlapping days (2020 excluded, docs/GATES.md reserved sample), the
median, 99th percentile and max of |log(close_a / close_b)|, the share of days above 2%, and the correlation of
daily log returns. Calendar gaps (missing UTC days inside each series) are listed too.

Usage: python scripts/check_e_longhist.py [--out experiments/e_tsmom_long/results/source_check.json]
"""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "e_longhist"
SOURCES = {"BTC": ["bitstamp_BTCUSD", "coinbase_BTCUSD", "yahoo_BTCUSD", "binance_BTCUSDT"],
           "ETH": ["bitstamp_ETHUSD", "coinbase_ETHUSD", "yahoo_ETHUSD", "binance_ETHUSDT"]}


def load(name: str) -> pd.Series:
    df = pd.read_parquet(D / f"{name}.parquet")
    s = df.set_index("day")["close"].astype(float)
    s = s[~s.index.str.startswith("2020")]
    return s[s > 0]


def gaps(name: str) -> dict:
    df = pd.read_parquet(D / f"{name}.parquet")
    days = pd.to_datetime(df["day"])
    full = pd.date_range(days.min(), days.max(), freq="D")
    missing = sorted(set(full.strftime("%Y-%m-%d")) - set(df["day"]))
    return {"first": df["day"].min(), "last": df["day"].max(), "bars": len(df), "missing_days": len(missing),
            "missing_sample": missing[:10]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "experiments" / "e_tsmom_long" / "results" / "source_check.json"))
    a = ap.parse_args()
    out = {"pairs": [], "gaps": {}}
    for coin, names in SOURCES.items():
        ser = {n: load(n) for n in names}
        for n in names:
            out["gaps"][n] = gaps(n)
        for x, y in itertools.combinations(names, 2):
            j = pd.concat([ser[x], ser[y]], axis=1, keys=[x, y]).dropna()
            if len(j) < 30:
                continue
            d = np.abs(np.log(j[x] / j[y]))
            rx, ry = np.log(j[x]).diff(), np.log(j[y]).diff()
            ok = rx.notna() & ry.notna()
            out["pairs"].append({"coin": coin, "a": x, "b": y, "days": int(len(j)), "first": j.index.min(),
                                 "last": j.index.max(), "median_abs_logdiff": float(d.median()),
                                 "p99_abs_logdiff": float(d.quantile(0.99)), "max_abs_logdiff": float(d.max()),
                                 "max_day": str(d.idxmax()), "share_over_2pct": float((d > 0.02).mean()),
                                 "ret_corr": float(np.corrcoef(rx[ok], ry[ok])[0, 1])})
    for n in sorted(p.stem for p in D.glob("binance_*.parquet")):
        out["gaps"].setdefault(n, gaps(n))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    for p in out["pairs"]:
        print(f"{p['coin']} {p['a']:>16} vs {p['b']:<16} days {p['days']:5d} {p['first']}..{p['last']} "
              f"med {p['median_abs_logdiff']*1e4:6.1f}bp p99 {p['p99_abs_logdiff']*1e4:7.1f}bp "
              f"max {p['max_abs_logdiff']*1e4:8.1f}bp ({p['max_day']}) >2% {p['share_over_2pct']:.4f} "
              f"rcorr {p['ret_corr']:.4f}")
    for n, g in out["gaps"].items():
        if g["missing_days"]:
            print("GAPS", n, g["missing_days"], g["missing_sample"])


if __name__ == "__main__":
    main()
