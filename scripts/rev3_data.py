"""REVERSE-3 step 1 (REV3-DATA, 2026-12-24): bounded fetches and point-in-time panels for R932/R933.

Writes data/rev3_gmx_20261224 (new folder; data/rev_gmx_20261223 is read only, with pyarrow filters, never rewritten).
Source: GMX v2 Arbitrum, the same keyless indexers as REV-DATA (scripts/rev_gmx_fetch.py): Subsquid GraphQL for the
periodAccountStats frame, Envio GraphQL for TradeAction (OrderExecuted) and PositionChange rows.

Data cut: no row at or after 2026-10-01T00:00:00Z. Every request is bounded at request time (frame windows end at or
before CUT_S; fill and position requests carry timestamp _lt <= CUT_S). Pool files are read with filters before the
cut (Binance 1m zips: only months <= 2026-09 are opened; funding: hour and settle_ms < cut; macro calendar: rows
before the cut kept while reading). At most 2 requests a second per host; every response sha256-hashed in
manifest.jsonl. No outcome statistic is printed by any command: counts only.

Windows and the climber definition are fixed in campaign/handoffs/REV3-DATA.md and in lab/rev3data.py.

  python scripts/rev3_data.py frames        # weekly pre frames 2023-08-01 .. 2024-10-01 (61 x 7 days)
  python scripts/rev3_data.py panel         # account x week panel over pre, formation, evaluation (165 weeks)
  python scripts/rev3_data.py cohorts       # point-in-time climb events, matched non-climbers, fetch plan
  python scripts/rev3_data.py fills [N]     # TradeAction + PositionChange for the fetch plan (resumable)
  python scripts/rev3_data.py buildfills    # fills/ and positions/ parquet from raw pages
  python scripts/rev3_data.py market        # hourly market-state features, BTC and ETH
  python scripts/rev3_data.py experts       # weekly rule-library expert returns at 1x/2x/3x costs
  python scripts/rev3_data.py provenance    # docs/provenance/rev3_gmx_20261224.json
"""
import gzip
import hashlib
import io
import json
import sys
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import rev3data as r3  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402
from lab.revgmx import token_usd, usd  # noqa: E402

OUT = ROOT / "data" / "rev3_gmx_20261224"
RAW = OUT / "raw"
MANIFEST = OUT / "manifest.jsonl"
HELD = ROOT / "data" / "rev_gmx_20261223"
POOL = ROOT / "data"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CUT_S = r3.CUT_S
CUT_MS = CUT_S * 1000
MIN_GAP_S = 0.55
SQUID = "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql"
ENVIO = "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql"
SEED = 20261224

_last = {}
_lock = threading.Lock()
_mlock = threading.Lock()


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttle(url):
    host = urlparse(url).netloc
    with _lock:
        slot = max(time.time(), _last.get(host, 0.0) + MIN_GAP_S)
        _last[host] = slot
    wait = slot - time.time()
    if wait > 0:
        time.sleep(wait)


def _gql_error(data):
    if data[:1] != b"{":
        return False
    try:
        d = json.loads(data)
    except ValueError:
        return False
    return isinstance(d, dict) and bool(d.get("errors")) and not d.get("data")


