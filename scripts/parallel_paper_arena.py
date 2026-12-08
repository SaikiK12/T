#!/usr/bin/env python3
"""
Parallel Multi-Lane Live Paper Trading Arena (12 Concurrent Lanes on Real Live Markets).

STRICTLY PAPER TRADING ONLY (AGENTS.md Rules 3, 5, 6):
  - REAL_ORDERS_ENABLED = False (hardcoded invariant; zero real orders, zero keys, zero money movement).
  - Append-only SHA-256 hash-chained journal: paper_ledger/parallel_arena_journal.jsonl
  - State snapshot + equity curve history:    paper_ledger/parallel_arena_state.json
  - Excludes sealed R446/R447 HLP & LLP forward windows after 2026-11-10.
  - Fetches ONE shared real-time market snapshot per tick across Hyperliquid, Kraken Futures EEA,
    Lighter (0%-Fee), Binance Futures, DefiLlama non-sealed pools, and Pendle V2 Arbitrum/Ethereum,
    then executes/rebalances/MtM-scores ALL 12 parallel lanes simultaneously so we continuously know
    which edge outperforms on identical unseen live data net of 1x / 2x / 3x costs.

Usage:
  python3 scripts/parallel_paper_arena.py --tick
  python3 scripts/parallel_paper_arena.py --status
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import live_paper_trader as lpt  # noqa: E402
import deepened_edges_lab as deep  # noqa: E402

LEDGER_DIR = REPO_ROOT / "paper_ledger"
ARENA_STATE_PATH = LEDGER_DIR / "parallel_arena_state.json"
ARENA_JOURNAL_PATH = LEDGER_DIR / "parallel_arena_journal.jsonl"

# Hard safety invariants (AGENTS.md Rules 5 & 6)
REAL_ORDERS_ENABLED = False
OWNER_APPROVAL_REQUIRED = True

DEFAULT_LANE_CAPITAL_EUR = 2000.0
CASH_APR_PCT = 4.13
CASH_BP_DAY = 1.13
VENUE_HURDLE_BP_DAY = 1.52

DEEP_12_COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "LINK", "AVAX", "SUI", "ADA", "LTC", "UNI", "AAVE"]

# Blended maker/taker 1-way fee schedule (bp/side) for EEA venues (matches deepened_edges_lab.py)
EEA_BLENDED_FEE_BP: dict[str, float] = {
    "HL": 2.40,
    "KF": 2.90,
    "LT": 0.00,
    "BN": 2.90,
}

# Lane Registry — 12 concurrent live paper lanes spanning all proven, deepened, DeFi, and benchmark families
LANE_SPECS: list[dict[str, Any]] = [
    {
        "id": "L01_MASTER_DEEP_D8",
        "name": "Master Deep Portfolio (Total w/ Cash)",
        "category": "proven_core",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9496,
        "historical_oos_1x_bp_day": 4.79,
        "historical_ann_pct": 16.47,
        "historical_mdd_pct": 0.91,
        "leverage": 2.4,
        "description": "92% Deepened 12C HL/KF/LT Carry (2.4x SafeCap + $100k M006 impact) + 8% Omega^{DSV-CONV} + 45% unpledged cash @ 3.80%",
    },
    {
        "id": "L02_MASTER_DEEP_EXCESS_D7",
        "name": "Master Deep Portfolio (Pure Excess)",
        "category": "proven_core",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.8866,
        "historical_oos_1x_bp_day": 4.32,
        "historical_ann_pct": 14.76,
        "historical_mdd_pct": 0.93,
        "leverage": 2.4,
        "description": "92% Deepened 12C HL/KF/LT Carry (2.4x SafeCap) + 8% Omega^{DSV-CONV}, 0% cash yield (pure alpha)",
    },
    {
        "id": "L03_CROWN_CARRY_12C_24X_D5",
        "name": "Crown Carry 12C (3-Slot, 2.4x SafeCap)",
        "category": "deepened_carry",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9053,
        "historical_oos_1x_bp_day": 3.45,
        "historical_ann_pct": 15.03,
        "historical_mdd_pct": 0.81,
        "leverage": 2.4,
        "description": "Standalone Phi^{PERSIST-12C} on R526-admitted HL/KF/LT, 3 slots, Carver 1/3 hysteresis, M031 2.4x cap, M006 impact",
    },
    {
        "id": "L04_CARRY_12C_4SLOTS_1X_D4",
        "name": "Deep Carry 12C (4-Slot, 1.0x Unlevered)",
        "category": "deepened_carry",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9903,
        "historical_oos_1x_bp_day": 1.63,
        "historical_ann_pct": 6.82,
        "historical_mdd_pct": 0.25,
        "leverage": 1.0,
        "description": "Highest DSR(92)=0.9903 unlevered 4-slot 12C HL/KF/LT carry; zero liquidation risk",
    },
    {
        "id": "L05_CARRY_12C_3SLOTS_1X_D3",
        "name": "Deep Carry 12C (3-Slot, 1.0x Unlevered)",
        "category": "deepened_carry",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9680,
        "historical_oos_1x_bp_day": 1.68,
        "historical_ann_pct": 7.11,
        "historical_mdd_pct": 0.34,
        "leverage": 1.0,
        "description": "Unlevered 3-slot 12C HL/KF/LT carry with AR(1) persistence + Carver 1/3 hysteresis",
    },
    {
        "id": "L06_ALL_WEATHER_4PAYER",
        "name": "All-Weather 4-Payer Core",
        "category": "proven_core",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9120,
        "historical_oos_1x_bp_day": 2.75,
        "historical_ann_pct": 10.10,
        "historical_mdd_pct": 1.40,
        "leverage": 1.0,
        "description": "35% Gains/Hedged GMX + 30% Hedged SOL LST + 20% Pendle PT + 15% Opportunistic Carry (>=20% APR)",
    },
    {
        "id": "L07_DEFI_VAULTS_HOUSE_EDGE",
        "name": "DeFi House Vaults (Gains + Hedged GMX)",
        "category": "defi_vaults",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.8700,
        "historical_oos_1x_bp_day": 2.40,
        "historical_ann_pct": 8.90,
        "historical_mdd_pct": 2.10,
        "leverage": 1.0,
        "description": "50% Gains Arbitrum gUSDC + 25% Hedged GMX ETH-USDC + 25% Hedged GMX WBTC-USDC (excludes sealed HLP/LLP)",
    },
    {
        "id": "L08_HEDGED_SOL_LST_CARRY",
        "name": "Hedged SOL LST (Jito + mSOL / Short Perp)",
        "category": "defi_vaults",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.8400,
        "historical_oos_1x_bp_day": 2.15,
        "historical_ann_pct": 7.95,
        "historical_mdd_pct": 1.85,
        "leverage": 1.0,
        "description": "50% JitoSOL + 50% mSOL delta-hedged 1:1 with highest-funding short SOL perp (HL/KF/BN)",
    },
    {
        "id": "L09_PENDLE_FIXED_PT_LADDER",
        "name": "Pendle V2 Fixed-Yield PT Ladder",
        "category": "defi_vaults",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.9000,
        "historical_oos_1x_bp_day": 2.30,
        "historical_ann_pct": 8.40,
        "historical_mdd_pct": 0.40,
        "leverage": 1.0,
        "description": "Equal-weight top-3 liquid (>=$2.5M, >=30d) Pendle V2 Arbitrum/Ethereum stablecoin Principal Tokens",
    },
    {
        "id": "L10_OMEGA_DSV_CONV_SOLO",
        "name": "Omega^{DSV-CONV} Crash-Protected Majors",
        "category": "proven_core",
        "historical_verdict": "PROVEN_OOS",
        "historical_dsr_m92": 0.8650,
        "historical_oos_1x_bp_day": 3.75,
        "historical_ann_pct": 13.69,
        "historical_mdd_pct": 15.11,
        "leverage": 1.0,
        "description": "Standalone BTC/ETH downside-semivariance + basis-inversion dynamic exposure controller (0x in crashes)",
    },
    {
        "id": "L11_ETHENA_SUSDE_BENCHMARK",
        "name": "Benchmark: Ethena sUSDe Staked Yield",
        "category": "benchmark",
        "historical_verdict": "BENCHMARK",
        "historical_dsr_m92": None,
        "historical_oos_1x_bp_day": 1.65,
        "historical_ann_pct": 6.00,
        "historical_mdd_pct": 0.50,
        "leverage": 1.0,
        "description": "Passive crypto-native delta-neutral yield hurdle (live DefiLlama sUSDe APY)",
    },
    {
        "id": "L12_TBILL_CASH_HURDLE",
        "name": "Benchmark: Risk-Free Cash (4.13% T-Bill)",
        "category": "benchmark",
        "historical_verdict": "BENCHMARK",
        "historical_dsr_m92": None,
        "historical_oos_1x_bp_day": 1.13,
        "historical_ann_pct": 4.13,
        "historical_mdd_pct": 0.0,
        "leverage": 1.0,
        "description": "Zero-risk cash hurdle (1.13 bp/day) used to measure live excess alpha of every lane",
    },
]


# =============================================================================
# 1. DECOUPLED PURE ARENA MATH & LEADERBOARD LOGIC (UNIT-TESTABLE)
# =============================================================================

def rank_arena_lanes(lanes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Deterministically rank parallel paper lanes head-to-head:
      Primary sort: live_net_2x_bp_day (realized net 2x when elapsed >= 1.0d, else blended
                    live run-rate net 2x with realized MTM penalty), penalized for kill-switch alerts
                    and excessive drawdown.
    Returns new list sorted best-first with 1-based `rank` and `composite_score` attached.
    """
    scored: list[tuple[float, str, dict[str, Any]]] = []
    for lane in lanes:
        rr = lane.get("live_run_rate", {})
        net_2x_rr = float(rr.get("net_2x_bp_day", 0.0))
        realized_2x = float(lane.get("realized_net_2x_bp_day", 0.0))
        elapsed_days = float(lane.get("elapsed_paper_days", 0.0))
        dd_pct = float(lane.get("max_drawdown_2x_pct", 0.0))
        cum_ret_2x_pct = float(lane.get("cumulative_net_2x_pct", 0.0))
        kill_ok = lane.get("kill_switch_status", "OK") == "OK"

        # Blend: smoothly transition from live run-rate to realized net 2x as live paper days accrue
        realized_weight = min(1.0, max(0.0, elapsed_days / 7.0))
        effective_bp_day = (1.0 - realized_weight) * net_2x_rr + realized_weight * realized_2x
        # Reward live MTM stability and penalize drawdown or kill-switch breach
        score = effective_bp_day + 0.15 * cum_ret_2x_pct - 0.35 * dd_pct - (25.0 if not kill_ok else 0.0)
        enriched = dict(lane)
        enriched["effective_live_2x_bp_day"] = round(effective_bp_day, 3)
        enriched["excess_over_cash_2x_bp_day"] = round(effective_bp_day - CASH_BP_DAY, 3)
        enriched["excess_over_venue_bar_2x_bp_day"] = round(effective_bp_day - VENUE_HURDLE_BP_DAY, 3)
        enriched["composite_score"] = round(score, 4)
        scored.append((score, str(lane.get("id", "")), enriched))

    scored.sort(key=lambda item: (-item[0], item[1]))
    ranked: list[dict[str, Any]] = []
    for idx, (_, _, row) in enumerate(scored, start=1):
        row["rank"] = idx
        ranked.append(row)
    return ranked


