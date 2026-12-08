#!/usr/bin/env python3
"""
Live-Market Paper Trading Engine — All-Weather 4-Payer Edge (2026-12-07).

STRICTLY PAPER TRADING ONLY:
  - REAL_ORDERS_ENABLED = False (hardcoded; zero real orders, zero credentials,
    zero money movement, per AGENTS.md Rules 5 & 6).
  - Append-only SHA-256 hash-chained journal: paper_ledger/live_paper_journal.jsonl
    (AGENTS.md Rule 3).
  - Excludes sealed R446/R447 HLP and LLP forward windows after 2026-11-10.
  - Real-time L2 order-book VWAP fill simulation on Hyperliquid, Kraken Futures EEA,
    and Binance Futures at exact leg notionals + real taker fees + 1x/2x/3x stress.
  - R526 safety guards: price agreement <= 200 bp, unit-mismatch guard, volume floor,
    and Carver 1/3 cost-amortization gate.

Usage:
  python3 scripts/live_paper_trader.py --tick     # Fetch live markets, execute/MtM paper book, append journal
  python3 scripts/live_paper_trader.py --status   # Print current paper state & Go-Real gate readiness
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

LEDGER_DIR = REPO_ROOT / "paper_ledger"
JOURNAL_PATH = LEDGER_DIR / "live_paper_journal.jsonl"
STATE_PATH = LEDGER_DIR / "live_paper_state.json"

# Hard safety invariant (AGENTS.md Rules 5 & 6)
REAL_ORDERS_ENABLED = False
OWNER_APPROVAL_REQUIRED = True

# Stake 1 calibration sizing (docs/reviews/december_decision_20261125.md §3)
DEFAULT_CAPITAL_EUR = 2000.0
CASH_APR_PCT = 4.13
CASH_BP_DAY = 1.13
VENUE_HURDLE_BP_DAY = 1.52

# Venue taker fee schedule (bp per side, realistic EEA retail tier)
VENUE_TAKER_FEE_BP: dict[str, float] = {
    "HL": 4.5,
    "KF": 5.0,
    "BN": 5.0,
}

# Target 4-payer allocation (proven non-leverage core + opportunistic carry spikes)
SLEEVE_WEIGHTS: dict[str, float] = {
    "C_house_vaults": 0.35,        # Gains gUSDC + Hedged GMX ETH-USDC / WBTC-USDC
    "B_hedged_lst": 0.30,          # JitoSOL + mSOL hedged with best-venue short SOL perp
    "D_pendle_fixed_pt": 0.20,     # Pendle V2 fixed-yield liquid stablecoin PT (Arbitrum/Eth)
    "A3_opportunistic_carry": 0.15 # Cross-venue perp carry (>=20% APR & L2 Carver 1/3)
}


# ---------------------------------------------------------------------------
# Pure Math & L2 Order-Book Fill Helpers (Unit-Testable)
# ---------------------------------------------------------------------------

def walk_l2_book(levels: list[tuple[float, float]], notional_usd: float, side: str) -> dict[str, float]:
    """
    Walk sorted L2 order-book levels [(price, size_base), ...] to compute exact VWAP
    fill price and slippage (bp) vs top-of-book mid.
      - side == 'buy'  -> walks ascending asks
      - side == 'sell' -> walks descending bids
    """
    if not levels or notional_usd <= 0:
        return {"vwap": 0.0, "top": 0.0, "slippage_bp": 999.0, "filled_usd": 0.0}
    ordered = sorted(levels, key=lambda x: x[0], reverse=(side == "sell"))
    top_px = ordered[0][0]
    if top_px <= 0:
        return {"vwap": 0.0, "top": 0.0, "slippage_bp": 999.0, "filled_usd": 0.0}

    rem_usd = notional_usd
    spent_usd = 0.0
    got_base = 0.0
    for px, sz in ordered:
        if px <= 0 or sz <= 0:
            continue
        lvl_usd = px * sz
        take_usd = min(rem_usd, lvl_usd)
        take_base = take_usd / px
        spent_usd += take_usd
        got_base += take_base
        rem_usd -= take_usd
        if rem_usd <= 1e-6:
            break

    if got_base <= 0 or spent_usd <= 0:
        return {"vwap": 0.0, "top": top_px, "slippage_bp": 999.0, "filled_usd": 0.0}

    vwap = spent_usd / got_base
    # Slippage vs top level of same side (impact only; spread added separately via mid)
    impact_bp = abs(vwap - top_px) / top_px * 10000.0
    # Penalize partial depth fill
    if rem_usd > 1e-3:
        impact_bp += 100.0 * (rem_usd / notional_usd)
    return {
        "vwap": vwap,
        "top": top_px,
        "slippage_bp": round(impact_bp, 3),
        "filled_usd": round(spent_usd, 2),
    }


def compute_leg_execution_cost_bp(
    bids: list[tuple[float, float]],
    asks: list[tuple[float, float]],
    notional_usd: float,
    side: str,
    taker_fee_bp: float,
) -> dict[str, float]:
    """Compute exact executable VWAP fill, half-spread+impact vs mid, and total one-way cost (bp)."""
    if not bids or not asks:
        return {"mid": 0.0, "fill_px": 0.0, "book_cost_bp": 50.0, "total_side_cost_bp": 50.0 + taker_fee_bp}
    best_bid = max(p for p, _ in bids if p > 0)
    best_ask = min(p for p, _ in asks if p > 0)
    mid = 0.5 * (best_bid + best_ask)
    if mid <= 0:
        return {"mid": 0.0, "fill_px": 0.0, "book_cost_bp": 50.0, "total_side_cost_bp": 50.0 + taker_fee_bp}

    walk = walk_l2_book(asks if side == "buy" else bids, notional_usd, side)
    fill_px = walk["vwap"] or (best_ask if side == "buy" else best_bid)
    # One-way book cost vs mid (half-spread + depth walk)
    book_cost_bp = max(0.0, ((fill_px - mid) / mid * 10000.0) if side == "buy" else ((mid - fill_px) / mid * 10000.0))
    return {
        "mid": round(mid, 6),
        "fill_px": round(fill_px, 6),
        "best_bid": round(best_bid, 6),
        "best_ask": round(best_ask, 6),
        "spread_bp": round((best_ask - best_bid) / mid * 10000.0, 3),
        "book_cost_bp": round(book_cost_bp, 3),
        "taker_fee_bp": taker_fee_bp,
        "total_side_cost_bp": round(book_cost_bp + taker_fee_bp, 3),
    }


def check_r526_and_carver_gate(
    mark_short: float,
    mark_long: float,
    spread_apr_pct: float,
    round_trip_cost_1x_bp: float,
    expected_hold_days: float = 14.0,
) -> dict[str, Any]:
    """Enforce R526 price agreement (<= 200 bp), unit-mismatch guard, and Carver 1/3 cost gate."""
    if mark_short <= 0 or mark_long <= 0:
        return {"passed": False, "reason": "invalid_mark_price"}
    px_diff_bp = abs(mark_short - mark_long) / min(mark_short, mark_long) * 10000.0
    if px_diff_bp > 5000.0:
        return {"passed": False, "reason": f"unit_mismatch_{px_diff_bp:.0f}bp", "px_diff_bp": round(px_diff_bp, 2)}
    if px_diff_bp > 200.0:
        return {"passed": False, "reason": f"r526_agree_fail_{px_diff_bp:.1f}bp", "px_diff_bp": round(px_diff_bp, 2)}

    expected_gross_hold_bp = spread_apr_pct * 100.0 * (expected_hold_days / 365.0)
    cost_share = (round_trip_cost_1x_bp / expected_gross_hold_bp) if expected_gross_hold_bp > 1e-9 else 9.99
    breakeven_days_1x = (round_trip_cost_1x_bp / (spread_apr_pct * 100.0 / 365.0)) if spread_apr_pct > 0 else 999.0
    carver_ok = bool(expected_gross_hold_bp > 0 and cost_share <= (1.0 / 3.0 + 1e-9))
    net_2x_bp_day = (spread_apr_pct * 100.0 / 365.0) - (2.0 * round_trip_cost_1x_bp / expected_hold_days)
    net_3x_bp_day = (spread_apr_pct * 100.0 / 365.0) - (3.0 * round_trip_cost_1x_bp / expected_hold_days)

    passed = bool(carver_ok and net_2x_bp_day >= VENUE_HURDLE_BP_DAY and spread_apr_pct >= 20.0)
    reason = "PASS" if passed else (
        "spread_below_20pct" if spread_apr_pct < 20.0 else
        "carver_1_3_fail" if not carver_ok else
        "net_2x_below_venue_bar"
    )
    return {
        "passed": passed,
        "reason": reason,
        "px_diff_bp": round(px_diff_bp, 2),
        "expected_14d_gross_bp": round(expected_gross_hold_bp, 2),
        "rt_cost_1x_bp": round(round_trip_cost_1x_bp, 2),
        "cost_share_14d": round(cost_share, 3),
        "breakeven_days_1x": round(breakeven_days_1x, 2),
        "expected_net_2x_bp_day": round(net_2x_bp_day, 3),
        "expected_net_3x_bp_day": round(net_3x_bp_day, 3),
    }


def evaluate_kill_switches(state: dict[str, Any]) -> dict[str, Any]:
    """
    Evaluate pre-registered risk stops (december_decision_20261125.md §3):
      - Stop 1: Cumulative 1x/2x net return <= -3.0% (R509 kill switch)
      - Stop 2: Total stake drawdown <= -25.0% (Gate 4 hard stop)
      - Stop 3: Active carry position live spread inverted < -5.0% APR
    """
    cap = float(state.get("initial_capital_eur", DEFAULT_CAPITAL_EUR))
    nav_2x = float(state.get("nav_2x_eur", cap))
    cum_ret_pct = (nav_2x / cap - 1.0) * 100.0
    inverted_carry = [
        p["id"] for p in state.get("positions", [])
        if p.get("sleeve") == "A3_opportunistic_carry" and float(p.get("live_yield_apr_pct", 0.0)) < -5.0
    ]
    alerts: list[str] = []
    if cum_ret_pct <= -3.0:
        alerts.append(f"R509_KILL_SWITCH_TRIGGERED ({cum_ret_pct:.2f}% <= -3.0%)")
    if cum_ret_pct <= -25.0:
        alerts.append(f"GATE4_HARD_STOP_TRIGGERED ({cum_ret_pct:.2f}% <= -25.0%)")
    if inverted_carry:
        alerts.append(f"CARRY_INVERSION_ALERT ({','.join(inverted_carry)})")
    return {
        "status": "ALERT" if alerts else "OK",
        "cumulative_net_2x_pct": round(cum_ret_pct, 4),
        "alerts": alerts,
    }


def compute_go_real_gate(state: dict[str, Any]) -> dict[str, Any]:
    """
    Track progress toward lab.gate.go_real() criteria (AGENTS.md Rule 6 & december_decision):
      - Fast read: >= 30 on-time paper days
      - Full read: >= 90 on-time paper days
      - Realized net @ 2x >= 1.52 bp/day (venue-risk hurdle)
      - Kill switch clear
      - Owner manually approves and places every real order
    """
    unique_days = len(set(state.get("scored_utc_dates", [])))
    net_2x_bp_day = float(state.get("realized_net_2x_bp_day", 0.0))
    kill = evaluate_kill_switches(state)
    fast_ready = bool(unique_days >= 30 and net_2x_bp_day >= VENUE_HURDLE_BP_DAY and kill["status"] == "OK")
    full_ready = bool(unique_days >= 90 and net_2x_bp_day >= VENUE_HURDLE_BP_DAY and kill["status"] == "OK")
    return {
        "real_orders_enabled": REAL_ORDERS_ENABLED,
        "owner_approval_required": OWNER_APPROVAL_REQUIRED,
        "unique_utc_days_scored": unique_days,
        "ticks_recorded": int(state.get("tick_count", 0)),
        "fast_look_target_days": 30,
        "full_look_target_days": 90,
        "realized_net_2x_bp_day": round(net_2x_bp_day, 3),
        "hurdle_venue_bp_day": VENUE_HURDLE_BP_DAY,
        "kill_switch": kill["status"],
        "fast_look_eligible": fast_ready,
        "full_look_eligible": full_ready,
        "verdict": "PROSPECTIVE_PAPER_RUNNING" if not fast_ready else "ELIGIBLE_FOR_OWNER_CALIBRATION_STAKE",
    }


# ---------------------------------------------------------------------------
# Live Market Data Fetchers (Public REST APIs — Zero Auth/Keys)
# ---------------------------------------------------------------------------

def _http_json(url: str, payload: dict | None = None, timeout: int = 10) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": "QuantLabLivePaper/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_l2(venue: str, sym: str, kf_raw_sym: str | None = None) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Fetch real-time L2 order book [(px, sz), ...] from Hyperliquid, Kraken Futures, or Binance."""
    try:
        if venue == "HL":
            raw = _http_json("https://api.hyperliquid.xyz/info", {"type": "l2Book", "coin": sym})
            bids = [(float(x["px"]), float(x["sz"])) for x in raw["levels"][0]]
            asks = [(float(x["px"]), float(x["sz"])) for x in raw["levels"][1]]
            return bids, asks
        if venue == "KF":
            pf = kf_raw_sym or ("PF_XBTUSD" if sym == "BTC" else f"PF_{sym}USD")
            raw = _http_json(f"https://futures.kraken.com/derivatives/api/v3/orderbook?symbol={pf}")
            ob = raw.get("orderBook", {})
            # Kraken returns bids ascending in some builds -> always normalize cleanly in compute_leg_execution_cost_bp
            bids = [(float(p), float(s)) for p, s in ob.get("bids", [])]
            asks = [(float(p), float(s)) for p, s in ob.get("asks", [])]
            return bids, asks
        if venue == "BN":
            raw = _http_json(f"https://fapi.binance.com/fapi/v1/depth?symbol={sym}USDT&limit=20")
            bids = [(float(p), float(s)) for p, s in raw.get("bids", [])]
            asks = [(float(p), float(s)) for p, s in raw.get("asks", [])]
            return bids, asks
    except Exception:
        return [], []
    return [], []


