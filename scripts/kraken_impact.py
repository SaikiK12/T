"""Market impact and capacity of the Kraken-long / Hyperliquid-short carry (M1240, M1232; descriptive, no round id).

Kraken Futures publishes every public execution (maker and taker order uids, price, quantity, mark price) and every
order event. This script samples days before the forward cut (2026-10-01, research/discovery/radar/denylist.csv),
measures the realised cost of each taker order (fill VWAP against a pre-trade reference), fits the square-root law
cost = a + Y sigma sqrt(Q/V) and the exponent delta in cost ~ (Q/V)^delta by coin class, and turns the fit into a
capacity curve for the carry book (20 slots, R510's measured turnover).

usage:
  python scripts/kraken_impact.py fetch-candles            # Kraken daily candles 2025-11..2026-09 (sigma, volume)
  python scripts/kraken_impact.py fetch-exec --days 8      # sampled coin-days of public executions, resumable
  python scripts/kraken_impact.py fetch-orders             # short order-event windows for the best-quote replay
  python scripts/kraken_impact.py fetch-hl                 # Hyperliquid daily candles (candleSnapshot) and S3 check
  python scripts/kraken_impact.py analyze                  # fits, capacity curve, M1232 -> docs/reviews/kraken_capacity_20261223/
Public endpoints only, no key, no order. At most 2 requests per second per host.
"""
import argparse
import csv
import gzip
import json
import math
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "kraken_impact_20261223"
REVIEW = ROOT / "docs" / "reviews" / "kraken_capacity_20261223"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
KBASE = "https://futures.kraken.com/api/history/v3/market"
KCHART = "https://futures.kraken.com/api/charts/v1/trade"
HLINFO = "https://api.hyperliquid.xyz/info"
CUT = datetime(2026, 10, 1, tzinfo=timezone.utc)          # Kraken rows from here on are reserved (R569, R509, ...)
CUT_MS = int(CUT.timestamp() * 1000)
SAMPLE_FROM = datetime(2026, 1, 1, tzinfo=timezone.utc)
SEED = 20261223
MIN_GAP = 0.5                                             # seconds between requests to one host (2 per second)
EXEC_FIELDS = ("ts", "exec_uid", "taker_uid", "taker_dir", "taker_type", "maker_uid", "price", "qty", "usd", "mark")
ORDER_FIELDS = ("ts", "kind", "uid", "dir", "qty", "price", "otype", "reason")
_last = {}


# ----------------------------------------------------------------------------------------------- network helpers
def _throttle(host):
    wait = _last.get(host, 0.0) + MIN_GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()


def http_json(url, body=None, timeout=40, tries=5):
    """GET (or POST json) with the per-host throttle and back-off on 429/5xx. Returns (body, headers)."""
    host = urllib.parse.urlsplit(url).netloc
    err = ""
    for k in range(tries):
        _throttle(host)
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, headers={"User-Agent": "quant-lab-capacity/1",
                                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read()), dict(r.headers)
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"{url}: {err}")
            time.sleep(5 * 2 ** k)
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            err = repr(e)[:120]
            time.sleep(3)
    raise RuntimeError(f"{url}: {err}")


def kraken_page(tradeable, kind, start_ms, end_ms, max_pages, get=http_json):
    """Elements of /executions or /orders in [start, end) ascending, following the continuation token."""
    assert end_ms <= CUT_MS, "Kraken rows from 2026-10-01 on are reserved"
    out, pages, token = [], 0, ""
    while pages < max_pages:
        q = {"since": start_ms, "before": end_ms, "sort": "asc", "count": 1000}
        if token:
            q["continuation_token"] = token
        body, headers = get(f"{KBASE}/{urllib.parse.quote(tradeable)}/{kind}?{urllib.parse.urlencode(q)}")
        els = body.get("elements") or []
        out += els
        pages += 1
        token = headers.get("Next-Continuation-Token") or body.get("continuationToken") or ""
        if len(els) < 1000 or not token:
            return out, pages, False
    return out, pages, True


def exec_row(el):
    x = el["event"]["Execution"]["execution"]
    t = x["takerOrder"]
    return {"ts": x["timestamp"], "exec_uid": x["uid"], "taker_uid": t["uid"], "taker_dir": t["direction"][0],
            "taker_type": t.get("orderType", ""), "maker_uid": x["makerOrder"]["uid"], "price": x["price"],
            "qty": x["quantity"], "usd": x.get("usdValue", ""), "mark": x.get("markPrice", "")}


def order_row(el):
    (kind, body), = el["event"].items()
    o = body.get("newOrder") or body.get("order") or {}
    return {"ts": el["timestamp"], "kind": kind, "uid": o.get("uid", ""), "dir": (o.get("direction") or "?")[0],
            "qty": o.get("quantity", ""), "price": o.get("limitPrice", ""), "otype": o.get("orderType", ""),
            "reason": body.get("reason", "")}


def write_gz_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wt", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    tmp.rename(path)


