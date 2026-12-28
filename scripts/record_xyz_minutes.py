"""One-minute candles of every trade.xyz contract over the closed week-end (Friday 23:00 to Monday 06:00 UTC; from Thursday 23:00 or to Tuesday 06:00 when New York keeps the Friday or the Monday as a holiday), once a week. Hyperliquid keeps 5,000 bars, three days and a half, so nobody can ask for them later.
They tell the forward page of R1422 how much money really traded beyond an order left waiting. No rule reads them before that page's date. Public data, no key, no order. Prints counts, never a price.

usage: python3 scripts/record_xyz_minutes.py --out DIR      (writes DIR/minutes/<Saturday>.csv.gz, once)"""
import argparse
import csv
import gzip
import io
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOLIDAYS = {"2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-12-24"}      # NYSE, Fridays and Mondays only
FIELDS = ["coin", "minute", "o", "h", "l", "c", "v", "n"]                       # minute: since 23:00 UTC on the eve of the first closed day; v in contracts; minutes without a trade are left out
PAUSE = 4.5                                                                     # seconds: 3,300 candles weigh about 75 of the 1,200 a minute allows


def ask(body):
    for k in range(5):
        try:
            q = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "research-recorder"})
            with urllib.request.urlopen(q, timeout=40) as r:
                got = json.load(r)
            if got is not None:
                return got
            last = OSError("no answer")
        except OSError as e:
            last = e
        time.sleep(15 * (k + 1))
    raise last


def window(now):
    """(Saturday, start, end) of the last closed week-end, from the morning after it and as long as its first minute is still kept."""
    monday = (now - timedelta(days=now.weekday())).replace(hour=6, minute=0, second=0, microsecond=0)
    start = monday - timedelta(hours=55 + 24 * (f"{monday - timedelta(days=3):%Y-%m-%d}" in HOLIDAYS))
    end = monday + timedelta(days=f"{monday:%Y-%m-%d}" in HOLIDAYS)
    if now < end + timedelta(minutes=5) or now > start + timedelta(minutes=4950):
        return None
    return (monday - timedelta(days=2)).date(), start, end


def rows(coin, candles, start, end):
    a, b = int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    return [[coin, (x["t"] - a) // 60000, x["o"], x["h"], x["l"], x["c"], x["v"], x["n"]] for x in candles if a <= x["t"] < b and x["n"]]


def record(out, now, ask=ask, pause=PAUSE):
    w = window(now)
    if not w:
        print("no week-end to record now")
        return 0
    f = Path(out) / "minutes" / f"{w[0]}.csv.gz"
    if f.exists():
        print("already recorded", w[0])
        return 0
    coins = [x["name"] for x in ask({"type": "meta", "dex": "xyz"})["universe"] if not x.get("isDelisted")]
    kept, failed = [], []
    for c in coins:
        try:
            kept += rows(c.removeprefix("xyz:"), ask({"type": "candleSnapshot", "req": {"coin": c, "interval": "1m", "startTime": int(w[1].timestamp() * 1000), "endTime": int(w[2].timestamp() * 1000) - 1}}), *w[1:])
        except (OSError, LookupError, TypeError) as e:
            failed.append((c, type(e).__name__))
        time.sleep(pause)
    print(w[0], len(coins), "contracts,", len({k[0] for k in kept}), "with trades,", len(kept), "minutes, failed:", failed)
    if len(failed) > len(coins) // 10 or not kept:
        return 1                                                                # nothing written: the next run of the same day tries again
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([FIELDS] + kept)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(text.getvalue().encode(), mtime=0))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    sys.exit(record(ap.parse_args().out, datetime.now(timezone.utc)))
