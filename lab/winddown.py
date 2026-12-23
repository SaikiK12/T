"""dYdX v4 governance wind-downs (x_winddown_v1, R876): pure functions for the gap, the capture trade and clustering.

A passed wind-down proposal moves a market's clob pair to STATUS_FINAL_SETTLEMENT when its vote ends and disables the
market's oracle in the market map; open positions are then closed at the frozen oracle price. Units and signs are
checked by hand-computed cases in tests/test_x_winddown.py; all IO lives in scripts/winddown.py.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable, Sequence

HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS


def gap_bp(mid: float, oracle: float) -> float:
    """(mid - oracle) / oracle in basis points; positive when the book sits above the settlement reference."""
    return 1e4 * (mid - oracle) / oracle


def trade_bp(direction: int, entry_mid: float, settle_oracle: float, hedge_in: float, hedge_out: float,
             funding_dydx: float, funding_hedge: float, cost_bp: float) -> dict:
    """Net bp of one capture trade per unit of dYdX notional, hedge notional equal and opposite.

    direction +1: long the dYdX perp (mid below the oracle) and short the hedge; -1: the reverse.
    funding_*: sums of per-period rates over the hold (a positive rate means longs pay shorts).
    """
    d = 1 if direction > 0 else -1
    leg = d * (settle_oracle - entry_mid) / entry_mid
    hedge = -d * (hedge_out - hedge_in) / hedge_in
    fund = -d * funding_dydx + d * funding_hedge
    gross = 1e4 * (leg + hedge + fund)
    return {"leg_bp": 1e4 * leg, "hedge_bp": 1e4 * hedge, "funding_bp": 1e4 * fund, "gross_bp": gross,
            "net_bp": gross - cost_bp}


def cluster_mean(x: Sequence[float], groups: Sequence) -> dict:
    """Mean of x with a CR1 cluster-robust SE: Var = G/(G-1) * sum_g (sum_{i in g} (x_i - mean))^2 / n^2."""
    n = len(x)
    if n == 0:
        return {"n": 0, "clusters": 0, "mean": math.nan, "se": math.nan, "t": math.nan}
    m = sum(x) / n
    by: dict = defaultdict(float)
    for v, g in zip(x, groups):
        by[g] += v - m
    G = len(by)
    if G < 2:
        return {"n": n, "clusters": G, "mean": m, "se": math.nan, "t": math.nan}
    se = math.sqrt(sum(s * s for s in by.values()) / (n * n) * G / (G - 1))
    return {"n": n, "clusters": G, "mean": m, "se": se, "t": m / se if se > 0 else math.nan}


def ar1(series: Iterable[Sequence[tuple[int, float]]], step: int = HOUR_MS) -> dict:
    """Pooled AR(1) of within-series demeaned values, using only pairs exactly one `step` apart; half-life in steps."""
    num = den = 0.0
    pairs = 0
    for s in series:
        if len(s) < 3:
            continue
        mu = sum(v for _, v in s) / len(s)
        for (t0, a), (t1, b) in zip(s[:-1], s[1:]):
            if t1 - t0 == step:
                num += (a - mu) * (b - mu)
                den += (a - mu) ** 2
                pairs += 1
    phi = num / den if den > 0 else math.nan
    half = math.log(0.5) / math.log(phi) if 0 < phi < 1 else math.nan
    return {"phi": phi, "pairs": pairs, "half_life_steps": half}


def binance_candidates(base: str) -> list[tuple[str, float]]:
    """Binance USD-M symbols that may carry a dYdX base, with the price multiplier of each (1000X is 1000 units)."""
    b = base.upper()
    return [(f"{b}USDT", 1.0), (f"1000{b}USDT", 1e3), (f"1000000{b}USDT", 1e6), (f"1M{b}USDT", 1e6)]