def read_gz_csv(path):
    with gzip.open(path, "rt", newline="") as h:
        return list(csv.DictReader(h))


def universe():
    with open(SYMBOLS) as h:
        return list(csv.DictReader(h))


def sample_days(key, n, seed=SEED):
    """n distinct days in 2026-01-01..2026-09-30 for one coin; reproducible from (seed, key)."""
    days = [(SAMPLE_FROM + timedelta(days=i)).date() for i in range((CUT - SAMPLE_FROM).days)]
    return sorted(random.Random(f"{seed}:{key}").sample(days, n))


def log(path, rec):
    with open(path, "a") as h:
        h.write(json.dumps(rec, sort_keys=True) + "\n")


# ------------------------------------------------------------------------------------------------------ fetchers
def fetch_candles(a):
    lo = int(datetime(2025, 11, 1, tzinfo=timezone.utc).timestamp())
    hi = int((CUT - timedelta(days=1)).timestamp())
    for u in universe():
        p = OUT / "candles" / f"{u['kraken']}.json"
        if p.exists():
            continue
        body, _ = http_json(f"{KCHART}/{u['kraken']}/1d?from={lo}&to={hi}")
        c = [x for x in body.get("candles", []) if x["time"] < CUT_MS]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"symbol": u["kraken"], "candles": c}))
        log(OUT / "fetch_log.jsonl", {"what": "candles", "symbol": u["kraken"], "n": len(c),
                                      "utc": datetime.now(timezone.utc).isoformat()})
    return 0


def fetch_exec(a):
    t0 = time.time()
    for u in universe():
        for d in sample_days(u["key"], a.days):
            p = OUT / "executions" / u["kraken"] / f"{d}.csv.gz"
            if p.exists():
                continue
            if time.time() - t0 > a.budget:
                print("time budget reached; rerun to resume")
                return 0
            s = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)
            els, pages, capped = kraken_page(u["kraken"], "executions", s, min(s + 86400000, CUT_MS), a.max_pages)
            rows = [exec_row(e) for e in els if "Execution" in e.get("event", {})]
            rows = [r for r in rows if r["ts"] < CUT_MS]
            write_gz_csv(p, EXEC_FIELDS, rows)
            log(OUT / "fetch_log.jsonl", {"what": "executions", "symbol": u["kraken"], "day": str(d), "n": len(rows),
                                          "pages": pages, "capped": capped,
                                          "utc": datetime.now(timezone.utc).isoformat()})
    print("executions complete")
    return 0


VALIDATION = (("PF_ATOMUSD", "2026-05-12T01:00:00"), ("PF_NEARUSD", "2026-03-18T01:00:00"),
              ("PF_SANDUSD", "2026-07-07T01:00:00"), ("PF_GALAUSD", "2026-08-20T01:00:00"),
              ("PF_XRPUSD", "2026-02-10T01:00:00"))


def fetch_orders(a):
    """Order events and executions in [t, t + warm + window): the first `warm` seconds only build the book."""
    for sym, start in VALIDATION:
        p = OUT / "orders" / f"{sym}_{start[:10]}.csv.gz"
        if p.exists():
            continue
        s = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp() * 1000)
        e = s + (a.warm + a.window) * 1000
        els, pages, capped = kraken_page(sym, "orders", s, e, a.max_pages)
        rows = [order_row(x) for x in els]
        ex, ep, ecap = kraken_page(sym, "executions", s, e, a.max_pages)
        write_gz_csv(p, ORDER_FIELDS, rows)
        write_gz_csv(OUT / "orders" / f"{sym}_{start[:10]}_executions.csv.gz", EXEC_FIELDS,
                     [exec_row(x) for x in ex if "Execution" in x.get("event", {})])
        log(OUT / "fetch_log.jsonl", {"what": "orders", "symbol": sym, "start": start, "warm_s": a.warm,
                                      "window_s": a.window, "n": len(rows), "pages": pages, "capped": capped,
                                      "exec_n": len(ex), "exec_capped": ecap,
                                      "utc": datetime.now(timezone.utc).isoformat()})
    return 0


def fetch_hl(a):
    """Hyperliquid daily candles before the cut (volume, sigma) and an unauthenticated look at the S3 trade archive."""
    lo = int(datetime(2025, 11, 1, tzinfo=timezone.utc).timestamp() * 1000)
    for u in universe():
        p = OUT / "hl_candles" / f"{u['hyperliquid']}.json"
        if p.exists():
            continue
        req = {"type": "candleSnapshot", "req": {"coin": u["hyperliquid"], "interval": "1d", "startTime": lo,
                                                 "endTime": CUT_MS - 1}}
        body, _ = http_json(HLINFO, body=req)
        c = [x for x in (body or []) if int(x["t"]) < CUT_MS]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"coin": u["hyperliquid"], "candles": c}))
    s3 = {}
    for url in ("https://hyperliquid-archive.s3.amazonaws.com/?list-type=2&max-keys=3",
                "https://hyperliquid-archive.s3.amazonaws.com/market_data/20260501/0/l2Book/BTC.lz4",
                "https://hl-mainnet-node-data.s3.amazonaws.com/?list-type=2&max-keys=3"):
        try:
            _throttle("s3")
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "quant-lab/1"}),
                                        timeout=20) as r:
                s3[url] = f"HTTP {r.status}"
        except urllib.error.HTTPError as e:
            s3[url] = f"HTTP {e.code} {e.read()[:160]!r}"
        except Exception as e:  # noqa: BLE001 - record any failure as the archive's public status
            s3[url] = repr(e)[:160]
    (OUT / "hl_s3_status.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "s3": s3},
                                                      indent=1))
    print(json.dumps(s3, indent=1))
    return 0


