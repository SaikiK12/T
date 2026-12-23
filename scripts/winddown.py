#!/usr/bin/env python3
"""x_winddown_v1 (R876): dYdX v4 governance wind-downs, orderbook mid against the oracle into FINAL_SETTLEMENT.

usage: python scripts/winddown.py events            # passed wind-down proposals (voting end < 2026-10-01) -> events.csv
       python scripts/winddown.py fetch dydx|binance  # bounded requests; raw responses + fetch_log.jsonl
       python scripts/winddown.py power             # counts only (no gap, price or funding statistic) -> power.json
       python scripts/winddown.py run               # verify the frozen PREREG, then T1-T3 and capacity -> results/
       python scripts/winddown.py provenance        # docs/provenance/wind_down_20261223.json

Data: data/wind_down_20261223 (raw governance pages, dYdX indexer 1h candles and hourly funding with the oracle price per
(proposal, market), Binance USD-M monthly 1h klines from data.binance.vision). Every request ends before 2026-10-01 and
rows are cut again at read time; Binance funding is read from the pool with a pyarrow filter t < 2026-10-01.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import power as pw  # noqa: E402
from lab import winddown as wd  # noqa: E402

DATA = ROOT / "data" / "wind_down_20261223"
RAW = DATA / "raw"
LANE = ROOT / "experiments" / "x_winddown_v1"
POOL = ROOT / "data" / "allvenue_funding"
CUT_MS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
H, D = wd.HOUR_MS, wd.DAY_MS
DYDX = "https://indexer.dydx.trade/v4"
BVISION = "https://data.binance.vision/data/futures/um/monthly/klines"
PAUSE = 0.5                      # at most 2 requests per second per host
PRE_DAYS, POST_DAYS = 14, 1      # fetched window: submit - 14 d .. voting end + 1 d
COST_RT = {1: 19.0, 2: 38.0, 3: 57.0}   # round trip bp: dYdX taker 5 + hedge 4.5, each side (x1, x2, x3)
BUFFER_BP = 10.0
CASH_BP_DAY = 1.13
GUARD = 0.10                     # hedge identity guard: |hedge / multiplier / oracle - 1| < 10% at entry


def ms(s: str) -> int:
    s = s.rstrip("Z")
    if "." in s:
        a, b = s.split(".", 1)
        s = f"{a}.{b[:6]}"
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp() * 1000)


def iso(t: int) -> str:
    return datetime.fromtimestamp(t / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url: str, tries: int = 4) -> tuple[int, bytes]:
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "quant-lab-research/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                time.sleep(5 * (k + 1))
                continue
            return e.code, b""
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if k < tries - 1:
                time.sleep(3 * (k + 1))
                continue
            return 0, b""
    return 0, b""


def log(url: str, status: int, body: bytes) -> None:
    with open(DATA / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps({"url": url, "utc": utc_now(), "status": status, "bytes": len(body),
                            "sha256": hashlib.sha256(body).hexdigest()}) + "\n")


def window(r: dict) -> tuple[int, int]:
    frm = ms(r["submit_utc"]) // H * H - PRE_DAYS * D
    to = min(ms(r["voting_end_utc"]) // H * H + POST_DAYS * D, CUT_MS - H)
    return frm, to


def load_events() -> list[dict]:
    return list(csv.DictReader(open(DATA / "events.csv")))


# ---- events (static governance facts) ----

def events(_a) -> None:
    props = {}
    for f in sorted(RAW.glob("gov_proposals*.json")):
        for p in json.loads(f.read_text())["proposals"]:
            props[p["id"]] = p
    pool = {r["symbol"] for r in csv.DictReader(open(POOL / "dydx" / "contracts.csv"))}
    rows, notes = [], []
    for pid in sorted(props, key=int):
        p = props[pid]
        fs = [m for m in p["messages"] if m["@type"].endswith("MsgUpdateClobPair")
              and m.get("clob_pair", {}).get("status") == "STATUS_FINAL_SETTLEMENT"]
        if not fs or p["status"] != "PROPOSAL_STATUS_PASSED" or ms(p["voting_end_time"]) >= CUT_MS:
            continue
        mm = []
        for m in p["messages"]:
            if m["@type"].endswith("MsgUpdateMarkets"):
                for u in m.get("update_markets", []):
                    cp = u["ticker"]["currency_pair"]
                    mm.append(f'{cp["Base"].split(",")[0]}-{cp["Quote"]}')
        mm = list(dict.fromkeys(mm))
        tt = list(dict.fromkeys(re.findall(r"\b([A-Z0-9]{1,20}-USD)\b", p["title"] + " " + p.get("summary", ""))))
        if len(mm) >= len(fs):
            tickers, src = mm, "market_map"
        else:
            tickers, src = list(dict.fromkeys(mm + tt)), "market_map+text"
        if len(tickers) != len(fs):
            notes.append(f"proposal {pid}: {len(fs)} clob pairs, {len(tickers)} tickers ({src})")
        for t in tickers:
            rows.append({"pid": pid, "submit_utc": p["submit_time"], "voting_end_utc": p["voting_end_time"],
                         "expedited": p.get("expedited", False), "n_clob": len(fs), "ticker": t,
                         "ticker_source": src, "in_pool_list": t in pool, "title": p["title"][:120]})
    with open(DATA / "events.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len({r['pid'] for r in rows})} proposals, {len(rows)} (proposal, market) rows; "
          f"not in the 2026-12-21 pool list: {sum(r['in_pool_list'] is False for r in rows)}")
    for n in notes:
        print(" ", n)


# ---- fetch (bounded market data) ----

def fetch(a) -> None:
    ev = load_events()
    if a.what == "dydx":
        for kind in ("candles", "funding"):
            (DATA / "dydx" / kind).mkdir(parents=True, exist_ok=True)
        for r in ev:
            frm, to = window(r)
            q = urllib.parse.quote(r["ticker"], safe="-")
            key = f'{r["pid"]}_{r["ticker"]}'
            for kind, url in (
                    ("candles", f"{DYDX}/candles/perpetualMarkets/{q}?resolution=1HOUR&fromISO={iso(frm)}"
                                f"&toISO={iso(to)}&limit=1000"),
                    ("funding", f"{DYDX}/historicalFunding/{q}?effectiveBeforeOrAt={iso(to)}&limit=1000")):
                f = DATA / "dydx" / kind / f"{key}.json"
                if f.exists() or f.with_suffix(".missing").exists():
                    continue
                status, body = get(url)
                log(url, status, body)
                if status == 200:
                    f.write_bytes(body)
                else:
                    f.with_suffix(".missing").write_text(str(status))
                time.sleep(PAUSE)
    else:
        (DATA / "binance").mkdir(parents=True, exist_ok=True)
        bn = {r["symbol"] for r in csv.DictReader(open(POOL / "binance" / "contracts.csv"))}
        need: dict = {}
        for r in ev:
            cands = [s for s, _ in wd.binance_candidates(r["ticker"].rsplit("-", 1)[0]) if s in bn]
            if not cands:
                continue
            frm, to = window(r)
            t = datetime.fromtimestamp(frm / 1000, tz=timezone.utc)
            end = datetime.fromtimestamp(to / 1000, tz=timezone.utc)
            months = set()
            while (t.year, t.month) <= (end.year, end.month):
                months.add(f"{t.year}-{t.month:02d}")
                t = datetime(t.year + (t.month == 12), t.month % 12 + 1, 1, tzinfo=timezone.utc)
            need.setdefault(cands[0], set()).update(months)
        for sym in sorted(need):
            for mth in sorted(need[sym]):
                f = DATA / "binance" / f"{sym}-1h-{mth}.zip"
                if f.exists() or f.with_suffix(".missing").exists():
                    continue
                url = f"{BVISION}/{sym}/1h/{sym}-1h-{mth}.zip"
                status, body = get(url)
                log(url, status, body)
                if status == 200:
                    f.write_bytes(body)
                else:
                    f.with_suffix(".missing").write_text(str(status))
                time.sleep(PAUSE)


# ---- readers (cut at read time) ----

def read_candles(key: str) -> dict:
    f = DATA / "dydx" / "candles" / f"{key}.json"
    if not f.exists():
        return {}
    out = {}
    for c in json.loads(f.read_text()).get("candles", []):
        t = ms(c["startedAt"])
        if t + H > CUT_MS:
            continue
        mid = c.get("orderbookMidPriceClose")
        out[t + H] = {"mid": float(mid) if mid not in (None, "") else None, "close": float(c["close"]),
                      "trades": int(c["trades"]), "usd_volume": float(c["usdVolume"]),
                      "oi": float(c["startingOpenInterest"])}
    return out                    # keyed by the hour at which the candle closes


def read_funding(key: str) -> list[tuple[int, float, float]]:
    f = DATA / "dydx" / "funding" / f"{key}.json"
    if not f.exists():
        return []
    rows = [(ms(x["effectiveAt"]), float(x["rate"]), float(x["price"]))
            for x in json.loads(f.read_text()).get("historicalFunding", [])]
    return sorted(r for r in rows if r[0] < CUT_MS)


def binance_symbol(base: str) -> tuple[str, float] | None:
    bn = {r["symbol"] for r in csv.DictReader(open(POOL / "binance" / "contracts.csv"))}
    for s, m in wd.binance_candidates(base):
        if s in bn:
            return s, m
    return None


def read_binance(sym: str) -> dict:
    out = {}
    for f in sorted((DATA / "binance").glob(f"{sym}-1h-*.zip")):
        with zipfile.ZipFile(f) as z:
            for name in z.namelist():
                for line in io.TextIOWrapper(z.open(name)):
                    p = line.strip().split(",")
                    if not p or not p[0].isdigit():
                        continue
                    t = int(p[0])
                    if t + H <= CUT_MS:
                        out[t + H] = float(p[4])      # close, keyed by the hour the kline closes
    return out


def read_binance_funding(sym: str) -> list[tuple[int, float]]:
    import pyarrow.parquet as pq
    f = POOL / "binance" / "funding" / f"{sym}.parquet"
    if not f.exists():
        return []
    t = pq.read_table(f, columns=["t", "rate"], filters=[("t", "<", CUT_MS)])
    return sorted(zip(t.column("t").to_pylist(), t.column("rate").to_pylist()))


# ---- power (counts only) ----

def power(_a) -> None:
    ev = load_events()
    cov = {"rows": len(ev), "with_W_mid_and_oracle": 0, "with_settlement_tick": 0, "with_binance_symbol": 0,
           "with_binance_klines": 0}
    good_p, good_day = set(), set()
    for r in ev:
        key = f'{r["pid"]}_{r["ticker"]}'
        s, e = ms(r["submit_utc"]), ms(r["voting_end_utc"])
        c, fu = read_candles(key), read_funding(key)
        orc = {t // H * H for t, _, _ in fu}
        w = [h for h, v in c.items() if s <= h < e and v["mid"] is not None and h in orc]
        if w:
            cov["with_W_mid_and_oracle"] += 1
            good_p.add(r["pid"])
            good_day.add(r["voting_end_utc"][:10])
        if any(t >= e for t, _, _ in fu):
            cov["with_settlement_tick"] += 1
        b = binance_symbol(r["ticker"].rsplit("-", 1)[0])
        if b:
            cov["with_binance_symbol"] += 1
            if list((DATA / "binance").glob(f"{b[0]}-1h-*.zip")):
                cov["with_binance_klines"] += 1
    n_m, n_p, n_d = cov["with_W_mid_and_oracle"], len(good_p), len(good_day)
    tab = {}
    for sigma in (40.0, 80.0, 160.0):
        tab[f"sigma_{int(sigma)}bp"] = {
            "mde80_by_market": round(pw.mde(sigma, n_m, alpha=0.025, sided=1), 1),
            "mde80_by_proposal": round(pw.mde(sigma, n_p, alpha=0.025, sided=1, df=n_p - 1), 1),
            "mde80_by_day": round(pw.mde(sigma, n_d, alpha=0.025, sided=1, df=n_d - 1), 1)}
    out = {"run_utc": utc_now(), "note": "counts only: no gap, price, funding or PnL statistic was computed",
           "proposals": len({r["pid"] for r in ev}), "coverage": cov, "proposals_with_W_data": n_p,
           "voting_end_days_with_W_data": n_d, "test": "one-sided 2.5%, 80% power, Student-t df = clusters - 1",
           "sigma_basis": "per-market net bp sd unknown before the freeze; 80 bp is CHANGELOG's assumption "
                          "(research/discovery/changelog_20261223_power.json), 40 and 160 bracket it",
           "mde80": tab, "cost_round_trip_bp": COST_RT}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


# ---- run (after the freeze) ----

def run(_a) -> None:
    from lab import prereg
    sha = prereg.verify(LANE / "PREREG.md")
    ev = load_events()
    res = LANE / "results"
    res.mkdir(exist_ok=True)
    mk, trades, oracle_hedge, check = [], [], [], []
    hourly_W = []
    for r in ev:
        key = f'{r["pid"]}_{r["ticker"]}'
        day = r["voting_end_utc"][:10]
        s, e = ms(r["submit_utc"]), ms(r["voting_end_utc"])
        c, fu = read_candles(key), read_funding(key)
        orc = {}
        for t, rate, px in fu:
            orc.setdefault(t // H * H, (rate, px))
        settle = next(((t, px) for t, _, px in fu if t >= e), None)
        last = fu[-1] if fu else None
        gW, gN, fW, fN, volN, series = [], [], [], [], [], []
        for h in sorted(c):
            v = c[h]
            if h in orc and v["mid"] is not None:
                g = wd.gap_bp(v["mid"], orc[h][1])
                if s <= h < e:
                    gW.append(g)
                    series.append((h, g))
                    hourly_W.append({"key": key, "day": day, "h_to_settle": (e - h) / H, "gap": g})
                elif s - 14 * D <= h < s - 7 * D:
                    gN.append(g)
            if s - 14 * D <= h < s - 7 * D:
                volN.append(v["usd_volume"])
        for h, (rate, _) in orc.items():
            if s <= h < e:
                fW.append(rate)
            elif s - 14 * D <= h < s - 7 * D:
                fN.append(rate)
        row = {"pid": r["pid"], "day": day, "ticker": r["ticker"], "W_hours": len(gW), "N_hours": len(gN),
               "gap_W": statistics.fmean(gW) if gW else None, "gap_N": statistics.fmean(gN) if gN else None,
               "absgap_W": statistics.fmean(abs(x) for x in gW) if gW else None,
               "absgap_N": statistics.fmean(abs(x) for x in gN) if gN else None,
               "fund_W_bp_h": 1e4 * statistics.fmean(fW) if fW else None,
               "fund_N_bp_h": 1e4 * statistics.fmean(fN) if fN else None,
               "vol_N_med": statistics.median(volN) if volN else None,
               "settle_px": settle[1] if settle else None,
               "frozen_after": (last[2] == settle[1]) if (settle and last) else None, "series": series}
        mk.append(row)
        if not settle or not gW:
            continue
        b = binance_symbol(r["ticker"].rsplit("-", 1)[0])
        bk = read_binance(b[0]) if b else {}
        bf = read_binance_funding(b[0]) if b else []
        exit_h = -(-settle[0] // H) * H
        for k, cost in COST_RT.items():
            for h, g in series:
                v = c[h]
                if abs(g) <= cost + BUFFER_BP or v["trades"] <= 0 or h > e - H:
                    continue
                d = -1 if g > 0 else 1
                o_h = orc[h][1]
                fd = sum(rate for t, rate, _ in fu if h < t <= settle[0])
                hold = (settle[0] - h) / D
                oh = wd.trade_bp(d, v["mid"], settle[1], o_h, settle[1], fd, 0.0, cost)
                oracle_hedge.append({"k": k, "key": key, "day": day, "hold_days": hold, **oh})
                if b and h in bk and exit_h in bk and abs(bk[h] / b[1] / o_h - 1) < GUARD:
                    fb = sum(rate for t, rate in bf if h < t <= exit_h)
                    tr = wd.trade_bp(d, v["mid"], settle[1], bk[h], bk[exit_h], fd, fb, cost)
                    trades.append({"k": k, "key": key, "pid": r["pid"], "day": day, "entry_utc": iso(h),
                                   "settle_utc": iso(settle[0]), "dir": d, "gap_entry": g, "hold_days": hold,
                                   "oi_usd": v["oi"] * o_h, "usd_volume_h": v["usd_volume"],
                                   "hedge": b[0], **tr})
                    check.append(abs(bk[h] / b[1] / o_h - 1) * 1e4)
                break                  # first qualifying hour only
    out = {"prereg_sha256": sha, "run_utc": utc_now(), "markets": len(mk)}
    # T1
    m1 = [x for x in mk if x["gap_W"] is not None]
    out["T1"] = {"markets_with_W": len(m1),
                 "mean_gap_W_by_day": wd.cluster_mean([x["gap_W"] for x in m1], [x["day"] for x in m1]),
                 "mean_gap_W_by_proposal": wd.cluster_mean([x["gap_W"] for x in m1], [x["pid"] for x in m1]),
                 "share_markets_negative": sum(x["gap_W"] < 0 for x in m1) / len(m1) if m1 else None,
                 "mean_absgap_W_by_day": wd.cluster_mean([x["absgap_W"] for x in m1], [x["day"] for x in m1])}
    both = [x for x in m1 if x["gap_N"] is not None]
    out["T1"]["W_minus_N_by_day"] = wd.cluster_mean([x["gap_W"] - x["gap_N"] for x in both], [x["day"] for x in both])
    out["T1"]["absW_minus_absN_by_day"] = wd.cluster_mean([x["absgap_W"] - x["absgap_N"] for x in both],
                                                          [x["day"] for x in both])
    buckets = {"0-24h": (0, 24), "24-48h": (24, 48), "48-72h": (48, 72), ">72h": (72, 1e9)}
    out["T1"]["by_time_to_settlement"] = {}
    for name, (lo, hi) in buckets.items():
        per = {}
        for x in hourly_W:
            if lo < x["h_to_settle"] <= hi:
                per.setdefault((x["key"], x["day"]), []).append(x["gap"])
        ks = list(per)
        out["T1"]["by_time_to_settlement"][name] = wd.cluster_mean([statistics.fmean(per[k]) for k in ks],
                                                                    [k[1] for k in ks])
    liq = sorted(x["vol_N_med"] for x in m1 if x["vol_N_med"] is not None)
    if len(liq) >= 3:
        cuts = (liq[len(liq) // 3], liq[2 * len(liq) // 3])
        out["T1"]["by_liquidity_tercile"] = {"cuts_usd_per_hour": cuts}
        for i, name in enumerate(("low", "mid", "high")):
            sel = [x for x in m1 if x["vol_N_med"] is not None
                   and (x["vol_N_med"] < cuts[0] if i == 0 else x["vol_N_med"] >= cuts[1] if i == 2
                        else cuts[0] <= x["vol_N_med"] < cuts[1])]
            out["T1"]["by_liquidity_tercile"][name] = wd.cluster_mean([x["gap_W"] for x in sel],
                                                                      [x["day"] for x in sel])
    out["T1"]["persistence_ar1_hourly"] = wd.ar1([x["series"] for x in m1])
    out["T1"]["settlement_oracle_frozen_share"] = (sum(bool(x["frozen_after"]) for x in mk if x["frozen_after"] is not None)
                                                   / max(1, sum(x["frozen_after"] is not None for x in mk)))
    # T2
    out["T2"] = {}
    for k in COST_RT:
        tk = [t for t in trades if t["k"] == k]
        ok = [t for t in oracle_hedge if t["k"] == k]
        exc = [t["net_bp"] - CASH_BP_DAY * t["hold_days"] for t in tk]
        out["T2"][f"{k}x"] = {
            "trades": len(tk), "clusters_day": len({t["day"] for t in tk}),
            "net_bp_by_day": wd.cluster_mean([t["net_bp"] for t in tk], [t["day"] for t in tk]),
            "net_bp_by_proposal": wd.cluster_mean([t["net_bp"] for t in tk], [t["pid"] for t in tk]),
            "excess_over_cash_bp_by_day": wd.cluster_mean(exc, [t["day"] for t in tk]),
            "net_bp_per_capital_day_ratio": (sum(t["net_bp"] for t in tk) / sum(t["hold_days"] for t in tk)
                                             if tk else None),
            "median_hold_days": statistics.median(t["hold_days"] for t in tk) if tk else None,
            "leg_bp_mean": statistics.fmean(t["leg_bp"] for t in tk) if tk else None,
            "hedge_bp_mean": statistics.fmean(t["hedge_bp"] for t in tk) if tk else None,
            "funding_bp_mean": statistics.fmean(t["funding_bp"] for t in tk) if tk else None,
            "oracle_hedge_upper_bound": {"trades": len(ok), "net_bp_by_day": wd.cluster_mean(
                [t["net_bp"] for t in ok], [t["day"] for t in ok])}}
    t2 = out["T2"]["2x"]
    e2, e3 = t2["excess_over_cash_bp_by_day"], out["T2"]["3x"]["excess_over_cash_bp_by_day"]
    if t2["clusters_day"] < 10:
        out["T2"]["verdict"] = "INCONCLUSIVE (fewer than 10 day clusters at 2x)"
    elif e2["mean"] > 0 and e2["t"] >= 1.96 and e3["mean"] > 0:
        out["T2"]["verdict"] = "PASS"
    else:
        out["T2"]["verdict"] = "FAIL"
    out["T2"]["hedge_vs_oracle_abs_bp_at_entry"] = (
        {"n": len(check), "median": statistics.median(check), "p90": sorted(check)[int(0.9 * (len(check) - 1))]}
        if check else None)
    # T3
    f3 = [x for x in mk if x["fund_W_bp_h"] is not None and x["fund_N_bp_h"] is not None]
    out["T3"] = {"markets": len(f3),
                 "W_minus_N_bp_per_hour_by_day": wd.cluster_mean([x["fund_W_bp_h"] - x["fund_N_bp_h"] for x in f3],
                                                                [x["day"] for x in f3]),
                 "absW_minus_absN_bp_per_hour_by_day": wd.cluster_mean(
                     [abs(x["fund_W_bp_h"]) - abs(x["fund_N_bp_h"]) for x in f3], [x["day"] for x in f3]),
                 "mean_W_bp_per_hour": statistics.fmean(x["fund_W_bp_h"] for x in f3) if f3 else None,
                 "mean_N_bp_per_hour": statistics.fmean(x["fund_N_bp_h"] for x in f3) if f3 else None}
    # capacity at 2x entries: stake cap = min(10% of the entry hour's USD volume, 5% of open interest in USD)
    t2t = [t for t in trades if t["k"] == 2]
    caps = sorted(min(0.10 * t["usd_volume_h"], 0.05 * t["oi_usd"]) for t in t2t)
    out["capacity_2x"] = ({"trades": len(caps), "cap_usd_median": statistics.median(caps),
                           "cap_usd_p75": caps[int(0.75 * (len(caps) - 1))],
                           "share_cap_ge_2300usd": sum(c >= 2300 for c in caps) / len(caps),
                           "share_cap_ge_58000usd": sum(c >= 58000 for c in caps) / len(caps),
                           "oi_usd_median": statistics.median(t["oi_usd"] for t in t2t),
                           "usd_volume_h_median": statistics.median(t["usd_volume_h"] for t in t2t)} if caps else None)
    out["trials"] = 4 + 1 + 3 + 4 + 2 + 3 * 2 + 2     # T1 (4 tests + persistence), buckets, terciles, W-N, T2, T3
    for x in mk:
        x.pop("series")
    with open(res / "markets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(mk[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(mk)
    if trades:
        with open(res / "trades.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(trades[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(trades)
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))


def provenance(_a) -> None:
    files = sorted(p for p in DATA.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(p.relative_to(DATA).as_posix().encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    rec = {"folder": "data/wind_down_20261223", "unit": "WINDDOWN (Kiro wave 10), lane x_winddown_v1, R876",
           "script": "scripts/winddown.py (events, fetch dydx, fetch binance)", "recorded_utc": utc_now(),
           "cut": "every request ends before 2026-10-01; rows cut again at read time",
           "sources": {
               "gov": "https://dydx-rest.publicnode.com/cosmos/gov/v1/proposals?pagination.reverse=true&"
                      "pagination.limit=200 (offsets 0 and 200; raw/gov_proposals*.json; static facts)",
               "candles": f"{DYDX}/candles/perpetualMarkets/<TICKER>?resolution=1HOUR&fromISO&toISO&limit=1000",
               "funding": f"{DYDX}/historicalFunding/<TICKER>?effectiveBeforeOrAt&limit=1000 (rate, oracle price)",
               "binance": f"{BVISION}/<SYM>/1h/<SYM>-1h-<YYYY-MM>.zip (months <= 2026-09)",
               "fees": "https://dydx-rest.publicnode.com/dydxprotocol/v4/feetiers/perpetual_fee_params (raw/)"},
           "fetch_log": "fetch_log.jsonl (url, utc, status, bytes, sha256 per request)",
           "files": len(files), "bytes": sum(p.stat().st_size for p in files), "combined_sha256": h.hexdigest()}
    (ROOT / "docs" / "provenance" / "wind_down_20261223.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("events").set_defaults(fn=events)
    f = sub.add_parser("fetch")
    f.add_argument("what", choices=["dydx", "binance"])
    f.set_defaults(fn=fetch)
    sub.add_parser("power").set_defaults(fn=power)
    sub.add_parser("run").set_defaults(fn=run)
    sub.add_parser("provenance").set_defaults(fn=provenance)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
