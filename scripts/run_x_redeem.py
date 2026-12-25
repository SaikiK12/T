#!/usr/bin/env python
"""R942 x_redeem_v1 gate-0 read (REDEEMLANE): the patient buy-and-redeem book, 2022-05-01..2026-09-30.

    .venv/bin/python scripts/run_x_redeem.py gate0

Verifies the frozen PREREG (experiments/x_redeem_v1/PREREG.md) and every pinned input sha256, then claims the
one-shot marker results/.read_started (atomic) before it reads any quote. Writes results/gate0.json,
results/trades_primary.csv and results/panel_10eth.csv. Every rule is the PREREG's; lab/redeemlane.py holds the
money formulas (tests/test_redeemlane.py). The panel builder is shared with the forward read
(scripts/x_redeem_fwd.py), which calls `build_panel` on its own folder.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import redeemlane as rl  # noqa: E402

LANE = ROOT / "experiments/x_redeem_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
OLD = ROOT / "data/redeem_20261224"
EXT = ROOT / "data/redeem_ext_20261225"
CUT = "2026-10-01"
CUT_MS = 1790812800000
HL_FROM_MS = 1683849600000      # 2023-05-12T00:00Z: Hyperliquid ETH perp; Binance USD-M ETHUSDT before
FUND_FROM_MS = 1648771200000    # 2022-04-01T00:00Z: no 2020 row
TOKENS = ["stETH", "wstETH", "rETH", "cbETH", "ETHx", "osETH", "weETH", "ezETH", "rsETH", "pufETH", "rswETH", "mETH"]
NO_PATH = {"cbETH", "osETH", "pufETH"}
PAUSE_FLAGS = {"stETH": ["lido_wq_isPaused", "steth_isStopped"], "wstETH": ["lido_wq_isPaused", "steth_isStopped"],
               "ETHx": ["stader_uwm_paused"], "weETH": ["etherfi_lp_paused", "etherfi_wrnft_paused"],
               "ezETH": ["renzo_wq_paused"], "rsETH": ["kelp_wm_paused", "rseth_paused"],
               "rswETH": ["swell_acm_withdrawalsPaused"], "mETH": ["mantle_unstake_paused"], "rETH": []}
SIZES = (1.0, 10.0, 100.0)
COSTS = (1.0, 2.0, 3.0)
PRIMARY = (10.0, 2.0)
T3_DECISIVE = ["rETH", "ETHx", "ezETH", "rsETH", "rswETH", "mETH"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pinned() -> dict[str, str]:
    """The PREREG's data table: | path | sha256 |."""
    out = {}
    for line in PREREG.read_text().splitlines():
        m = re.match(r"^\| ([^| ]+) \| ([0-9a-f]{64}) \|$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def check_pins(pins: dict[str, str]) -> None:
    bad = [p for p, h in pins.items() if sha(ROOT / p) != h]
    if bad:
        raise SystemExit(f"pinned inputs changed: {bad}")


def ordinal(d: str) -> int:
    return dt.date.fromisoformat(d).toordinal()


def iso(o: int) -> str:
    return dt.date.fromordinal(o).isoformat()


def is_ok(v: str) -> bool:
    return str(v).strip().lower() in ("1", "true")


def utc_ts(s: str) -> int:
    s = s.strip().replace("Z", "")
    if len(s) == 10:
        s += "T00:00:00"
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())


# ------------------------------------------------------------------ loaders (all bounded at read time)
def load_blocks(folder: Path, lo: str, hi: str) -> dict[str, tuple[int, int]]:
    out = {}
    for r in csv.DictReader(open(folder / "blocks.csv")):
        if lo <= r["date"] <= hi:
            out[r["date"]] = (int(r["block"]), int(r["ts"]))
    return out


def load_selection(path: Path) -> dict[tuple[str, str], set]:
    sel = json.load(open(path))["selection"]
    return {(s["period"], s["token"]): set(s["pools"]) for s in sel}


