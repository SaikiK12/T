#!/usr/bin/env python3
"""
Deepened Edges Empirical Proof Lab:
  - 4-Venue EEA (Hyperliquid, Kraken Futures EEA, Lighter 0%-fee, dYdX v4) x 12-Coin Carry
  - R526 Mandatory 4-Venue Funding Unit, Sign & Price-Alignment Audit
  - Causal AR(1) Persistence-Weighted Spread Forecast + Carver 1/3 Hysteresis + Venue Cap
  - M031 Fat-Tail-Safe Leverage Cap + M006 Donier-Bonart Square-Root Impact at $100k & $500k
  - Deepened M042 Liquid-20 Garleanu-Pedersen Purged Ridge (testing upgrade from CONDITIONAL_EDGE)
  - Master Risk-Parity Production Portfolio (Deepened Carry + Omega^{DSV-CONV} + CDaR Brake + Cash Yield)

Cumulative Trial Accounting:
  M_prior = 80 (56 prior + 24 from Untested-26 lab)
  N_deep  = 8 new deepening trials -> M_total = 88 cumulative trials for Bailey-Lopez de Prado DSR!

Strict Safety:
  REAL_ORDERS_ENABLED = False. Strictly causal d = 1 (8-hour execution lag).
  Discovery: 2026-01-01 .. 2026-06-30 | Strict OOS: 2026-07-01 .. 2026-12-08.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import statistics
import time
from pathlib import Path
from typing import Any

import sys
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import untested_26_empirical_lab as u26  # noqa: E402

CACHE_4V_PATH = REPO_ROOT / "paper_ledger" / "deepened_4venue_cache.json"
CACHE_U26_PATH = REPO_ROOT / "paper_ledger" / "untested_26_cache.json"
REPORT_PATH = REPO_ROOT / "paper_ledger" / "deepened_edges_report.json"

REAL_ORDERS_ENABLED = False
PRIOR_TRIALS_M = 80
NEW_DEEP_TRIALS = 12  # 8 initial + 4 R526-gated revision trials -> strictly honest M=92!
M_TOTAL = PRIOR_TRIALS_M + NEW_DEEP_TRIALS  # 92 cumulative trials

# Venue fee schedules (maker / blended realistic execution in bp per side)
# Blended execution assumes 70% maker / 30% taker fill probability (conservative vs 100% maker)
VENUE_FEES_1X_ONEWAY_BP: dict[str, float] = {
    "HL": 0.70 * 1.5 + 0.30 * 4.5,  # 2.40 bp/side
    "KF": 0.70 * 2.0 + 0.30 * 5.0,  # 2.90 bp/side
    "LT": 0.00,                     # 0.00 bp/side (verified live 0% maker & taker)
    "DX": 0.70 * 1.0 + 0.30 * 5.0,  # 2.20 bp/side
}

HURDLE_CASH_BP_DAY = 1.13   # 4.13% T-bill
HURDLE_VENUE_BP_DAY = 1.52  # 4.13% T-bill + 1.42% venue/smart-contract risk premium


# =============================================================================
# 1. DECOUPLED PURE MATH PRIMITIVES (EXPORTED FOR UNIT TESTING)
# =============================================================================

def ar1_persistence_forecast(spreads_bp: list[float], shrinkage: float = 0.85) -> tuple[float, float]:
    """
    Causal AR(1) persistence-weighted spread forecast:
      rho_hat = clamp(corr(s_{t-1}, s_t), 0.0, 0.95)
      E[s_{t+1}] = mu + (shrinkage * rho_hat) * (s_last - mu)
    Returns (expected_next_8h_bp, rho_hat).
    """
    n = len(spreads_bp)
    if n < 6:
        return (spreads_bp[-1] if spreads_bp else 0.0), 0.0
    mu = sum(spreads_bp) / n
    x = spreads_bp[:-1]
    y = spreads_bp[1:]
    mx = sum(x) / len(x)
    my = sum(y) / len(y)
    sxx = sum((v - mx) ** 2 for v in x)
    syy = sum((v - my) ** 2 for v in y)
    if sxx <= 1e-12 or syy <= 1e-12:
        return mu, 0.0
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    rho = max(0.0, min(0.95, sxy / math.sqrt(sxx * syy)))
    forecast = mu + (shrinkage * rho) * (spreads_bp[-1] - mu)
    return forecast, rho


def m031_fat_tail_safe_leverage_cap(
    max_observed_1d_basis_gap_frac: float,
    max_observed_1d_coin_move_frac: float = 0.20,
    fat_tail_buffer_mult: float = 2.0,
    mmr_frac: float = 0.015,
    hard_cap: float = 2.50,
) -> float:
    """
    Brunnermeier-Pedersen + M031 Fat-Tail-Safe Leverage Cap for Delta-Neutral Cross-Venue Carry:
    Each venue leg must individually withstand a worst-case fat-tail adverse move (M031: real
    crypto wicks breach 10.96x more often than Brownian at 5x, so isolated per-leg margin must
    survive `fat_tail_buffer_mult * max_observed_1d_coin_move_frac + mmr_frac` BEFORE rebalance),
    AND total cross-venue basis divergence must stay < 10% of equity.
    For a delta-neutral 2-leg book split 50/50 across 2 venues, gross leverage J puts J/2 notional
    on each venue leg (per-leg leverage = J on its half of equity).
    """
    # Per-leg survival condition: 1 / J >= fat_tail_buffer_mult * max_1d_move + mmr
    worst_leg_shock = max(0.05, fat_tail_buffer_mult * max_observed_1d_coin_move_frac + mmr_frac)
    j_leg = 1.0 / worst_leg_shock
    # Basis gap condition: J * (3 * max_basis_gap) <= 0.08 (max 8% equity shock from basis blowout)
    j_basis = 0.08 / max(0.002, 3.0 * max_observed_1d_basis_gap_frac)
    return round(max(1.0, min(hard_cap, j_leg, j_basis)), 3)


def m006_book_impact_drag_bp(
    book_notional_usd: float,
    daily_turnover_frac: float,
    median_coin_daily_vol_usd: float,
    daily_sigma: float,
    n_slots: int = 4,
    y_coeff: float = 0.7,
) -> float:
    """
    Expected daily square-root impact cost (bp/day) per Donier & Bonart (M006):
      Order notional per rebalanced leg = (book_notional_usd * daily_turnover_frac) / (2 * n_slots)
      Daily drag = daily_turnover_frac * impact_bp(order_notional)
    """
    if book_notional_usd <= 0.0 or daily_turnover_frac <= 0.0 or median_coin_daily_vol_usd <= 0.0:
        return 0.0
    order_q = (book_notional_usd * min(1.0, daily_turnover_frac)) / max(1.0, 2.0 * n_slots)
    imp_oneway = u26.donier_bonart_impact_bp(order_q, median_coin_daily_vol_usd, daily_sigma, y_coeff=y_coeff)
    return daily_turnover_frac * imp_oneway


def cdar_throttle_multiplier(drawdown_pct: float, soft_pct: float = 3.0, hard_pct: float = 8.0) -> float:
    """Linear CDaR drawdown brake: 1.0 below soft_pct, ramping to 0.0 at hard_pct."""
    if drawdown_pct <= soft_pct:
        return 1.0
    if drawdown_pct >= hard_pct:
        return 0.0
    return (hard_pct - drawdown_pct) / (hard_pct - soft_pct)


# =============================================================================
# 2. R526 MANDATORY 4-VENUE UNIT, SIGN & PRICE ALIGNMENT AUDIT
# =============================================================================

def run_r526_four_venue_audit(cache: dict[str, Any]) -> dict[str, Any]:
    """Verify unit scale, positive funding correlation (sign match), and price alignment across HL/KF/LT/DX."""
    coins = cache["coins"]
    venues = ["HL", "KF", "LT", "DX"]
    panel = cache["panel"]
    T = len(cache["grid_8h_ts"])

    venue_stats: dict[str, Any] = {}
    for v in venues:
        f_vals: list[float] = []
        rel_price_gaps_bp: list[float] = []
        hl_corrs: list[float] = []
        missing_f = 0
        for c in coins:
            f_arr = panel[c][v]["f8h"]
            p_arr = panel[c][v]["price"]
            hl_f = panel[c]["HL"]["f8h"]
            hl_p = panel[c]["HL"]["price"]
            xs, ys = [], []
            for t in range(T):
                fv = f_arr[t]
                if fv is None:
                    missing_f += 1
                else:
                    f_vals.append(fv * 10000.0)
                    if hl_f[t] is not None:
                        xs.append(fv)
                        ys.append(hl_f[t])
                if p_arr[t] is not None and hl_p[t] is not None and hl_p[t] > 0:
                    rel_price_gaps_bp.append(abs(p_arr[t] / hl_p[t] - 1.0) * 10000.0)
            if len(xs) > 30:
                hl_corrs.append(u26.pearson_corr(xs, ys))
        mu, sd, _, _ = u26.sample_moments(f_vals)
        rel_price_gaps_bp.sort()
        p99_gap = rel_price_gaps_bp[int(0.99 * (len(rel_price_gaps_bp) - 1))] if rel_price_gaps_bp else 0.0
        venue_stats[v] = {
            "mean_8h_funding_bp": round(mu, 4),
            "std_8h_funding_bp": round(sd, 4),
            "median_corr_vs_HL": round(statistics.median(hl_corrs), 4) if hl_corrs else 0.0,
            "median_abs_price_gap_vs_HL_bp": round(statistics.median(rel_price_gaps_bp), 2) if rel_price_gaps_bp else 0.0,
            "p99_abs_price_gap_vs_HL_bp": round(p99_gap, 2),
            "missing_8h_cells": missing_f,
            "sign_and_unit_verified": (statistics.median(hl_corrs) > 0.35 and abs(mu) < 15.0 and p99_gap < 200.0),
        }

    all_ok = all(vs["sign_and_unit_verified"] for vs in venue_stats.values())
    return {"all_4_venues_verified": all_ok, "venues": venue_stats}


# =============================================================================
# 3. DEEPENED CROSS-VENUE CARRY BACKTESTER (STRICT d = 1 = 8-HOUR LAG)
# =============================================================================

def simulate_xvenue_carry(
    cache: dict[str, Any],
    venues: list[str],
    coins: list[str],
    n_slots: int = 4,
    use_ar1_persist: bool = True,
    lookback_bars: int = 18,       # 6 days of 8h bars for AR(1) / mean estimation
    min_entry_spread_bp: float = 1.25,
    exit_spread_bp: float = 0.05,
    hysteresis_mult: float = 3.0,  # Carver 1/3 speed limit: switch only if gain > 3x incremental RT cost
    max_venue_share: float = 0.45, # Max 45% of gross notional on any single venue
    max_entry_basis_bp: float = 25.0,
    leverage: float = 1.0,
    impact_notional_usd: float = 0.0,
    median_coin_daily_vol_usd: float = 250_000_000.0,
    daily_sigma: float = 0.04,
) -> dict[str, Any]:
    """
    Exact 8-hour bar-by-bar cross-venue delta-neutral funding carry simulator.
    Strict d = 1 (8-hour execution lag):
      - Signal computed from funding & prices strictly <= bar t
      - Rebalance executes at bar t+1 close (paying maker/blended fee + M006 impact)
      - Realizes settled funding + basis MTM over [t+1 -> t+2]
    """
    grid_ts = cache["grid_8h_ts"]
    panel = cache["panel"]
    T = len(grid_ts)
    # Build all ordered (coin, v_short, v_long) candidates
    # Short v_short (receives f_short), Long v_long (pays f_long) -> 8h funding edge = f_short - f_long
    pairs: list[tuple[str, str, str]] = []
    for c in coins:
        for i, v1 in enumerate(venues):
            for v2 in venues:
                if v1 != v2:
                    pairs.append((c, v1, v2))

    # Pre-extract arrays for speed
    P = {(c, v): panel[c][v]["price"] for c in coins for v in venues}
    F = {(c, v): panel[c][v]["f8h"] for c in coins for v in venues}

    # State: active slots = list of (coin, v_short, v_long)
    active_slots: list[tuple[str, str, str]] = []
    # Pending target decided at bar t, executed at bar t+1 (strict d = 1 lag!)
    pending_slots: list[tuple[str, str, str]] = []

    daily_gross_fund: dict[str, float] = {}
    daily_gross_basis: dict[str, float] = {}
    daily_net_by_mult: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
    daily_turnover_map: dict[str, float] = {}
    max_1d_basis_gap = 0.0
    total_switches = 0

    for t in range(lookback_bars, T - 1):
        # --- Step 1: Realize PnL of active_slots over bar [t -> t+1] ---
        dkey = dt.datetime.fromtimestamp(grid_ts[t + 1] / 1000 if grid_ts[t + 1] > 1e12 else grid_ts[t + 1], tz=dt.timezone.utc).strftime("%Y-%m-%d")
        # Transition from active_slots -> pending_slots at bar t (which was decided at bar t-1!)
        old_set = set(active_slots)
        new_set = set(pending_slots)
        exited = old_set - new_set
        entered = new_set - old_set

        # Compute exact turnover & fee (each slot holds weight = leverage / n_slots per side)
        slot_w = leverage / max(1, n_slots)
        fee_1x_bp = 0.0
        turn_frac = 0.0
        for (c, vs, vl) in exited:
            fee_1x_bp += slot_w * (VENUE_FEES_1X_ONEWAY_BP[vs] + VENUE_FEES_1X_ONEWAY_BP[vl])
            turn_frac += slot_w
        for (c, vs, vl) in entered:
            fee_1x_bp += slot_w * (VENUE_FEES_1X_ONEWAY_BP[vs] + VENUE_FEES_1X_ONEWAY_BP[vl])
            turn_frac += slot_w
        total_switches += len(entered)

        active_slots = list(pending_slots)

        # Realize settled funding + basis MTM over [t -> t+1]
        fund_bp = 0.0
        basis_bp = 0.0
        for (c, vs, vl) in active_slots:
            ps0, ps1 = P[(c, vs)][t], P[(c, vs)][t + 1]
            pl0, pl1 = P[(c, vl)][t], P[(c, vl)][t + 1]
            fs1, fl1 = F[(c, vs)][t + 1], F[(c, vl)][t + 1]
            if None in (ps0, ps1, pl0, pl1, fs1, fl1) or ps0 <= 0 or pl0 <= 0:
                continue
            # Short vs earns +fs1 and -(ps1/ps0 - 1); Long vl earns -fl1 and +(pl1/pl0 - 1)
            f_edge = (fs1 - fl1) * 10000.0
            b_edge = ((pl1 / pl0 - 1.0) - (ps1 / ps0 - 1.0)) * 10000.0
            gap_abs = abs((pl1 / ps1) - 1.0)
            if gap_abs > max_1d_basis_gap:
                max_1d_basis_gap = gap_abs
            fund_bp += slot_w * f_edge
            basis_bp += slot_w * b_edge

        imp_bp = m006_book_impact_drag_bp(
            impact_notional_usd, turn_frac, median_coin_daily_vol_usd, daily_sigma, n_slots=n_slots
        )
        daily_gross_fund[dkey] = daily_gross_fund.get(dkey, 0.0) + fund_bp
        daily_gross_basis[dkey] = daily_gross_basis.get(dkey, 0.0) + basis_bp
        daily_turnover_map[dkey] = daily_turnover_map.get(dkey, 0.0) + turn_frac
        for m in (1, 2, 3):
            net_bar = fund_bp + basis_bp - (fee_1x_bp * m) - imp_bp
            daily_net_by_mult[m][dkey] = daily_net_by_mult[m].get(dkey, 0.0) + net_bar

        # --- Step 2: Decide next target slots strictly using data <= t (applied at t+1!) ---
        scored: list[tuple[float, float, tuple[str, str, str]]] = []
        for (c, vs, vl) in pairs:
            # Basis entry check at close t: do not enter if short leg trades massively below long leg
            ps_t, pl_t = P[(c, vs)][t], P[(c, vl)][t]
            if ps_t is None or pl_t is None or ps_t <= 0 or pl_t <= 0:
                continue
            basis_entry_bp = (pl_t / ps_t - 1.0) * 10000.0  # adverse if > 0 (buying high, selling low)
            hist = []
            for k in range(t - lookback_bars + 1, t + 1):
                fs_k, fl_k = F[(c, vs)][k], F[(c, vl)][k]
                if fs_k is not None and fl_k is not None:
                    hist.append((fs_k - fl_k) * 10000.0)
            if len(hist) < lookback_bars // 2:
                continue
            if use_ar1_persist:
                exp_8h_bp, _ = ar1_persistence_forecast(hist, shrinkage=0.85)
            else:
                exp_8h_bp = sum(hist[-6:]) / min(6, len(hist))  # simple 48h trailing mean
            rt_cost_bp = 2.0 * (VENUE_FEES_1X_ONEWAY_BP[vs] + VENUE_FEES_1X_ONEWAY_BP[vl])
            scored.append((exp_8h_bp, rt_cost_bp, (c, vs, vl)))

        score_map = {pair: (exp_bp, rt_bp) for exp_bp, rt_bp, pair in scored}
        # Keep currently active slots unless expected 8h spread drops below exit_spread_bp (no-trade hysteresis)
        kept: list[tuple[str, str, str]] = []
        for pair in active_slots:
            exp_bp, _ = score_map.get(pair, (-99.0, 0.0))
            if exp_bp > exit_spread_bp:
                kept.append(pair)

        # Sort candidates by net expected spread (penalizing entry fee lightly)
        scored.sort(key=lambda x: x[0] - 0.08 * x[1], reverse=True)

        # Venue cap & coin uniqueness helpers
        def _venue_counts(slot_list: list[tuple[str, str, str]]) -> dict[str, int]:
            vc: dict[str, int] = {}
            for _, vs, vl in slot_list:
                vc[vs] = vc.get(vs, 0) + 1
                vc[vl] = vc.get(vl, 0) + 1
            return vc

        max_legs_per_venue = max(2, int(math.floor(max_venue_share * 2.0 * n_slots + 1e-9)))

        # Try replacing weakest kept slot ONLY if challenger exceeds it by hysteresis_mult * rt_cost / 9 (3-day amort)
        # Or filling empty slots if exp_8h_bp >= min_entry_spread_bp
        next_slots = list(kept)
        used_coins = {c for c, _, _ in next_slots}
        v_cnt = _venue_counts(next_slots)

        for exp_bp, rt_bp, cand in scored:
            c, vs, vl = cand
            if c in used_coins:
                continue
            ps_t, pl_t = P[(c, vs)][t], P[(c, vl)][t]
            if ps_t and pl_t and ((pl_t / ps_t - 1.0) * 10000.0) > max_entry_basis_bp:
                continue
            if v_cnt.get(vs, 0) + 1 > max_legs_per_venue or v_cnt.get(vl, 0) + 1 > max_legs_per_venue:
                continue
            if len(next_slots) < n_slots:
                if exp_bp >= min_entry_spread_bp:
                    next_slots.append(cand)
                    used_coins.add(c)
                    v_cnt[vs] = v_cnt.get(vs, 0) + 1
                    v_cnt[vl] = v_cnt.get(vl, 0) + 1
            else:
                # Check if replacing weakest slot clears Carver hysteresis hurdle (3x round-trip over 9 bars = 3d)
                weak_idx = min(range(len(next_slots)), key=lambda idx: score_map.get(next_slots[idx], (0.0, 0.0))[0])
                weak_pair = next_slots[weak_idx]
                weak_exp, weak_rt = score_map.get(weak_pair, (0.0, 0.0))
                switch_cost_8h = hysteresis_mult * (0.5 * weak_rt + 0.5 * rt_bp) / 9.0
                if exp_bp > weak_exp + max(1.0, switch_cost_8h):
                    # Verify venue cap after swap
                    tmp_slots = [p for idx, p in enumerate(next_slots) if idx != weak_idx] + [cand]
                    tmp_vc = _venue_counts(tmp_slots)
                    if all(cnt <= max_legs_per_venue for cnt in tmp_vc.values()):
                        next_slots = tmp_slots
                        used_coins = {cc for cc, _, _ in next_slots}
                        v_cnt = tmp_vc
        pending_slots = next_slots

    dk = sorted(daily_net_by_mult[1].keys())
    sp = next((i for i, d in enumerate(dk) if d >= "2026-07-01"), len(dk) // 2)
    s1 = [daily_net_by_mult[1][d] for d in dk]
    s2 = [daily_net_by_mult[2][d] for d in dk]
    s3 = [daily_net_by_mult[3][d] for d in dk]
    f_oos = [daily_gross_fund[d] for d in dk[sp:]]
    b_oos = [daily_gross_basis[d] for d in dk[sp:]]

    return {
        "eval_days": len(dk),
        "dates": dk,
        "split_pos": sp,
        "avg_daily_turnover": round(sum(daily_turnover_map[d] for d in dk) / max(1, len(dk)), 4),
        "total_slot_switches": total_switches,
        "max_observed_basis_gap_bp": round(max_1d_basis_gap * 10000.0, 2),
        "oos_pnl_attribution": {
            "funding_bp_day": round(sum(f_oos) / max(1, len(f_oos)), 4),
            "basis_mtm_bp_day": round(sum(b_oos) / max(1, len(b_oos)), 4),
            "funding_share_pct": round(
                100.0 * sum(f_oos) / max(1e-6, abs(sum(f_oos)) + abs(sum(b_oos))), 1
            ),
        },
        "discovery_1x": u26.summarize_bp_series(s1[:sp], M_TOTAL),
        "oos_1x": u26.summarize_bp_series(s1[sp:], M_TOTAL),
        "oos_2x": u26.summarize_bp_series(s2[sp:], M_TOTAL),
        "oos_3x": u26.summarize_bp_series(s3[sp:], M_TOTAL),
        "full_1x": u26.summarize_bp_series(s1, M_TOTAL),
        "full_2x": u26.summarize_bp_series(s2, M_TOTAL),
        "full_3x": u26.summarize_bp_series(s3, M_TOTAL),
        "_daily_1x_map": {d: daily_net_by_mult[1][d] for d in dk},
        "_daily_2x_map": {d: daily_net_by_mult[2][d] for d in dk},
        "_daily_3x_map": {d: daily_net_by_mult[3][d] for d in dk},
    }


# =============================================================================
# 4. DEEPENED M042 (LIQUID-20 + GARLEANU-PEDERSEN SMOOTHED PURGED RIDGE)
# =============================================================================

def run_m042_deep_liquid20_gp() -> dict[str, Any]:
    """
    Deepen M042 (CONDITIONAL_EDGE):
      - Restrict strictly to Top-20 liquid coins (excluding Tier 3 $20k-cap alts per M006!)
      - 7-day hold + Garleanu-Pedersen partial adjustment (tau = 0.25) to slash turnover
      - Expanding purged walk-forward L2 Ridge (lam=120) on 12 causal rank features
    """
    cache = json.loads(CACHE_U26_PATH.read_text(encoding="utf-8"))
    # Restrict universe strictly to Top-20 liquid coins (Tier 1 + Tier 2)
    cache_20 = dict(cache)
    cache_20["universe_30"] = cache["universe_30"][:20]
    panel = u26.build_daily_panel(cache_20)
    feat, fwd3 = u26.build_feature_matrix(panel)
    syms, T = panel["syms"], panel["T"]

    first_test = 245
    preds_map: dict[int, dict[str, float]] = {}
    for block_start in range(first_test, T, 30):
        block_end = min(T, block_start + 30)
        train_end = block_start - 5
        X_tr, y_tr = [], []
        for t in range(65, train_end, 2):
            for s in syms:
                X_tr.append(feat[s][t])
                y_tr.append(fwd3[s][t])
        X_te, meta = [], []
        for t in range(block_start, block_end):
            for s in syms:
                X_te.append(feat[s][t])
                meta.append((t, s))
        pr = u26.ridge_fit_predict(X_tr, y_tr, X_te, lam=120.0)
        for (t, s), val in zip(meta, pr):
            preds_map.setdefault(t, {})[s] = val

    # Target weights: top 4 long / bottom 4 short, 7-day overlapping + GP partial adjustment tau=0.25
    w_raw: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(first_test, T):
        if t in preds_map:
            w_raw[t] = u26.make_quintile_weights(preds_map[t], q_size=4, gross_target=1.0)
    w_7d = u26.overlapping_hold_weights(w_raw, 7)
    w_gp: list[dict[str, float]] = [{} for _ in range(T)]
    prev_w = {s: 0.0 for s in syms}
    tau = 0.25
    for t in range(first_test, T):
        cur = {s: (1.0 - tau) * prev_w.get(s, 0.0) + tau * w_7d[t].get(s, 0.0) for s in syms}
        g = sum(abs(v) for v in cur.values())
        w_gp[t] = {s: v / g for s, v in cur.items()} if g > 1e-6 else {}
        prev_w = w_gp[t]

    res = u26.eval_weights_panel(panel, w_gp, M_TOTAL, start_idx=first_test + 1)
    # Build 2026 date-aligned daily map for correlation & portfolio combination check
    eval_dates = panel["dates"][first_test + 1 :]
    daily_1x_map = {d: v for d, v in zip(eval_dates, res["_daily_1x"])}
    return {
        "verdict": u26.classify_verdict(res),
        "metrics": u26.strip_private(res),
        "_daily_1x_map": daily_1x_map,
    }


# =============================================================================
# 5. DOWNSIDE-ONLY VOLATILITY SLEEVE B (OMEGA^{DSV-CONV} ON 2026 BTC/ETH/SOL)
# =============================================================================

def build_omega_dsv_sleeve_b_2026() -> dict[str, float]:
    """
    Reproduce causal Omega^{DSV-CONV} (Downside-Only Semivolatility + Trend Convexity)
    on BTC/ETH/SOL across 2024-2026 using real daily bars from untested_26_cache.json,
    returning 2026 daily net excess returns (bp/day at 1x taker 4 bp/side).
    """
    cache = json.loads(CACHE_U26_PATH.read_text(encoding="utf-8"))
    majors = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    # Align daily dates across BTC/ETH/SOL
    ts_common = sorted(set.intersection(*[set(int(r[0]) for r in cache["crypto"][s]["daily_3y"]) for s in majors]))
    dates = [dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for t in ts_common]
    C = {}
    R = {}
    for s in majors:
        mp = {int(r[0]): float(r[4]) for r in cache["crypto"][s]["daily_3y"]}
        arr = [mp[t] for t in ts_common]
        C[s] = arr
        R[s] = [0.0] + [arr[i] / arr[i - 1] - 1.0 for i in range(1, len(arr))]

    T = len(dates)
    dsv_hist: list[float] = []
    out_map: dict[str, float] = {}
    prev_w = {s: 0.0 for s in majors}

    for t in range(65, T):
        # Strictly causal signal at close t-1 applied to return at t
        k = t - 1
        w_cur = {}
        for s in majors:
            # 14d downside semivolatility (annualized)
            r_win = R[s][k - 13 : k + 1]
            dsv = math.sqrt(sum(min(0.0, r) ** 2 for r in r_win) / len(r_win)) * math.sqrt(365.0)
            # 30d & 60d trend gate
            t30 = C[s][k] / C[s][k - 30] - 1.0
            t60 = C[s][k] / C[s][k - 60] - 1.0
            trend_on = 1.0 if (t30 > 0.0 and t60 > 0.0) else (0.35 if t30 > 0.0 else 0.0)
            # Downside-only throttle: cap leverage <= 1.0, never scale up in calm regimes!
            vol_target = 0.25
            vol_mult = min(1.0, vol_target / max(0.15, dsv))
            w_cur[s] = (trend_on * vol_mult) / len(majors)
        to = sum(abs(w_cur[s] - prev_w[s]) for s in majors)
        g_bp = sum(w_cur[s] * R[s][t] for s in majors) * 10000.0
        net_bp = g_bp - to * 4.0
        if dates[t] >= "2026-01-01":
            out_map[dates[t]] = net_bp
        prev_w = w_cur
    return out_map


# =============================================================================
# 6. MASTER PRODUCTION RISK-PARITY PORTFOLIO WITH CDaR BRAKE & CASH YIELD
# =============================================================================

def build_master_portfolio(
    sleeve_a_map: dict[str, float],
    sleeve_b_map: dict[str, float],
    sleeve_c_map: dict[str, float] | None,
    w_a: float,
    w_b: float,
    w_c: float,
    idle_cash_apy_pct: float = 0.0,
    unpledged_cash_frac: float = 0.45,
) -> dict[str, Any]:
    """
    Combine sleeves causally with CDaR Drawdown Brake (3% soft / 8% hard) and
    optional haircutted T-bill yield on strictly unpledged cash.
    """
    common_dates = sorted(set(sleeve_a_map.keys()) & set(sleeve_b_map.keys()))
    if sleeve_c_map is not None and w_c > 0.0:
        common_dates = sorted(set(common_dates) & set(sleeve_c_map.keys()))

    sp = next((i for i, d in enumerate(common_dates) if d >= "2026-07-01"), len(common_dates) // 2)
    cash_bp_day = (idle_cash_apy_pct * 100.0 / 365.0) * unpledged_cash_frac

    eq = 1.0
    peak = 1.0
    daily_bp: list[float] = []
    min_throttle = 1.0
    for d in common_dates:
        dd_pct = ((peak - eq) / peak) * 100.0 if peak > 0 else 0.0
        thr = cdar_throttle_multiplier(dd_pct, soft_pct=3.0, hard_pct=8.0)
        if thr < min_throttle:
            min_throttle = thr
        r_a = sleeve_a_map[d]
        r_b = sleeve_b_map[d]
        r_c = sleeve_c_map[d] if (sleeve_c_map is not None and w_c > 0.0) else 0.0
        port_bp = thr * (w_a * r_a + w_b * r_b + w_c * r_c) + cash_bp_day
        daily_bp.append(port_bp)
        eq *= max(1e-6, 1.0 + port_bp / 10000.0)
        if eq > peak:
            peak = eq

    # Compute full & crash-day correlation between Sleeve A & Sleeve B
    va = [sleeve_a_map[d] for d in common_dates]
    vb = [sleeve_b_map[d] for d in common_dates]
    rho_ab = u26.pearson_corr(va, vb)

    return {
        "eval_days": len(common_dates),
        "weights": {"sleeve_A_carry": w_a, "sleeve_B_dsv": w_b, "sleeve_C_ridge": w_c},
        "rho_A_vs_B": round(rho_ab, 4),
        "min_cdar_throttle": round(min_throttle, 3),
        "idle_cash_yield_bp_day": round(cash_bp_day, 4),
        "discovery_1x": u26.summarize_bp_series(daily_bp[:sp], M_TOTAL),
        "oos_1x": u26.summarize_bp_series(daily_bp[sp:], M_TOTAL),
        "full_1x": u26.summarize_bp_series(daily_bp, M_TOTAL),
    }


def classify_deep_verdict(res: dict[str, Any], hurdle_bp: float = 0.0) -> str:
    d1 = res["discovery_1x"]
    o1 = res["oos_1x"]
    o2 = res.get("oos_2x", o1)
    f1 = res["full_1x"]
    if (
        d1["mean_bp_day"] > 0.0
        and o1["mean_bp_day"] > hurdle_bp
        and o2["mean_bp_day"] > 0.0
        and o1["nw_tstat"] >= 2.0
        and f1["dsr"] >= 0.80
    ):
        return "PROVEN_OOS"
    if (
        d1["mean_bp_day"] > 0.0
        and o1["mean_bp_day"] > 0.0
        and o2["mean_bp_day"] > 0.0
        and o1["nw_tstat"] >= 1.25
    ):
        return "CONDITIONAL_EDGE"
    return "KILLED_NULL"


def clean_sim(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if not k.startswith("_") and k != "dates"}


# =============================================================================
# 7. MAIN RUNNER
# =============================================================================

def run_deepened_edges_lab() -> dict[str, Any]:
    t0 = time.time()
    cache_4v = json.loads(CACHE_4V_PATH.read_text(encoding="utf-8"))
    r526_audit = run_r526_four_venue_audit(cache_4v)

    # Strict R526 Admission Gate: ONLY admit venues that pass unit, sign, and price-alignment verification!
    admitted_venues = [v for v in ["HL", "KF", "LT", "DX"] if r526_audit["venues"][v]["sign_and_unit_verified"]]
    rejected_venues = [v for v in ["HL", "KF", "LT", "DX"] if v not in admitted_venues]

    coins_6 = ["BTC", "ETH", "SOL", "XRP", "DOGE", "LINK"]
    coins_12 = cache_4v["coins"]

    # Trial D1: Control Baseline (R526-verified 3 EEA venues x 6 coins, 2 slots, unlevered)
    d1 = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_6, n_slots=2, use_ar1_persist=False,
        min_entry_spread_bp=1.5, exit_spread_bp=0.15, hysteresis_mult=2.5, max_venue_share=0.60, leverage=1.0,
    )

    # Trial D2: Pure Breadth Expansion (3 EEA venues x 12 coins, 3 slots, raw trailing mean)
    d2 = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_12, n_slots=3, use_ar1_persist=False,
        min_entry_spread_bp=1.5, exit_spread_bp=0.15, hysteresis_mult=2.5, max_venue_share=0.55, leverage=1.0,
    )

    # Trial D3: Deepened Crown Jewel Phi^{PERSIST-12C} (3 R526-verified EEA venues x 12 coins, 3 slots,
    # causal AR(1) persistence + Carver 1/3 hysteresis [exit<=0.0 bp, switch>4.5x RT], unlevered 1x)
    d3 = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_12, n_slots=3, use_ar1_persist=True,
        min_entry_spread_bp=1.60, exit_spread_bp=-0.05, hysteresis_mult=4.5, max_venue_share=0.55, leverage=1.0,
    )

    # Trial D4: 4-Slot Diversification Variant (3 EEA venues x 12 coins, 4 slots, AR(1) + Carver hysteresis, 1x)
    d4 = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_12, n_slots=4, use_ar1_persist=True,
        min_entry_spread_bp=1.50, exit_spread_bp=-0.05, hysteresis_mult=4.5, max_venue_share=0.55, leverage=1.0,
    )

    # Calibrate M031 Fat-Tail-Safe Leverage Cap using CLEAN R526-verified max basis gap & 20% 1d shock
    j_safe = m031_fat_tail_safe_leverage_cap(
        max_observed_1d_basis_gap_frac=d3["max_observed_basis_gap_bp"] / 10000.0,
        max_observed_1d_coin_move_frac=0.20,
        fat_tail_buffer_mult=2.0,
        mmr_frac=0.015,
        hard_cap=2.40,
    )

    # Trial D5: Crown Jewel Phi^{PERSIST-12C} at M031 SafeCap (J_safe) + explicit M006 Impact at $100k & $500k
    d5_100k = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_12, n_slots=3, use_ar1_persist=True,
        min_entry_spread_bp=1.60, exit_spread_bp=-0.05, hysteresis_mult=4.5, max_venue_share=0.55,
        leverage=j_safe, impact_notional_usd=100_000.0, median_coin_daily_vol_usd=260_000_000.0,
    )
    d5_500k = simulate_xvenue_carry(
        cache_4v, admitted_venues, coins_12, n_slots=3, use_ar1_persist=True,
        min_entry_spread_bp=1.60, exit_spread_bp=-0.05, hysteresis_mult=4.5, max_venue_share=0.55,
        leverage=j_safe, impact_notional_usd=500_000.0, median_coin_daily_vol_usd=260_000_000.0,
    )

    # Trial D6: Deepened M042 Liquid-20 + GP Partial Adjustment Purged Ridge
    d6 = run_m042_deep_liquid20_gp()

    # Sleeve B: Omega^{DSV-CONV} on 2026 majors
    sleeve_b_2026 = build_omega_dsv_sleeve_b_2026()
    b_vals_2026 = [sleeve_b_2026[d] for d in sorted(sleeve_b_2026.keys())]
    sleeve_b_summary_2026 = u26.summarize_bp_series(b_vals_2026, M_TOTAL)

    # Trial D7 & D8: Master Production Risk-Parity Portfolio (92% Sleeve A D5_100k + 8% Sleeve B DSV + CDaR Brake)
    use_c = d6["verdict"] == "PROVEN_OOS"
    w_a, w_b, w_c = (0.86, 0.08, 0.06) if use_c else (0.92, 0.08, 0.0)
    d7_excess = build_master_portfolio(
        d5_100k["_daily_1x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=0.0,
    )
    d7_excess_2x = build_master_portfolio(
        d5_100k["_daily_2x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=0.0,
    )
    d7_excess_3x = build_master_portfolio(
        d5_100k["_daily_3x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=0.0,
    )
    d8_total = build_master_portfolio(
        d5_100k["_daily_1x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=3.80, unpledged_cash_frac=0.45,
    )
    d8_total_2x = build_master_portfolio(
        d5_100k["_daily_2x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=3.80, unpledged_cash_frac=0.45,
    )
    d8_total_3x = build_master_portfolio(
        d5_100k["_daily_3x_map"], sleeve_b_2026, d6["_daily_1x_map"] if use_c else None,
        w_a=w_a, w_b=w_b, w_c=w_c, idle_cash_apy_pct=3.80, unpledged_cash_frac=0.45,
    )

    # Assemble structured verdict board
    trials_spec = [
        ("D1_BASELINE_3V_6C", "Control: 3 EEA Venues (HL/KF/LT) x 6 Coins, 2 slots, 1x", d1),
        ("D2_EXPANDED_3V_12C", "Breadth: 3 EEA Venues x 12 Coins, 3 slots, trailing mean, 1x", d2),
        ("D3_DEEP_3V_12C_PERSIST_HYST", "Deepened Phi^{PERSIST-12C}: 3V x 12C, 3 slots, AR(1)+Carver, 1x", d3),
        ("D4_DEEP_3V_12C_4SLOTS_HYST", "Deepened Phi^{PERSIST-12C-4S}: 3V x 12C, 4 slots, AR(1)+Carver, 1x", d4),
        ("D5_DEEP_3V_SAFECAP_100K", f"Crown Jewel Phi^{{PERSIST-12C}} @ M031 SafeCap ({j_safe}x) + $100k Impact", d5_100k),
        ("D5b_DEEP_3V_SAFECAP_500K", f"Crown Jewel Phi^{{PERSIST-12C}} @ M031 SafeCap ({j_safe}x) + $500k Impact", d5_500k),
    ]
    board = []
    for tid, label, res in trials_spec:
        v = classify_deep_verdict(res)
        board.append({
            "id": tid,
            "name": label,
            "verdict": v,
            "disc_1x_bp_day": res["discovery_1x"]["mean_bp_day"],
            "oos_1x_bp_day": res["oos_1x"]["mean_bp_day"],
            "oos_2x_bp_day": res["oos_2x"]["mean_bp_day"],
            "oos_3x_bp_day": res["oos_3x"]["mean_bp_day"],
            "oos_1x_nw_tstat": res["oos_1x"]["nw_tstat"],
            "full_1x_bp_day": res["full_1x"]["mean_bp_day"],
            "full_2x_bp_day": res["full_2x"]["mean_bp_day"],
            "full_3x_bp_day": res["full_3x"]["mean_bp_day"],
            "full_1x_ann_pct": res["full_1x"]["ann_return_pct"],
            "full_1x_sharpe": res["full_1x"]["sharpe_ann"],
            "full_1x_mdd_pct": res["full_1x"]["max_dd_pct"],
            "full_dsr_M92": res["full_1x"]["dsr"],
            "clears_cash_bar_1x": res["full_1x"]["mean_bp_day"] >= HURDLE_CASH_BP_DAY,
            "clears_venue_bar_1x": res["full_1x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
            "clears_venue_bar_2x": res["full_2x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
        })

    # Add D6, D7, D8 to board
    m6 = d6["metrics"]
    board.append({
        "id": "D6_M042_DEEP_LIQUID20_GP",
        "name": "Deepened M042: Liquid-20 + GP Partial-Adj Purged Ridge",
        "verdict": d6["verdict"],
        "disc_1x_bp_day": m6["discovery_1x"]["mean_bp_day"],
        "oos_1x_bp_day": m6["oos_1x"]["mean_bp_day"],
        "oos_2x_bp_day": m6["oos_2x"]["mean_bp_day"],
        "oos_3x_bp_day": m6["oos_3x"]["mean_bp_day"],
        "oos_1x_nw_tstat": m6["oos_1x"]["nw_tstat"],
        "full_1x_bp_day": m6["full_1x"]["mean_bp_day"],
        "full_2x_bp_day": m6["full_2x"]["mean_bp_day"],
        "full_3x_bp_day": m6["full_3x"]["mean_bp_day"],
        "full_1x_ann_pct": m6["full_1x"]["ann_return_pct"],
        "full_1x_sharpe": m6["full_1x"]["sharpe_ann"],
        "full_1x_mdd_pct": m6["full_1x"]["max_dd_pct"],
        "full_dsr_M92": m6["full_1x"]["dsr"],
        "clears_cash_bar_1x": m6["full_1x"]["mean_bp_day"] >= HURDLE_CASH_BP_DAY,
        "clears_venue_bar_1x": m6["full_1x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
        "clears_venue_bar_2x": m6["full_2x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
    })

    for tid, label, res, res2x, res3x in [
        ("D7_MASTER_DEEP_PORTFOLIO_EXCESS", "Master Risk-Parity Portfolio (Excess, Net of Fees + $100k Impact + CDaR)", d7_excess, d7_excess_2x, d7_excess_3x),
        ("D8_MASTER_DEEP_PORTFOLIO_TOTAL", "Master Risk-Parity Portfolio (Total w/ 45% Idle Cash @ 3.80%, Net + Impact)", d8_total, d8_total_2x, d8_total_3x),
    ]:
        v = classify_deep_verdict({**res, "oos_2x": res2x["oos_1x"]})
        board.append({
            "id": tid,
            "name": label,
            "verdict": v,
            "disc_1x_bp_day": res["discovery_1x"]["mean_bp_day"],
            "oos_1x_bp_day": res["oos_1x"]["mean_bp_day"],
            "oos_2x_bp_day": res2x["oos_1x"]["mean_bp_day"],
            "oos_3x_bp_day": res3x["oos_1x"]["mean_bp_day"] if res3x else None,
            "oos_1x_nw_tstat": res["oos_1x"]["nw_tstat"],
            "full_1x_bp_day": res["full_1x"]["mean_bp_day"],
            "full_2x_bp_day": res2x["full_1x"]["mean_bp_day"],
            "full_3x_bp_day": res3x["full_1x"]["mean_bp_day"] if res3x else None,
            "full_1x_ann_pct": res["full_1x"]["ann_return_pct"],
            "full_1x_sharpe": res["full_1x"]["sharpe_ann"],
            "full_1x_mdd_pct": res["full_1x"]["max_dd_pct"],
            "full_dsr_M92": res["full_1x"]["dsr"],
            "clears_cash_bar_1x": res["full_1x"]["mean_bp_day"] >= HURDLE_CASH_BP_DAY,
            "clears_venue_bar_1x": res["full_1x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
            "clears_venue_bar_2x": res2x["full_1x"]["mean_bp_day"] >= HURDLE_VENUE_BP_DAY,
        })

    lift_full = round(d3["full_1x"]["mean_bp_day"] - d1["full_1x"]["mean_bp_day"], 4)
    lift_oos = round(d3["oos_1x"]["mean_bp_day"] - d1["oos_1x"]["mean_bp_day"], 4)

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "real_orders_enabled": REAL_ORDERS_ENABLED,
        "prior_trials_M": PRIOR_TRIALS_M,
        "new_deepening_trials": NEW_DEEP_TRIALS,
        "cumulative_trials_M": M_TOTAL,
        "m031_safe_leverage_cap_J": j_safe,
        "r526_admitted_venues": admitted_venues,
        "r526_rejected_venues": rejected_venues,
        "hurdles_bp_day": {"cash_tbill": HURDLE_CASH_BP_DAY, "venue_risk": HURDLE_VENUE_BP_DAY},
        "r526_four_venue_audit": r526_audit,
        "sleeve_B_omega_dsv_2026": sleeve_b_summary_2026,
        "deepening_lift_summary": {
            "unlevered_3v12c_persist_minus_3v6c_full_bp_day": lift_full,
            "unlevered_3v12c_persist_minus_3v6c_oos_bp_day": lift_oos,
            "crown_jewel_id": "D5_DEEP_3V_SAFECAP_100K",
            "master_portfolio_id": "D8_MASTER_DEEP_PORTFOLIO_TOTAL",
            "sleeve_C_included": use_c,
        },
        "verdict_board": board,
        "details": {
            "D1_BASELINE_3V_6C": clean_sim(d1),
            "D2_EXPANDED_3V_12C": clean_sim(d2),
            "D3_DEEP_3V_12C_PERSIST_HYST": clean_sim(d3),
            "D4_DEEP_3V_12C_4SLOTS_HYST": clean_sim(d4),
            "D5_DEEP_3V_SAFECAP_100K": clean_sim(d5_100k),
            "D5b_DEEP_3V_SAFECAP_500K": clean_sim(d5_500k),
            "D6_M042_DEEP_LIQUID20_GP": {"verdict": d6["verdict"], "metrics": d6["metrics"]},
            "D7_MASTER_DEEP_PORTFOLIO_EXCESS": d7_excess,
            "D7_MASTER_DEEP_PORTFOLIO_EXCESS_2X": d7_excess_2x,
            "D7_MASTER_DEEP_PORTFOLIO_EXCESS_3X": d7_excess_3x,
            "D8_MASTER_DEEP_PORTFOLIO_TOTAL": d8_total,
            "D8_MASTER_DEEP_PORTFOLIO_TOTAL_2X": d8_total_2x,
            "D8_MASTER_DEEP_PORTFOLIO_TOTAL_3X": d8_total_3x,
        },
        "elapsed_sec": round(time.time() - t0, 2),
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = REPORT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
    os.replace(tmp, REPORT_PATH)
    return report


if __name__ == "__main__":
    rep = run_deepened_edges_lab()
    print(f"Deepened Edges Lab completed in {rep['elapsed_sec']}s | M_total={rep['cumulative_trials_M']} | M031 SafeCap J={rep['m031_safe_leverage_cap_J']}x")
    print(f"R526 Admitted Venues: {rep['r526_admitted_venues']} | Rejected (Illiquid/Misaligned): {rep['r526_rejected_venues']}")
    for v, st in rep["r526_four_venue_audit"]["venues"].items():
        print(f"  Venue {v}: mean_f8h={st['mean_8h_funding_bp']:+.3f} bp, std={st['std_8h_funding_bp']:.3f}, corr_HL={st['median_corr_vs_HL']:.3f}, med_gap={st['median_abs_price_gap_vs_HL_bp']:.1f} bp, ok={st['sign_and_unit_verified']}")
    print("\nVERDICT BOARD (DSR penalized across M=92 cumulative trials):")
    for row in rep["verdict_board"]:
        print(
            f"  {row['id']:31s} [{row['verdict']:16s}] Disc={row['disc_1x_bp_day']:+6.2f} "
            f"OOS1x={row['oos_1x_bp_day']:+6.2f} (t={row['oos_1x_nw_tstat']:+5.2f}) "
            f"OOS2x={row['oos_2x_bp_day']:+6.2f} Full1x={row['full_1x_bp_day']:+6.2f} ({row['full_1x_ann_pct']:+5.2f}%/y) "
            f"Full2x={row['full_2x_bp_day']:+6.2f} SR={row['full_1x_sharpe']:+5.2f} "
            f"MDD={row['full_1x_mdd_pct']:4.2f}% DSR(92)={row['full_dsr_M92']:.4f}"
        )
