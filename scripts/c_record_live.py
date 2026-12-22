"""Track C raw live recorder: every public websocket message from Binance USD-M, MEXC futures, Lighter and Hyperliquid,
kept whole, each with the local receive time in nanoseconds and the venue's own event time in milliseconds.

The existing recorders aggregate (record_hft.py: BTC/ETH 100 ms buckets; record_tape.py: one fixed coin list into
data/tape; record_lighter_trades.py: Lighter commodity markets), so none keeps the raw per-event stream for an
arbitrary coin list; their URLs and subscription messages are reused here. Paper only; it places nothing.

Layout: <out>/<venue>/<stream>/<YYYY-MM-DD>/<HH>-<pid>.jsonl.gz, a new file every UTC hour; one JSON object per line:
{"r": local receive ns, "e": venue event ms or null, "m": the raw message}. <out>/sessions.csv logs every connection
(start, end, messages, why it ended) so gaps are known. SIGTERM or SIGINT closes every file cleanly. Reconnects back off
from 1 s to 60 s. Stops when the output folder exceeds --max-gb or the disk has under --min-free-gb free.

Each process appends a start and an end row to <out>/chunks.csv, so consecutive foreground chunks (rerun with the same
--out) and the gaps between them are logged.

usage: python scripts/c_record_live.py --out data/c_live_smoke --coins SOL [--venues binance,mexc,lighter,hyperliquid]
       python scripts/c_record_live.py --out data/c_live --symbols SOLUSDT,1000PEPEUSDT --venues binance_um,mexc
       python scripts/c_record_live.py ages data/c_live_smoke      receive-age (recv - event) per venue and stream
"""
import argparse
import asyncio
import csv
import gzip
import json
import os
import shutil
import signal
import ssl
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BINANCE_BOOK = "wss://fstream.binance.com/public/stream?streams="      # bookTicker on /public (record_hft.py)
BINANCE_TRADE = "wss://fstream.binance.com/market/stream?streams="     # aggTrade on /market (record_hft.py)
MEXC = "wss://contract.mexc.com/edge"
LIGHTER_WS = "wss://mainnet.zklighter.elliot.ai/stream?readonly=true"
LIGHTER_REST = "https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails?filter=perp"
HYPERLIQUID = "wss://api.hyperliquid.xyz/ws"


def log(msg):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}", flush=True)


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def event_ms(venue, m):
    """The venue's event time (ms) in one message, or None when the message carries none (acks, pongs)."""
    if not isinstance(m, dict):
        return None
    if venue == "binance":
        d = m.get("data") or {}
        return _int(d.get("E") or d.get("T"))
    if venue == "mexc":
        if str(m.get("channel", "")).startswith("push."):
            return _int(m.get("ts"))
        return None
    if venue == "lighter":
        t = m.get("type", "")
        if not t.startswith("update/"):
            return None
        if t == "update/trade":
            ts = [_int(x.get("timestamp")) for x in (m.get("trades") or []) + (m.get("liquidation_trades") or [])]
            ts = [x for x in ts if x]
            return max(ts) if ts else None
        if t == "update/ticker":
            us = _int((m.get("ticker") or {}).get("last_updated_at") or m.get("last_updated_at"))
            if us:
                return us // 1000
        ts = _int(m.get("timestamp"))
        if ts:                                    # order_book updates carry a ms timestamp at the top level
            return ts if ts < 10**14 else ts // 1000
        return None
    if venue == "hyperliquid":
        d = m.get("data")
        if m.get("channel") in ("l2Book", "bbo") and isinstance(d, dict):
            return _int(d.get("time"))
        if m.get("channel") == "trades" and isinstance(d, list) and d:
            return max(_int(x.get("time")) or 0 for x in d) or None
        return None
    return None


