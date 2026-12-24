"""DYN2 (DYN2BUILD, 2026-12-24): execution engine for weekly weight paths over R933's experts. New lane module; it
edits no shared module and calls R933's frozen code (lab/revdyn.py, lab/revtop_clone.py, lab/rev3data.py) read-only.

All functions are pure and work on arrays the caller reads with bounds before 2026-10-01.

Objects
- Experts: R933's 12 (lab/revdyn.EXPERTS): 11 non-cash rules on an equal-weight BTC + ETH book at 1x notional per leg
  and CASH. P[h, a, e] is expert e's position on asset a held over hour h (bar open h, close h -> close h + 1 hour),
  after R933's 1-hour fill delay: P[k] = signal[k - 2] (lab/revtop_clone.clone_leg). Values in {-1, 0, 1}.
- A weekly weight path W (weeks x 12, rows sum to 1, decided from weeks < t only); a NaN row holds CASH (R933).
- Hours map to weeks with `hour_week`; W[t] applies to every hour of week t (R933's convention: a decision at the week
  boundary trades in the week's first bar), unless `lag_h` > 0 holds the previous row for the first lag_h hours.

Accounting (fractions of book capital, summed, not compounded, as R933)
- RAW: R933's lab/revdyn.meta_returns, reproduced by calling it: W[t] . G[t] (each expert's own weekly net at c x
  4.5 bp per side) minus c x 4.5 bp x sum over non-cash experts |W[t] - W[t-1]| (no netting).
- NET: net position per asset X[h, a] = sum_e w_e(h) P[h, a, e]; per hour, with A = 2 assets:
  gross = (1/A) sum_a X ret; cost = (1/A) sum_a |X[h] - X[h-1]| x c x 4.5 bp (X before the first hour = 0);
  funding = -(1/A) sum_a X rate (a long pays, as clone_leg); cash = (1 - (1/A) sum_a |X|) x 1.13 bp a day / 24
  (idle capital: the part of the 1x-per-leg book not used by the net position).
- EXEC: NET plus two layers, no parameter tuned on data:
  1. volatility target 20%/yr ex ante: s_d = 0.20 / sqrt(365 w_d' S_d w_d), where w_d are the weights of UTC day d
     (weeks start at 00:00 UTC, so a day has one weight row) and S_d is the RiskMetrics EWMA (lambda 0.94) of the
     outer products of the 11 experts' daily gross returns over days < d (bias-corrected by 1 - 0.94^n, n = days
     seen). This is the EWMA of the daily returns the current book would have had. Target position per asset
     x* = clip(s_d X, -1, 1) (exposure capped at 1x per leg). Before the first complete day: s = 1.
  2. no-trade band, Janecek and Shreve (2004, Finance and Stochastics 8: 181-206), the small-cost expansion of the
     no-transaction region around the Merton fraction theta*: half-width
     h(theta*) = (3 lambda theta*^2 (1 - theta*)^2 / (2 gamma))^(1/3), lambda = cost per side (fraction of notional),
     gamma = relative risk aversion. Inputs written down: lambda = c x 4.5 bp (taker) or the maker label's effective
     cost; gamma = 2.5 = Sharpe prior 0.5 / vol target 0.20 (the Merton investor whose optimal 1x-per-leg book on a
     Sharpe-0.5 strategy runs at the 20% target); theta* = x*[h, a]. Rule: hold y[h-1] when |y[h-1] - x*| <= h,
     otherwise trade to the nearest edge x* +- h; costs on |y[h] - y[h-1]|.
- Maker label: 1.5 bp per side (Hyperliquid maker) on the share of turnover that fills passively, and 4.5 bp (taker)
  plus a 1-bar miss drift allowance on the rest. Missed share 0.32 = 1 - the 68% fill rate within 1 hour measured by
  docs/reviews/passive_hl_fwd_20261223.md (power section, 2 bp touch, Kraken candle proxy); drift allowance 2 bp per
  missed side (an assumption, stated): effective per side 0.68 x 1.5 + 0.32 x (4.5 + 2) = 3.10 bp.
"""
import math

import numpy as np
import pandas as pd

from lab import rev3data as r3
from lab import revdyn as rd
from lab import revtop_clone as rc