def fetch_live_market_snapshot() -> dict[str, Any]:
    """Fetch live real-time prices, funding rates, DefiLlama non-sealed pools, and Pendle PTs."""
    # 1. Hyperliquid
    hl_raw = _http_json("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"})
    hl: dict[str, dict[str, Any]] = {}
    for meta, ctx in zip(hl_raw[0]["universe"], hl_raw[1]):
        sym = meta["name"].upper()
        mark = float(ctx.get("markPx") or 0.0)
        fr_h = float(ctx.get("funding") or 0.0)
        vol = float(ctx.get("dayNtlVlm") or 0.0)
        if mark > 0:
            hl[sym] = {"mark": mark, "apr": fr_h * 24.0 * 365.0 * 100.0, "vol": vol}

    # 2. Kraken Futures EEA (IMPORTANT: fundingRate is USD/hr -> divide by markPrice!)
    kf_raw = _http_json("https://futures.kraken.com/derivatives/api/v3/tickers")["tickers"]
    kf: dict[str, dict[str, Any]] = {}
    for t in kf_raw:
        s = t.get("symbol", "")
        if not s.startswith("PF_") or not s.endswith("USD"):
            continue
        base = s[3:-3].upper()
        if base == "XBT":
            base = "BTC"
        mark = float(t.get("markPrice") or 0.0)
        fr_usd = float(t.get("fundingRate") or 0.0)
        vol = float(t.get("volumeQuote") or 0.0)
        if mark > 0:
            rel_h = fr_usd / mark
            kf[base] = {"mark": mark, "apr": rel_h * 24.0 * 365.0 * 100.0, "vol": vol, "raw_sym": s}

    # 3. Binance Futures
    bn_raw = _http_json("https://fapi.binance.com/fapi/v1/premiumIndex")
    bn: dict[str, dict[str, Any]] = {}
    for t in bn_raw:
        s = t.get("symbol", "")
        if not s.endswith("USDT"):
            continue
        base = s[:-4].upper()
        mark = float(t.get("markPrice") or 0.0)
        fr_8h = float(t.get("lastFundingRate") or 0.0)
        if mark > 0:
            bn[base] = {"mark": mark, "apr": fr_8h * 3.0 * 365.0 * 100.0, "vol": 1e8}

    # 4. DefiLlama non-sealed pools (STRICTLY excluding HLP & LLP!)
    dl_ids = {
        "gains_gUSDC": "c48595c8-49bc-4853-80e4-f18c470bbfc3",
        "gmx_WBTC_USDC": "5b8c0691-b9ff-4d82-97e4-19a1247e6dbf",
        "gmx_ETH_USDC": "61b4c35c-97f6-4c05-a5ff-aeb4426adf5b",
        "jito_JITOSOL": "0e7d0722-9054-4907-8593-567b353c0900",
        "marinade_mSOL": "b3f93865-5ec8-4662-90a0-11808e0aa2bd",
        "ethena_sUSDe": "66985a81-9c51-46ca-9977-42b4fe7bc6df",
    }
    id_to_key = {v: k for k, v in dl_ids.items()}
    dl_all = _http_json("https://yields.llama.fi/pools")["data"]
    pools: dict[str, dict[str, Any]] = {}
    for row in dl_all:
        pid = row.get("pool")
        if pid in id_to_key:
            pools[id_to_key[pid]] = {
                "apy": float(row.get("apy") or 0.0),
                "tvl_usd_m": round(float(row.get("tvlUsd") or 0.0) / 1e6, 2),
                "project": row.get("project"),
                "chain": row.get("chain"),
                "symbol": row.get("symbol"),
            }

    # 5. Pendle V2 Active Fixed-Yield Stablecoin PTs (Arbitrum + Ethereum, >= $2.5M liq, >= 30d maturity)
    pendle_pts: list[dict[str, Any]] = []
    today = dt.date.today()
    for cid, cname in ((42161, "Arbitrum"), (1, "Ethereum")):
        try:
            pms = _http_json(f"https://api-v2.pendle.finance/core/v1/{cid}/markets/active").get("markets", [])
            for m in pms:
                d = m.get("details", {})
                liq = float(d.get("liquidity") or 0.0)
                imp = float(d.get("impliedApy") or 0.0) * 100.0
                exp = (m.get("expiry") or "")[:10]
                try:
                    dtm = (dt.date.fromisoformat(exp) - today).days
                except ValueError:
                    dtm = 0
                if liq >= 2_500_000 and imp >= 8.0 and dtm >= 30:
                    rt_bp = 25.0 if cid == 42161 else 50.0
                    pendle_pts.append({
                        "chain": cname,
                        "name": m.get("name"),
                        "address": m.get("address"),
                        "expiry": exp,
                        "days_to_maturity": dtm,
                        "liquidity_usd_m": round(liq / 1e6, 2),
                        "fixed_apy_pct": round(imp, 2),
                        "rt_cost_1x_bp": rt_bp,
                        "net_2x_bp_day": round(imp * 100.0 / 365.0 - (2.0 * rt_bp / dtm), 3),
                    })
        except Exception:
            continue
    pendle_pts.sort(key=lambda x: -x["net_2x_bp_day"])

    return {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "venues": {"HL": hl, "KF": kf, "BN": bn},
        "defillama_pools": pools,
        "pendle_pts": pendle_pts,
    }