# -------------------------------------------------------------------------------------------------- measurement
def vwap_cost_bp(fills, side, ref):
    """Cost of one taker order in bp of the reference: side +1 buy, -1 sell; fills = [(price, qty), ...]."""
    q = sum(f[1] for f in fills)
    vwap = sum(f[0] * f[1] for f in fills) / q
    return side * (vwap / ref - 1.0) * 1e4


def walk_book(bids, asks, usd, side):
    """VWAP and cost in bp against the mid of a market order of `usd` notional walking a book.

    bids/asks: [(price, size), ...] best first. Returns (vwap, cost_bp, filled_usd); a book too thin to fill the
    order returns the cost of what it could fill and filled_usd < usd."""
    mid = (bids[0][0] + asks[0][0]) / 2
    levels = asks if side > 0 else bids
    left, fills = usd, []
    for px, sz in levels:
        take = min(sz, left / px)
        if take <= 0:
            break
        fills.append((px, take))
        left -= take * px
        if left <= 1e-12:
            break
    filled = usd - max(left, 0.0)
    return (sum(p * q for p, q in fills) / sum(q for _, q in fills), vwap_cost_bp(fills, side, mid), filled)


def replay_best_quotes(events, times):
    """Best bid and ask just before each query time, replaying public order events.

    events: dicts sorted by ts with kind OrderPlaced / OrderUpdated / OrderCancelled, uid, dir 'B'/'S', qty (remaining
    after the event), price (limit), otype. Only resting types (Post, Limit) enter the book; an update to quantity 0
    or a cancel removes the order. Returns [(bid, ask), ...] (None where a side is empty)."""
    book, out, i, n = {}, [], 0, len(events)
    for t in times:
        while i < n and events[i]["ts"] < t:
            e = events[i]
            i += 1
            if e["kind"] == "OrderCancelled":
                book.pop(e["uid"], None)
            elif e["kind"] in ("OrderPlaced", "OrderUpdated"):
                q, px = float(e["qty"] or 0), float(e["price"] or 0)
                if q > 0 and px > 0 and e["otype"] in ("Post", "Limit") and e["dir"] in "BS":
                    book[e["uid"]] = (e["dir"], px, q)
                else:
                    book.pop(e["uid"], None)
        bids = [px for d, px, q in book.values() if d == "B"]
        asks = [px for d, px, q in book.values() if d == "S"]
        out.append((max(bids) if bids else None, min(asks) if asks else None))
    return out


def taker_orders(rows):
    """Group executions by taker order: [(ts, side, [(price, qty)], usd, mark), ...] in time order."""
    g = {}
    for r in rows:
        k = r["taker_uid"]
        o = g.setdefault(k, {"ts": int(r["ts"]), "side": 1 if r["taker_dir"] == "B" else -1, "fills": [], "usd": 0.0,
                             "mark": float(r["mark"] or "nan")})
        o["ts"] = min(o["ts"], int(r["ts"]))
        px, q = float(r["price"]), float(r["qty"])
        o["fills"].append((px, q))
        o["usd"] += float(r["usd"]) if r["usd"] else px * q
    return sorted(g.values(), key=lambda o: o["ts"])


def trade_refs(orders, stale_ms=60000):
    """Pre-trade references per taker order from earlier orders' prints: last price, and the trade mid (midpoint of
    the last buyer-initiated print, about the ask, and the last seller-initiated print, about the bid)."""
    last = None
    last_side = {1: None, -1: None}
    out = []
    for o in orders:
        tm = None
        b, s = last_side[1], last_side[-1]
        if b and s and o["ts"] - b[0] <= stale_ms and o["ts"] - s[0] <= stale_ms and b[1] >= s[1]:
            tm = (b[1] + s[1]) / 2
        out.append((last[1] if last else None, tm))
        lastpx = o["fills"][-1][0]
        last = (o["ts"], lastpx)
        last_side[o["side"]] = (o["ts"], o["fills"][0][0])
    return out


# ---------------------------------------------------------------------------------------------------------- fits
def _codes(g):
    """Integer group codes 0..G-1 for any label array (kept as is when already integer codes)."""
    import numpy as np
    g = np.asarray(g)
    if g.dtype.kind in "iu":
        return g
    return np.unique(g, return_inverse=True)[1]


