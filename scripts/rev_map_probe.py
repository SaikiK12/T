"""Feasibility probes for the REVERSE track, step 1 (REV-MAP, 2026-12-23).

Question: which free, public, per-trader data source can support a point-in-time study of top traders before
2026-10-01 (docs/reviews/rev_map_20261223.md)?

No outcome statistic. A probe records the HTTP status, the byte count, the sha256 of the body, and a structural
summary only: field names, row counts, distinct account counts, Wayback capture dates and sizes, or keyword
snippets of a static page. No PnL, price, position, funding or leaderboard value is printed or stored.

Data cut: every request that can return venue rows is bounded before 2026-10-01 at request time (a date in the S3
path, a createdBeforeOrAt / endTime / timestamp_lt parameter, or Wayback's to=20260930). Requests whose answer is
today's ranking (current leaderboards, current copy-trading lists) are not made at all.

Raw bodies go to a temporary cache outside the repo (deleted at the end of the step); the record is
docs/reviews/rev_map_20261223/probes.jsonl (one JSON line per request: key, method, URL, body, UTC time, status,
bytes, sha256, summary).

  python scripts/rev_map_probe.py list
  python scripts/rev_map_probe.py run KEY [KEY ...]     # <= 2 requests per second per host
"""
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "docs" / "reviews" / "rev_map_20261223" / "probes.jsonl"
CACHE = Path("/projects/sandbox/tmp_revmap")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CUT_MS = 1790812800000            # 2026-10-01T00:00:00Z
MIN_GAP_S = 0.6                   # per host: at most 2 requests a second, with margin
WB_TO = "20260930235959"

DRIFT_S3 = "https://drift-historical-data-v2.s3.eu-west-1.amazonaws.com"
DRIFT_PROG = "dRiftyHA39MWEi3m9aunc5MzRF1JYuBsbn6VPcn33UH"


def cdx(url, match="exact", extra=""):
    return ("https://web.archive.org/cdx/search/cdx?url=" + url + "&matchType=" + match + "&to=" + WB_TO
            + "&output=json&fl=timestamp,statuscode,mimetype,length,original" + extra)