class Hourly:
    """gzip JSONL writer rotated every UTC hour."""

    def __init__(self, base):
        self.base, self.hour, self.f = Path(base), None, None

    def write(self, line, recv_ns):
        hour = time.strftime("%Y-%m-%d/%H", time.gmtime(recv_ns / 1e9))
        if hour != self.hour:
            self.close()
            day, hh = hour.split("/")
            p = self.base / day / f"{hh}-{os.getpid()}.jsonl.gz"
            p.parent.mkdir(parents=True, exist_ok=True)
            self.f, self.hour = gzip.open(p, "at", compresslevel=5), hour
        self.f.write(line)

    def close(self):
        if self.f:
            self.f.close()
            self.f = None


def lighter_markets(coins):
    req = urllib.request.Request(LIGHTER_REST, headers={"User-Agent": "lab/1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())["order_book_details"]
    return {x["symbol"]: int(x["market_id"]) for x in d if x["symbol"] in coins and x.get("status") == "active"}


VENUE_ALIASES = {"binance_um": "binance"}
HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"


def hyperliquid_coins():
    """Names of the perps Hyperliquid lists (not delisted), from POST /info {"type": "meta"}."""
    req = urllib.request.Request(HYPERLIQUID_INFO, data=json.dumps({"type": "meta"}).encode(), method="POST",
                                 headers={"User-Agent": "lab/1", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        meta = json.loads(r.read())
    return {u["name"] for u in meta["universe"] if not u.get("isDelisted")}


def venue_names(symbols):
    """Per-venue coin names for Binance USD-M symbols (e.g. SOLUSDT, 1000PEPEUSDT). Binance: the symbol; MEXC: the
    base without a '1000' prefix (PEPE_USDT is MEXC's 1000PEPEUSDT); Lighter: the base as listed, tried with and
    without the prefix against its market list at start; Hyperliquid: 'k' + base for a '1000' base (kPEPE).
    A coin a venue does not list is left out of that venue's subscription (Lighter) or answered with an error that
    is recorded (MEXC, Hyperliquid)."""
    out = {"binance": [], "mexc": [], "lighter": [], "hyperliquid": []}
    for s in symbols:
        base = s[:-4] if s.endswith("USDT") else s
        bare = base[4:] if base.startswith("1000") else base
        out["binance"].append(base)
        out["mexc"].append(bare)
        out["lighter"].append(base)
        out["hyperliquid"].append("k" + bare if base.startswith("1000") else base)
    return out


def streams(coins, venues):
    """(venue, stream name, url, subscribe messages, ping message, ping seconds) per connection. `coins` is one list
    for every venue, or a dict {venue: [coin names]} (venue_names)."""
    per = coins if isinstance(coins, dict) else {v: list(coins) for v in ("binance", "mexc", "lighter",
                                                                          "hyperliquid")}
    out = []
    low = [c.lower() + "usdt" for c in per.get("binance", [])]
    if "binance" in venues and low:
        out.append(("binance", "bookTicker", BINANCE_BOOK + "/".join(f"{s}@bookTicker" for s in low), [], None, 0))
        out.append(("binance", "aggTrade", BINANCE_TRADE + "/".join(f"{s}@aggTrade" for s in low), [], None, 0))
    if "mexc" in venues:
        subs = []
        for c in per.get("mexc", []):
            subs += [{"method": "sub.depth.full", "param": {"symbol": f"{c}_USDT", "limit": 20}},
                     {"method": "sub.deal", "param": {"symbol": f"{c}_USDT"}}]
        if subs:
            out.append(("mexc", "depth_deal", MEXC, subs, {"method": "ping"}, 15))
    if "lighter" in venues:
        want = per.get("lighter", [])
        try:
            listed = lighter_markets(set(want) | {c[4:] for c in want if c.startswith("1000")})
        except Exception as e:                   # noqa: BLE001
            log(f"lighter markets unavailable ({type(e).__name__}: {e}); Lighter not recorded")
            listed = {}
        ids, missing = {}, []
        for c in want:                           # the exact base first, then without the '1000' prefix
            name = c if c in listed else (c[4:] if c.startswith("1000") and c[4:] in listed else None)
            if name:
                ids[name] = listed[name]
            else:
                missing.append(c)
        if missing:
            log(f"lighter does not list {missing}")
        subs = [{"type": "subscribe", "channel": f"{ch}/{mid}"} for mid in ids.values()
                for ch in ("order_book", "ticker", "trade")]
        if subs:
            out.append(("lighter", "book_ticker_trade", LIGHTER_WS, subs, {"type": "ping"}, 15))
    if "hyperliquid" in venues:
        want = per.get("hyperliquid", [])
        try:                                      # an unlisted coin makes the server drop the whole connection
            listed = hyperliquid_coins()
            missing = [c for c in want if c not in listed]
            want = [c for c in want if c in listed]
            if missing:
                log(f"hyperliquid does not list {missing}")
        except Exception as e:                    # noqa: BLE001
            log(f"hyperliquid meta unavailable ({type(e).__name__}: {e}); subscribing to all requested coins")
        subs = [{"method": "subscribe", "subscription": {"type": k, "coin": c}}
                for c in want for k in ("l2Book", "bbo", "trades")]
        if subs:
            out.append(("hyperliquid", "l2Book_bbo_trades", HYPERLIQUID, subs, {"method": "ping"}, 20))
    return out


class Recorder:
    def __init__(self, out, coins, venues, max_gb=20.0, min_free_gb=5.0):
        self.out, self.coins, self.venues = Path(out), coins, venues
        self.max_gb, self.min_free_gb = max_gb, min_free_gb
        self.stop = asyncio.Event()
        self.counts = {}
        self.ctx = ssl.create_default_context()

    def session(self, venue, name, t0, n, reason):
        p = self.out / "sessions.csv"
        new = not p.exists()
        with open(p, "a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if new:
                w.writerow(["venue", "stream", "start_utc", "end_utc", "seconds", "messages", "ended_by"])
            w.writerow([venue, name, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
                        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), round(time.time() - t0), n, reason])

    def full(self):
        used = sum(p.stat().st_size for p in self.out.rglob("*.gz")) / 1e9
        free = shutil.disk_usage(self.out).free / 1e9
        if used > self.max_gb:
            return f"output {used:.1f} GB > {self.max_gb} GB"
        if free < self.min_free_gb:
            return f"disk free {free:.1f} GB < {self.min_free_gb} GB"
        return ""

    async def stream(self, venue, name, url, subs, ping, every):
        import websockets
        writer = Hourly(self.out / venue / name)
        delay = 1.0
        try:
            while not self.stop.is_set():
                t0, n, reason = time.time(), 0, "stopped"
                try:
                    async with websockets.connect(url, ssl=self.ctx, open_timeout=20, close_timeout=2,
                                                  max_size=2**24) as ws:
                        for s in subs:
                            await ws.send(json.dumps(s))
                        tasks = [asyncio.create_task(self.close_on_stop(ws))]
                        if ping:
                            tasks.append(asyncio.create_task(self.pinger(ws, ping, every)))
                        try:
                            async for raw in ws:
                                recv = time.time_ns()
                                n += 1
                                try:
                                    m = json.loads(raw)
                                except ValueError:
                                    m = raw if isinstance(raw, str) else raw.decode(errors="replace")
                                writer.write(json.dumps({"r": recv, "e": event_ms(venue, m), "m": m},
                                                        separators=(",", ":")) + "\n", recv)
                                if self.stop.is_set():
                                    break
                            else:
                                reason = "stopped" if self.stop.is_set() else "closed by server"
                        finally:
                            for t in tasks:
                                t.cancel()
                except Exception as e:           # noqa: BLE001
                    reason = f"{type(e).__name__}: {e}"[:200]
                key = f"{venue}/{name}"
                self.counts[key] = self.counts.get(key, 0) + n
                self.session(venue, name, t0, n, reason)
                if self.stop.is_set():
                    break
                delay = 1.0 if time.time() - t0 > 300 else min(delay * 2, 60.0)
                log(f"{key}: {reason}; reconnecting in {delay:.0f} s")
                try:
                    await asyncio.wait_for(self.stop.wait(), delay)
                except asyncio.TimeoutError:
                    pass
        finally:
            writer.close()

    async def close_on_stop(self, ws):
        await self.stop.wait()
        await ws.close()

    @staticmethod
    async def pinger(ws, msg, every):
        while True:
            await asyncio.sleep(every)
            await ws.send(json.dumps(msg))

    async def guard(self):
        while not self.stop.is_set():
            why = self.full()
            if why:
                log(f"stopping: {why}")
                self.stop.set()
                break
            try:
                await asyncio.wait_for(self.stop.wait(), 60)
            except asyncio.TimeoutError:
                pass

    async def main(self):
        self.out.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self.stop.set)
        jobs = streams(self.coins, self.venues)
        log(f"recording {self.coins} on {[f'{v}/{n}' for v, n, *_ in jobs]} into {self.out}")
        await asyncio.gather(self.guard(), *(self.stream(*j) for j in jobs))
        log(f"stopped; messages {self.counts}")


def ages(folder):
    """Receive age (local receive minus venue event time, ms) per venue/stream: n, p5, p50, p95, p99, max."""
    import numpy as np
    out = {}
    for p in sorted(Path(folder).glob("*/*/*/*.jsonl.gz")):
        key = f"{p.parts[-4]}/{p.parts[-3]}"
        acc = out.setdefault(key, {"messages": 0, "ages": []})
        with gzip.open(p, "rt") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:                # a file cut by a hard kill ends in a partial line
                    continue
                acc["messages"] += 1
                if d.get("e"):
                    acc["ages"].append(d["r"] / 1e6 - d["e"])
    res = {}
    for k, a in out.items():
        x = np.asarray(a["ages"])
        res[k] = {"messages": a["messages"], "with_event_ts": int(x.size)}
        if x.size:
            res[k].update({q: round(float(np.percentile(x, v)), 1)
                           for q, v in (("p5", 5), ("p50", 50), ("p95", 95), ("p99", 99))})
            res[k]["max"] = round(float(x.max()), 1)
    return res


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "ages":
        print(json.dumps(ages(argv[1]), indent=1))
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--coins", default="SOL", help="one coin list for every venue (SOL,ETH)")
    ap.add_argument("--symbols", default=None,
                    help="Binance USD-M symbols (SOLUSDT,1000PEPEUSDT), mapped per venue by venue_names()")
    ap.add_argument("--venues", default="binance,mexc,lighter,hyperliquid")
    ap.add_argument("--max-gb", type=float, default=20.0)
    ap.add_argument("--min-free-gb", type=float, default=5.0)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    if a.symbols:
        coins = venue_names([s.strip().upper() for s in a.symbols.split(",") if s.strip()])
    else:
        coins = [c.strip().upper() for c in a.coins.split(",") if c.strip()]
    venues = {VENUE_ALIASES.get(v.strip(), v.strip()) for v in a.venues.split(",") if v.strip()}
    rec = Recorder(out, coins, venues, a.max_gb, a.min_free_gb)
    chunk(out, "start", argv)
    try:
        asyncio.run(rec.main())
    finally:
        chunk(out, "end", argv, rec.counts)
    return 0


def chunk(out, what, argv, counts=None):
    """<out>/chunks.csv: one row at the start and one at the end of every recorder process, so the gaps between
    consecutive foreground chunks are known (files are per pid, so a new chunk never overwrites an old one)."""
    out.mkdir(parents=True, exist_ok=True)
    p = out / "chunks.csv"
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["pid", "event", "utc", "unix_ns", "messages", "argv"])
        w.writerow([os.getpid(), what, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), time.time_ns(),
                    sum((counts or {}).values()) if counts is not None else "", " ".join(argv)])


if __name__ == "__main__":
    sys.exit(main())