def _ols_fe(y, z, g):
    """Slope of y on z with group fixed effects (within estimator), the group intercepts and the SSE."""
    import numpy as np
    y, z, c = np.asarray(y, float), np.asarray(z, float), _codes(g)
    G = int(c.max()) + 1
    cnt = np.bincount(c, minlength=G)
    n = np.maximum(cnt, 1)
    ym, zm = np.bincount(c, y, G) / n, np.bincount(c, z, G) / n
    yd, zd = y - ym[c], z - zm[c]
    b = float((zd * yd).sum() / (zd * zd).sum())
    a = {int(k): float(ym[k] - b * zm[k]) for k in np.flatnonzero(cnt)}
    return b, a, float(((yd - b * zd) ** 2).sum())


def fit_power(y, sigma, x, g, grid=None):
    """Profile fit of cost = a_g + Y sigma x^delta: delta on a grid by least squares, Y by the within estimator."""
    import numpy as np
    grid = np.round(np.arange(0.05, 1.501, 0.01), 2) if grid is None else grid
    sigma, lx, c = np.asarray(sigma, float), np.log(np.asarray(x, float)), _codes(g)
    best = None
    for d in grid:
        Y, a, sse = _ols_fe(y, sigma * np.exp(d * lx), c)
        if best is None or sse < best[2]:
            best = (float(d), Y, sse, a)
    return {"delta": best[0], "Y": best[1], "sse": best[2], "a": best[3]}


def fit_sqrt(y, sigma, x, g):
    import numpy as np
    Y, a, sse = _ols_fe(y, np.asarray(sigma, float) * np.sqrt(np.asarray(x, float)), _codes(g))
    return {"Y": Y, "a": a, "sse": sse}


def cluster_boot(df_groups, fn, n=200, seed=SEED):
    """Bootstrap over clusters (calendar days): df_groups = {day: [row indices]}; fn(indices) -> value."""
    import numpy as np
    rng = np.random.default_rng(seed)
    days = list(df_groups)
    vals = []
    for _ in range(n):
        pick = rng.integers(0, len(days), len(days))
        idx = np.concatenate([df_groups[days[k]] for k in pick])
        vals.append(fn(idx))
    return np.array(vals)


# ------------------------------------------------------------------------------------------------ capacity curve
def leg_notional(stake, lev=1.0, slots=20):
    """Notional of one leg when the stake is split over two accounts and `slots` pairs: S x L / (2 x slots)."""
    return stake * lev / (2.0 * slots)


def cost_drag_bp_day(stake, lev, slots, trades, cost_fns):
    """Round-trip cost drag in bp/day of the stake. trades = {venue: leg-sides per day}; cost_fns = {venue: f(usd) ->
    bp of the leg notional, fees included}. drag = sum_v n_v c_v(q) q / S."""
    q = leg_notional(stake, lev, slots)
    return sum(n * cost_fns[v](q) for v, n in trades.items()) * q / stake


def breakeven_stake(net_fn, lo=100.0, hi=1e8, cash=0.0):
    """Stake where net_fn(stake) - cash crosses zero (net falls with size); None if it never does in [lo, hi]."""
    f = lambda s: net_fn(s) - cash  # noqa: E731
    if f(lo) <= 0:
        return lo if f(lo) == 0 else None
    if f(hi) > 0:
        return None
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi / lo < 1 + 1e-9:
            break
    return math.sqrt(lo * hi)


# ------------------------------------------------------------------------------------------------------- analysis
FX = 1.0699                      # USD per EUR on 2026-12-22 (experiments/xfund_eea_fast/FINDINGS.md:23)
FEE = {"kraken": 5.0, "hyperliquid": 4.5}       # taker fee, bp (R510 FINDINGS:45-46: 18.0 -> 23, 7.6 -> 12)
TRADES = {"kraken": 33 / 30, "hyperliquid": 35 / 30}  # leg-sides per day, R510 FINDINGS:45 (33 and 35 records, 30 days)
R510_COST = 4.72 - 3.66          # bp/day the R510 read already nets ($1,000 walk), FINDINGS:18-19 (funding - fund_book)
POSTERIOR = (1.6867, 0.6951)     # CARRY_KHL net bp/day at 1x, research/allocator/allocation.json:48-50
CASH = 1.2189                    # research/allocator/allocation.json:5
MAKER_SAVING = 4.91              # bp per Kraken leg-side, experiments/passive_kraken_v1/FINDINGS.md:5 (H = 6 h)
STAKES_EUR = (2000, 10000, 25000, 50000, 100000)
CLASSES = (("thin", 0, 250e3), ("mid", 250e3, 2e6), ("liquid", 2e6, float("inf")))


def _daily_stats(candles, key_t="time", vol=lambda c: float(c["volume"]) * float(c["close"])):
    """{day: (sigma_30, adv_30)} from daily candles: sd of log close returns and mean USD volume, prior 30 days."""
    import numpy as np
    rows = sorted(candles, key=lambda c: int(c[key_t]))
    day = [datetime.fromtimestamp(int(c[key_t]) / 1000, timezone.utc).date() for c in rows]
    px = np.array([float(c["close"] if "close" in c else c["c"]) for c in rows])
    v = np.array([vol(c) for c in rows])
    r = np.diff(np.log(px), prepend=np.nan)
    out = {}
    for i in range(31, len(rows)):
        rr = r[i - 30:i]
        out[day[i]] = (float(np.nanstd(rr, ddof=1)), float(v[i - 30:i].mean()))
    return out