def scan_live_carry_opportunities(snap: dict[str, Any], leg_notional_usd: float = 150.0, top_n: int = 2) -> list[dict[str, Any]]:
    """Scan all 3-way overlapping liquid perps and verify live L2 order-book fills + R526 + Carver 1/3."""
    venues = snap["venues"]
    hl, kf, bn = venues["HL"], venues["KF"], venues["BN"]
    common = sorted(set(hl) & set(kf) & set(bn))

    raw_cands: list[tuple[float, str, str, str]] = []
    for sym in common:
        if hl[sym]["vol"] < 1_000_000 or kf[sym]["vol"] < 500_000:
            continue
        rates = {"HL": hl[sym]["apr"], "KF": kf[sym]["apr"], "BN": bn[sym]["apr"]}
        short_v = max(rates, key=lambda k: rates[k])
        long_v = min(rates, key=lambda k: rates[k])
        spread_apr = rates[short_v] - rates[long_v]
        if spread_apr >= 20.0:
            raw_cands.append((spread_apr, sym, short_v, long_v))
    raw_cands.sort(reverse=True)

    verified: list[dict[str, Any]] = []
    for spread_apr, sym, short_v, long_v in raw_cands[:6]:
        kf_raw = kf[sym].get("raw_sym")
        s_bids, s_asks = fetch_live_l2(short_v, sym, kf_raw)
        l_bids, l_asks = fetch_live_l2(long_v, sym, kf_raw)
        short_fill = compute_leg_execution_cost_bp(s_bids, s_asks, leg_notional_usd, "sell", VENUE_TAKER_FEE_BP[short_v])
        long_fill = compute_leg_execution_cost_bp(l_bids, l_asks, leg_notional_usd, "buy", VENUE_TAKER_FEE_BP[long_v])
        # Full round-trip (open + close both legs) = 2 * (short_side + long_side)
        rt_cost_1x_bp = 2.0 * (short_fill["total_side_cost_bp"] + long_fill["total_side_cost_bp"])

        gate = check_r526_and_carver_gate(
            mark_short=venues[short_v][sym]["mark"],
            mark_long=venues[long_v][sym]["mark"],
            spread_apr_pct=spread_apr,
            round_trip_cost_1x_bp=rt_cost_1x_bp,
            expected_hold_days=14.0,
        )
        if gate["passed"]:
            verified.append({
                "symbol": sym,
                "short_venue": short_v,
                "long_venue": long_v,
                "short_apr_pct": round(venues[short_v][sym]["apr"], 2),
                "long_apr_pct": round(venues[long_v][sym]["apr"], 2),
                "spread_apr_pct": round(spread_apr, 2),
                "short_fill": short_fill,
                "long_fill": long_fill,
                "rt_cost_1x_bp": round(rt_cost_1x_bp, 2),
                "gate": gate,
            })
        if len(verified) >= top_n:
            break
    return verified


