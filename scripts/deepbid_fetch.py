"""Data fetch for x_deepbid_v1 (R880): Kraken Futures public 1h trade candles, executions tape on fill windows,
Binance USD-M aggTrades on hedge days, and live venue-rule pages (URL, UTC time, sha256).

usage:
  python scripts/deepbid_fetch.py candles [--budget 840]      # 1h trade candles, 111 PF_ coins, listing..2026-09-30
  python scripts/deepbid_fetch.py rules                       # venue rule pages and public fee/limit endpoints
  python scripts/deepbid_fetch.py tape --plan FILE [--budget]  # executions for (symbol, start_ms, end_ms) rows
  python scripts/deepbid_fetch.py aggtrades --plan FILE        # data.binance.vision daily aggTrades zips
Public endpoints only, no key, no order. At most 2 requests per second per host. No row at or after 2026-10-01 is
requested (request end dates stop before the cut, research/discovery/radar/denylist.csv).
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kraken_impact as ki  # noqa: E402  (CAPACITY's throttled client and executions pager)

OUT = ROOT / "data" / "deepbid_20261223"
MARK1D = ROOT / "data" / "tail_evt_20261222" / "kraken_mark_1d"
CUT_MS = 1790812800000                      # 2026-10-01T00:00:00Z
CUT_S = CUT_MS // 1000
HOUR_S = 3600
KCHART = "https://futures.kraken.com/api/charts/v1/trade"
BV = "https://data.binance.vision/data/futures/um/daily/aggTrades"

RULE_PAGES = (
    ("kraken_futures_order_types", "https://support.kraken.com/articles/360031471211-derivatives-order-types",
     r"20%|price collar|mark price"),
    ("kraken_futures_errors", "https://support.kraken.com/articles/derivatives-trading-interface-error-messages",
     r"20%|mark price|away from"),
    ("kraken_futures_margining", "https://support.kraken.com/articles/360022835651-leverage-margining-summary-derivatives",
     r"open order|initial margin|Initial Margin"),
    ("kraken_mtf_margin_netting", "https://support.mtf.kraken.com/hc/en-us/articles/115002794113-Margining-Margin-Netting",
     r"open order"),
    ("kraken_futures_disclaimers", "https://support.kraken.com/hc/en-us/articles/360022837911-Disclaimers",
     r"erroneous|roll back|cancel"),
    ("kraken_spot_limit_orders", "https://support.kraken.com/articles/7570598822932-market-and-limit-orders",
     r"limit price|Limit buy|market price"),
    ("kraken_spot_price_protection", "https://support.kraken.com/articles/201648183-market-price-protection",
     r"%"),
    ("kraken_spot_trading_rules", "https://www.kraken.com/legal/exchangetradingrules",
     r"[Ee]rroneous|price band|collar|cancel|%"),
    ("hyperliquid_error_responses", "https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/error-responses",
     r"[Oo]racle|reference price|%"),
    ("hyperliquid_order_types", "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/order-types",
     r"[Oo]racle|reference price|%"),
    ("binance_um_filters", "https://developers.binance.com/docs/derivatives/usds-margined-futures/common-definition",
     r"PERCENT_PRICE|multiplierUp|multiplierDown"),
    ("binance_um_exchangeinfo", "https://fapi.binance.com/fapi/v1/exchangeInfo", r"PERCENT_PRICE"),
    ("kraken_futures_feeschedules", "https://futures.kraken.com/derivatives/api/v3/feeschedules", r"makerFee|takerFee"),
    ("kraken_futures_instruments", "https://futures.kraken.com/derivatives/api/v3/instruments", r"PF_ATOMUSD"),
    ("okx_price_limit_btc", "https://www.okx.com/api/v5/public/price-limit?instId=BTC-USDT-SWAP", r"buyLmt"),
    ("okx_price_limit_atom", "https://www.okx.com/api/v5/public/price-limit?instId=ATOM-USDT-SWAP", r"buyLmt"),
    ("okx_mark_btc", "https://www.okx.com/api/v5/public/mark-price?instType=SWAP&instId=BTC-USDT-SWAP", r"markPx"),
    ("okx_mark_atom", "https://www.okx.com/api/v5/public/mark-price?instType=SWAP&instId=ATOM-USDT-SWAP", r"markPx"),
)


def http_bytes(url, timeout=40):
    host = urllib.parse.urlsplit(url).netloc
    ki._throttle(host)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (quant-lab deepbid/1)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() if hasattr(e, "read") else b""
    except (urllib.error.URLError, TimeoutError) as e:
        return -1, repr(e).encode()


def _text(raw):
    s = raw.decode("utf-8", "replace")
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s)


def rules(a):
    out = OUT / "rules"
    out.mkdir(parents=True, exist_ok=True)
    prev = out / "rules.json"
    recs = [r for r in (json.loads(prev.read_text()) if prev.exists() else [])
            if a.only_host and urllib.parse.urlsplit(r["url"]).netloc != a.only_host]
    for name, url, pat in RULE_PAGES:
        host = urllib.parse.urlsplit(url).netloc
        if (a.skip_host and host == a.skip_host) or (a.only_host and host != a.only_host):
            continue
        code, raw = http_bytes(url)
        utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (out / f"{name}.raw").write_bytes(raw)
        txt = _text(raw)
        hits = []
        for m in re.finditer(pat, txt):
            s = txt[max(0, m.start() - 160): m.end() + 160]
            if s not in hits:
                hits.append(s)
            if len(hits) >= 12:
                break
        recs.append({"name": name, "url": url, "utc": utc, "http": code, "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest(), "matches": hits})
        print(name, code, len(raw), len(hits))
    (out / "rules.json").write_text(json.dumps(recs, indent=1))
    return 0


def first_ms(sym):
    p = MARK1D / f"{sym}.parquet"
    t = pd.read_parquet(p, columns=["t"]).t
    return int(t[t < CUT_MS].min())


def candles(a):
    t0 = time.time()
    syms = [r["kraken"] for r in ki.universe()]
    out = OUT / "kraken_trade_1h"
    out.mkdir(parents=True, exist_ok=True)
    for sym in syms:
        p = out / f"{sym}.parquet"
        if p.exists():
            continue
        if time.time() - t0 > a.budget:
            print("time budget reached; rerun to resume")
            return 0
        f, rows, pages = first_ms(sym) // 1000, [], 0
        last_to = CUT_S - HOUR_S                      # last candle opens 2026-09-30T23:00Z, closes at the cut
        while f <= last_to:
            body, _ = ki.http_json(f"{KCHART}/{sym}/1h?from={f}&to={last_to}")
            c = [x for x in body.get("candles", []) if x["time"] < CUT_MS]
            pages += 1
            if not c:
                break
            rows += c
            nxt = c[-1]["time"] // 1000 + HOUR_S
            if not body.get("more_candles") or nxt <= f:
                break
            f = nxt
        df = pd.DataFrame(rows)
        if len(df):
            df = df.drop_duplicates("time").astype({"open": float, "high": float, "low": float, "close": float,
                                                     "volume": float}).sort_values("time")
        tmp = p.with_suffix(".tmp")
        df.to_parquet(tmp, index=False)
        tmp.rename(p)
        ki.log(OUT / "fetch_log.jsonl", {"what": "trade_1h", "symbol": sym, "n": len(df), "pages": pages,
                                         "utc": datetime.now(timezone.utc).isoformat()})
    print("candles complete")
    return 0


def m1(a):
    """Kraken 1m trade candles for tape-plan rows (symbol, start_s, end_s), one request each (<= 2000 candles)."""
    plan = list(csv.DictReader(open(a.plan)))
    out = OUT / "kraken_trade_1m"
    out.mkdir(parents=True, exist_ok=True)
    for r in plan:
        s, e = int(r["start_s"]) // 60 * 60, min(int(r["end_s"]), CUT_S - 60)
        p = out / f"{r['symbol']}_{r['start_s']}.json"
        if p.exists():
            continue
        body, _ = ki.http_json(f"{KCHART}/{r['symbol']}/1m?from={s}&to={e}")
        c = [x for x in body.get("candles", []) if x["time"] < CUT_MS]
        p.write_text(json.dumps({"symbol": r["symbol"], "from": s, "to": e, "candles": c}))
        ki.log(OUT / "fetch_log.jsonl", {"what": "trade_1m", "symbol": r["symbol"], "from": s, "n": len(c),
                                         "utc": datetime.now(timezone.utc).isoformat()})
    print("m1 complete")
    return 0


def tape(a):
    """Executions for each plan row (symbol, start_ms, end_ms), capped pages; end clipped to the cut."""
    t0 = time.time()
    plan = list(csv.DictReader(open(a.plan)))
    out = OUT / "kraken_exec"
    for r in plan:
        s, e = int(r["start_ms"]), min(int(r["end_ms"]), CUT_MS)
        p = out / r["symbol"] / f"{s}_{e}.csv.gz"
        if p.exists() or e <= s:
            continue
        if time.time() - t0 > a.budget:
            print("time budget reached; rerun to resume")
            return 0
        els, pages, capped = ki.kraken_page(r["symbol"], "executions", s, e, a.max_pages)
        rows = [ki.exec_row(x) for x in els if "Execution" in x.get("event", {})]
        rows = [x for x in rows if s <= x["ts"] < e]
        ki.write_gz_csv(p, ki.EXEC_FIELDS, rows)
        ki.log(OUT / "fetch_log.jsonl", {"what": "executions", "symbol": r["symbol"], "start_ms": s, "end_ms": e,
                                         "n": len(rows), "pages": pages, "capped": capped,
                                         "utc": datetime.now(timezone.utc).isoformat()})
    print("tape complete")
    return 0


def aggtrades(a):
    """data.binance.vision daily aggTrades zips for (binance_symbol, day) plan rows; day < 2026-10-01 only."""
    t0 = time.time()
    plan = list(csv.DictReader(open(a.plan)))
    out = OUT / "binance_aggtrades"
    for r in plan:
        sym, day = r["binance"], r["day"]
        assert day < "2026-10-01", "reserved"
        p = out / sym / f"{sym}-aggTrades-{day}.zip"
        if p.exists():
            continue
        if time.time() - t0 > a.budget:
            print("time budget reached; rerun to resume")
            return 0
        code, raw = http_bytes(f"{BV}/{sym}/{sym}-aggTrades-{day}.zip", timeout=300)
        p.parent.mkdir(parents=True, exist_ok=True)
        if code == 200:
            p.write_bytes(raw)
        ki.log(OUT / "fetch_log.jsonl", {"what": "aggtrades", "symbol": sym, "day": day, "http": code,
                                         "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                         "utc": datetime.now(timezone.utc).isoformat()})
    print("aggtrades complete")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candles")
    c.add_argument("--budget", type=float, default=840)
    r = sub.add_parser("rules")
    r.add_argument("--skip-host", default="")
    r.add_argument("--only-host", default="")
    t = sub.add_parser("tape")
    t.add_argument("--plan", required=True)
    t.add_argument("--budget", type=float, default=840)
    t.add_argument("--max-pages", type=int, default=40)
    m = sub.add_parser("m1")
    m.add_argument("--plan", required=True)
    g = sub.add_parser("aggtrades")
    g.add_argument("--plan", required=True)
    g.add_argument("--budget", type=float, default=840)
    a = ap.parse_args(argv)
    return {"candles": candles, "rules": rules, "tape": tape, "aggtrades": aggtrades, "m1": m1}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