def load_quotes(paths: list[tuple[Path, dict]], retry: Path | None, days: set[str]) -> dict:
    """best[(date, token, side)] = (amount_in, amount_out) maximising out/in among the selected pools, ok rows only.
    A retry row replaces the row it retries (same date, token, pool, side)."""
    rows = {}
    for path, sel in paths:
        for r in csv.DictReader(open(path)):
            if r["date"] not in days:
                continue
            if r["pool_key"] not in sel.get((r["period"], r["token"]), ()):
                continue
            rows[(r["date"], r["token"], r["pool_key"], r["side"])] = r
    if retry is not None and retry.exists():
        sels = [sel for _p, sel in paths]
        for r in csv.DictReader(open(retry)):
            key = (r["date"], r["token"], r["pool_key"], r["side"])
            in_sel = any(r["pool_key"] in sel.get((r["period"], r["token"]), ()) for sel in sels)
            if r["date"] in days and (key in rows or in_sel):     # a no-response token-day has no row to replace
                rows[key] = r
    best = {}
    for (d, tok, _pool, side), r in rows.items():
        if not is_ok(r["ok"]):
            continue
        try:
            a_in, a_out = int(r["amount_in_raw"]) / 1e18, int(r["amount_out_raw"]) / 1e18
        except ValueError:
            continue
        if a_in <= 0 or a_out <= 0:
            continue
        k = (d, tok, side)
        if k not in best or a_out / a_in > best[k][1] / best[k][0]:
            best[k] = (a_in, a_out)
    return best


def load_rates(paths: list[Path], days: set[str]) -> dict[tuple[str, str], float]:
    """R by (date, token): later files override earlier ones; ok rows only; stETH = 1."""
    out = {}
    for p in paths:
        if not p.exists():
            continue
        for r in csv.DictReader(open(p)):
            if r["date"] in days and is_ok(r["ok"]) and r["redeem_value_eth"]:
                out[(r["date"], r["token"])] = float(r["redeem_value_eth"])
    for d in days:
        out[(d, "stETH")] = 1.0
    return out


def load_coverage(path: Path) -> dict[str, list[tuple[str, bool]]]:
    cov: dict[str, list[tuple[str, bool]]] = {}
    for r in csv.DictReader(open(path)):
        v = r["share_low"] if r["share_low"] != "" else r["old_share"]
        okq = r["status"].startswith("ok") and v != "" and float(v) >= 0.8
        cov.setdefault(r["token"], []).append((r["period"], okq))
    for t in cov:
        cov[t].sort()
    return cov


def covered(cov: dict, token: str, day: str) -> bool:
    best = None
    for p, okq in cov.get(token, []):
        if p <= day:
            best = okq
    return bool(best)


def load_state(path: Path, days: set[str]) -> dict[str, dict]:
    return {r["date"]: r for r in csv.DictReader(open(path)) if r["date"] in days}


def load_enabled(path: Path) -> dict[str, int]:
    out = {}
    for r in csv.DictReader(open(path)):
        if r["item"] == "withdrawals_enabled" and r["verification"] in ("verified_onchain", "verified_doc") \
                and r["start"]:
            out[r["token"]] = utc_ts(r["start"])
    return out


def load_queue(path: Path, hi: str) -> dict[str, float]:
    out = {}
    for r in csv.DictReader(open(path)):
        if r["date"] < hi and r["exit_wait"] != "":
            out[r["date"]] = float(r["exit_wait"])
    return out


def load_gas(path: Path, hi: str) -> dict[str, float]:
    out = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["chain"] == "ethereum" and r["date"] < hi and r["median_eth"]:
                out[r["date"]] = float(r["median_eth"])
    return out