EXPERTS = rd.EXPERTS
CASH = rd.CASH
NONCASH = tuple(e for e in EXPERTS if e != "CASH")
SYMS = ("BTCUSDT", "ETHUSDT")
H = 3600
DAY = 86400
WEEK = 7 * DAY
LAG = 2                            # clone_leg: decided at bar close, filled 1 bar later -> held from bar + 2
WARM_H = 746                       # MR_1d's trailing sd of r24 needs 744 closes (24 + 720), plus LAG
COST_BP = rd.COST_BP               # 4.5 bp per side (Hyperliquid tier-0 taker)
CASH_BP_DAY = rd.CASH_BP_DAY       # 1.13 bp a day
VOL_TARGET = 0.20
EWMA_LAMBDA = 0.94                 # RiskMetrics (J.P. Morgan 1996), daily
DAYS_PER_YEAR = 365
SHARPE_PRIOR = 0.5
GAMMA = SHARPE_PRIOR / VOL_TARGET  # 2.5
MAKER_BP = 1.5
MAKER_FILL = 0.68                  # docs/reviews/passive_hl_fwd_20261223.md: fill rate within 1 h
MISS_DRIFT_BP = 2.0                # stated allowance per missed side
MAKER_EFF_BP = MAKER_FILL * MAKER_BP + (1 - MAKER_FILL) * (COST_BP + MISS_DRIFT_BP)


# ---------------------------------------------------------------- grids
def backward_grid(start_s, end_s=r3.PRE[0], anchor_s=r3.PRE[0], warm_h=WARM_H):
    """7-day weeks [from, to) aligned on R933's grid (2023-08-01, a Tuesday, minus whole weeks), from the first
    aligned week starting at or after start_s + warm_h hours, to end_s (exclusive; on the grid)."""
    assert (anchor_s - end_s) % WEEK == 0
    first = start_s + warm_h * H
    k = (anchor_s - first) // WEEK                       # floor: the aligned start at or after `first`
    a = anchor_s - k * WEEK
    rows = []
    while a + WEEK <= end_s:
        rows.append(("backward", a, a + WEEK))
        a += WEEK
    g = pd.DataFrame(rows, columns=["segment", "from", "to"])
    g.insert(0, "week", np.arange(len(g)))
    g["days"] = (g["to"] - g["from"]) // DAY
    assert len(g) and g["from"].iloc[0] >= first and (g["from"].values[1:] == g["to"].values[:-1]).all()
    return g


def hour_week(opens, grid_from, grid_to):
    """Grid week of each hour (bar open), -1 outside the grid."""
    opens = np.asarray(opens)
    k = np.searchsorted(np.asarray(grid_from), opens, side="right") - 1
    ok = (k >= 0) & (opens < np.asarray(grid_to)[np.clip(k, 0, None)])
    return np.where(ok, k, -1)


# ---------------------------------------------------------------- expert positions (R933's rules, read-only)
def positions_from_state(state, syms=SYMS):
    """Hourly positions P (hours x assets x 11 non-cash experts), close-to-close returns and funding rates (hours x
    assets) and the bar opens, from an hourly state with R933's columns (symbol, bar_open, bar_close, close, high, low,
    spot_close, funding_rate_per_hour, funding_settle_s). Signals exactly as scripts/rev3_fwd.expert_weeks."""
    opens = None
    Ps, R, F = [], [], []
    for bs in syms:
        s = state[state.symbol == bs].sort_values("bar_open")
        if opens is None:
            opens = s.bar_open.values
        assert len(s) == len(opens) and (s.bar_open.values == opens).all()
        close, high, low = s.close.values, s.high.values, s.low.values
        sig = rc.price_signals(close, high, low)
        rate, settle = s.funding_rate_per_hour.values, s.funding_settle_s.values
        sig["CARRY"] = rc.carry_signal_fast(rate, settle, s.bar_close.values)
        sig["BASIS"] = rc.basis_signal(close, s.spot_close.values)
        sig["BETA_LONG"] = np.ones(len(s))
        sig["BETA_SHORT"] = -np.ones(len(s))
        pos = np.zeros((len(s), len(NONCASH)))
        if len(s) > LAG:
            for j, e in enumerate(NONCASH):
                pos[LAG:, j] = np.asarray(sig[e], dtype=float)[:-LAG]
        Ps.append(pos)
        R.append(close / np.concatenate([[np.nan], close[:-1]]) - 1.0)
        F.append(np.asarray(rate, dtype=float))
    return np.stack(Ps, axis=1), np.column_stack(R), np.column_stack(F), np.asarray(opens)