def load_orders_panel():
    """One row per taker order on the sampled coin-days with cost against mark, last print and trade mid."""
    import pandas as pd
    recs = []
    for u in universe():
        cp = OUT / "candles" / f"{u['kraken']}.json"
        if not cp.exists():
            continue
        st = _daily_stats(json.loads(cp.read_text())["candles"])
        for p in sorted((OUT / "executions" / u["kraken"]).glob("*.csv.gz")):
            d = datetime.fromisoformat(p.name[:10]).date()
            if d not in st:
                continue
            sig, adv = st[d]
            orders = taker_orders(read_gz_csv(p))
            refs = trade_refs(orders)
            for o, (last, tmid) in zip(orders, refs):
                rec = {"key": u["key"], "day": str(d), "ts": o["ts"], "side": o["side"], "usd": o["usd"],
                       "nfills": len(o["fills"]), "sigma": sig, "adv": adv}
                for name, ref in (("mark", o["mark"]), ("last", last), ("tmid", tmid)):
                    rec[f"c_{name}"] = vwap_cost_bp(o["fills"], o["side"], ref) if ref and ref == ref else float("nan")
                recs.append(rec)
    return pd.DataFrame(recs)


def replay_check():
    """Best-quote replay on the validation windows against the mark-price and trade-mid references."""
    import numpy as np
    out = []
    for sym, start in VALIDATION:
        p = OUT / "orders" / f"{sym}_{start[:10]}.csv.gz"
        if not p.exists():
            continue
        ev = read_gz_csv(p)
        for e in ev:
            e["ts"] = int(e["ts"])
        ev.sort(key=lambda e: e["ts"])
        if not ev:
            continue
        t_warm = ev[0]["ts"] + 600_000
        t_end = ev[-1]["ts"]                     # a capped page set covers only part of the window
        orders = taker_orders(read_gz_csv(OUT / "orders" / f"{sym}_{start[:10]}_executions.csv.gz"))
        refs = trade_refs(orders)
        sel = [(o, r) for o, r in zip(orders, refs) if t_warm <= o["ts"] <= t_end]
        if not sel:
            out.append({"symbol": sym, "start": start, "orders": 0})
            continue
        q = replay_best_quotes(ev, [o["ts"] for o, _ in sel])
        d_mark, d_tmid, touch, c_rep, c_mark, crossed = [], [], 0, [], [], 0
        for (o, (last, tmid)), (b, a) in zip(sel, q):
            if b is None or a is None or b >= a:
                crossed += 1
                continue
            mid = (b + a) / 2
            touch += abs(o["fills"][0][0] - (a if o["side"] > 0 else b)) <= 1e-12 * mid + 1e-12
            d_mark.append((o["mark"] / mid - 1) * 1e4)
            if tmid:
                d_tmid.append((tmid / mid - 1) * 1e4)
            c_rep.append(vwap_cost_bp(o["fills"], o["side"], mid))
            c_mark.append(vwap_cost_bp(o["fills"], o["side"], o["mark"]))
        n = len(c_rep)
        f = lambda x: round(float(np.median(x)), 2) if len(x) else None  # noqa: E731
        out.append({"symbol": sym, "start": start, "orders": len(sel), "scored": n, "crossed_or_empty": crossed,
                    "first_fill_at_replayed_touch": round(touch / n, 3) if n else None,
                    "median_mark_minus_mid_bp": f(d_mark), "median_abs_mark_minus_mid_bp": f(np.abs(d_mark)),
                    "median_abs_tmid_minus_mid_bp": f(np.abs(d_tmid)),
                    "mean_cost_vs_replayed_mid_bp": round(float(np.mean(c_rep)), 2) if n else None,
                    "mean_cost_vs_mark_bp": round(float(np.mean(c_mark)), 2) if n else None})
    return out


def class_of(adv):
    return next(name for name, lo, hi in CLASSES if lo <= adv < hi)


