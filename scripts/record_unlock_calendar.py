"""Once a day, the coming insider unlocks as the calendar shows them that day: unlock/<day>.csv on the data branch (R1412 reads it).

DefiLlama corrects its calendar after the fact; a dated copy is the only list a paper trade may use. One row per coin and day D from today to 400 days
ahead, when the cliffs of insiders and private-sale buyers add up to 1% of the maximum supply or more (R265's rule, not yet spaced), with the Binance
contract that trades the coin and whether Hyperliquid, Kraken or Lighter list it today. Public data, standard library only.

usage: python3 scripts/record_unlock_calendar.py --out DIR
"""
import argparse
import ast
import csv
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

INDEX = "https://defillama-datasets.llama.fi/emissionsIndex"
BARS = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1d/{s}-1d-{d}.zip"
CATS, EXCLUDE, MIN_FRAC, AHEAD = ("insiders", "privateSale"), {"GRAM", "ETH", "BNB", "POL", "FTM"}, 0.01, 400
COLS = ["day", "perp", "ticker", "mult", "tokens", "frac", "price", "france"]


def ask(url, body=None, head=False, tries=4):
    for k in range(tries):
        try:
            r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, method="HEAD" if head else None,
                                       headers={"User-Agent": "lab/1", "Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=60) as f:
                return True if head else json.loads(f.read())
        except urllib.error.HTTPError as e:
            if head and e.code == 404:
                return False
        except (OSError, ValueError):
            pass
        time.sleep(3 * (k + 1))
    raise RuntimeError(f"no answer: {url}")


def as_list(v):
    if isinstance(v, str):
        try:
            v = ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return []
    return v or []


def coming(rows, today):
    """Rows of the index to {ticker, day, tokens, frac, price}, for the days today..today+AHEAD."""
    out, seen = [], set()
    for r in rows:
        tp = as_list(r.get("tokenPrice"))
        sym = (tp[0].get("symbol") or "").upper() if tp else ""
        try:
            supply = float(r.get("maxSupply"))
        except (TypeError, ValueError):
            continue
        if not sym or sym in EXCLUDE or not 0 < supply < float("inf") or not r.get("gecko_id"):
            continue
        acc = {}
        for e in as_list(r.get("unlockEvents")):
            a = sum(float(c.get("amount") or 0) for c in e.get("cliffAllocations") or [] if c.get("category") in CATS)
            if a > 0:
                d = dt.datetime.fromtimestamp(int(e["timestamp"]), dt.timezone.utc).date()
                acc[d] = acc.get(d, 0.0) + a
        for d, a in sorted(acc.items()):
            if a / supply >= MIN_FRAC and today <= d <= today + dt.timedelta(days=AHEAD) and (sym, d) not in seen:
                seen.add((sym, d))
                out.append({"ticker": sym, "day": d.isoformat(), "tokens": round(a), "frac": round(a / supply, 5), "price": tp[0].get("price")})
    return out


def names(t):
    return {t, "k" + t, "1000" + t}


def record(out, today):
    path = Path(out) / "unlock" / f"{today}.csv"
    if path.exists():
        return path, None
    rows = coming(ask(INDEX)["data"], today)
    hl = {x["name"] for x in ask("https://api.hyperliquid.xyz/info", {"type": "meta"})["universe"] if not x.get("isDelisted")}
    kr = {x["symbol"][3:-3] for x in ask("https://futures.kraken.com/derivatives/api/v3/instruments")["instruments"] if x["symbol"].startswith("PF_")}
    lt = {x["symbol"] for x in ask("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails")["order_book_details"] if x["status"] == "active"}
    day, perp = today - dt.timedelta(days=2), {}
    if not ask(BARS.format(s="BTCUSDT", d=day), head=True):
        raise RuntimeError(f"Binance's files of {day} are not out: nothing is written, the next run tries again")
    for t in sorted({r["ticker"] for r in rows}):
        perp[t] = next(((p + t + "USDT", int(p or 1)) for p in ("", "1000", "1000000") if ask(BARS.format(s=p + t + "USDT", d=day), head=True)), None)
    rows = [r for r in rows if perp[r["ticker"]]]
    if len(rows) < 30:
        raise RuntimeError(f"{len(rows)} rows only: nothing is written")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    with open(part, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["day"], r["ticker"])):
            w.writerow({**r, "perp": perp[r["ticker"]][0], "mult": perp[r["ticker"]][1], "france": bool(names(r["ticker"]) & (hl | kr | lt))})
    part.replace(path)
    return path, len(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    p, n = record(ap.parse_args().out, dt.datetime.now(dt.timezone.utc).date())
    print(f"unlock calendar: {p.name} " + ("already recorded" if n is None else f"{n} rows written"))
    sys.exit(0)
