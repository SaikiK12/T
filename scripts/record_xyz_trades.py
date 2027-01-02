"""Every public trade of trade.xyz's share contracts while New York is shut, added up by minute, side and price. Hyperliquid keeps no public history of trades for free: what is not heard live is lost.
They answer what a candle cannot: how many dollars really traded beyond an order left waiting (R1425: would ours have been served?), and whether the same few makers take them. Nobody opens a file before the date of the page that uses it.
A run listens until the closure ends or --minutes have passed; runs overlap, and --add keeps only the minutes that no earlier run heard from end to end. Public data, no key, no order. Prints counts, never a price.

usage: python scripts/record_xyz_trades.py --out DIR [--minutes 330]     listen, then write one run
       python scripts/record_xyz_trades.py --out KEPT --add DIR          add that run to the ones kept
       python scripts/record_xyz_trades.py --trial                       three minutes now, counts only, nothing written
       DIR/trades/<Saturday>/<start of the run>.csv.gz: coin,minute,side,px,sz,n,maker,maker_sz   side = who crossed (B bought, A sold); maker = short hash of the largest one who waited, with its size
       DIR/trades/<Saturday>/<start of the run>.heard.csv: first,last                             minutes heard from end to end; minute 0 is 23:00 UTC on the eve of the first closed day, as in record_xyz_minutes.py"""
import argparse
import asyncio
import csv
import gzip
import hashlib
import io
import json
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_xyz_minutes import HOLIDAYS, ask                                     # noqa: E402

FIELDS = ["coin", "minute", "side", "px", "sz", "n", "maker", "maker_sz"]
NOT_SHARES = Path(__file__).resolve().parent.parent / "experiments/xyzns_wknd_v1/universe.csv"
EARLY = timedelta(hours=2)                                                      # a run started a little before the closure waits for it
SILENT = 45                                                                     # seconds without a word (we ask for one every 15): the line is dead


def closure(now):
    """(Saturday, start, end) of the closure under way or about to start, else None."""
    monday = (now - timedelta(days=now.weekday())).replace(hour=6, minute=0, second=0, microsecond=0)
    for m in (monday, monday + timedelta(days=7)):
        start = m - timedelta(hours=55 + 24 * (f"{m - timedelta(days=3):%Y-%m-%d}" in HOLIDAYS))
        end = m + timedelta(days=f"{m:%Y-%m-%d}" in HOLIDAYS)
        if start - EARLY <= now < end:
            return (m - timedelta(days=2)).date(), start, end
    return None