def fits(df, ref, nboot=60):
    """Square-root and power fits by class on cost against `ref`, coin intercepts, CIs by calendar-day bootstrap."""
    import numpy as np
    res = {}
    for name, lo, hi in CLASSES:
        d = df[(df.cls == name)].dropna(subset=[f"c_{ref}"])
        y = d[f"c_{ref}"].clip(-1000, 1000).to_numpy() / 1e4
        s, x, g = d.sigma.to_numpy(), (d.usd / d.adv).to_numpy(), _codes(d.key.to_numpy())
        grid = np.round(np.arange(0.05, 1.51, 0.05), 2)
        sq, pw = fit_sqrt(y, s, x, g), fit_power(y, s, x, g, grid)
        lin = fit_power(y, s, x, g, np.array([1.0]))
        groups = {k: v.to_numpy() for k, v in d.reset_index(drop=True).groupby("day").groups.items()}
        bY = cluster_boot(groups, lambda i: fit_sqrt(y[i], s[i], x[i], g[i])["Y"], nboot)
        bd = cluster_boot(groups, lambda i: fit_power(y[i], s[i], x[i], g[i], grid)["delta"], nboot)
        a = np.array(list(sq["a"].values())) * 1e4
        res[name] = {"orders": int(len(d)), "coins": int(d.key.nunique()), "days": len(groups),
                     "Y": round(sq["Y"], 3), "Y_ci95": [round(float(v), 3) for v in np.percentile(bY, [2.5, 97.5])],
                     "delta": pw["delta"], "delta_ci95": [round(float(v), 2) for v in np.percentile(bd, [2.5, 97.5])],
                     "Y_at_delta": round(pw["Y"], 3), "sse_sqrt": sq["sse"], "sse_power": pw["sse"],
                     "sse_linear": lin["sse"], "a_median_bp": round(float(np.median(a)), 2),
                     "sigma_median": round(float(d.groupby("key").sigma.median().median()), 4),
                     "adv_median_usd": round(float(d.groupby("key").adv.median().median()), 0),
                     "x_p50_p99_max": [float(np.percentile(x, 50)), float(np.percentile(x, 99)), float(x.max())],
                     "usd_p50_p99_max": [round(float(np.percentile(d.usd, q)), 1) for q in (50, 99, 100)]}
    return res


def binned(df, ref):
    import numpy as np
    rows = []
    edges = 10.0 ** np.arange(-8, -0.99, 0.5)
    for name, _, _ in CLASSES:
        d = df[df.cls == name].dropna(subset=[f"c_{ref}"])
        x = d.usd / d.adv
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (x >= lo) & (x < hi)
            if m.sum() >= 30:
                c = d.loc[m, f"c_{ref}"].clip(-1000, 1000)
                rows.append({"class": name, "x_lo": lo, "x_hi": hi, "orders": int(m.sum()),
                             "usd_median": round(float(d.loc[m, "usd"].median()), 1),
                             "cost_mean_bp": round(float(c.mean()), 2), "cost_se_bp": round(float(c.std() / m.sum() ** .5), 2),
                             "cost_over_sigma": round(float((c / 1e4 / d.loc[m, "sigma"]).mean()), 4)})
    return rows


def hl_book_costs():
    """Median Hyperliquid walk cost (both sides) at $1k/$10k/$50k/$250k over the R275 coins, 2026-12-21 snapshots."""
    import pandas as pd
    keys = {u["hyperliquid"] for u in universe()}
    frames = [pd.read_parquet(p) for p in sorted((ROOT / "data" / "allvenue_books" / "2026-12-21").glob("*.parquet"))]
    d = pd.concat(frames)
    d = d[(d.venue == "hyperliquid") & d.symbol.isin(keys)]
    out = {"snapshots": int(d.ts.nunique()), "coins": int(d.symbol.nunique()),
           "half_spread_bp": round(float(d.half_spread_bp.median()), 2)}
    for k in ("1k", "10k", "50k", "250k"):
        out[k] = round(float(pd.concat([d[f"buy_{k}_bp"], d[f"sell_{k}_bp"]]).median()), 2)
    return out


