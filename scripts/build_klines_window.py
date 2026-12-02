"""Assemble Binance USD-M klines for a fixed window of months into data/klines_<interval>/<SYMBOL>.parquet.

lab.data.build fetches a symbol's whole archive. Some rounds need a finer interval over a few years only (R540 reads
5-minute bars for 2023-01..2026-09, about 36 MB of zips). This script fetches the monthly zips of that window with
lab.data.fetch (ZIP CRC checked, cached under data/raw), parses them with lab.data.parse, and writes one parquet per
symbol with the same columns as the hourly folder, sorted and de-duplicated on t.

usage: .venv/bin/python scripts/build_klines_window.py 5m 2023-01 2026-09 BTCUSDT ETHUSDT
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import data  # noqa: E402


def keys(symbol, interval, start, end):
    return [f"data/futures/um/monthly/klines/{symbol}/{interval}/{symbol}-{interval}-{m}.zip"
            for m in pd.period_range(start, end, freq="M")]


def build(symbol, interval, start, end, out_root=ROOT / "data"):
    frames, missing = [], []
    for k in keys(symbol, interval, start, end):
        p = data.fetch(k)
        if p is None:
            missing.append(k)
            continue
        frames.append(data.parse(p, "klines"))
    if missing:
        raise SystemExit(f"{symbol}: {len(missing)} months missing from the archive: {missing[:3]}")
    df = pd.concat(frames).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    out = out_root / f"klines_{interval}"
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / f"{symbol}.parquet", index=False)
    return len(df), int(df.t.iloc[0]), int(df.t.iloc[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("interval")
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("symbols", nargs="+")
    a = ap.parse_args()
    for s in a.symbols:
        n, t0, t1 = build(s, a.interval, a.start, a.end)
        print(s, n, "bars", pd.Timestamp(t0, unit="ms"), "to", pd.Timestamp(t1, unit="ms"))


if __name__ == "__main__":
    main()