# key -> (method, url, json body or None, summary kind, note)
PROBES = {
    # --- Hyperliquid: point-in-time leaderboard captures (Wayback, before the cut) and the archive docs
    "hl_wb_stats_lb": ("GET", cdx("stats-data.hyperliquid.xyz/Mainnet/leaderboard"), None, "cdx",
                       "Wayback captures of the full leaderboard JSON (M065: today's ranking only on the live host)"),
    "hl_wb_app_lb": ("GET", cdx("app.hyperliquid.xyz/leaderboard"), None, "cdx",
                     "Wayback captures of the leaderboard page (JavaScript shell)"),
    "hl_docs_hist": ("GET", "https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data", None, "page",
                     "static docs: what the public archive buckets hold and who pays"),
    "hl_docs_info": ("GET", "https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint",
                     None, "page", "static docs: userFillsByTime bounds and the 10,000-fill cap"),
    # --- Drift: public S3 historical data (v2), bounded by the date in the path
    "drift_docs_hist": ("GET", "https://docs.drift.trade/historical-data/historical-data-v2", None, "page",
                        "static docs: S3 layout and record types"),
    "drift_s3_list_root": ("GET", DRIFT_S3 + "/?list-type=2&delimiter=/", None, "s3list_raw",
                           "anonymous ListObjectsV2: top-level folders"),
    "drift_s3_list_prog": ("GET", DRIFT_S3 + "/?list-type=2&delimiter=/&prefix=program/" + DRIFT_PROG + "/", None,
                           "s3list_raw", "anonymous ListObjectsV2: folders under the program id"),
    "drift_s3_list_markets": ("GET", DRIFT_S3 + "/?list-type=2&delimiter=/&prefix=program/" + DRIFT_PROG + "/market/",
                              None, "s3list", "anonymous ListObjectsV2: market folders"),
    "drift_s3_list_users": ("GET", DRIFT_S3 + "/?list-type=2&delimiter=/&max-keys=1000&prefix=program/" + DRIFT_PROG
                            + "/user/", None, "s3list", "anonymous ListObjectsV2: first page of per-user folders"),
    "drift_s3_sol_20240301": ("GET", DRIFT_S3 + "/program/" + DRIFT_PROG + "/market/SOL-PERP/tradeRecords/2024/20240301",
                              None, "csv", "one market-day of trade records (structure and counterparties only)"),
    "drift_s3_sol_20230115": ("HEAD", DRIFT_S3 + "/program/" + DRIFT_PROG + "/market/SOL-PERP/tradeRecords/2023/20230115",
                              None, "head", "history depth: does an early-2023 market-day exist"),
    "drift_s3_sol_20221215": ("HEAD", DRIFT_S3 + "/program/" + DRIFT_PROG + "/market/SOL-PERP/tradeRecords/2022/20221215",
                              None, "head", "history depth: launch month"),
    "drift_s3_sol_20260930": ("HEAD", DRIFT_S3 + "/program/" + DRIFT_PROG + "/market/SOL-PERP/tradeRecords/2026/20260930",
                              None, "head", "coverage up to the last day before the cut (existence and size only)"),
    "drift_s3_btc_20240301": ("HEAD", DRIFT_S3 + "/program/" + DRIFT_PROG + "/market/BTC-PERP/tradeRecords/2024/20240301",
                              None, "head", "size of a second market-day"),
    "velocity_openapi": ("GET", "https://data.velocity.exchange/openapi.json", None, "openapi",
                         "static spec of the Data API that now serves the Drift archive (paths and parameters only)"),
    "velocity_dataapi_md": ("GET", "https://docs.velocity.exchange/developers/data-api.md", None, "md",
                            "static docs, markdown: archive coverage and request conventions"),
    "velocity_migrate_md": ("GET", "https://docs.velocity.exchange/developers/migrate-from-drift.md", None, "md",
                            "static docs, markdown: what Velocity is and what became of Drift's history"),
    "velocity_sol_20250301": ("GET", "https://data.velocity.exchange/market/SOL-PERP/trades/2025/3/1?format=csv",
                              None, "csv", "does the Velocity archive serve a Drift-era market-day (structure only)"),
    "velocity_sol_20260815": ("GET", "https://data.velocity.exchange/market/SOL-PERP/trades/2026/8/15?format=csv",
                              None, "csv", "a Velocity-era market-day (structure only)"),
    "driftapi_sol_20250301": ("GET", "https://data.api.drift.trade/market/SOL-PERP/trades/2025/3/1?format=csv",
                              None, "csv", "the old Drift Data API host, same Drift-era day"),
    "drift_v1_list_root": ("GET", "https://drift-historical-data.s3.eu-west-1.amazonaws.com/?list-type=2&delimiter=/",
                           None, "s3list_raw", "the older v1 bucket: anything left"),
    "drift_v2_list_any": ("GET", DRIFT_S3 + "/?list-type=2&max-keys=5", None, "s3list_raw",
                          "the v2 bucket without a delimiter: any key at all"),
    "velocity_sol_20260715": ("GET", "https://data.velocity.exchange/market/SOL-PERP/trades/2026/7/15?format=csv",
                              None, "csv", "a day near Velocity's relaunch (structure only)"),
    "velocity_sol_20260315": ("GET", "https://data.velocity.exchange/market/SOL-PERP/trades/2026/3/15?format=csv",
                              None, "csv", "a Drift-era day two weeks before the 2026-04-01 exploit (structure only)"),
    "velocity_sol_20250301_json": ("GET", "https://data.velocity.exchange/market/SOL-PERP/trades/2025/3/1", None,
                                   "json", "same Drift-era day as JSON: empty list or error"),
    "okx_wb_capture_202506": ("GET", "https://web.archive.org/web/20250615000000id_/https://www.okx.com/copy-trading",
                              None, "embedded", "a pre-cut capture of the OKX lead list page: is the list in the HTML"),
    "gmx_where_types": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                        {"query": "{a:__type(name:\"Query\"){fields{name args{name type{name kind ofType{name kind}}}}}}"},
                        "gqlargs", "argument types of periodAccountStats and accountPnlHistoryStats (no data)"),
    "gmx_accountdays_pre_cut": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                                {"query": "{accountStatsConnection(orderBy:id_ASC, where:{period_eq:\"1d\", "
                                          "dayTimestamp_lt:1790812800}){totalCount}}"}, "gqlcount2",
                                "number of daily account-stat rows before the cut (count only)"),
    "gmx_terms": ("GET", "https://gmx.io/terms", None, "page", "static: GMX interface terms, restricted countries"),
    "velocity_news": ("GET", "https://cryptobriefing.com/velocity-perpetuals-exchange-wind-down/", None, "page",
                      "static: Velocity (ex-Drift) wind-down announcement, secondary"),
    "hl_wb_capture_20250126": ("GET", "https://web.archive.org/web/20250126034319id_/"
                               "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard", None, "hlboard",
                               "earliest pre-cut capture of the full leaderboard: row count and field names only"),
    "hl_wb_capture_20260914": ("GET", "https://web.archive.org/web/20260914031920id_/"
                               "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard", None, "hlboard",
                               "latest pre-cut capture of the full leaderboard: row count and field names only"),
    "gmx_envio_typename": ("POST", "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql",
                           {"query": "{__typename}"}, "json", "is the Envio replacement endpoint keyless (no data)"),
    "gmx_where_input": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                        {"query": "{a:__type(name:\"WhereInput\"){inputFields{name}} "
                                  "b:__type(name:\"AccountVolumeWhereInput\"){inputFields{name}}}"},
                        "gqlinput", "input fields of periodAccountStats' filter (no data)"),
    "okx_wb_priapi_retry": ("GET", cdx("www.okx.com/priapi/v5/ecotrade/public/", "prefix",
                                       "&limit=2000&collapse=timestamp:8"), None, "cdx", "retry after HTTP 503"),
    "binance_wb_friendly_retry": ("GET", cdx("www.binance.com/bapi/futures/v1/friendly/future/copy-trade/", "prefix",
                                             "&limit=2000&collapse=timestamp:8"), None, "cdx", "retry after HTTP 503"),
    "bitget_wb_page_retry": ("GET", cdx("www.bitget.com/copy-trading", "prefix", "&limit=2000&collapse=timestamp:8"),
                             None, "cdx", "retry after HTTP 503"),
    "arb_rpc_logs_2024": ("POST", "https://arb1.arbitrum.io/rpc",
                          {"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs",
                           "params": [{"address": "0xC8ee91A54287DB53897056e12D9819156D3822Fb",
                                       "fromBlock": hex(200000000), "toBlock": hex(200000200)}]},
                          "rpclogs", "second source: raw GMX v2 EventEmitter logs from the free Arbitrum RPC (count only)"),
    "gmx_terms_src": ("GET", "https://raw.githubusercontent.com/gmx-io/gmx-interface/release/landing/src/pages/"
                             "TermsAndConditions/TermsAndConditions.tsx", None, "page",
                      "static: GMX interface terms, restricted persons and countries"),
    "gmx_accounts_2025q3": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                            {"query": "{periodAccountStats(limit:99999, where:{from:1751500800, to:1759190400}){id}}"},
                            "gqlids", "distinct accounts with a period record 2025-07-03..2025-09-30 (89 days) (ids counted, no value read)"),
    "etoro_wb_list": ("GET", cdx("www.etoro.com/sapi/rankings/rankings", "prefix", "&limit=500&collapse=timestamp:6"),
                      None, "cdx", "eToro ranking-list API captures (the frame, not per-user pages)"),
    "gmx_docs_fees": ("GET", "https://docs.gmx.io/docs/trading/v2", None, "fees",
                      "static docs: position fee, price impact, borrowing and funding (T3 cost bar)"),
    "drift_wb_s3": ("GET", cdx("drift-historical-data-v2.s3.eu-west-1.amazonaws.com/program/", "prefix",
                               "&limit=2000&collapse=timestamp:8"), None, "cdx", "any Wayback copy of the old S3 files"),
    "gmx_squid_types": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                        {"query": "{a:__type(name:\"TradeAction\"){fields{name}} b:__type(name:\"PositionChange\"){fields{name}}"
                                  " c:__type(name:\"AccountStat\"){fields{name}} d:__type(name:\"Query\"){fields{name args{name}}}}"},
                        "gqltypes", "introspection: fields of trade actions, position changes, account stats (no data)"),
    "gmx_first_trade": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                        {"query": "{tradeActions(limit:1, orderBy:timestamp_ASC){timestamp}}"}, "gqltimes",
                        "history depth: timestamp of the first indexed trade action"),
    "gmx_count_pre_cut": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                          {"query": "{positionChangesConnection(orderBy:id_ASC, where:{timestamp_lt:1790812800}){totalCount}}"},
                          "gqlcount", "number of position changes before the cut (count only, bounded at request time)"),
    # --- dYdX v4 indexer: are trades per market anonymous; are fills bounded per address
    "dydx_docs_indexer": ("GET", "https://docs.dydx.xyz/indexer-client/http", None, "page",
                          "static docs: indexer HTTP endpoints and their time bounds"),
    "dydx_trades_btc_2024": ("GET", "https://indexer.dydx.trade/v4/trades/perpetualMarket/BTC-USD?limit=5"
                             "&createdBeforeOrAt=2024-03-01T00:00:00Z", None, "json",
                             "market trades bounded before 2024-03-01: do they carry an address"),
    "dydx_trades_btc_h10m": ("GET", "https://indexer.dydx.trade/v4/trades/perpetualMarket/BTC-USD?limit=5"
                             "&createdBeforeOrAtHeight=10000000", None, "json",
                             "market trades bounded at block 10,000,000 (early 2024): do they carry an address"),
    # --- GMX v2: on-chain positions through the public Subsquid GraphQL (schema only)
    "gmx_docs_api": ("GET", "https://docs.gmx.io/docs/api/graphql", None, "page", "static docs: GraphQL indexer"),
    "gmx_squid_schema": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                         {"query": "{__schema{queryType{fields{name args{name}}}}}"}, "gqlschema",
                         "introspection: which per-account and per-period queries exist (no data)"),
    # --- Copy-trading pages: are there pre-cut point-in-time captures
    "okx_wb_api_leads": ("GET", cdx("www.okx.com/api/v5/copytrading/public-lead-traders", "prefix",
                                    "&limit=2000&collapse=timestamp:8"), None, "cdx", "OKX lead list API captures"),
    "okx_wb_priapi": ("GET", cdx("www.okx.com/priapi/v5/ecotrade/public/", "prefix", "&limit=2000&collapse=timestamp:8"),
                      None, "cdx", "OKX web lead-list API captures"),
    "okx_wb_page": ("GET", cdx("www.okx.com/copy-trading", "prefix", "&limit=2000&collapse=timestamp:8"), None, "cdx",
                    "OKX copy-trading pages"),
    "binance_wb_api": ("GET", cdx("www.binance.com/bapi/futures/v1/public/future/copy-trade/", "prefix",
                                  "&limit=2000&collapse=timestamp:8"), None, "cdx", "Binance copy-trade public API captures"),
    "binance_wb_friendly": ("GET", cdx("www.binance.com/bapi/futures/v1/friendly/future/copy-trade/", "prefix",
                                       "&limit=2000&collapse=timestamp:8"), None, "cdx",
                            "Binance copy-trade friendly API captures"),
    "binance_wb_page": ("GET", cdx("www.binance.com/en/copy-trading", "prefix", "&limit=2000&collapse=timestamp:8"),
                        None, "cdx", "Binance copy-trading pages"),
    "bybit_wb_api": ("GET", cdx("api2.bybit.com/fapi/beehive/public/", "prefix", "&limit=2000&collapse=timestamp:8"),
                     None, "cdx", "Bybit copy-trade public API captures"),
    "bybit_wb_page": ("GET", cdx("www.bybit.com/copyTrade", "prefix", "&limit=2000&collapse=timestamp:8"), None, "cdx",
                      "Bybit copy-trading pages"),
    "bitget_wb_page": ("GET", cdx("www.bitget.com/copy-trading", "prefix", "&limit=2000&collapse=timestamp:8"), None,
                       "cdx", "Bitget copy-trading pages"),
    "bitget_wb_api": ("GET", cdx("www.bitget.com/v1/trigger/trace/", "prefix", "&limit=2000&collapse=timestamp:8"),
                      None, "cdx", "Bitget copy-trade web API captures"),
    "etoro_wb_rankings": ("GET", cdx("www.etoro.com/sapi/rankings/", "prefix", "&limit=2000&collapse=timestamp:8"),
                          None, "cdx", "eToro rankings API captures (lists of public investors)"),
    "etoro_wb_people": ("GET", cdx("www.etoro.com/discover/people", "prefix", "&limit=2000&collapse=timestamp:8"),
                        None, "cdx", "eToro discover-people pages"),
    "gmx_type_where": ("POST", "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql",
                       {"query": "{a:__type(name:\"WhereInputPeriod\"){inputFields{name}} "
                                 "b:__type(name:\"PeriodAccountStatsWhereInput\"){inputFields{name}} "
                                 "c:__type(name:\"PeriodAccountStatObject\"){fields{name}}}"},
                       "gqlinput", "input fields of the period filter and the period account record (no data)"),
    "etoro_wb_gain": ("GET", cdx("www.etoro.com/sapi/userstats/gain/", "prefix", "&limit=2000&collapse=timestamp:8"),
                      None, "cdx", "eToro per-user monthly gain API captures"),
}

