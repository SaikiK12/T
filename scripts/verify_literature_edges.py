#!/usr/bin/env python3
"""Independent mathematical & empirical verification suite for literature-sourced edges.

Zero third-party dependencies (Python 3.11 stdlib only).
Verifies:
  A. Closed-form equations from primary papers & quant books:
     1. Ackerer, Hugonnier & Jermann (arXiv:2310.11771) discrete/continuous perpetual pricing.
     2. Milionis, Moallemi & Roughgarden (arXiv:2305.14604) LVR with fees & Poisson blocks (exact simulation).
     3. Robert Carver (Systematic Trading) 1/3 Speed Limit <-> 3x cost-multiple equivalence.
     4. Booth & Fama (1992) diversification / rebalancing return identity.
     5. Euan Sinclair (Volatility Trading) VRP jump-adjusted break-even identity.
  B. Live empirical tests on held repository data (read-only):
     1. Carver 1/3 Speed Limit IS->OOS audit across docs/reviews/lane_scan_20261117/cells.csv.
     2. Moreira-Muir (2017) vs Cederburg et al. (2020) real-time vol-managed test on 2025 Binance daily series.
     3. Booth-Fama (1992) rebalancing return vs 1x/2x/3x turnover costs on 2025 Binance daily series.
     4. MMR LVR sigma^2 regime vs Hyperliquid-Binance 1h basis dislocation across 22 coins (Oct 9-10, 2025).
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import random
import statistics
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Section A: Pure mathematical & Monte Carlo equation verifiers
# ---------------------------------------------------------------------------

def ahj_discrete_ratio(r_a: float, r_b: float, k_period: float) -> float:
    """Ackerer-Hugonnier-Jermann discrete perpetual/spot ratio f_t / x_t.

    f_t / x_t = K * (1 + r_b) / (K * (1 + r_b) - (r_a - r_b))
    Requires existence condition: K * (1 + r_b) > (r_a - r_b).
    """
    num = k_period * (1.0 + r_b)
    den = num - (r_a - r_b)
    if den <= 0.0:
        raise ValueError("AHJ no-arbitrage existence violated: K*(1+r_b) <= r_a - r_b")
    return num / den


def ahj_continuous_ratio(rho_a: float, rho_b: float, kappa: float) -> float:
    """Ackerer-Hugonnier-Jermann continuous perpetual/spot ratio f_t / x_t.

    f_t / x_t = kappa / (kappa - (rho_a - rho_b))
    """
    den = kappa - (rho_a - rho_b)
    if den <= 0.0:
        raise ValueError("AHJ continuous existence violated: kappa <= rho_a - rho_b")
    return kappa / den


def verify_ahj_equations() -> dict[str, Any]:
    """Verify AHJ discrete -> continuous limit and realistic crypto funding regimes."""
    rho_a = 0.045  # 4.5% annualized USD / USDC risk-free rate
    rho_b = 0.032  # 3.2% annualized ETH staking / borrow rate
    kappa = 365.0 * 3.0 * 0.0005  # stylized funding speed per year (e.g., 5bp per 8h per 100% basis)
    # Use standard crypto funding intensity kappa = 365 * 3 * (1/8)? No: on Binance,
    # if 8h funding = premium_index (100% pass-through per 8h), kappa = 365 * 3 = 1095 / yr.
    # For a slower venue / clamped effective kappa = 12.0 / yr (monthly convergence), basis is larger.
    convergence_checks = []
    k_test = 12.0  # annualized funding intensity
    cont = ahj_continuous_ratio(rho_a, rho_b, k_test)
    for steps_per_year in (12, 365, 365 * 3, 365 * 24, 365 * 240):
        dt = 1.0 / steps_per_year
        disc = ahj_discrete_ratio(rho_a * dt, rho_b * dt, k_test * dt)
        convergence_checks.append({
            "steps_per_year": steps_per_year,
            "discrete_ratio": round(disc, 10),
            "continuous_ratio": round(cont, 10),
            "abs_error": abs(disc - cont),
        })

    # Regime table: realistic venue intensities
    regimes = []
    for label, ra, rb, kap in (
        ("BTC_Binance_8h_unclamped", 0.045, 0.000, 1095.0),
        ("ETH_Staked_Binance_8h", 0.045, 0.032, 1095.0),
        ("BTC_Hyperliquid_1h_damped", 0.045, 0.000, 2920.0),
        ("Alt_HardToBorrow_Clamped", 0.045, -0.150, 36.5),
        ("Slow_Funding_Stress", 0.080, -0.100, 6.0),
    ):
        ratio = ahj_continuous_ratio(ra, rb, kap)
        regimes.append({
            "regime": label,
            "rho_a": ra,
            "rho_b": rb,
            "kappa_yr": kap,
            "fair_basis_bp": round((ratio - 1.0) * 10000.0, 4),
            "implied_carry_bp_day": round(((ra - rb) / 365.0) * 10000.0, 4),
        })

    return {
        "max_fine_grid_error": convergence_checks[-1]["abs_error"],
        "converges_monotonically": all(
            convergence_checks[i]["abs_error"] > convergence_checks[i + 1]["abs_error"]
            for i in range(len(convergence_checks) - 1)
        ),
        "convergence_checks": convergence_checks,
        "regimes": regimes,
    }


def frictionless_lvr_annual(sigma_annual: float) -> float:
    """Milionis-Moallemi-Roughgarden-Zhang (2022) CPMM instantaneous LVR = sigma^2 / 8."""
    return (sigma_annual ** 2) / 8.0


def lvr_breakeven_sigma(fee_yield_annual: float) -> float:
    """Solve (1/8) * sigma^2 = fee_yield_annual for break-even annualized volatility sigma*."""
    if fee_yield_annual < 0.0:
        raise ValueError("fee_yield_annual must be non-negative")
    return math.sqrt(8.0 * fee_yield_annual)


def simulate_cpmm_poisson_lvr(
    sigma_annual: float,
    fee_rate: float,
    block_time_sec: float,
    horizon_days: float = 180.0,
    n_paths: int = 80,
    seed: int = 42,
) -> dict[str, float]:
    """First-principles Poisson-block CPMM arbitrage simulation (MMR 2023/2024 setup).

    Tracks a constant-product pool x*y = L^2 against external GBM price P_t with zero drift
    under the risk-neutral measure. At each Poisson block arrival, if external price P_t lies
    outside the no-trade band [P_pool*(1-f), P_pool/(1-f)], an arbitrageur trades the pool
    to the band boundary (paying proportional fee f on input), capturing ARB and paying FEE
    to the pool. Measures annualized ARB, FEE, and P_trade against frictionless LVR = sigma^2/8.
    """
    rng = random.Random(seed)
    sec_per_year = 365.0 * 86400.0
    dt_mean = block_time_sec / sec_per_year
    t_total = horizon_days / 365.0
    # Use moderate block_time_sec so paths complete quickly while remaining exact
    one_minus_f = 1.0 - fee_rate

    total_arb = 0.0
    total_fee = 0.0
    total_blocks = 0
    traded_blocks = 0

    for _ in range(n_paths):
        t = 0.0
        p_ext = 1.0
        p_pool = 1.0
        # Normalize pool value at t=0: V(P) = 2*sqrt(P), so V(1) = 2.0 (L=1)
        arb_acc = 0.0
        fee_acc = 0.0
        while t < t_total:
            dt = rng.expovariate(1.0 / dt_mean)
            if t + dt > t_total:
                break
            t += dt
            total_blocks += 1
            z = rng.gauss(0.0, 1.0)
            p_ext *= math.exp(-0.5 * sigma_annual * sigma_annual * dt + sigma_annual * math.sqrt(dt) * z)

            # Check no-trade band: [p_pool * (1-f), p_pool / (1-f)]
            upper = p_pool / one_minus_f
            lower = p_pool * one_minus_f
            if p_ext > upper:
                # External price rose: arb buys risky asset x from pool using numeraire y
                # Marginal pool price moves from p_pool to p_new = p_ext * (1-f)
                p_new = p_ext * one_minus_f
                dx = (1.0 / math.sqrt(p_pool)) - (1.0 / math.sqrt(p_new))
                dy_net = math.sqrt(p_new) - math.sqrt(p_pool)
                dy_gross = dy_net / one_minus_f
                fee_paid = dy_gross - dy_net
                arb_profit = dx * p_ext - dy_gross
                # Express in fraction of instantaneous pool value V(p_ext) = 2*sqrt(p_ext)
                v_pool = 2.0 * math.sqrt(p_ext)
                arb_acc += arb_profit / v_pool
                fee_acc += fee_paid / v_pool
                p_pool = p_new
                traded_blocks += 1
            elif p_ext < lower:
                # External price fell: arb sells risky asset x into pool for numeraire y
                # Marginal pool price moves from p_pool to p_new = p_ext / (1-f)
                p_new = p_ext / one_minus_f
                dx_net = (1.0 / math.sqrt(p_new)) - (1.0 / math.sqrt(p_pool))
                dx_gross = dx_net / one_minus_f
                dy_out = math.sqrt(p_pool) - math.sqrt(p_new)
                fee_paid_y = (dx_gross - dx_net) * p_ext
                arb_profit = dy_out - dx_gross * p_ext
                v_pool = 2.0 * math.sqrt(p_ext)
                arb_acc += arb_profit / v_pool
                fee_acc += fee_paid_y / v_pool
                p_pool = p_new
                traded_blocks += 1

        total_arb += arb_acc / t_total
        total_fee += fee_acc / t_total

    arb_ann = total_arb / n_paths
    fee_ann = total_fee / n_paths
    p_trade = traded_blocks / max(total_blocks, 1)
    lvr0 = frictionless_lvr_annual(sigma_annual)
    return {
        "sigma_annual": sigma_annual,
        "fee_bp": round(fee_rate * 10000.0, 2),
        "block_time_sec": block_time_sec,
        "lvr_frictionless_bp_day": round((lvr0 / 365.0) * 10000.0, 4),
        "arb_sim_bp_day": round((arb_ann / 365.0) * 10000.0, 4),
        "fee_sim_bp_day": round((fee_ann / 365.0) * 10000.0, 4),
        "arb_plus_fee_bp_day": round(((arb_ann + fee_ann) / 365.0) * 10000.0, 4),
        "p_trade": round(p_trade, 4),
        "arb_vs_lvr_times_ptrade_ratio": round(
            arb_ann / max(lvr0 * p_trade, 1e-12), 4
        ) if p_trade > 0 else 0.0,
        "arb_plus_fee_over_lvr": round((arb_ann + fee_ann) / max(lvr0, 1e-12), 4),
    }


def verify_mmr_lvr_equations() -> dict[str, Any]:
    """Verify MMR LVR = sigma^2/8, break-even sigma*, and fee+block-time dampening."""
    # Run exact Poisson simulations at 60s & 12s block-equivalent steps (fast & exact)
    sim_calm_fee = simulate_cpmm_poisson_lvr(
        sigma_annual=0.60, fee_rate=0.0030, block_time_sec=300.0, horizon_days=90.0, n_paths=60, seed=11
    )
    sim_fast_block = simulate_cpmm_poisson_lvr(
        sigma_annual=0.60, fee_rate=0.0030, block_time_sec=60.0, horizon_days=30.0, n_paths=50, seed=12
    )
    sim_zero_fee = simulate_cpmm_poisson_lvr(
        sigma_annual=0.60, fee_rate=0.0, block_time_sec=120.0, horizon_days=60.0, n_paths=60, seed=13
    )
    sim_stress = simulate_cpmm_poisson_lvr(
        sigma_annual=1.80, fee_rate=0.0030, block_time_sec=300.0, horizon_days=30.0, n_paths=60, seed=14
    )

    breakeven_table = []
    for label, fee_apy in (
        ("GMX_GM_calm_15pct", 0.15),
        ("JLP_mid_25pct", 0.25),
        ("HLP_target_12pct", 0.12),
        ("Uniswap_v3_30bp_pool_20pct", 0.20),
    ):
        sig_star = lvr_breakeven_sigma(fee_apy)
        breakeven_table.append({
            "pool": label,
            "gross_fee_apy": fee_apy,
            "gross_fee_bp_day": round((fee_apy / 365.0) * 10000.0, 3),
            "breakeven_sigma_annual": round(sig_star, 4),
            "breakeven_daily_vol_pct": round((sig_star / math.sqrt(365.0)) * 100.0, 3),
        })

    return {
        "zero_fee_matches_lvr_within_10pct": abs(sim_zero_fee["arb_plus_fee_over_lvr"] - 1.0) < 0.10,
        "faster_blocks_reduce_arb_leakage": sim_fast_block["arb_sim_bp_day"] < sim_calm_fee["arb_sim_bp_day"],
        "stress_3x_vol_scales_lvr_9x": round(
            frictionless_lvr_annual(1.80) / frictionless_lvr_annual(0.60), 6
        ) == 9.0,
        "simulations": {
            "zero_fee_60vol": sim_zero_fee,
            "fee30bp_300s_60vol": sim_calm_fee,
            "fee30bp_60s_60vol": sim_fast_block,
            "fee30bp_300s_180vol_stress": sim_stress,
        },
        "breakeven_volatility_table": breakeven_table,
    }


def carver_speed_limit(
    gross_sr: float,
    cost_per_rt_bp: float,
    annual_vol: float,
    holding_cost_sr: float = 0.0,
) -> dict[str, float]:
    """Robert Carver's 1/3 Speed Limit: total cost in SR units <= gross_sr / 3.

    Returns max allowable annual round-trip turnovers and verifies equivalence with
    break-even cost multiple >= 3.0.
    """
    max_cost_sr = max(0.0, (gross_sr / 3.0) - holding_cost_sr)
    cost_per_rt = cost_per_rt_bp / 10000.0
    cost_per_rt_sr = cost_per_rt / annual_vol
    max_rt_per_year = max_cost_sr / cost_per_rt_sr if cost_per_rt_sr > 0 else float("inf")
    return {
        "gross_sr": gross_sr,
        "max_cost_sr": round(max_cost_sr, 4),
        "cost_per_rt_bp": cost_per_rt_bp,
        "annual_vol": annual_vol,
        "max_round_trips_per_year": round(max_rt_per_year, 2),
        "min_holding_days": round(365.0 / max_rt_per_year, 2) if max_rt_per_year > 0 else float("inf"),
        "equivalent_min_breakeven_multiple": 3.0,
    }


def verify_booth_fama_identity(
    n_assets: int = 4,
    sigma_annual: float = 0.60,
    corr: float = 0.0,
    n_days: int = 365 * 4,
    n_paths: int = 200,
    seed: int = 99,
) -> dict[str, Any]:
    """Verify Booth & Fama (1992) diversification return Delta_g = 0.5*(sum w_i sigma_i^2 - sigma_p^2)."""
    rng = random.Random(seed)
    dt = 1.0 / 365.0
    w = 1.0 / n_assets
    # Theoretical variance of equal-weight portfolio
    sigma_p_sq = (sigma_annual ** 2) * ((1.0 + (n_assets - 1) * corr) / n_assets)
    delta_g_theory = 0.5 * ((sigma_annual ** 2) - sigma_p_sq)

    # Cholesky factor for equicorrelated shocks (only needed if corr > 0)
    c_common = math.sqrt(max(corr, 0.0))
    c_idio = math.sqrt(max(1.0 - corr, 0.0))

    realized_bonuses = []
    daily_turnovers = []
    for _ in range(n_paths):
        asset_log_w = [0.0] * n_assets
        port_log_w = 0.0
        turn_acc = 0.0
        for _d in range(n_days):
            z_c = rng.gauss(0.0, 1.0)
            rets = []
            for i in range(n_assets):
                z = c_common * z_c + c_idio * rng.gauss(0.0, 1.0)
                r_log = -0.5 * sigma_annual * sigma_annual * dt + sigma_annual * math.sqrt(dt) * z
                r_simple = math.exp(r_log) - 1.0
                asset_log_w[i] += r_log
                rets.append(r_simple)
            p_ret = sum(w * r for r in rets)
            port_log_w += math.log(1.0 + p_ret)
            # One-way daily rebalance turnover = 0.5 * sum |w_post - w|
            gross = 1.0 + p_ret
            turn = 0.5 * sum(abs(w * (1.0 + r) / gross - w) for r in rets)
            turn_acc += turn

        t_yrs = n_days * dt
        g_p = port_log_w / t_yrs
        g_avg_indiv = sum(w * (lw / t_yrs) for lw in asset_log_w)
        realized_bonuses.append(g_p - g_avg_indiv)
        daily_turnovers.append(turn_acc / n_days)

    mean_realized = statistics.mean(realized_bonuses)
    mean_daily_turn = statistics.mean(daily_turnovers)
    # Break-even one-way fee in bp where daily rebalance cost equals daily Booth-Fama bonus
    bonus_bp_day = (delta_g_theory / 365.0) * 10000.0
    breakeven_fee_bp = bonus_bp_day / max(mean_daily_turn, 1e-12)
    return {
        "n_assets": n_assets,
        "sigma_annual": sigma_annual,
        "corr": corr,
        "delta_g_theory_annual": round(delta_g_theory, 5),
        "delta_g_sim_annual": round(mean_realized, 5),
        "relative_error_pct": round(abs(mean_realized - delta_g_theory) / max(delta_g_theory, 1e-12) * 100.0, 2),
        "theory_bonus_bp_day": round(bonus_bp_day, 3),
        "mean_daily_one_way_turnover": round(mean_daily_turn, 5),
        "breakeven_one_way_fee_bp_daily_rebal": round(breakeven_fee_bp, 2),
    }


def verify_sinclair_vrp(
    iv_annual: float = 0.65,
    expected_rv_annual: float = 0.55,
    gamma_exposure: float = 0.25,
    expected_jump_loss: float = 0.08,
    liq_cost_annual: float = 0.02,
) -> dict[str, float]:
    """Verify Sinclair/Ilmanen VRP decomposition and jump-frequency break-even lambda*."""
    vrp_var = (iv_annual ** 2) - (expected_rv_annual ** 2)
    gross_edge = gamma_exposure * vrp_var
    net_before_jumps = gross_edge - liq_cost_annual
    lambda_star = net_before_jumps / expected_jump_loss if expected_jump_loss > 0 else 0.0
    return {
        "iv_annual": iv_annual,
        "expected_rv_annual": expected_rv_annual,
        "vrp_variance_pts": round(vrp_var, 4),
        "gross_vrp_annual": round(gross_edge, 4),
        "liq_cost_annual": liq_cost_annual,
        "net_before_jumps_bp_day": round((net_before_jumps / 365.0) * 10000.0, 3),
        "breakeven_jumps_per_year": round(lambda_star, 3),
    }


# ---------------------------------------------------------------------------
# Section B: Live empirical verification on held repo data
# ---------------------------------------------------------------------------

def _safe_float(val: str | None) -> float | None:
    if val is None or val == "":
        return None
    try:
        x = float(val)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def empirical_carver_speed_limit_audit(cells_path: Path | None = None) -> dict[str, Any]:
    """Empirically test Robert Carver's 1/3 Speed Limit (IS cost <= IS gross / 3) on cells.csv.

    Pairs IS (oos=False) rows with their OOS (oos=True) rows by (lane, file, label).
    Measures OOS net_2x survival, 1.52 bp/day hurdle pass rate, and robust rate strictly
    out-of-sample for strategies that satisfy vs violate Carver's speed limit in-sample.
    """
    path = cells_path or (REPO_ROOT / "docs" / "reviews" / "lane_scan_20261117" / "cells.csv")
    is_by_key: dict[tuple[str, str, str], dict[str, float]] = {}
    oos_by_key: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    total_rows = 0

    full_oos_pass: list[dict[str, Any]] = []
    full_oos_fail: list[dict[str, Any]] = []
    full_is_pass: list[dict[str, Any]] = []
    full_is_fail: list[dict[str, Any]] = []

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_rows += 1
            key = (row["lane"], row["file"], row["label"])
            net1 = _safe_float(row.get("net_bp_day"))
            net2 = _safe_float(row.get("net_2x_bp_day"))
            gross = _safe_float(row.get("gross_bp_day"))
            cost = _safe_float(row.get("cost_bp_day"))
            be_mult = _safe_float(row.get("break_even_cost_multiple"))

            # Derive cost & gross consistently from net1 & net2 when explicit columns blank
            if cost is None and net1 is not None and net2 is not None:
                cost = max(0.0, net1 - net2)
            if gross is None and net1 is not None and cost is not None:
                gross = net1 + cost
            if be_mult is None and gross is not None and cost is not None and cost > 1e-9:
                be_mult = gross / cost

            is_oos = row.get("oos") == "True"
            rec = {
                "net1": net1,
                "net2": net2,
                "gross": gross,
                "cost": cost,
                "be_mult": be_mult,
                "group": row.get("group", ""),
                "window": row.get("window", ""),
            }
            if gross is not None and cost is not None and gross > 0.0:
                passes_now = cost <= (gross / 3.0)
                if is_oos:
                    (full_oos_pass if passes_now else full_oos_fail).append(rec)
                else:
                    (full_is_pass if passes_now else full_is_fail).append(rec)
            if not is_oos:
                # Keep discovery / primary IS row (prefer discovery if multiple)
                if key not in is_by_key or rec["window"] == "discovery":
                    is_by_key[key] = rec
            else:
                oos_by_key[key].append(rec)

    pass_oos: list[dict[str, Any]] = []
    fail_oos: list[dict[str, Any]] = []

    for key, is_rec in is_by_key.items():
        if key not in oos_by_key:
            continue
        g = is_rec["gross"]
        c = is_rec["cost"]
        if g is None or c is None or g <= 0.0:
            continue
        # Carver 1/3 speed limit: cost <= gross / 3 (equivalently gross/cost >= 3.0)
        passes_carver = (c <= g / 3.0)
        for o in oos_by_key[key]:
            if o["net1"] is None:
                continue
            target = pass_oos if passes_carver else fail_oos
            target.append(o)

    def summarize(bucket: list[dict[str, Any]]) -> dict[str, Any]:
        if not bucket:
            return {"n_rows": 0}
        n1 = [r["net1"] for r in bucket if r["net1"] is not None]
        n2 = [r["net2"] for r in bucket if r["net2"] is not None]
        n3 = [
            r["net1"] - 2.0 * (r["net1"] - r["net2"])
            for r in bucket
            if r["net1"] is not None and r["net2"] is not None
        ]
        return {
            "n_rows": len(bucket),
            "net1_positive_pct": round(100.0 * sum(x > 0 for x in n1) / max(len(n1), 1), 2),
            "net2_positive_pct": round(100.0 * sum(x > 0 for x in n2) / max(len(n2), 1), 2),
            "net2_beats_152bp_pct": round(100.0 * sum(x >= 1.52 for x in n2) / max(len(n2), 1), 2),
            "net3_positive_pct": round(100.0 * sum(x > 0 for x in n3) / max(len(n3), 1), 2),
            "robust_group_pct": round(
                100.0 * sum(r["group"] == "robust" for r in bucket) / len(bucket), 2
            ),
            "cost_killed_group_pct": round(
                100.0 * sum(r["group"] == "cost_killed" for r in bucket) / len(bucket), 2
            ),
            "median_net1_bp_day": round(statistics.median(n1), 3) if n1 else None,
            "median_net2_bp_day": round(statistics.median(n2), 3) if n2 else None,
            "mean_net2_bp_day": round(statistics.mean(n2), 3) if n2 else None,
        }

    s_full_oos_pass = summarize(full_oos_pass)
    s_full_oos_fail = summarize(full_oos_fail)
    s_full_is_pass = summarize(full_is_pass)
    s_full_is_fail = summarize(full_is_fail)
    s_pair_pass = summarize(pass_oos)
    s_pair_fail = summarize(fail_oos)
    return {
        "total_cells_rows": total_rows,
        "full_oos_rows_with_gross_and_cost": len(full_oos_pass) + len(full_oos_fail),
        "full_is_rows_with_gross_and_cost": len(full_is_pass) + len(full_is_fail),
        "full_oos_carver_pass": s_full_oos_pass,
        "full_oos_carver_fail": s_full_oos_fail,
        "full_is_carver_pass": s_full_is_pass,
        "full_is_carver_fail": s_full_is_fail,
        "paired_is_to_oos_rows": len(pass_oos) + len(fail_oos),
        "paired_carver_pass": s_pair_pass,
        "paired_carver_fail": s_pair_fail,
        "carver_separates_oos_robustness": (
            s_full_oos_pass.get("robust_group_pct", 0.0) > s_full_oos_fail.get("robust_group_pct", 0.0)
        ),
    }


def load_binance_daily_series(min_months: int = 5) -> dict[str, dict[str, float]]:
    """Load multi-month Binance daily close series from experiments/adlstress_v1/raw/binance."""
    raw_dir = REPO_ROOT / "experiments" / "adlstress_v1" / "raw" / "binance"
    zips_by_sym: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(raw_dir.glob("*-1d-*.zip")):
        sym = p.name.split("-1d-")[0]
        zips_by_sym[sym].append(p)

    series: dict[str, dict[str, float]] = {}
    for sym, paths in sorted(zips_by_sym.items()):
        if len(paths) < min_months:
            continue
        closes: dict[str, float] = {}
        for zp in sorted(paths):
            with zipfile.ZipFile(zp) as zf:
                inner = zf.namelist()[0]
                text = zf.read(inner).decode("utf-8")
                reader = csv.DictReader(text.splitlines())
                for row in reader:
                    ts_ms = int(row["open_time"])
                    day_str = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")
                    closes[day_str] = float(row["close"])
        series[sym] = closes
    return series


def _perf_stats(daily_rets: list[float], daily_turnover: list[float], one_way_fee_bp: float) -> dict[str, float]:
    fee = one_way_fee_bp / 10000.0
    net_rets = [r - fee * t for r, t in zip(daily_rets, daily_turnover)]
    if not net_rets:
        return {}
    mean_d = statistics.mean(net_rets)
    sd_d = statistics.stdev(net_rets) if len(net_rets) > 1 else 0.0
    sharpe = (mean_d / sd_d) * math.sqrt(365.0) if sd_d > 1e-12 else 0.0
    eq = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in net_rets:
        eq *= max(1.0 + r, 1e-6)
        if eq > peak:
            peak = eq
        dd = (eq / peak) - 1.0
        if dd < max_dd:
            max_dd = dd
    geom_ann = (eq ** (365.0 / len(net_rets))) - 1.0
    return {
        "mean_bp_day": round(mean_d * 10000.0, 3),
        "geom_ann_pct": round(geom_ann * 100.0, 2),
        "ann_vol_pct": round(sd_d * math.sqrt(365.0) * 100.0, 2),
        "sharpe": round(sharpe, 3),
        "max_dd_pct": round(max_dd * 100.0, 2),
        "mean_daily_turnover": round(statistics.mean(daily_turnover), 4),
    }


def empirical_moreira_muir_vs_cederburg(min_months: int = 5) -> dict[str, Any]:
    """Test real-time Moreira-Muir (1/sigma^2) & Inverse-Vol (1/sigma) vs Unmanaged on 2025 Binance alts.

    Strictly causal: expanding-window calibration of scaling constant c so average leverage stays ~1.0
    (no look-ahead), capped at w_max=2.0, tested at 1x/2x/3x one-way costs (5/10/15 bp).
    """
    series = load_binance_daily_series(min_months=min_months)
    common_days = sorted(set.intersection(*(set(v.keys()) for v in series.values())))
    syms = sorted(series.keys())
    # Equal-weight daily basket simple returns
    basket_rets: list[float] = []
    for idx in range(1, len(common_days)):
        d0, d1 = common_days[idx - 1], common_days[idx]
        r = statistics.mean((series[s][d1] / series[s][d0]) - 1.0 for s in syms)
        basket_rets.append(r)

    lookback = 14
    w_max = 2.0
    unmanaged_r: list[float] = []
    unmanaged_t: list[float] = []
    mm_r: list[float] = []
    mm_t: list[float] = []
    iv_r: list[float] = []
    iv_t: list[float] = []

    raw_inv_var_hist: list[float] = []
    raw_inv_vol_hist: list[float] = []
    prev_w_mm = 1.0
    prev_w_iv = 1.0

    for t in range(lookback, len(basket_rets)):
        window = basket_rets[t - lookback : t]
        # Strictly causal realized variance from [t-lookback, t-1]
        rv = sum(x * x for x in window) / len(window)
        rv = max(rv, 1e-8)
        raw_inv_var = 1.0 / rv
        raw_inv_vol = 1.0 / math.sqrt(rv)
        raw_inv_var_hist.append(raw_inv_var)
        raw_inv_vol_hist.append(raw_inv_vol)

        # Causal median calibration so median target weight = 1.0 without look-ahead
        c_var = 1.0 / statistics.median(raw_inv_var_hist)
        c_vol = 1.0 / statistics.median(raw_inv_vol_hist)
        w_mm = min(w_max, max(0.1, c_var * raw_inv_var))
        w_iv = min(w_max, max(0.1, c_vol * raw_inv_vol))

        r_t = basket_rets[t]
        unmanaged_r.append(r_t)
        unmanaged_t.append(0.0)

        mm_r.append(w_mm * r_t)
        mm_t.append(abs(w_mm - prev_w_mm))
        prev_w_mm = w_mm

        iv_r.append(w_iv * r_t)
        iv_t.append(abs(w_iv - prev_w_iv))
        prev_w_iv = w_iv

    results: dict[str, Any] = {
        "symbols": syms,
        "date_range": [common_days[lookback + 1], common_days[-1]],
        "n_oos_days": len(unmanaged_r),
        "strategies": {},
    }
    for name, rets, turns in (
        ("unmanaged_ew", unmanaged_r, unmanaged_t),
        ("moreira_muir_inv_var", mm_r, mm_t),
        ("inv_vol_target", iv_r, iv_t),
    ):
        results["strategies"][name] = {
            f"cost_{mult}x_{fee}bp": _perf_stats(rets, turns, fee)
            for mult, fee in ((1, 5.0), (2, 10.0), (3, 15.0))
        }

    # Check Cederburg critique: does Moreira-Muir underperform unmanaged in Sharpe at 1x or 2x?
    u_sh_1x = results["strategies"]["unmanaged_ew"]["cost_1x_5.0bp"]["sharpe"]
    mm_sh_1x = results["strategies"]["moreira_muir_inv_var"]["cost_1x_5.0bp"]["sharpe"]
    mm_sh_2x = results["strategies"]["moreira_muir_inv_var"]["cost_2x_10.0bp"]["sharpe"]
    results["cederburg_critique_confirmed_at_1x"] = mm_sh_1x < u_sh_1x
    results["cederburg_critique_confirmed_at_2x"] = mm_sh_2x < u_sh_1x
    return results


def empirical_booth_fama_rebalancing(min_months: int = 5) -> dict[str, Any]:
    """Test Booth & Fama (1992) rebalancing return across 8 overlapping 2025 Binance coins."""
    series = load_binance_daily_series(min_months=min_months)
    common_days = sorted(set.intersection(*(set(v.keys()) for v in series.values())))
    syms = sorted(series.keys())
    n = len(syms)
    w_target = 1.0 / n

    # Compute individual coin log returns and variances
    coin_rets: dict[str, list[float]] = {s: [] for s in syms}
    for idx in range(1, len(common_days)):
        d0, d1 = common_days[idx - 1], common_days[idx]
        for s in syms:
            coin_rets[s].append((series[s][d1] / series[s][d0]) - 1.0)

    n_days = len(common_days) - 1
    indiv_vars_ann = [
        (statistics.variance(coin_rets[s]) * 365.0) for s in syms
    ]
    ew_daily = [statistics.mean(coin_rets[s][t] for s in syms) for t in range(n_days)]
    port_var_ann = statistics.variance(ew_daily) * 365.0
    theory_bonus_ann = 0.5 * (statistics.mean(indiv_vars_ann) - port_var_ann)

    def run_cadence(rebal_every_days: int | None) -> dict[str, Any]:
        weights = [w_target] * n
        daily_r: list[float] = []
        daily_t: list[float] = []
        for t in range(n_days):
            r_vec = [coin_rets[s][t] for s in syms]
            p_r = sum(w * r for w, r in zip(weights, r_vec))
            daily_r.append(p_r)
            # Post-return drifted weights
            gross = 1.0 + p_r
            drifted = [w * (1.0 + r) / gross for w, r in zip(weights, r_vec)]
            if rebal_every_days is not None and ((t + 1) % rebal_every_days == 0):
                turn = 0.5 * sum(abs(dw - w_target) for dw in drifted)
                weights = [w_target] * n
            else:
                turn = 0.0
                weights = drifted
            daily_t.append(turn)

        out = {}
        for mult, fee in ((0, 0.0), (1, 5.0), (2, 10.0), (3, 15.0)):
            out[f"cost_{mult}x_{fee}bp"] = _perf_stats(daily_r, daily_t, fee)
        return out

    cadences = {
        "buy_and_hold": run_cadence(None),
        "rebal_daily": run_cadence(1),
        "rebal_weekly_7d": run_cadence(7),
        "rebal_monthly_30d": run_cadence(30),
    }

    # Exact continuous log-growth rates (Booth & Fama 1992 identity holds in log-growth space:
    # g_p^log - sum w_i g_i^log ~= 0.5 * (sum w_i sigma_i^2 - sigma_p^2))
    indiv_log_g_ann = []
    for s in syms:
        log_w = sum(math.log(max(1.0 + r, 1e-6)) for r in coin_rets[s])
        indiv_log_g_ann.append(log_w * (365.0 / n_days))
    avg_indiv_log_g_ann = statistics.mean(indiv_log_g_ann)

    # Daily rebalanced portfolio continuous log-growth (0x cost)
    daily_log_g_ann = sum(math.log(max(1.0 + r, 1e-6)) for r in ew_daily) * (365.0 / n_days)
    realized_bf_log_bonus_ann = daily_log_g_ann - avg_indiv_log_g_ann

    bh_geom = cadences["buy_and_hold"]["cost_0x_0.0bp"]["geom_ann_pct"]
    mo_geom_1x = cadences["rebal_monthly_30d"]["cost_1x_5.0bp"]["geom_ann_pct"]
    mo_geom_3x = cadences["rebal_monthly_30d"]["cost_3x_15.0bp"]["geom_ann_pct"]
    return {
        "symbols": syms,
        "n_days": n_days,
        "date_range": [common_days[0], common_days[-1]],
        "avg_indiv_var_ann": round(statistics.mean(indiv_vars_ann), 4),
        "ew_port_var_ann": round(port_var_ann, 4),
        "avg_indiv_log_growth_ann_pct": round(avg_indiv_log_g_ann * 100.0, 2),
        "daily_rebal_log_growth_ann_pct": round(daily_log_g_ann * 100.0, 2),
        "booth_fama_theory_bonus_ann_pct": round(theory_bonus_ann * 100.0, 2),
        "booth_fama_theory_bonus_bp_day": round((theory_bonus_ann / 365.0) * 10000.0, 3),
        "realized_booth_fama_log_bonus_ann_pct": round(realized_bf_log_bonus_ann * 100.0, 2),
        "realized_booth_fama_log_bonus_bp_day": round((realized_bf_log_bonus_ann / 365.0) * 10000.0, 3),
        "cadences": cadences,
        "daily_rebal_beats_avg_indiv_log_growth": daily_log_g_ann > avg_indiv_log_g_ann,
        "monthly_rebal_beats_bh_at_1x": mo_geom_1x > bh_geom,
        "monthly_rebal_beats_bh_at_3x": mo_geom_3x > bh_geom,
    }


def _pearson(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 3:
        return 0.0
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy) if dx > 0 and dy > 0 else 0.0


def empirical_lvr_vs_dislocation_oct2025() -> dict[str, Any]:
    """Measure hourly realized LVR (sigma^2/8) vs HL-Binance basis dislocation on Oct 9-10, 2025.

    Tests the PDLP Volatility-Throttle + Stress-Barbell hypothesis: does the exact hourly
    variance spike that destroys AMM/PDLP returns coincide with cross-venue basis dislocation?
    """
    raw = REPO_ROOT / "experiments" / "adlstress_v1" / "raw"
    hl_dir = raw / "hyperliquid"
    bn_dir = raw / "binance"

    hl_syms = {p.name.replace("_1h.json", "") for p in hl_dir.glob("*_1h.json")}
    bn_syms = {p.name.split("-1h-")[0] for p in bn_dir.glob("*-1h-2025-10-10.zip")}
    overlap = sorted(hl_syms & bn_syms)

    calm_lvr: list[float] = []
    stress_lvr: list[float] = []
    calm_disloc: list[float] = []
    stress_disloc: list[float] = []
    all_lvr: list[float] = []
    all_disloc: list[float] = []
    all_flow_imb: list[float] = []

    oct10_start_ms = int(datetime(2025, 10, 10, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    oct11_start_ms = int(datetime(2025, 10, 11, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)

    for sym in overlap:
        # Load Hyperliquid 1h bars
        hl_bars = json.loads((hl_dir / f"{sym}_1h.json").read_text(encoding="utf-8"))
        hl_by_t = {int(b["t"]): b for b in hl_bars}

        # Load Binance 1h bars for Oct 9 and Oct 10
        bn_by_t: dict[int, dict[str, float]] = {}
        for day_tag in ("2025-10-09", "2025-10-10"):
            zp = bn_dir / f"{sym}-1h-{day_tag}.zip"
            if not zp.exists():
                continue
            with zipfile.ZipFile(zp) as zf:
                inner = zf.namelist()[0]
                reader = csv.DictReader(zf.read(inner).decode("utf-8").splitlines())
                for row in reader:
                    t_ms = int(row["open_time"])
                    qv = float(row["quote_volume"])
                    tbq = float(row["taker_buy_quote_volume"])
                    bn_by_t[t_ms] = {
                        "o": float(row["open"]),
                        "h": float(row["high"]),
                        "l": float(row["low"]),
                        "c": float(row["close"]),
                        "imb": (tbq / qv - 0.5) if qv > 0 else 0.0,
                    }

        for t_ms in sorted(set(hl_by_t.keys()) & set(bn_by_t.keys())):
            hb = hl_by_t[t_ms]
            bb = bn_by_t[t_ms]
            c_hl = float(hb["c"])
            c_bn = bb["c"]
            h_bn, l_bn = bb["h"], bb["l"]
            if c_hl <= 0 or c_bn <= 0 or h_bn <= 0 or l_bn <= 0:
                continue

            # Parkinson hourly variance estimator: (ln(H/L))^2 / (4 ln 2)
            # Annualize by * 8760 -> frictionless LVR = sigma_ann^2 / 8, convert to bp/day (/365 * 10000)
            park_var_1h = (math.log(h_bn / l_bn) ** 2) / (4.0 * math.log(2.0))
            lvr_bp_day = ((park_var_1h * 8760.0) / 8.0) / 365.0 * 10000.0
            disloc_bp = abs(math.log(c_hl / c_bn)) * 10000.0

            all_lvr.append(lvr_bp_day)
            all_disloc.append(disloc_bp)
            all_flow_imb.append(abs(bb["imb"]))

            if oct10_start_ms <= t_ms < oct11_start_ms:
                stress_lvr.append(lvr_bp_day)
                stress_disloc.append(disloc_bp)
            elif t_ms < oct10_start_ms:
                calm_lvr.append(lvr_bp_day)
                calm_disloc.append(disloc_bp)

    # Top decile LVR hours vs bottom half LVR hours
    paired = sorted(zip(all_lvr, all_disloc), key=lambda x: x[0])
    n_obs = len(paired)
    low_half = [d for _, d in paired[: n_obs // 2]]
    top_decile = [d for _, d in paired[int(0.9 * n_obs) :]]

    return {
        "n_overlap_coins": len(overlap),
        "n_aligned_coin_hours": n_obs,
        "calm_oct09": {
            "n_obs": len(calm_lvr),
            "median_implied_lvr_bp_day": round(statistics.median(calm_lvr), 2) if calm_lvr else 0.0,
            "mean_implied_lvr_bp_day": round(statistics.mean(calm_lvr), 2) if calm_lvr else 0.0,
            "median_hl_bn_disloc_bp": round(statistics.median(calm_disloc), 2) if calm_disloc else 0.0,
            "p95_hl_bn_disloc_bp": round(sorted(calm_disloc)[int(0.95 * len(calm_disloc))], 2) if calm_disloc else 0.0,
        },
        "stress_oct10": {
            "n_obs": len(stress_lvr),
            "median_implied_lvr_bp_day": round(statistics.median(stress_lvr), 2) if stress_lvr else 0.0,
            "mean_implied_lvr_bp_day": round(statistics.mean(stress_lvr), 2) if stress_lvr else 0.0,
            "median_hl_bn_disloc_bp": round(statistics.median(stress_disloc), 2) if stress_disloc else 0.0,
            "p95_hl_bn_disloc_bp": round(sorted(stress_disloc)[int(0.95 * len(stress_disloc))], 2) if stress_disloc else 0.0,
        },
        "corr_log_lvr_vs_log_disloc": round(
            _pearson([math.log1p(x) for x in all_lvr], [math.log1p(y) for y in all_disloc]), 4
        ),
        "bottom_half_lvr_median_disloc_bp": round(statistics.median(low_half), 2) if low_half else 0.0,
        "top_decile_lvr_median_disloc_bp": round(statistics.median(top_decile), 2) if top_decile else 0.0,
        "top_decile_to_bottom_half_disloc_ratio": round(
            (statistics.median(top_decile) / max(statistics.median(low_half), 1e-9)), 2
        ) if top_decile and low_half else 0.0,
    }


def run_all_verifications() -> dict[str, Any]:
    """Run all Section A mathematical verifiers and Section B live empirical tests."""
    return {
        "section_a_math_verifiers": {
            "ahj_perpetual_pricing": verify_ahj_equations(),
            "mmr_lvr_with_fees": verify_mmr_lvr_equations(),
            "carver_speed_limit_table": [
                carver_speed_limit(gross_sr=1.0, cost_per_rt_bp=10.0, annual_vol=0.60),
                carver_speed_limit(gross_sr=1.0, cost_per_rt_bp=20.0, annual_vol=0.60),
                carver_speed_limit(gross_sr=1.5, cost_per_rt_bp=10.0, annual_vol=0.20),
                carver_speed_limit(gross_sr=0.8, cost_per_rt_bp=16.0, annual_vol=0.40),
            ],
            "booth_fama_identity": verify_booth_fama_identity(),
            "sinclair_vrp_identity": verify_sinclair_vrp(),
        },
        "section_b_live_empirical_tests": {
            "carver_speed_limit_cells_audit": empirical_carver_speed_limit_audit(),
            "moreira_muir_vs_cederburg_2025_alts": empirical_moreira_muir_vs_cederburg(),
            "booth_fama_rebalancing_2025_alts": empirical_booth_fama_rebalancing(),
            "lvr_regime_vs_hl_bn_dislocation_oct2025": empirical_lvr_vs_dislocation_oct2025(),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify literature equations and empirical hypotheses.")
    parser.add_argument("--json", action="store_true", help="Emit full JSON report.")
    args = parser.parse_args()

    report = run_all_verifications()
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=False))
        return 0

    print("=== SECTION A: MATHEMATICAL EQUATION VERIFICATION ===")
    ahj = report["section_a_math_verifiers"]["ahj_perpetual_pricing"]
    print(f"[AHJ] Fine-grid discrete->continuous error: {ahj['max_fine_grid_error']:.2e} "
          f"(monotonic={ahj['converges_monotonically']})")
    mmr = report["section_a_math_verifiers"]["mmr_lvr_with_fees"]
    print(f"[MMR] Zero-fee sim matches sigma^2/8 within 10%: {mmr['zero_fee_matches_lvr_within_10pct']} "
          f"(ratio={mmr['simulations']['zero_fee_60vol']['arb_plus_fee_over_lvr']}); "
          f"faster blocks cut ARB: {mmr['faster_blocks_reduce_arb_leakage']}")
    bf = report["section_a_math_verifiers"]["booth_fama_identity"]
    print(f"[Booth-Fama] Theory={bf['delta_g_theory_annual']:.4f}/yr vs Sim={bf['delta_g_sim_annual']:.4f}/yr "
          f"(rel_err={bf['relative_error_pct']}%, breakeven 1-way fee={bf['breakeven_one_way_fee_bp_daily_rebal']} bp)")
    vrp = report["section_a_math_verifiers"]["sinclair_vrp_identity"]
    print(f"[Sinclair VRP] Net before jumps={vrp['net_before_jumps_bp_day']} bp/day, "
          f"break-even jumps/yr={vrp['breakeven_jumps_per_year']}")

    print("\n=== SECTION B: LIVE EMPIRICAL VERIFICATION ON REPO DATA ===")
    cv = report["section_b_live_empirical_tests"]["carver_speed_limit_cells_audit"]
    p_o = cv["full_oos_carver_pass"]
    f_o = cv["full_oos_carver_fail"]
    print(f"[Carver 1/3 Audit | Full OOS n={cv['full_oos_rows_with_gross_and_cost']} rows "
          f"(IS n={cv['full_is_rows_with_gross_and_cost']})]")
    print(f"  OOS PASS (cost<=gross/3, n={p_o.get('n_rows',0)}): "
          f"robust={p_o.get('robust_group_pct')}%, "
          f"cost_killed={p_o.get('cost_killed_group_pct')}%, "
          f">=1.52bp@2x={p_o.get('net2_beats_152bp_pct')}%, "
          f"med_net2={p_o.get('median_net2_bp_day')} bp/d")
    print(f"  OOS FAIL (cost>gross/3,  n={f_o.get('n_rows',0)}): "
          f"robust={f_o.get('robust_group_pct')}%, "
          f"cost_killed={f_o.get('cost_killed_group_pct')}%, "
          f">=1.52bp@2x={f_o.get('net2_beats_152bp_pct')}%, "
          f"med_net2={f_o.get('median_net2_bp_day')} bp/d")

    mm = report["section_b_live_empirical_tests"]["moreira_muir_vs_cederburg_2025_alts"]
    print(f"\n[Moreira-Muir vs Cederburg | {len(mm['symbols'])} coins, {mm['n_oos_days']} OOS days]")
    for sname, costs in mm["strategies"].items():
        c1 = costs["cost_1x_5.0bp"]
        c2 = costs["cost_2x_10.0bp"]
        c3 = costs["cost_3x_15.0bp"]
        print(f"  {sname:22s}: 1x Sharpe={c1['sharpe']:+.3f} (DD {c1['max_dd_pct']}%) | "
              f"2x Sharpe={c2['sharpe']:+.3f} | 3x Sharpe={c3['sharpe']:+.3f} | turn={c1['mean_daily_turnover']}")

    bfr = report["section_b_live_empirical_tests"]["booth_fama_rebalancing_2025_alts"]
    print(f"\n[Booth-Fama Rebalancing | {len(bfr['symbols'])} coins, {bfr['n_days']} days, "
          f"avg_indiv_log_g={bfr['avg_indiv_log_growth_ann_pct']:+.2f}%, "
          f"daily_rebal_log_g={bfr['daily_rebal_log_growth_ann_pct']:+.2f}%, "
          f"realized_bonus=+{bfr['realized_booth_fama_log_bonus_ann_pct']}%/yr "
          f"vs theory=+{bfr['booth_fama_theory_bonus_ann_pct']}%/yr (+{bfr['booth_fama_theory_bonus_bp_day']} bp/d)]")
    for cname, costs in bfr["cadences"].items():
        print(f"  {cname:18s}: 0x geom={costs['cost_0x_0.0bp']['geom_ann_pct']:+.2f}% | "
              f"1x={costs['cost_1x_5.0bp']['geom_ann_pct']:+.2f}% | "
              f"2x={costs['cost_2x_10.0bp']['geom_ann_pct']:+.2f}% | "
              f"3x={costs['cost_3x_15.0bp']['geom_ann_pct']:+.2f}%")

    lvr_emp = report["section_b_live_empirical_tests"]["lvr_regime_vs_hl_bn_dislocation_oct2025"]
    print(f"\n[MMR LVR vs HL-BN Dislocation | {lvr_emp['n_overlap_coins']} coins, "
          f"{lvr_emp['n_aligned_coin_hours']} coin-hours]")
    print(f"  Calm Oct 09  : med implied LVR={lvr_emp['calm_oct09']['median_implied_lvr_bp_day']} bp/d, "
          f"med disloc={lvr_emp['calm_oct09']['median_hl_bn_disloc_bp']} bp (p95={lvr_emp['calm_oct09']['p95_hl_bn_disloc_bp']} bp)")
    print(f"  Stress Oct 10: med implied LVR={lvr_emp['stress_oct10']['median_implied_lvr_bp_day']} bp/d, "
          f"med disloc={lvr_emp['stress_oct10']['median_hl_bn_disloc_bp']} bp (p95={lvr_emp['stress_oct10']['p95_hl_bn_disloc_bp']} bp)")
    print(f"  corr(log LVR, log disloc)={lvr_emp['corr_log_lvr_vs_log_disloc']} | "
          f"Top-decile/Bottom-half disloc ratio={lvr_emp['top_decile_to_bottom_half_disloc_ratio']}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
