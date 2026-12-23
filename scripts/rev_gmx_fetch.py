"""Bounded collection of GMX v2 (Arbitrum) per-trader histories for the REVERSE track, step 2 (REV-DATA, 2026-12-23).

Source chosen by REV-MAP (docs/reviews/rev_map_20261223.md section 6): GMX's keyless GraphQL indexer, with the free
Arbitrum RPC as a second source.

Data cut: no row at or after 2026-10-01T00:00:00Z is requested. Every row request is bounded at request time:
periodAccountStats windows end at most at CUT_S - 1 (inclusive end second), tradeActions carry timestamp_lt CUT_S,
eth_getTransactionReceipt is asked only for transaction hashes of rows already bounded. Requests whose answer is
today's ranking (accountPnlSummaryStats, current leaderboards) are not made.

No evaluation-window statistic is computed here. Rows of the evaluation window are written to evaluation/ files and
are only hashed and counted; the trader sample is drawn from formation-window rows only.

Every response body is saved gzip-compressed under raw/ and logged in manifest.jsonl (key, method, URL, body, UTC
fetch time, HTTP status, bytes, sha256 of the body as received, saved file).

  python scripts/rev_gmx_fetch.py schema        # introspection (no rows)
  python scripts/rev_gmx_fetch.py frame         # periodAccountStats, all accounts, one window per calendar month
  python scripts/rev_gmx_fetch.py sample        # formation-only trader sample -> sample.csv
  python scripts/rev_gmx_fetch.py fills         # tradeActions of the sampled accounts, timestamp < cut
  python scripts/rev_gmx_fetch.py check         # second source: eth_getTransactionReceipt on a seeded sample
  python scripts/rev_gmx_fetch.py docs          # static pages: fee schedule, interface PnL code (live)
  python scripts/rev_gmx_fetch.py build         # per-trader tables -> formation/, evaluation/, pre/
"""
import gzip
import hashlib
import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.revgmx import decode_event_log, mtm_pnl, qualifying_realized, token_usd, unrealized_net, usd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "rev_gmx_20261223"
RAW = OUT / "raw"
MANIFEST = OUT / "manifest.jsonl"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CUT_S = 1790812800                 # 2026-10-01T00:00:00Z
MIN_GAP_S = 0.55                   # per host, shared by all threads: at most 2 requests a second
SQUID = "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql"
ENVIO = "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql"
ARB_RPC = "https://arb1.arbitrum.io/rpc"

_last = {}
_lock = threading.Lock()
_mlock = threading.Lock()


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttle(url):
    host = urlparse(url).netloc
    with _lock:                                  # one slot per MIN_GAP_S per host, across threads
        slot = max(time.time(), _last.get(host, 0.0) + MIN_GAP_S)
        _last[host] = slot
    wait = slot - time.time()
    if wait > 0:
        time.sleep(wait)


