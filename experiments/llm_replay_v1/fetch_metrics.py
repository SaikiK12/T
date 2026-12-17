"""Complete Binance metrics (open interest, account and position ratios) for R563's 38 coins, every day from
2026-03-01 to 2026-09-30, reduced to hours by lab.flow.reduce_metrics (an hour's row holds snapshots stamped inside
that hour), into data/metrics_r563/<SYMBOL>.parquet.

Why: data/metrics_1h holds a coin's day only when the coin was among the most traded in that day or the next 35
(scripts/fetch_metrics_full.py:4-8), so whether a card shows open interest would tell the future. This fetch takes
every archived day. It prints counts only, never a value.

usage: python fetch_metrics.py [--workers 32]
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import replay as R  # noqa: E402
from lab import flow  # noqa: E402

OUT = R.DATA / "metrics_r563"
DAYS = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-03-01", "2026-09-30", freq="D")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=32)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    man = {}
    with ThreadPoolExecutor(a.workers) as ex:
        for s in sorted(R.universe()):
            keys = [f"data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip" for d in DAYS]
            parts = list(ex.map(lambda k: flow._one(k, "metrics"), keys))
            miss = [d for d, p in zip(DAYS, parts) if p is None]
            for i, d in enumerate(DAYS):               # one retry, one at a time
                if parts[i] is None:
                    parts[i] = flow._one(keys[i], "metrics")
            miss = [d for d, p in zip(DAYS, parts) if p is None]
            got = [p for p in parts if p is not None]
            if got:
                df = pd.concat(got, ignore_index=True).drop_duplicates("t", keep="last").sort_values("t")
                df.to_parquet(OUT / f"{s}.parquet", index=False)
            man[s] = {"days": len(DAYS), "missing": miss, "rows": int(sum(len(p) for p in got))}
            print(s, "days", len(DAYS) - len(miss), "of", len(DAYS), flush=True)
    (OUT / "manifest.json").write_text(json.dumps({"days": [DAYS[0], DAYS[-1]], "symbols": man}, indent=1))


if __name__ == "__main__":
    main()