KEYWORDS = ["Prohibited", "prohibited", "sanction", "United States", "jurisdiction", "requester", "Requester", "10000", "10,000", "most recent", "startTime", "endTime", "tradeRecords",
            "fundingPaymentRecords", "settlePnlRecords", "liquidationRecords", "depositRecords", "createdBeforeOrAt",
            "createdOnOrAfter", "historical-pnl", "leaderboard", "fills", "France", "Restricted", "restricted",
            "s3://", "node_fills", "node_trades", "user/", "market/"]


def _host_wait(host, last):
    gap = time.time() - last.get(host, 0.0)
    if gap < MIN_GAP_S:
        time.sleep(MIN_GAP_S - gap)
    last[host] = time.time()


def _snippets(text, words, width=90, cap=3):
    out = {}
    for w in words:
        hits = [m.start() for m in re.finditer(re.escape(w), text)][:cap]
        if hits:
            out[w] = [re.sub(r"\s+", " ", text[max(0, h - width): h + width]) for h in hits]
    return out


def summarize(kind, resp, body):
    s = {}
    if kind == "head":
        s["content_length"] = resp.headers.get("Content-Length")
        s["last_modified"] = resp.headers.get("Last-Modified")
        return s
    if kind == "cdx":
        try:
            rows = json.loads(body.decode("utf-8") or "[]")
        except ValueError:
            return {"parse": "not json", "head": body[:200].decode("utf-8", "replace")}
        rows = rows[1:] if rows and rows[0] and rows[0][0] == "timestamp" else rows
        ok = [r for r in rows if r[1] == "200"]
        s["captures"] = len(rows)
        s["captures_200"] = len(ok)
        s["first"] = rows[0][0] if rows else None
        s["last"] = rows[-1][0] if rows else None
        s["months_200"] = sorted({r[0][:6] for r in ok})
        s["mimetypes"] = sorted({r[2] for r in rows})
        s["sizes_200_bytes"] = sorted(int(r[3]) for r in ok if r[3].isdigit())[-5:]
        s["sample_originals"] = sorted({r[4][:140] for r in ok})[:8]
        assert all(r[0] <= WB_TO for r in rows), "capture after the cut"
        return s
    if kind == "s3list_raw":
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            return {"parse": "not xml", "head": body[:300].decode("utf-8", "replace")}
        tag = lambda e: e.tag.split("}")[-1]
        prefixes = [p.text for c in root if tag(c) == "CommonPrefixes" for p in c if tag(p) == "Prefix"]
        keys = [k.text for c in root if tag(c) == "Contents" for k in c if tag(k) == "Key"]
        s["n_prefixes"] = len(prefixes)
        s["prefixes"] = prefixes[:60]
        s["n_keys"] = len(keys)
        s["keys"] = keys[:20]
        s["is_truncated"] = next((c.text for c in root if tag(c) == "IsTruncated"), None)
        return s
    if kind == "s3list":
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            return {"parse": "not xml", "head": body[:300].decode("utf-8", "replace")}
        ns = {"s": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}
        q = (lambda t: "s:" + t) if ns else (lambda t: t)
        prefixes = [e.text for e in root.findall(q("CommonPrefixes") + "/" + q("Prefix"), ns)]
        keys = [e.text for e in root.findall(q("Contents") + "/" + q("Key"), ns)]
        trunc = root.find(q("IsTruncated"), ns)
        s["n_prefixes"] = len(prefixes)
        s["n_keys"] = len(keys)
        s["is_truncated"] = trunc.text if trunc is not None else None
        s["prefix_tails"] = sorted({p.rstrip("/").split("/")[-1] for p in prefixes})[:400] if "market" in (
            prefixes[0] if prefixes else "") else [p.rstrip("/").split("/")[-1][:6] + "..." for p in prefixes[:3]]
        if root.tag.endswith("Error") or root.find(q("Code"), ns) is not None:
            s["error"] = body[:300].decode("utf-8", "replace")
        return s
    if kind == "csv":
        raw = body
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        text = raw.decode("utf-8", "replace")
        rd = csv.DictReader(io.StringIO(text))
        cols = rd.fieldnames or []
        n, takers, makers, ts_min, ts_max = 0, set(), set(), None, None
        tcol = next((c for c in ("ts", "timestamp", "blockTimestamp") if c in cols), None)
        for row in rd:
            n += 1
            for c, bag in (("taker", takers), ("maker", makers), ("user", takers)):
                if c in row and row[c]:
                    bag.add(row[c])
            if tcol and row.get(tcol, "").replace(".", "").isdigit():
                v = float(row[tcol])
                ts_min = v if ts_min is None else min(ts_min, v)
                ts_max = v if ts_max is None else max(ts_max, v)
        s.update({"columns": cols, "rows": n, "distinct_taker_or_user": len(takers), "distinct_maker": len(makers),
                  "distinct_accounts": len(takers | makers), "time_column": tcol,
                  "ts_min_utc": datetime.fromtimestamp(ts_min, timezone.utc).isoformat() if ts_min else None,
                  "ts_max_utc": datetime.fromtimestamp(ts_max, timezone.utc).isoformat() if ts_max else None})
        if ts_max is not None:
            assert ts_max * 1000 < CUT_MS, "row after the cut"
        return s
    if kind == "json":
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json", "head": body[:200].decode("utf-8", "replace")}
        s["top_keys"] = sorted(obj.keys()) if isinstance(obj, dict) else "list"
        for k, v in (obj.items() if isinstance(obj, dict) else []):
            if isinstance(v, list):
                s["list_" + k + "_len"] = len(v)
                if v and isinstance(v[0], dict):
                    s["list_" + k + "_fields"] = sorted(v[0].keys())
                    times = [x.get("createdAt") for x in v if isinstance(x, dict) and x.get("createdAt")]
                    if times:
                        s["list_" + k + "_createdAt_max"] = max(times)
                        assert max(times) < "2026-10-01", "row after the cut"
        return s
    if kind == "gqlschema":
        try:
            obj = json.loads(body.decode("utf-8"))
            fields = obj["data"]["__schema"]["queryType"]["fields"]
        except (ValueError, KeyError, TypeError):
            return {"parse": "no schema", "head": body[:300].decode("utf-8", "replace")}
        names = [f["name"] for f in fields]
        s["n_query_fields"] = len(names)
        pick = [f for f in fields if re.search(r"(?i)account|position|trade|period|leader|pnl", f["name"])]
        s["account_like_fields"] = {f["name"]: [a["name"] for a in f["args"]] for f in pick}
        return s
    if kind == "openapi":
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json", "head": body[:200].decode("utf-8", "replace")}
        paths = obj.get("paths", {})
        s["servers"] = obj.get("servers")
        s["n_paths"] = len(paths)
        s["paths"] = {p: sorted({prm.get("name") for op in v.values() if isinstance(op, dict)
                                 for prm in op.get("parameters", []) if isinstance(prm, dict)})
                      for p, v in paths.items()}
        return s
    if kind == "md":
        text = body.decode("utf-8", "replace")
        s["chars"] = len(text)
        s["snippets"] = _snippets(text, ["Drift", "archive", "2022", "history", "historical", "S3", "s3", "bucket",
                                         "program", "account", "authority", "rate", "limit", "per second",
                                         "fee", "taker", "maker", "funding"], width=160, cap=4)
        return s
    if kind in ("gqltypes", "gqltimes", "gqlcount"):
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json", "head": body[:300].decode("utf-8", "replace")}
        if obj.get("errors"):
            return {"errors": str(obj["errors"])[:600]}
        data = obj.get("data") or {}
        if kind == "gqltypes":
            for k, v in data.items():
                if k == "d":
                    s["period_queries"] = {f["name"]: [a["name"] for a in f["args"]] for f in (v or {}).get("fields", [])
                                           if re.search(r"(?i)period|leader|rank|snapshot", f["name"])}
                else:
                    s[k + "_fields"] = [f["name"] for f in (v or {}).get("fields", [])]
        elif kind == "gqltimes":
            ts = [int(x["timestamp"]) for x in data.get("tradeActions", [])]
            s["first_timestamp_utc"] = datetime.fromtimestamp(min(ts), timezone.utc).isoformat() if ts else None
        else:
            s["totalCount"] = (data.get("positionChangesConnection") or {}).get("totalCount")
        return s
    if kind == "gqlcount2":
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json"}
        if obj.get("errors"):
            return {"errors": str(obj["errors"])[:600]}
        s["totalCount"] = ((obj.get("data") or {}).get("accountStatsConnection") or {}).get("totalCount")
        return s
    if kind == "gqlids":
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json"}
        if obj.get("errors"):
            return {"errors": str(obj["errors"])[:600]}
        rows = (obj.get("data") or {}).get("periodAccountStats") or []
        s["n_rows"] = len(rows)
        s["n_distinct_ids"] = len({r.get("id") for r in rows})
        return s
    if kind == "rpclogs":
        try:
            obj = json.loads(body.decode("utf-8"))
        except ValueError:
            return {"parse": "not json"}
        res = obj.get("result")
        if not isinstance(res, list):
            return {"error": str(obj.get("error"))[:300]}
        s["n_logs"] = len(res)
        s["n_topic0"] = len({r["topics"][0] for r in res if r.get("topics")})
        return s
    if kind == "hlboard":
        stamp = re.search(r"/web/(\d{14})id_/", resp.url or "")
        assert stamp and stamp.group(1) <= WB_TO, "capture after the cut"
        obj = json.loads(body.decode("utf-8"))
        rows = obj.get("leaderboardRows", []) if isinstance(obj, dict) else []
        s["top_keys"] = sorted(obj.keys()) if isinstance(obj, dict) else "list"
        s["rows"] = len(rows)
        s["row_fields"] = sorted(rows[0].keys()) if rows else []
        wins = rows[0].get("windowPerformances", []) if rows else []
        s["windows"] = [w[0] for w in wins if isinstance(w, list) and w]
        s["window_fields"] = sorted(wins[0][1].keys()) if wins and isinstance(wins[0][1], dict) else []
        # activity count only: accounts with any volume in the capture's month window (no PnL read)
        def month_vlm(r):
            for w in r.get("windowPerformances", []):
                if w and w[0] == "month":
                    try:
                        return float(w[1].get("vlm", 0) or 0)
                    except (TypeError, ValueError):
                        return 0.0
            return 0.0
        s["rows_with_month_volume"] = sum(1 for r in rows if month_vlm(r) > 0)
        return s
    if kind == "gqlinput":
        try:
            data = json.loads(body.decode("utf-8")).get("data") or {}
        except ValueError:
            return {"parse": "not json"}
        for k, v in data.items():
            v = v or {}
            s[k] = [f["name"] for f in (v.get("inputFields") or v.get("fields") or [])]
        return s
    if kind == "gqlargs":
        try:
            fields = json.loads(body.decode("utf-8"))["data"]["a"]["fields"]
        except (ValueError, KeyError, TypeError):
            return {"parse": "no schema"}
        s["args"] = {f["name"]: {a["name"]: (a["type"].get("name") or (a["type"].get("ofType") or {}).get("name"))
                                 for a in f["args"]}
                     for f in fields if f["name"] in ("periodAccountStats", "accountPnlHistoryStats",
                                                      "accountPnlSummaryStats", "periodAccountVolume")}
        return s
    if kind == "fees":
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body.decode("utf-8", "replace")))
        t = re.search(r"<title[^>]*>(.*?)</title>", body.decode("utf-8", "replace"), re.S | re.I)
        s["title"] = t.group(1).strip()[:160] if t else None
        s["percent_snippets"] = [plain[max(0, m.start() - 140): m.end() + 60] for m in
                                 re.finditer(r"\d+(\.\d+)?\s?%", plain)][:14]
        return s
    if kind == "embedded":
        text = body.decode("utf-8", "replace")
        s["chars"] = len(text)
        s["n_script_json_blobs"] = len(re.findall(r"<script[^>]*type=\"application/json\"", text))
        s["field_hits"] = {w: len(re.findall(w, text)) for w in
                           ("uniqueCode", "nickName", "pnlRatio", "winRatio", "copyTraderNum", "aum", "leadDays",
                            "portfolioId", "roi", "followerCount")}
        return s
    if kind == "page":
        text = body.decode("utf-8", "replace")
        t = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
        s["title"] = re.sub(r"\s+", " ", t.group(1)).strip()[:160] if t else None
        plain = re.sub(r"<[^>]+>", " ", text)
        s["snippets"] = _snippets(plain, KEYWORDS)
        return s
    return s