def interp_loglog(points):
    """cost(usd) by linear interpolation in log-usd between measured (usd, bp) points, flat below, slope above."""
    pts = sorted(points)

    def f(usd):
        if usd <= pts[0][0]:
            return pts[0][1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if usd <= x1:
                w = (math.log(usd) - math.log(x0)) / (math.log(x1) - math.log(x0))
                return y0 + w * (y1 - y0)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        return y1 + (y1 - y0) / (math.log(x1) - math.log(x0)) * (math.log(usd) - math.log(x1))
    return f


def kraken_cost_fn(fit, sigma=None, adv=None, mult=1.0, maker=0.0):
    """Kraken leg-side cost in bp at `usd`: mult x (a + Y sigma sqrt(Q/V)) + fee - maker saving."""
    s = fit["sigma_median"] if sigma is None else sigma
    v = fit["adv_median_usd"] if adv is None else adv
    return lambda usd: mult * (fit["a_median_bp"] + fit["Y"] * s * math.sqrt(usd / v) * 1e4) + FEE["kraken"] - maker


def capacity(fit_k, hl, mult=1.0, maker=0.0, lev=1.0, sigma=None, adv=None):
    ck = kraken_cost_fn(fit_k, sigma, adv, mult, maker)
    hp = interp_loglog([(1e3, hl["1k"]), (1e4, hl["10k"]), (5e4, hl["50k"]), (2.5e5, hl["250k"])])
    ch = lambda usd: mult * hp(usd) + FEE["hyperliquid"]  # noqa: E731
    fns = {"kraken": ck, "hyperliquid": ch}
    gross = lev * (POSTERIOR[0] + R510_COST)
    net = lambda s_eur: gross - cost_drag_bp_day(s_eur * FX, lev, 20, TRADES, fns)  # noqa: E731
    rows = [{"stake_eur": s, "leg_usd": round(leg_notional(s * FX, lev), 1), "kraken_bp": round(ck(leg_notional(s * FX, lev)), 1),
             "hl_bp": round(ch(leg_notional(s * FX, lev)), 1),
             "drag_bp_day": round(cost_drag_bp_day(s * FX, lev, 20, TRADES, fns), 3),
             "net_bp_day": round(net(s), 3), "excess_over_cash": round(net(s) - CASH, 3)} for s in STAKES_EUR]
    be = breakeven_stake(net, lo=100.0, hi=1e9, cash=CASH)
    return {"lev": lev, "mult": mult, "maker": maker, "gross_bp_day": round(gross, 3), "rows": rows,
            "breakeven_eur": None if be is None else round(be, -2),
            "drag_at_r510_walk": round(cost_drag_bp_day(1000.0 * 40 / lev, lev, 20, TRADES, fns), 3)}


def m1232(df_coin):
    """Cross-section: gap compression 2026-01..03 -> 07..09 against Kraken impact cost and liquidity (descriptive)."""
    import numpy as np
    import pandas as pd
    rows = []
    for u in universe():
        try:
            k = pd.read_parquet(ROOT / "data/allvenue_funding/kraken/funding" / f"{u['kraken']}.parquet",
                                filters=[("t", "<", CUT_MS)])
            h = pd.read_parquet(ROOT / "data/allvenue_funding/hyperliquid/funding" / f"{u['hyperliquid']}.parquet",
                                filters=[("t", "<", CUT_MS)])
        except (FileNotFoundError, OSError):
            continue
        day = lambda d: pd.to_datetime(d.t, unit="ms", utc=True).dt.floor("D")  # noqa: E731
        kd, hd = k.groupby(day(k)).rate.sum(), h.groupby(day(h)).rate.sum()
        g = ((hd - kd) * 1e4).dropna()
        g = g[(g.index >= "2026-01-01") & (g.index < "2026-10-01")]
        q1, q3 = g[g.index < "2026-04-01"], g[g.index >= "2026-07-01"]
        if len(q1) < 60 or len(q3) < 60 or u["key"] not in df_coin.index:
            continue
        c = df_coin.loc[u["key"]]
        rows.append({"key": u["key"], "gap_q1": q1.mean(), "gap_q3": q3.mean(),
                     "compression": abs(q1.mean()) - abs(q3.mean()), "abs_gap_q1": abs(q1.mean()),
                     "cost_1k_bp": c.cost_1k_bp, "log_adv": math.log(c.adv), "sigma": c.sigma})
    d = pd.DataFrame(rows)
    z = lambda c: (d[c] - d[c].mean()) / d[c].std()  # noqa: E731
    X = np.column_stack([np.ones(len(d)), z("cost_1k_bp"), z("log_adv"), z("abs_gap_q1")])
    y = d.compression.to_numpy()
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    XtX = np.linalg.inv(X.T @ X)
    V = XtX @ (X.T * e ** 2) @ X @ XtX * len(y) / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(V))
    rho = float(pd.Series(d.compression).corr(d.cost_1k_bp, method="spearman"))
    terc = d.groupby(pd.qcut(d.cost_1k_bp, 3, labels=["cheap", "middle", "costly"]), observed=True)[
        ["gap_q1", "gap_q3", "abs_gap_q1", "compression"]].mean().round(3)
    d.to_csv(REVIEW / "m1232_coins.csv", index=False)
    return {"coins": int(len(d)), "coef_per_sd": {"const": round(b[0], 3), "cost_1k": round(b[1], 3),
                                                  "log_adv": round(b[2], 3), "abs_gap_q1": round(b[3], 3)},
            "t_hc1": {"cost_1k": round(b[1] / se[1], 2), "log_adv": round(b[2] / se[2], 2),
                      "abs_gap_q1": round(b[3] / se[3], 2)},
            "spearman_compression_cost": round(rho, 3), "terciles": terc.reset_index().to_dict("records"),
            "gap_q1_mean": round(float(d.gap_q1.mean()), 3), "gap_q3_mean": round(float(d.gap_q3.mean()), 3)}


