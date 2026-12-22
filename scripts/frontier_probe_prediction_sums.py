"""Snapshot multi-outcome sums on Kalshi and Polymarket (FRONTIER probe, wave 2; descriptive, no trade).

A set of mutually exclusive outcomes (one event):
  buy every YES at its ask   pays 1 for sure only if the set is also exhaustive: edge_yes = 1 - sum(ask_i + fee_i)
  buy every NO at its ask    pays >= N - 1 when at most one YES can happen:   edge_no  = sum(yes_bid_i) - 1 - sum(fee_i)
    (Kalshi quotes NO ask = 1 - YES bid on one book; Polymarket NO tokens have their own book, read via its ask)

Fees (taker, per share or contract): Kalshi ceil_to_cent(0.07 * C * P * (1 - P)) / C (general schedule; some series
use other multipliers, not read here); Polymarket rate * p * (1 - p) with the market's own feeSchedule.rate
(docs.polymarket.com/trading/fees: 0.05 elections/sports/finance/tech/other, 0.01 crypto/politics/economics/culture/
weather/mentions, 0 geopolitics; makers pay nothing). Buy-all-YES is only an arbitrage when the set is exhaustive, which
neither API states: a Kalshi or Polymarket list of named candidates can miss the winner, so edge_yes is a candidate
until the rules are read. Buy-all-NO needs only exclusivity.

Writes data/frontier_predmkt_20261222/:
  raw/kalshi_events_<n>.json, raw/poly_events_<n>.json, raw/poly_books_<n>.json   API responses as fetched
  kalshi_sums.csv, poly_sums.csv                                                   one row per event
Usage: python scripts/frontier_probe_prediction_sums.py [--kalshi-pages 40] [--poly-pages 20]
       python scripts/frontier_probe_prediction_sums.py --from-raw --ts 2026-12-22T01:13:25Z   (rebuild the CSVs offline)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import gzip
import json
import math
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "frontier_predmkt_20261222"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "*/*", "Accept-Encoding": "gzip"}
_last: dict[str, float] = {}


def kalshi_taker_fee(price: float, contracts: int = 100, rate: float = 0.07) -> float:
    """Kalshi taker fee per contract in dollars: ceil_to_cent(rate * C * P * (1 - P)) / C (general fee schedule)."""
    total = rate * contracts * price * (1.0 - price)
    return math.ceil(round(total * 100, 9)) / 100.0 / contracts


def poly_taker_fee(price: float, rate: float) -> float:
    """Polymarket taker fee per share in USDC: rate * p * (1 - p) (docs.polymarket.com/trading/fees, fetched 2026-12-22)."""
    return rate * price * (1.0 - price)


def poly_fee_rate(m: dict) -> float:
    """Taker fee rate of one Polymarket market from its gamma record; 0.05 (the top category rate) if the schedule is missing."""
    if not m.get("feesEnabled"):
        return 0.0
    r = (m.get("feeSchedule") or {}).get("rate")
    return 0.05 if r is None else float(r)


def days_to(end: str | None, ts: str) -> float | None:
    """Days from the snapshot time ts to an ISO end time (None when absent or unparsable)."""
    if not end:
        return None
    try:
        e = dt.datetime.fromisoformat(end.replace("Z", "+00:00"))
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    if e.tzinfo is None:
        e = e.replace(tzinfo=dt.timezone.utc)
    return round((e - t).total_seconds() / 86400.0, 3)


def edge_buy_all_yes(asks: list[float], fees: list[float]) -> float:
    """Profit per basket from buying one YES of every outcome (valid only for an exhaustive, exclusive set)."""
    return 1.0 - sum(a + f for a, f in zip(asks, fees))


def edge_buy_all_no(no_asks: list[float], fees: list[float]) -> float:
    """Worst-case profit per basket from buying one NO of every outcome of an exclusive set (N outcomes, >= N-1 pay 1)."""
    n = len(no_asks)
    return (n - 1) - sum(a + f for a, f in zip(no_asks, fees))


def get_json(url: str, host: str, data: bytes | None = None, timeout: int = 20):
    wait = 0.55 - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    hdr = dict(UA)
    if data is not None:
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=hdr, data=data)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                _last[host] = time.time()
                b = r.read()
                if r.headers.get("Content-Encoding", "") == "gzip" or b[:2] == b"\x1f\x8b":
                    b = gzip.decompress(b)
                return json.loads(b)
        except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
            _last[host] = time.time()
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except Exception:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(url)


def _px(m: dict, key: str) -> float | None:
    v = m.get(key + "_dollars")
    if v not in (None, ""):
        return float(v)
    v = m.get(key)
    if v in (None, ""):
        return None
    return float(v) / 100.0


def kalshi_rows(d: dict, ts: str) -> list[dict]:
    """Rows for one /events page: every mutually exclusive event with >= 2 active markets."""
    rows = []
    for ev in d.get("events", []):
        ms = [m for m in ev.get("markets") or [] if m.get("status") in ("active", "open")]
        if not ev.get("mutually_exclusive") or len(ms) < 2:
            continue
        asks = [_px(m, "yes_ask") for m in ms]
        bids = [_px(m, "yes_bid") for m in ms]
        ends = [m.get("close_time") for m in ms if m.get("close_time")]
        row = {"ts": ts, "event": ev.get("event_ticker"), "title": (ev.get("title") or "")[:90], "n": len(ms),
               "category": ev.get("category"), "sum_yes_ask": None, "sum_yes_bid": None,
               "edge_yes_fee": None, "edge_no_fee": None, "cost_no_fee": None, "min_ask_size": None,
               "days_to_close": days_to(max(ends), ts) if ends else None,
               "collateral_return_type": ev.get("collateral_return_type")}
        if all(a is not None and 0 < a < 1 for a in asks):
            row["sum_yes_ask"] = round(sum(asks), 4)
            row["edge_yes_fee"] = round(edge_buy_all_yes(asks, [kalshi_taker_fee(a) for a in asks]), 4)
            sizes = [m.get("yes_ask_size_fp") for m in ms]
            if all(z not in (None, "") for z in sizes):
                row["min_ask_size"] = min(float(z) for z in sizes)
        if all(b is not None and 0 < b < 1 for b in bids):
            no_asks = [1.0 - b for b in bids]
            fees = [kalshi_taker_fee(a) for a in no_asks]
            row["sum_yes_bid"] = round(sum(bids), 4)
            row["edge_no_fee"] = round(edge_buy_all_no(no_asks, fees), 4)
            row["cost_no_fee"] = round(sum(a + f for a, f in zip(no_asks, fees)), 4)
        rows.append(row)
    return rows


def kalshi(pages: int, ts: str) -> list[dict]:
    rows, cursor = [], ""
    for n in range(pages):
        url = "https://api.elections.kalshi.com/trade-api/v2/events?status=open&with_nested_markets=true&limit=200"
        if cursor:
            url += "&cursor=" + cursor
        d = get_json(url, "kalshi")
        (OUT / "raw" / f"kalshi_events_{n}.json").write_text(json.dumps(d))
        rows += kalshi_rows(d, ts)
        cursor = d.get("cursor") or ""
        if not cursor:
            break
    return rows


def poly_row(ev: dict, ts: str) -> dict | None:
    """Row for one negRisk event from its gamma record (taker fees from each market's feeSchedule)."""
    ms = [m for m in ev.get("markets") or [] if m.get("active") and not m.get("closed") and m.get("acceptingOrders", True)]
    if len(ms) < 2:
        return None
    asks = [float(m["bestAsk"]) if m.get("bestAsk") not in (None, "") else None for m in ms]
    bids = [float(m["bestBid"]) if m.get("bestBid") not in (None, "") else None for m in ms]
    rates = [poly_fee_rate(m) for m in ms]
    row = {"ts": ts, "event": ev.get("slug"), "title": (ev.get("title") or "")[:90], "n": len(ms),
           "augmented": int(bool(ev.get("negRiskAugmented"))), "fee_rate_max": max(rates),
           "days_to_end": days_to(ev.get("endDate"), ts), "sum_yes_ask": None, "sum_yes_bid": None,
           "edge_yes": None, "edge_no_bidproxy": None, "tokens": [], "rates": rates}
    if all(a is not None and 0 < a < 1 for a in asks):
        row["sum_yes_ask"] = round(sum(asks), 4)
        row["edge_yes"] = round(edge_buy_all_yes(asks, [poly_taker_fee(a, r) for a, r in zip(asks, rates)]), 4)
    if all(b is not None and 0 < b < 1 for b in bids):
        no_asks = [1.0 - b for b in bids]  # the CLOB mirrors YES bids as NO asks
        row["sum_yes_bid"] = round(sum(bids), 4)
        row["edge_no_bidproxy"] = round(edge_buy_all_no(no_asks, [poly_taker_fee(a, r) for a, r in zip(no_asks, rates)]), 4)
    toks = []
    for m in ms:
        try:
            toks.append(json.loads(m.get("clobTokenIds") or "[]"))
        except Exception:
            toks.append([])
    row["tokens"] = toks
    return row


def book_edges(r: dict, books: list[dict]) -> None:
    """Add top-of-book basket edges (fees included) and the smallest leg's USD size at the best ask to row r."""
    by = {b.get("asset_id"): b for b in books}
    yes_asks, yes_sz, no_asks, no_sz = [], [], [], []
    for pair in r["tokens"]:
        for side, (pa, sz) in ((0, (yes_asks, yes_sz)), (1, (no_asks, no_sz))):
            b = by.get(pair[side]) if len(pair) > side else None
            a = sorted(((float(x["price"]), float(x["size"])) for x in (b or {}).get("asks", [])), key=lambda t: t[0])
            pa.append(a[0][0] if a else None)
            sz.append(a[0][0] * a[0][1] if a else 0.0)
    rates = r["rates"]
    if yes_asks and all(a is not None for a in yes_asks):
        r["book_edge_yes"] = round(edge_buy_all_yes(yes_asks, [poly_taker_fee(a, q) for a, q in zip(yes_asks, rates)]), 4)
        r["book_yes_min_usd"] = round(min(yes_sz), 2)
    if no_asks and all(a is not None for a in no_asks):
        r["book_edge_no"] = round(edge_buy_all_no(no_asks, [poly_taker_fee(a, q) for a, q in zip(no_asks, rates)]), 4)
        r["book_no_min_usd"] = round(min(no_sz), 2)


def poly(pages: int, ts: str, max_books: int, from_raw: bool = False) -> list[dict]:
    evs = []
    if from_raw:
        files = sorted(glob.glob(str(OUT / "raw" / "poly_events_*.json")), key=lambda f: int(f.rsplit("_", 1)[1].split(".")[0]))
        for f in files:
            evs += [e for e in json.loads(Path(f).read_text()) if e.get("negRisk")]
    for n in range(0 if from_raw else pages):
        try:  # gamma caps the offset (HTTP 422 past ~2,200 events); pages are ordered by 24 h volume
            d = get_json(f"https://gamma-api.polymarket.com/events?active=true&closed=false&order=volume24hr&ascending=false"
                         f"&limit=200&offset={200 * n}", "gamma")
        except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
            if e.code == 422:
                break
            raise
        (OUT / "raw" / f"poly_events_{n}.json").write_text(json.dumps(d))
        if not d:
            break
        evs += [e for e in d if e.get("negRisk")]
    rows = [r for r in (poly_row(ev, ts) for ev in evs) if r is not None]
    saved = {}
    if from_raw:  # books fetched at snapshot time, keyed by event slug
        for f in glob.glob(str(OUT / "raw" / "poly_books_*.json")):
            b = json.loads(Path(f).read_text())
            saved[b["event"]] = b["books"]
        for r in rows:
            if r["event"] in saved:
                book_edges(r, saved[r["event"]])
    else:  # depth check on the events that look positive: CLOB books for every YES (and NO) token
        cand = [r for r in rows if (r["edge_yes"] or -1) > 0 or (r["edge_no_bidproxy"] or -1) > 0]
        cand.sort(key=lambda r: -max(r["edge_yes"] or -1, r["edge_no_bidproxy"] or -1))
        for k, r in enumerate(cand[:max_books]):
            ids = [t for pair in r["tokens"] for t in pair[:2]]
            if not ids:
                continue
            books = get_json("https://clob.polymarket.com/books", "clob", data=json.dumps([{"token_id": t} for t in ids]).encode())
            (OUT / "raw" / f"poly_books_{k}.json").write_text(json.dumps({"event": r["event"], "books": books}))
            book_edges(r, books)
    for r in rows:
        r.pop("tokens", None)
        r.pop("rates", None)
    return rows


def write(path: Path, rows: list[dict]) -> None:
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kalshi-pages", type=int, default=40)
    ap.add_argument("--poly-pages", type=int, default=20)
    ap.add_argument("--max-books", type=int, default=40)
    ap.add_argument("--from-raw", action="store_true", help="rebuild the CSVs from raw/ without network")
    ap.add_argument("--ts", default=None, help="snapshot time to stamp rows with (required with --from-raw)")
    a = ap.parse_args()
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    if a.from_raw and not a.ts:
        ap.error("--from-raw needs --ts (the time the raw files were fetched)")
    ts = a.ts or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if a.from_raw:
        files = sorted(glob.glob(str(OUT / "raw" / "kalshi_events_*.json")), key=lambda f: int(f.rsplit("_", 1)[1].split(".")[0]))
        k = [r for f in files for r in kalshi_rows(json.loads(Path(f).read_text()), ts)]
    else:
        k = kalshi(a.kalshi_pages, ts)
    write(OUT / "kalshi_sums.csv", k)
    p = poly(a.poly_pages, ts, a.max_books, from_raw=a.from_raw)
    write(OUT / "poly_sums.csv", p)
    print("kalshi exclusive events", len(k), "poly negRisk events", len(p))


if __name__ == "__main__":
    main()
