"""Who quotes on Lighter's rewarded markets, how close to the best price, and what each of their fills was worth a little later. Lighter pays a weekly prize to orders resting near the best price and publishes who got what; its public book and trades carry the account's number. Together they say what a small account really earns.
Listens to `trade` and `ticker` of the markets of experiments/lighter_quoters_v1/markets.csv and asks for each book every five minutes. Only whole hours heard without a break are written, one file an hour, never over an older one. Public data, no key, no order. Prints counts, never a price.

usage: python scripts/record_lighter_quoters.py --out DIR [--minutes 335]
       DIR/<day>/<hour>.fills.csv.gz: market,account,role,n,usd,fee,e0,m10,m60,m300,m1800     role M waited, T crossed; the last five in dollars for that account: value of its fills at the middle price just before, and 10, 60, 300 and 1,800 seconds after, less the price it got
       DIR/<day>/<hour>.book.csv.gz: market,side,account,within,usd,snaps                      dollars resting, summed over the hour's `snaps` books; within = distance from the best price of that side, bp, upper edge of the band"""
import argparse
import asyncio
import csv
import gzip
import io
import json
import sys
import time
import urllib.request
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

LAST_DAY = "2027-01-19"                                                         # three reward weeks, then it stops by itself
MARKETS = Path(__file__).resolve().parent.parent / "experiments/lighter_quoters_v1/markets.csv"
REST, STREAM = "https://mainnet.zklighter.elliot.ai/api/v1/", "wss://mainnet.zklighter.elliot.ai/stream?readonly=true"
AFTER = (10, 60, 300, 1800)                                                     # seconds
BANDS = (0, 1, 2, 5, 10, 20, 50)                                                # bp from the best price of the side; farther orders are left out
FILLS, BOOK = ["market", "account", "role", "n", "usd", "fee", "e0", *(f"m{s}" for s in AFTER)], ["market", "side", "account", "within", "usd", "snaps"]
HOUR = 3600_000


def get(path):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(REST + path, headers={"User-Agent": "research-recorder"}), timeout=20) as r:
                return json.load(r)
        except OSError as e:
            last = e
        time.sleep(5 * (k + 1))
    raise last


