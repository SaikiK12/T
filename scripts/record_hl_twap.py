"""Hyperliquid's large sliced orders (TWAP), as they are announced: who asked for how much, over how long, and how it ended (M517). Public data, no key, no order, no price.
Every five minutes the public list of running orders (api.hypurrscan.io/twap/*, documented, weight 1); at the end of the run, for each account seen, the venue's own record of its orders (Hyperliquid `twapHistory`),
for the exact start, end and cause. An account is written as four hexadecimal digits of a hash: enough to group its orders, not to name it. Dollars done are not kept: they would give a price.

usage: python scripts/record_hl_twap.py --out DIR [--minutes 335]
       DIR/<day>/<start of the run>.twap.csv.gz: id,who,coin,buy,size,minutes,reduce,random,start,seen,end,status,done     times in ms; seen = when our list first showed it; done = share of the size executed"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

LAST_DAY = "2027-04-30"
LIST, VENUE = "https://api.hypurrscan.io/twap/*", "https://api.hyperliquid.xyz/info"
COLS = "id who coin buy size minutes reduce random start seen end status done".split()
ENDED = ("finished", "terminated", "stopped", "error")


def ask(url, body=None, tries=6, sleep=time.sleep):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "User-Agent": "research recorder"})
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except (urllib.error.HTTPError, OSError, ValueError):
            sleep(5 + 5 * i)
    return None


def who(address):
    return hashlib.sha256(address.lower().encode()).hexdigest()[:4]


def key(address, action, t):
    """One order: its account, what it asked and the second it was asked (the two sources agree on these)."""
    return address.lower(), bool(action["b"]), float(action["s"]), int(action["m"]), int(t) // 60000


def add(seen, rows, now):
    """New orders of one list; rejected ones are left out."""
    for z in rows or []:
        if z.get("error") or z.get("ended") == "error":
            continue
        seen.setdefault(key(z["user"], z["action"]["twap"], z["time"]), now)


def history(address, rows, seen, since):
    """The venue's own rows of one account, one line an order started since `since`."""
    out, last = {}, {}
    for z in rows or []:
        s, t = z["state"], z["time"] * 1000 if z["time"] < 1e12 else z["time"]
        if s["timestamp"] < since or z.get("twapId") is None:
            continue
        i, end = z["twapId"], z["status"]["status"]
        if i not in out or end in ENDED and t >= last.get(i, 0):
            k = (address.lower(), s["side"] == "B", float(s["sz"]), int(s["minutes"]), int(s["timestamp"]) // 60000)
            first = seen.get(k) or seen.get(k[:4] + (k[4] - 1,)) or seen.get(k[:4] + (k[4] + 1,))
            size = float(s["sz"])
            out[i] = [i, who(address), s["coin"], int(s["side"] == "B"), s["sz"], s["minutes"], int(s["reduceOnly"]), int(s["randomize"]), s["timestamp"], first or "", t if end in ENDED else "", end,
                      round(float(s["executedSz"]) / size, 4) if size else ""]
            last[i] = t if end in ENDED else 0
    return [out[i] for i in sorted(out)]


def write(out, rows, now):
    d = datetime.fromtimestamp(now / 1000, timezone.utc)
    f = out / f"{d:%Y-%m-%d}" / f"{d:%H%M}.twap.csv.gz"
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([COLS] + rows)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(text.getvalue().encode(), mtime=0))
    return f


def main(argv=None, clock=time.time, sleep=time.sleep, get=ask):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--minutes", type=float, default=335)
    a = ap.parse_args(argv)
    began = int(clock() * 1000)
    if f"{datetime.fromtimestamp(began / 1000, timezone.utc):%Y-%m-%d}" > LAST_DAY:
        print("the record is over")
        return 0
    seen, lists, silent = {}, 0, 0
    while True:
        rows = get(LIST)
        lists += rows is not None
        add(seen, rows, int(clock() * 1000))
        if clock() * 1000 >= began + a.minutes * 60000:
            break
        sleep(300)
    found = []
    for address in sorted({k[0] for k in seen}):
        h = get(VENUE, {"type": "twapHistory", "user": address})
        silent += h is None
        found += history(address, h, seen, began - 86400000)
        sleep(1.2)
    if not lists:
        print("::error::the list never answered")
        return 1
    write(a.out, found, began)
    print(f"{lists} lists, {len(seen)} running orders seen, {len({k[0] for k in seen})} accounts ({silent} without answer), {len(found)} orders of the last day written", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
