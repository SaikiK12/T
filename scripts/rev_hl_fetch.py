"""Bounded collection of Hyperliquid's pre-cut leaderboard captures for REVERSE-2, step 1 (REV2-DATA, 2026-12-23).

Source (REV-MAP, docs/reviews/rev_map_20261223.md section 4.1): the Internet Archive's captures of
https://stats-data.hyperliquid.xyz/Mainnet/leaderboard. Each capture is the whole leaderboard at its capture time
(about 45,000 rows, idle accounts kept): accountValue and day/week/month/allTime pnl, roi and vlm per address.

Data cut (2026-10-01T00:00:00Z): no capture at or after the cut is listed or downloaded. The CDX listing is bounded
with to=20260930235959. Each capture is requested at its exact timestamp in id_ mode with redirects refused, so the
Wayback Machine cannot substitute a nearer (possibly later) capture, and the served Memento-Datetime must equal the
requested timestamp. The live leaderboard and other current-only pages are never requested. Info API requests
(`check`) carry an endTime before the cut and touch formation captures only.

Windows (lab.revhl; fixed in windows.json and the REV2-DATA handoff before any evaluation-window statistic):
formation = first pre-cut capture -> the capture nearest the midpoint of the capture span (the boundary);
evaluation = boundary -> last pre-cut capture. Nodes: captures less than 24 h apart form one cluster whose last
capture is the node.

No evaluation-window statistic is computed here. `build` writes the evaluation captures' rows and per-account
window tables to evaluation/ and prints only their row counts; `describe` and `check` read formation captures only.

Every response body is saved gzip-compressed under raw/ and logged in manifest.jsonl (key, method, URL, body, UTC
fetch time, HTTP status, selected headers, bytes, sha256 of the body as received, sha256 of the saved .gz file).

  python scripts/rev_hl_fetch.py cdx        # Wayback CDX listing, bounded to=20260930235959
  python scripts/rev_hl_fetch.py captures   # every listed capture (HTTP 200), body gzipped under raw/
  python scripts/rev_hl_fetch.py build      # captures.csv, windows.json, panel/ (formation), evaluation/ (not read)
  python scripts/rev_hl_fetch.py describe   # formation-only structure -> formation_structure.json
  python scripts/rev_hl_fetch.py check      # second source on a seeded formation sample (info API, endTime < cut)
"""
import base64
import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import revhl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "rev_hl_20261223"
RAW = OUT / "raw"
MANIFEST = OUT / "manifest.jsonl"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CUT_TS = "20261001000000"
CUT_MS = 1790812800000             # 2026-10-01T00:00:00Z
MIN_GAP_S = 0.6                    # per host: at most 2 requests a second
ORIGINAL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
CDX = ("https://web.archive.org/cdx/search/cdx?url=stats-data.hyperliquid.xyz/Mainnet/leaderboard&matchType=exact"
       "&to=20260930235959&output=json&fl=timestamp,statuscode,mimetype,length,original,digest")
WB = "https://web.archive.org/web/{ts}id_/" + ORIGINAL
INFO = "https://api.hyperliquid.xyz/info"
KEEP_HEADERS = ("Content-Type", "Content-Encoding", "Content-Length", "Memento-Datetime", "X-Archive-Src",
                "x-archive-orig-date", "x-archive-orig-content-type", "x-archive-orig-content-encoding",
                "x-archive-orig-last-modified", "Location")
SEED = 20261223

_last = {}


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def _throttle(url):
    host = urlparse(url).netloc
    slot = max(time.time(), _last.get(host, 0.0) + MIN_GAP_S)
    _last[host] = slot
    if slot > time.time():
        time.sleep(slot - time.time())