def load_funding(lo_ms: int, hi_ms: int) -> dict[int, float]:
    """Hourly funding rate (per hour) received by a short: Hyperliquid ETH from 2023-05-12, Binance ETHUSDT
    before. pyarrow filters on hour and settle_ms (never load-then-drop)."""
    import pyarrow.dataset as ds
    d = ds.dataset(str(ROOT / "data/allvenue_funding/panel_funding_hourly.parquet"))
    out = {}
    for venue, sym, lo, hi in (("binance", "ETHUSDT", lo_ms, min(hi_ms, HL_FROM_MS)),
                               ("hyperliquid", "ETH", max(lo_ms, HL_FROM_MS), hi_ms)):
        if lo >= hi:
            continue
        f = ((ds.field("venue") == venue) & (ds.field("symbol") == sym) & (ds.field("hour") >= lo)
             & (ds.field("hour") < hi) & (ds.field("hour") < CUT_MS) & (ds.field("settle_ms") < CUT_MS))
        t = d.to_table(filter=f, columns=["hour", "rate_per_hour"])
        for h, v in zip(t.column("hour").to_pylist(), t.column("rate_per_hour").to_pylist()):
            if v is not None:
                out[int(h)] = float(v)
    return out


def load_eth_close(lo: str, hi: str) -> dict[str, float]:
    import pyarrow.dataset as ds
    lo_ms = utc_ts(lo) * 1000
    hi_ms = utc_ts(hi) * 1000
    t = ds.dataset(str(ROOT / "data/klines_1h/ETHUSDT.parquet")).to_table(
        filter=(ds.field("t") >= lo_ms) & (ds.field("t") < hi_ms), columns=["t", "close"])
    out = {}
    for ms, c in sorted(zip(t.column("t").to_pylist(), t.column("close").to_pylist())):
        out[dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date().isoformat()] = float(c)   # last bar
    return out


# ------------------------------------------------------------------ the frozen rules
def wait_days(tok: str, day: str, ts: int, st: dict, queue: dict) -> float | None:
    prev = iso(ordinal(day) - 1)
    lq = rl.lido_wait(queue[prev]) if prev in queue else None
    esc = rl.escrow_days(ts)

    def num(k):
        v = st.get(k, "")
        return float(v) if v not in ("", None) else None
    if tok in ("stETH", "wstETH"):
        return lq
    if tok == "mETH":
        b = num("mantle_urm_blocksToFinalize")
        return None if lq is None or b is None else lq + b * 12 / 86400
    if tok == "ETHx":
        return 10.0
    if tok == "rETH":
        return 0.0
    if tok == "ezETH":
        c = num("renzo_wq_coolDownPeriod_s")
        return None if c is None else c / 86400 + esc
    if tok == "rsETH":
        b = num("kelp_wm_withdrawalDelayBlocks")
        return None if b is None else b * 12 / 86400 + esc
    if tok in ("weETH", "rswETH"):
        return None if lq is None else lq + esc
    return None


def paused_on(tok: str, st: dict | None) -> bool:
    if st is None:
        return True
    for k in PAUSE_FLAGS.get(tok, []):
        v = st.get(k, "")
        if v in ("", None) or is_ok(v):
            return True
    return False


def redeemable(tok: str, day: str, ts: int, st: dict | None, enabled: dict, payout_eth: float) -> bool:
    if tok in NO_PATH or tok not in enabled or ts <= enabled[tok]:
        return False
    if paused_on(tok, st):
        return False
    if tok == "rETH":
        v = (st or {}).get("reth_totalCollateral", "")
        return v not in ("", None) and int(v) >= int(payout_eth * 1e18)
    return True