class Hours:
    """Everything is dated by the venue's own clock (ms), so the same messages always give the same files."""
    def __init__(self):
        self.mid, self.wait, self.seen = defaultdict(deque), defaultdict(deque), set()
        self.fills, self.book, self.snaps = defaultdict(lambda: [0.] * 8), defaultdict(float), defaultdict(int)

    def before(self, m, t):
        """Middle price of market m just before t."""
        for when, p in reversed(self.mid[m]):
            if when < t:
                return p
        return None

    def quote(self, m, bid, ask, t):
        self.settle(m, t)
        if bid > 0 and ask > 0:
            self.mid[m].append((t, (bid + ask) / 2))
            while len(self.mid[m]) > 2 and self.mid[m][1][0] < t - 5000:
                self.mid[m].popleft()

    def settle(self, m, t):
        """Value the fills whose time has come, at the middle price of that moment."""
        for i in range(len(AFTER)):
            q = self.wait[m, i]
            while q and q[0][0] <= t:
                due, keys, sign, size, price = q.popleft()
                p = self.before(m, due + 1)
                if p is not None:
                    for k, s in zip(keys, (sign, -sign)):
                        self.fills[k][4 + i] += s * (p - price) * size

    def trade(self, m, x):
        if x["trade_id"] in self.seen:
            return
        self.seen.add(x["trade_id"])
        t, price, size, usd = x["timestamp"], float(x["price"]), float(x["size"]), float(x["usd_amount"])
        self.settle(m, t)
        ask = x["is_maker_ask"]
        maker, taker = (x["ask_account_id"], x["bid_account_id"]) if ask else (x["bid_account_id"], x["ask_account_id"])
        sign, p, keys = -1 if ask else 1, self.before(m, t), []                 # +1: the one who waited bought
        for who, role, s, fee in ((maker, "M", sign, x.get("maker_fee", 0)), (taker, "T", -sign, x.get("taker_fee", 0))):
            k = (t // HOUR, m, who, role)
            keys.append(k)
            c = self.fills[k]
            c[0] += 1
            c[1] += usd
            c[2] += usd * fee / 1e6                                             # 100 ticks = 1 bp
            c[3] += s * (p - price) * size if p else 0.
        for i, s in enumerate(AFTER):
            self.wait[m, i].append((t + s * 1000, keys, sign, size, price))

    def snapshot(self, m, got, t):
        self.snaps[t // HOUR, m] += 1
        for side, orders in (("bid", got["bids"]), ("ask", got["asks"])):
            if not orders:
                continue
            best = float(orders[0]["price"])
            for o in orders:
                far = abs(float(o["price"]) / best - 1) * 1e4
                band = next((b for b in BANDS if far <= b + 1e-6), None)
                if band is not None:
                    self.book[t // HOUR, m, side, o["owner_account_index"], band] += float(o["price"]) * float(o["remaining_base_amount"])


async def listen(H, ids, until):
    """Returns the stretches heard without a break, in ms of the venue's clock."""
    import websockets
    heard, names = [], {v: k for k, v in ids.items()}
    while time.time() < until:
        since = last = None
        try:
            async with websockets.connect(STREAM, max_size=None, ping_interval=20, ping_timeout=30) as w:
                for i in ids.values():
                    for c in ("trade", "ticker"):
                        await w.send(json.dumps({"type": "subscribe", "channel": f"{c}/{i}"}))
                        await asyncio.sleep(.35)                                # 200 messages a minute at most
                waiting = {f"{c}:{i}" for i in ids.values() for c in ("trade", "ticker")}
                while time.time() < until:
                    x = json.loads(await asyncio.wait_for(w.recv(), 60))
                    kind = x.get("type", "")
                    if kind == "ping":
                        await w.send('{"type":"pong"}')
                    if kind == "error" or "error" in x:
                        raise ValueError(str(x)[:120])
                    if "channel" not in x:
                        continue
                    m = names[int(x["channel"].split(":")[1])]
                    if kind.endswith("ticker"):
                        H.quote(m, float(x["ticker"]["b"]["price"] or 0), float(x["ticker"]["a"]["price"] or 0), x["timestamp"])
                        last = max(last or 0, x["timestamp"])
                    elif kind.endswith("trade"):
                        for t in sorted(x.get("trades") or [], key=lambda t: t["trade_id"]):
                            H.trade(m, t)
                    waiting.discard(x["channel"])
                    since = since or (None if waiting else last)
        except (OSError, ValueError, KeyError, TypeError, asyncio.TimeoutError, websockets.WebSocketException) as e:
            print("line lost:", type(e).__name__, str(e)[:120], flush=True)
            await asyncio.sleep(5)
        finally:
            if since and last:
                heard.append((since, last))
    return heard


async def books(H, ids, until):
    while time.time() < until:
        start = time.time()
        for m, i in ids.items():
            try:
                H.snapshot(m, await asyncio.to_thread(get, f"orderBookOrders?market_id={i}&limit=250"), int(time.time() * 1000))
            except (OSError, LookupError, ValueError) as e:
                print("book missed:", m, type(e).__name__)
            await asyncio.sleep(2)
        await asyncio.sleep(max(300 - (time.time() - start), 1))


def pack(head, rows):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([head] + rows)
    return gzip.compress(text.getvalue().encode(), mtime=0)


def write(out, H, heard):
    """Hours heard from end to end, and half an hour after them so that every fill is valued."""
    done = []
    for h in sorted({k[0] for k in H.fills}):
        if not any(a <= h * HOUR and b >= (h + 1) * HOUR + AFTER[-1] * 1000 for a, b in heard):
            continue
        d = datetime.fromtimestamp(h * 3600, timezone.utc)
        folder = out / f"{d:%Y-%m-%d}"
        if (folder / f"{d:%H}.fills.csv.gz").exists():
            continue
        folder.mkdir(parents=True, exist_ok=True)
        fills = [[*k[1:], int(v[0]), *(f"{x:.6g}" for x in v[1:])] for k, v in sorted(H.fills.items()) if k[0] == h]
        book = [[*k[1:], round(v), H.snaps[h, k[1]]] for k, v in sorted(H.book.items()) if k[0] == h]
        (folder / f"{d:%H}.fills.csv.gz").write_bytes(pack(FILLS, fills))
        (folder / f"{d:%H}.book.csv.gz").write_bytes(pack(BOOK, book))
        done.append(f"{d:%m-%dT%H}: {len(fills)} fill lines, {len(book)} book lines")
    print(len(done), "whole hours;", "; ".join(done))
    return len(done)


async def run(H, ids, until):
    heard, _ = await asyncio.gather(listen(H, ids, until), books(H, ids, until))
    return heard


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--minutes", type=float, default=335)
    a = ap.parse_args(argv)
    if f"{datetime.now(timezone.utc):%Y-%m-%d}" > LAST_DAY:
        print("the three weeks are over")
        return 0
    want = [r["symbol"].replace("_", "/") for r in csv.DictReader(MARKETS.open())]
    ids = {x["symbol"]: x["market_id"] for x in get("orderBooks")["order_books"] if x["symbol"] in want and x["status"] == "active"}
    print(len(ids), "markets of", len(want), "; absent:", sorted(set(want) - set(ids)), flush=True)
    H = Hours()
    heard = asyncio.run(run(H, ids, time.time() + 60 * a.minutes))
    print("stretches heard, minutes:", [round((b - s) / 60000) for s, b in heard], "trades", len(H.seen), flush=True)
    write(a.out, H, heard)
    return 0


if __name__ == "__main__":
    sys.exit(main())
