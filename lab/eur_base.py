"""EUR-base returns, currency hedges and French after-tax conversions for the lab's USD strategies (EURBASE, 2026-12-23).

Information, not orders (AGENTS.md rules 5-6). Pure functions: no network, no file writes. The review is
docs/reviews/eur_base_20261223.md; scripts/eur_base.py runs them on the allocator's scenarios.

Conventions (one per symbol):
- P_t is EURUSD, USD per EUR. s = P_0 / P_1 - 1 is the return of one USD measured in EUR: s > 0 when the euro falls.
- A EUR investor who holds USD earning R_USD: R_EUR = (1 + R_USD)(1 + s) - 1.
- The currency hedge of a USD holding is a LONG EURUSD position (short USD) of notional h x the USD capital, opened
  at P_0, its USD P&L converted to EUR at P_1. Per unit of EUR capital it adds h (-s + c) exactly, where c is the hedge
  carry per unit notional converted at the end rate: c = f (1 + s) for a perp whose long receives f (f < 0 when the
  long pays funding and fees), c = F / S_0 - 1 for a forward (F, S_0 in EUR per USD). A SHORT EURUSD position adds
  +h s: it doubles the exposure instead of hedging it.
- Covered interest parity (CIP) with a cross-currency basis x (Du, Tepper and Verdelhan 2018, x = y_USD - (y_EUR -
  rho)): F / S_0 = (1 + (r_EUR + x) tau) / (1 + r_USD tau). A USD bill hedged into EUR earns (1 + r_bill tau) F / S_0 - 1,
  that is r_EUR + x plus the bill's spread to the rate that prices the forward (r_bill - r_USD), not the USD rate.

French tax for a resident individual (assumptions; not legal advice):
- PFU (flat tax) 31.4% = 12.8% income tax + 18.6% social levies since 2026-01-01
  (https://entreprendre.service-public.gouv.fr/actualites/A18796, read 2026-12-23). The same 31.4% applies to gains on
  crypto-assets held as private wealth (https://www.impots.gouv.fr/particulier/questions/comment-declarer-les-plus-ou-
  moins-values-sur-cessions-dactifs-numeriques, modified 2026-07-17); a loss there offsets gains of the same nature
  in the same year only and is not carried forward, so after_tax() refunds no loss by default.
- Livret A, LDDS and LEP interest is exempt from income tax and social levies (service-public F2365, F2368, F2367).
- Whether perp funding and P&L fall under art. 150 VH bis (crypto-assets), 150 ter (forward financial instruments)
  or BNC (habitual trading) is not settled here; every function takes the rate as a parameter.
"""
from __future__ import annotations

import math

import numpy as np

PFU = 0.314          # https://entreprendre.service-public.gouv.fr/actualites/A18796 (12.8% + 18.6%)
DAYS = 365
BP = 1e-4


# ---- currency ------------------------------------------------------------------------------------------------------

def usd_return_in_eur(p0, p1):
    """s: the EUR return of holding one USD while EURUSD (USD per EUR) moves from p0 to p1."""
    return np.asarray(p0, float) / np.asarray(p1, float) - 1.0


def eur_return(r_usd, s, h=0.0, c=0.0, usd_share=1.0):
    """EUR return per unit of EUR capital of a strategy earning r_usd (fraction of its capital, booked in USD) when a
    share `usd_share` of the capital is held in USD and the rest in EUR, with a long-EURUSD hedge of notional
    h x the USD capital carrying c per unit notional (converted at the end rate):
        R_EUR = r + (u + r) s + h u (-s + c).
    usd_share = 1 gives (1 + r)(1 + s) - 1 + h(-s + c). The P&L r is booked in USD (Kraken Multi-M books all P&L in
    USD; Hyperliquid in USDC), so it stays exposed to s even when the margin is in EUR."""
    r = np.asarray(r_usd, float)
    s = np.asarray(s, float)
    u = usd_share
    return r + (u + r) * s + h * u * (-s + c)


def forward_points(r_usd, r_eur, basis=0.0, tau=1.0):
    """F / S_0 - 1 for EUR per USD under CIP with a cross-currency basis (simple rates, tau in years): the carry c of
    a forward hedge per unit notional. Negative when USD rates exceed EUR rates: hedging USD into EUR costs about
    r_USD - r_EUR (- basis) a year."""
    return (1.0 + (r_eur + basis) * tau) / (1.0 + r_usd * tau) - 1.0


def hedged_bill(r_bill, r_usd, r_eur, basis=0.0, tau=0.25):
    """Annualised EUR return of a USD bill held for tau years and hedged back to EUR with a forward priced off r_usd
    (the OIS rate) and r_eur plus basis: ((1 + r_bill tau)(F / S_0) - 1) / tau."""
    return ((1.0 + r_bill * tau) * (1.0 + forward_points(r_usd, r_eur, basis, tau)) - 1.0) / tau


