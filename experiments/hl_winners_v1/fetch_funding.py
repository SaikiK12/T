"""R560 input: Hyperliquid userFunding for every account read under the 2026-11-06 picks (the pick and its
sub-accounts, from accounts/2026-11-06.csv.gz), window 2026-10-07 00:00Z .. 2026-11-06 01:30Z, strictly before the
December reads' seal (2026-11-18). Public POST /info, no key. Writes inputs/user_funding.csv.gz and prints counts only.

usage: python experiments/hl_winners_v1/fetch_funding.py
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HL = ROOT / "experiments" / "copylead_data" / "hyperliquid"
OUT = Path(__file__).resolve().parent / "inputs" / "user_funding.csv.gz"
INFO = "https://api.hyperliquid.xyz/info"
START = int(datetime(2026, 10, 7, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 11, 6, 1, 30, tzinfo=timezone.utc).timestamp() * 1000)
SEAL = int(datetime(2026, 11, 18, tzinfo=timezone.utc).timestamp() * 1000)
assert END < SEAL


def post(body, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(INFO, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=30))
        except Exception as e:                      # noqa: BLE001 (retry any network error, then raise)
            if i == tries - 1:
                raise
            time.sleep(2 ** (i + 1))


def main():
    picks = pd.read_csv(HL / "picks" / "2026-11-06.csv")
    acc = pd.read_csv(HL / "accounts" / "2026-11-06.csv.gz")
    pairs = acc[acc.address.isin(picks.address)][["address", "account"]].drop_duplicates()
    pairs = pd.concat([pairs, pd.DataFrame({"address": picks.address, "account": picks.address})]).drop_duplicates()
    rows, calls = [], 0
    for i, (address, account) in enumerate(pairs.sort_values(["address", "account"]).itertuples(index=False)):
        if i % 25 == 0:
            print(f"progress {i}/{len(pairs)} calls {calls} rows {len(rows)}", flush=True)
        start = START
        while True:
            page = post({"type": "userFunding", "user": account, "startTime": start, "endTime": END})
            calls += 1
            time.sleep(1.6)                          # weight 20 per call: about 750 a minute, under the 1200 limit
            for r in page:
                d = r["delta"]
                assert START <= r["time"] <= END, r["time"]
                rows.append({"address": address, "account": account, "time_ms": r["time"], "coin": d["coin"],
                             "usdc": d["usdc"], "szi": d["szi"], "fundingRate": d["fundingRate"],
                             "nSamples": d.get("nSamples")})
            if len(page) < 500:
                break
            # rows share timestamps (one per coin), so restart AT the last time and drop the repeats below; a page
            # made of a single timestamp would loop, so then step past it and count it
            if page[0]["time"] == page[-1]["time"]:
                print("warning: a full page at one timestamp", account, page[-1]["time"])
                start = page[-1]["time"] + 1
            else:
                start = page[-1]["time"]
    df = pd.DataFrame(rows, columns=["address", "account", "time_ms", "coin", "usdc", "szi", "fundingRate", "nSamples"])
    df = df.drop_duplicates()
    df.to_csv(OUT, index=False, compression={"method": "gzip", "mtime": 0}, lineterminator="\n")
    print(f"accounts {len(pairs)} calls {calls} rows {len(df)} with_rows {df.account.nunique()} -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
