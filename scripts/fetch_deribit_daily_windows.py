"""Every Deribit BTC and ETH option trade in a fixed daily window, 07:00-11:00 UTC, kept whole (one row per trade).

Why: the one-day straddle premium on event days (lane d_event_vol_v1, R751) needs the option prices and IVs around the
08:00 UTC expiry and the 08:30 ET (12:30/13:30 UTC) US releases; the window D 07:00-11:00 holds the pre-release
entry hour. Pages through the public history server like scripts/fetch_deribit_trades.py (pages of 1,000 trades in
time order, restart inside the last millisecond, drop trade ids already seen).

Source: https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time (no key). Measured 2026-12-21:
the server returns no option trades before 2024-11-21 (first BTC trade 2024-11-21 00:00:02 UTC), so --start defaults
to that day.

Files (gitignored):
- data/deribit_windows/<CUR>/<YYYY-MM>.parquet: every option trade with timestamp in [D 07:00, D 11:00) UTC for the
  days of that month inside [--start, --end]; all fields of the API (missing ones null). Written atomically; a month
  file present means that month is done, so a rerun resumes.
- data/deribit_windows/manifest.json: per currency and day, trades and requests; per month, the days covered.
Data collection only.

usage: python scripts/fetch_deribit_daily_windows.py [--currencies BTC,ETH] [--start 2024-11-21] [--end 2026-12-20]
           [--workers 4] [--months N] [--minutes M]
"""
import argparse
import json
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "deribit_windows"
URL = ("https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency={cur}&kind=option"
       "&start_timestamp={a}&end_timestamp={b}&count=1000&sorting=asc")
SOURCE = "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time"
WINDOW_H = (7, 11)                     # [07:00, 11:00) UTC
COLS = {"trade_id": "string", "trade_seq": "Int64", "timestamp": "int64", "instrument_name": "string",
        "price": "float64", "mark_price": "float64", "iv": "float64", "index_price": "float64",
        "direction": "string", "tick_direction": "Int64", "amount": "float64", "contracts": "float64",
        "block_trade_id": "string", "block_trade_leg_count": "Int64", "block_rfq_id": "Int64",
        "combo_id": "string", "combo_trade_id": "string", "liquidation": "string"}
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)
_lock = threading.Lock()


def http(url, tries=6, pause=0.05):
    delay = 2.0
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lab/1", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.loads(r.read())
            time.sleep(pause)          # polite pacing per thread
            return body["result"]
        except Exception:  # noqa: BLE001 - retried, then raised
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2


def trades(cur, a, b, get=http):
    """Every trade with a <= timestamp <= b, in time order, each once; and the number of requests made."""
    out, seen, start, n = [], set(), a, 0
    while True:
        r = get(URL.format(cur=cur, a=start, b=b))
        n += 1
        page = [x for x in r["trades"] if x["trade_id"] not in seen]
        out += page
        seen.update(x["trade_id"] for x in page)
        if not r.get("has_more") or not r["trades"]:
            return out, n
        last = r["trades"][-1]["timestamp"]
        if not page and last == start:
            raise RuntimeError(f"{cur}: more than one page of trades in millisecond {start}")
        start = last                       # restart inside the last millisecond; seen ids are dropped


def window(day):
    """[07:00, 11:00) UTC of a day as inclusive epoch-ms bounds for the API."""
    d = pd.Timestamp(day)
    a = d + pd.Timedelta(hours=WINDOW_H[0])
    b = d + pd.Timedelta(hours=WINDOW_H[1])
    return int(a.value // 1_000_000), int(b.value // 1_000_000) - 1


def frame(rows):
    """Trades to a frame with a fixed schema (every API field, missing ones null), sorted by time and trade id."""
    df = pd.DataFrame(rows, columns=list(COLS))
    for c, t in COLS.items():
        if t == "string":
            df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and v != v) else str(v))
        df[c] = df[c].astype(t)
    return df.sort_values(["timestamp", "trade_id"], kind="stable").reset_index(drop=True)


def write(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def month_days(ym, start, end):
    a = max(pd.Timestamp(ym + "-01"), pd.Timestamp(start))
    b = min(pd.Timestamp(ym + "-01") + pd.offsets.MonthEnd(0), pd.Timestamp(end))
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(a, b, freq="D")]


def month(cur, ym, start, end, out=OUT, get=http):
    """Fetch one currency-month; None when its file already exists."""
    path = out / cur / f"{ym}.parquet"
    if path.exists():
        return None
    rows, per_day = [], {}
    for day in month_days(ym, start, end):
        a, b = window(day)
        got, n = trades(cur, a, b, get)
        got = [x for x in got if a <= x["timestamp"] <= b]
        rows += got
        per_day[day] = {"trades": len(got), "requests": n}
    df = frame(rows)
    write(df, path)
    return {"trades": len(df), "requests": sum(v["requests"] for v in per_day.values()), "days": per_day}


def load_manifest(out=OUT):
    p = out / "manifest.json"
    return json.loads(p.read_text()) if p.exists() else {"source": SOURCE, "window_utc": list(WINDOW_H), "months": {}}


def save_manifest(m, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    p = out / "manifest.json"
    tmp = p.with_name(p.name + ".part")
    m["months"] = dict(sorted(m["months"].items()))
    tmp.write_text(json.dumps(m, indent=1))
    tmp.replace(p)


def main(argv=None, out=OUT, get=http):
    ap = argparse.ArgumentParser()
    ap.add_argument("--currencies", default="BTC,ETH")
    ap.add_argument("--start", default="2024-11-21")
    ap.add_argument("--end", default="2026-12-20")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--months", type=int, default=0, help="at most N currency-months this call (0: all)")
    ap.add_argument("--minutes", type=float, default=0, help="start no new month after M minutes (0: no limit)")
    a = ap.parse_args(argv)
    months = [str(p) for p in pd.period_range(a.start[:7], a.end[:7], freq="M")]
    jobs = [(c, m) for m in months for c in a.currencies.split(",") if not (out / c / f"{m}.parquet").exists()]
    if a.months:
        jobs = jobs[: a.months]
    man = load_manifest(out)
    man.update({"start": a.start, "end": a.end})
    t0 = time.time()
    log(f"{len(jobs)} currency-months to fetch")

    def one(job):
        cur, ym = job
        if a.minutes and time.time() - t0 > a.minutes * 60:
            return
        s = time.time()
        try:
            info = month(cur, ym, a.start, a.end, out, get)
        except Exception as e:  # noqa: BLE001 - logged; the month is retried on the next run
            log(f"{cur} {ym}: failed: {type(e).__name__}: {e}")
            return
        if info is None:
            return
        zero = [d for d, v in info["days"].items() if v["trades"] == 0]
        log(f"{cur} {ym}: {info['trades']} trades, {info['requests']} requests, {len(info['days'])} days, "
            f"{len(zero)} empty, {time.time() - s:.0f} s")
        with _lock:
            man["months"][f"{cur}/{ym}"] = info | {"fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                  "seconds": round(time.time() - s, 1)}
            save_manifest(man, out)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, jobs))
    left = [(c, m) for m in months for c in a.currencies.split(",") if not (out / c / f"{m}.parquet").exists()]
    log(f"done in {time.time() - t0:.0f} s; {len(left)} currency-months left")
    return len(left)


if __name__ == "__main__":
    main()