def build_panel(blocks, best, rates, state, enabled, queue, gas, cov, last_day: str) -> list[dict]:
    """One row per token-day with a quote: d at 1/10/100 ETH, the sell discount, W, g, redeemability, coverage."""
    panel = []
    last_o = ordinal(last_day)
    for day in sorted(blocks):
        blk, ts = blocks[day]
        st = state.get(day)
        prev = iso(ordinal(day) - 1)
        for tok in TOKENS:
            r = rates.get((day, tok))
            if r is None:
                continue
            row = {"date": day, "token": tok, "rate": r, "block": blk}
            any_q = False
            for s in SIZES:
                q = best.get((day, tok, f"buy{int(s)}"))
                row[f"q{int(s)}"] = q[1] if q else None
                row[f"d{int(s)}"] = rl.discount_bp(q[1], r, q[0]) if q else None
                any_q = any_q or q is not None
            sq = best.get((day, tok, "sell10"))
            row["sd10"] = rl.sell_discount_bp(sq[1], sq[0], r) if sq else None
            if not any_q:
                continue
            w = wait_days(tok, day, ts, st or {}, queue)
            row["W"] = w
            row["gas_eth"] = gas.get(prev)
            row["covered"] = covered(cov, tok, day)
            row["paused"] = paused_on(tok, st) if tok != "rETH" else False
            q10 = row["q10"] or 0.0
            row["redeemable10"] = redeemable(tok, day, ts, st, enabled, q10 * r)
            row["redeemable1"] = redeemable(tok, day, ts, st, enabled, (row["q1"] or 0.0) * r)
            row["redeemable100"] = redeemable(tok, day, ts, st, enabled, (row["q100"] or 0.0) * r)
            row["feasible"] = (w is not None and ordinal(day) + max(1, math.ceil(w - 1e-9)) + rl.BUFFER_DAYS
                               <= last_o)
            row["ts"] = ts
            panel.append(row)
    return panel


def candidates(panel, s: float, c: float, cover_only: bool, tokens=None, w_extra: float = 0.0):
    out: dict[int, list] = {}
    for row in panel:
        if tokens is not None and row["token"] not in tokens:
            continue
        d = row.get(f"d{int(s)}")
        if d is None or row["W"] is None or row["gas_eth"] is None or not row["feasible"]:
            continue
        if not row[f"redeemable{int(s)}"] or (cover_only and not row["covered"]):
            continue
        g = rl.gas_bp(row["gas_eth"], s)
        k = rl.threshold_bp(row["W"], g, c)
        if d >= k:
            o = ordinal(row["date"])
            out.setdefault(o, []).append(rl.Candidate(o, row["token"], d, k, row["W"] + w_extra,
                                                      row[f"q{int(s)}"], row["rate"], g, {"ts": row["ts"]}))
    return out


class World:
    """Pauses and rates by day index for the claim rule and the payout."""

    def __init__(self, panel, state, rates, last_day: str):
        self.state = {ordinal(d): v for d, v in state.items()}
        self.rates = {}
        for (d, t), r in rates.items():
            self.rates.setdefault(t, {})[ordinal(d)] = r
        self.last = ordinal(last_day)

    def paused(self, tok):
        if tok == "rETH":
            return lambda u: False
        return lambda u: paused_on(tok, self.state.get(u)) if u <= self.last else False

    def rate_at(self, tok, day):
        series = self.rates.get(tok, {})
        u = min(day, self.last)
        while u not in series and u > min(series, default=u):
            u -= 1
        return series.get(u, float("nan"))


def book(panel, world, s, c, cover_only, tokens=None, w_extra=0.0, haircut_of=None):
    cands = candidates(panel, s, c, cover_only, tokens, w_extra)
    trades = rl.run_book(cands, s, c, lambda cd: rl.claim_day(cd.day, cd.w, world.paused(cd.token)),
                         world.rate_at, haircut_of)
    eps = rl.episodes(list(cands))
    for tr in trades:
        tr.episode = eps.get(tr.entry, -1)
    return cands, trades, eps


def summarize(trades, eps, s, years, seed=20261225, draws=10_000):
    x = [t.x for t in trades]
    boot = rl.cluster_bootstrap(x, [t.episode for t in trades], draws=draws, seed=seed)
    v = rl.added_value_pct(x, s, years)
    n_ep = len(set(eps.values()))
    return {"trades": len(x), "episodes": n_ep, "episodes_with_trades": boot["clusters"], "mean_x_bp": boot["mean"],
            "ci95": [boot["lo"], boot["hi"]], "V_pct_yr": v, "V_after_tax_pct_yr": rl.after_tax(v),
            "book_total_after_tax_pct_yr": (rl.CASH_YR_PCT + v) * (1 - rl.TAX),
            "days_locked": sum(t.claim - t.entry for t in trades),
            "verdict": rl.verdict(boot, rl.after_tax(v), n_ep)}