class Book:
    """Trades heard, each counted once, and the stretches of time heard without a break (ms)."""
    def __init__(self):
        self.seen, self.cells, self.heard = set(), defaultdict(lambda: [0., 0, defaultdict(float)]), []

    def add(self, t, start):
        key = (t["coin"], t["tid"])
        if key in self.seen or t["time"] < start:
            return
        self.seen.add(key)
        c = self.cells[t["coin"].removeprefix("xyz:"), (t["time"] - start) // 60000, t["side"], t["px"]]
        size, who = float(t["sz"]), (t.get("users") or ["", ""])[t["side"] == "B"]     # users = [buyer, seller]; the one who waited is the other side of who crossed
        c[0] += size
        c[1] += 1
        c[2][hashlib.sha256(who.lower().encode()).hexdigest()[:8] if who else ""] += size

    def minutes(self, start):
        """Whole minutes inside one stretch, as (first, last)."""
        out = [(max(-(-(a - start) // 60000), 0), (b - start) // 60000 - 1) for a, b in self.heard]
        return [(a, b) for a, b in out if b >= a]


async def listen(book, coins, start, until, url="wss://api.hyperliquid.xyz/ws"):
    import websockets
    while time.time() * 1000 < until:
        since = last = None
        try:
            async with websockets.connect(url, ping_interval=None, max_size=None) as w:
                for c in coins:
                    await w.send(json.dumps({"method": "subscribe", "subscription": {"type": "trades", "coin": c}}))
                waiting, asked = set(coins), time.time()
                while time.time() * 1000 < until:
                    if time.time() - asked > 15:
                        await w.send('{"method":"ping"}')
                        asked = time.time()
                    try:
                        m = json.loads(await asyncio.wait_for(w.recv(), 5))
                    except asyncio.TimeoutError:
                        if last and time.time() * 1000 - last > SILENT * 1000:
                            raise OSError("silent") from None
                        continue
                    last = int(time.time() * 1000)
                    if m.get("channel") == "subscriptionResponse":
                        waiting.discard(m["data"]["subscription"]["coin"])
                        since = since or (None if waiting else last)
                    elif m.get("channel") == "trades":
                        for t in m["data"]:
                            book.add(t, start)
        except (OSError, ValueError, KeyError, websockets.WebSocketException) as e:
            print("line lost:", type(e).__name__)
            await asyncio.sleep(3)
        finally:
            if since and last:
                book.heard.append((max(since, start), last))


def whole(f):
    """Minutes written in one .heard.csv."""
    return {m for a, b in csv.reader(f.read_text().splitlines()[1:]) for m in range(int(a), int(b) + 1)}


def spans(folder):
    return set().union(*map(whole, Path(folder).glob("*.heard.csv")))


def pack(rows):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([FIELDS] + rows)
    return gzip.compress(text.getvalue().encode(), mtime=0)


def unpack(f):
    return list(csv.reader(io.StringIO(gzip.decompress(f.read_bytes()).decode())))[1:]


def write(folder, name, book, start):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for k, (size, n, makers) in sorted(book.cells.items()):
        top = max(sorted(makers), key=makers.get)
        rows.append([*k, f"{size:.10g}", n, top, f"{makers[top]:.10g}"])
    (folder / f"{name}.csv.gz").write_bytes(pack(rows))
    (folder / f"{name}.heard.csv").write_text("first,last\n" + "".join(f"{a},{b}\n" for a, b in book.minutes(start)))
    print(folder.name, name, len({k[0] for k in book.cells}), "contracts,", len(book.seen), "trades,", len(rows), "lines,", len(whole(folder / f"{name}.heard.csv")), "whole minutes in", len(book.heard), "stretches")


def merge(new, kept):
    """Add the files of `new` to `kept`, without the minutes that a file already there heard whole."""
    for f in sorted((new / "trades").glob("*/*.csv.gz")):
        folder = kept / "trades" / f.parent.name
        folder.mkdir(parents=True, exist_ok=True)
        heard = f.with_name(f.name.replace(".csv.gz", ".heard.csv"))
        done = spans(folder)
        rows = [r for r in unpack(f) if int(r[1]) not in done]
        (folder / f.name).write_bytes(pack(rows))
        (folder / heard.name).write_text(heard.read_text())
        print(folder.name, f.name, len(rows), "lines kept,", len(whole(heard) - done), "new whole minutes")


def load(folder):
    """{(coin, minute): [(side, px, sz, maker, maker_sz)]} of one closure, and the set of minutes heard whole. A minute comes from the first run that heard it whole, else from the run that heard the most of it."""
    got, best, files = {}, {}, sorted(Path(folder).glob("*.csv.gz"))
    for f in files:
        heard = whole(f.with_name(f.name.replace(".csv.gz", ".heard.csv")))
        per = defaultdict(lambda: defaultdict(list))
        for r in unpack(f):
            per[int(r[1])][r[0]].append((r[2], float(r[3]), float(r[4]), r[6], float(r[7])))
        for m, coins in per.items():
            rank = (m in heard, sum(x[2] * x[1] for v in coins.values() for x in v))
            if m not in best or (rank[0], rank[1] if not rank[0] else 0) > (best[m][0], best[m][1] if not best[m][0] else 0):
                best[m], got[m] = rank, coins
    return {(c, m): v for m, coins in got.items() for c, v in coins.items()}, spans(folder)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--minutes", type=float, default=330)
    ap.add_argument("--add", type=Path)
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args(argv)
    if a.add:
        merge(a.add, a.out)
        return 0
    now = datetime.now(timezone.utc)
    w = (None, now, now + timedelta(minutes=3)) if a.trial else closure(now)
    if not w:
        print("New York is not shut for long now: nothing to hear")
        return 0
    start, until = int(w[1].timestamp() * 1000), min(int(w[2].timestamp()), int(now.timestamp() + 60 * a.minutes)) * 1000
    others = {r["coin"] for r in csv.DictReader(NOT_SHARES.open())}
    coins = [x["name"] for x in ask({"type": "meta", "dex": "xyz"})["universe"] if not x.get("isDelisted") and x["name"].removeprefix("xyz:") not in others]
    book = Book()
    asyncio.run(listen(book, coins, start, until))
    if until > start and not book.seen:
        print("nothing heard from", len(coins), "contracts")
        return 1
    if a.trial:
        print("trial:", len(coins), "contracts asked,", len({k[0] for k in book.cells}), "with trades,", len(book.seen), "trades, whole minutes", book.minutes(start))
        return 0
    write(a.out / "trades" / f"{w[0]}", f"{now:%Y%m%dT%H%M}", book, start)
    return 0


if __name__ == "__main__":
    sys.exit(main())
