"""x_sizing_v2 (R928) data: the hourly prices R871's account paths lacked before 2026-06-01.

    timeout 900 .venv/bin/python scripts/sizing2_fetch.py      # -> data/sizing2_candles_20261223/

1. probe/: one Hyperliquid candleSnapshot request at 1h and one at 4h for BTC, 2025-12-07 23:00..2025-12-09 00:00 UTC.
   Hyperliquid serves only its most recent 5,000 candles per interval, so 1h candles before about 2026-05-29 are not
   served (the 1h probe body is []); 4h candles reach back to 2024.
2. hl_4h/<COIN>.json: Hyperliquid 4h trade candles (open/high/low/close of trades; Hyperliquid liquidates on its mark,
   which candleSnapshot does not serve) of every CARRY_KHL coin held on a day 2025-12-08..2026-05-31, candle starts
   2025-12-07 20:00..2026-05-31 20:00 UTC: one request per coin, startTime/endTime bounded, endTime
   2026-05-31T23:59:59.999Z.
3. kraken_mark_1h/<PF_>.json: Kraken Futures charts v1 1h mark candles 2025-12-07 23:00..2025-12-16 23:00 (candle
   starts) of the coins held on 2025-12-08..16 that KRAKENHIST (data/kraken_hist_20261223, 92 liquid contracts) does
   not cover. INDEXGAP's data/index_gap_20261223 starts 2025-12-17 00:00.

Every request ends before 2026-06-01, far before the 2026-10-01 cut (research/discovery/radar/denylist.csv); any
candle at or after its request's end is refused. At most 2 requests a second (0.6 s apart), back-off on 429/5xx.
Each raw response body is written as received and hashed (sha256) in fetch_log.jsonl. Resumable: a written file is
skipped.
"""
import csv
import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sizing2_candles_20261223"
XF = ROOT / "experiments" / "xfund_eea_v1"
KH = ROOT / "data" / "kraken_hist_20261223" / "kraken_mark_1h"
HL_URL = "https://api.hyperliquid.xyz/info"
KR_URL = "https://futures.kraken.com/api/charts/v1/mark/{symbol}/1h?from={start}&to={end}"
CUT = "2026-10-01"


def ms(s):
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


HL_START, HL_END = ms("2025-12-07T20:00:00"), ms("2026-05-31T23:59:59.999")
KR_START, KR_LAST = ms("2025-12-07T23:00:00"), ms("2025-12-16T23:00:00")    # candle starts, inclusive
PROBE = (ms("2025-12-07T23:00:00"), ms("2025-12-09T00:00:00"))
_last = [0.0]


def _throttle():
    wait = 0.6 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()


def request(url, body=None):
    for attempt in range(5):
        _throttle()
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "T-lab-sizing2/1.0",
                                                                   **({"Content-Type": "application/json"}
                                                                      if data else {})})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"giving up on {url} {body}")


def held_coins():
    """Coins of R508's trades (entered before the cut) held on a day before 2026-06-01, and on 2025-12-08..16."""
    days = {}
    with open(XF / "results" / "daily.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["date"] >= CUT:
                break
            days[int(row["day"])] = row["date"]
    pre, early = set(), set()
    with open(XF / "results" / "trades.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            e = int(row["entry_day"])
            if e not in days:
                continue
            x = int(float(row["exit_day"])) if row["exit_day"] not in ("", "None", "nan") else None
            x = x if x in days else None
            for d, date in days.items():
                if e <= d and (x is None or d < x):
                    if date < "2026-06-01":
                        pre.add(row["coin"])
                    if date <= "2025-12-16":
                        early.add(row["coin"])
    return sorted(pre), sorted(early)


def log_line(log, **kw):
    log.write(json.dumps({"utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **kw}) + "\n")
    log.flush()


def hl(coin, interval, start, end, path, log):
    if path.exists():
        return
    body = {"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": start, "endTime": end}}
    assert end < ms(CUT + "T00:00:00")
    st, raw = request(HL_URL, body)
    rows = json.loads(raw)
    assert all(int(c["t"]) <= end for c in rows), f"{coin}: candle past the request end"
    path.write_bytes(raw)
    log_line(log, url=HL_URL, body=body, status=st, n=len(rows), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
             file=str(path.relative_to(OUT)))


def kraken(symbol, path, log):
    if path.exists():
        return
    url = KR_URL.format(symbol=symbol, start=KR_START // 1000, end=KR_LAST // 1000)
    st, raw = request(url)
    got = json.loads(raw).get("candles", [])
    assert all(int(c["time"]) <= KR_LAST for c in got), f"{symbol}: candle past 2025-12-16 23:00"
    path.write_bytes(raw)
    log_line(log, url=url, status=st, n=len(got), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
             file=str(path.relative_to(OUT)))


def main():
    sym = {}
    with open(XF / "symbols.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            sym[r["key"]] = (r["kraken"], r["hyperliquid"])
    pre, early = held_coins()
    for sub in ("probe", "hl_4h", "kraken_mark_1h"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as log:
        for iv in ("1h", "4h"):
            hl("BTC", iv, PROBE[0], PROBE[1], OUT / "probe" / f"BTC_{iv}.json", log)
        for c in pre:
            hl(sym[c][1], "4h", HL_START, HL_END, OUT / "hl_4h" / f"{sym[c][1]}.json", log)
        kh = {p.stem for p in KH.glob("*.json")}
        for c in early:
            if sym[c][0] not in kh:
                kraken(sym[c][0], OUT / "kraken_mark_1h" / f"{sym[c][0]}.json", log)
    print(json.dumps({"held_before_june": len(pre), "held_dec08_16": len(early)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
