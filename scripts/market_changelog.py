"""Market-machinery changelog 2025-07-01..2026-12-23 (CHANGELOG unit, wave 9, 2026-12-23).

The curated file research/discovery/changelog_20261223.csv holds one row per change in the market's machinery
(venues, funding/index/fee rules, collateral, yield dollars, LST queues, MiCA, tokenized stocks, incentives,
buybacks, ADL), its mechanism class (MENDELEEV's taxonomy), payer, friction, owner reach, free data and the lab's
coverage. This script does three things:

- `fetch`: hashes each row's source (static facts only: announcements, docs, governance, regulators, news) and writes
  fetched_utc, http_status, bytes and sha256 back into the CSV, plus a fetch log. At most 1 request a second per host,
  20 s timeouts. Repo paths are hashed from the worktree. No market series is read.
- `check`: validates the CSV (columns, unique ids, dates in scope, taxonomy terms, coverage status, candidate ids in
  M1241-M1245, every cited M/R id present in registry/methods.csv or registry/rounds.csv).
- `power`: the power inputs of the top 5 (registered as UNTESTED M1241-M1245). It reads the Ethereum exit-queue
  history (validatorqueue, a network-state series, cut to rows before 2026-10-01 in memory: the file has no
  end-date parameter) and the dYdX governance proposals (static facts), counts the seen-data events, and computes
  lab.power.mde from the stated sigma assumptions. It computes no outcome statistic (no discount, funding or P&L).

A desk unit: no round, no lane, no forecast, no order.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CSV_PATH = ROOT / "research" / "discovery" / "changelog_20261223.csv"
FETCH_LOG = ROOT / "research" / "discovery" / "changelog_20261223_fetch.json"
POWER_OUT = ROOT / "research" / "discovery" / "changelog_20261223_power.json"
COLS = ["cid", "date", "date_basis", "venue", "category", "change", "mechanism", "who_pays", "friction",
        "owner_reach", "free_data", "lab_coverage", "coverage_status", "candidate", "source_url", "fetched_utc",
        "http_status", "bytes", "sha256"]
SCOPE = ("2025-07-01", "2026-12-23")
CUT = "2026-10-01"                      # market and network series: rows strictly before this date only
TAXONOMY = ("financing", "liquidity provision", "insurance", "forced flow", "rule artefact", "segmentation",
            "incentive", "protocol cash flow", "liquidity-for-time", "collateral transformation",
            "credit and depeg", "information and speed", "behavioural", "classic risk premia")
STATUS = ("new", "partial", "covered", "unreachable", "checked-no")
CANDIDATES = tuple(f"M{i}" for i in range(1241, 1246))
UA = "Mozilla/5.0 (kiro-changelog research desk; static facts only)"
MIN_GAP_S = 1.0
QUEUE_URL = "https://raw.githubusercontent.com/etheralpha/validatorqueue-com/main/historical_data.json"
DYDX_GOV = ("https://dydx-rest.publicnode.com/cosmos/gov/v1/proposals"
            "?pagination.reverse=true&pagination.limit=200")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_rows(path: Path = CSV_PATH) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_rows(rows: list[dict], path: Path = CSV_PATH) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


_last: dict[str, float] = {}


def get(url: str, timeout: float = 20.0) -> tuple[int | str, bytes]:
    """One throttled GET; returns (status, body). Errors return their status (or the error class) and b''."""
    host = urlparse(url).netloc
    wait = MIN_GAP_S - (time.monotonic() - _last.get(host, -1e9))
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # network failure: record it, never raise
        return type(e).__name__, b""


BN_CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode="
_BN_DETAIL = re.compile(r"binance\.com/[a-zA-Z-]+/support/announcement/detail/([0-9a-f]{32})")


def get_source(url: str) -> tuple[int | str, bytes, str]:
    """GET a source; Binance article pages answer 202 (a script challenge), so their CMS detail API is read instead,
    as scripts/radar_announce.py does. Returns (status, body, url actually read)."""
    m = _BN_DETAIL.search(url)
    if m:
        api = BN_CMS + m.group(1)
        status, body = get(api)
        return (f"{status}-cms" if status == 200 else status), body, api
    status, body = get(url)
    return status, body, url


def fetch(rows: list[dict]) -> list[dict]:
    log = []
    for r in rows:
        src = r["source_url"].strip()
        via = src
        if src.startswith("http"):
            status, body, via = get_source(src)
        else:
            p = ROOT / src
            status, body = ("file", p.read_bytes()) if p.is_file() else ("missing", b"")
        r["fetched_utc"] = utc_now()
        r["http_status"] = str(status)
        r["bytes"] = str(len(body))
        r["sha256"] = sha256(body) if body else ""
        entry = {k: r[k] for k in ("cid", "source_url", "fetched_utc", "http_status", "bytes", "sha256")}
        entry["read_url"] = via
        log.append(entry)
    FETCH_LOG.write_text(json.dumps({"run_utc": utc_now(), "rows": log}, indent=1) + "\n")
    return rows


_ID = re.compile(r"\b([MR]\d{3,4})\b")


def registry_ids() -> set[str]:
    ids = set()
    for name in ("methods.csv", "rounds.csv"):
        with open(ROOT / "registry" / name, newline="") as f:
            ids.update(row["id"] for row in csv.DictReader(f))
    return ids


def _in_scope(d: str) -> bool:
    full = d if len(d) == 10 else d + "-01"        # YYYY-MM is allowed (month known, day not)
    try:
        date.fromisoformat(full)
    except ValueError:
        return False
    lo = SCOPE[0][:len(d)] if len(d) == 7 else SCOPE[0]
    return lo <= d <= SCOPE[1]


def check(rows: list[dict], known: set[str] | None = None, candidates: tuple[str, ...] = CANDIDATES) -> list[str]:
    """Return a list of problems (empty when the file is valid)."""
    errs = []
    if not rows:
        return ["no rows"]
    if list(rows[0].keys()) != COLS:
        errs.append(f"columns differ from {COLS}")
    seen = set()
    for r in rows:
        cid = r.get("cid", "")
        if cid in seen:
            errs.append(f"{cid}: duplicate id")
        seen.add(cid)
        if not _in_scope(r.get("date", "")):
            errs.append(f"{cid}: date {r.get('date')!r} outside {SCOPE}")
        terms = [t.strip() for t in r.get("mechanism", "").split(";") if t.strip()]
        bad = [t for t in terms if t not in TAXONOMY]
        if not terms or bad:
            errs.append(f"{cid}: mechanism terms not in the taxonomy: {bad or 'none given'}")
        if r.get("coverage_status") not in STATUS:
            errs.append(f"{cid}: coverage_status {r.get('coverage_status')!r}")
        cand = r.get("candidate", "")
        if cand and cand not in candidates:
            errs.append(f"{cid}: candidate {cand} outside {candidates[0]}-{candidates[-1]}")
        if cand and r.get("coverage_status") != "new":
            errs.append(f"{cid}: a candidate row must be a new instance")
        if not r.get("source_url"):
            errs.append(f"{cid}: no source")
        if known is not None:
            missing = [i for i in _ID.findall(r.get("lab_coverage", "")) if i not in known]
            if missing:
                errs.append(f"{cid}: cited ids not in the registry: {missing}")
    return errs


def queue_episodes(rows: list[dict], min_wait: float = 5.0, gap_days: int = 14) -> list[dict]:
    """Episodes of exit_wait >= min_wait days; a new episode starts after gap_days below the threshold.
    Rows must already be cut before CUT."""
    eps, cur, below = [], None, 0
    for r in sorted(rows, key=lambda x: x["date"]):
        hot = (r.get("exit_wait") or 0) >= min_wait
        if hot:
            if cur is None:
                cur = {"start": r["date"], "end": r["date"], "days": 0, "max_wait": 0.0}
            cur["end"], cur["days"] = r["date"], cur["days"] + 1
            cur["max_wait"] = max(cur["max_wait"], float(r["exit_wait"]))
            below = 0
        elif cur is not None:
            below += 1
            if below >= gap_days:
                eps.append(cur)
                cur, below = None, 0
    if cur is not None:
        eps.append(cur)
    return eps


def wind_down_events(proposals: list[dict], cut: str = CUT) -> list[dict]:
    """Passed dYdX gov proposals whose title winds down or delists markets, voting ended before `cut`."""
    out = []
    for p in proposals:
        title = (p.get("title") or "")
        end = (p.get("voting_end_time") or "")[:10]
        passed = str(p.get("status", "")).endswith("PASSED")
        if passed and re.search(r"wind[\s-]?down|delist|final settlement", title, re.I) and end and end < cut:
            mk = re.findall(r"\b[A-Z0-9]{2,12}-USD\b", title)
            out.append({"id": p.get("id"), "voting_end": end, "status": p.get("status"), "title": title[:160],
                        "markets_in_title": len(set(mk))})
    return out


def power() -> dict:
    from lab import power as pw
    res = {"run_utc": utc_now(), "cut": CUT, "sources": {}, "candidates": {}}
    status, body = get(QUEUE_URL, timeout=60)
    res["sources"]["queue"] = {"url": QUEUE_URL, "fetched_utc": utc_now(), "http_status": str(status),
                               "bytes": len(body), "sha256": sha256(body) if body else ""}
    q = [r for r in json.loads(body) if r.get("date", "9999") < CUT] if body else []   # cut in memory
    eps = queue_episodes(q)
    hot_days = sum(1 for r in q if (r.get("exit_wait") or 0) >= 5.0)
    res["sources"]["queue"].update({"rows_kept": len(q), "first": q[0]["date"] if q else None,
                                    "last": q[-1]["date"] if q else None})
    status, body = get(DYDX_GOV, timeout=60)
    res["sources"]["dydx_gov"] = {"url": DYDX_GOV, "fetched_utc": utc_now(), "http_status": str(status),
                                  "bytes": len(body), "sha256": sha256(body) if body else ""}
    props = json.loads(body).get("proposals", []) if body else []
    wd = wind_down_events(props)
    res["sources"]["dydx_gov"].update({"proposals_read": len(props),
                                       "oldest_read": min((p.get("voting_end_time") or "")[:10] for p in props)
                                       if props else None})
    z = pw.z(0.95) + pw.z(0.80)

    n1 = len(eps)
    res["candidates"]["M1241"] = {
        "unit": "exit-queue episode (exit_wait >= 5 days, 14-day gap), clustered by episode",
        "n_seen": n1, "hot_days": hot_days, "episodes": eps,
        "sigma_assumed_bp_day": 2.0,
        "sigma_basis": "reported stETH discounts of 30-60 bp over 9-15 day waits (Blockworks, The Block, 2025-07) "
                       "span about 2-6.7 bp/day; sigma set to 2.0",
        "mde80_bp_day": round(pw.mde(2.0, n1), 2) if n1 else None}
    weeks = 34
    res["candidates"]["M1242"] = {
        "unit": "weekly book return, Kraken xStocks perps short + xStocks spot long, 2026-02-06..2026-09-30 "
                "(single names; the GLDx/QQQx/SPYx trio from 2025-12-17)",
        "n_seen": weeks, "sigma_assumed_pct_week": 0.72,
        "sigma_basis": "R475 weekly sd 0.72% of the trade.xyz stock-perp carry book (registry M530)",
        "mde80_pct_week": round(pw.mde(0.72, weeks), 3),
        "mde80_bp_day": round(pw.mde(0.72, weeks) * 100 / 7, 2)}
    n3, phi = 90, 0.9
    deff = pw.ar1_design_effect(phi, n=n3)
    se = 10.0 * (2.0 / n3) ** 0.5 * deff ** 0.5
    res["candidates"]["M1243"] = {
        "unit": "daily sUSDe discount to NAV, 90 days before vs after the 2026-03-13 cooldown change, USDe peg control",
        "n_seen_per_side": n3, "sigma_assumed_bp": 10.0, "ar1_phi_assumed": phi, "design_effect": round(deff, 2),
        "mde80_bp_two_sided": round((pw.z(0.975) + pw.z(0.80)) * se, 1),
        "expected_bp": "r x delta-wait: at 5%/yr, a 6-day cut is about 8 bp"}
    n4 = 10
    res["candidates"]["M1244"] = {
        "unit": "completed points season (log of reward value at TGE+30d over fees + hedge cost)",
        "n_seen": n4, "sigma_assumed_log": 1.0,
        "mde80_log": round(pw.mde(1.0, n4), 2), "mde80_ratio": round(2.718281828 ** pw.mde(1.0, n4), 2)}
    n5 = sum(e["markets_in_title"] for e in wd)
    res["candidates"]["M1245"] = {
        "unit": "market wound down by a passed proposal (submit to FINAL_SETTLEMENT), clustered by proposal; "
                "markets counted from '-USD' names in titles (a lower bound)",
        "proposals_seen": len(wd), "markets_seen": n5, "events": wd,
        "sigma_assumed_bp": 80.0,
        "mde80_bp_by_market": round(pw.mde(80.0, n5), 1) if n5 else None,
        "mde80_bp_by_proposal": round(pw.mde(80.0, len(wd)), 1) if wd else None}
    res["z_sum"] = round(z, 3)
    POWER_OUT.write_text(json.dumps(res, indent=1) + "\n")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("fetch", "check", "power"))
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        rows = fetch(read_rows())
        write_rows(rows)
        ok = sum(1 for r in rows if r["sha256"])
        print(f"{len(rows)} sources hashed, {ok} with a body")
        return 0
    if a.cmd == "check":
        errs = check(read_rows(), registry_ids())
        for e in errs:
            print(e)
        print("OK" if not errs else f"{len(errs)} problems")
        return 1 if errs else 0
    print(json.dumps(power()["candidates"], indent=1)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