def run(keys):
    CACHE.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    last = {}
    for key in keys:
        method, url, body, kind, note = PROBES[key]
        host = urlparse(url).netloc
        _host_wait(host, last)
        t0 = datetime.now(timezone.utc)
        rec = {"key": key, "method": method, "url": url, "body": body, "utc": t0.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "note": note}
        try:
            if method == "HEAD":
                r = requests.head(url, headers={"User-Agent": UA}, timeout=60, allow_redirects=True)
            elif method == "POST":
                r = requests.post(url, json=body, headers={"User-Agent": UA}, timeout=90)
            else:
                r = requests.get(url, headers={"User-Agent": UA}, timeout=120)
            content = r.content or b""
            rec.update({"status": r.status_code, "bytes": len(content),
                        "sha256": hashlib.sha256(content).hexdigest(), "final_url": r.url})
            if r.status_code == 429:
                time.sleep(10)
            (CACHE / (key + ".bin")).write_bytes(content)
            rec["summary"] = summarize(kind, r, content) if (r.ok or kind == "s3list") else {
                "head": content[:300].decode("utf-8", "replace")}
        except (requests.RequestException, AssertionError) as exc:
            rec.update({"status": None, "error": repr(exc)[:300]})
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
        print(json.dumps({k: rec.get(k) for k in ("key", "status", "bytes", "summary", "error")})[:3000])


def main(argv):
    if len(argv) >= 2 and argv[1] == "list":
        for k, v in PROBES.items():
            print(k, v[0], v[1][:110])
        return 0
    if len(argv) >= 3 and argv[1] == "run":
        unknown = [k for k in argv[2:] if k not in PROBES]
        if unknown:
            print("unknown probes:", unknown)
            return 2
        run(argv[2:])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