def fetch(key, url, body=None, method=None, timeout=120, tries=4):
    """One logged request. Returns the parsed JSON (or text) and skips the network when raw/<key> exists."""
    path = RAW / (key + ".gz")
    if path.exists():
        data = gzip.decompress(path.read_bytes())
        return _parse(data)
    method = method or ("POST" if body is not None else "GET")
    RAW.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        _throttle(url)
        t0 = utc_now()
        try:
            if method == "POST":
                r = requests.post(url, json=body, timeout=timeout, headers={"User-Agent": UA})
            else:
                r = requests.get(url, timeout=timeout, headers={"User-Agent": UA})
        except requests.RequestException as exc:
            print(f"  {key}: {type(exc).__name__}, retry {attempt + 1}", flush=True)
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code in (429, 502, 503, 504):
            print(f"  {key}: HTTP {r.status_code}, back off", flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        data = r.content
        rec = {"key": key, "method": method, "url": url, "body": body, "utc": t0, "status": r.status_code,
               "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": "raw/" + key + ".gz"}
        ok = r.status_code == 200 and not _gql_error(data)
        if ok:
            path.write_bytes(gzip.compress(data, mtime=0))
        else:
            rec["file"] = None
            rec["error_head"] = data[:300].decode("utf-8", "replace")
        with _mlock, open(MANIFEST, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        if not ok:
            raise RuntimeError(f"{key}: HTTP {r.status_code} {rec['error_head'][:200]}")
        return _parse(data)
    raise RuntimeError(f"{key}: gave up after {tries} tries")


def _parse(data):
    try:
        return json.loads(data)
    except ValueError:
        return data.decode("utf-8", "replace")


def _gql_error(data):
    if not data[:1] == b"{":
        return False
    try:
        d = json.loads(data)
    except ValueError:
        return False
    return isinstance(d, dict) and bool(d.get("errors")) and not d.get("data")


def gql(key, query, url=SQUID):
    return fetch(key, url, {"query": query})


# ---------------------------------------------------------------- schema (no rows)
def cmd_schema():
    types = ["TradeAction", "PositionChange", "AccountStat", "PeriodAccountStatObject", "Position", "MarketInfo",
             "Market", "TokenInfo"]
    q = " ".join(f'{t[0].lower()}{i}:__type(name:"{t}"){{name fields{{name type{{name kind ofType{{name kind}}}}}}}}'
                 for i, t in enumerate(types))
    d = gql("schema_squid_types", "{" + q + "}")
    for k, v in d["data"].items():
        if v:
            print(v["name"], [f["name"] for f in v["fields"]])
    d = gql("schema_squid_query_args", '{__type(name:"Query"){fields{name args{name type{name kind ofType{name kind}}}}}}')
    names = [f["name"] for f in d["data"]["__type"]["fields"]]
    print("squid query fields:", len(names))
    d = gql("schema_envio_query", '{__schema{queryType{fields{name}}}}', url=ENVIO)
    en = [f["name"] for f in d["data"]["__schema"]["queryType"]["fields"]]
    print("envio query fields:", len(en), [n for n in en if "eriod" in n or "ccount" in n][:30])


DAILY_FIELDS = ("id account period dayTimestamp wins losses realizedPnl volume netCapital maxCapital cumsumSize "
                "cumsumCollateral sumMaxSize closedCount positions realizedFees realizedSwapFees realizedPriceImpact "
                "realizedSwapImpact deposits positiveFundingFeesUsd netCapitalDelta maxNetCapitalRunningDelta")
PERIOD_FIELDS = ("id realizedFees realizedSwapFees positiveFundingFeesUsd realizedPriceImpact realizedSwapImpact "
                 "realizedPnl startUnrealizedFees startUnrealizedPriceImpact startUnrealizedPnl netCapital maxCapital "
                 "sumMaxSize volume cumsumSize cumsumCollateral closedCount wins losses")


def _bounded(t_end_s):
    if t_end_s > CUT_S:
        raise ValueError(f"request end {t_end_s} is after the cut {CUT_S}")
    return t_end_s


# ---------------------------------------------------------------- semantics of periodAccountStats' window (pre-cut)
def cmd_semantics():
    """Is `to` exclusive of the day that starts at `to`? Compared on two formation days of 2025-07 (no outcome)."""
    d0, d1, d2 = 1751328000, 1751414400, 1751500800          # 2025-07-01, 07-02, 07-03 00:00 UTC
    per = gql("sem_period_20250701_to_20250702",
              f'{{periodAccountStats(limit:99999, where:{{from:{d0}, to:{d1}}}){{id realizedPnl volume closedCount}}}}')
    day = gql("sem_daily2k_20250701_20250702",
              f'{{accountStats(limit:2000, orderBy:id_ASC, where:{{period_eq:"1d", dayTimestamp_gte:{d0}, dayTimestamp_lt:{d2}}})'
              f'{{account dayTimestamp realizedPnl volume closedCount}}}}')
    per = {r["id"]: r for r in per["data"]["periodAccountStats"]}
    rows = day["data"]["accountStats"]
    only0, both = {}, {}
    for r in rows:
        acc = r["account"]
        both.setdefault(acc, [0, 0])
        both[acc][0] += int(r["volume"])
        both[acc][1] += int(r["closedCount"])
        if int(r["dayTimestamp"]) == d0:
            only0[acc] = [int(r["volume"]), int(r["closedCount"])]
    m0 = sum(1 for a, p in per.items() if [int(p["volume"]), int(p["closedCount"])] == only0.get(a, [0, 0]))
    m01 = sum(1 for a, p in per.items() if [int(p["volume"]), int(p["closedCount"])] == both.get(a, [0, 0]))
    print(json.dumps({"period_accounts": len(per), "daily_rows": len(rows), "accounts_day0": len(only0),
                      "accounts_day0_or_1": len(both), "period_eq_day0_only": m0, "period_eq_day0_plus_day1": m01}))


# ---------------------------------------------------------------- windows (fixed in REV-DATA, before any statistic)
DAY = 86400
PRE = (1688169600, 1727740800)            # 2023-07-01 .. 2024-10-01 (exclusive), calendar months
FORMATION = (1727740800, 1759276800)      # 2024-10-01 .. 2025-10-01 (exclusive), 7-day windows + 1-day remainder
EVALUATION = (1759276800, CUT_S)          # 2025-10-01 .. 2026-10-01 (exclusive), 7-day windows + 1-day remainder
SEGMENTS = {"pre": PRE, "formation": FORMATION, "evaluation": EVALUATION}


def _ymd(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%d")


def windows(seg):
    """[from, to) windows of a segment; `to` is exclusive of the day that starts at `to` (cmd_semantics)."""
    a, b = SEGMENTS[seg]
    out = []
    if seg == "pre":
        y, m = 2023, 7
        t = a
        while t < b:
            y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
            t2 = int(datetime(y2, m2, 1, tzinfo=timezone.utc).timestamp())
            out.append((t, min(t2, b)))
            t, y, m = t2, y2, m2
    else:
        t = a
        while t < b:
            out.append((t, min(t + 7 * DAY, b)))
            t += 7 * DAY
    for f, t in out:
        assert 0 < t - f <= 89 * DAY and _bounded(t) <= CUT_S
    return out


def frame_key(seg, f, t):
    return f"frame_{seg}_{_ymd(f)}_{_ymd(t)}"


def cmd_frame(*segs):
    """periodAccountStats for every account with a record in each window (losers and idle holders included)."""
    for seg in segs or ("pre", "formation", "evaluation"):
        ws = windows(seg)
        for i, (f, t) in enumerate(ws):
            q = f'{{periodAccountStats(limit:99999, where:{{from:{f}, to:{_bounded(t)}}}){{{PERIOD_FIELDS}}}}}'
            gql(frame_key(seg, f, t), q)
            if seg != "evaluation":                      # evaluation windows: fetched and hashed, never summarised
                print(f"  {seg} {i + 1}/{len(ws)} {_ymd(f)}..{_ymd(t)}", flush=True)
        print(f"{seg}: {len(ws)} windows done", flush=True)


SEED = 20261223


def load_raw(key):
    return json.loads(gzip.decompress((RAW / (key + ".gz")).read_bytes()))


def cmd_boundary():
    """Unrealized state of every open position at 2025-10-01 00:00 (end of formation): start* fields only."""
    f = EVALUATION[0]
    gql("boundary_20251001", f'{{periodAccountStats(limit:99999, where:{{from:{f}, to:{f + DAY}}})'
                             f'{{id startUnrealizedPnl startUnrealizedFees startUnrealizedPriceImpact}}}}')
    print("boundary done")


def formation_weekly():
    """Per account and formation week: realized qualifying pnl and the unrealized state at the week's start."""
    ws = windows("formation")
    rows = []
    for k, (f, t) in enumerate(ws):
        for r in load_raw(frame_key("formation", f, t))["data"]["periodAccountStats"]:
            rows.append({"account": r["id"], "week": k, "from": f, "to": t, "q_realized": qualifying_realized(r),
                         "u_start": unrealized_net(r),
                         "volume": usd(r["volume"]), "max_capital": usd(r["maxCapital"]),
                         "closed": int(r["closedCount"]), "wins": int(r["wins"]), "losses": int(r["losses"])})
    end = {r["id"]: unrealized_net(r)
           for r in load_raw("boundary_20251001")["data"]["periodAccountStats"]}
    return rows, end, len(ws)


def cmd_sample():
    """Fill-download set, from formation-window rows only (seeded; written to sample.csv)."""
    import numpy as np
    import pandas as pd
    rows, end, nw = formation_weekly()
    w = pd.DataFrame(rows)
    w = w.sort_values(["account", "week"])
    # mark-to-market weekly pnl: realized in week k + U(start of k+1) - U(start of k); U = 0 when absent
    u = w.pivot_table(index="account", columns="week", values="u_start", aggfunc="sum").reindex(
        columns=range(nw)).fillna(0.0)
    u[nw] = pd.Series(end).reindex(u.index).fillna(0.0)
    q = w.pivot_table(index="account", columns="week", values="q_realized", aggfunc="sum").reindex(
        columns=range(nw)).fillna(0.0)
    mtm = mtm_pnl(q, u[list(range(nw))].values, u[list(range(1, nw + 1))].values)
    act = w[w.closed + (w.volume > 0) > 0].groupby("account").week.nunique()
    s = pd.DataFrame({"pnl": mtm.sum(axis=1), "mean_w": mtm.mean(axis=1), "sd_w": mtm.std(axis=1, ddof=1)})
    s["t_w"] = s.mean_w / s.sd_w.replace(0, np.nan) * np.sqrt(nw)
    s["active_weeks"] = act.reindex(s.index).fillna(0).astype(int)
    g = w.groupby("account")
    s["volume"] = g.volume.sum()
    s["closed"] = g.closed.sum()
    s["max_capital"] = g.max_capital.max()
    s = s[(s.active_weeks > 0)]
    top_pnl = s.sort_values("pnl", ascending=False).head(250).index
    top_t = s[s.active_weeks >= 8].sort_values("t_w", ascending=False).head(250).index
    bottom = s.sort_values("pnl").head(100).index
    chosen = set(top_pnl) | set(top_t) | set(bottom)
    rest = sorted(set(s.index) - chosen)
    rng = np.random.default_rng(SEED)
    ctrl = list(rng.choice(rest, size=min(400, len(rest)), replace=False))
    out = pd.DataFrame({"account": sorted(chosen | set(ctrl))})
    out["in_top_pnl250"] = out.account.isin(top_pnl)
    out["in_top_t250"] = out.account.isin(top_t)
    out["in_bottom_pnl100"] = out.account.isin(bottom)
    out["in_random400"] = out.account.isin(ctrl)
    out.to_csv(OUT / "sample.csv", index=False)
    print(json.dumps({"formation_accounts_active": int(len(s)), "formation_accounts_any_row": int(w.account.nunique()),
                      "sample": int(len(out)), "top_pnl": len(top_pnl), "top_t": len(top_t),
                      "overlap_top": len(set(top_pnl) & set(top_t)), "bottom": len(bottom), "random": len(ctrl)}))


TA_FIELDS = ("id eventName orderType account marketAddress isLong sizeDeltaUsd sizeDeltaInTokens positionSizeInUsd "
             "positionSizeInTokens executionPrice triggerPrice acceptablePrice indexTokenPriceMin indexTokenPriceMax "
             "collateralTokenPriceMin collateralTokenPriceMax initialCollateralTokenAddress initialCollateralDeltaAmount "
             "pnlUsd basePnlUsd positionFeeAmount borrowingFeeAmount fundingFeeAmount liquidationFeeAmount "
             "uiFeeAmount traderDiscountAmount priceImpactUsd totalImpactUsd swapFeeUsd swapImpactUsd "
             "positionLifecycleId isFundingFeeSettle decreasePositionSwapType timestamp blockNumber transactionHash "
             "logIndex")
PC_FIELDS = ("id type account market collateralToken isLong sizeInUsd sizeInTokens sizeDeltaUsd sizeDeltaInTokens "
             "collateralAmount collateralTokenPriceMin collateralDeltaAmount executionPrice basePnlUsd priceImpactUsd "
             "feesAmount maxSize isWin timestamp block")
BATCH = 40


def _sample_accounts():
    import pandas as pd
    s = pd.read_csv(OUT / "sample.csv")
    pri = s.in_top_pnl250 | s.in_top_t250 | s.in_bottom_pnl100       # ranked groups first, random controls last
    return list(s[pri].account) + list(s[~pri].account)


def _pages(entity, fields, prefix, accounts, extra=""):
    acc = json.dumps(accounts)
    last, page, n = "", 0, 0
    while True:
        cur = f', id:{{_gt:"{last}"}}' if last else ""
        q = (f'{{{entity}(limit:1000, order_by:{{id:asc}}, where:{{chainId:{{_eq:42161}}, account:{{_in:{acc}}}, '
             f'timestamp:{{_lt:{CUT_S}}}{extra}{cur}}}){{{fields}}}}}')
        rows = gql(f"{prefix}_p{page:04d}", q, url=ENVIO)["data"][entity]
        n += len(rows)
        if len(rows) < 1000:
            return n
        last, page = rows[-1]["id"], page + 1


def cmd_fillsp(start="0"):
    """Trade actions and position changes as two threads sharing the per-host throttle."""
    ts = [threading.Thread(target=cmd_fills, args=(k, start)) for k in ("ta", "pc")]
    for t in ts:
        t.start()
    for t in ts:
        t.join()


def cmd_fills(kind="both", start="0"):
    accs = _sample_accounts()
    for b in range(int(start), (len(accs) + BATCH - 1) // BATCH):
        part = accs[b * BATCH:(b + 1) * BATCH]
        t0, out = time.time(), []
        if kind in ("both", "ta"):
            out.append(_pages("TradeAction", TA_FIELDS, f"fills_b{b:03d}", part, ', eventName:{_eq:"OrderExecuted"}'))
        if kind in ("both", "pc"):
            out.append(_pages("PositionChange", PC_FIELDS, f"poschg_b{b:03d}", part))
        print(f"  batch {b} accounts {len(part)} rows {out} {time.time() - t0:.0f}s", flush=True)


EVENT_EMITTER = "0xc8ee91a54287db53897056e12d9819156d3822fb"


def _all_rows(prefix, entity):
    rows = []
    for p in sorted(RAW.glob(prefix + "_b*_p*.gz")):
        rows += json.loads(gzip.decompress(p.read_bytes()))["data"][entity]
    return rows


def cmd_check(n="24"):
    """Second source: seeded formation-window fills against the Arbitrum receipt's PositionIncrease/Decrease event."""
    import random
    ta = [r for r in _all_rows("fills", "TradeAction")
          if FORMATION[0] <= int(r["timestamp"]) < FORMATION[1] and int(r["orderType"]) in (0, 2, 4, 5, 6, 7)
          and int(r["sizeDeltaUsd"]) > 0]
    pick = random.Random(SEED).sample(ta, int(n))
    res = []
    for k, r in enumerate(pick):
        rc = fetch(f"check_receipt_{k:02d}", ARB_RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_getTransactionReceipt",
                                                      "params": [r["transactionHash"]]})["result"]
        evs = []
        for lg in rc["logs"]:
            if lg["address"].lower() != EVENT_EMITTER or len(lg["topics"]) < 2:
                continue
            try:
                ev = decode_event_log(lg["data"])
            except (IndexError, UnicodeDecodeError, ValueError):
                continue
            if ev["eventName"] in ("PositionIncrease", "PositionDecrease"):
                evs.append(ev)
        m = [e for e in evs if e["address"].get("account", "").lower() == r["account"].lower()
             and e["address"].get("market", "").lower() == r["marketAddress"].lower()
             and e["uint"].get("sizeDeltaUsd") == int(r["sizeDeltaUsd"])]
        e = m[0] if m else None
        res.append({"k": k, "tx": r["transactionHash"], "block_indexer": int(r["blockNumber"]),
                    "block_chain": int(rc["blockNumber"], 16), "matched": bool(e),
                    "event": e["eventName"] if e else None,
                    "execution_price_equal": bool(e) and e["uint"].get("executionPrice") == int(r["executionPrice"]),
                    "size_after_equal": bool(e) and e["uint"].get("sizeInUsd") == int(r["positionSizeInUsd"]),
                    "is_long_equal": bool(e) and e["bool"].get("isLong") == bool(r["isLong"]),
                    "base_pnl_equal": (bool(e) and e["eventName"] == "PositionDecrease"   # increases carry none
                                       and e["int"].get("basePnlUsd") == int(r["basePnlUsd"])),
                    "event_keys": sorted(e["uint"])[:40] if e else None})
    summ = {k: sum(1 for x in res if x[k]) for k in ("matched", "execution_price_equal", "size_after_equal",
                                                     "is_long_equal", "base_pnl_equal")}
    summ["decreases"] = sum(1 for x in res if x["event"] == "PositionDecrease")
    summ["n"] = len(res)
    summ["block_equal"] = sum(1 for x in res if x["block_indexer"] == x["block_chain"])
    summ["rows_in_formation_window"] = len(res)          # selected by timestamp in FORMATION
    (OUT / "check_receipts.json").write_text(json.dumps({"summary": summ, "rows": res}, indent=1) + "\n")
    print(json.dumps(summ))


def _seg(ts):
    for name, (a, b) in SEGMENTS.items():
        if a <= ts < b:
            return name
    raise ValueError(f"timestamp outside the collected span: {ts}")


def _u(r, k):
    v = r.get(k)
    return float("nan") if v is None else usd(v)


def _tok(r, k, pk):
    v, p = r.get(k), r.get(pk)
    return float("nan") if v is None or p is None else token_usd(v, p)


def _fill_row(r):
    return {"account": r["account"], "ts": int(r["timestamp"]), "block": int(r["blockNumber"]),
            "tx": r["transactionHash"], "log_index": r.get("logIndex"), "id": r["id"], "market": r["marketAddress"],
            "is_long": bool(r["isLong"]), "order_type": int(r["orderType"]),
            "collateral_token": r["initialCollateralTokenAddress"],
            "size_delta_usd": _u(r, "sizeDeltaUsd"), "size_after_usd": _u(r, "positionSizeInUsd"),
            "execution_price_raw": r["executionPrice"], "index_price_min_raw": r["indexTokenPriceMin"],
            "index_price_max_raw": r["indexTokenPriceMax"], "trigger_price_raw": r["triggerPrice"],
            "size_delta_tokens_raw": r["sizeDeltaInTokens"],
            "collateral_delta_usd": _tok(r, "initialCollateralDeltaAmount", "collateralTokenPriceMin"),
            "pnl_usd": _u(r, "pnlUsd"), "base_pnl_usd": _u(r, "basePnlUsd"),
            "position_fee_usd": _tok(r, "positionFeeAmount", "collateralTokenPriceMin"),
            "borrowing_fee_usd": _tok(r, "borrowingFeeAmount", "collateralTokenPriceMin"),
            "funding_fee_usd": _tok(r, "fundingFeeAmount", "collateralTokenPriceMin"),
            "liquidation_fee_usd": _tok(r, "liquidationFeeAmount", "collateralTokenPriceMin"),
            "ui_fee_usd": _tok(r, "uiFeeAmount", "collateralTokenPriceMin"),
            "trader_discount_usd": _tok(r, "traderDiscountAmount", "collateralTokenPriceMin"),
            "price_impact_usd": _u(r, "priceImpactUsd"), "total_impact_usd": _u(r, "totalImpactUsd"),
            "position_lifecycle_id": r.get("positionLifecycleId"), "is_funding_settle": r.get("isFundingFeeSettle")}


def _pos_row(r):
    return {"account": r["account"], "ts": int(r["timestamp"]), "block": int(r["block"]), "id": r["id"],
            "type": r["type"], "market": r["market"], "collateral_token": r["collateralToken"],
            "is_long": bool(r["isLong"]), "size_after_usd": _u(r, "sizeInUsd"), "size_delta_usd": _u(r, "sizeDeltaUsd"),
            "size_after_tokens_raw": r["sizeInTokens"], "execution_price_raw": r["executionPrice"],
            "collateral_after_usd": _tok(r, "collateralAmount", "collateralTokenPriceMin"),
            "collateral_delta_usd": _tok(r, "collateralDeltaAmount", "collateralTokenPriceMin"),
            "base_pnl_usd": _u(r, "basePnlUsd"), "price_impact_usd": _u(r, "priceImpactUsd"),
            "fees_usd": _tok(r, "feesAmount", "collateralTokenPriceMin"), "max_size_usd": _u(r, "maxSize"),
            "is_win": r.get("isWin")}


def _frame_row(r, seg, f, t):
    out = {"account": r["id"], "segment": seg, "from": f, "to": t}
    for k in PERIOD_FIELDS.split()[1:]:
        out[k] = int(r[k]) if k in ("closedCount", "wins", "losses") else usd(r[k])
    return out


def cmd_build():
    """Per-trader tables split by window. Prints formation-side counts only; evaluation files are only written."""
    import pandas as pd
    for sub in ("frame", "fills", "positions", "formation"):
        (OUT / sub).mkdir(exist_ok=True)
    for seg in SEGMENTS:
        rows = [_frame_row(r, seg, f, t) for f, t in windows(seg)
                for r in load_raw(frame_key(seg, f, t))["data"]["periodAccountStats"]]
        pd.DataFrame(rows).to_parquet(OUT / "frame" / f"weekly_{seg}.parquet" if seg != "pre" else
                                      OUT / "frame" / "monthly_pre.parquet", index=False)
    b = load_raw("boundary_20251001")["data"]["periodAccountStats"]
    pd.DataFrame([{"account": r["id"], "u_net_20251001": unrealized_net(r), "u_pnl": usd(r["startUnrealizedPnl"]),
                   "u_fees": usd(r["startUnrealizedFees"]), "u_price_impact": usd(r["startUnrealizedPriceImpact"])}
                  for r in b]).to_parquet(OUT / "frame" / "boundary_20251001.parquet", index=False)
    for prefix, entity, conv, sub in (("fills", "TradeAction", _fill_row, "fills"),
                                      ("poschg", "PositionChange", _pos_row, "positions")):
        rows = [conv(r) for r in _all_rows(prefix, entity)]
        df = pd.DataFrame(rows).drop_duplicates("id").sort_values(["account", "ts", "id"])
        assert int(df.ts.max()) < CUT_S
        df["segment"] = [_seg(t) for t in df.ts]
        for seg in SEGMENTS:
            df[df.segment == seg].drop(columns="segment").to_parquet(OUT / sub / f"{seg}.parquet", index=False)
        print(sub, "formation rows", int((df.segment == "formation").sum()), "pre rows", int((df.segment == "pre").sum()))
    # formation-only per-trader summary (descriptive; no evaluation row is read here)
    import pyarrow.parquet as pq
    fl = pq.read_table(OUT / "fills" / "formation.parquet").to_pandas()
    fee_cols = ["position_fee_usd", "borrowing_fee_usd", "funding_fee_usd", "liquidation_fee_usd", "ui_fee_usd"]
    g = fl.groupby("account")
    summ = pd.DataFrame({"fills": g.size(), "volume_usd": g.size_delta_usd.sum(), "pnl_usd": g.pnl_usd.sum(),
                         "fees_usd": g[fee_cols].sum().sum(axis=1), "funding_paid_usd": g.funding_fee_usd.sum(),
                         "price_impact_usd": g.price_impact_usd.sum(), "markets": g.market.nunique(),
                         "liquidations": g.order_type.apply(lambda s: int((s == 7).sum())),
                         "first_ts": g.ts.min(), "last_ts": g.ts.max()})
    smp = pd.read_csv(OUT / "sample.csv").set_index("account")
    summ = smp.join(summ, how="left")
    summ.reset_index().to_parquet(OUT / "formation" / "trader_summary_fills.parquet", index=False)
    print("formation summary accounts", len(summ), "with formation fills", int(summ.fills.notna().sum()))


def cmd_codes():
    """eth_getCode of every sampled account (contract wallets, vaults, routers).

    The free RPC keeps no historical state ("missing trie node" at formation blocks: raw/codes_000..047), so code is
    read at the latest block: a static fact about the address, not a venue row. EIP-7702 delegations (0xef0100...)
    can be set after the cut and are flagged apart."""
    blk = "latest"
    accs = sorted(_sample_accounts())
    out = []
    for k in range(0, len(accs), 20):
        part = accs[k:k + 20]
        body = [{"jsonrpc": "2.0", "id": j, "method": "eth_getCode", "params": [a, blk]} for j, a in enumerate(part)]
        res = fetch(f"codes_latest_{k // 20:03d}", ARB_RPC, body)
        by_id = {x["id"]: x for x in res}
        for j, a in enumerate(part):
            x = by_id.get(j, {})
            code = x.get("result")
            out.append({"account": a, "block": blk, "code_bytes": None if code is None else (len(code) - 2) // 2,
                        "eip7702": bool(code) and code.startswith("0xef0100"), "error": (x.get("error") or {}).get("message")})
    import pandas as pd
    df = pd.DataFrame(out)
    df.to_csv(OUT / "account_code.csv", index=False)
    print(json.dumps({"block": blk, "accounts": len(df), "errors": int(df.error.notna().sum()),
                      "contracts": int((df.code_bytes.astype(float).fillna(0) > 0).sum()), "eip7702": int(df.eip7702.sum())}))


def cmd_weekly():
    """Formation-only per-account weekly mark-to-market pnl (all accounts in the frame), for REV-PREREG's power."""
    import pandas as pd
    rows, end, nw = formation_weekly()
    w = pd.DataFrame(rows)
    u = w.pivot_table(index="account", columns="week", values="u_start", aggfunc="sum").reindex(
        columns=range(nw)).fillna(0.0)
    u[nw] = pd.Series(end).reindex(u.index).fillna(0.0)
    w["u_end"] = [u.at[a, k + 1] for a, k in zip(w.account, w.week)]
    w["u_start_filled"] = [u.at[a, k] for a, k in zip(w.account, w.week)]
    w["mtm_pnl"] = mtm_pnl(w.q_realized, w.u_start_filled, w.u_end)
    w.drop(columns="u_start_filled").to_parquet(OUT / "formation" / "weekly_mtm.parquet", index=False)
    print(json.dumps({"rows": len(w), "accounts": int(w.account.nunique()), "weeks": nw}))


def cmd_consistency():
    """Formation window only: per-account sum of fill pnl and volume against the frame's server-side totals."""
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    fl = pq.read_table(OUT / "fills" / "formation.parquet", columns=["account", "pnl_usd", "base_pnl_usd",
                                                                    "price_impact_usd", "size_delta_usd"]).to_pandas()
    fr = pq.read_table(OUT / "frame" / "weekly_formation.parquet",
                       columns=["account", "realizedPnl", "volume"]).to_pandas()
    a = fl.groupby("account").agg(pnl_fills=("pnl_usd", "sum"), base_fills=("base_pnl_usd", "sum"),
                                  vol_fills=("size_delta_usd", "sum"))
    b = fr.groupby("account").agg(pnl_frame=("realizedPnl", "sum"), vol_frame=("volume", "sum"))
    j = a.join(b, how="inner")
    rel_v = (j.vol_fills - j.vol_frame).abs() / j.vol_frame.abs().clip(lower=1.0)
    rel_p = (j.pnl_fills - j.pnl_frame).abs() / j.pnl_frame.abs().clip(lower=1.0)
    out = {"accounts": int(len(j)), "volume_corr": float(np.corrcoef(j.vol_fills, j.vol_frame)[0, 1]),
           "pnl_corr": float(np.corrcoef(j.pnl_fills, j.pnl_frame)[0, 1]),
           "volume_within_1pct": int((rel_v < 0.01).sum()), "pnl_within_1pct": int((rel_p < 0.01).sum()),
           "volume_ratio_median": float((j.vol_fills / j.vol_frame.replace(0, np.nan)).median()),
           "base_pnl_corr": float(np.corrcoef(j.base_fills, j.pnl_frame)[0, 1]),
           "base_pnl_within_1pct": int(((j.base_fills - j.pnl_frame).abs() / j.pnl_frame.abs().clip(lower=1.0)
                                        < 0.01).sum())}
    (OUT / "check_consistency.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    cmds = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]](*sys.argv[2:])