# ---------------------------------------------------------------------------
# Append-Only Hash-Chained Journal & Paper Portfolio Engine
# ---------------------------------------------------------------------------

def _append_journal(event: dict[str, Any]) -> str:
    """Append an immutable SHA-256 hash-chained line to live_paper_journal.jsonl (Rule 3)."""
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    prev_hash = "GENESIS"
    if JOURNAL_PATH.exists():
        lines = [ln for ln in JOURNAL_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            try:
                prev_hash = json.loads(lines[-1]).get("entry_hash", "GENESIS")
            except Exception:
                prev_hash = "GENESIS"

    payload = {**event, "prev_hash": prev_hash}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    entry_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    payload["entry_hash"] = entry_hash
    with JOURNAL_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, sort_keys=True) + "\n")
    return entry_hash


def run_live_paper_tick(capital_eur: float = DEFAULT_CAPITAL_EUR) -> dict[str, Any]:
    """Execute one live-market paper tick: fetch live books, initialize or MtM positions, append journal."""
    assert not REAL_ORDERS_ENABLED, "Safety invariant violated: real orders must remain disabled!"
    snap = fetch_live_market_snapshot()
    now_iso = snap["timestamp_utc"]
    today_utc = now_iso[:10]
    venues = snap["venues"]
    pools = snap["defillama_pools"]

    if STATE_PATH.exists():
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        is_init = False
    else:
        state = {
            "mode": "PAPER_ONLY",
            "real_orders_enabled": REAL_ORDERS_ENABLED,
            "created_at_utc": now_iso,
            "last_tick_utc": now_iso,
            "tick_count": 0,
            "scored_utc_dates": [],
            "initial_capital_eur": capital_eur,
            "nav_1x_eur": capital_eur,
            "nav_2x_eur": capital_eur,
            "nav_3x_eur": capital_eur,
            "accrued_gross_yield_eur": 0.0,
            "realized_basis_pnl_eur": 0.0,
            "entry_cost_1x_eur": 0.0,
            "positions": [],
        }
        is_init = True

    # Initialize the 4-Payer Paper Portfolio on first tick using REAL live L2 fills
    new_fills: list[dict[str, Any]] = []
    if is_init or not state["positions"]:
        # Fetch live L2 books for SOL, ETH, BTC short perp hedges on Hyperliquid
        sol_hl_bids, sol_hl_asks = fetch_live_l2("HL", "SOL")
        eth_hl_bids, eth_hl_asks = fetch_live_l2("HL", "ETH")
        btc_hl_bids, btc_hl_asks = fetch_live_l2("HL", "BTC")

        sol_fill = compute_leg_execution_cost_bp(sol_hl_bids, sol_hl_asks, 450.0, "sell", VENUE_TAKER_FEE_BP["HL"])
        eth_fill = compute_leg_execution_cost_bp(eth_hl_bids, eth_hl_asks, 130.0, "sell", VENUE_TAKER_FEE_BP["HL"])
        btc_fill = compute_leg_execution_cost_bp(btc_hl_bids, btc_hl_asks, 130.0, "sell", VENUE_TAKER_FEE_BP["HL"])

        c_cap = capital_eur * SLEEVE_WEIGHTS["C_house_vaults"]
        b_cap = capital_eur * SLEEVE_WEIGHTS["B_hedged_lst"]
        d_cap = capital_eur * SLEEVE_WEIGHTS["D_pendle_fixed_pt"]
        a_cap = capital_eur * SLEEVE_WEIGHTS["A3_opportunistic_carry"]

        # Sleeve C positions (Gains gUSDC + Hedged GMX ETH/BTC)
        gains_apy = pools.get("gains_gUSDC", {}).get("apy", 10.5)
        gmx_eth_apy = pools.get("gmx_ETH_USDC", {}).get("apy", 9.2)
        gmx_btc_apy = pools.get("gmx_WBTC_USDC", {}).get("apy", 7.6)
        eth_hl_apr = venues["HL"]["ETH"]["apr"]
        btc_hl_apr = venues["HL"]["BTC"]["apr"]

        positions: list[dict[str, Any]] = [
            {
                "id": "C1_GAINS_GUSDC",
                "sleeve": "C_house_vaults",
                "instrument": "Gains Network Arbitrum gUSDC Vault",
                "capital_eur": round(c_cap * 0.50, 2),
                "notional_eur": round(c_cap * 0.50, 2),
                "entry_time_utc": now_iso,
                "entry_cost_1x_bp": 15.0,
                "live_yield_apr_pct": round(gains_apy, 2),
                "entry_short_px": 1.0,
                "current_short_px": 1.0,
                "hedge_venue": "NONE_PURE_USDC",
                "accrued_yield_eur": 0.0,
                "mtm_basis_pnl_eur": 0.0,
            },
            {
                "id": "C2_GMX_ETH_HEDGED",
                "sleeve": "C_house_vaults",
                "instrument": "GMX v2 Arbitrum ETH-USDC + 0.5x Short HL ETH Perp",
                "capital_eur": round(c_cap * 0.25, 2),
                "notional_eur": round(c_cap * 0.25 * 0.75, 2),
                "entry_time_utc": now_iso,
                "entry_cost_1x_bp": round(15.0 + 0.5 * eth_fill["total_side_cost_bp"], 2),
                "live_yield_apr_pct": round(0.75 * (gmx_eth_apy + 0.5 * eth_hl_apr), 2),
                "entry_short_px": eth_fill["fill_px"],
                "current_short_px": eth_fill["mid"],
                "entry_l2_fill": eth_fill,
                "hedge_venue": "HL",
                "hedge_symbol": "ETH",
                "accrued_yield_eur": 0.0,
                "mtm_basis_pnl_eur": 0.0,
            },
            {
                "id": "C3_GMX_BTC_HEDGED",
                "sleeve": "C_house_vaults",
                "instrument": "GMX v2 Arbitrum WBTC-USDC + 0.5x Short HL BTC Perp",
                "capital_eur": round(c_cap * 0.25, 2),
                "notional_eur": round(c_cap * 0.25 * 0.75, 2),
                "entry_time_utc": now_iso,
                "entry_cost_1x_bp": round(15.0 + 0.5 * btc_fill["total_side_cost_bp"], 2),
                "live_yield_apr_pct": round(0.75 * (gmx_btc_apy + 0.5 * btc_hl_apr), 2),
                "entry_short_px": btc_fill["fill_px"],
                "current_short_px": btc_fill["mid"],
                "entry_l2_fill": btc_fill,
                "hedge_venue": "HL",
                "hedge_symbol": "BTC",
                "accrued_yield_eur": 0.0,
                "mtm_basis_pnl_eur": 0.0,
            },
        ]

        # Sleeve B: Hedged SOL LST (JitoSOL + mSOL) + Best-Venue Short SOL Perp
        jito_apy = pools.get("jito_JITOSOL", {}).get("apy", 5.0)
        msol_apy = pools.get("marinade_mSOL", {}).get("apy", 5.5)
        sol_rates = {v: venues[v]["SOL"]["apr"] for v in ("HL", "KF", "BN") if "SOL" in venues[v]}
        best_sol_v = max(sol_rates, key=lambda k: sol_rates[k])
        sol_short_apr = sol_rates[best_sol_v]
        if best_sol_v != "HL":
            sb, sa = fetch_live_l2(best_sol_v, "SOL", venues["KF"]["SOL"].get("raw_sym"))
            sol_fill = compute_leg_execution_cost_bp(sb, sa, 450.0, "sell", VENUE_TAKER_FEE_BP[best_sol_v])

        positions.append({
            "id": f"B1_SOL_LST_SHORT_{best_sol_v}",
            "sleeve": "B_hedged_lst",
            "instrument": f"50% JitoSOL + 50% mSOL + Short SOL Perp ({best_sol_v})",
            "capital_eur": round(b_cap, 2),
            "notional_eur": round(b_cap * 0.75, 2),
            "entry_time_utc": now_iso,
            "entry_cost_1x_bp": round(10.0 + sol_fill["total_side_cost_bp"], 2),
            "live_yield_apr_pct": round(0.75 * (0.5 * (jito_apy + msol_apy) + sol_short_apr), 2),
            "entry_short_px": sol_fill["fill_px"],
            "current_short_px": sol_fill["mid"],
            "entry_l2_fill": sol_fill,
            "hedge_venue": best_sol_v,
            "hedge_symbol": "SOL",
            "accrued_yield_eur": 0.0,
            "mtm_basis_pnl_eur": 0.0,
        })

        # Sleeve D: Pendle V2 Fixed-Yield Stablecoin PT Lock (prefer low-gas Arbitrum or top Ethereum PT)
        pts = snap["pendle_pts"]
        arb_pts = [p for p in pts if p["chain"] == "Arbitrum"]
        eth_pts = [p for p in pts if p["chain"] == "Ethereum"]
        chosen_pt = arb_pts[0] if arb_pts else (eth_pts[0] if eth_pts else None)
        if chosen_pt:
            positions.append({
                "id": f"D1_PENDLE_PT_{chosen_pt['name'].upper()}",
                "sleeve": "D_pendle_fixed_pt",
                "instrument": f"Pendle V2 {chosen_pt['chain']} PT-{chosen_pt['name']} (exp {chosen_pt['expiry']})",
                "capital_eur": round(d_cap, 2),
                "notional_eur": round(d_cap, 2),
                "entry_time_utc": now_iso,
                "entry_cost_1x_bp": round(chosen_pt["rt_cost_1x_bp"] * 0.5, 2),
                "live_yield_apr_pct": chosen_pt["fixed_apy_pct"],
                "expiry": chosen_pt["expiry"],
                "days_to_maturity": chosen_pt["days_to_maturity"],
                "entry_short_px": 1.0,
                "current_short_px": 1.0,
                "hedge_venue": "FIXED_TO_MATURITY",
                "accrued_yield_eur": 0.0,
                "mtm_basis_pnl_eur": 0.0,
            })

        # Sleeve A3: Live Opportunistic Cross-Venue Perp Carry (>= 20% APR + R526 + L2 Carver 1/3)
        carry_cands = scan_live_carry_opportunities(snap, leg_notional_usd=a_cap * 0.25, top_n=2)
        if carry_cands:
            slot_cap = a_cap / len(carry_cands)
            for idx, c in enumerate(carry_cands, 1):
                entry_side_bp = c["short_fill"]["total_side_cost_bp"] + c["long_fill"]["total_side_cost_bp"]
                positions.append({
                    "id": f"A3_{idx}_{c['symbol']}_S{c['short_venue']}_L{c['long_venue']}",
                    "sleeve": "A3_opportunistic_carry",
                    "instrument": f"{c['symbol']} SHORT {c['short_venue']} / LONG {c['long_venue']} (R526+Carver)",
                    "symbol": c["symbol"],
                    "short_venue": c["short_venue"],
                    "long_venue": c["long_venue"],
                    "capital_eur": round(slot_cap, 2),
                    "notional_eur": round(slot_cap * 0.50, 2),  # 1x unlevered split accounts
                    "entry_time_utc": now_iso,
                    "entry_cost_1x_bp": round(entry_side_bp, 2),
                    "live_yield_apr_pct": round(0.50 * c["spread_apr_pct"], 2),
                    "raw_spread_apr_pct": c["spread_apr_pct"],
                    "entry_short_px": c["short_fill"]["fill_px"],
                    "entry_long_px": c["long_fill"]["fill_px"],
                    "current_short_px": c["short_fill"]["mid"],
                    "current_long_px": c["long_fill"]["mid"],
                    "entry_gate": c["gate"],
                    "accrued_yield_eur": 0.0,
                    "mtm_basis_pnl_eur": 0.0,
                })
        else:
            positions.append({
                "id": "A3_IDLE_CASH",
                "sleeve": "A3_opportunistic_carry",
                "instrument": "Idle Cash Sleeve (No Carry Spread >= 20% + Carver 1/3)",
                "capital_eur": round(a_cap, 2),
                "notional_eur": round(a_cap, 2),
                "entry_time_utc": now_iso,
                "entry_cost_1x_bp": 0.0,
                "live_yield_apr_pct": CASH_APR_PCT,
                "entry_short_px": 1.0,
                "current_short_px": 1.0,
                "accrued_yield_eur": 0.0,
                "mtm_basis_pnl_eur": 0.0,
            })

        # Deduct one-way live entry cost across all opened legs
        total_entry_cost_1x_eur = sum(
            p["notional_eur"] * (p["entry_cost_1x_bp"] / 10000.0) for p in positions
        )
        state["positions"] = positions
        state["entry_cost_1x_eur"] = round(total_entry_cost_1x_eur, 4)
        new_fills = [{"id": p["id"], "instrument": p["instrument"], "capital_eur": p["capital_eur"], "entry_cost_1x_bp": p["entry_cost_1x_bp"], "live_yield_apr_pct": p["live_yield_apr_pct"]} for p in positions]
        _append_journal({
            "event": "PAPER_PORTFOLIO_OPEN",
            "timestamp_utc": now_iso,
            "capital_eur": capital_eur,
            "entry_cost_1x_eur": state["entry_cost_1x_eur"],
            "fills": new_fills,
            "real_orders_enabled": REAL_ORDERS_ENABLED,
        })

    else:
        # Subsequent tick: Mark-to-Market every live position against current live prices & accrue yield over dt
        prev_t = dt.datetime.fromisoformat(state["last_tick_utc"])
        cur_t = dt.datetime.fromisoformat(now_iso)
        elapsed_sec = max(0.0, (cur_t - prev_t).total_seconds())
        elapsed_years = elapsed_sec / (365.0 * 86400.0)

        for p in state["positions"]:
            sl = p["sleeve"]
            # Refresh live yield & live prices
            if p["id"] == "C1_GAINS_GUSDC":
                p["live_yield_apr_pct"] = round(pools.get("gains_gUSDC", {}).get("apy", p["live_yield_apr_pct"]), 2)
            elif p["id"] == "C2_GMX_ETH_HEDGED":
                p["live_yield_apr_pct"] = round(0.75 * (pools.get("gmx_ETH_USDC", {}).get("apy", 9.2) + 0.5 * venues["HL"]["ETH"]["apr"]), 2)
                p["current_short_px"] = venues["HL"]["ETH"]["mark"]
            elif p["id"] == "C3_GMX_BTC_HEDGED":
                p["live_yield_apr_pct"] = round(0.75 * (pools.get("gmx_WBTC_USDC", {}).get("apy", 7.6) + 0.5 * venues["HL"]["BTC"]["apr"]), 2)
                p["current_short_px"] = venues["HL"]["BTC"]["mark"]
            elif sl == "B_hedged_lst":
                hv = p.get("hedge_venue", "HL")
                j_apy = pools.get("jito_JITOSOL", {}).get("apy", 5.0)
                m_apy = pools.get("marinade_mSOL", {}).get("apy", 5.5)
                sol_apr = venues.get(hv, {}).get("SOL", {}).get("apr", 0.0)
                p["live_yield_apr_pct"] = round(0.75 * (0.5 * (j_apy + m_apy) + sol_apr), 2)
                p["current_short_px"] = venues.get(hv, {}).get("SOL", {}).get("mark", p["current_short_px"])
            elif sl == "A3_opportunistic_carry" and p.get("symbol"):
                sym = p["symbol"]
                sv, lv = p["short_venue"], p["long_venue"]
                s_mk = venues.get(sv, {}).get(sym, {}).get("mark", p["current_short_px"])
                l_mk = venues.get(lv, {}).get(sym, {}).get("mark", p["current_long_px"])
                s_apr = venues.get(sv, {}).get(sym, {}).get("apr", 0.0)
                l_apr = venues.get(lv, {}).get(sym, {}).get("apr", 0.0)
                p["live_yield_apr_pct"] = round(0.50 * (s_apr - l_apr), 2)
                p["raw_spread_apr_pct"] = round(s_apr - l_apr, 2)
                p["current_short_px"] = s_mk
                p["current_long_px"] = l_mk
                # Exact cross-venue basis MtM PnL on short & long legs
                if p["entry_short_px"] > 0 and p["entry_long_px"] > 0:
                    short_ret = (p["entry_short_px"] - s_mk) / p["entry_short_px"]
                    long_ret = (l_mk - p["entry_long_px"]) / p["entry_long_px"]
                    p["mtm_basis_pnl_eur"] = round(p["notional_eur"] * (short_ret + long_ret), 4)

            # Accrue live yield over elapsed_years
            accrual_eur = p["capital_eur"] * (p["live_yield_apr_pct"] / 100.0) * elapsed_years
            p["accrued_yield_eur"] = round(float(p.get("accrued_yield_eur", 0.0)) + accrual_eur, 6)

    # Recompute portfolio-level live metrics
    total_accrued = sum(float(p.get("accrued_yield_eur", 0.0)) for p in state["positions"])
    total_basis_pnl = sum(float(p.get("mtm_basis_pnl_eur", 0.0)) for p in state["positions"])
    entry_c1 = float(state.get("entry_cost_1x_eur", 0.0))
    cap0 = float(state["initial_capital_eur"])

    state["accrued_gross_yield_eur"] = round(total_accrued, 6)
    state["realized_basis_pnl_eur"] = round(total_basis_pnl, 4)
    state["nav_1x_eur"] = round(cap0 + total_accrued + total_basis_pnl - 1.0 * entry_c1, 4)
    state["nav_2x_eur"] = round(cap0 + total_accrued + total_basis_pnl - 2.0 * entry_c1, 4)
    state["nav_3x_eur"] = round(cap0 + total_accrued + total_basis_pnl - 3.0 * entry_c1, 4)

    # Current instantaneous weighted portfolio gross & expected net run-rate (bp/day)
    weighted_apr = sum((p["capital_eur"] / cap0) * float(p["live_yield_apr_pct"]) for p in state["positions"])
    # Amortize full round-trip cost (2 * entry_cost_1x_eur) over conservative 30-day average hold
    rt_cost_bp_day_1x = ((2.0 * entry_c1 / cap0) * 10000.0) / 30.0
    live_gross_bp_day = weighted_apr * 100.0 / 365.0

    state["live_run_rate"] = {
        "gross_apr_pct": round(weighted_apr, 2),
        "gross_bp_day": round(live_gross_bp_day, 3),
        "amortized_30d_cost_1x_bp_day": round(rt_cost_bp_day_1x, 3),
        "net_1x_bp_day": round(live_gross_bp_day - 1.0 * rt_cost_bp_day_1x, 3),
        "net_2x_bp_day": round(live_gross_bp_day - 2.0 * rt_cost_bp_day_1x, 3),
        "net_3x_bp_day": round(live_gross_bp_day - 3.0 * rt_cost_bp_day_1x, 3),
        "beats_cash_1_13_at_2x": bool((live_gross_bp_day - 2.0 * rt_cost_bp_day_1x) >= CASH_BP_DAY),
        "beats_venue_bar_1_52_at_2x": bool((live_gross_bp_day - 2.0 * rt_cost_bp_day_1x) >= VENUE_HURDLE_BP_DAY),
    }

    state["tick_count"] = int(state.get("tick_count", 0)) + 1
    state["last_tick_utc"] = now_iso
    if today_utc not in state["scored_utc_dates"]:
        state["scored_utc_dates"].append(today_utc)

    # Realized annualized bp/day once >= 1 full day has elapsed (otherwise report live run-rate separately)
    created_t = dt.datetime.fromisoformat(state["created_at_utc"])
    elapsed_days = max(0.0, (dt.datetime.fromisoformat(now_iso) - created_t).total_seconds() / 86400.0)
    state["elapsed_paper_days"] = round(elapsed_days, 5)
    state["realized_net_2x_bp_day"] = round(((state["nav_2x_eur"] / cap0 - 1.0) * 10000.0) / elapsed_days, 3) if elapsed_days >= 1.0 else 0.0

    state["kill_switches"] = evaluate_kill_switches(state)
    state["go_real_gate"] = compute_go_real_gate(state)

    # Live market benchmarks snapshot for transparency
    state["live_market_reference"] = {
        "btc_hl_mark": venues["HL"]["BTC"]["mark"],
        "btc_hl_apr_pct": round(venues["HL"]["BTC"]["apr"], 2),
        "btc_kf_apr_pct": round(venues["KF"]["BTC"]["apr"], 2),
        "btc_bn_apr_pct": round(venues["BN"]["BTC"]["apr"], 2),
        "eth_hl_apr_pct": round(venues["HL"]["ETH"]["apr"], 2),
        "eth_kf_apr_pct": round(venues["KF"]["ETH"]["apr"], 2),
        "sol_hl_apr_pct": round(venues["HL"]["SOL"]["apr"], 2),
        "sol_kf_apr_pct": round(venues["KF"]["SOL"]["apr"], 2),
        "ethena_susde_apy_pct": round(pools.get("ethena_sUSDe", {}).get("apy", 0.0), 2),
    }

    # Live proprietary formula overlay (Phi^{PERSIST-FBC} + Omega^{DSV-CONV} + Theta^{RMA-FS})
    prop_overlay: dict[str, Any] = {}
    try:
        from scripts.proprietary_edge_lab import compute_live_proprietary_signals
        prop_overlay = compute_live_proprietary_signals()
    except Exception as exc:
        prop_overlay = {"error": str(exc)}
    state["proprietary_edge_signals"] = prop_overlay

    # Live Five-Family Extension Overlay (Lighter 0%-fee, Deribit surface, WBETH/BNSOL peg, Pendle)
    ext_overlay: dict[str, Any] = {}
    try:
        from scripts.five_family_extension_lab import (
            cdar_drawdown_throttle,
            compute_live_five_family_overlay,
        )
        ext_overlay = compute_live_five_family_overlay()
        peak_nav = max(float(state.get("peak_nav_2x_eur", cap0)), float(state["nav_2x_eur"]))
        state["peak_nav_2x_eur"] = round(peak_nav, 4)
        cur_dd = max(0.0, 1.0 - float(state["nav_2x_eur"]) / max(peak_nav, 1e-9))
        brake = round(cdar_drawdown_throttle(cur_dd, soft_dd=0.03, hard_dd=0.08), 4)
        ext_overlay["family5_allocator_state"] = {
            "current_drawdown_pct": round(cur_dd * 100.0, 3),
            "cdar_throttle_multiplier": brake,
            "target_weight_sleeve_A_eea3_safecap": round(0.92 * brake, 4),
            "target_weight_sleeve_B_omega_dsv_conv": round(0.08 * brake, 4),
            "safe_leverage_cap_J": 2.4,
            "m031_calibrated": True,
            "real_orders_enabled": REAL_ORDERS_ENABLED,
        }
    except Exception as exc:
        ext_overlay = {"error": str(exc)}
    state["five_family_live_overlay"] = ext_overlay

    # Deepened 12-Coin R526-Verified EEA Carry Monitor (HL, KF, LT — DX rejected by R526)
    deep_monitor: dict[str, Any] = {}
    try:
        from scripts.deepened_edges_lab import m006_book_impact_drag_bp
        deep_coins = ["BTC", "ETH", "SOL", "XRP", "DOGE", "LINK", "AVAX", "SUI", "ADA", "LTC", "UNI", "AAVE"]
        # Optional live Lighter funding snapshot from ext_overlay if available
        lt_rates: dict[str, float] = {}
        lt_list = ext_overlay.get("family1_lighter_0fee_rates", []) if isinstance(ext_overlay, dict) else []
        if isinstance(lt_list, list):
            for row in lt_list:
                if isinstance(row, dict) and row.get("symbol"):
                    lt_rates[str(row["symbol"]).upper()] = float(row.get("apr_pct", 0.0))

        deep_rows: list[dict[str, Any]] = []
        for sym in deep_coins:
            v_rates: dict[str, float] = {}
            v_marks: dict[str, float] = {}
            if sym in venues["HL"]:
                v_rates["HL"] = venues["HL"][sym]["apr"]
                v_marks["HL"] = venues["HL"][sym]["mark"]
            if sym in venues["KF"]:
                v_rates["KF"] = venues["KF"][sym]["apr"]
                v_marks["KF"] = venues["KF"][sym]["mark"]
            if sym in lt_rates and sym in v_marks:
                v_rates["LT"] = lt_rates[sym]
                v_marks["LT"] = v_marks.get("HL", v_marks.get("KF", 0.0))
            if len(v_rates) < 2:
                continue
            sv = max(v_rates, key=lambda k: v_rates[k])
            lv = min(v_rates, key=lambda k: v_rates[k])
            spread_apr = v_rates[sv] - v_rates[lv]
            spread_bp_day = spread_apr * 100.0 / 365.0
            mk_s, mk_l = v_marks.get(sv, 0.0), v_marks.get(lv, 0.0)
            px_gap_bp = (abs(mk_s - mk_l) / min(mk_s, mk_l) * 10000.0) if min(mk_s, mk_l) > 0 else 0.0
            r526_ok = px_gap_bp <= 200.0
            rt_fee_bp = (0.0 if sv == "LT" else 2.0 * VENUE_TAKER_FEE_BP.get(sv, 4.5)) + (
                0.0 if lv == "LT" else 2.0 * VENUE_TAKER_FEE_BP.get(lv, 4.5)
            )
            impact_100k_bp = m006_book_impact_drag_bp(100_000.0, 0.264, 260_000_000.0, 0.04, n_slots=3)
            deep_rows.append({
                "symbol": sym,
                "short_venue": sv,
                "long_venue": lv,
                "spread_apr_pct": round(spread_apr, 2),
                "spread_bp_day": round(spread_bp_day, 3),
                "safecap_2_4x_gross_bp_day": round(2.4 * 0.5 * spread_bp_day, 3),
                "rt_fee_bp": round(rt_fee_bp, 2),
                "m006_100k_impact_bp_day": round(impact_100k_bp, 3),
                "r526_px_gap_bp": round(px_gap_bp, 2),
                "r526_ok": r526_ok,
                "action": "ELIGIBLE_SLOT" if (r526_ok and spread_bp_day >= 1.60) else "WAIT",
            })
        deep_rows.sort(key=lambda r: -r["spread_bp_day"])
        deep_monitor = {
            "model_id": "D5_DEEP_3V_SAFECAP_100K",
            "r526_admitted_venues": ["HL", "KF", "LT"],
            "r526_rejected_venues": ["DX"],
            "universe_size": len(deep_coins),
            "m031_safe_leverage_cap_J": 2.4,
            "m006_aum_capacity_100k_impact_bp_day": round(
                m006_book_impact_drag_bp(100_000.0, 0.264, 260_000_000.0, 0.04, n_slots=3), 3
            ),
            "eligible_slots_now": sum(1 for r in deep_rows if r["action"] == "ELIGIBLE_SLOT"),
            "top_spreads": deep_rows[:6],
            "real_orders_enabled": REAL_ORDERS_ENABLED,
        }
    except Exception as exc:
        deep_monitor = {"error": str(exc), "real_orders_enabled": REAL_ORDERS_ENABLED}
    state["deepened_12coin_carry_monitor"] = deep_monitor

    dsv_info = prop_overlay.get("formula_dsv_basis_controller", {}) if isinstance(prop_overlay, dict) else {}
    fbc_rows = prop_overlay.get("formula_persist_fbc_eea", []) if isinstance(prop_overlay, dict) else []
    active_fbc = [r for r in fbc_rows if isinstance(r, dict) and str(r.get("action", "")).startswith("ENTER_")]
    f5_alloc = ext_overlay.get("family5_allocator_state", {}) if isinstance(ext_overlay, dict) else {}

    entry_hash = _append_journal({
        "event": "PAPER_TICK_MTM",
        "tick": state["tick_count"],
        "timestamp_utc": now_iso,
        "nav_1x_eur": state["nav_1x_eur"],
        "nav_2x_eur": state["nav_2x_eur"],
        "nav_3x_eur": state["nav_3x_eur"],
        "accrued_gross_yield_eur": state["accrued_gross_yield_eur"],
        "realized_basis_pnl_eur": state["realized_basis_pnl_eur"],
        "live_run_rate_net_2x_bp_day": state["live_run_rate"]["net_2x_bp_day"],
        "proprietary_dsv_regime": dsv_info.get("regime", "UNKNOWN"),
        "proprietary_dsv_exposure": dsv_info.get("target_exposure", None),
        "proprietary_fbc_active_entries": len(active_fbc),
        "family5_cdar_brake": f5_alloc.get("cdar_throttle_multiplier", None),
        "deepened_12c_eligible_slots": deep_monitor.get("eligible_slots_now", 0),
        "kill_switch": state["kill_switches"]["status"],
        "real_orders_enabled": REAL_ORDERS_ENABLED,
    })
    state["last_journal_hash"] = entry_hash

    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return state