def fetch(key, url, body=None, timeout=300, tries=5):
    """One logged request, redirects refused. Returns the body bytes; reads raw/<key>.gz instead when it exists."""
    path = RAW / (key + ".gz")
    if path.exists():
        return gzip.decompress(path.read_bytes())
    RAW.mkdir(parents=True, exist_ok=True)
    method = "POST" if body is not None else "GET"
    for attempt in range(tries):
        _throttle(url)
        t0 = utc_now()
        try:
            if body is not None:
                r = requests.post(url, json=body, timeout=timeout, headers={"User-Agent": UA}, allow_redirects=False)
            else:
                r = requests.get(url, timeout=timeout, headers={"User-Agent": UA}, allow_redirects=False)
            data = r.content
        except requests.RequestException as exc:
            print(f"  {key}: {type(exc).__name__}, retry {attempt + 1}", flush=True)
            time.sleep(5 * (attempt + 1))
            continue
        rec = {"key": key, "method": method, "url": url, "body": body, "utc": t0, "status": r.status_code,
               "headers": {h: r.headers.get(h) for h in KEEP_HEADERS if r.headers.get(h) is not None},
               "bytes": len(data), "sha256": sha256(data),
               "sha1_b32": base64.b32encode(hashlib.sha1(data).digest()).decode()}
        if r.status_code in (429, 500, 502, 503, 504):
            rec.update(file=None, error_head=data[:200].decode("utf-8", "replace"))
            with open(MANIFEST, "a") as f:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
            print(f"  {key}: HTTP {r.status_code}, back off", flush=True)
            time.sleep(15 * (attempt + 1))
            continue
        ok = r.status_code == 200
        if ok:
            gz = gzip.compress(data, mtime=0)
            path.write_bytes(gz)
            rec.update(file="raw/" + key + ".gz", gz_sha256=sha256(gz), gz_bytes=len(gz))
        else:
            rec.update(file=None, error_head=data[:300].decode("utf-8", "replace"))
        with open(MANIFEST, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        if not ok:
            raise RuntimeError(f"{key}: HTTP {r.status_code} {rec['error_head'][:200]}")
        return data
    raise RuntimeError(f"{key}: gave up after {tries} tries")


def manifest():
    if not MANIFEST.exists():
        return []
    return [json.loads(x) for x in MANIFEST.read_text().splitlines() if x.strip()]


# ---------------------------------------------------------------- CDX listing (bounded)
def cdx_rows():
    data = json.loads(fetch("cdx_listing", CDX))
    head, rows = data[0], data[1:]
    out = [dict(zip(head, r)) for r in rows]
    for r in out:
        if not r["timestamp"] < CUT_TS:
            raise SystemExit(f"CDX returned a capture at or after the cut: {r['timestamp']}")
    return out


def cmd_cdx():
    rows = cdx_rows()
    print(f"{len(rows)} captures listed, first {rows[0]['timestamp']}, last {rows[-1]['timestamp']}; "
          f"status {sorted(set(r['statuscode'] for r in rows))}")


# ---------------------------------------------------------------- captures
def _memento_ts(value):
    return parsedate_to_datetime(value).astimezone(timezone.utc).strftime("%Y%m%d%H%M%S") if value else None


def cmd_captures():
    rows = [r for r in cdx_rows() if r["statuscode"] == "200"]
    for i, r in enumerate(rows, 1):
        ts = r["timestamp"]
        assert ts < CUT_TS
        t0 = time.time()
        data = fetch("wb_" + ts, WB.format(ts=ts))
        print(f"  {i}/{len(rows)} {ts}: {len(data):,} bytes in {time.time() - t0:.1f} s", flush=True)


def capture_table():
    """One row per listed capture with the manifest's record of its download and the integrity checks."""
    cdx = {r["timestamp"]: r for r in cdx_rows()}
    rec = {m["key"][3:]: m for m in manifest() if m["key"].startswith("wb_") and m.get("file")}
    out = []
    for ts, c in sorted(cdx.items()):
        m = rec.get(ts)
        out.append({"ts": ts, "utc": revhl.ts_utc(ts).strftime("%Y-%m-%dT%H:%M:%SZ"), "cdx_status": c["statuscode"],
                    "cdx_mimetype": c["mimetype"], "cdx_length": int(c["length"]), "cdx_digest": c["digest"],
                    "fetched_utc": m and m["utc"], "bytes": m and m["bytes"], "sha256": m and m["sha256"],
                    "gz_sha256": m and m["gz_sha256"], "file": m and m["file"],
                    "memento_ts": m and _memento_ts(m["headers"].get("Memento-Datetime")),
                    "orig_date": m and m["headers"].get("x-archive-orig-date"),
                    "sha1_matches_cdx": bool(m) and m["sha1_b32"] == c["digest"]})
    return pd.DataFrame(out)


# ---------------------------------------------------------------- windows (calendar-only, fixed before any statistic)
STANDARD_WINDOWS = {"day", "week", "month", "allTime"}


def fixed_windows(ts_all, layouts):
    """Calendar and layout rules only (no pnl value is used). `layouts` maps a capture to its window names."""
    ts = sorted(ts_all)
    node_ts = revhl.nodes(ts)
    end = node_ts[-1]
    boundary = revhl.midpoint_capture(node_ts)
    start = next(t for t in node_ts if set(layouts[t]) <= STANDARD_WINDOWS)
    pre_nodes = [t for t in node_ts if t <= start]

    def span(x, y):
        return round((revhl.ts_epoch(y) - revhl.ts_epoch(x)) / revhl.DAY_S, 2)

    def seg(x, y, nodes, caps):
        return {"start": x, "end": y, "start_utc": revhl.ts_utc(x).isoformat(), "end_utc": revhl.ts_utc(y).isoformat(),
                "days": span(x, y), "nodes": nodes, "captures": caps}
    return {
        "fixed_by": "REV2-DATA 2026-12-23, before any evaluation-window statistic; calendar and layout rules only "
                    "(lab/revhl.py, scripts/rev_hl_fetch.py fixed_windows)",
        "cut": "2026-10-01T00:00:00Z",
        "rule": "nodes: captures < 24 h apart (chained) form one cluster, its last capture is the node; boundary = the "
                "node nearest the midpoint of [first node, last node]; formation starts at the first node whose capture "
                "carries only the day/week/month/allTime windows (the 2025-01-26 capture also carries perp* windows, "
                "its allTime includes spot, and it lists small accounts that later captures leave out), so earlier "
                "nodes form the pre snapshot; evaluation runs from the boundary to the last node; window pnl = change "
                "in cumulative perp pnl (pnl_cum) between the two end captures, missing unless the address is in both",
        "pre": seg(pre_nodes[0], start, pre_nodes, [t for t in ts if t < start]),
        "formation": seg(start, boundary, [t for t in node_ts if start <= t <= boundary],
                         [t for t in ts if start <= t <= boundary]),
        "evaluation": seg(boundary, end, [t for t in node_ts if t >= boundary], [t for t in ts if t > boundary]),
        "duplicates": [t for t in ts if t not in node_ts],
    }


def load_capture(ts):
    obj = json.loads(gzip.decompress((RAW / f"wb_{ts}.gz").read_bytes()))
    df = revhl.capture_rows(obj)
    df.insert(1, "ts", ts)
    return df, list(obj.keys())


def cmd_build():
    caps = capture_table()
    bad = caps[(caps.cdx_status == "200") & (caps.file.isna() | (caps.memento_ts != caps.ts))]
    if len(bad):
        raise SystemExit(f"captures missing or with a mismatched Memento-Datetime: {bad.ts.tolist()}")
    ts_all = caps.loc[caps.cdx_status == "200", "ts"].tolist()
    frames, rows, dups, keys, layout = {}, {}, {}, {}, {}
    for ts in ts_all:
        df, top = load_capture(ts)
        frames[ts], rows[ts], dups[ts], keys[ts] = df, len(df), int(df.address.duplicated().sum()), top
        layout[ts] = [c[:-4] for c in df.columns if c.endswith("_pnl")]
        print(f"  {ts} rows {len(df):,} duplicated addresses {dups[ts]}", flush=True)
    win = fixed_windows(ts_all, layout)
    boundary = win["formation"]["end"]
    (OUT / "windows.json").write_text(json.dumps(win, indent=1) + "\n")
    (OUT / "panel").mkdir(exist_ok=True)
    (OUT / "evaluation").mkdir(exist_ok=True)
    node_set = set(win["pre"]["nodes"]) | set(win["formation"]["nodes"]) | set(win["evaluation"]["nodes"])
    longs = {"formation": [frames[t] for t in ts_all if t <= boundary],
             "evaluation": [frames[t] for t in ts_all if t > boundary]}
    layout = {t: ";".join(v) for t, v in layout.items()}
    caps["segment"] = ["pre" if t < win["formation"]["start"] else ("formation" if t <= boundary else "evaluation")
                       for t in caps.ts]
    caps["role"] = [("boundary" if t == boundary else ("formation_start" if t == win["formation"]["start"] else "node"))
                    if t in node_set else "duplicate" for t in caps.ts]
    caps["rows"] = caps.ts.map(rows)
    caps["duplicated_addresses"] = caps.ts.map(dups)
    caps["top_keys"] = caps.ts.map(lambda t: ";".join(keys.get(t, [])))
    caps["windows"] = caps.ts.map(layout)
    caps.to_csv(OUT / "captures.csv", index=False)
    form_long = pd.concat(longs["formation"], ignore_index=True)       # pre snapshot + formation captures
    form_long.to_parquet(OUT / "panel" / "formation_long.parquet", index=False)
    eval_long = pd.concat([form_long[form_long.ts == boundary]] + longs["evaluation"], ignore_index=True)
    eval_long.to_parquet(OUT / "evaluation" / "evaluation_long.parquet", index=False)
    for seg, folder, long in (("pre", OUT / "panel", form_long), ("formation", OUT / "panel", form_long),
                              ("evaluation", OUT / "evaluation", eval_long)):
        node_ts = win[seg]["nodes"]
        sub = revhl.subperiods(long, node_ts)
        sub.to_parquet(folder / f"{seg}_subperiods.parquet", index=False)
        wt = revhl.window_table(long, win[seg]["start"], win[seg]["end"], node_ts)
        wt.to_parquet(folder / f"{seg}_window.parquet", index=False)
        print(f"{seg}: {long[long.ts.isin(win[seg]['captures'] + [win[seg]['start'], win[seg]['end']])].ts.nunique()} "
              f"captures; subperiods {len(sub):,} rows ({len(node_ts) - 1} node pairs); window table {len(wt):,} "
              f"addresses", flush=True)
    print(json.dumps({k: {x: win[k][x] for x in ("start", "end", "days", "nodes")} for k in ("pre", "formation",
                                                                                           "evaluation")}))


# ---------------------------------------------------------------- formation-only structure
def cmd_describe():
    win = json.loads((OUT / "windows.json").read_text())
    long = pd.read_parquet(OUT / "panel" / "formation_long.parquet")
    sub = pd.read_parquet(OUT / "panel" / "formation_subperiods.parquet")
    wt = pd.read_parquet(OUT / "panel" / "formation_window.parquet")
    assert long.ts.max() <= win["formation"]["end"]
    pre_sub = pd.read_parquet(OUT / "panel" / "pre_subperiods.parquet")
    sub = pd.concat([pre_sub, sub], ignore_index=True)
    sub["k"] = sub.ts_a.rank(method="dense").astype(int)
    q = [0, 0.01, 0.05, 0.5, 0.95, 1]
    per = {}
    for ts, g in long.groupby("ts"):
        per[ts] = {"rows": len(g), "month_vlm_gt0": int((g.month_vlm > 0).sum()),
                   "alltime_vlm_eq0": int((g.allTime_vlm == 0).sum()),
                   "account_value_quantiles": [round(float(x), 2) for x in g.account_value.quantile(q)],
                   "alltime_vlm_quantiles": [round(float(x), 2) for x in g.allTime_vlm.quantile(q)],
                   "windows": sorted({c.rsplit("_", 1)[0] for c in g.columns if c.endswith("_pnl")
                                      and g[c].notna().any()})}
    first = long[long.ts == win["pre"]["start"]]
    perp = {}
    if "perpAllTime_pnl" in first and first.perpAllTime_pnl.notna().any():
        d = (first.allTime_pnl - first.perpAllTime_pnl).abs()
        perp = {"rows": int(first.perpAllTime_pnl.notna().sum()), "alltime_eq_perp_within_1usd": int((d < 1).sum()),
                "alltime_ne_perp": int((d >= 1).sum())}
    # entries and exits between consecutive formation nodes, and the leavers' last values (inclusion rule)
    flows = []
    for k, g in sub.groupby("k"):
        left = g[g.present_a & ~g.present_b]
        new = g[~g.present_a & g.present_b]
        flows.append({"k": int(k), "ts_a": g.ts_a.iloc[0], "ts_b": g.ts_b.iloc[0], "days": round(g.days.iloc[0], 2),
                      "in_both": int((g.present_a & g.present_b).sum()), "left": len(left), "entered": len(new),
                      "left_v_a_median": round(float(left.v_a.median()), 2) if len(left) else None,
                      "entered_v_b_median": round(float(new.v_b.median()), 2) if len(new) else None})
    # venue's own month pnl against the capture-to-capture change over the nearest 30-day formation pair
    a, b = "20250704142206", "20250804025139"
    pa = long[long.ts == a].set_index("address")
    pb = long[long.ts == b].set_index("address")
    j = pa[["allTime_pnl"]].join(pb[["allTime_pnl", "month_pnl", "month_vlm"]], how="inner", lsuffix="_a")
    j["d"] = j.allTime_pnl - j.allTime_pnl_a
    act = j[(j.month_vlm > 0) | (j.d.abs() > 0) | (j.month_pnl.abs() > 0)]
    month = {"pair": [a, b], "days": round((revhl.ts_epoch(b) - revhl.ts_epoch(a)) / revhl.DAY_S, 2),
             "in_both": len(j), "with_activity_or_pnl": len(act),
             "corr": round(float(act.d.corr(act.month_pnl)), 4),
             "within_5pct_or_10usd": int(((act.d - act.month_pnl).abs() <= np.maximum(10, 0.05 * act.month_pnl.abs())).sum()),
             "sign_agree": int((np.sign(act.d) == np.sign(act.month_pnl)).sum()),
             "note": "month window = 30 days ending at the later capture; the pair spans 30.52 days, so open "
                     "positions' marks differ over the 12.5-hour mismatch"}
    month["spearman"] = round(float(act.d.rank().corr(act.month_pnl.rank())), 4)
    trim = act[(act.d.abs() < act.d.abs().quantile(0.99)) & (act.month_pnl.abs() < act.month_pnl.abs().quantile(0.99))]
    month["corr_trim99"] = round(float(trim.d.corr(trim.month_pnl)), 4)
    order = {}
    for c in ("account_value", "allTime_vlm", "allTime_pnl", "month_pnl"):
        x = first[c].values
        order[c] = {"nonincreasing": bool(np.all(np.diff(x) <= 0)), "nondecreasing": bool(np.all(np.diff(x) >= 0))}
    # inclusion rule: rows outside "accountValue >= 100k USD or allTime volume >= 10M USD", per capture
    rule = {ts: {"rows": len(g), "outside_av100k_or_vlm10m": int(((g.account_value < 1e5) & (g.allTime_vlm < 1e7)).sum()),
                 "outside_av100k_or_vlm1m": int(((g.account_value < 1e5) & (g.allTime_vlm < 1e6)).sum()),
                 "min_vlm_if_av_below_100k": round(float(g.loc[g.account_value < 1e5, "allTime_vlm"].min()), 2)}
            for ts, g in long.groupby("ts")}
    # did allTime keep its 2025-01-26 meaning (perp + spot) or become perpAllTime? Accounts with no volume between the
    # first two nodes and an unchanged account value: allTime pnl at the second node against both first-node fields
    s0 = win["pre"]["start"]
    s1 = win["formation"]["start"]
    f0 = long[long.ts == s0].set_index("address")
    f1 = long[long.ts == s1].set_index("address")
    jj = f0.join(f1[["allTime_pnl", "allTime_vlm", "account_value"]], how="inner", rsuffix="_1")
    idle = jj[(jj.allTime_vlm_1 == jj.allTime_vlm) & ((jj.account_value_1 - jj.account_value).abs() < 1)]
    meaning = {"pair": [s0, s1], "in_both": len(jj), "idle": len(idle),
               "idle_eq_alltime_within_1usd": int(((idle.allTime_pnl_1 - idle.allTime_pnl).abs() < 1).sum()),
               "idle_eq_perpalltime_within_1usd": int(((idle.allTime_pnl_1 - idle.perpAllTime_pnl).abs() < 1).sum()),
               "idle_alltime_ne_perp_at_first": int(((idle.allTime_pnl - idle.perpAllTime_pnl).abs() >= 1).sum()),
               "all_vlm_eq_perpvlm_at_first": int(((jj.allTime_vlm - jj.perpAllTime_vlm).abs() < 1).sum()),
               "vlm1_ge_alltime_vlm0": int((jj.allTime_vlm_1 >= jj.allTime_vlm - 1).sum()),
               "vlm1_lt_alltime_vlm0": int((jj.allTime_vlm_1 < jj.allTime_vlm - 1).sum()),
               "vlm1_ge_perp_vlm0": int((jj.allTime_vlm_1 >= jj.perpAllTime_vlm - 1).sum())}
    out = {"segment": "formation", "captures": per, "perp_vs_all_first_capture": perp, "node_flows": flows,
           "month_window_check": month, "row_order_first_capture": order, "inclusion_rule": rule,
           "alltime_meaning_first_pair": meaning,
           "window_table": {"addresses": len(wt), "present_start": int(wt.present_start.sum()),
                            "present_end": int(wt.present_end.sum()),
                            "present_both": int((wt.present_start & wt.present_end).sum()),
                            "present_all_nodes": int((wt.nodes_present == wt.nodes_total).sum())}}
    (OUT / "formation_structure.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1)[:6000])


# ---------------------------------------------------------------- second source (formation pair, bounded info API)
CHECK_PAIR = ("20250704142206", "20250708212755")      # two formation nodes 4.3 days apart


def _account_flow(addr, u):
    """Signed USD into the account from one ledger update. The leaderboard's accountValue counts perp and spot
    balances together, so perp<->spot class transfers, staking moves and vault moves are internal (0); deposits,
    withdrawals, transfers to or from other users and spot token transfers (at usdcValue) are external."""
    d, t = u["delta"], u["delta"]["type"]
    f = lambda k: float(d.get(k) or 0)                # noqa: E731
    out = str(d.get("user", "")).lower() == addr
    if t == "deposit":
        return f("usdc")
    if t == "withdraw":
        return -(f("usdc") + f("fee"))
    if t == "internalTransfer":
        return -f("usdc") if out else f("usdc")
    if t == "spotTransfer":
        return -(f("usdcValue") + f("fee")) if out else f("usdcValue")
    if t in ("rewardsClaim",):
        return f("amount")
    if t == "vaultDistribution":
        return f("usdc")
    return 0.0                                        # accountClassTransfer, subAccountTransfer, cStakingTransfer, vault*


def _orig_ms(ts):
    m = next(x for x in manifest() if x["key"] == "wb_" + ts and x.get("file"))
    return int(parsedate_to_datetime(m["headers"]["x-archive-orig-date"]).timestamp() * 1000)


def cmd_check(n_flow="30", n_none="10"):
    a, b = CHECK_PAIR
    win = json.loads((OUT / "windows.json").read_text())
    assert a in win["formation"]["nodes"] and b in win["formation"]["nodes"] and b <= win["formation"]["end"]
    long = pd.read_parquet(OUT / "panel" / "formation_long.parquet", columns=["address", "ts", "account_value",
                                                                                "pnl_cum", "vlm_cum"])
    xa = long[long.ts == a].set_index("address")
    xb = long[long.ts == b].set_index("address")
    j = xa.join(xb, how="inner", lsuffix="_a", rsuffix="_b")
    j["implied_flow"] = (j.account_value_b - j.account_value_a) - (j.pnl_cum_b - j.pnl_cum_a)
    rng = np.random.default_rng(SEED)
    flow = j[j.implied_flow.abs() >= 100].index.values
    none = j[(j.implied_flow.abs() < 1) & (j.vlm_cum_b > j.vlm_cum_a)].index.values
    pick = list(rng.choice(np.sort(flow), int(n_flow), replace=False)) + list(rng.choice(np.sort(none), int(n_none),
                                                                                     replace=False))
    t0, t1 = _orig_ms(a), _orig_ms(b)
    assert t1 < CUT_MS
    out = []
    for i, addr in enumerate(pick):
        body = {"type": "userNonFundingLedgerUpdates", "user": addr, "startTime": t0, "endTime": t1}
        ups = json.loads(fetch(f"ledger_{a}_{b}_{i:02d}", INFO, body))
        assert all(u["time"] <= t1 for u in ups)
        f = sum(_account_flow(addr, u) for u in ups)
        imp = float(j.loc[addr, "implied_flow"])
        out.append({"address": addr, "stratum": "implied_flow>=100" if i < int(n_flow) else "implied_flow<1",
                    "implied_flow": round(imp, 2), "ledger_flow": round(f, 2), "residual": round(imp - f, 2),
                    "updates": len(ups), "types": sorted({u["delta"]["type"] for u in ups}),
                    "match": abs(imp - f) <= max(10.0, 0.01 * abs(imp))})
    df = pd.DataFrame(out)
    res = {"pair": [a, b], "window_ms": [t0, t1], "basis": "x-archive-orig-date of each capture (data as-of bound)",
           "rule": "implied flow = d accountValue - d cumulative perp pnl; ledger flow = external USD from "
                   "userNonFundingLedgerUpdates (deposit, withdraw + fee, internal transfers, spot token transfers at "
                   "usdcValue, rewards claims; perp<->spot, sub-account, staking and vault moves internal); match if "
                   "|implied - ledger| <= max(10 USD, 1%)",
           "seed": SEED, "n": len(df),
           "by_stratum": {s: {"n": int(len(g)), "match": int(g.match.sum())} for s, g in df.groupby("stratum")},
           "rows": out}
    (OUT / "check_ledger.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("pair", "n", "by_stratum")}, indent=1))
    print(df[["stratum", "implied_flow", "ledger_flow", "residual", "updates", "types", "match"]].to_string())


# ---------------------------------------------------------------- provenance context (after scripts/data_provenance.py)
def cmd_provenance():
    """Add the collection context to docs/provenance/rev_hl_20261223.json; file hashes stay as data_provenance wrote."""
    path = ROOT / "docs" / "provenance" / "rev_hl_20261223.json"
    rec = json.loads(path.read_text())
    m = manifest()
    win = json.loads((OUT / "windows.json").read_text())
    caps = pd.read_csv(OUT / "captures.csv", dtype=str)
    chk = json.loads((OUT / "check_ledger.json").read_text())
    rec.update({
        "source": "Wayback Machine captures of https://stats-data.hyperliquid.xyz/Mainnet/leaderboard (CDX listing "
                  "bounded to=20260930235959; 26 captures 2025-01-26..2026-09-14 requested at their exact timestamps "
                  "in id_ mode, redirects refused) and the Hyperliquid info API userNonFundingLedgerUpdates (40 "
                  "addresses, startTime/endTime = the origin Date of two formation captures, 2025-07-04/08). Every "
                  "response: manifest.jsonl (key, method, URL, body, UTC, status, headers, bytes, sha256 and SHA-1 of "
                  "the body as received, sha256 of the saved .gz)",
        "script": "scripts/rev_hl_fetch.py (cdx, captures, build, describe, check, provenance); lab/revhl.py",
        "cut": "2026-10-01T00:00:00Z",
        "rule": "bounded at request time: CDX to=20260930235959 lists no later capture; each capture served with "
                "Memento-Datetime equal to the requested timestamp (26/26) and its SHA-1 equal to the CDX digest "
                "(26/26); origin Date headers 0-53 minutes before the Wayback timestamps; info API endTime "
                "1752007502000 (2025-07-08T20:45:02Z); no live leaderboard or current-only page requested",
        "windows": win,
        "requests": {"total": len(m), "by_kind": {k: sum(1 for x in m if x["key"].startswith(k))
                                                  for k in ("cdx", "wb_", "ledger_")},
                     "status_200": sum(1 for x in m if x["status"] == 200),
                     "first_utc": m[0]["utc"], "last_utc": m[-1]["utc"],
                     "unlogged": "6 connection errors with no HTTP response (wb_20260403153852 x4, "
                                 "wb_20260914015043 x2), retried; a first background run stopped after 5 captures "
                                 "when its shell ended and the rerun read those 5 from raw/; the manifest logs every "
                                 "HTTP response",
                     "max_rate": "<= 2 per second per host (0.6 s slots, sequential)"},
        "captures": caps[["ts", "segment", "role", "rows", "bytes", "sha256", "gz_sha256", "cdx_digest",
                          "orig_date"]].to_dict("records"),
        "second_source": {k: chk[k] for k in ("pair", "window_ms", "rule", "seed", "n", "by_stratum")},
        "evaluation_files": "evaluation/*.parquet are built from the evaluation captures and were not read: no "
                            "value, rank or summary of them was computed or printed (only per-capture row counts)",
    })
    path.write_text(json.dumps(rec, indent=0) + "\n")
    print(json.dumps({k: rec[k] for k in ("folder", "files", "bytes", "combined_sha256")}))


if __name__ == "__main__":
    cmds = {"cdx": cmd_cdx, "captures": cmd_captures, "build": cmd_build, "describe": cmd_describe,
            "check": cmd_check, "provenance": cmd_provenance}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]](*sys.argv[2:])
