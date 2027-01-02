"""Lighter's best bid and ask of Bitcoin and Ether, second by second, for the rehearsal of R1439 (January to March 2027): at which price could the lot have been hedged, and was the best price deep enough for 2,000 dollars?
Listens to the public `ticker` stream. One file an hour, whole hours heard without a break only, never over an older one. No key, no order, and no price is printed.

usage: python scripts/record_lighter_best.py --out DIR [--minutes 335]
       DIR/<day>/<hour>.best.csv.gz: s,coin,bid,ask,deep_bid,deep_ask     s = second of the hour (state at its end); a row when the middle moved 1 bp or the spread half a bp since the last row, and at least every ten seconds;
       deep = 1 when 2,000 dollars or more rest at that best price"""
import argparse
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_lighter_quoters import HOUR, STREAM, get, pack                      # noqa: E402

LAST_DAY, COINS, LOT = "2027-03-31", ("BTC", "ETH"), 2000.


class Best:
    """Dated by the venue's own clock (ms)."""
    def __init__(self):
        self.last, self.rows, self.kept = {}, {}, {}                            # coin -> (second, bid, ask, deep bid, deep ask); hour -> rows; coin -> last row kept

    def quote(self, coin, bid, ask, bid_usd, ask_usd, t):
        s, old = t // 1000, self.last.get(coin)
        if old and s > old[0]:
            self.keep(coin, old)
        if bid > 0 and ask > 0 and (not old or s >= old[0]):
            self.last[coin] = (s, bid, ask, int(bid_usd >= LOT), int(ask_usd >= LOT))

    def keep(self, coin, now):
        s, bid, ask, *deep = now
        k, h = self.kept.get(coin), s // 3600
        wide = lambda b, a: 1e4 * (a / b - 1)
        if k and k[0] // 3600 == h and s - k[0] < 10 and abs((bid + ask) / (k[1] + k[2]) - 1) < 1e-4 and abs(wide(bid, ask) - wide(k[1], k[2])) < .5:
            return
        self.kept[coin] = now
        self.rows.setdefault(h, []).append((s % 3600, coin, f"{bid:.10g}", f"{ask:.10g}", *deep))


async def listen(B, ids, until, out=None):
    """Returns the stretches heard without a break, in ms of the venue's clock.
    Whole hours are flushed to `out` as they close, so a killed run still keeps them."""
    import websockets
    heard, names = [], {v: k for k, v in ids.items()}
    flushed, last_hour = 0, None
    while time.time() < until:
        since = last = None
        try:
            async with websockets.connect(STREAM, max_size=None, ping_interval=20, ping_timeout=30) as w:
                for i in ids.values():
                    await w.send(json.dumps({"type": "subscribe", "channel": f"ticker/{i}"}))
                waiting = set(ids.values())
                while time.time() < until:
                    x = json.loads(await asyncio.wait_for(w.recv(), 60))
                    kind = x.get("type", "")
                    if kind == "ping":
                        await w.send('{"type":"pong"}')
                    if kind == "error" or "error" in x:
                        raise ValueError(str(x)[:120])
                    if not kind.endswith("ticker"):
                        continue
                    i, b, a, last = int(x["channel"].split(":")[1]), x["ticker"]["b"], x["ticker"]["a"], max(last or 0, x["timestamp"])
                    B.quote(names[i], float(b["price"] or 0), float(a["price"] or 0), float(b["price"] or 0) * float(b["size"] or 0), float(a["price"] or 0) * float(a["size"] or 0), x["timestamp"])
                    waiting.discard(i)
                    since = since or (None if waiting else last)
                    hour = last // HOUR if last else None
                    if out is not None and since and last and hour != last_hour:
                        n = write(out, B, heard + [(since, last)])
                        last_hour = hour
                        if n:
                            flushed += n
                            print("flushed", n, "whole hours", flush=True)
        except (OSError, ValueError, KeyError, TypeError, asyncio.TimeoutError, websockets.WebSocketException) as e:
            print("line lost:", type(e).__name__, flush=True)
            await asyncio.sleep(5)
        finally:
            if since and last:
                heard.append((since, last))
            if out is not None:
                n = write(out, B, heard)
                if n:
                    flushed += n
                    print("flushed", n, "whole hours", flush=True)
    listen.flushed = flushed
    return heard


def write(out, B, heard):
    done = 0
    for h, rows in sorted(B.rows.items()):
        d = datetime.fromtimestamp(h * 3600, timezone.utc)
        f = out / f"{d:%Y-%m-%d}" / f"{d:%H}.best.csv.gz"
        if any(a <= h * HOUR and b >= (h + 1) * HOUR for a, b in heard) and not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(pack("s coin bid ask deep_bid deep_ask".split(), [list(r) for r in rows]))
            done += 1
    return done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--minutes", type=float, default=335)
    a = ap.parse_args(argv)
    if f"{datetime.now(timezone.utc):%Y-%m-%d}" > LAST_DAY:
        print("the rehearsal is over")
        return 0
    ids = {x["symbol"]: x["market_id"] for x in get("orderBooks")["order_books"] if x["symbol"] in COINS and x["status"] == "active" and x.get("market_type", "perp") == "perp"}
    if set(ids) != set(COINS):
        raise SystemExit(f"markets found: {sorted(ids)}")
    B = Best()
    a.out.mkdir(parents=True, exist_ok=True)
    heard = asyncio.run(listen(B, ids, time.time() + 60 * a.minutes, a.out))
    kept = write(a.out, B, heard)
    print("stretches heard, minutes:", [round((b - s) / 60000) for s, b in heard], "| rows an hour:", [len(v) for v in B.rows.values()], "| whole hours:", kept, flush=True)
    if a.minutes >= 60 and kept == 0 and getattr(listen, "flushed", 0) == 0:
        print("no whole hour written")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