def load_hourly(path, start_s, end_s):
    """Rows of a positions file (positions/*_hourly.parquet) with bar_open in [start_s, end_s), filtered at read time;
    end_s may not pass the 2026-10-01 cut."""
    import pyarrow.parquet as pq
    assert end_s <= r3.CUT_S, "end after the 2026-10-01 cut"
    df = pq.read_table(path, filters=[("bar_open", ">=", int(start_s)), ("bar_open", "<", int(end_s))]).to_pandas()
    assert df.empty or (df.bar_open.min() >= start_s and df.bar_open.max() < end_s)
    return df


def panel_arrays(df, syms=SYMS):
    """(P hours x assets x 11, ret, fund, opens, week) from a positions table (one row per symbol and hour)."""
    parts = [df[df.symbol == s].sort_values("bar_open") for s in syms]
    opens = parts[0].bar_open.values
    assert all(len(p) == len(opens) and (p.bar_open.values == opens).all() for p in parts)
    P = np.stack([np.column_stack([p["pos_" + e].values.astype(float) for e in NONCASH]) for p in parts], axis=1)
    ret = np.column_stack([p.ret.values for p in parts])
    fund = np.column_stack([p.funding_rate_per_hour.values for p in parts])
    return P, ret, fund, opens, parts[0].week.values.astype(int)


# ---------------------------------------------------------------- weights
def clean_weights(W):
    """Weekly weights with NaN rows (burn-in) replaced by all CASH."""
    W = np.asarray(W, dtype=float)
    cash = np.zeros(W.shape[1])
    cash[CASH] = 1.0
    return np.where(np.isnan(W).any(axis=1)[:, None], cash, W)


def expand_weights(W, wk, hour_in_week=None, lag_h=0):
    """Hourly weights (hours x 12): W[t] on the hours of week t; hours off the grid hold CASH. With lag_h > 0 the
    first lag_h hours of each week keep the previous row (the first week's previous row is CASH)."""
    Wc = clean_weights(W)
    cash = np.zeros(Wc.shape[1])
    cash[CASH] = 1.0
    wk = np.asarray(wk)
    Wh = np.tile(cash, (len(wk), 1))
    ok = wk >= 0
    Wh[ok] = Wc[wk[ok]]
    if lag_h > 0:
        prev = np.vstack([cash, Wc[:-1]])
        m = ok & (np.asarray(hour_in_week) < lag_h)
        Wh[m] = prev[wk[m]]
    return Wh


def net_positions(Wh, P):
    """X[h, a] = sum over non-cash experts of w_e(h) P[h, a, e]."""
    return np.einsum("he,hae->ha", np.asarray(Wh, dtype=float)[:, :len(NONCASH)], np.asarray(P, dtype=float))


# ---------------------------------------------------------------- accounting
def book_hourly(X, ret, fund, cost_bp, cash_bp_day=CASH_BP_DAY):
    """Hourly components of a book holding X[h, a] (fraction of each leg's capital): gross, cost, funding, cash,
    net, turnover (per unit of book), idle share. Missing returns and rates count 0 (as clone_leg)."""
    X = np.asarray(X, dtype=float)
    A = X.shape[1]
    r = np.nan_to_num(np.asarray(ret, dtype=float))
    f = np.nan_to_num(np.asarray(fund, dtype=float))
    gross = (X * r).sum(axis=1) / A
    turnover = np.abs(np.diff(np.vstack([np.zeros((1, A)), X]), axis=0)).sum(axis=1) / A
    cost = turnover * cost_bp * 1e-4
    funding = -(X * f).sum(axis=1) / A
    idle = 1.0 - np.abs(X).sum(axis=1) / A
    cash = idle * cash_bp_day * 1e-4 / 24.0
    return {"gross": gross, "cost": cost, "funding": funding, "cash": cash, "net": gross - cost + funding + cash,
            "turnover": turnover, "idle": idle}


def weekly(x, wk, n_weeks):
    """Sums of an hourly series over grid weeks (hours with week -1 are dropped)."""
    wk = np.asarray(wk)
    ok = wk >= 0
    out = np.zeros(n_weeks)
    np.add.at(out, wk[ok], np.asarray(x, dtype=float)[ok])
    return out


def net_book(W, P, ret, fund, wk, cost_mult=1.0, cost_bp=COST_BP, hour_in_week=None, lag_h=0):
    """NET: the netted hourly book of a weekly weight path; returns (hourly components, X)."""
    X = net_positions(expand_weights(W, wk, hour_in_week, lag_h), P)
    return book_hourly(X, ret, fund, cost_mult * cost_bp), X


