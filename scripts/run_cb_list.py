"""R1455: fade a Coinbase spot listing on the Binance USDT perp that already trades.

usage:
  python scripts/run_cb_list.py fetch
  python scripts/run_cb_list.py read
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.prereg import verify  # noqa: E402

LANE = ROOT / "experiments" / "cb_list_v1"
DATA = ROOT / "data" / "cb_list_v1"
VISION = "https://data.binance.vision/data/futures/um"
UA = "Mozilla/5.0 (research; SaikiK12/T)"
SKIP = {
    "USDT", "USDC", "DAI", "BUSD", "TUSD", "USDP", "GUSD", "PAX", "PYUSD", "EUROC", "EURC",
    "USDS", "USD1", "UST", "PAXG", "WBTC", "TBTC", "CBETH", "JITOSOL", "MSOL", "LSETH",
}
ALIAS = {
    "MATIC": ["MATICUSDT", "POLUSDT"],
    "RNDR": ["RNDRUSDT", "RENDERUSDT"],
    "RENDER": ["RENDERUSDT", "RNDRUSDT"],
    "SHIB": ["1000SHIBUSDT", "SHIBUSDT"],
    "PEPE": ["1000PEPEUSDT", "PEPEUSDT"],
    "BONK": ["1000BONKUSDT", "BONKUSDT"],
    "FLOKI": ["1000FLOKIUSDT", "FLOKIUSDT"],
    "LUNC": ["1000LUNCUSDT"],
    "XEC": ["1000XECUSDT"],
    "SATS": ["1000SATSUSDT"],
    "RATS": ["1000RATSUSDT"],
    "MOG": ["1000000MOGUSDT", "MOGUSDT"],
    "CORECHAIN": ["COREUSDT"],
    "ZETACHAIN": ["ZETAUSDT"],
    "RONIN": ["RONINUSDT"],
    "DYDX": ["DYDXUSDT"],
    "MANTLE": ["MNTUSDT"],
    "JUPITER": ["JUPUSDT"],
    "BEAM": ["BEAMXUSDT", "BEAMUSDT"],
}
TAKER = 0.0005
HALF_SPREAD = 0.0001
HOLD_H = 24
DELAY_MIN = 5
START = datetime(2021, 1, 1, tzinfo=timezone.utc)
END = datetime(2026, 9, 30, 23, 59, tzinfo=timezone.utc)
NOTIONAL = 1000.0  # EUR per leg; 2,000 EUR account, 1x, two legs
CAPITAL = 2000.0


def parse_utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def symbols_for(coin: str) -> list[str]:
    return ALIAS.get(coin, [f"{coin}USDT"])


def load_events(path=LANE / "events.csv"):
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seen = set()
    out = []
    for r in rows:
        t = parse_utc(r["notice_utc"])
        coin = r["coin"].strip().upper()
        if t < START or t > END or coin in SKIP or coin in seen:
            continue
        seen.add(coin)
        out.append({"notice_utc": t, "coin": coin, "title": r["title"]})
    return out


def entry_exit(notice: datetime):
    ready = notice + timedelta(minutes=DELAY_MIN)
    entry = ready.replace(minute=0, second=0, microsecond=0)
    if entry < ready:
        entry += timedelta(hours=1)
    return entry, entry + timedelta(hours=HOLD_H)


def _get(url: str) -> bytes | None:
    req = Request(url, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=60) as r:
            return r.read()
    except HTTPError as e:
        if e.code == 404:
            return None
        raise


def _unzip_csv(blob: bytes) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = z.namelist()[0]
        text = z.read(name).decode()
    rows = list(csv.reader(io.StringIO(text)))
    if rows and rows[0] and not rows[0][0].replace(".", "", 1).isdigit():
        rows = rows[1:]
    return rows


def kline_path(sym, year, month):
    return DATA / "klines" / f"{sym}-1h-{year:04d}-{month:02d}.csv"


def fund_path(sym, year, month):
    return DATA / "funding" / f"{sym}-funding-{year:04d}-{month:02d}.csv"


def trade_path(sym, day):
    return DATA / "aggTrades" / f"{sym}-aggTrades-{day}.csv"


def fetch_month_klines(sym, year, month):
    dest = kline_path(sym, year, month)
    if dest.exists():
        return dest
    url = f"{VISION}/monthly/klines/{sym}/1h/{sym}-1h-{year:04d}-{month:02d}.zip"
    blob = _get(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if blob is None:
        dest.write_text("", encoding="utf-8")
        return dest
    rows = _unzip_csv(blob)
    with dest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["open_time", "open", "close"])
        for r in rows:
            w.writerow([r[0], r[1], r[4]])
    return dest


def fetch_month_funding(sym, year, month):
    dest = fund_path(sym, year, month)
    if dest.exists():
        return dest
    url = f"{VISION}/monthly/fundingRate/{sym}/{sym}-fundingRate-{year:04d}-{month:02d}.zip"
    blob = _get(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if blob is None:
        dest.write_text("", encoding="utf-8")
        return dest
    rows = _unzip_csv(blob)
    with dest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["calc_time", "funding"])
        for r in rows:
            # vision: calc_time, funding_interval_hours, last_funding_rate  OR calc_time, funding_rate
            rate = r[2] if len(r) > 2 else r[1]
            w.writerow([r[0], rate])
    return dest


def fetch_day_trades(sym, day: datetime):
    key = day.strftime("%Y-%m-%d")
    dest = trade_path(sym, key)
    if dest.exists():
        return dest
    url = f"{VISION}/daily/aggTrades/{sym}/{sym}-aggTrades-{key}.zip"
    blob = _get(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if blob is None:
        dest.write_text("", encoding="utf-8")
        return dest
    rows = _unzip_csv(blob)
    with dest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "price", "qty"])
        for r in rows:
            # aggTrade: id, price, qty, first, last, time, maker
            w.writerow([r[5], r[1], r[2]])
    return dest


def months_between(a: datetime, b: datetime):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def resolve_symbol(coin, entry, exit_):
    for sym in symbols_for(coin):
        ok = True
        for y, m in months_between(entry, exit_):
            p = fetch_month_klines(sym, y, m)
            if p.stat().st_size == 0:
                ok = False
                break
        if ok:
            return sym
    return None


def load_klines(sym, entry, exit_):
    bars = {}
    for y, m in months_between(entry - timedelta(days=1), exit_ + timedelta(days=1)):
        p = kline_path(sym, y, m)
        if not p.exists() or p.stat().st_size == 0:
            continue
        with p.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                bars[int(r["open_time"])] = float(r["open"])
    return bars


def load_funding(sym, entry, exit_):
    rows = []
    for y, m in months_between(entry, exit_):
        p = fund_path(sym, y, m)
        if not p.exists() or p.stat().st_size == 0:
            continue
        with p.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                t = int(float(r["calc_time"]))
                rows.append((t, float(r["funding"])))
    return rows


def first_trade(sym, when: datetime):
    p = fetch_day_trades(sym, when)
    if not p.exists() or p.stat().st_size == 0:
        nxt = when + timedelta(days=1)
        p = fetch_day_trades(sym, nxt)
        when_ms = int(when.timestamp() * 1000)
    else:
        when_ms = int(when.timestamp() * 1000)
    if not p.exists() or p.stat().st_size == 0:
        return None
    with p.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(float(r["time"])) >= when_ms:
                return float(r["price"])
    nxt = when + timedelta(days=1)
    p2 = fetch_day_trades(sym, nxt)
    if p2.exists() and p2.stat().st_size:
        with p2.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                return float(r["price"])
    return None


def hour_ms(t: datetime) -> int:
    return int(t.timestamp() * 1000)


def funding_sum(rows, entry, exit_):
    a, b = hour_ms(entry), hour_ms(exit_)
    return sum(rate for t, rate in rows if a < t <= b)


def event_pnl(coin_ret, btc_ret, fund_coin, fund_btc, cost_mult=1.0):
    # short coin, long BTC; short receives +funding when rate > 0; long BTC pays it
    gross = -coin_ret + btc_ret
    funding = fund_coin - fund_btc
    cost = 4 * (TAKER + HALF_SPREAD) * cost_mult
    return gross + funding - cost


def pick_open(bars, t: datetime):
    return bars.get(hour_ms(t))


def run_events(events, use_trades=False):
    fetch_month_klines("BTCUSDT", 2021, 1)  # ensure folder exists
    out = []
    for ev in events:
        entry, exit_ = entry_exit(ev["notice_utc"])
        if exit_ > END + timedelta(days=1):
            continue
        sym = resolve_symbol(ev["coin"], entry, exit_)
        if not sym:
            out.append({**ev, "status": "no_perp"})
            continue
        for y, m in months_between(entry, exit_):
            fetch_month_funding(sym, y, m)
            fetch_month_klines("BTCUSDT", y, m)
            fetch_month_funding("BTCUSDT", y, m)
        kb = load_klines(sym, entry, exit_)
        bb = load_klines("BTCUSDT", entry, exit_)
        c0, c1 = pick_open(kb, entry), pick_open(kb, exit_)
        b0, b1 = pick_open(bb, entry), pick_open(bb, exit_)
        if None in (c0, c1, b0, b1) or min(c0, c1, b0, b1) <= 0:
            out.append({**ev, "status": "missing_bar", "symbol": sym})
            continue
        # perp must already trade: a bar at or before notice
        if pick_open(kb, entry - timedelta(hours=1)) is None and pick_open(kb, ev["notice_utc"].replace(minute=0, second=0, microsecond=0)) is None:
            out.append({**ev, "status": "perp_too_new", "symbol": sym})
            continue
        fc = funding_sum(load_funding(sym, entry, exit_), entry, exit_)
        fb = funding_sum(load_funding("BTCUSDT", entry, exit_), entry, exit_)
        coin_ret = c1 / c0 - 1
        btc_ret = b1 / b0 - 1
        row = {
            **ev,
            "status": "ok",
            "symbol": sym,
            "entry": entry.isoformat(),
            "exit": exit_.isoformat(),
            "coin_ret": coin_ret,
            "btc_ret": btc_ret,
            "fund_coin": fc,
            "fund_btc": fb,
            "net_1x": event_pnl(coin_ret, btc_ret, fc, fb, 1),
            "net_2x": event_pnl(coin_ret, btc_ret, fc, fb, 2),
            "net_3x": event_pnl(coin_ret, btc_ret, fc, fb, 3),
        }
        if use_trades:
            tc0, tc1 = first_trade(sym, entry), first_trade(sym, exit_)
            tb0, tb1 = first_trade("BTCUSDT", entry), first_trade("BTCUSDT", exit_)
            if None not in (tc0, tc1, tb0, tb1) and min(tc0, tc1, tb0, tb1) > 0:
                row["trade_net_1x"] = event_pnl(tc1 / tc0 - 1, tb1 / tb0 - 1, fc, fb, 1)
            else:
                row["trade_net_1x"] = float("nan")
        out.append(row)
    return out


def student_t(xs):
    n = len(xs)
    if n < 2:
        return float("nan")
    mu = sum(xs) / n
    var = sum((x - mu) ** 2 for x in xs) / (n - 1)
    if var <= 0:
        return float("nan")
    return mu / math.sqrt(var / n)


def summarize(rows):
    ok = [r for r in rows if r.get("status") == "ok"]
    xs = [r["net_1x"] for r in ok]
    days = (END.date() - START.date()).days + 1
    def mean(a):
        return sum(a) / len(a) if a else float("nan")
    ranked = sorted(ok, key=lambda r: r["net_1x"], reverse=True)
    without3 = [r["net_1x"] for r in ranked[3:]]
    by_year = {}
    for r in ok:
        by_year.setdefault(r["notice_utc"].year, []).append(r["net_1x"])
    trade = [r["trade_net_1x"] for r in ok if r.get("trade_net_1x") == r.get("trade_net_1x")]
    # daily series for NW: sum of event nets on exit day, 0 otherwise — events are sparse; report event t
    verdict = "UNDECIDED"
    m1, m2 = mean(xs), mean([r["net_2x"] for r in ok])
    t = student_t(xs)
    w3 = mean(without3)
    if ok and m1 <= 0:
        verdict = "LOSES"
    elif ok and m1 > 0 and t >= 2 and m2 > 0 and w3 > 0:
        verdict = "PAYS"
    eur_day = (sum(xs) * NOTIONAL) / days if xs else 0.0
    return {
        "n_listed": len(rows),
        "n_ok": len(ok),
        "n_no_perp": sum(1 for r in rows if r.get("status") == "no_perp"),
        "n_missing": sum(1 for r in rows if r.get("status") in ("missing_bar", "perp_too_new")),
        "mean_1x": m1,
        "mean_2x": m2,
        "mean_3x": mean([r["net_3x"] for r in ok]),
        "t": t,
        "without_best_3": w3,
        "hit": mean([1.0 if x > 0 else 0.0 for x in xs]) if xs else float("nan"),
        "eur_day": eur_day,
        "trade_n": len(trade),
        "trade_mean_1x": mean(trade),
        "trade_t": student_t(trade) if trade else float("nan"),
        "by_year": {str(y): {"n": len(v), "mean": mean(v)} for y, v in sorted(by_year.items())},
        "verdict": verdict,
        "days": days,
    }


def fetch_all():
    events = load_events()
    print(f"events kept {len(events)}")
    for i, ev in enumerate(events, 1):
        entry, exit_ = entry_exit(ev["notice_utc"])
        resolve_symbol(ev["coin"], entry, exit_)
        if i % 25 == 0:
            print(f"  resolved {i}/{len(events)}")
    print("fetch done")


def read():
    verify(LANE / "PREREG.md")
    events = load_events()
    rows = run_events(events, use_trades=True)
    summary = summarize(rows)
    out = LANE / "results"
    out.mkdir(exist_ok=True)
    with (out / "events.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["notice_utc", "coin", "status", "symbol", "entry", "exit", "coin_ret", "btc_ret",
                  "fund_coin", "fund_btc", "net_1x", "net_2x", "net_3x", "trade_net_1x"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            rec = {k: r.get(k, "") for k in fields}
            rec["notice_utc"] = r["notice_utc"].isoformat()
            w.writerow(rec)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main(argv):
    if len(argv) < 2 or argv[1] not in {"fetch", "read"}:
        sys.exit(__doc__)
    if argv[1] == "fetch":
        # fetch may run after freeze; it stores files and prints counts only
        if (LANE / "PREREG.sha256").exists():
            verify(LANE / "PREREG.md")
        fetch_all()
    else:
        read()


if __name__ == "__main__":
    main(sys.argv)
