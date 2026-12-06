"""Rent theory, pure functions: price of leverage demand against slow arbitrage capital (docs/reviews/room_20261206/rent_theory.md).

Model (He-Manela-Ross-von Wachter, arXiv 2212.06888, Appendix G, eq. 70-73; Gromb-Vayanos 2010 eq. 17; Gromb-Vayanos 2018 Prop. 4/6):
  end-user demand for leverage   Qd = theta - eta * R
  arbitrage supply               X  = min(Lam * (R - k), W / m)        (Lam = 1/(A sigma^2 h), W/m = capacity)
  clearing                       R  = (theta + Lam k) / (eta + Lam)   if the capital constraint is slack
                                 R  = (theta - W / m) / eta           if it binds
Entry (the part that is OURS, not the papers'): dW/dt = (k0 + k1 W) * max(R - h, 0), where k1 W is retained earnings
(Gromb-Vayanos 2018 eq. 33) and k0 is outside capital that chases past returns (Shleifer-Vishny 1997, "performance based
arbitrage"). In the binding branch the excess rent E = R - h obeys a logistic law with a closed-form half-life.

Everything here is a pure function of floats. Rates are per year, sizes in one currency.
"""
from __future__ import annotations

import math

# ---- equilibrium ----------------------------------------------------------------------------------------------------


def rent_binding(theta: float, W: float, m: float, eta: float) -> float:
    """HMRW eq. 73, binding branch: R = (theta - W/m) / eta, floored at 0."""
    return max(0.0, (theta - W / m) / eta)


def rent_slack(theta: float, eta: float, lam: float, k: float) -> float:
    """HMRW eq. 73, slack branch: R = (theta + lam k) / (eta + lam). Tends to k (the cost floor) as lam -> inf."""
    return (theta + lam * k) / (eta + lam)


def rent_equilibrium(theta: float, W: float, m: float, eta: float, lam: float, k: float) -> tuple[float, bool]:
    """Equilibrium rent and whether the capital constraint binds.

    The slack solution applies when lam * (R_slack - k) <= W / m; otherwise the binding solution applies.
    """
    r = rent_slack(theta, eta, lam, k)
    if lam * (r - k) <= W / m:
        return r, False
    return rent_binding(theta, W, m, eta), True


# ---- entry dynamics, binding branch ----------------------------------------------------------------------------------


def logistic_constants(theta: float, W0: float, m: float, eta: float, h: float, k0: float, k1: float) -> dict:
    """Constants of the logistic law for the excess rent E = R - h in the binding branch.

    With K = m (theta - eta h) (the capital at which E = 0), s = k0 / k1, K' = K + s, W0' = W0 + s:
      dW'/dt = (k1 / (m eta)) W' (K' - W')  =>  W'(t) = K' / (1 + c e^{-rho t}),
      c = (K' - W0') / W0' = (K - W0) / (W0 + s),   rho = k1 K' / (m eta),   E0 = (K - W0) / (m eta).
    k1 -> 0 with k0 fixed gives pure exponential decay at lam = k0 / (m eta).
    """
    if k1 <= 0:
        raise ValueError("k1 must be > 0; use exponential_rate for the constant-inflow limit")
    K = m * (theta - eta * h)
    s = k0 / k1
    Kp = K + s
    W0p = W0 + s
    if W0p <= 0:
        raise ValueError("W0 + k0/k1 must be positive")
    c = (K - W0) / W0p
    rho = k1 * Kp / (m * eta)
    E0 = (K - W0) / (m * eta)
    return {"K": K, "Kp": Kp, "c": c, "rho": rho, "E0": E0}


def exponential_rate(m: float, eta: float, k0: float) -> float:
    """Decay rate when entry is constant inflow, dW/dt = k0 E: E(t) = E0 exp(-lam t), lam = k0 / (m eta)."""
    return k0 / (m * eta)


def excess_rent(t: float, E0: float, c: float, rho: float) -> float:
    """Logistic decay of the excess rent: E(t) = E0 (1 + c) e^{-rho t} / (1 + c e^{-rho t}), c > -1."""
    x = math.exp(-rho * t)
    return E0 * (1.0 + c) * x / (1.0 + c * x)


def time_to_fraction(q: float, c: float, rho: float) -> float:
    """Time at which E(t) = q E0 (0 < q < 1): t = ln((1 + c - q c) / q) / rho."""
    if not 0.0 < q < 1.0:
        raise ValueError("q must be in (0, 1)")
    return math.log((1.0 + c - q * c) / q) / rho


def half_life(c: float, rho: float) -> float:
    """Closed-form half-life of the excess rent: ln(2 + c) / rho. c -> 0 gives ln 2 / rho; large c (a young rent with
    little capital in it yet) lengthens it by ln(c) / rho."""
    return math.log(2.0 + c) / rho