def analyze():
    import numpy as np
    import pandas as pd
    REVIEW.mkdir(parents=True, exist_ok=True)
    cache = OUT / "taker_orders.parquet"          # derived: one row per taker order (kept with the dataset)
    if cache.exists():
        df = pd.read_parquet(cache)
    else:
        df = load_orders_panel()
        df.to_parquet(cache, index=False)
    df = df[(df.usd > 0) & (df.adv > 0) & (df.sigma > 0)]
    coin_adv = df.groupby("key").adv.median()
    df["cls"] = df.key.map(lambda k: class_of(coin_adv[k]))
    out = {"generated_utc": datetime.now(timezone.utc).isoformat(), "orders": int(len(df)),
           "coin_days": int(df.groupby(["key", "day"]).ngroups), "coins": int(df.key.nunique()),
           "coins_by_class": df.groupby("cls").key.nunique().to_dict()}
    out["replay"] = replay_check()
    out["fit"] = {ref: fits(df, ref) for ref in ("mark", "tmid")}
    out["binned_mark"] = binned(df, "mark")
    hl = hl_book_costs()
    out["hl_book"] = hl
    # prediction vs measurement at the owner's sizes, median coin of each class and ATLAS-E's median coin
    pred = []
    for name, _, _ in CLASSES:
        f = out["fit"]["mark"][name]
        for s in STAKES_EUR:
            for lev in (1.0, 2.0):
                q = leg_notional(s * FX, lev)
                pred.append({"class": name, "stake_eur": s, "lev": lev, "leg_usd": round(q, 1),
                             "measured_fit_bp": round(f["a_median_bp"] + f["Y"] * f["sigma_median"] * math.sqrt(q / f["adv_median_usd"]) * 1e4, 1),
                             "atlas_e_bp": round(1.28 * f["sigma_median"] * math.sqrt(q / f["adv_median_usd"]) * 1e4, 1)})
    out["prediction"] = pred
    caps = []
    for name, _, _ in CLASSES:
        for lev in (1.0, 2.0):
            for mult in (1.0, 2.0, 3.0):
                for maker in (0.0, MAKER_SAVING):
                    c = capacity(out["fit"]["mark"][name], hl, mult, maker, lev)
                    c["class"] = name
                    caps.append(c)
    atl = dict(out["fit"]["mark"]["thin"], sigma_median=0.04, adv_median_usd=207e3)
    for lev in (1.0, 2.0):
        c = capacity(atl, hl, 1.0, 0.0, lev)
        c["class"] = "atlas_median_coin_measured_Y"
        caps.append(c)
        c = capacity(dict(atl, Y=1.28), hl, 1.0, 0.0, lev)
        c["class"] = "atlas_median_coin_Y1.28"
        caps.append(c)
    out["capacity"] = caps
    fk = out["fit"]["mark"]
    coin = df.groupby("key").agg(adv=("adv", "median"), sigma=("sigma", "median"), cls=("cls", "first"))
    coin["cost_1k_bp"] = [fk[r.cls]["a_median_bp"] + fk[r.cls]["Y"] * r.sigma * math.sqrt(1000 / r.adv) * 1e4
                          for r in coin.itertuples()]
    out["m1232"] = m1232(coin)
    # second source for V: Kraken analytics trade-volume against candle volume x close on the sampled days
    ratios = []
    for u in universe():
        p = ROOT / "data/kraken_analytics_20261222/daily/trade-volume" / f"{u['kraken']}.json"
        cp = OUT / "candles" / f"{u['kraken']}.json"
        if not (p.exists() and cp.exists()):
            continue
        tv = json.loads(p.read_text())
        ser = dict(zip(tv["timestamp"], tv.get("data") or []))
        for c in json.loads(cp.read_text())["candles"]:
            t = c["time"] // 1000
            v = ser.get(t)
            if v is not None and float(v) > 0 and float(c["volume"]) > 0:
                ratios.append(float(c["volume"]) / float(v))      # both in base units
    out["volume_check"] = {"pairs": len(ratios), "median_ratio_candle_over_analytics":
                           round(float(np.median(ratios)), 3) if ratios else None}
    (REVIEW / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    import pandas as pd
    pd.DataFrame(out["binned_mark"]).to_csv(REVIEW / "binned_mark.csv", index=False)
    pd.DataFrame([dict(r, cls=c["class"], lev=c["lev"], mult=c["mult"], maker=c["maker"], breakeven_eur=c["breakeven_eur"])
                  for c in caps for r in c["rows"]]).to_csv(REVIEW / "capacity.csv", index=False)
    pd.DataFrame(pred).to_csv(REVIEW / "prediction.csv", index=False)
    print(json.dumps({k: out[k] for k in ("orders", "coin_days", "coins", "coins_by_class", "replay", "fit", "hl_book",
                                          "m1232", "volume_check")}, indent=1, default=str))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("fetch-candles")
    e = sp.add_parser("fetch-exec")
    e.add_argument("--days", type=int, default=8)
    e.add_argument("--max-pages", type=int, default=3)
    e.add_argument("--budget", type=float, default=840.0, help="seconds before a clean stop (resume by rerunning)")
    o = sp.add_parser("fetch-orders")
    o.add_argument("--warm", type=int, default=600)
    o.add_argument("--window", type=int, default=1200)
    o.add_argument("--max-pages", type=int, default=12)
    sp.add_parser("fetch-hl")
    sp.add_parser("analyze")
    a = ap.parse_args(argv)
    if a.cmd == "analyze":
        return analyze()
    return {"fetch-candles": fetch_candles, "fetch-exec": fetch_exec, "fetch-orders": fetch_orders,
            "fetch-hl": fetch_hl}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