def fetch(key, url, body, timeout=120, tries=4):
    """One logged POST. Reads raw/<key>.gz instead of the network when it exists."""
    path = RAW / (key + ".gz")
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    RAW.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        _throttle(url)
        t0 = utc_now()
        try:
            r = requests.post(url, json=body, timeout=timeout, headers={"User-Agent": UA})
        except requests.RequestException as exc:
            print(f"  {key}: {type(exc).__name__}, retry {attempt + 1}", flush=True)
            time.sleep(5 * (attempt + 1))
            continue
        data = r.content
        rec = {"key": key, "method": "POST", "url": url, "body": body, "utc": t0, "status": r.status_code,
               "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": "raw/" + key + ".gz"}
        ok = r.status_code == 200 and not _gql_error(data)
        if ok:
            path.write_bytes(gzip.compress(data, mtime=0))
        else:
            rec["file"] = None
            rec["error_head"] = data[:300].decode("utf-8", "replace")
        with _mlock, open(MANIFEST, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        if ok:
            return json.loads(data)
        if r.status_code in (429, 502, 503, 504):
            print(f"  {key}: HTTP {r.status_code}, back off", flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        raise RuntimeError(f"{key}: HTTP {r.status_code} {rec['error_head'][:200]}")
    raise RuntimeError(f"{key}: gave up after {tries} tries")


def _ymd(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%d")


# ---------------------------------------------------------------- weekly pre frames (bounded at request time)
PERIOD_FIELDS = ("id realizedFees realizedSwapFees positiveFundingFeesUsd realizedPriceImpact realizedSwapImpact "
                 "realizedPnl startUnrealizedFees startUnrealizedPriceImpact startUnrealizedPnl netCapital maxCapital "
                 "sumMaxSize volume cumsumSize cumsumCollateral closedCount wins losses")


def cmd_frames():
    ws = r3.pre_windows()
    for i, (f, t) in enumerate(ws):
        assert t <= r3.PRE[1] < CUT_S
        q = f'{{periodAccountStats(limit:99999, where:{{from:{f}, to:{t}}}){{{PERIOD_FIELDS}}}}}'
        d = fetch(f"frame_preweekly_{_ymd(f)}_{_ymd(t)}", SQUID, {"query": q})
        print(f"  pre week {i + 1}/{len(ws)} {_ymd(f)}..{_ymd(t)} rows {len(d['data']['periodAccountStats'])}",
              flush=True)
    rows = []
    for f, t in ws:
        for r in json.loads(gzip.decompress((RAW / f"frame_preweekly_{_ymd(f)}_{_ymd(t)}.gz").read_bytes())
                            )["data"]["periodAccountStats"]:
            out = {"account": r["id"], "segment": "pre", "from": f, "to": t}
            for k in PERIOD_FIELDS.split()[1:]:
                out[k] = int(r[k]) if k in ("closedCount", "wins", "losses") else usd(r[k])
            rows.append(out)
    (OUT / "frame").mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / "frame" / "weekly_pre.parquet", index=False)
    print(json.dumps({"pre_weekly_windows": len(ws), "rows": len(df), "accounts": int(df.account.nunique())}))


FRAME_COLS = ["account", "from", "to"] + PERIOD_FIELDS.split()[1:]


def cmd_panel():
    """Account x week panel on the 165-week grid (pre weekly frames + held formation and evaluation frames)."""
    grid = r3.week_grid()
    parts = [pq.read_table(OUT / "frame" / "weekly_pre.parquet", columns=FRAME_COLS,
                           filters=[("from", ">=", r3.PRE[0]), ("to", "<=", r3.PRE[1])]).to_pandas(),
             pq.read_table(HELD / "frame" / "weekly_formation.parquet", columns=FRAME_COLS,
                           filters=[("from", ">=", r3.FORMATION[0]), ("to", "<=", r3.FORMATION[1])]).to_pandas(),
             pq.read_table(HELD / "frame" / "weekly_evaluation.parquet", columns=FRAME_COLS,
                           filters=[("from", ">=", r3.EVALUATION[0]), ("to", "<=", r3.EVAL_SCORED_END)]).to_pandas()]
    end = pq.read_table(HELD / "frame" / "weekly_evaluation.parquet",
                        columns=["account", "from", "to", "startUnrealizedPnl", "startUnrealizedFees"],
                        filters=[("from", "=", r3.EVAL_SCORED_END), ("to", "<=", CUT_S)]).to_pandas()
    frame = pd.concat(parts, ignore_index=True)
    assert frame["to"].max() <= r3.EVAL_SCORED_END < CUT_S and frame["from"].min() >= r3.PRE[0]
    u_after = dict(zip(end.account, end.startUnrealizedPnl - end.startUnrealizedFees))
    p = r3.weekly_panel(frame, grid, u_after)
    (OUT / "panel").mkdir(parents=True, exist_ok=True)
    grid.to_parquet(OUT / "panel" / "weeks.parquet", index=False)
    p.to_parquet(OUT / "panel" / "weekly_accounts.parquet", index=False)
    print(json.dumps({"rows": len(p), "accounts": int(p.account.nunique()), "weeks": len(grid),
                      "rows_by_segment": p.groupby("segment").size().to_dict(),
                      "accounts_by_segment": p.groupby("segment").account.nunique().to_dict(),
                      "active_accounts_by_segment": p[p.active].groupby("segment").account.nunique().to_dict()}))


def _matrices():
    grid = r3.week_grid()
    p = pq.read_table(OUT / "panel" / "weekly_accounts.parquet",
                      columns=["account", "week", "mtm_pnl", "volume", "max_capital", "active"]).to_pandas()
    tot = p.groupby("account").volume.sum()
    accounts = np.sort(tot[tot >= r3.UNIVERSE_MIN_VOLUME].index.values)
    q = p[p.account.isin(set(accounts))]
    n = len(grid)
    m = {"mtm": r3.dense(q, accounts, "mtm_pnl", n), "vol": r3.dense(q, accounts, "volume", n),
         "cap": r3.dense(q, accounts, "max_capital", n), "act": r3.dense(q.assign(a=q.active.astype(float)),
                                                                          accounts, "a", n) > 0}
    return grid, accounts, m


def cmd_cohorts():
    """Point-in-time climb events and matched non-climbers (selection only: no outcome is computed or printed)."""
    grid, accounts, m = _matrices()
    n = len(grid)
    pnl13 = r3.trailing_sum(m["mtm"], r3.TRAIL)
    vol13 = r3.trailing_sum(m["vol"], r3.TRAIL)
    top, usize = r3.top_sets(pnl13, vol13, accounts, range(r3.TRAIL - 1, n))
    ev = r3.climb_events(top)
    seg = grid.set_index("week").segment
    E = pd.DataFrame(ev, columns=["ai", "entry_week"])
    E["account"] = accounts[E.ai.values]
    E["segment"] = E.entry_week.map(seg)
    E["entry_week_from"] = E.entry_week.map(grid.set_index("week")["from"])
    E["climb_start_week"] = E.entry_week - r3.TRAIL + 1
    E["universe_size"] = usize[E.entry_week.values]
    E["top_size"] = top[:, E.entry_week.values].sum(axis=0) if len(E) else []
    E.insert(0, "event_id", np.arange(len(E)))
    C = pd.DataFrame(r3.matched_controls(ev, top, vol13, m["mtm"], m["vol"], m["cap"], m["act"]),
                     columns=["ai", "entry_week", "kind", "ci", "rank", "distance", "pool_size"])
    C = C.merge(E[["event_id", "ai", "entry_week"]], on=["ai", "entry_week"], how="left")
    E = E.merge(C[C["rank"] <= 1][["event_id", "kind"]], on="event_id", how="left")
    C = C[C.ci >= 0].copy()
    C["control_account"] = accounts[C.ci.values]
    C["account"] = accounts[C.ai.values]
    (OUT / "cohorts").mkdir(parents=True, exist_ok=True)
    E.drop(columns="ai").to_parquet(OUT / "cohorts" / "climb_events.parquet", index=False)
    C[["event_id", "account", "entry_week", "kind", "control_account", "rank", "distance", "pool_size"]].to_parquet(
        OUT / "cohorts" / "matched_controls.parquet", index=False)
    ti, tw = np.where(top)
    pd.DataFrame({"account": accounts[ti], "week": tw}).to_parquet(OUT / "cohorts" / "top1pct_membership.parquet",
                                                                    index=False)
    pd.DataFrame({"week": np.arange(n), "universe_size": usize,
                  "top_size": top.sum(axis=0)}).to_parquet(OUT / "cohorts" / "universe.parquet", index=False)
    print(json.dumps({"ranked_accounts": len(accounts), "events": len(E),
                      "events_by_segment": E.groupby("segment").size().to_dict(),
                      "event_accounts_by_segment": E.groupby("segment").account.nunique().to_dict(),
                      "kind_by_segment": E.groupby(["segment", "kind"]).size().unstack(fill_value=0).to_dict(),
                      "events_without_control": int(E.event_id.isin(set(C.event_id)).__invert__().sum()),
                      "control_rows": len(C), "distinct_controls": int(C.control_account.nunique())}))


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
CTRL_RANKS = 1          # nearest control per event in the fill fetch (all 5 stay in the cohort table)
SEG_ORDER = {"pre": 0, "formation": 1, "evaluation": 2}


def cmd_plan():
    """Fill-fetch plan: climbers + their nearest matched control; span = event windows [e-25, e+13] (grid-clipped)."""
    grid = r3.week_grid()
    E = pd.read_parquet(OUT / "cohorts" / "climb_events.parquet")
    C = pd.read_parquet(OUT / "cohorts" / "matched_controls.parquet")
    C = C[C["rank"] <= CTRL_RANKS]
    roles = pd.concat([E[["account", "entry_week", "segment"]].assign(role="climber"),
                       C.merge(E[["event_id", "segment"]], on="event_id")[["control_account", "entry_week", "segment"]]
                       .rename(columns={"control_account": "account"}).assign(role="control")])
    lo = (roles.entry_week - r3.TRAIL - r3.PRE_CLIMB + 1).clip(lower=0)
    hi = (roles.entry_week + r3.POST).clip(upper=len(grid) - 1)
    roles["t0"] = grid["from"].values[lo.values]
    roles["t1"] = grid["to"].values[hi.values]
    roles["pri"] = roles.segment.map(SEG_ORDER)
    plan = roles.groupby("account").agg(t0=("t0", "min"), t1=("t1", "max"), pri=("pri", "min"),
                                        roles=("role", lambda s: ",".join(sorted(set(s))))).reset_index()
    held = set(pd.read_csv(HELD / "sample.csv").account)
    plan["held"] = plan.account.isin(held)
    assert plan.t1.max() <= r3.EVAL_SCORED_END <= CUT_S
    # size estimate from the frame (closed positions in the span), no outcome
    p = pq.read_table(OUT / "panel" / "weekly_accounts.parquet", columns=["account", "week", "closed"]).to_pandas()
    p = p[p.account.isin(set(plan.account))].merge(grid[["week", "from"]], on="week")
    p = p.merge(plan[["account", "t0", "t1"]], on="account")
    est = p[(p["from"] >= p.t0) & (p["from"] < p.t1)].groupby("account").closed.sum()
    plan["closed_in_span"] = plan.account.map(est).fillna(0).astype(int)
    plan = plan.sort_values(["pri", "t0", "account"]).reset_index(drop=True)
    plan.to_csv(OUT / "fetch_plan.csv", index=False)
    todo = plan[~plan.held]
    print(json.dumps({"plan_accounts": len(plan), "held_960_overlap": int(plan.held.sum()), "to_fetch": len(todo),
                      "to_fetch_by_priority": todo.groupby("pri").size().to_dict(),
                      "closed_in_span_to_fetch": int(todo.closed_in_span.sum()),
                      "closed_in_span_p50_p90_max": [int(todo.closed_in_span.quantile(q)) for q in (.5, .9, 1.0)]}))


def _pages(entity, fields, prefix, accounts, t0, t1, extra=""):
    acc = json.dumps(accounts)
    assert t1 <= CUT_S
    last, page, n = "", 0, 0
    while True:
        cur = f', id:{{_gt:"{last}"}}' if last else ""
        q = (f'{{{entity}(limit:1000, order_by:{{id:asc}}, where:{{chainId:{{_eq:42161}}, account:{{_in:{acc}}}, '
             f'timestamp:{{_gte:{t0}, _lt:{t1}}}{extra}{cur}}}){{{fields}}}}}')
        rows = fetch(f"{prefix}_p{page:04d}", ENVIO, {"query": q})["data"][entity]
        n += len(rows)
        if len(rows) < 1000:
            return n
        last, page = rows[-1]["id"], page + 1


def _batches():
    plan = pd.read_csv(OUT / "fetch_plan.csv")
    todo = plan[~plan.held].reset_index(drop=True)
    out = []
    for b in range(0, len(todo), BATCH):
        part = todo.iloc[b:b + BATCH]
        out.append((b // BATCH, list(part.account), int(part.t0.min()), int(part.t1.max())))
    return out


def _fills_kind(kind, start, stop):
    for b, accs, t0, t1 in _batches()[start:stop]:
        t = time.time()
        if kind == "ta":
            n = _pages("TradeAction", TA_FIELDS, f"fills_b{b:03d}", accs, t0, t1, ', eventName:{_eq:"OrderExecuted"}')
        else:
            n = _pages("PositionChange", PC_FIELDS, f"poschg_b{b:03d}", accs, t0, t1)
        print(f"  {kind} batch {b} accounts {len(accs)} rows {n} {time.time() - t:.0f}s", flush=True)


def cmd_fills(start="0", stop="9999"):
    """TradeAction and PositionChange pages of the plan's unheld accounts, as two threads sharing the throttle."""
    ts = [threading.Thread(target=_fills_kind, args=(k, int(start), int(stop))) for k in ("ta", "pc")]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print("batches", len(_batches()))


def _seg_of(ts):
    s = np.full(len(ts), "", dtype=object)
    for name, (a, b) in (("pre", r3.PRE), ("formation", r3.FORMATION), ("evaluation", r3.EVALUATION)):
        s[(ts >= a) & (ts < b)] = name
    return s


def cmd_buildfills():
    """fills/ and positions/ parquet (one file per segment) from the raw pages; asserts every row < cut."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from rev_gmx_fetch import _fill_row, _pos_row      # REV-DATA's column conversions (pure functions)
    for prefix, entity, conv, sub in (("fills", "TradeAction", _fill_row, "fills"),
                                      ("poschg", "PositionChange", _pos_row, "positions")):
        rows = []
        for p in sorted(RAW.glob(prefix + "_b*_p*.gz")):
            rows += [conv(r) for r in json.loads(gzip.decompress(p.read_bytes()))["data"][entity]]
        df = pd.DataFrame(rows).drop_duplicates("id").sort_values(["account", "ts", "id"])
        assert int(df.ts.max()) < r3.EVAL_SCORED_END <= CUT_S and int(df.ts.min()) >= r3.PRE[0]
        seg = _seg_of(df.ts.values)
        (OUT / sub).mkdir(exist_ok=True)
        counts = {}
        for name in ("pre", "formation", "evaluation"):
            part = df[seg == name]
            part.to_parquet(OUT / sub / f"{name}.parquet", index=False)
            counts[name] = len(part)
        print(sub, json.dumps({"rows": counts, "accounts": int(df.account.nunique())}))


# ---------------------------------------------------------------- market state (hourly, BTC and ETH)
H0 = 1685577600                         # 2023-06-01T00:00Z: 61 days of warm-up before the grid's first week
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024, 2025, 2026) for m in range(1, 13) if (2023, 6) <= (y, m) <= (2026, 9)]
SYMS = ("BTCUSDT", "ETHUSDT")
NH = (CUT_S - H0) // 3600


def _pool_zip_hashes():
    prov = json.loads((ROOT / "docs" / "provenance" / "binance_1m.json").read_text())
    return {r["path"]: r["sha256"] for r in prov["file_hashes"]}


def _read_1m(path, want_sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != want_sha:
        raise SystemExit(f"REFUSE: {path} differs from docs/provenance/binance_1m.json")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        raw = z.read(z.namelist()[0]).decode()
    first = raw.split("\n", 1)[0]
    df = pd.read_csv(io.StringIO(raw), header=0 if first.startswith("open_time") else None).iloc[:, :11]
    df.columns = ["t", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count",
                  "taker_buy_volume", "taker_buy_quote_volume"]
    t = df.t.astype("int64").values
    t = np.where(t > 10 ** 14, t // 1000, t) // 1000            # microseconds in newer spot files
    return pd.DataFrame({"t": t, "high": df.high.astype(float).values, "low": df.low.astype(float).values,
                         "close": df.close.astype(float).values, "qv": df.quote_volume.astype(float).values,
                         "tbq": df.taker_buy_quote_volume.astype(float).values})


def hourly_bars(kind, bs, hashes):
    """Hourly OHLC-type bars on the grid H0 + i h from the pool's provenance-checked 1m zips (months <= 2026-09)."""
    parts = []
    for m in MONTHS:
        rel = f"{kind}/{bs}/{bs}-1m-{m}.zip"
        p = POOL / "binance_1m" / rel
        if p.exists():
            parts.append(_read_1m(p, hashes[rel]))
    d = pd.concat(parts)
    d = d[(d.t >= H0) & (d.t < CUT_S)]
    d["i"] = (d.t - H0) // 3600
    g = d.sort_values("t").groupby("i")
    last_min = g.t.max()
    out = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last(), "qv": g.qv.sum(),
                        "tbq": g.tbq.sum(), "full": last_min == H0 + (last_min.index.values + 1) * 3600 - 60})
    full = out.reindex(np.arange(NH))
    return full


def macro_hours():
    """Release times before the cut, filtered while reading (rows at or after 2026-10-01 are never kept)."""
    import csv
    keep = []
    with open(POOL / "macro_calendar" / "releases.csv", newline="") as f:
        for row in csv.DictReader(f):
            if not row["release_ts_utc"]:          # rows without a release time are skipped
                continue
            ts = int(datetime.strptime(row["release_ts_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc).timestamp())
            if H0 - 7200 <= ts < CUT_S:
                keep.append((ts, row["event_type"]))
    return keep


def funding_hourly(bs):
    t = pq.read_table(POOL / "allvenue_funding" / "panel_funding_hourly.parquet",
                      columns=["hour", "rate_per_hour", "settle_ms"],
                      filters=[("venue", "=", "binance"), ("symbol", "=", bs), ("hour", ">=", H0 * 1000),
                               ("hour", "<", CUT_MS), ("settle_ms", "<", CUT_MS)]).to_pandas()
    rate = np.full(NH, np.nan)
    settle = np.full(NH, np.inf)
    i = ((t.hour.values // 1000 - H0) // 3600).astype(int)
    rate[i] = t.rate_per_hour.values
    settle[i] = t.settle_ms.values / 1000.0
    return rate, settle


def cmd_market():
    """Hourly public market-state features for BTC and ETH; every value is known at its bar's close."""
    hashes = _pool_zip_hashes()
    rel = macro_hours()
    rel_ts = np.array(sorted(t for t, _ in rel))
    opens = H0 + np.arange(NH) * 3600
    closes = opens + 3600
    # a release inside [open, close) of the bar, or within one hour either side
    in_bar = np.searchsorted(rel_ts, closes, side="left") - np.searchsorted(rel_ts, opens, side="left") > 0
    near = np.searchsorted(rel_ts, closes + 3600, side="left") - np.searchsorted(rel_ts, opens - 3600,
                                                                                  side="left") > 0
    frames = []
    for bs in SYMS:
        perp = hourly_bars("um", bs, hashes)
        spot = hourly_bars("spot", bs, hashes)
        c = perp.close
        r1 = c / c.shift(1) - 1.0
        sd30 = r1.rolling(rc.SD_WINDOW, min_periods=rc.SD_WINDOW).std(ddof=1).shift(1)
        lqv = np.log(perp.qv.where(perp.qv > 0))
        rate, settle = funding_hourly(bs)
        carry_in = pd.Series(np.where(settle <= closes, rate, np.nan))
        basis = perp.close / spot.close - 1.0
        f = pd.DataFrame({"symbol": bs, "bar_open": opens, "bar_close": closes, "close": c.values,
                          "high": perp.high.values, "low": perp.low.values, "bar_complete": perp.full.values,
                          "r_1h": r1.values, "r_4h": (c / c.shift(4) - 1.0).values,
                          "r_24h": (c / c.shift(24) - 1.0).values, "r_7d": (c / c.shift(168) - 1.0).values,
                          "r_30d": (c / c.shift(720) - 1.0).values,
                          "rv_24h": r1.rolling(24, min_periods=24).std(ddof=1).values,
                          "rv_7d": r1.rolling(168, min_periods=168).std(ddof=1).values,
                          "sd30_prev": sd30.values, "z_1h": (r1 / sd30).values,
                          "quote_volume": perp.qv.values,
                          "z_log_volume": ((lqv - lqv.rolling(720, min_periods=720).mean().shift(1))
                                           / lqv.rolling(720, min_periods=720).std(ddof=1).shift(1)).values,
                          "taker_buy_share": (perp.tbq / perp.qv.where(perp.qv > 0)).values,
                          "funding_rate_per_hour": rate, "funding_settle_s": settle,
                          "funding_24h_mean_settled": carry_in.rolling(24, min_periods=1).mean().values,
                          "spot_close": spot.close.values, "basis": basis.values,
                          "basis_dev_30d": (basis - basis.rolling(720, min_periods=720).mean().shift(1)).values,
                          "macro_release_in_bar": in_bar, "macro_within_1h": near})
        f["jump_4sd"] = f.z_1h.abs() > 4.0
        f["jump_4sd_unscheduled"] = f.jump_4sd & ~f.macro_within_1h
        frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    assert out.bar_open.max() < CUT_S
    (OUT / "market").mkdir(exist_ok=True)
    out.to_parquet(OUT / "market" / "state_hourly.parquet", index=False)
    pd.DataFrame(rel, columns=["release_ts", "event_type"]).to_csv(OUT / "market" / "macro_releases_used.csv",
                                                                   index=False)
    print(json.dumps({"rows": len(out), "hours": NH, "symbols": list(SYMS), "macro_releases": len(rel),
                      "missing_close": out.groupby("symbol").close.apply(lambda s: int(s.isna().sum())).to_dict(),
                      "incomplete_bars": out.groupby("symbol").bar_complete.apply(
                          lambda s: int((s != True).sum())).to_dict(),  # noqa: E712
                      "missing_spot": out.groupby("symbol").spot_close.apply(lambda s: int(s.isna().sum())).to_dict(),
                      "missing_funding": out.groupby("symbol").funding_rate_per_hour.apply(
                          lambda s: int(s.isna().sum())).to_dict()}))


# ---------------------------------------------------------------- rule-library expert returns (weekly)
EXPERTS = rc.RULES[:-1] + ("BETA_LONG", "BETA_SHORT")       # LISTING_SHORT not built here (handoff, open point 3)


def cmd_experts():
    """Weekly net returns of each rule-library expert on an equal-weight BTC + ETH book (1x notional per leg).

    lab/revtop_clone (R930) signals and clone_leg: decided at the bar close, filled 1 bar later (1-hour delay),
    4.5 bp per side x {1, 2, 3} on turnover (switching inside an expert is charged), Binance funding (a long pays).
    Weeks are the 165-week grid. Returns are fractions of the leg's notional. CASH: 1.13 bp a day."""
    st = pd.read_parquet(OUT / "market" / "state_hourly.parquet")
    grid = r3.week_grid()
    opens = H0 + np.arange(NH) * 3600
    wk = np.searchsorted(grid["from"].values, opens, side="right") - 1
    ok = (opens >= grid["from"].iloc[0]) & (opens < grid["to"].iloc[-1])
    acc = {}
    for bs in SYMS:
        s = st[st.symbol == bs].sort_values("bar_open")
        close, high, low = s.close.values, s.high.values, s.low.values
        sig = rc.price_signals(close, high, low)
        rate, settle = s.funding_rate_per_hour.values, s.funding_settle_s.values
        sig["CARRY"] = rc.carry_signal_fast(rate, settle, s.bar_close.values)
        sig["BASIS"] = rc.basis_signal(close, s.spot_close.values)
        sig["BETA_LONG"] = np.ones(NH)
        sig["BETA_SHORT"] = -np.ones(NH)
        ret = close / np.concatenate([[np.nan], close[:-1]]) - 1.0
        for name in EXPERTS:
            for c in (1, 2, 3):
                net, gross, cost, fund = rc.clone_leg(sig[name], ret, rate, rc.COST_BP * c, delay=1)
                a = acc.setdefault((name, c), {"net": np.zeros(NH), "gross": np.zeros(NH), "cost": np.zeros(NH),
                                               "funding": np.zeros(NH)})
                a["net"] += net / len(SYMS)
                a["gross"] += gross / len(SYMS)
                a["cost"] += cost / len(SYMS)
                a["funding"] += fund / len(SYMS)
    rows = []
    n = len(grid)
    for (name, c), a in acc.items():
        sums = {k: np.bincount(wk[ok], weights=v[ok], minlength=n) for k, v in a.items()}
        for w in range(n):
            rows.append({"week": w, "expert": name, "cost_mult": c, "net": sums["net"][w], "gross": sums["gross"][w],
                         "cost": sums["cost"][w], "funding": sums["funding"][w]})
    for w in range(n):
        for c in (1, 2, 3):
            cash = rc.CASH_BP_DAY * 1e-4 * grid["days"].iloc[w]
            rows.append({"week": w, "expert": "CASH", "cost_mult": c, "net": cash, "gross": cash, "cost": 0.0,
                         "funding": 0.0})
    out = pd.DataFrame(rows).merge(grid[["week", "segment", "from", "to", "days"]], on="week")
    (OUT / "experts").mkdir(exist_ok=True)
    out.to_parquet(OUT / "experts" / "weekly_expert_returns.parquet", index=False)
    print(json.dumps({"rows": len(out), "experts": sorted(out.expert.unique()), "weeks": n,
                      "hours_used": int(ok.sum())}))


def cmd_check():
    """Data checks (agreement rates only): weekly pre frames against the held monthly pre frame over the same span
    (2023-08-01..2024-10-01), and the new Envio fills against the Subsquid frame per account and segment span."""
    cols = ["account", "volume", "realizedPnl", "closedCount"]
    wk = pq.read_table(OUT / "frame" / "weekly_pre.parquet", columns=cols).to_pandas().groupby("account").sum()
    mo = pq.read_table(HELD / "frame" / "monthly_pre.parquet", columns=cols + ["from"],
                       filters=[("from", ">=", r3.PRE[0]), ("to", "<=", r3.PRE[1])]).to_pandas()
    mo = mo.drop(columns="from").groupby("account").sum()
    j = wk.join(mo, how="outer", lsuffix="_w", rsuffix="_m").fillna(0.0)
    out = {"pre_accounts_weekly": len(wk), "pre_accounts_monthly_same_span": len(mo)}
    for c in ("volume", "realizedPnl", "closedCount"):
        d = (j[c + "_w"] - j[c + "_m"]).abs()
        out[f"pre_{c}_within_1pct_or_1usd"] = float(((d <= 0.01 * j[c + "_m"].abs()) | (d <= 1.0)).mean())
    # fills (Envio) vs frame (Subsquid) per account over its own fetch span (week-aligned), all three segments
    plan = pd.read_csv(OUT / "fetch_plan.csv")
    plan = plan[~plan.held].set_index("account")
    grid = r3.week_grid()
    pnl = pq.read_table(OUT / "panel" / "weekly_accounts.parquet",
                        columns=["account", "week", "volume", "q_realized", "cost"]).to_pandas()
    pnl = pnl[pnl.account.isin(set(plan.index))].merge(grid[["week", "from", "to"]], on="week")
    pnl = pnl[(pnl["from"] >= pnl.account.map(plan.t0)) & (pnl["to"] <= pnl.account.map(plan.t1))]
    fv = pnl.groupby("account").volume.sum()
    fl = pd.concat([pq.read_table(OUT / "fills" / f"{s}.parquet", columns=["account", "ts", "size_delta_usd"])
                    .to_pandas() for s in ("pre", "formation", "evaluation")])
    fl = fl[(fl.ts >= fl.account.map(plan.t0)) & (fl.ts < fl.account.map(plan.t1))]   # batch span > account span
    v = fl.groupby("account").size_delta_usd.sum()
    jj = pd.DataFrame({"v": v, "fv": fv}).dropna()
    jj = jj[jj.fv > 0]
    out["fill_accounts_compared"] = len(jj)
    out["fill_volume_within_1pct_of_frame"] = float(((jj.v - jj.fv).abs() <= 0.01 * jj.fv).mean())
    out["fill_volume_ratio_median"] = float((jj.v / jj.fv).median())
    (OUT / "check_rev3.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


def cmd_provenance():
    paths = sorted(p for p in OUT.rglob("*") if p.is_file())
    recs, total, comb = [], 0, hashlib.sha256()
    for p in paths:
        rel = p.relative_to(OUT).as_posix()
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        recs.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha})
        total += p.stat().st_size
        comb.update(f"{rel}\t{sha}\n".encode())
    man = [json.loads(x) for x in MANIFEST.read_text().splitlines()]
    hosts = {}
    for m in man:
        h = urlparse(m["url"]).netloc
        hosts[h] = hosts.get(h, 0) + 1
    prov = {"folder": "data/rev3_gmx_20261224",
            "source": "GMX v2 Arbitrum keyless indexers (as data/rev_gmx_20261223): Subsquid GraphQL " + SQUID +
                      " (periodAccountStats, 61 weekly pre windows 2023-08-01..2024-10-01, plus 4 logged probes) and "
                      "Envio GraphQL " + ENVIO + " (TradeAction eventName OrderExecuted and PositionChange, chainId "
                      "42161, 952 accounts of the fetch plan, timestamp _gte span start _lt span end <= "
                      "2026-09-30T00:00Z). Derived from pool files read with bounds: data/rev_gmx_20261223 frames "
                      "(pyarrow filters), data/binance_1m um/spot BTCUSDT/ETHUSDT zips of months 2023-06..2026-09 "
                      "(each zip sha256-checked against docs/provenance/binance_1m.json), "
                      "data/allvenue_funding/panel_funding_hourly.parquet (venue binance, hour and settle_ms < "
                      "1790812800000), data/macro_calendar/releases.csv (rows before 2026-10-01 kept while reading).",
            "script": "scripts/rev3_data.py", "module": "lab/rev3data.py", "recorded_utc": utc_now(),
            "cut": "2026-10-01T00:00:00Z",
            "rule": "every request bounded at request time (frame windows end <= 2024-10-01; fill/position "
                    "requests carry timestamp _lt <= 2026-09-30T00:00Z); at most 2 requests a second per host; "
                    "every response sha256-hashed in manifest.jsonl; no outcome statistic computed or printed",
            "windows": {"pre": "2023-08-01..2024-10-01 (61 x 7 d)", "formation": "2024-10-01..2025-10-01 (52 weeks, "
                        "last 8 d)", "evaluation": "2025-10-01..2026-09-30T00:00Z (52 x 7 d; 2026-09-30 unscored)"},
            "requests": {"total": len(man), "by_host": hosts, "errors": sum(1 for m in man if m.get("file") is None)},
            "disclosures": [
                "raw/probe_anystats_missing_202309.gz: a diagnostic accountStats request without a time bound "
                "(limit 20, 5 accounts). Its 19 daily rows all end before 2024-05-17; its one period 'total' row is "
                "an all-time aggregate for one account (11,323 USD, equal to that account's single 2023-09-28 daily "
                "volume). Not used by any panel; do not read.",
                "manifest: 1 HTTP 502 (HTML body, not saved) on frame_preweekly_20230926_20231003, retried with "
                "HTTP 200.",
                "raw/schema_snapshot_types.gz: schema introspection only (no rows); first made unlogged at "
                "03:24Z, repeated through the logged fetcher."],
            "excluded": [], "files": len(recs), "bytes": total, "combined_sha256": comb.hexdigest(),
            "file_hashes": recs}
    (ROOT / "docs" / "provenance" / "rev3_gmx_20261224.json").write_text(json.dumps(prov, indent=1) + "\n")
    print(json.dumps({"files": len(recs), "bytes": total, "combined_sha256": comb.hexdigest(),
                      "requests": prov["requests"]}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = globals().get("cmd_" + cmd)
    if fn is None:
        print(__doc__)
        sys.exit(1)
    fn(*sys.argv[2:])