def rent_path_exponential(t: float, R0: float, lam: float, R_inf: float = 0.0) -> float:
    """Reduced form used for calibration: R(t) = R_inf + (R0 - R_inf) e^{-lam t}."""
    return R_inf + (R0 - R_inf) * math.exp(-lam * t)


def date_gone(R0: float, bar: float, lam: float, R_inf: float = 0.0) -> float:
    """Years until R(t) = R_inf + (R0 - R_inf) e^{-lam t} falls to `bar`: ln((R0 - R_inf) / (bar - R_inf)) / lam.
    0 if R0 is already at or below the bar; inf if the path never reaches it (bar <= R_inf or lam <= 0)."""
    if R0 <= bar:
        return 0.0
    if bar <= R_inf or lam <= 0:
        return math.inf
    return math.log((R0 - R_inf) / (bar - R_inf)) / lam


# ---- present value ---------------------------------------------------------------------------------------------------


def pv_excess_exponential(R0: float, bar: float, lam: float, r: float = 0.0) -> float:
    """PV per unit notional of max(R(t) - bar, 0), R(t) = R0 e^{-lam t}, from now until it falls to `bar`, discounted at r.

    PV = R0 (1 - e^{-(lam + r) T}) / (lam + r) - bar (1 - e^{-r T}) / r, with T = ln(R0 / bar) / lam (r -> 0: bar T).
    """
    if R0 <= bar:
        return 0.0
    T = math.log(R0 / bar) / lam
    a = lam + r
    first = R0 * (1.0 - math.exp(-a * T)) / a
    second = bar * T if r == 0 else bar * (1.0 - math.exp(-r * T)) / r
    return first - second


def pv_logistic_undiscounted(E0: float, c: float, rho: float, T: float = math.inf) -> float:
    """Closed-form integral of the logistic excess rent from 0 to T with no discounting:
    E0 (1 + c) / (c rho) * ln((1 + c) / (1 + c e^{-rho T})). For c = 0 it is E0 (1 - e^{-rho T}) / rho."""
    if abs(c) < 1e-12:
        return E0 * (1.0 - math.exp(-rho * T)) / rho if math.isfinite(T) else E0 / rho
    tail = 0.0 if not math.isfinite(T) else math.exp(-rho * T)
    return E0 * (1.0 + c) / (c * rho) * math.log((1.0 + c) / (1.0 + c * tail))


def pv_numeric(f, T: float, r: float = 0.0, n: int = 2000) -> float:
    """Simpson integral of f(t) e^{-r t} on [0, T]; n is made even."""
    n += n % 2
    hstep = T / n
    s = f(0.0) + f(T) * math.exp(-r * T)
    for i in range(1, n):
        t = i * hstep
        s += (4 if i % 2 else 2) * f(t) * math.exp(-r * t)
    return s * hstep / 3.0


# ---- capacity of a small account ------------------------------------------------------------------------------------


def impact_cost(Q: float, adv: float, sigma: float, Y: float = 1.0, sides: float = 1.0) -> float:
    """Square-root impact (Toth et al. 2011 eq. 1; Y of order one): cost fraction = sides * Y * sigma * sqrt(Q / adv)."""
    return sides * Y * sigma * math.sqrt(Q / adv)


def capacity_stake(adv: float, rent: float, fee: float, sigma: float, Y: float = 1.0, sides: float = 1.0,
                   max_participation: float | None = None) -> float:
    """Stake at which square-root impact cost equals the net rent: Q* = adv ((rent - fee) / (sides Y sigma))^2.

    `rent` is the rent collected over the holding period and `fee` the explicit round-trip cost, both as fractions of the
    stake; sides is the number of impacted trades on the thin leg (2 for entry and exit). With max_participation the
    result is capped at that share of adv (the root law is a metaorder law; beyond adv it is not defined).
    """
    net = rent - fee
    if net <= 0 or sigma <= 0 or Y <= 0:
        return 0.0
    q = adv * (net / (sides * Y * sigma)) ** 2
    if max_participation is not None:
        q = min(q, max_participation * adv)
    return q


def optimal_stake(q_star: float) -> float:
    """Profit-maximising stake: profit(Q) = a Q - b Q^{3/2} peaks at Q = (4/9) Q*, where Q* is the zero-profit stake."""
    return 4.0 / 9.0 * q_star


def net_profit(Q: float, adv: float, rent: float, fee: float, sigma: float, Y: float = 1.0, sides: float = 1.0) -> float:
    """Profit of one trade of size Q: Q (rent - fee) - Q * sides Y sigma sqrt(Q / adv)."""
    return Q * (rent - fee) - Q * impact_cost(Q, adv, sigma, Y, sides)
