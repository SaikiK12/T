"""All-venue funding and price panel for the Track A carry lanes (edge campaign 1, R600-R602). Public, keyless.

One folder per venue, one file per contract and kind, all in one normalised format:
- data/allvenue_funding/<venue>/funding/<SYMBOL>.parquet: t (settlement time, ms), rate (fraction of notional paid at
  that settlement, + when longs pay), interval_h (hours the settlement covers), rate_per_hour (rate / interval_h);
- data/allvenue_funding/<venue>/bars/<SYMBOL>.parquet: daily UTC bars t (open, ms), open, high, low, close, volume
  (base units or contracts, as the venue reports; volume only marks a traded day);
- data/allvenue_funding/<venue>/contracts.csv: symbol, base, asset key (lab/allvenue.py), multiplier, status;
- data/allvenue_funding/<venue>/fetch_log.jsonl: one line per fetched contract (rows, errors);
- data/allvenue_funding/manifest.json (written by `report`): per venue and file rows, first/last t and sha256.

Window: rows with t in [2021-01-01, 2026-12-01 00:00 UTC] (funding) and bars that closed by 2026-12-01 00:00 UTC.
2026-12-01 is the last instant the Binance archive covers: its monthly funding files stop at November and the
Binance REST API refuses this host (HTTP 451), so every venue ends at the same instant.

Reserved samples (docs/GATES.md) are never fetched: no row before 2021-01-01 is written anywhere, and on Gate, KuCoin,
dYdX and MEXC only contracts whose base has a Binance perp (R274's `binance_perp` name rule) are fetched at all.

| venue | source | funding | bars | survivorship |
|---|---|---|---|---|
| binance | data.binance.vision archive (S3 listing) | monthly fundingRate files, 2021-01..2026-11 | 1d klines | delisted included |
| binance_spot | data.binance.vision spot archive | (spot) | 1d klines | delisted included |
| okx | static.okx.com monthly zips (the paths /api/v5/public/market-data-history module 3 returns), probed per family-month | every settlement | 1Dutc history-candles | funding of delisted, bars of live only |
| okx_spot | /api/v5/market/history-candles | (spot) | 1Dutc | live only |
| okx_xperp | eea.okx.com X-Perps (EEA, MiFID) | the ~3 months the API serves | 1Dutc | live only |
| bitget | /api/v2/mix/market/history-fund-rate | the ~200 settlements the API serves | 1Dutc since 2026-06 | live only |
| gate | gateio-public-data S3 archive | funding_applies monthly | candlesticks_1d monthly | delisted included |
| mexc | contract.mexc.com | since 2025-04-27 (the API's start) | Day1 | live only |
| kucoin | api-futures.kucoin.com (scripts/fetch_venue_history.py) | every settlement | 1d | live only |
| kraken | futures.kraken.com (scripts/fetch_venue_history.py) | hourly, the last year (the API's limit) | 1d | live only |
| kraken_spot | api.kraken.com OHLC | (spot) | 1d, the last 720 days (the API's limit) | live only |
| hyperliquid | api.hyperliquid.xyz/info, main dex and every HIP-3 dex | hourly since 2023-05 | 1d candleSnapshot | delisted included |
| lighter | mainnet.zklighter.elliot.ai (scripts/fetch_venue_history.py, paced lock) | hourly since listing | 1d | inactive included |
| dydx | indexer.dydx.trade v4 (scripts/fetch_venue_history.py) | hourly since 2023-10 | 1DAY | settled markets included |
| deribit | www.deribit.com/api/v2 (lab/deribit.py) | interest_1h, hourly | UTC days built from 1 h chart data (its 1D bars open at 08:00 UTC) | live only |
| bitfinex | api-pub.bitfinex.com (lab/bitfinex.py, status rows reduced per 8 h) | from 2026-06-01 (one status row a minute: bounded) | 1D candles | live only |
| bybit | REST refuses this host (HTTP 403); public.bybit.com has trade tapes, inverse premium index and spot only | not obtainable | - | - |

Every fetch resumes: a contract whose funding and bars files both exist is skipped. Data collection only: no
statistic of funding or returns is computed here (the `report` command counts rows, dates and gaps).

usage: python scripts/fetch_allvenue_funding.py universe
       python scripts/fetch_allvenue_funding.py fetch VENUE [--workers 4] [--pause 0.2] [--only SYM,SYM] [--budget 1400]
       python scripts/fetch_allvenue_funding.py panel
       python scripts/fetch_allvenue_funding.py report

`panel` writes the normalised point-in-time panel: panel_funding_hourly.parquet (asset, venue, symbol, hour, rate_per_hour,
interval_h, settled, settle_ms, guard: one row per hour each settlement covers), panel_bars_daily.parquet (asset, venue,
symbol, day, open, high, low, close, volume, close_adj = close x multiplier, multiplier, kind, guard) and
panel_identity_guard.csv (lab.allvenue.price_guard of every contract against the Binance perp; failures are dropped
from both panels and listed there). `report` then writes report.json (counts, first/last, gaps, guard verdicts).
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allvenue, data  # noqa: E402

OUT = data.ROOT / "allvenue_funding"
START_MS = 1_609_459_200_000            # 2021-01-01 00:00 UTC; earlier rows are the reserved 2020 window
END_MS = 1_796_083_200_000              # 2026-12-01 00:00 UTC
DAY, HOUR = 86_400_000, 3_600_000
FUND_COLS = ["t", "rate", "interval_h", "rate_per_hour"]
BAR_COLS = ["t", "open", "high", "low", "close", "volume"]
MAX_INTERVAL_H = 8.0                    # the longest funding interval any panel venue uses
UA = {"User-Agent": "lab-research/1.0"}
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def get(url, body=None, tries=6, raw=False, timeout=60):
    """GET (or POST JSON) with backoff; HTTP 429 waits longer. 404 raises at once."""
    url = urllib.parse.quote(url, safe=":/?&=%,+@~")
    delay, err = 2.0, None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                         {**UA, "Content-Type": "application/json"} if body is not None else UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            err = e
            time.sleep(30 if e.code == 429 else delay)
        except (OSError, ValueError) as e:
            err = e
            time.sleep(delay)
        delay *= 2
    raise RuntimeError(f"{url}: {err}")


def binance_perps():
    p = OUT / "binance_universe.json"
    if not p.exists():
        raise SystemExit("run `fetch_allvenue_funding.py universe` first")
    return set(json.loads(p.read_text()))


# ---------------------------------------------------------------- normalisation

def funding_frame(t, rate, interval_h=None):
    """Normalised funding: window-filtered, deduplicated, interval from the venue or inferred from the gaps.

    An inferred interval is the smaller of the gaps to the previous and to the next settlement, in whole hours, so a
    missing settlement (a gap of two intervals on one side) does not double the interval of its neighbours, and a
    change of schedule (8 h to 4 h) gives each row its own interval. No venue settles less often than every 8 h, so
    an isolated settlement (a suspended contract, gaps of days on both sides) takes 8 h, as does a single row; the
    gap itself is counted by `report`."""
    df = pd.DataFrame({"t": np.asarray(t, dtype="int64"), "rate": np.asarray(rate, dtype=float)})
    if interval_h is not None:
        df["interval_h"] = np.asarray(interval_h, dtype=float)
    df = df[(df.t >= START_MS) & (df.t <= END_MS) & np.isfinite(df.rate)]
    df = df.drop_duplicates("t", keep="last").sort_values("t", ignore_index=True)
    if "interval_h" not in df or df.interval_h.isna().all():
        prev = df.t.diff() / HOUR
        nxt = -df.t.diff(-1) / HOUR
        gap = pd.concat([prev, nxt], axis=1).min(axis=1)
        df["interval_h"] = gap.round().clip(1, MAX_INTERVAL_H) if len(df) > 1 else 8.0
    df["interval_h"] = df.interval_h.fillna(df.interval_h.median() if len(df) else 8.0)
    df["rate_per_hour"] = df.rate / df.interval_h
    return df[FUND_COLS]


def bar_frame(df):
    """Daily bars that opened at 00:00 UTC on or after 2021-01-01 and closed by END_MS."""
    df = pd.DataFrame(df)
    if df.empty:
        return pd.DataFrame({c: pd.Series(dtype="int64" if c == "t" else float) for c in BAR_COLS})
    df = df[BAR_COLS].astype({"t": "int64", **{c: float for c in BAR_COLS[1:]}})
    df = df[(df.t >= START_MS) & (df.t + DAY <= END_MS) & (df.t % DAY == 0)]
    return df.drop_duplicates("t", keep="last").sort_values("t", ignore_index=True)


def daily_from_hourly(h):
    """UTC daily bars from hourly bars (t = open): first open, max high, min low, last close, summed volume."""
    h = pd.DataFrame(h)
    if h.empty:
        return bar_frame([])
    h = h.astype({"t": "int64"}).drop_duplicates("t").sort_values("t")
    h = h[h.volume > 0]
    g = h.groupby(h.t // DAY * DAY)
    d = pd.DataFrame({"t": g.t.first() // DAY * DAY, "open": g.open.first(), "high": g.high.max(), "low": g.low.min(),
                      "close": g.close.last(), "volume": g.volume.sum()})
    return bar_frame(d.reset_index(drop=True))


def write(venue, kind, sym, df):
    p = OUT / venue / kind / f"{allvenue.safe(sym)}.parquet"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    df.to_parquet(tmp, index=False)
    tmp.replace(p)


def done(venue, sym, kinds=("funding", "bars")):
    return all((OUT / venue / k / f"{allvenue.safe(sym)}.parquet").exists() for k in kinds)


def save_contracts(venue, rows):
    p = OUT / venue / "contracts.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(p, index=False)


def run_contracts(venue, rows, fetch_one, workers, budget_s, kinds=("funding", "bars")):
    """fetch_one(row) -> {kind: frame}. Skips contracts already written; stops starting new ones after budget_s."""
    t0, status = time.monotonic(), {}
    todo = [r for r in rows if not done(venue, r["symbol"], kinds)]
    log(f"{venue}: {len(rows)} contracts in scope, {len(todo)} to fetch")

    def one(r):
        if time.monotonic() - t0 > budget_s:
            return r["symbol"], "deferred"
        try:
            got = fetch_one(r)
        except Exception as e:  # noqa: BLE001 - one contract must not stop the others
            return r["symbol"], f"error {type(e).__name__}: {e}"[:300]
        for k in kinds:
            write(venue, k, r["symbol"], got.get(k) if got.get(k) is not None else
                  (funding_frame([], []) if k == "funding" else bar_frame([])))
        return r["symbol"], {k: len(got[k]) if got.get(k) is not None else 0 for k in kinds}

    with ThreadPoolExecutor(workers) as ex:
        for i, (sym, st) in enumerate(ex.map(one, todo), 1):
            status[sym] = st
            if i % 25 == 0 or i == len(todo) or str(st).startswith("error"):
                log(f"{venue} {i}/{len(todo)} {sym}: {st}")
    errs = {s: v for s, v in status.items() if str(v).startswith("error")}
    deferred = sum(1 for v in status.values() if v == "deferred")
    log(f"{venue}: done this run; {len(errs)} errors, {deferred} deferred to the next run")
    p = OUT / venue / "fetch_log.jsonl"
    with open(p, "a") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": status}) + "\n")
    return status


# ---------------------------------------------------------------- Binance archive (perps and spot)

def binance_keys(stem, kind_name, sym):
    """Monthly keys from 2021-01, plus daily keys after the last monthly month, up to 2026-11-30."""
    monthly = [k for k in data.list_zips(stem % "monthly") if "2021-01" <= data._DATE.search(k).group(1) <= "2026-11"]
    last = max((data._DATE.search(k).group(1) for k in monthly), default="")
    daily = []
    if kind_name != "fundingRate" and last < "2026-11":
        marker = f"{stem % 'daily'}{sym}-1d-{last}-99.zip" if last else ""
        daily = [k for k in data.list_zips(stem % "daily", marker=marker)
                 if "2021-01-01" <= data._DATE.search(k).group(1) + data._DATE.search(k).group(2) <= "2026-11-30"]
    return monthly + daily


def binance_build(venue, syms, prefix, workers, budget_s):
    raw = OUT / venue / "raw"
    kinds = [("bars", "klines", prefix + "/%s/klines/{sym}/1d/")]
    if venue == "binance":
        kinds.append(("funding", "fundingRate", prefix + "/%s/fundingRate/{sym}/"))
    todo = [s for s in syms if not done(venue, s, [k for k, _, _ in kinds])]
    log(f"{venue}: {len(syms)} symbols, {len(todo)} to build")
    t0 = time.monotonic()

    def one(sym):
        if time.monotonic() - t0 > budget_s:
            return sym, "deferred"
        st = {}
        try:
            for kind, kname, stem in kinds:
                keys = binance_keys(stem.format(sym=sym), kname, sym)
                frames = []
                for k in keys:
                    path = data.fetch(k, raw)
                    if path is not None:
                        frames.append(data.parse(path, kname))
                df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
                if kind == "funding":
                    df = funding_frame(df.get("t", []), df.get("rate", []), df.get("interval_h"))
                else:
                    df = bar_frame(df[BAR_COLS] if len(df) else [])
                write(venue, kind, sym, df)
                st[kind] = len(df)
        except Exception as e:  # noqa: BLE001
            return sym, f"error {type(e).__name__}: {e}"[:300]
        return sym, st

    status = {}
    with ThreadPoolExecutor(workers) as ex:
        for i, (sym, st) in enumerate(ex.map(one, todo), 1):
            status[sym] = st
            if i % 50 == 0 or i == len(todo) or str(st).startswith("error"):
                log(f"{venue} {i}/{len(todo)} {sym}: {st}")
    with open(OUT / venue / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": status}) + "\n")


def fetch_binance(a):
    perps = sorted(binance_perps())
    save_contracts("binance", [{"symbol": s, **allvenue.identity("binance", s, perps)} for s in perps])
    binance_build("binance", [s for s in perps if not a.only or s in a.only], data.UM, a.workers, a.budget)


def fetch_binance_spot(a):
    perps = binance_perps()
    _, prefixes = data._list("data/spot/monthly/klines/")
    spot = {p.rstrip("/").rsplit("/", 1)[1] for p in prefixes}
    rows = []
    for s in sorted(spot):
        if not s.endswith("USDT"):
            continue
        ident = allvenue.identity("binance_spot", s, perps)
        if ident["asset"]:
            rows.append({"symbol": s, **ident})
    save_contracts("binance_spot", rows)
    syms = [r["symbol"] for r in rows if not a.only or r["symbol"] in a.only]
    binance_build("binance_spot", syms, "data/spot", a.workers, a.budget)


# ---------------------------------------------------------------- OKX

OKX = "https://www.okx.com/api/v5/"
OKX_EEA = "https://eea.okx.com/api/v5/"


def okx(path, host=OKX, pause=0.12):
    d = get(host + path)
    time.sleep(pause)
    if d.get("code") != "0":
        raise RuntimeError(f"{path}: {d.get('code')} {d.get('msg')}")
    return d["data"]


def okx_candles(inst, start=START_MS, host=OKX):
    """1Dutc candles, newest first, paged back with `after` until before `start`."""
    rows, after = [], END_MS
    while after > start:
        d = okx(f"market/history-candles?instId={inst}&bar=1Dutc&limit=100&after={after}", host)
        if not d:
            break
        rows += d
        after = int(d[-1][0])
    df = pd.DataFrame([r[:6] for r in rows], columns=BAR_COLS)
    return bar_frame(df.astype(float).astype({"t": "int64"}) if len(df) else [])


OKX_CDN = "https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/{ym}/{fam}-SWAP-fundingrates-{y_m}.zip"


def head(url):
    url = urllib.parse.quote(url, safe=":/?&=%,+@~")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def okx_families(bases):
    """{family: [(filename, url)]}: every BASE-USDT family-month the monthly funding archive serves, found by probing
    the CDN path that /api/v5/public/market-data-history (module 3) returns (HEAD, 404 when absent). The listing API
    itself takes at most 5 families and 10 months a call and answers slowly, so it is not used for discovery."""
    months = pd.period_range("2021-01", "2026-11", freq="M")
    part = OUT / "okx" / "probe.jsonl"                        # one line per answered family-month: resumable
    part.parent.mkdir(parents=True, exist_ok=True)
    seen = {}
    if part.exists():
        for line in part.read_text().splitlines():
            x = json.loads(line)
            seen[(x[0], x[1])] = (x[2], x[3])
    jobs = [(f"{b}-USDT", m.strftime("%Y-%m")) for b in sorted(bases) for m in months]
    todo = [j for j in jobs if j not in seen]
    log(f"okx probe: {len(jobs)} family-months, {len(todo)} to probe")

    def probe(j):
        fam, ym = j
        url = OKX_CDN.format(ym=ym.replace("-", ""), fam=fam, y_m=ym)
        for k in range(6):
            try:
                st = head(url)
                if st in (200, 404):
                    return j, url, st
            except OSError:
                pass
            time.sleep(5 * (k + 1))
        return j, url, "error"

    errors = 0
    with ThreadPoolExecutor(12) as ex, open(part, "a") as f:
        for i, (j, url, st) in enumerate(ex.map(probe, todo), 1):
            if st in (200, 404):
                seen[j] = (st, url)
                f.write(json.dumps([j[0], j[1], st, url]) + "\n")
            else:
                errors += 1
            if i % 5000 == 0:
                f.flush()
                log(f"okx probe {i}/{len(todo)}, {errors} errors")
    if errors:
        raise RuntimeError(f"okx probe: {errors} family-months neither 200 nor 404; rerun")
    out = {}
    for (fam, ym), (st, url) in sorted(seen.items()):
        if st == 200:
            out.setdefault(fam, []).append((url.rsplit("/", 1)[1], url))
    return out


def okx_funding(files, raw):
    frames = []
    for name, url in files:
        p = raw / name
        if not p.exists():
            try:
                body = get(url, raw=True)
            except urllib.error.HTTPError:
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
        with zipfile.ZipFile(p) as z:
            frames.append(pd.read_csv(io.BytesIO(z.read(z.namelist()[0]))))
    if not frames:
        return funding_frame([], [])
    df = pd.concat(frames, ignore_index=True)
    return funding_frame(df.funding_time, df.funding_rate)


def fetch_okx(a):
    perps = binance_perps()
    live = {i["instId"]: i for i in okx("public/instruments?instType=SWAP")}
    bases = {allvenue.base_of(p) for p in perps} | {i.split("-")[0] for i in live if i.endswith("-USDT-SWAP")}
    lst = OUT / "okx" / "families.json"
    if lst.exists():
        fams = json.loads(lst.read_text())
    else:
        fams = okx_families(bases)
        lst.parent.mkdir(parents=True, exist_ok=True)
        lst.write_text(json.dumps(fams, indent=0))
    rows = []
    for fam in sorted(fams):
        sym = fam + "-SWAP"
        ident = allvenue.identity("okx", sym, perps)
        if ident["asset"]:
            rows.append({"symbol": sym, **ident, "status": "live" if sym in live else "delisted"})
    save_contracts("okx", rows)
    raw = OUT / "okx" / "raw"

    def one(r):
        f = okx_funding(fams[r["symbol"][:-5]], raw)
        b = okx_candles(r["symbol"]) if r["status"] == "live" else bar_frame([])
        return {"funding": f, "bars": b}

    run_contracts("okx", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_okx_spot(a):
    perps = binance_perps()
    live = [i["instId"] for i in okx("public/instruments?instType=SPOT") if i["instId"].endswith("-USDT")]
    rows = [{"symbol": s, **allvenue.identity("okx_spot", s, perps)} for s in sorted(live)]
    rows = [r for r in rows if r["asset"]]
    save_contracts("okx_spot", rows)
    run_contracts("okx_spot", [r for r in rows if not a.only or r["symbol"] in a.only],
                  lambda r: {"bars": okx_candles(r["symbol"])}, a.workers, a.budget, kinds=("bars",))


def fetch_okx_xperp(a):
    perps = binance_perps()
    inst = [i for i in okx("public/instruments?instType=FUTURES", OKX_EEA)
            if "_UM_XPERP-" in i["instId"] and str(i.get("instCategory")) == "1"]
    rows = [{"symbol": i["instId"], **allvenue.identity("okx_xperp", i["instId"], perps)} for i in inst]
    rows = [r for r in rows if r["asset"]]
    save_contracts("okx_xperp", rows)

    def one(r):
        out, after = [], ""
        for _ in range(60):
            d = okx(f"public/funding-rate-history?instId={r['symbol']}&limit=100" + (f"&after={after}" if after
                                                                                      else ""), OKX_EEA)
            if not d:
                break
            out += d
            after = d[-1]["fundingTime"]
        f = funding_frame([int(x["fundingTime"]) for x in out], [float(x["fundingRate"]) for x in out])
        return {"funding": f, "bars": okx_candles(r["symbol"], END_MS - 400 * DAY, OKX_EEA)}

    run_contracts("okx_xperp", rows, one, a.workers, a.budget)


# ---------------------------------------------------------------- Bitget

BITGET = "https://api.bitget.com/api/v2/mix/"


def bitget(path, pause=0.12):
    d = get(BITGET + path)
    time.sleep(pause)
    if d.get("code") != "00000":
        raise RuntimeError(f"{path}: {d.get('code')} {d.get('msg')}")
    return d["data"]


def fetch_bitget(a):
    perps = binance_perps()
    live = bitget("market/contracts?productType=usdt-futures")
    rows = [{"symbol": c["symbol"], **allvenue.identity("bitget", c["symbol"], perps),
             "interval_venue_h": c.get("fundInterval")} for c in live]
    rows = [r for r in rows if r["asset"]]
    save_contracts("bitget", rows)

    def one(r):
        out = []
        for page in range(1, 50):
            d = bitget(f"market/history-fund-rate?symbol={r['symbol']}&productType=usdt-futures&pageSize=100"
                       f"&pageNo={page}")
            if not d:
                break
            out += d
        f = funding_frame([int(x["fundingTime"]) for x in out], [float(x["fundingRate"]) for x in out])
        bars, end = [], END_MS
        while end > END_MS - 200 * DAY:
            d = bitget(f"market/history-candles?symbol={r['symbol']}&productType=usdt-futures&granularity=1Dutc"
                       f"&endTime={end}&limit=200")
            if not d:
                break
            bars += d
            first = min(int(x[0]) for x in d)
            if first >= end:
                break
            end = first
        b = pd.DataFrame([x[:6] for x in bars], columns=BAR_COLS).astype(float).astype({"t": "int64"})
        return {"funding": f, "bars": bar_frame(b)}

    run_contracts("bitget", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


# ---------------------------------------------------------------- Gate archive

GATE = "https://gateio-public-data.s3.amazonaws.com"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"


def gate_listing(prefix):
    out, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix}
        if token:
            q["continuation-token"] = token
        root = ET.fromstring(get(f"{GATE}/?{urllib.parse.urlencode(q)}", raw=True))
        out += [(c.find(f"{NS}Key").text, int(c.find(f"{NS}Size").text)) for c in root.iter(f"{NS}Contents")]
        if root.findtext(f"{NS}IsTruncated") != "true":
            return out
        token = root.findtext(f"{NS}NextContinuationToken")


def fetch_gate(a):
    perps = binance_perps()
    lst = OUT / "gate" / "listing.json"
    if lst.exists():
        keys = json.loads(lst.read_text())
    else:
        keys = []
        for m in pd.period_range("2021-01", "2026-11", freq="M").strftime("%Y%m"):
            for t in ("funding_applies", "candlesticks_1d"):
                keys += gate_listing(f"futures_usdt/{t}/{m}/")
        lst.parent.mkdir(parents=True, exist_ok=True)
        lst.write_text(json.dumps(keys))
    by = {}
    for k, size in keys:
        name = k.rsplit("/", 1)[1].rsplit("-", 1)[0]
        by.setdefault(name, []).append((k, size))
    rows = []
    for name in sorted(by):
        ident = allvenue.identity("gate", name, perps)
        if ident["asset"]:                      # no Binance perp: the reserved long tail, never fetched
            rows.append({"symbol": name, **ident})
    save_contracts("gate", rows)
    raw = OUT / "gate" / "raw"

    def load(k, size):
        p = raw / k.split("/", 1)[1]
        if not (p.exists() and p.stat().st_size == size):
            body = get(f"{GATE}/{urllib.parse.quote(k)}", raw=True)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
        return gzip.decompress(p.read_bytes()).decode()

    def one(r):
        fr, br = [], []
        for k, size in by[r["symbol"]]:
            txt = load(k, size)
            if not txt.strip():
                continue
            if "/funding_applies/" in k:
                fr.append(pd.read_csv(io.StringIO(txt), header=None, names=["t", "rate"]))
            else:
                br.append(pd.read_csv(io.StringIO(txt), header=None,
                                      names=["t", "volume", "close", "high", "low", "open"]))
        f = pd.concat(fr) if fr else pd.DataFrame({"t": [], "rate": []})
        b = pd.concat(br) if br else pd.DataFrame(columns=BAR_COLS)
        f["t"] = (f.t.astype(float) * 1000).round().astype("int64")
        b["t"] = (b.t.astype(float) * 1000).round().astype("int64")
        return {"funding": funding_frame(f.t, f.rate), "bars": bar_frame(b)}

    run_contracts("gate", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


# ---------------------------------------------------------------- MEXC

def fetch_mexc(a):
    from lab import mexc
    perps = binance_perps()
    table = mexc.contracts(refresh=True)
    crypto = table[table.type == 1]
    rows = []
    for s in sorted(crypto.symbol):
        ident = allvenue.identity("mexc", s, perps)
        if ident["asset"]:                      # MEXC-only coins are the reserved sample: never fetched
            rows.append({"symbol": s, **ident})
    save_contracts("mexc", rows)
    start = 1_743_465_600_000                   # 2025-04-01, before the API's first settlement

    def one(r):
        g = mexc.funding_history(r["symbol"], start, END_MS + 1)
        d = mexc.get(f"kline/{r['symbol']}", {"interval": "Day1", "start": start // 1000, "end": END_MS // 1000})
        b = pd.DataFrame({"t": np.asarray(d.get("time", []), np.int64) * 1000,
                          **{k: np.asarray(d.get(k, []), float) for k in ("open", "high", "low", "close")},
                          "volume": np.asarray(d.get("vol", []), float)}) if d else pd.DataFrame(columns=BAR_COLS)
        return {"funding": funding_frame(g.t, g.rate, pd.to_numeric(g.cycle_h, errors="coerce")),
                "bars": bar_frame(b)}

    run_contracts("mexc", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


# ---------------------------------------------------------------- KuCoin, dYdX, Kraken, Lighter (existing clients)

def fetch_kucoin(a):
    from scripts import fetch_venue_history as fv
    perps = binance_perps()
    _, live = fv.kucoin_contracts()
    rows = []
    for c in live:
        ident = allvenue.identity("kucoin", c["symbol"], perps, base=c["base"])
        if ident["asset"]:
            rows.append({"symbol": c["symbol"], **ident, "listed_ms": c["listed_ms"],
                         "interval_venue_h": (c["funding_ms"] or 0) / HOUR})

    save_contracts("kucoin", rows)

    def one(r):
        f = fv.kucoin_funding(r["symbol"], END_MS + 1, a.pause)
        b = fv.kucoin_candles(r["symbol"], max(START_MS, int(r["listed_ms"] or 0) // DAY * DAY - DAY), END_MS,
                              a.pause)
        return {"funding": funding_frame(f.t, f.rate), "bars": bar_frame(b)}

    run_contracts("kucoin", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_dydx(a):
    from scripts import fetch_venue_history as fv
    perps = binance_perps()
    _, live = fv.dydx_contracts()
    rows = []
    for c in live:
        ident = allvenue.identity("dydx", c["symbol"], perps, base=c["base"])
        if ident["asset"]:
            rows.append({"symbol": c["symbol"], **ident, "status": c["status"]})
    save_contracts("dydx", rows)

    def one(r):
        f = fv.dydx_funding(r["symbol"], END_MS + 1000, a.pause)
        b = fv.dydx_candles(r["symbol"], "1DAY", END_MS, a.pause)
        return {"funding": funding_frame(f.t, f.rate, np.ones(len(f))), "bars": bar_frame(b)}

    run_contracts("dydx", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_kraken(a):
    from scripts import fetch_venue_history as fv
    perps = binance_perps()
    _, live = fv.kraken_contracts()
    rows = []
    for c in live:
        ident = allvenue.identity("kraken", c["symbol"], perps, base=c["base"])
        if ident["asset"]:
            rows.append({"symbol": c["symbol"], **ident, "listed_ms": c["listed_ms"], "status": c["status"]})
    save_contracts("kraken", rows)

    def one(r):
        f = fv.kraken_funding(r["symbol"], END_MS, a.pause)
        b = fv.kraken_candles(r["symbol"], max(START_MS, int(r["listed_ms"] or 0) // DAY * DAY - DAY), END_MS,
                              a.pause)
        return {"funding": funding_frame(f.t, f.rate, np.ones(len(f))), "bars": bar_frame(b)}

    run_contracts("kraken", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_kraken_spot(a):
    perps = binance_perps()
    pairs = get("https://api.kraken.com/0/public/AssetPairs")["result"]
    rows = []
    for name, p in sorted(pairs.items()):
        ws = p.get("wsname", "")
        if not ws.endswith("/USD") or p.get("status", "online") != "online":
            continue
        ident = allvenue.identity("kraken_spot", ws.replace("/", ""), perps, base=ws.split("/")[0])
        if ident["asset"]:
            rows.append({"symbol": name, **ident, "wsname": ws})
    save_contracts("kraken_spot", rows)

    def one(r):
        d = get(f"https://api.kraken.com/0/public/OHLC?pair={r['symbol']}&interval=1440&since={START_MS // 1000}")
        time.sleep(a.pause)
        res = d.get("result", {})
        k = next((x for x in res if x != "last"), None)
        b = pd.DataFrame([(int(x[0]) * 1000, *map(float, (x[1], x[2], x[3], x[4], x[6]))) for x in res.get(k, [])],
                         columns=BAR_COLS)
        return {"bars": bar_frame(b)}

    run_contracts("kraken_spot", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget,
                  kinds=("bars",))


def fetch_lighter(a):
    from scripts import fetch_venue_history as fv
    perps = binance_perps()
    _, live = fv.lighter_contracts()
    rows = [{"symbol": c["symbol"], **allvenue.identity("lighter", c["symbol"], perps), "market_id": c["market_id"],
             "status": c["status"]} for c in live]
    rows = [r for r in rows if r["asset"]]
    save_contracts("lighter", rows)

    def one(r):
        f = fv.lighter_funding(r["market_id"], END_MS + HOUR, a.pause)
        b = fv.lighter_candles(r["market_id"], "1d", END_MS, a.pause)
        return {"funding": funding_frame(f.t, f.rate, np.ones(len(f))), "bars": bar_frame(b)}

    run_contracts("lighter", [r for r in rows if not a.only or r["symbol"] in a.only], one, 1, a.budget)


# ---------------------------------------------------------------- Hyperliquid (main dex and HIP-3 dexes)

HL = "https://api.hyperliquid.xyz/info"
HL_START = 1_682_899_200_000               # 2023-05-01


def hl(body, pause):
    d = get(HL, body)
    time.sleep(pause)
    return d


def fetch_hyperliquid(a):
    perps = binance_perps()
    rows = []
    dexes = [None] + [d["name"] for d in hl({"type": "perpDexs"}, a.pause) if d]
    for dex in dexes:
        meta = hl({"type": "meta", **({"dex": dex} if dex else {})}, a.pause)
        for u in meta["universe"]:
            ident = allvenue.identity("hyperliquid", u["name"], perps)
            if ident["asset"]:
                rows.append({"symbol": u["name"], **ident, "dex": dex or "",
                             "status": "delisted" if u.get("isDelisted") else "live",
                             "growth_mode": u.get("growthMode", "")})
    save_contracts("hyperliquid", rows)

    def one(r):
        out, s = [], HL_START
        while s < END_MS:
            d = hl({"type": "fundingHistory", "coin": r["symbol"], "startTime": s, "endTime": END_MS}, a.pause)
            if not d:
                break
            out += d
            last = int(d[-1]["time"])
            if last <= s or len(d) < 500:
                break
            s = last + 1
        f = funding_frame([int(x["time"]) for x in out], [float(x["fundingRate"]) for x in out], np.ones(len(out)))
        c = hl({"type": "candleSnapshot", "req": {"coin": r["symbol"], "interval": "1d", "startTime": HL_START,
                                                  "endTime": END_MS}}, a.pause)
        b = pd.DataFrame({"t": [int(x["t"]) for x in c], **{k: [float(x[s]) for x in c] for k, s in
                          (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c"), ("volume", "v"))}})
        return {"funding": f, "bars": bar_frame(b)}

    run_contracts("hyperliquid", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


# ---------------------------------------------------------------- Deribit and Bitfinex (lab clients)

def fetch_deribit(a):
    from lab import deribit
    perps = binance_perps()
    inst = deribit._get("get_instruments", currency="USDC", kind="future", expired="false")
    rows = []
    for x in inst:
        if x.get("settlement_period") != "perpetual" or x.get("instrument_type") != "linear":
            continue
        base = deribit._base(x["instrument_name"])
        ident = allvenue.identity("deribit", x["instrument_name"], perps, base=base)
        if base and ident["asset"]:
            rows.append({"symbol": x["instrument_name"], **ident, "base_deribit": base})
    save_contracts("deribit", rows)

    def one(r):
        f = deribit.funding(r["base_deribit"], max(START_MS, 1_646_092_800_000), END_MS)
        parts, t = [], START_MS                 # Deribit's 1D candles open at 08:00 UTC: build UTC days from 1 h
        while t < END_MS:
            e = min(t + 150 * DAY, END_MS)
            c = deribit._get("get_tradingview_chart_data", instrument_name=r["symbol"], start_timestamp=t,
                             end_timestamp=e, resolution="60")
            parts.append(pd.DataFrame({"t": c.get("ticks", []), **{k: c.get(k, []) for k in
                                                                     ("open", "high", "low", "close", "volume")}}))
            time.sleep(deribit.PACE)
            t = e
        return {"funding": funding_frame(f.t, f.rate, np.ones(len(f))), "bars": daily_from_hourly(pd.concat(parts))}

    run_contracts("deribit", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_bitfinex(a):
    from lab import bitfinex
    from scripts import fetch_bitfinex_history as fb
    perps = binance_perps()
    start = 1_780_272_000_000                  # 2026-06-01: the status history is one row a minute (about 2.5 min
    #                                          of requests per pair-month), so it is bounded to six months
    rows = []
    for b in sorted(bitfinex.listed()):
        ident = allvenue.identity("bitfinex", b, perps, base=b)
        if ident["asset"]:
            rows.append({"symbol": b, **ident})
    save_contracts("bitfinex", rows)

    def one(r):
        f = bitfinex.funding(r["symbol"], start, END_MS + 1)
        c = fb.get(f"{fb.API}/candles/trade:1D:{bitfinex.key(r['symbol'])}/hist?start={start}&end={END_MS}"
                   f"&limit=10000&sort=1", pace=bitfinex.PACE)
        b = pd.DataFrame([(x[0], x[1], x[3], x[4], x[2], x[5]) for x in c or []], columns=BAR_COLS)
        return {"funding": funding_frame(f.t, f.rate, np.full(len(f), 8.0)), "bars": bar_frame(b)}

    run_contracts("bitfinex", [r for r in rows if not a.only or r["symbol"] in a.only], one, a.workers, a.budget)


def fetch_bybit(a):
    """Record what was tried; Bybit funding is not obtainable from this host."""
    tried = {}
    q = "/v5/market/funding/history?category=linear&symbol=BTCUSDT&limit=1"
    for url in [f"https://{h}{q}" for h in ("api.bybit.com", "api.bytick.com", "api.bybitglobal.com", "api.bybit.nl",
                                             "api.bybit.eu", "api.bybit.kz", "api.byhkbit.com")] + \
               ["https://public.bybit.com/", "https://public.bybit.com/premium_index/"]:
        try:
            body = get(url, raw=True, tries=1)
            tried[url] = {"status": 200, "head": body[:400].decode(errors="replace")}
        except Exception as e:  # noqa: BLE001
            tried[url] = {"status": str(e)[:200]}
    p = OUT / "bybit" / "not_obtainable.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tried": tried,
                             "conclusion": "REST refused on every Bybit API domain (HTTP 403); public.bybit.com "
                                           "lists trade tapes, inverse "
                                           "premium index, spot index, spot and MT4 klines, but no USDT-perp funding "
                                           "settlements, so Bybit funding is not obtainable here."}, indent=1))
    log(json.dumps(tried, indent=1)[:2000])


FETCH = {"binance": fetch_binance, "binance_spot": fetch_binance_spot, "okx": fetch_okx, "okx_spot": fetch_okx_spot,
         "okx_xperp": fetch_okx_xperp, "bitget": fetch_bitget, "gate": fetch_gate, "mexc": fetch_mexc,
         "kucoin": fetch_kucoin, "dydx": fetch_dydx, "kraken": fetch_kraken, "kraken_spot": fetch_kraken_spot,
         "lighter": fetch_lighter, "hyperliquid": fetch_hyperliquid, "deribit": fetch_deribit,
         "bitfinex": fetch_bitfinex, "bybit": fetch_bybit}
SPOT = ("binance_spot", "okx_spot", "kraken_spot")
NOTES = {   # what each venue's history covers, beyond the counts (written into report.json)
    "hyperliquid": "complete: every main-dex and HIP-3 contract of the 2026-12-21 meta (delisted included); finished "
                   "in foreground chunks of 1000 s, main dex and HIP-3 contracts with a Binance perp first. HIP-3 "
                   "contracts delisted before any settlement return no rows (empty files).",
    "bitfinex": "complete for its bounded window (the status history is one row a minute): 63 contracts from "
                "2026-06-01, 4 from 2025-01-01 (fetched by an earlier run with that start), the rest from their "
                "later listing.",
    "bitget": "the ~200 most recent settlements the API serves; bars since 2026-06.",
    "okx": "funding of delisted contracts from the monthly archive; bars of live contracts only.",
    "okx_xperp": "OKX EEA X-Perps: the ~3 months of funding the API serves.",
    "mexc": "since 2025-04-27, the API's first settlement.",
    "kraken": "hourly funding, the last year only (the API's limit).",
    "kraken_spot": "the last 720 days only (the API's limit).",
    "gate": "contracts with a Binance perp only (the long tail is reserved).",
    "kucoin": "contracts with a Binance perp only (the long tail is reserved).",
    "dydx": "contracts with a Binance perp only (the long tail is reserved).",
}


# ---------------------------------------------------------------- universe, report, manifest

def universe():
    perps = data.universe()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "binance_universe.json").write_text(json.dumps(perps))
    log(f"{len(perps)} Binance USDT-M perps in the archive (delisted included)")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def report():
    """Per venue: contracts, files, first/last settlement and bar, gaps; writes report.json and manifest.json."""
    out, manifest = {}, {}
    for venue in FETCH:
        vdir = OUT / venue
        if venue == "bybit":
            out[venue] = {"status": "not obtainable", "detail": json.loads((vdir / "not_obtainable.json").read_text())
                          ["conclusion"] if (vdir / "not_obtainable.json").exists() else "not run"}
            continue
        c = pd.read_csv(vdir / "contracts.csv") if (vdir / "contracts.csv").exists() else pd.DataFrame()
        v = {"contracts_in_scope": len(c), "funding_files": 0, "funding_nonempty": 0, "bars_files": 0,
             "bars_nonempty": 0, "settlements": 0, "bars": 0, "first_funding": None, "last_funding": None,
             "first_bar": None, "last_bar": None, "funding_gaps_over_2x_interval": 0, "files_with_funding_gaps": 0,
             "intervals_h": {}}
        files = {}
        for kind in ("funding", "bars"):
            for p in sorted((vdir / kind).glob("*.parquet")) if (vdir / kind).exists() else []:
                df = pd.read_parquet(p)
                rel = p.relative_to(OUT).as_posix()
                files[rel] = {"rows": len(df), "sha256": sha256(p),
                              "first": int(df.t.min()) if len(df) else None, "last": int(df.t.max()) if len(df) else None}
                v[f"{kind}_files"] += 1
                if not len(df):
                    continue
                v[f"{kind}_nonempty"] += 1
                key = "settlements" if kind == "funding" else "bars"
                v[key] += len(df)
                lo, hi = ("first_funding", "last_funding") if kind == "funding" else ("first_bar", "last_bar")
                v[lo] = min(x for x in (v[lo], int(df.t.min())) if x is not None)
                v[hi] = max(x for x in (v[hi], int(df.t.max())) if x is not None)
                if kind == "funding":
                    gaps = (df.t.diff() / HOUR).iloc[1:]
                    big = int((gaps > 2 * df.interval_h.iloc[1:]).sum())
                    v["funding_gaps_over_2x_interval"] += big
                    v["files_with_funding_gaps"] += big > 0
                    for ih, n in df.interval_h.value_counts().items():
                        v["intervals_h"][str(int(ih))] = v["intervals_h"].get(str(int(ih)), 0) + int(n)
        for k in ("first_funding", "last_funding", "first_bar", "last_bar"):
            if v[k] is not None:
                v[k] = datetime.fromtimestamp(v[k] / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
        v["status"] = "obtained" if (v["funding_nonempty"] or (venue in SPOT and v["bars_nonempty"])) else "not obtained"
        out[venue] = v
        manifest[venue] = files
    for venue, note in NOTES.items():
        if venue in out:
            out[venue]["note"] = note
    body = {"window": [START_MS, END_MS], "venues": out}
    if GUARD.exists():
        g = pd.read_csv(GUARD, dtype={"symbol": str})
        body["identity_guard"] = {
            "verdicts": {k: int(n) for k, n in g.verdict.value_counts().items()},
            "by_venue": {v: {k: int(n) for k, n in x.verdict.value_counts().items()} for v, x in g.groupby("venue")},
            "failures_dropped": g[g.verdict == "fail"][["venue", "symbol", "asset", "multiplier", "overlap_days",
                                                        "median_abs_log_ratio"]].to_dict("records")}
    for name, p in (("panel_funding_hourly", PANEL_FUNDING), ("panel_bars_daily", PANEL_BARS)):
        if p.exists():
            import pyarrow.parquet as pq
            md = pq.ParquetFile(p).metadata
            body[name] = {"rows": md.num_rows, "sha256": sha256(p)}
    (OUT / "report.json").write_text(json.dumps(body, indent=1))
    m = {"files": manifest}
    m["sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    (OUT / "manifest.json").write_text(json.dumps(m, indent=0, sort_keys=True))
    for venue, v in out.items():
        log(venue, json.dumps(v)[:400])
    log(f"manifest sha256 {m['sha256']}")


# ---------------------------------------------------------------- normalised point-in-time panel

FIXED_INTERVAL_H = {"hyperliquid": 1.0, "dydx": 1.0, "lighter": 1.0, "kraken": 1.0, "deribit": 1.0, "bitfinex": 8.0}
VENUE_INTERVAL = ("binance", "mexc")          # the venue states each settlement's interval: kept as written
PERP_VENUES = tuple(v for v in FETCH if v not in SPOT and v != "bybit")
PANEL_FUNDING = OUT / "panel_funding_hourly.parquet"
PANEL_BARS = OUT / "panel_bars_daily.parquet"
GUARD = OUT / "panel_identity_guard.csv"
NOISY_DEV = 0.25    # 5-25% median close deviation: the same asset with stale closes (illiquid dYdX, Kraken spot and
#                     Lighter markets print no trade for hours), kept and flagged "noisy"; above 25% another asset





def renormalise(venue, df):
    """A funding file through funding_frame again: fixed-interval venues get their interval, venues that state it
    keep it, the others are re-inferred (so files written before the interval rule changed agree with it)."""
    if venue in FIXED_INTERVAL_H:
        return funding_frame(df.t, df.rate, np.full(len(df), FIXED_INTERVAL_H[venue]))
    if venue in VENUE_INTERVAL:
        return funding_frame(df.t, df.rate, df.interval_h)
    return funding_frame(df.t, df.rate)


def hourly(df):
    """One row per hour a settlement covers: the settlement at t (rounded to the hour) covers the interval_h hours
    ending at t; `settled` marks the hour that ends at the settlement itself. `hour` is the start of each hour, so the
    rate of [hour, hour + 1 h) is known at hour + 1 h at the latest (point in time: use it only after the settlement)."""
    if df.empty:
        return pd.DataFrame({"hour": pd.Series(dtype="int64"), "rate_per_hour": pd.Series(dtype=float),
                             "interval_h": pd.Series(dtype=float), "settled": pd.Series(dtype=bool),
                             "settle_ms": pd.Series(dtype="int64")})
    end = (df.t.to_numpy() + HOUR // 2) // HOUR * HOUR
    n = df.interval_h.to_numpy().round().astype("int64").clip(1)
    rep = np.repeat(np.arange(len(df)), n)
    k = n[rep] - (np.arange(len(rep)) - (np.cumsum(n) - n)[rep])  # hours back from the settlement: m .. 1
    out = pd.DataFrame({"hour": end[rep] - k * HOUR, "rate_per_hour": df.rate_per_hour.to_numpy()[rep],
                        "interval_h": df.interval_h.to_numpy()[rep], "settled": k == 1, "settle_ms": end[rep]})
    return out.drop_duplicates("hour", keep="last").reset_index(drop=True)   # a schedule change overlaps: newest wins


def guard_rows(bars_by_asset, ref):
    """Identity check of every (venue, symbol) against the Binance perp of its asset: rows of venue, symbol, asset,
    multiplier, overlap days, median |log ratio| and verdict (pass under 5%, noisy under NOISY_DEV, fail above it,
    unchecked when they overlap on fewer than 10 days, ref for the Binance perp itself, x for assets with no Binance
    perp)."""
    rows = []
    for (venue, symbol, asset, mult), b in bars_by_asset:
        rec = {"venue": venue, "symbol": symbol, "asset": asset, "multiplier": mult, "overlap_days": 0,
               "median_abs_log_ratio": np.nan}
        if venue == "binance":
            rec["verdict"] = "ref"
        elif str(asset).startswith("X:"):
            rec["verdict"] = "x"
        else:
            r = ref.get(asset)
            if r is None or b.empty:
                rec["verdict"] = "unchecked"
            else:
                j = b.set_index("t").close.mul(mult).to_frame("a").join(r.set_index("t").close.rename("b"),
                                                                        how="inner")
                ok = j.a.gt(0) & j.b.gt(0)
                rec["overlap_days"] = int(ok.sum())
                if ok.sum():
                    rec["median_abs_log_ratio"] = float(np.median(np.abs(np.log(j.a[ok] / j.b[ok]))))
                rec["verdict"] = ("unchecked" if ok.sum() < 10 else
                                  "pass" if allvenue.price_guard(j.a, j.b) else
                                  "noisy" if allvenue.price_guard(j.a, j.b, max_ratio_dev=NOISY_DEV) else "fail")
        rows.append(rec)
    return pd.DataFrame(rows)


def contracts_of(venue, perps=None):
    """A venue's contracts.csv with asset and multiplier recomputed by the current lab.allvenue.identity (from the
    stored base), so a rule fix reaches files fetched before it; out-of-scope rows (asset None) are dropped."""
    p = OUT / venue / "contracts.csv"
    if not p.exists():
        return pd.DataFrame(columns=["symbol", "asset", "multiplier"])
    c = pd.read_csv(p, dtype={"symbol": str, "base": str}, keep_default_na=False, na_values={"multiplier": [""]})
    perps = binance_perps() if perps is None else perps
    ids = [allvenue.identity(venue, s, perps, base=b or None) for s, b in zip(c.symbol, c.base)]
    c["asset"] = [i["asset"] for i in ids]
    c["multiplier"] = [i["multiplier"] for i in ids]
    return c[c.asset.notna()].reset_index(drop=True)


def read_bars(venue, sym):
    p = OUT / venue / "bars" / f"{allvenue.safe(sym)}.parquet"
    return pd.read_parquet(p) if p.exists() else bar_frame([])


def panel():
    """Write panel_bars_daily.parquet, panel_identity_guard.csv and panel_funding_hourly.parquet (contracts whose
    guard verdict is fail are dropped from both panels and listed in the guard file). Also rewrites a venue funding
    file when renormalise() changes it. Counts only: no statistic of funding or returns."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    ref = {s: read_bars("binance", s) for s in contracts_of("binance").symbol}
    items, bars = [], []
    for venue in PERP_VENUES + SPOT:
        for r in contracts_of(venue).itertuples():
            b = read_bars(venue, r.symbol)
            items.append(((venue, r.symbol, r.asset, float(r.multiplier)), b))
    guard = guard_rows(items, ref)
    guard.to_csv(GUARD, index=False)
    bad = set(zip(guard.venue[guard.verdict == "fail"], guard.symbol[guard.verdict == "fail"]))
    verdict = dict(zip(zip(guard.venue, guard.symbol), guard.verdict))
    for (venue, sym, asset, mult), b in items:
        if (venue, sym) in bad or b.empty:
            continue
        d = b.rename(columns={"t": "day"})[["day", "open", "high", "low", "close", "volume"]].copy()
        d["close_adj"] = d.close * mult
        d.insert(0, "symbol", sym)
        d.insert(0, "venue", venue)
        d.insert(0, "asset", asset)
        d["multiplier"] = mult
        d["kind"] = "spot" if venue in SPOT else "perp"
        d["guard"] = verdict[(venue, sym)]
        bars.append(d)
    pd.concat(bars, ignore_index=True).to_parquet(PANEL_BARS, index=False)
    log(f"panel bars: {sum(len(x) for x in bars)} rows, {len(bars)} contracts; guard {guard.verdict.value_counts().to_dict()}")
    schema = pa.schema([("asset", pa.string()), ("venue", pa.string()), ("symbol", pa.string()), ("hour", pa.int64()),
                        ("rate_per_hour", pa.float64()), ("interval_h", pa.float64()), ("settled", pa.bool_()),
                        ("settle_ms", pa.int64()), ("guard", pa.string())])
    tmp, n, rewritten = PANEL_FUNDING.with_suffix(".part"), 0, 0
    with pq.ParquetWriter(tmp, schema, compression="zstd") as w:
        for venue in PERP_VENUES:
            frames = []
            for r in contracts_of(venue).itertuples():
                if (venue, r.symbol) in bad:
                    continue
                p = OUT / venue / "funding" / f"{allvenue.safe(r.symbol)}.parquet"
                if not p.exists():
                    continue
                f0 = pd.read_parquet(p)
                f = renormalise(venue, f0)
                if not f.equals(f0.reset_index(drop=True)[FUND_COLS]):
                    write(venue, "funding", r.symbol, f)
                    rewritten += 1
                h = hourly(f)
                if h.empty:
                    continue
                h.insert(0, "symbol", r.symbol)
                h.insert(0, "venue", venue)
                h.insert(0, "asset", r.asset)
                h["guard"] = verdict.get((venue, r.symbol), "unchecked")
                frames.append(h[schema.names])
            if frames:
                x = pd.concat(frames, ignore_index=True)
                w.write_table(pa.Table.from_pandas(x, schema=schema, preserve_index=False), row_group_size=2_000_000)
                n += len(x)
                log(f"panel funding {venue}: {len(x)} hour rows, {len(frames)} contracts")
    tmp.replace(PANEL_FUNDING)
    log(f"panel funding: {n} hour rows; {rewritten} venue funding files renormalised; {len(bad)} guard failures "
        f"dropped (listed in {GUARD.name})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["universe", "fetch", "report", "panel"])
    ap.add_argument("venue", nargs="?", choices=sorted(FETCH))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pause", type=float, default=0.2)
    ap.add_argument("--only", default="")
    ap.add_argument("--budget", type=float, default=1400, help="seconds after which no new contract is started")
    a = ap.parse_args()
    a.only = set(filter(None, a.only.split(",")))
    if a.cmd == "universe":
        return universe()
    if a.cmd == "report":
        return report()
    if a.cmd == "panel":
        return panel()
    if not a.venue:
        ap.error("fetch needs a venue")
    FETCH[a.venue](a)


if __name__ == "__main__":
    main()