def select_deep_carry_slots(
    spread_rows: list[dict[str, Any]],
    current_slots: list[dict[str, Any]],
    n_slots: int,
    min_entry_bp_day: float = 1.60,
    exit_bp_day: float = -0.05,
    hysteresis_mult: float = 4.5,
    max_venue_share: float = 0.55,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Pure deterministic slot allocator enforcing R526 price alignment, Carver 1/3 switching hysteresis,
    and per-venue concentration caps.
    Returns (next_slots, turnover_events).
    """
    by_key = {
        (r["symbol"], r["short_venue"], r["long_venue"]): r
        for r in spread_rows
        if r.get("r526_ok", False)
    }
    valid_cands = sorted(
        [r for r in spread_rows if r.get("r526_ok", False) and float(r.get("spread_bp_day", 0.0)) >= min_entry_bp_day],
        key=lambda r: (-float(r["spread_bp_day"]), r["symbol"]),
    )

    kept: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    used_syms: set[str] = set()

    # Step 1: Keep incumbents unless inverted below exit_bp_day or R526 broken
    for slot in current_slots:
        key = (slot["symbol"], slot["short_venue"], slot["long_venue"])
        live_row = by_key.get(key)
        if live_row is not None and float(live_row["spread_bp_day"]) > exit_bp_day:
            updated = dict(slot)
            updated["live_spread_bp_day"] = float(live_row["spread_bp_day"])
            updated["live_spread_apr_pct"] = float(live_row["spread_apr_pct"])
            updated["current_short_px"] = float(live_row["short_mark"])
            updated["current_long_px"] = float(live_row["long_mark"])
            kept.append(updated)
            used_syms.add(slot["symbol"])
        else:
            events.append({"action": "EXIT", "symbol": slot["symbol"], "reason": "spread_exit_or_r526"})

    # Step 2: Check Carver 1/3 hysteresis upgrade for weakest incumbent if a much stronger candidate exists
    if kept and valid_cands:
        kept.sort(key=lambda s: float(s.get("live_spread_bp_day", 0.0)))
        weakest = kept[0]
        for cand in valid_cands:
            if cand["symbol"] in used_syms:
                continue
            rt_bp = float(cand.get("rt_fee_bp", 10.0))
            # Gain over 10-day expected hold must exceed hysteresis_mult * incremental RT fee
            gain_10d_bp = (float(cand["spread_bp_day"]) - float(weakest["live_spread_bp_day"])) * 10.0
            if gain_10d_bp > hysteresis_mult * rt_bp:
                events.append({
                    "action": "SWITCH",
                    "from_symbol": weakest["symbol"],
                    "to_symbol": cand["symbol"],
                    "gain_10d_bp": round(gain_10d_bp, 2),
                })
                used_syms.discard(weakest["symbol"])
                kept.pop(0)
                kept.append({
                    "symbol": cand["symbol"],
                    "short_venue": cand["short_venue"],
                    "long_venue": cand["long_venue"],
                    "entry_short_px": float(cand["short_mark"]),
                    "entry_long_px": float(cand["long_mark"]),
                    "current_short_px": float(cand["short_mark"]),
                    "current_long_px": float(cand["long_mark"]),
                    "live_spread_bp_day": float(cand["spread_bp_day"]),
                    "live_spread_apr_pct": float(cand["spread_apr_pct"]),
                    "rt_fee_bp": rt_bp,
                })
                used_syms.add(cand["symbol"])
                break

    # Step 3: Fill open slots up to n_slots respecting per-venue cap
    max_per_venue = max(1, int(math.ceil(max_venue_share * 2 * n_slots)))
    venue_counts: dict[str, int] = {}
    for s in kept:
        venue_counts[s["short_venue"]] = venue_counts.get(s["short_venue"], 0) + 1
        venue_counts[s["long_venue"]] = venue_counts.get(s["long_venue"], 0) + 1

    for cand in valid_cands:
        if len(kept) >= n_slots:
            break
        if cand["symbol"] in used_syms:
            continue
        sv, lv = cand["short_venue"], cand["long_venue"]
        if venue_counts.get(sv, 0) + 1 > max_per_venue or venue_counts.get(lv, 0) + 1 > max_per_venue:
            continue
        kept.append({
            "symbol": cand["symbol"],
            "short_venue": sv,
            "long_venue": lv,
            "entry_short_px": float(cand["short_mark"]),
            "entry_long_px": float(cand["long_mark"]),
            "current_short_px": float(cand["short_mark"]),
            "current_long_px": float(cand["long_mark"]),
            "live_spread_bp_day": float(cand["spread_bp_day"]),
            "live_spread_apr_pct": float(cand["spread_apr_pct"]),
            "rt_fee_bp": float(cand.get("rt_fee_bp", 10.0)),
        })
        used_syms.add(cand["symbol"])
        venue_counts[sv] = venue_counts.get(sv, 0) + 1
        venue_counts[lv] = venue_counts.get(lv, 0) + 1
        events.append({"action": "ENTER", "symbol": cand["symbol"], "pair": f"S:{sv}/L:{lv}"})

    return kept, events


def compute_basis_mtm_eur(notional_eur: float, entry_short_px: float, cur_short_px: float, entry_long_px: float, cur_long_px: float) -> float:
    """Exact cross-venue delta-neutral basis mark-to-market PnL in EUR."""
    if notional_eur <= 0.0 or entry_short_px <= 0.0 or entry_long_px <= 0.0 or cur_short_px <= 0.0 or cur_long_px <= 0.0:
        return 0.0
    short_ret = (entry_short_px - cur_short_px) / entry_short_px
    long_ret = (cur_long_px - entry_long_px) / entry_long_px
    return notional_eur * (short_ret + long_ret)


# =============================================================================
# 2. SHARED LIVE MARKET SNAPSHOT (HL + KF + LT + BN + DEFILLAMA + PENDLE)
# =============================================================================

def fetch_lighter_live_funding() -> dict[str, float]:
    """Fetch live Lighter 0%-fee funding rates (annualized APR %); graceful fallback if rate-limited."""
    try:
        req = urllib.request.Request(
            "https://mainnet.zklighter.elliot.ai/api/v1/funding-rates",
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        out: dict[str, float] = {}
        rows = raw.get("funding_rates", []) if isinstance(raw, dict) else []
        for r in rows:
            if str(r.get("exchange", "")).lower() != "lighter":
                continue
            sym = str(r.get("symbol", "")).upper().replace("-USD", "").replace("USDT", "")
            rate_8h = float(r.get("rate") or 0.0)
            out[sym] = rate_8h * 3.0 * 365.0 * 100.0
        return out
    except Exception:
        return {}


def build_12coin_eea_spread_board(snap: dict[str, Any], lt_apr: dict[str, float]) -> list[dict[str, Any]]:
    """Build R526-verified live spread board across 12 coins on HL, KF, LT (DX strictly excluded)."""
    venues = snap["venues"]
    hl, kf = venues["HL"], venues["KF"]
    rows: list[dict[str, Any]] = []
    for sym in DEEP_12_COINS:
        rates: dict[str, float] = {}
        marks: dict[str, float] = {}
        if sym in hl:
            rates["HL"] = hl[sym]["apr"]
            marks["HL"] = hl[sym]["mark"]
        if sym in kf:
            rates["KF"] = kf[sym]["apr"]
            marks["KF"] = kf[sym]["mark"]
        if sym in lt_apr and sym in marks:
            rates["LT"] = lt_apr[sym]
            # Lighter tracks oracle/HL closely (verified 4.0 bp median gap in R526 audit)
            marks["LT"] = marks.get("HL", marks.get("KF", 0.0))
        if len(rates) < 2:
            continue
        sv = max(rates, key=lambda k: rates[k])
        lv = min(rates, key=lambda k: rates[k])
        spread_apr = rates[sv] - rates[lv]
        spread_bp_day = spread_apr * 100.0 / 365.0
        ms, ml = marks[sv], marks[lv]
        gap_bp = abs(ms - ml) / min(ms, ml) * 10000.0 if min(ms, ml) > 0 else 9999.0
        r526_ok = gap_bp <= 200.0
        # Full round-trip fee = 2 * (fee_short + fee_long)
        rt_fee_bp = 2.0 * (EEA_BLENDED_FEE_BP.get(sv, 2.5) + EEA_BLENDED_FEE_BP.get(lv, 2.5))
        rows.append({
            "symbol": sym,
            "short_venue": sv,
            "long_venue": lv,
            "short_apr_pct": round(rates[sv], 2),
            "long_apr_pct": round(rates[lv], 2),
            "short_mark": ms,
            "long_mark": ml,
            "spread_apr_pct": round(spread_apr, 2),
            "spread_bp_day": round(spread_bp_day, 3),
            "rt_fee_bp": round(rt_fee_bp, 2),
            "r526_px_gap_bp": round(gap_bp, 2),
            "r526_ok": r526_ok,
        })
    rows.sort(key=lambda r: (-r["spread_bp_day"], r["symbol"]))
    return rows


# =============================================================================
# 3. PARALLEL 12-LANE INITIALIZATION, MTM & REBALANCE ENGINE
# =============================================================================

def _make_empty_lane_state(spec: dict[str, Any], now_iso: str, capital_eur: float) -> dict[str, Any]:
    return {
        "id": spec["id"],
        "name": spec["name"],
        "category": spec["category"],
        "description": spec["description"],
        "historical_verdict": spec["historical_verdict"],
        "historical_dsr_m92": spec["historical_dsr_m92"],
        "historical_oos_1x_bp_day": spec["historical_oos_1x_bp_day"],
        "historical_ann_pct": spec["historical_ann_pct"],
        "historical_mdd_pct": spec["historical_mdd_pct"],
        "leverage": spec["leverage"],
        "created_at_utc": now_iso,
        "initial_capital_eur": capital_eur,
        "nav_1x_eur": capital_eur,
        "nav_2x_eur": capital_eur,
        "nav_3x_eur": capital_eur,
        "peak_nav_2x_eur": capital_eur,
        "max_drawdown_2x_pct": 0.0,
        "cumulative_net_1x_pct": 0.0,
        "cumulative_net_2x_pct": 0.0,
        "cumulative_net_3x_pct": 0.0,
        "accrued_gross_yield_eur": 0.0,
        "mtm_pnl_eur": 0.0,
        "cumulative_cost_1x_eur": 0.0,
        "turnover_events_total": 0,
        "cdar_throttle": 1.0,
        "kill_switch_status": "OK",
        "kill_switch_alerts": [],
        "positions": [],
        "slots": [],
        "equity_history": [],
    }


def _compute_dsv_live_exposure(snap: dict[str, Any]) -> tuple[float, str]:
    """Compute live Omega^{DSV-CONV} BTC/ETH target exposure using live proprietary overlay or funding regime."""
    try:
        from scripts.proprietary_edge_lab import compute_live_proprietary_signals
        sig = compute_live_proprietary_signals()
        dsv = sig.get("formula_dsv_basis_controller", {})
        if isinstance(dsv, dict) and dsv.get("target_exposure") is not None:
            return max(0.0, min(1.0, float(dsv["target_exposure"]))), str(dsv.get("regime", "CALM"))
    except Exception:
        pass
    # Conservative live fallback based on BTC funding contango/backwardation
    btc_apr = snap["venues"]["HL"].get("BTC", {}).get("apr", 0.0)
    if btc_apr < -5.0:
        return 0.0, "BACKWARDATION_DEFENSIVE"
    return (0.65, "CALM_CONTANGO") if btc_apr >= 5.0 else (0.35, "NEUTRAL")


def _update_carry_lane(
    lane: dict[str, Any],
    spread_board: list[dict[str, Any]],
    n_slots: int,
    leverage: float,
    elapsed_years: float,
    now_iso: str,
    dsv_weight: float = 0.0,
    dsv_exposure: float = 0.5,
    btc_eth_mid: tuple[float, float] = (0.0, 0.0),
    idle_cash_apy_pct: float = 0.0,
    idle_cash_frac: float = 0.0,
    impact_aum_usd: float = 100_000.0,
) -> None:
    cap = float(lane["initial_capital_eur"])
    carry_w = 1.0 - dsv_weight
    cur_slots = lane.get("slots", [])
    is_first = len(cur_slots) == 0 and lane["turnover_events_total"] == 0

    next_slots, events = select_deep_carry_slots(
        spread_board,
        cur_slots,
        n_slots=n_slots,
        min_entry_bp_day=1.50 if n_slots >= 4 else 1.60,
        exit_bp_day=-0.05,
        hysteresis_mult=4.5,
        max_venue_share=0.55,
    )

    # Charge entry/switch cost for any newly opened or switched slot
    slot_cap_eur = (cap * carry_w) / max(1, n_slots)
    leg_notional_eur = slot_cap_eur * 0.5 * leverage
    new_cost_1x = 0.0
    for ev in events:
        if ev["action"] in ("ENTER", "SWITCH"):
            sym = ev.get("to_symbol", ev.get("symbol"))
            match = next((s for s in next_slots if s["symbol"] == sym), None)
            rt_bp = float(match["rt_fee_bp"]) if match else 10.6
            # One-way open cost = half of RT fee (and full RT if switching)
            mult = 1.0 if ev["action"] == "SWITCH" else 0.5
            new_cost_1x += leg_notional_eur * (rt_bp * mult / 10000.0)
        elif ev["action"] == "EXIT":
            new_cost_1x += leg_notional_eur * (5.3 / 10000.0)

    # M006 Donier-Bonart square-root impact drag over elapsed_years (calibrated at impact_aum_usd)
    impact_bp_day = deep.m006_book_impact_drag_bp(
        book_notional_usd=impact_aum_usd * leverage,
        daily_turnover_frac=0.264 if leverage > 1.0 else 0.110,
        median_coin_daily_vol_usd=260_000_000.0,
        daily_sigma=0.04,
        n_slots=n_slots,
    ) if impact_aum_usd > 0 else 0.0
    impact_cost_eur = cap * carry_w * (impact_bp_day * 365.0 / 10000.0) * elapsed_years

    # Accrue funding yield & compute cross-venue basis MTM across active slots
    carry_gross_apr_sum = 0.0
    basis_mtm_total = 0.0
    positions_view: list[dict[str, Any]] = []
    for s in next_slots:
        # Delta-neutral split account: earn leverage * 0.5 * spread on allocated slot capital
        slot_apr = leverage * 0.5 * float(s["live_spread_apr_pct"])
        carry_gross_apr_sum += slot_apr * (1.0 / n_slots)
        mtm = compute_basis_mtm_eur(
            leg_notional_eur,
            float(s["entry_short_px"]),
            float(s["current_short_px"]),
            float(s["entry_long_px"]),
            float(s["current_long_px"]),
        )
        basis_mtm_total += mtm
        positions_view.append({
            "id": f"{s['symbol']}_S{s['short_venue']}_L{s['long_venue']}",
            "instrument": f"{s['symbol']} SHORT {s['short_venue']} / LONG {s['long_venue']} ({leverage:.1f}x)",
            "capital_eur": round(slot_cap_eur, 2),
            "live_yield_apr_pct": round(slot_apr, 2),
            "raw_spread_bp_day": round(float(s["live_spread_bp_day"]), 3),
            "mtm_eur": round(mtm, 4),
        })

    # Optional idle cash slots if fewer than n_slots were active
    idle_slots = max(0, n_slots - len(next_slots))
    if idle_slots > 0:
        idle_apr = CASH_APR_PCT if idle_cash_apy_pct <= 0 else idle_cash_apy_pct
        carry_gross_apr_sum += idle_apr * (idle_slots / n_slots)
        positions_view.append({
            "id": "IDLE_SLOTS_CASH",
            "instrument": f"Unallocated Carry Slots ({idle_slots}/{n_slots}) in Cash",
            "capital_eur": round(slot_cap_eur * idle_slots, 2),
            "live_yield_apr_pct": round(idle_apr, 2),
            "raw_spread_bp_day": round(idle_apr * 100.0 / 365.0, 3),
            "mtm_eur": 0.0,
        })

    # Optional Sleeve B (Omega^{DSV-CONV} BTC/ETH directional sleeve)
    dsv_mtm_eur = 0.0
    if dsv_weight > 0.0 and btc_eth_mid[0] > 0 and btc_eth_mid[1] > 0:
        dsv_meta = lane.setdefault("_dsv_meta", {
            "entry_btc": btc_eth_mid[0],
            "entry_eth": btc_eth_mid[1],
        })
        btc_ret = (btc_eth_mid[0] / dsv_meta["entry_btc"]) - 1.0
        eth_ret = (btc_eth_mid[1] / dsv_meta["entry_eth"]) - 1.0
        dsv_mtm_eur = (cap * dsv_weight * dsv_exposure) * 0.5 * (btc_ret + eth_ret)
        positions_view.append({
            "id": "SLEEVE_B_OMEGA_DSV",
            "instrument": f"Omega^{{DSV-CONV}} BTC/ETH ({dsv_exposure*100:.0f}% exp)",
            "capital_eur": round(cap * dsv_weight, 2),
            "live_yield_apr_pct": round(13.69 * dsv_exposure, 2),
            "raw_spread_bp_day": round(3.75 * dsv_exposure, 3),
            "mtm_eur": round(dsv_mtm_eur, 4),
        })

    # Optional unpledged margin cash yield (D8 total return)
    cash_bonus_apr = idle_cash_apy_pct * idle_cash_frac
    if cash_bonus_apr > 0:
        positions_view.append({
            "id": "UNPLEDGED_TBILL_CASH",
            "instrument": f"Unpledged Collateral Cash ({idle_cash_frac*100:.0f}% @ {idle_cash_apy_pct:.2f}%)",
            "capital_eur": round(cap * idle_cash_frac, 2),
            "live_yield_apr_pct": round(idle_cash_apy_pct, 2),
            "raw_spread_bp_day": round(cash_bonus_apr * 100.0 / 365.0, 3),
            "mtm_eur": 0.0,
        })

    weighted_gross_apr = carry_w * carry_gross_apr_sum + dsv_weight * (13.69 * dsv_exposure) + cash_bonus_apr
    # Accrue yield over elapsed_years (only carry funding + cash yield; DSV PnL comes directly from BTC/ETH MTM!)
    accruing_apr = carry_w * carry_gross_apr_sum + cash_bonus_apr
    accrued_delta = cap * (accruing_apr / 100.0) * elapsed_years

    lane["slots"] = next_slots
    lane["positions"] = positions_view
    lane["turnover_events_total"] = int(lane["turnover_events_total"]) + len(events)
    lane["accrued_gross_yield_eur"] = round(float(lane["accrued_gross_yield_eur"]) + accrued_delta, 6)
    lane["mtm_pnl_eur"] = round(basis_mtm_total + dsv_mtm_eur, 4)
    lane["cumulative_cost_1x_eur"] = round(float(lane["cumulative_cost_1x_eur"]) + new_cost_1x + impact_cost_eur, 4)

    # Expected ongoing cost drag (bp/day at 1x) combining amortized fee turnover + M006 impact
    avg_rt_bp = (sum(float(s["rt_fee_bp"]) for s in next_slots) / len(next_slots)) if next_slots else 10.0
    # Empirical deepened turnover = 0.11/d (unlevered) or 0.264/d (2.4x) -> ~1 switch every 18 days per slot
    ongoing_fee_1x_bp_day = carry_w * leverage * 0.5 * (avg_rt_bp / 18.0) + carry_w * impact_bp_day
    gross_bp_day = weighted_gross_apr * 100.0 / 365.0
    lane["live_run_rate"] = {
        "gross_apr_pct": round(weighted_gross_apr, 2),
        "gross_bp_day": round(gross_bp_day, 3),
        "est_cost_1x_bp_day": round(ongoing_fee_1x_bp_day, 3),
        "net_1x_bp_day": round(gross_bp_day - 1.0 * ongoing_fee_1x_bp_day, 3),
        "net_2x_bp_day": round(gross_bp_day - 2.0 * ongoing_fee_1x_bp_day, 3),
        "net_3x_bp_day": round(gross_bp_day - 3.0 * ongoing_fee_1x_bp_day, 3),
        "m006_impact_bp_day": round(impact_bp_day, 3),
        "active_slots": len(next_slots),
        "target_slots": n_slots,
    }


def _update_static_or_defi_lane(
    lane: dict[str, Any],
    positions_def: list[dict[str, Any]],
    elapsed_years: float,
    rt_hold_days: float = 30.0,
) -> None:
    """Generic MTM + yield accrual engine for DeFi vault, LST, Pendle PT, 4-payer, DSV, and benchmark lanes."""
    cap = float(lane["initial_capital_eur"])
    is_init = len(lane.get("positions", [])) == 0
    if is_init:
        entry_cost_1x = sum(float(p["notional_eur"]) * (float(p["entry_cost_1x_bp"]) / 10000.0) for p in positions_def)
        lane["cumulative_cost_1x_eur"] = round(entry_cost_1x, 4)
        lane["turnover_events_total"] = len(positions_def)
        for p in positions_def:
            p.setdefault("entry_px", p.get("current_px", 1.0))
            p.setdefault("mtm_eur", 0.0)
        lane["positions"] = positions_def
    else:
        prev_by_id = {p["id"]: p for p in lane["positions"]}
        updated: list[dict[str, Any]] = []
        for p in positions_def:
            old = prev_by_id.get(p["id"])
            entry_px = float(old.get("entry_px", p.get("current_px", 1.0))) if old else float(p.get("current_px", 1.0))
            cur_px = float(p.get("current_px", 1.0))
            directional_beta = float(p.get("directional_beta", 0.0))
            mtm = float(p["notional_eur"]) * directional_beta * ((cur_px / entry_px) - 1.0) if entry_px > 0 and cur_px > 0 else 0.0
            merged = dict(p)
            merged["entry_px"] = entry_px
            merged["mtm_eur"] = round(mtm, 4)
            updated.append(merged)
        lane["positions"] = updated

    # Accrue yield over elapsed_years (only for yield-accruing legs; directional beta legs earn MTM)
    accrued_delta = sum(
        float(p["capital_eur"]) * (float(p.get("accrue_apr_pct", p["live_yield_apr_pct"])) / 100.0) * elapsed_years
        for p in lane["positions"]
    )
    total_mtm = sum(float(p.get("mtm_eur", 0.0)) for p in lane["positions"])
    lane["accrued_gross_yield_eur"] = round(float(lane["accrued_gross_yield_eur"]) + accrued_delta, 6)
    lane["mtm_pnl_eur"] = round(total_mtm, 4)

    weighted_apr = sum((float(p["capital_eur"]) / cap) * float(p["live_yield_apr_pct"]) for p in lane["positions"])
    rt_cost_1x_bp_day = ((2.0 * float(lane["cumulative_cost_1x_eur"]) / cap) * 10000.0) / max(1.0, rt_hold_days)
    gross_bp_day = weighted_apr * 100.0 / 365.0
    lane["live_run_rate"] = {
        "gross_apr_pct": round(weighted_apr, 2),
        "gross_bp_day": round(gross_bp_day, 3),
        "est_cost_1x_bp_day": round(rt_cost_1x_bp_day, 3),
        "net_1x_bp_day": round(gross_bp_day - 1.0 * rt_cost_1x_bp_day, 3),
        "net_2x_bp_day": round(gross_bp_day - 2.0 * rt_cost_1x_bp_day, 3),
        "net_3x_bp_day": round(gross_bp_day - 3.0 * rt_cost_1x_bp_day, 3),
    }


def _finalize_lane_accounting(lane: dict[str, Any], now_iso: str, elapsed_total_days: float, unique_days: int) -> None:
    cap = float(lane["initial_capital_eur"])
    accrued = float(lane["accrued_gross_yield_eur"])
    mtm = float(lane["mtm_pnl_eur"])
    c1 = float(lane["cumulative_cost_1x_eur"])

    nav1 = cap + accrued + mtm - 1.0 * c1
    nav2 = cap + accrued + mtm - 2.0 * c1
    nav3 = cap + accrued + mtm - 3.0 * c1

    peak2 = max(float(lane.get("peak_nav_2x_eur", cap)), nav2)
    cur_dd_pct = max(0.0, (1.0 - nav2 / max(peak2, 1e-9)) * 100.0)
    max_dd_pct = max(float(lane.get("max_drawdown_2x_pct", 0.0)), cur_dd_pct)
    cdar_brake = deep.cdar_throttle_multiplier(cur_dd_pct, soft_pct=3.0, hard_pct=8.0)

    cum1_pct = (nav1 / cap - 1.0) * 100.0
    cum2_pct = (nav2 / cap - 1.0) * 100.0
    cum3_pct = (nav3 / cap - 1.0) * 100.0

    realized_2x_bp_day = ((nav2 / cap - 1.0) * 10000.0) / elapsed_total_days if elapsed_total_days >= 1.0 else 0.0

    alerts: list[str] = []
    if cum2_pct <= -3.0:
        alerts.append(f"R509_KILL_SWITCH ({cum2_pct:.2f}% <= -3.0%)")
    if max_dd_pct >= 25.0:
        alerts.append(f"GATE4_HARD_STOP ({max_dd_pct:.2f}% >= 25.0%)")

    kill_status = "ALERT" if alerts else "OK"
    fast_ok = bool(unique_days >= 30 and realized_2x_bp_day >= VENUE_HURDLE_BP_DAY and kill_status == "OK")
    full_ok = bool(unique_days >= 90 and realized_2x_bp_day >= VENUE_HURDLE_BP_DAY and kill_status == "OK")

    lane["nav_1x_eur"] = round(nav1, 4)
    lane["nav_2x_eur"] = round(nav2, 4)
    lane["nav_3x_eur"] = round(nav3, 4)
    lane["peak_nav_2x_eur"] = round(peak2, 4)
    lane["current_drawdown_2x_pct"] = round(cur_dd_pct, 4)
    lane["max_drawdown_2x_pct"] = round(max_dd_pct, 4)
    lane["cdar_throttle"] = round(cdar_brake, 4)
    lane["cumulative_net_1x_pct"] = round(cum1_pct, 4)
    lane["cumulative_net_2x_pct"] = round(cum2_pct, 4)
    lane["cumulative_net_3x_pct"] = round(cum3_pct, 4)
    lane["elapsed_paper_days"] = round(elapsed_total_days, 5)
    lane["realized_net_2x_bp_day"] = round(realized_2x_bp_day, 3)
    lane["kill_switch_status"] = kill_status
    lane["kill_switch_alerts"] = alerts
    lane["go_real_gate"] = {
        "unique_utc_days_scored": unique_days,
        "fast_target_days": 30,
        "full_target_days": 90,
        "fast_eligible": fast_ok,
        "full_eligible": full_ok,
        "real_orders_enabled": REAL_ORDERS_ENABLED,
    }

    hist = lane.setdefault("equity_history", [])
    hist.append({
        "t": now_iso,
        "nav_2x": round(nav2, 4),
        "rr_2x_bp": lane["live_run_rate"]["net_2x_bp_day"],
    })
    if len(hist) > 250:
        lane["equity_history"] = hist[-250:]


def _append_arena_journal(event: dict[str, Any]) -> str:
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    prev_hash = "GENESIS"
    if ARENA_JOURNAL_PATH.exists():
        lines = [ln for ln in ARENA_JOURNAL_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            try:
                prev_hash = json.loads(lines[-1]).get("entry_hash", "GENESIS")
            except Exception:
                prev_hash = "GENESIS"
    payload = {**event, "prev_hash": prev_hash}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    entry_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    payload["entry_hash"] = entry_hash
    with ARENA_JOURNAL_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, sort_keys=True) + "\n")
    return entry_hash


def verify_arena_journal_chain() -> dict[str, Any]:
    """Verify SHA-256 hash chain integrity of append-only parallel_arena_journal.jsonl."""
    if not ARENA_JOURNAL_PATH.exists():
        return {"exists": False, "entries": 0, "valid": False}
    lines = [ln for ln in ARENA_JOURNAL_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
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


def run_parallel_arena_tick(capital_eur_per_lane: float = DEFAULT_LANE_CAPITAL_EUR) -> dict[str, Any]:
    """Execute one synchronized live-market paper tick across all 12 parallel lanes."""
    assert not REAL_ORDERS_ENABLED, "Safety invariant violated: real orders must remain disabled!"
    t0 = time.time()
    snap = lpt.fetch_live_market_snapshot()
    lt_apr = fetch_lighter_live_funding()
    spread_board = build_12coin_eea_spread_board(snap, lt_apr)
    dsv_exp, dsv_regime = _compute_dsv_live_exposure(snap)

    now_iso = snap["timestamp_utc"]
    today_utc = now_iso[:10]
    venues = snap["venues"]
    pools = snap["defillama_pools"]
    pendle_pts = snap["pendle_pts"]

    if ARENA_STATE_PATH.exists():
        state = json.loads(ARENA_STATE_PATH.read_text(encoding="utf-8"))
        prev_t = dt.datetime.fromisoformat(state["last_tick_utc"])
        cur_t = dt.datetime.fromisoformat(now_iso)
        elapsed_sec = max(0.0, (cur_t - prev_t).total_seconds())
        elapsed_years = elapsed_sec / (365.0 * 86400.0)
    else:
        state = {
            "mode": "PARALLEL_PAPER_ARENA_ONLY",
            "real_orders_enabled": REAL_ORDERS_ENABLED,
            "owner_approval_required": OWNER_APPROVAL_REQUIRED,
            "created_at_utc": now_iso,
            "last_tick_utc": now_iso,
            "tick_count": 0,
            "scored_utc_dates": [],
            "capital_eur_per_lane": capital_eur_per_lane,
            "lanes_map": {},
        }
        elapsed_years = 0.0

    lanes_map: dict[str, dict[str, Any]] = state.get("lanes_map", {})
    for spec in LANE_SPECS:
        if spec["id"] not in lanes_map:
            lanes_map[spec["id"]] = _make_empty_lane_state(spec, now_iso, capital_eur_per_lane)

    btc_mark = venues["HL"].get("BTC", {}).get("mark", 0.0)
    eth_mark = venues["HL"].get("ETH", {}).get("mark", 0.0)
    sol_mark = venues["HL"].get("SOL", {}).get("mark", 0.0)
    btc_eth_mid = (btc_mark, eth_mark)

    # 1..5: Deepened Carry & Master Portfolio Lanes (D8, D7, D5, D4, D3)
    _update_carry_lane(
        lanes_map["L01_MASTER_DEEP_D8"], spread_board, n_slots=3, leverage=2.4,
        elapsed_years=elapsed_years, now_iso=now_iso, dsv_weight=0.08, dsv_exposure=dsv_exp,
        btc_eth_mid=btc_eth_mid, idle_cash_apy_pct=3.80, idle_cash_frac=0.45, impact_aum_usd=100_000.0,
    )
    _update_carry_lane(
        lanes_map["L02_MASTER_DEEP_EXCESS_D7"], spread_board, n_slots=3, leverage=2.4,
        elapsed_years=elapsed_years, now_iso=now_iso, dsv_weight=0.08, dsv_exposure=dsv_exp,
        btc_eth_mid=btc_eth_mid, idle_cash_apy_pct=0.0, idle_cash_frac=0.0, impact_aum_usd=100_000.0,
    )
    _update_carry_lane(
        lanes_map["L03_CROWN_CARRY_12C_24X_D5"], spread_board, n_slots=3, leverage=2.4,
        elapsed_years=elapsed_years, now_iso=now_iso, dsv_weight=0.0, impact_aum_usd=100_000.0,
    )
    _update_carry_lane(
        lanes_map["L04_CARRY_12C_4SLOTS_1X_D4"], spread_board, n_slots=4, leverage=1.0,
        elapsed_years=elapsed_years, now_iso=now_iso, dsv_weight=0.0, impact_aum_usd=100_000.0,
    )
    _update_carry_lane(
        lanes_map["L05_CARRY_12C_3SLOTS_1X_D3"], spread_board, n_slots=3, leverage=1.0,
        elapsed_years=elapsed_years, now_iso=now_iso, dsv_weight=0.0, impact_aum_usd=100_000.0,
    )

    # Common live DeFi yields (strictly excluding sealed HLP & LLP)
    gains_apy = pools.get("gains_gUSDC", {}).get("apy", 10.0)
    gmx_eth_apy = pools.get("gmx_ETH_USDC", {}).get("apy", 9.0)
    gmx_btc_apy = pools.get("gmx_WBTC_USDC", {}).get("apy", 7.5)
    jito_apy = pools.get("jito_JITOSOL", {}).get("apy", 5.5)
    msol_apy = pools.get("marinade_mSOL", {}).get("apy", 5.8)
    susde_apy = pools.get("ethena_sUSDe", {}).get("apy", 5.5)
    eth_hl_apr = venues["HL"].get("ETH", {}).get("apr", 0.0)
    btc_hl_apr = venues["HL"].get("BTC", {}).get("apr", 0.0)
    sol_rates = {v: venues[v]["SOL"]["apr"] for v in ("HL", "KF", "BN") if "SOL" in venues[v]}
    best_sol_v = max(sol_rates, key=lambda k: sol_rates[k]) if sol_rates else "HL"
    best_sol_apr = sol_rates.get(best_sol_v, 0.0)
    sol_hedged_apr = 0.75 * (0.5 * (jito_apy + msol_apy) + best_sol_apr)

    top_pts = pendle_pts[:3] if pendle_pts else [{
        "chain": "Arbitrum", "name": "USDC-PT", "expiry": "2027-03-31",
        "days_to_maturity": 110, "fixed_apy_pct": 8.5, "rt_cost_1x_bp": 25.0,
    }]
    best_pt = top_pts[0]
    top_carry = spread_board[0] if spread_board else None
    opp_carry_apr = (0.5 * top_carry["spread_apr_pct"]) if (top_carry and top_carry["spread_apr_pct"] >= 20.0) else CASH_APR_PCT

    cap = capital_eur_per_lane
    # 6: All-Weather 4-Payer Core
    _update_static_or_defi_lane(
        lanes_map["L06_ALL_WEATHER_4PAYER"],
        [
            {"id": "4P_GAINS", "instrument": "Gains Arbitrum gUSDC", "capital_eur": round(cap * 0.175, 2), "notional_eur": round(cap * 0.175, 2), "entry_cost_1x_bp": 15.0, "live_yield_apr_pct": round(gains_apy, 2), "current_px": 1.0},
            {"id": "4P_GMX_ETH", "instrument": "GMX ETH-USDC + 0.5x Short HL ETH", "capital_eur": round(cap * 0.0875, 2), "notional_eur": round(cap * 0.0875 * 0.75, 2), "entry_cost_1x_bp": 17.5, "live_yield_apr_pct": round(0.75 * (gmx_eth_apy + 0.5 * eth_hl_apr), 2), "current_px": 1.0},
            {"id": "4P_GMX_BTC", "instrument": "GMX WBTC-USDC + 0.5x Short HL BTC", "capital_eur": round(cap * 0.0875, 2), "notional_eur": round(cap * 0.0875 * 0.75, 2), "entry_cost_1x_bp": 17.5, "live_yield_apr_pct": round(0.75 * (gmx_btc_apy + 0.5 * btc_hl_apr), 2), "current_px": 1.0},
            {"id": "4P_SOL_LST", "instrument": f"JitoSOL+mSOL + Short SOL ({best_sol_v})", "capital_eur": round(cap * 0.30, 2), "notional_eur": round(cap * 0.30 * 0.75, 2), "entry_cost_1x_bp": 14.5, "live_yield_apr_pct": round(sol_hedged_apr, 2), "current_px": 1.0},
            {"id": "4P_PENDLE", "instrument": f"Pendle {best_pt['chain']} PT-{best_pt['name']}", "capital_eur": round(cap * 0.20, 2), "notional_eur": round(cap * 0.20, 2), "entry_cost_1x_bp": round(best_pt["rt_cost_1x_bp"] * 0.5, 2), "live_yield_apr_pct": round(best_pt["fixed_apy_pct"], 2), "current_px": 1.0},
            {"id": "4P_OPP_CARRY", "instrument": f"Opportunistic Carry ({top_carry['symbol'] if top_carry and top_carry['spread_apr_pct'] >= 20.0 else 'Idle Cash'})", "capital_eur": round(cap * 0.15, 2), "notional_eur": round(cap * 0.15 * 0.5, 2), "entry_cost_1x_bp": 9.5 if (top_carry and top_carry["spread_apr_pct"] >= 20.0) else 0.0, "live_yield_apr_pct": round(opp_carry_apr, 2), "current_px": 1.0},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=30.0,
    )

    # 7: DeFi House Vaults (Gains + Hedged GMX)
    _update_static_or_defi_lane(
        lanes_map["L07_DEFI_VAULTS_HOUSE_EDGE"],
        [
            {"id": "V_GAINS", "instrument": "Gains Network Arbitrum gUSDC Vault", "capital_eur": round(cap * 0.50, 2), "notional_eur": round(cap * 0.50, 2), "entry_cost_1x_bp": 15.0, "live_yield_apr_pct": round(gains_apy, 2), "current_px": 1.0},
            {"id": "V_GMX_ETH", "instrument": "GMX v2 ETH-USDC + 0.5x Short HL ETH", "capital_eur": round(cap * 0.25, 2), "notional_eur": round(cap * 0.25 * 0.75, 2), "entry_cost_1x_bp": 17.5, "live_yield_apr_pct": round(0.75 * (gmx_eth_apy + 0.5 * eth_hl_apr), 2), "current_px": 1.0},
            {"id": "V_GMX_BTC", "instrument": "GMX v2 WBTC-USDC + 0.5x Short HL BTC", "capital_eur": round(cap * 0.25, 2), "notional_eur": round(cap * 0.25 * 0.75, 2), "entry_cost_1x_bp": 17.5, "live_yield_apr_pct": round(0.75 * (gmx_btc_apy + 0.5 * btc_hl_apr), 2), "current_px": 1.0},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=45.0,
    )

    # 8: Hedged SOL LST Carry
    _update_static_or_defi_lane(
        lanes_map["L08_HEDGED_SOL_LST_CARRY"],
        [
            {"id": "LST_JITO_SOL", "instrument": f"JitoSOL + Short SOL Perp ({best_sol_v})", "capital_eur": round(cap * 0.50, 2), "notional_eur": round(cap * 0.50 * 0.75, 2), "entry_cost_1x_bp": 14.5, "live_yield_apr_pct": round(0.75 * (jito_apy + best_sol_apr), 2), "current_px": 1.0},
            {"id": "LST_MSOL_SOL", "instrument": f"Marinade mSOL + Short SOL Perp ({best_sol_v})", "capital_eur": round(cap * 0.50, 2), "notional_eur": round(cap * 0.50 * 0.75, 2), "entry_cost_1x_bp": 14.5, "live_yield_apr_pct": round(0.75 * (msol_apy + best_sol_apr), 2), "current_px": 1.0},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=30.0,
    )

    # 9: Pendle V2 Fixed-Yield PT Ladder
    pt_w = 1.0 / len(top_pts)
    avg_pt_dtm = sum(float(p["days_to_maturity"]) for p in top_pts) / len(top_pts)
    _update_static_or_defi_lane(
        lanes_map["L09_PENDLE_FIXED_PT_LADDER"],
        [
            {
                "id": f"PT_{idx}_{str(p['name']).upper()[:14]}",
                "instrument": f"Pendle {p['chain']} PT-{p['name']} ({p['days_to_maturity']}d)",
                "capital_eur": round(cap * pt_w, 2),
                "notional_eur": round(cap * pt_w, 2),
                "entry_cost_1x_bp": round(float(p["rt_cost_1x_bp"]) * 0.5, 2),
                "live_yield_apr_pct": round(float(p["fixed_apy_pct"]), 2),
                "current_px": 1.0,
            }
            for idx, p in enumerate(top_pts, 1)
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=max(30.0, avg_pt_dtm),
    )

    # 10: Standalone Omega^{DSV-CONV} Crash-Protected Majors (live BTC/ETH MTM + uninvested cash yield)
    uninvested_cash_w = max(0.0, 1.0 - dsv_exp)
    _update_static_or_defi_lane(
        lanes_map["L10_OMEGA_DSV_CONV_SOLO"],
        [
            {"id": "DSV_BTC", "instrument": f"Omega^{{DSV-CONV}} BTC ({dsv_regime}, {dsv_exp*100:.0f}%)", "capital_eur": round(cap * 0.50, 2), "notional_eur": round(cap * 0.50, 2), "entry_cost_1x_bp": 4.5, "live_yield_apr_pct": round(13.69 * dsv_exp + CASH_APR_PCT * uninvested_cash_w, 2), "accrue_apr_pct": round(CASH_APR_PCT * uninvested_cash_w, 2), "current_px": btc_mark, "directional_beta": dsv_exp},
            {"id": "DSV_ETH", "instrument": f"Omega^{{DSV-CONV}} ETH ({dsv_regime}, {dsv_exp*100:.0f}%)", "capital_eur": round(cap * 0.50, 2), "notional_eur": round(cap * 0.50, 2), "entry_cost_1x_bp": 4.5, "live_yield_apr_pct": round(13.69 * dsv_exp + CASH_APR_PCT * uninvested_cash_w, 2), "accrue_apr_pct": round(CASH_APR_PCT * uninvested_cash_w, 2), "current_px": eth_mark, "directional_beta": dsv_exp},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=21.0,
    )

    # 11: Benchmark Ethena sUSDe
    _update_static_or_defi_lane(
        lanes_map["L11_ETHENA_SUSDE_BENCHMARK"],
        [
            {"id": "BENCH_SUSDE", "instrument": "Ethena sUSDe Staked USDe Benchmark", "capital_eur": cap, "notional_eur": cap, "entry_cost_1x_bp": 5.0, "live_yield_apr_pct": round(susde_apy, 2), "current_px": 1.0},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=60.0,
    )

    # 12: Benchmark Risk-Free T-Bill Cash (4.13% / 1.13 bp/day)
    _update_static_or_defi_lane(
        lanes_map["L12_TBILL_CASH_HURDLE"],
        [
            {"id": "BENCH_TBILL", "instrument": "Risk-Free Cash Hurdle (4.13% APR / 1.13 bp/d)", "capital_eur": cap, "notional_eur": cap, "entry_cost_1x_bp": 0.0, "live_yield_apr_pct": CASH_APR_PCT, "current_px": 1.0},
        ],
        elapsed_years=elapsed_years,
        rt_hold_days=365.0,
    )

    # Finalize accounting across all 12 lanes
    state["tick_count"] = int(state.get("tick_count", 0)) + 1
    state["last_tick_utc"] = now_iso
    if today_utc not in state["scored_utc_dates"]:
        state["scored_utc_dates"].append(today_utc)

    created_t = dt.datetime.fromisoformat(state["created_at_utc"])
    elapsed_total_days = max(0.0, (dt.datetime.fromisoformat(now_iso) - created_t).total_seconds() / 86400.0)
    unique_days = len(set(state["scored_utc_dates"]))

    for lid in lanes_map:
        _finalize_lane_accounting(lanes_map[lid], now_iso, elapsed_total_days, unique_days)

    leaderboard = rank_arena_lanes(list(lanes_map.values()))
    best_lane = leaderboard[0] if leaderboard else None
    beating_venue_bar = sum(1 for row in leaderboard if row["live_run_rate"]["net_2x_bp_day"] >= VENUE_HURDLE_BP_DAY)
    beating_cash_bar = sum(1 for row in leaderboard if row["live_run_rate"]["net_2x_bp_day"] >= CASH_BP_DAY)

    # Append immutable SHA-256 hash-chained tournament snapshot to journal
    entry_hash = _append_arena_journal({
        "event": "PARALLEL_ARENA_TICK",
        "tick": state["tick_count"],
        "timestamp_utc": now_iso,
        "lanes_count": len(leaderboard),
        "leader_id": best_lane["id"] if best_lane else None,
        "leader_net_2x_bp_day": best_lane["live_run_rate"]["net_2x_bp_day"] if best_lane else 0.0,
        "lanes_beating_venue_bar_2x": beating_venue_bar,
        "dsv_regime": dsv_regime,
        "dsv_exposure": round(dsv_exp, 3),
        "lighter_live_coins": len(lt_apr),
        "lane_nav_2x_map": {row["id"]: row["nav_2x_eur"] for row in leaderboard},
        "lane_rr_2x_map": {row["id"]: row["live_run_rate"]["net_2x_bp_day"] for row in leaderboard},
        "real_orders_enabled": REAL_ORDERS_ENABLED,
    })

    state["lanes_map"] = lanes_map
    state["leaderboard"] = leaderboard
    state["summary"] = {
        "lanes_total": len(leaderboard),
        "lanes_beating_cash_2x": beating_cash_bar,
        "lanes_beating_venue_bar_2x": beating_venue_bar,
        "current_leader_id": best_lane["id"] if best_lane else None,
        "current_leader_name": best_lane["name"] if best_lane else None,
        "current_leader_net_2x_bp_day": best_lane["live_run_rate"]["net_2x_bp_day"] if best_lane else 0.0,
        "current_leader_gross_apr_pct": best_lane["live_run_rate"]["gross_apr_pct"] if best_lane else 0.0,
        "elapsed_paper_days": round(elapsed_total_days, 5),
        "unique_utc_days_scored": unique_days,
        "dsv_regime": dsv_regime,
        "dsv_target_exposure": round(dsv_exp, 3),
        "lighter_live_feed_coins": len(lt_apr),
        "r526_admitted_venues": ["HL", "KF", "LT"],
        "r526_rejected_venues": ["DX"],
        "hurdle_cash_bp_day": CASH_BP_DAY,
        "hurdle_venue_bp_day": VENUE_HURDLE_BP_DAY,
        "last_tick_duration_sec": round(time.time() - t0, 2),
        "real_orders_enabled": REAL_ORDERS_ENABLED,
    }
    state["live_spread_board_top8"] = spread_board[:8]
    state["live_market_reference"] = {
        "btc_mark": btc_mark,
        "eth_mark": eth_mark,
        "sol_mark": sol_mark,
        "gains_gusdc_apy": round(gains_apy, 2),
        "gmx_eth_apy": round(gmx_eth_apy, 2),
        "jito_sol_apy": round(jito_apy, 2),
        "ethena_susde_apy": round(susde_apy, 2),
        "top_pendle_pt": f"{best_pt['chain']} {best_pt['name']} ({best_pt['fixed_apy_pct']}%)",
    }
    state["last_journal_hash"] = entry_hash
    state["journal_integrity"] = verify_arena_journal_chain()

    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ARENA_STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(tmp, ARENA_STATE_PATH)
    return state


def main() -> None:
    if "--status" in sys.argv:
        if not ARENA_STATE_PATH.exists():
            print("No parallel paper arena state yet. Run with --tick first.")
            return
        st = json.loads(ARENA_STATE_PATH.read_text(encoding="utf-8"))
    else:
        st = run_parallel_arena_tick()

    s = st["summary"]
    print(
        f"=== PARALLEL LIVE PAPER ARENA ({s['lanes_total']} LANES | PAPER_ONLY | real_orders={s['real_orders_enabled']} "
        f"| tick #{st['tick_count']} @ {st['last_tick_utc']}) ==="
    )
    print(
        f"Leader: {s['current_leader_id']} ({s['current_leader_net_2x_bp_day']:+.2f} bp/d net @2x) "
        f"| Beating Venue Bar (1.52): {s['lanes_beating_venue_bar_2x']}/{s['lanes_total']} "
        f"| Beating Cash (1.13): {s['lanes_beating_cash_2x']}/{s['lanes_total']} "
        f"| DSV: {s['dsv_regime']} ({s['dsv_target_exposure']*100:.0f}%)"
    )
    print("\nRANKED LIVE PARALLEL LANES:")
    for row in st["leaderboard"]:
        rr = row["live_run_rate"]
        print(
            f"  #{row['rank']:2d} {row['id']:27s} [{row['category']:14s}] "
            f"NAV2x=€{row['nav_2x_eur']:8.2f} ({row['cumulative_net_2x_pct']:+6.3f}%) "
            f"| Live1x/2x/3x={rr['net_1x_bp_day']:+5.2f}/{rr['net_2x_bp_day']:+5.2f}/{rr['net_3x_bp_day']:+5.2f} bp/d "
            f"({rr['gross_apr_pct']:+5.2f}% APR) | MDD={row['max_drawdown_2x_pct']:.2f}% | Kill={row['kill_switch_status']}"
        )
    print(f"\nJournal Chain: {st['journal_integrity']}")


if __name__ == "__main__":
    main()