def raw_book(W, G_net, G_cost, cost_mult):
    """RAW: R933's lab/revdyn.meta_returns (called, not copied) plus its cost split: the experts' own weekly costs
    weighted by W[t] and the switching costs (no netting). G_net and G_cost at the same cost level."""
    r, sw = rd.meta_returns(W, G_net, cost_mult)
    own = (clean_weights(W) * np.nan_to_num(np.asarray(G_cost, dtype=float))).sum(axis=1)
    return r, own, sw


# ---------------------------------------------------------------- EXEC layers
def day_of_hour(opens):
    return (np.asarray(opens) // DAY).astype(np.int64)


def expert_daily_gross(P, ret, day):
    """(days, D): each non-cash expert's daily gross return on the equal-weight book, days in calendar order."""
    r = np.nan_to_num(np.asarray(ret, dtype=float))
    g = (np.asarray(P, dtype=float) * r[:, :, None]).sum(axis=1) / r.shape[1]
    days, inv = np.unique(np.asarray(day), return_inverse=True)
    D = np.zeros((len(days), g.shape[1]))
    np.add.at(D, inv, g)
    return days, D


def ewma_moments(D, lam=EWMA_LAMBDA):
    """S[d] = bias-corrected EWMA of g g' over days < d (RiskMetrics recursion, zero mean); S[0] is NaN."""
    n, k = D.shape
    S = np.full((n, k, k), np.nan)
    acc = np.zeros((k, k))
    wsum = 0.0
    for d in range(n):
        if wsum > 0:
            S[d] = acc / wsum
        acc = lam * acc + (1 - lam) * np.outer(D[d], D[d])
        wsum = lam * wsum + (1 - lam)
    return S


def vol_scale(Wh, S_by_hour, target=VOL_TARGET, days_per_year=DAYS_PER_YEAR):
    """s[h] = target / sqrt(days_per_year w' S w) with w the non-cash weights in force; 1 where S is undefined or
    the ex ante variance is 0."""
    w = np.asarray(Wh, dtype=float)[:, :len(NONCASH)]
    v = np.einsum("he,hef,hf->h", w, S_by_hour, w)
    with np.errstate(invalid="ignore", divide="ignore"):
        s = target / np.sqrt(days_per_year * v)
    return np.where(np.isfinite(s) & (v > 0), s, 1.0)


def js_half_width(theta, cost_side, gamma=GAMMA):
    """Janecek-Shreve (2004) leading-order half-width of the no-trade region around the Merton fraction theta:
    (3 lambda theta^2 (1 - theta)^2 / (2 gamma))^(1/3), lambda the proportional cost per side."""
    th = np.asarray(theta, dtype=float)
    return np.cbrt(3.0 * cost_side * th ** 2 * (1.0 - th) ** 2 / (2.0 * gamma))


def band_path(xstar, half):
    """Held positions under a no-trade band: y = y_prev inside [x* - h, x* + h], else the nearest edge; y starts 0."""
    xs = np.asarray(xstar, dtype=float)
    hw = np.broadcast_to(np.asarray(half, dtype=float), xs.shape)
    y = np.zeros_like(xs)
    prev = np.zeros(xs.shape[1])
    for i in range(xs.shape[0]):
        lo, hi = xs[i] - hw[i], xs[i] + hw[i]
        prev = np.minimum(np.maximum(prev, lo), hi)
        y[i] = prev
    return y


def exec_book(W, P, ret, fund, wk, opens, cost_mult=1.0, cost_bp=COST_BP, vol=True, band=True,
              hour_in_week=None, lag_h=0, gamma=GAMMA, target=VOL_TARGET, lam=EWMA_LAMBDA):
    """EXEC: NET target X, scaled to the ex ante vol target and capped at 1x per leg, then the Janecek-Shreve band
    with lambda = the accounting cost per side. Returns (hourly components, held y, target x*, scale s)."""
    Wh = expand_weights(W, wk, hour_in_week, lag_h)
    X = net_positions(Wh, P)
    side = cost_mult * cost_bp
    if vol:
        day = day_of_hour(opens)
        days, D = expert_daily_gross(P, ret, day)
        S = ewma_moments(D, lam)
        s = vol_scale(Wh, S[np.searchsorted(days, day)], target)
    else:
        s = np.ones(len(X))
    xstar = np.clip(s[:, None] * X, -1.0, 1.0)
    y = band_path(xstar, js_half_width(xstar, side * 1e-4, gamma)) if band else xstar
    return book_hourly(y, ret, fund, side), y, xstar, s


def maker_cost_bp(cost_mult=1.0):
    """Maker label: effective cost per side (see the module docstring), x the cost multiplier."""
    return cost_mult * MAKER_EFF_BP