def perp_hedge_carry(funding_long_bp_day, days=DAYS, fee_bp=0.0, spread_bp=0.0, round_trips=1.0):
    """Hedge carry c (fraction of notional over `days`) of a LONG EURUSD perp: the long pays the funding (bp/day of
    notional, + when longs pay), the fees and the half-spread on entry and exit (bp per side)."""
    return -(funding_long_bp_day * days + round_trips * 2.0 * (fee_bp + spread_bp)) * BP


def min_variance_hedge(mu_r, sd_r, sd_s, rho=0.0):
    """Hedge ratio (share of the USD capital) that minimises Var(R_EUR) for usd_share 1 when (R, s) are jointly normal
    and E[s] = 0: Cov((1 + R)(1 + s), s) / Var(s) = 1 + mu_r + rho sd_r / sd_s. Hedging the initial capital (h = 1)
    leaves the P&L's FX exposure; the minimum hedges the expected end value."""
    return 1.0 + mu_r + rho * sd_r / sd_s


def eur_variance(mu_r, sd_r, sd_s, h=0.0):
    """Var(R_EUR) for usd_share 1 with R and s independent, E[s] = 0 (exact):
    Var(R) + Var(s) ((1 + mu_r - h)^2 + Var(R))."""
    return sd_r ** 2 + sd_s ** 2 * ((1.0 + mu_r - h) ** 2 + sd_r ** 2)


# ---- tax -----------------------------------------------------------------------------------------------------------

def after_tax(gain, rate=PFU, loss_refund=0.0):
    """After-tax gain: gain x (1 - rate) on gains; a loss keeps a share `loss_refund` of the rate as a credit (0 by
    default: a crypto loss only offsets same-year gains of the same nature, so a lone losing year gets nothing)."""
    g = np.asarray(gain, float)
    return np.where(g > 0, g * (1.0 - rate), g * (1.0 - rate * loss_refund))


def cash_ladder(amount, ladder):
    """Fill tax-free and taxable EUR cash products in order of their after-tax rate. ladder: [(name, gross rate,
    tax rate, cap or None)]. Returns (blended after-tax rate, [(name, amount placed, after-tax rate)])."""
    left, placed = float(amount), []
    for name, gross, tax, cap in sorted(ladder, key=lambda x: -x[1] * (1 - x[2])):
        put = left if cap is None else min(left, cap)
        if put <= 0:
            continue
        placed.append((name, put, gross * (1 - tax)))
        left -= put
    total = sum(p for _, p, _ in placed)
    rate = sum(p * r for _, p, r in placed) / total if total else 0.0
    return rate, placed


# ---- allocator hook ------------------------------------------------------------------------------------------------

def eur_matrix(R_usd, s, usd_share, h, c, tax=None, drift=0.0):
    """(S, K) annual EUR returns of the allocator's USD book matrix. usd_share, h and c are per book (sequences of
    length K). drift: an expected USD move in EUR added to s (0 = random walk; c_cip = uncovered interest parity).
    tax: None (pre-tax) or a rate applied book by book (no loss refund)."""
    R_usd = np.asarray(R_usd, float)
    s = (1.0 + np.asarray(s, float)) * (1.0 + drift) - 1.0
    cols = [eur_return(R_usd[:, k], s, h[k], c[k], usd_share[k]) for k in range(R_usd.shape[1])]
    R = np.column_stack(cols)
    return after_tax(R, tax) if tax is not None else R


def allocate_eur(R_usd, s, usd_share, carry, cash_eur, hedge_grid=(0.0, 0.25, 0.5, 0.75, 1.0), hedged=None, tax=None,
                 drift=0.0, **kelly_kw):
    """Joint choice of the hedge ratio and the weights in EUR base: for each h on the grid (applied to the books in
    `hedged`, default all), the risk-constrained Kelly weights (lab.allocator.kelly_cvar) on the EUR matrix with EUR
    cash `cash_eur` (annual, after tax when tax is set). carry: the hedge carry c per book. kelly_kw goes to
    kelly_cvar (c = the CVaR bound there). Returns the best {h, w, info, stats, R} and every grid point.
    The allocator's defaults are untouched: this takes the matrix lab.allocator.allocate() returns in best["R"]."""
    from . import allocator as al

    K = np.asarray(R_usd).shape[1]
    hedged = list(range(K)) if hedged is None else list(hedged)
    rows, best = [], None
    for h in hedge_grid:
        hv = [h if k in hedged else 0.0 for k in range(K)]
        R = eur_matrix(R_usd, s, usd_share, hv, carry, tax=tax, drift=drift)
        w, info = al.kelly_cvar(R, cash_eur, **kelly_kw)
        st = al.portfolio_stats(R, w, cash_eur)
        row = {"h": float(h), "w": w, "info": info, "stats": st, "R": R}
        rows.append(row)
        if best is None or st["growth"] > best["stats"]["growth"] + 1e-12:
            best = row
    return best, rows


def bp_day(annual):
    """Annual simple return -> bp per day (365-day year, the lab's unit)."""
    return annual / DAYS / BP


def annual(bp):
    """bp per day -> annual simple return."""
    return bp * DAYS * BP


def p_above(m, sd, bar):
    """P(mu > bar) under N(m, sd^2)."""
    return 0.5 * math.erfc((bar - m) / (sd * math.sqrt(2.0)))