def funding_bp(fund: dict, entry: int, claim: int) -> float:
    lo = utc_ts(iso(entry)) * 1000
    hi = utc_ts(iso(claim)) * 1000
    return rl.BP * sum(fund.get(h, 0.0) for h in range(lo, hi, 3600000))


def vol_terciles(close: dict[str, float], days: list[str]) -> dict[str, int]:
    """ETH trailing 30-day realised volatility (daily log returns of days < t), terciles over `days`."""
    keys = sorted(close)
    lr = {keys[i]: math.log(close[keys[i]] / close[keys[i - 1]]) for i in range(1, len(keys))}
    vol = {}
    for d in days:
        o = ordinal(d)
        xs = [lr[iso(o - j)] for j in range(1, 31) if iso(o - j) in lr]
        if len(xs) >= 20:
            m = sum(xs) / len(xs)
            vol[d] = math.sqrt(sum((v - m) ** 2 for v in xs) / (len(xs) - 1)) * math.sqrt(365)
    srt = sorted(vol.values())
    if not srt:
        return {}
    c1, c2 = srt[len(srt) // 3], srt[2 * len(srt) // 3]
    return {d: (0 if v < c1 else 1 if v < c2 else 2) for d, v in vol.items()}


def depth_by_period(paths) -> dict[tuple[str, str], float]:
    """ETH-eq of the token-period's ranked quoted pools (selected rank in pool_rank.csv; selected ext pools)."""
    dep: dict[tuple[str, str], float] = {}
    old_rank, ext_rank, sel_ext = paths
    for r in csv.DictReader(open(old_rank)):
        if r["selected_rank"] not in ("", None):
            dep[(r["period"], r["token"])] = dep.get((r["period"], r["token"]), 0.0) + float(r["eth_eq"] or 0)
    for r in csv.DictReader(open(ext_rank)):
        if r["pool_key"] in sel_ext.get((r["period"], r["token"]), ()) and r["eth_eq"] not in ("", None):
            dep[(r["period"], r["token"])] = dep.get((r["period"], r["token"]), 0.0) + float(r["eth_eq"])
    return dep


def period_of(periods: list[str], day: str) -> str | None:
    best = None
    for p in periods:
        if p <= day:
            best = p
    return best


# ------------------------------------------------------------------ gate 0
def gate0():
    digest = prereg.verify(PREREG)
    pins = pinned()
    check_pins(pins)
    RES.mkdir(parents=True, exist_ok=True)
    marker = RES / ".read_started"
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise SystemExit(f"{marker} exists: the gate-0 read already ran (one shot)")
    started = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.write(fd, started.encode())
    os.close(fd)

    lo, hi = "2022-05-01", "2026-09-30"
    blocks = load_blocks(OLD, lo, hi)
    days = set(blocks)
    sel_old = load_selection(OLD / "selection.json")
    sel_ext = load_selection(EXT / "selection_ext.json")
    best = load_quotes([(OLD / "quotes.csv", sel_old), (EXT / "quotes_ext.csv", sel_ext)],
                       EXT / "quotes_retry.csv", days)
    rates = load_rates([OLD / "rates_all.csv", OLD / "rates.csv", EXT / "rates_retry.csv"], days)
    state = load_state(EXT / "state_daily.csv", days)
    enabled = load_enabled(EXT / "redemption_paths_verified.csv")
    queue = load_queue(ROOT / "data/wait_price_20261223/queue.csv", CUT)
    gas = load_gas(ROOT / "data/gas_costs/gas.csv", CUT)
    cov = load_coverage(EXT / "coverage_ext.csv")
    panel = build_panel(blocks, best, rates, state, enabled, queue, gas, cov, hi)
    world = World(panel, state, rates, hi)
    years = len(blocks) / 365.25
    out = {"rid": "R942", "lane": "x_redeem_v1", "prereg_sha256": digest, "read_started_utc": started,
           "window": [lo, hi], "days": len(blocks), "years": years,
           "code_sha256": {p: sha(ROOT / p) for p in ("lab/redeemlane.py", "scripts/run_x_redeem.py",
                                                      "tests/test_redeemlane.py")},
           "inputs_sha256": pins, "panel_token_days": len(panel)}
    # T1 and the size x cost x coverage grid (B1)
    grid = {}
    keep = {}
    for s in SIZES:
        for c in COSTS:
            for cover in (True, False):
                cands, trades, eps = book(panel, world, s, c, cover)
                key = f"s{int(s)}_c{int(c)}_{'decisive' if cover else 'allcov'}"
                grid[key] = summarize(trades, eps, s, years)
                keep[key] = (cands, trades, eps)
    out["grid_B1"] = grid
    pk = "s10_c2_decisive"
    t1 = dict(grid[pk])
    t1["episodes_allcov"] = grid["s10_c2_allcov"]["episodes"]
    out["T1"] = t1
    cands, trades, eps = keep[pk]
    # labels on the primary book
    fund = load_funding(FUND_FROM_MS, CUT_MS)
    b2 = []
    for tr in trades:
        f = funding_bp(fund, tr.entry, tr.claim)
        tr.extra["funding_bp"] = f
        tr.extra["x_b2"] = rl.excess_b2_bp(tr.x, f, PRIMARY[1], tr.claim - tr.entry)
        b2.append(tr.extra["x_b2"])
    out["B2"] = {"mean_x2_bp": sum(b2) / len(b2) if b2 else None,
                 "mean_funding_bp": (sum(t.extra["funding_bp"] for t in trades) / len(trades)) if trades else None,
                 "mean_discount_part_bp": (sum(t.x for t in trades) / len(trades)) if trades else None,
                 "perp_cost_bp": PRIMARY[1] * 2 * rl.PERP_SIDE_BP,
                 "V_pct_yr": rl.added_value_pct(b2, 10.0, years) if b2 else 0.0,
                 "note": "per trade: X2 = X + F - c 2 x 4.5 - 0.5 h D; funding F apart from the discount X (L2)"}
    # W + 5 realised
    _c5, tr5, ep5 = book(panel, world, 10.0, 2.0, True, w_extra=rl.BUFFER_DAYS)
    out["W_plus_5"] = summarize(tr5, ep5, 10.0, years)
    # rsETH no-make-whole stress, on both coverage sets (rsETH is rarely in the decisive set)
    exploit_day = ordinal("2026-04-18")

    def stress(tr):
        return rl.RSETH_STRESS_LOSS if tr.token == "rsETH" and tr.entry <= exploit_day < tr.claim else 0.0
    for cover in (True, False):
        _cs, trs, eps_s = book(panel, world, 10.0, 2.0, cover, haircut_of=stress)
        out[f"rsETH_stress_{'decisive' if cover else 'allcov'}"] = dict(
            summarize(trs, eps_s, 10.0, years),
            rsETH_open_at_exploit=sum(1 for t in trs if t.token == "rsETH" and t.entry <= exploit_day < t.claim))
    # SELLBACK
    sd = {(ordinal(r["date"]), r["token"]): r for r in panel}
    xs = []
    for tr in trades:
        x_sb = tr.x
        for u in range(tr.entry + 1, tr.claim):
            r = sd.get((u, tr.token))
            if r is None or r["sd10"] is None or r["gas_eth"] is None:
                continue
            g_u = rl.gas_bp(r["gas_eth"], 10.0)
            if r["sd10"] <= PRIMARY[1] * (g_u / 3 + 1):
                pay = tr.tokens * r["rate"] * (1 - r["sd10"] / rl.BP)
                x_sb = (rl.BP * (pay / 10.0 - 1) - PRIMARY[1] * (tr.g * 2 / 3 + 2 * rl.DEX_SLIP_BP)
                        - rl.H_BP_DAY * (u - tr.entry))
                tr.extra["sellback_day"] = iso(u)
                break
        tr.extra["x_sellback"] = x_sb
        xs.append(x_sb)
    out["SELLBACK"] = {"trades": len(xs), "sold_early": sum(1 for t in trades if "sellback_day" in t.extra),
                       "mean_x_bp": sum(xs) / len(xs) if xs else None,
                       "V_pct_yr": rl.added_value_pct(xs, 10.0, years) if xs else 0.0}
    # per token, per episode
    per_tok = {}
    for tr in trades:
        p = per_tok.setdefault(tr.token, {"trades": 0, "sum_x_bp": 0.0, "days": 0})
        p["trades"] += 1
        p["sum_x_bp"] += tr.x
        p["days"] += tr.claim - tr.entry
    for p in per_tok.values():
        p["mean_x_bp"] = p["sum_x_bp"] / p["trades"]
    out["per_token"] = per_tok
    per_ep = {}
    inv = {}
    for d, e in eps.items():
        inv.setdefault(e, []).append(d)
    for e, ds_ in sorted(inv.items()):
        trs = [t for t in trades if t.episode == e]
        per_ep[str(e)] = {"start": iso(min(ds_)), "end": iso(max(ds_)), "qualifying_days": len(ds_),
                          "trades": len(trs), "tokens": sorted({t.token for t in trs}),
                          "mean_x_bp": (sum(t.x for t in trs) / len(trs)) if trs else None,
                          "sum_x_eth": sum(t.x * 10.0 / rl.BP for t in trs)}
    out["per_episode"] = per_ep
    # depth curve on the primary book's qualifying token-days
    qd = [(iso(o), cd.token) for o, lst in cands.items() for cd in lst]
    pr = {(r["date"], r["token"]): r for r in panel}
    curve = {}
    for s in SIZES:
        v = sorted(pr[k][f"d{int(s)}"] for k in qd if pr[k][f"d{int(s)}"] is not None)
        curve[f"{int(s)}eth"] = {"n": len(v), "mean_bp": sum(v) / len(v) if v else None,
                                 "median_bp": v[len(v) // 2] if v else None}
    out["depth_curve_qualifying"] = curve
    # Nagel: ETH realised-volatility terciles
    close = load_eth_close("2022-03-01", CUT)
    terc = vol_terciles(close, sorted(blocks))
    nag = {}
    for k in (0, 1, 2):
        trs = [t for t in trades if terc.get(iso(t.entry)) == k]
        nag[str(k)] = {"trades": len(trs), "mean_x_bp": (sum(t.x for t in trs) / len(trs)) if trs else None}
    out["nagel_vol_terciles"] = nag
    # K37: d10 on log(1 + depth) and W, redeemable token-days, Driscoll-Kraay (30 lags)
    dep = depth_by_period((OLD / "pool_rank.csv", EXT / "pool_rank_ext.csv", sel_ext))
    periods = {}
    for (p, t) in dep:
        periods.setdefault(t, []).append(p)
    for t in periods:
        periods[t].sort()
    k37 = {}
    for name, cover_only in (("decisive", True), ("allcov", False)):
        y, X, tt = [], [], []
        for r in panel:
            if r["d10"] is None or r["W"] is None or not r["redeemable10"] or (cover_only and not r["covered"]):
                continue
            p = period_of(periods.get(r["token"], []), r["date"])
            depth = dep.get((p, r["token"]), 0.0) if p else 0.0
            y.append(r["d10"])
            X.append([1.0, math.log1p(depth), r["W"]])
            tt.append(ordinal(r["date"]))
        k37[name] = rl.dk_ols(y, X, tt, 30) if len(y) > 10 else {"n": len(y)}
    out["K37"] = k37
    # ezETH 2024-04 hold-until-close (no withdrawals then)
    ez = []
    open_ez = []
    for r in sorted((r for r in panel if r["token"] == "ezETH" and "2024-04-01" <= r["date"] <= "2024-06-11"),
                    key=lambda z: z["date"]):
        o = ordinal(r["date"])
        g = rl.gas_bp(r["gas_eth"], 10.0) if r["gas_eth"] else None
        for tr in list(open_ez):
            if r["sd10"] is not None and g is not None and r["sd10"] <= PRIMARY[1] * (g / 3 + 1):
                pay = tr["q"] * r["rate"] * (1 - r["sd10"] / rl.BP)
                ez.append({"entry": tr["entry"], "exit": r["date"], "how": "sold",
                           "x_bp": rl.BP * (pay / 10 - 1) - PRIMARY[1] * (tr["g"] * 2 / 3 + 2) - rl.H_BP_DAY * (o - ordinal(tr["entry"]))})
                open_ez.remove(tr)
        if r["d10"] is None or g is None or len(open_ez) >= 2:
            continue
        if r["d10"] >= rl.threshold_bp(14.0, g, PRIMARY[1]):
            open_ez.append({"entry": r["date"], "q": r["q10"], "rate": r["rate"], "g": g})
    red_day = ordinal("2024-06-12")
    for tr in open_ez:
        cool = 1.0 + rl.escrow_days(utc_ts("2024-06-12"))
        cday = red_day + math.ceil(cool)
        pay = rl.payout_eth(tr["q"], tr["rate"], world.rate_at("ezETH", cday))
        ez.append({"entry": tr["entry"], "exit": iso(cday), "how": "redeemed from 2024-06-12",
                   "x_bp": rl.excess_b1_bp(pay, 10.0, tr["g"], PRIMARY[1], cday - ordinal(tr["entry"]))})
    out["ezETH_2024_hold"] = {"trades": ez, "mean_x_bp": (sum(t["x_bp"] for t in ez) / len(ez)) if ez else None}
    # wstETH holding benchmark (B1)
    w0, w1 = world.rate_at("wstETH", ordinal(lo)), world.rate_at("wstETH", ordinal(hi))
    out["wstETH_hold_pct_yr"] = 100 * ((w1 / w0) ** (1 / years) - 1)
    # the failure allowance the in-sample record did not realise
    out["allowance_sum_bp_primary"] = sum(rl.allowance_bp_per_day() * (t.w + rl.BUFFER_DAYS) for t in trades)
    # T3 decisive tokens at gate 0 (label: how often they qualified on seen data)
    _ct, tr3, ep3 = book(panel, world, 10.0, 2.0, True, tokens=set(T3_DECISIVE))
    out["T3_token_set_at_gate0"] = summarize(tr3, ep3, 10.0, years)
    out["coverage_counts"] = {"token_days_quoted": len(panel), "covered": sum(1 for r in panel if r["covered"]),
                              "redeemable10": sum(1 for r in panel if r["redeemable10"]),
                              "covered_and_redeemable10": sum(1 for r in panel if r["covered"] and r["redeemable10"])}
    (RES / "gate0.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    with open(RES / "trades_primary.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["token", "entry", "claim", "days", "W", "d_bp", "k_bp", "g_bp", "tokens", "rate_entry",
                    "rate_claim", "payout_eth", "x_bp", "episode", "funding_bp", "x_b2_bp", "x_sellback_bp",
                    "sellback_day"])
        for t in sorted(trades, key=lambda z: (z.entry, z.token)):
            w.writerow([t.token, iso(t.entry), iso(t.claim), t.claim - t.entry, round(t.w, 4), round(t.d, 4),
                        round(t.k, 4), round(t.g, 4), t.tokens, t.rate_entry, t.rate_claim, t.payout, round(t.x, 4),
                        t.episode, round(t.extra.get("funding_bp", 0.0), 4), round(t.extra.get("x_b2", 0.0), 4),
                        round(t.extra.get("x_sellback", 0.0), 4), t.extra.get("sellback_day", "")])
    cols = ["date", "token", "rate", "d1", "d10", "d100", "sd10", "W", "gas_eth", "covered", "redeemable10",
            "feasible"]
    with open(RES / "panel_10eth.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in panel:
            w.writerow([r[c] if not isinstance(r[c], float) else round(r[c], 6) for c in cols])
    print(json.dumps({"T1": out["T1"], "B2": out["B2"], "coverage": out["coverage_counts"]}, indent=1))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["gate0"]:
        gate0()
    else:
        raise SystemExit("usage: run_x_redeem.py gate0")


if __name__ == "__main__":
    main()
