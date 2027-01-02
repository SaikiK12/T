"""How long is our loop, Binance's trade -> this machine -> Paradex's door? No account, no order, no price printed.  usage: python experiments/people_patient_v1/results/loop.py [SECONDS]
Three times are added: (1) from the time Binance stamps on a trade to its arrival here, its clock and ours set by the fastest answers of its own time page; (2) half a round trip to Paradex on a connection
already open; (3) nothing for our own computing, the signature and Paradex's queue, which only a real order can show. The path of Paradex's own public trades back to us is given beside."""
import asyncio
import http.client
import json
import os
import ssl
import struct
import sys
import time

import websockets

AT = []                 # when each trade of Binance reached us, in seconds
LONG = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
q = lambda v, k: sorted(v)[min(len(v) - 1, int(len(v) * k))] if v else float("nan")
show = lambda name, v: print(f"{name}: middle {q(v, .5):.0f} ms, 95 in 100 under {q(v, .95):.0f}, 99 in 100 under {q(v, .99):.0f}, fastest {min(v):.0f} ({len(v)} measures)" if v else f"{name}: nothing heard", flush=True)


def door(host, path, read, k=60, pause=0.25):
    """Round trips on one open connection, and how far the server's clock is ahead of ours by the five fastest."""
    proxy = os.environ.get("HTTPS_PROXY", ""); ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    if proxy: h, p = proxy.split("//")[-1].split("@")[-1].strip("/").split(":"); c = http.client.HTTPSConnection(h, int(p), context=ctx, timeout=20); c.set_tunnel(host)
    else: c = http.client.HTTPSConnection(host, context=ctx, timeout=20)
    o = []
    for _ in range(k):
        a = time.time() * 1e3; c.request("GET", path, headers={"User-Agent": "research"}); s = json.loads(c.getresponse().read()); z = time.time() * 1e3; o.append((z - a, read(s) - (a + z) / 2)); time.sleep(pause)
    o = o[1:]; best = sorted(o)[:5]; return [v[0] for v in o], sum(v[1] for v in best) / len(best)


def trade_time(m):
    """Paradex sends its public trades in binary: message 1 is a trade; its time is the 8-byte number within a minute of now, in milli, micro or nanoseconds."""
    if isinstance(m, str) or len(m) < 16 or struct.unpack_from("<4H", m)[1] != 1: return None
    now = time.time() * 1e3
    for i in range(8, len(m) - 7):
        v = struct.unpack_from("<q", m, i)[0]
        for k in (1, 1e3, 1e6):
            if abs(v / k - now) < 60_000: return v / k
    return None


async def hear(url, ask, stamp, ahead):
    """Arrival here less the time stamped by the venue, both on the venue's clock."""
    o, end = [], time.time() + LONG
    try:
        async with websockets.connect(url, open_timeout=20) as w:
            if ask: await w.send(json.dumps(ask))
            while time.time() < end:
                try: m = await asyncio.wait_for(w.recv(), end - time.time())
                except (asyncio.TimeoutError, TimeoutError): break
                t = stamp(m)
                if t:
                    now = time.time(); o.append(now * 1e3 + ahead - t)
                    if "binance" in url: AT.append(now)
    except Exception as e: print(url.split("/")[2], type(e).__name__, str(e)[:120])
    return o


async def main():
    b, ab = door("data-api.binance.vision", "/api/v3/time", lambda s: s["serverTime"]); p, ap = door("api.prod.paradex.trade", "/v1/system/time", lambda s: float(s["server_time"]))
    show("round trip to Binance's time page", b); show("round trip to Paradex's time page", p); print(f"clocks ahead of ours: Binance {ab:.0f} ms, Paradex {ap:.0f} ms")
    x, y = await asyncio.gather(hear("wss://data-stream.binance.vision/ws/btcusdt@trade", None, lambda m: json.loads(m).get("T"), ab),
                                hear("wss://ws.api.prod.paradex.trade/v1?sbeSchemaId=1&sbeSchemaVersion=1", {"jsonrpc": "2.0", "method": "subscribe", "params": {"channel": "trades.ALL"}, "id": 1}, trade_time, ap))
    show("(1) Binance's trade to its arrival here", x)
    for part in (100, 1000):                                    # the seconds when Binance trades most are those when our order must move
        k = {}
        for t, v in zip(AT, x): k.setdefault(int(t), []).append(v)
        busy = sorted(k.values(), key=len, reverse=True)[:max(1, len(k) // part)]; show(f"    in its busiest second of {part} (at least {len(busy[-1])} trades a second)", [v for z in busy for v in z])
    show("(2) half a round trip to Paradex", [v / 2 for v in p]); show("beside: Paradex's trade to its arrival here", y)
    if x: print(f"(1) + (2): middle {q(x, .5) + q(p, .5) / 2:.0f} ms, both at their slowest of 20: {q(x, .95) + q(p, .95) / 2:.0f} ms; the rule of R1439 kept its gain up to 500 ms and lost it at 1,000")

asyncio.run(main())
