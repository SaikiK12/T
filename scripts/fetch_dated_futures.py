"""Dated (delivery) futures daily bars for the Track A basis lane (edge campaign 1). Public, keyless, resumable.

One file per contract, data/allvenue_funding/dated/<venue>/<SYMBOL>.parquet with the columns of the all-venue panel
(scripts/fetch_allvenue_funding.py): t (UTC day open, ms), open, high, low, close, volume (as the venue reports it:
base units for linear contracts, contracts for inverse ones). Plus data/allvenue_funding/dated/<venue>/contracts.csv:
symbol, base, quote, margin (linear or inverse), asset (lab/allvenue.py key), multiplier, expiry_ms, expiry_source,
status, rows, first_t, last_t. Window as the panel: bars that opened on or after 2021-01-01 and closed by 2026-12-01.

| venue | source | contracts | expired included |
|---|---|---|---|
| binance_um | data.binance.vision futures/um klines 1d (S3 listing) | USDT/BUSD-margined quarterlies (BTCUSDT_250328) | yes |
| binance_cm | data.binance.vision futures/cm klines 1d | coin-margined quarterlies (BTCUSD_250328) | yes |
| deribit | get_tradingview_chart_data, 1 h bars built into UTC days | BTC and ETH inverse futures (BTC-28MAR25) | yes: every Friday 2021-01..2027-12 is probed by name, since get_instruments(expired=true) lists only the latest expiry |
| kraken | futures.kraken.com charts 1d | FI_ inverse and FF_ linear (FI_XBTUSD_220325) | yes: every Friday probed by name for XBT and ETH, plus the live FF_ list |
| okx | /api/v5/market/history-candles 1Dutc | live FUTURES of bases with a Binance perp | no: OKX refuses candles of settled contracts (code 50047) |

Expiry: Binance, Deribit and Kraken deliver at 08:00 UTC on the date in the name (Kraken's live instruments state
lastTradingTime 08:00Z; Deribit's expiration_timestamp is 08:00 UTC). expiry_source says whether expiry_ms is the
venue's stated value or the name date at 08:00 UTC. A probed name with no bars is kept in contracts.csv with status
no_data and no parquet file. Data collection only: no basis or return statistic is computed here.

usage: python scripts/fetch_dated_futures.py VENUE [--workers 4] [--budget 1000]     VENUE: binance_um binance_cm
       deribit kraken okx all
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allvenue, data  # noqa: E402
from scripts import fetch_allvenue_funding as fa  # noqa: E402

OUT = fa.OUT / "dated"
DAY, HOUR = fa.DAY, fa.HOUR
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
log = fa.log


def name_expiry(yymmdd):
    """08:00 UTC of a YYMMDD date, ms."""
    d = datetime.strptime(yymmdd, "%y%m%d").replace(hour=8, tzinfo=timezone.utc)
    return int(d.timestamp() * 1000)


def fridays(start="2021-01-01", end="2027-12-31"):
    d = datetime.fromisoformat(start)
    d += timedelta(days=(4 - d.weekday()) % 7)
    out = []
    while d <= datetime.fromisoformat(end):
        out.append(d)
        d += timedelta(days=7)
    return out


def deribit_name(base, d):
    return f"{base}-{d.day}{MONTHS[d.month - 1]}{d:%y}"


def path(venue, sym):
    return OUT / venue / f"{allvenue.safe(sym)}.parquet"


def finish(venue, rows):
    """Add rows/first/last of the files on disk and write contracts.csv."""
    for r in rows:
        p = path(venue, r["symbol"])
        df = pd.read_parquet(p) if p.exists() else None
        r["rows"] = len(df) if df is not None else 0
        r["first_t"] = int(df.t.min()) if df is not None and len(df) else None
        r["last_t"] = int(df.t.max()) if df is not None and len(df) else None
        if df is None and r.get("status") not in ("no_data", "error"):
            r["status"] = "pending"
    (OUT / venue).mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / venue / "contracts.csv", index=False)
    log(f"{venue}: {len(rows)} contracts listed, {sum(1 for r in rows if r['rows'])} with bars")


def prior(venue):
    """status of contracts already probed (no_data is final, so a rerun does not ask again)."""
    p = OUT / venue / "contracts.csv"
    if not p.exists():
        return {}
    c = pd.read_csv(p, dtype={"symbol": str})
    return dict(zip(c.symbol, c.status))


def run(venue, rows, fetch_one, workers, budget):
    """fetch_one(row) -> bar frame or None (no such contract). Resumable: skips written files and no_data names."""
    t0, seen = time.monotonic(), prior(venue)
    todo = [r for r in rows if not path(venue, r["symbol"]).exists() and seen.get(r["symbol"]) != "no_data"]
    for r in rows:
        if seen.get(r["symbol"]) == "no_data" and not path(venue, r["symbol"]).exists():
            r["status"] = "no_data"
    log(f"{venue}: {len(rows)} names, {len(todo)} to fetch")

    def one(r):
        if time.monotonic() - t0 > budget:
            return r, "deferred"
        try:
            b = fetch_one(r)
        except Exception as e:  # noqa: BLE001 - one contract must not stop the others
            return r, f"error {type(e).__name__}: {e}"[:200]
        if b is None or b.empty:
            r["status"] = "no_data"
            return r, "no_data"
        _write(venue, r["symbol"], b)
        return r, len(b)

    errs = 0
    with ThreadPoolExecutor(workers) as ex:
        for i, (r, st) in enumerate(ex.map(one, todo), 1):
            if str(st).startswith("error"):
                errs += 1
                log(f"{venue} {r['symbol']}: {st}")
            if i % 50 == 0 or i == len(todo):
                log(f"{venue} {i}/{len(todo)} {r['symbol']}: {st}")
    finish(venue, rows)
    with open(OUT / venue / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "todo": len(todo),
                            "errors": errs}) + "\n")


def _write(venue, sym, df):
    p = path(venue, sym)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    df.to_parquet(tmp, index=False)
    tmp.replace(p)


# ---------------------------------------------------------------- Binance archive

def binance_names(market):
    """Dated contract names in the archive (monthly or daily klines), expiry on or after 2021-01-01."""
    names = set()
    for freq in ("monthly", "daily"):
        _, prefixes = data._list(f"data/futures/{market}/{freq}/klines/")
        names |= {p.rstrip("/").rsplit("/", 1)[1] for p in prefixes}
    out = []
    for n in sorted(names):
        head, _, tail = n.rpartition("_")
        if head and len(tail) == 6 and tail.isdigit() and name_expiry(tail) >= fa.START_MS:
            out.append(n)
    return out


def fetch_binance(market, a):
    venue = f"binance_{market}"
    perps = fa.binance_perps()
    rows = []
    for n in binance_names(market):
        pair, _, tail = n.rpartition("_")
        quote = next(q for q in ("USDT", "BUSD", "USDC", "USD") if pair.endswith(q))
        base = pair[: -len(quote)]
        ident = allvenue.identity("binance", base + "USDT", perps)
        rows.append({"symbol": n, "base": base, "quote": quote, "margin": "inverse" if market == "cm" else "linear",
                     "asset": ident["asset"], "multiplier": ident["multiplier"], "expiry_ms": name_expiry(tail),
                     "expiry_source": "name date 08:00 UTC (Binance delivery time)",
                     "status": "expired" if name_expiry(tail) < fa.END_MS else "live"})
    raw = OUT / venue / "raw"

    def one(r):
        keys = fa.binance_keys(f"data/futures/{market}/%s/klines/{r['symbol']}/1d/", "klines", r["symbol"])
        frames = [data.parse(p, "klines") for p in (data.fetch(k, raw) for k in keys) if p is not None]
        return fa.bar_frame(pd.concat(frames, ignore_index=True)[fa.BAR_COLS]) if frames else None

    run(venue, rows, one, a.workers, a.budget)


# ---------------------------------------------------------------- Deribit

def fetch_deribit(a):
    from lab import deribit
    perps = fa.binance_perps()
    live = {}
    for cur in ("BTC", "ETH"):
        for exp in ("false", "true"):
            for x in deribit._get("get_instruments", currency=cur, kind="future", expired=exp) or []:
                if x.get("settlement_period") != "perpetual":
                    live[x["instrument_name"]] = x
    names = {}
    for base in ("BTC", "ETH"):
        for d in fridays():
            names[deribit_name(base, d)] = (base, int(d.replace(hour=8, tzinfo=timezone.utc).timestamp() * 1000))
    for n, x in live.items():
        names[n] = (x["base_currency"], int(x["expiration_timestamp"]))
    rows = []
    for n, (base, exp) in sorted(names.items(), key=lambda kv: (kv[1][1], kv[0])):
        if exp < fa.START_MS:
            continue
        ident = allvenue.identity("deribit", n, perps, base=base)
        rows.append({"symbol": n, "base": base, "quote": "USD", "margin": "inverse", "asset": ident["asset"],
                     "multiplier": ident["multiplier"], "expiry_ms": exp,
                     "expiry_source": "get_instruments" if n in live else "name date 08:00 UTC (Deribit expiry)",
                     "status": "live" if exp >= fa.END_MS else "expired"})

    def one(r):
        exp = int(r["expiry_ms"])
        lo, hi = max(fa.START_MS, exp - 420 * DAY), min(exp, fa.END_MS)
        if hi <= lo:
            return None
        try:                                    # one daily call finds the first traded day (or that there is none)
            c = deribit._get("get_tradingview_chart_data", instrument_name=r["symbol"], start_timestamp=lo,
                             end_timestamp=hi, resolution="1D")
        except RuntimeError:
            return None
        ticks = [t for t, v in zip(c.get("ticks", []), c.get("volume", [])) if v]
        if c.get("status") == "no_data" or not ticks:
            return None
        parts, t = [], max(lo, ticks[0] - DAY)
        time.sleep(deribit.PACE)
        while t < hi:
            e = min(t + 150 * DAY, hi)
            c = deribit._get("get_tradingview_chart_data", instrument_name=r["symbol"], start_timestamp=t,
                             end_timestamp=e, resolution="60")
            parts.append(pd.DataFrame({"t": c.get("ticks", []), **{k: c.get(k, []) for k in
                                                                     ("open", "high", "low", "close", "volume")}}))
            time.sleep(deribit.PACE)
            t = e
        return fa.daily_from_hourly(pd.concat(parts, ignore_index=True))

    run("deribit", rows, one, min(a.workers, 2), a.budget)


# ---------------------------------------------------------------- Kraken

KRAKEN = "https://futures.kraken.com"


def fetch_kraken(a):
    perps = fa.binance_perps()
    inst = fa.get(f"{KRAKEN}/derivatives/api/v3/instruments")["instruments"]
    live = {x["symbol"]: x for x in inst if x["symbol"][:3] in ("FF_", "FI_")}
    names = {}
    for pre in ("FI_", "FF_"):
        for base in ("XBT", "ETH"):
            for d in fridays(end="2027-06-30"):
                names[f"{pre}{base}USD_{d:%y%m%d}"] = None
    names.update({n: x for n, x in live.items()})
    rows = []
    for n in sorted(names):
        pre, rest = n[:3], n[3:]
        pair, _, tail = rest.rpartition("_")
        if not (len(tail) == 6 and tail.isdigit()):
            continue
        x = live.get(n)
        exp = (int(datetime.fromisoformat(x["lastTradingTime"].replace("Z", "+00:00")).timestamp() * 1000)
               if x and x.get("lastTradingTime") else name_expiry(tail))
        if exp < fa.START_MS:
            continue
        ident = allvenue.identity("kraken", "PF_" + pair, perps)
        rows.append({"symbol": n, "base": ident["base"], "quote": "USD", "margin": "inverse" if pre == "FI_" else
                     "linear", "asset": ident["asset"], "multiplier": ident["multiplier"], "expiry_ms": exp,
                     "expiry_source": "instruments lastTradingTime" if x else "name date 08:00 UTC",
                     "status": "live" if x else "expired"})

    def one(r):
        d = fa.get(f"{KRAKEN}/api/charts/v1/trade/{r['symbol']}/1d?from={fa.START_MS // 1000}").get("candles") or []
        time.sleep(a.pause)
        if not d:
            return None
        b = pd.DataFrame({"t": [int(x["time"]) for x in d],
                          **{c: [float(x[c]) for x in d] for c in ("open", "high", "low", "close", "volume")}})
        return fa.bar_frame(b)

    run("kraken", rows, one, min(a.workers, 2), a.budget)


# ---------------------------------------------------------------- OKX (live only)

OKX_ALIASES = ("this_week", "next_week", "this_month", "next_month", "quarter", "next_quarter")


def fetch_okx(a):
    perps = fa.binance_perps()
    rows = []
    for x in fa.okx("public/instruments?instType=FUTURES"):
        if "XPERP" in x["instId"] or x.get("alias") not in OKX_ALIASES:
            continue                            # X-Perps (five-year EEA contracts) are perps: okx_xperp in the panel
        fam = x.get("instFamily") or x.get("uly") or ""
        base, _, quote = fam.partition("-")
        ident = allvenue.identity("okx", f"{base}-{quote}-SWAP", perps)
        if not ident["asset"] or ident["asset"].startswith("X:"):
            continue                            # pre-IPO and other non-crypto futures with no Binance perp
        rows.append({"symbol": x["instId"], "base": base, "quote": quote,
                     "margin": "linear" if x.get("ctType") == "linear" else "inverse", "asset": ident["asset"],
                     "multiplier": ident["multiplier"], "expiry_ms": int(x["expTime"]),
                     "expiry_source": "instruments expTime", "status": "live", "alias": x.get("alias"),
                     "list_ms": int(x.get("listTime") or 0),
                     "ct_val": x.get("ctVal"), "ct_val_ccy": x.get("ctValCcy")})

    def one(r):
        b = fa.okx_candles(r["symbol"])
        b = b[b.t >= r["list_ms"] // DAY * DAY].reset_index(drop=True)   # some ids return bars from before
        return b if len(b) else None                                     # their listing: dropped

    run("okx", rows, one, min(a.workers, 2), a.budget)


VENUES = {"binance_um": lambda a: fetch_binance("um", a), "binance_cm": lambda a: fetch_binance("cm", a),
          "deribit": fetch_deribit, "kraken": fetch_kraken, "okx": fetch_okx}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("venue", choices=sorted(VENUES) + ["all"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pause", type=float, default=0.2)
    ap.add_argument("--budget", type=float, default=1000, help="seconds after which no new contract is started")
    a = ap.parse_args(argv)
    for v in (VENUES if a.venue == "all" else [a.venue]):
        VENUES[v](a)


if __name__ == "__main__":
    main()