def verify_journal_chain() -> dict[str, Any]:
    """Verify SHA-256 hash chain integrity of append-only live_paper_journal.jsonl."""
    if not JOURNAL_PATH.exists():
        return {"exists": False, "entries": 0, "valid": False}
    lines = [ln for ln in JOURNAL_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    prev = "GENESIS"
    for idx, ln in enumerate(lines):
        obj = json.loads(ln)
        if obj.get("prev_hash") != prev:
            return {"exists": True, "entries": len(lines), "valid": False, "broken_at": idx}
        claimed = obj.pop("entry_hash", None)
        canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"))
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
        if claimed != expected:
            return {"exists": True, "entries": len(lines), "valid": False, "broken_at": idx}
        prev = claimed
    return {"exists": True, "entries": len(lines), "valid": True, "head_hash": prev}


def main() -> None:
    if "--status" in sys.argv:
        if not STATE_PATH.exists():
            print("No live paper state yet. Run with --tick first.")
            return
        st = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    else:
        st = run_live_paper_tick()

    rr = st["live_run_rate"]
    gate = st["go_real_gate"]
    chain = verify_journal_chain()
    print(f"=== LIVE PAPER PORTFOLIO (PAPER_ONLY | real_orders={st['real_orders_enabled']} | tick #{st['tick_count']} @ {st['last_tick_utc']}) ===")
    print(
        f"Capital: €{st['initial_capital_eur']:.2f} | NAV 1x/2x/3x: €{st['nav_1x_eur']:.2f} / €{st['nav_2x_eur']:.2f} / €{st['nav_3x_eur']:.2f} "
        f"| Entry cost 1x: €{st['entry_cost_1x_eur']:.2f} | Accrued yield: €{st['accrued_gross_yield_eur']:.4f} | Basis MtM: €{st['realized_basis_pnl_eur']:+.4f}"
    )
    print(
        f"Live Run-Rate: gross {rr['gross_apr_pct']:.2f}%/yr ({rr['gross_bp_day']:.2f} bp/d) | "
        f"net 1x/2x/3x = {rr['net_1x_bp_day']:+.2f} / {rr['net_2x_bp_day']:+.2f} / {rr['net_3x_bp_day']:+.2f} bp/d "
        f"(beats 1.52 venue bar @2x = {rr['beats_venue_bar_1_52_at_2x']})"
    )
    print("\nOpen Live Paper Positions:")
    for p in st["positions"]:
        print(
            f"  [{p['id']:22s}] €{p['capital_eur']:6.2f} | APR={p['live_yield_apr_pct']:+6.2f}% "
            f"| entry_cost_1x={p['entry_cost_1x_bp']:5.1f}bp | accrued=€{p['accrued_yield_eur']:.5f} | basis=€{p['mtm_basis_pnl_eur']:+.4f} | {p['instrument']}"
        )
    print(f"\nKill Switches: {st['kill_switches']} | Go-Real Gate: {gate['verdict']} ({gate['unique_utc_days_scored']}/{gate['fast_look_target_days']}d fast)")
    print(f"Journal Chain: {chain}")


if __name__ == "__main__":
    main()
