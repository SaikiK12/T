"""Known-answer checks for the formulas the traders' canon atlas relies on (ATLAS-T unit, 2026-12-23). Descriptive
only: no trading rule is scored on market data, no round or forecast is registered, no market file is read.

Each check recomputes a formula by a route the source does not use (simulation, root finding or a hand-computed case):

1. stop_premium  Kaminski-Lo (2014) stopping premium. For any stop rule whose state s_t (1 = out, in cash) is set by
                 returns up to t-1, Delta_mu = E[r_st] - E[r_t] = p_o (r_f - E[r_t | s_t = 1]) exactly (law of total
                 expectation; in-sample the identity holds to rounding). Random walk: E[r_t | s_t = 1] = mu, so
                 Delta_mu = -p_o (mu - r_f), their Proposition 1 as cited (the open copy answered HTTP 429 and was not
                 read). AR(1) r_t = mu + rho (r_{t-1} - mu) + e_t: E[r_t | s=1] = mu + rho (E[r_{t-1} | s=1] - mu), so
                 the premium turns positive when rho > 0 because stops follow low returns. Simulated both ways.
2. lookback      Fung-Hsieh (2001): the primitive trend-following strategy pays S_max - S_min, a lookback straddle.
                 Goldman-Sosin-Gatto (1979) floating-strike lookback call and put in Black-Scholes, as given in Hull
                 (Options, Futures and Other Derivatives, lookback example: S0 50, sigma 40%, r 10%, T 0.25 gives call
                 8.04 and put 7.79). Checked against those printed values, against Monte Carlo with the
                 Broadie-Glasserman-Kou continuity correction, and E[max - min] = 2 sigma sqrt(2T/pi) for driftless
                 Brownian motion.
3. cppi          Black-Jones (1987) / Perold-Sharpe (1988) CPPI: exposure m (V - F). With continuous rebalancing in GBM
                 the cushion is C_T = C_0 (S_T/S_0)^m exp{(1 - m)(r + m sigma^2/2) T} (derived here: C is a GBM with
                 drift r + m(mu - r) and volatility m sigma). Checked path by path against fine-step discrete
                 rebalancing; gap rule: one rebalancing period breaches the floor iff the asset falls more than 1/m.
4. kelly         Kelly under skew: two outcomes f* = p/L - q/a (b-to-1 bet: p - q/b); continuous f* = (mu - r)/sigma^2
                 (Thorp 2006 sec. 7); exact growth-optimal fraction vs the mean-variance (mu1/mu2) and cubic
                 (third-moment) approximations for carry-like (negative skew) and trend-like (positive skew) bets;
                 Vince's optimal f = Kelly on trades scaled by the largest loss; MacLean-Thorp-Ziemba / Thorp sec. 3.2:
                 in GBM a fraction c of Kelly ever falls to x of initial wealth with probability x^(2/c - 1).
5. power         lab.power.mde for each card's planned seen-data sample (inputs and their sources listed in POWER_INPUTS).

Outputs docs/reviews/method_atlas_traders_20261223/checks.json.

usage: python scripts/atlas_traders_checks.py [--out DIR] [--quick]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import power as lab_power  # noqa: E402

BGK = 0.5826                            # Broadie-Glasserman-Kou continuity constant, -zeta(1/2)/sqrt(2 pi)


def ncdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


# 1. Kaminski-Lo stopping premium ------------------------------------------------------------------------------------
def stop_states(r, gamma, delta, window):
    """Simple stop-loss rule: s_t = 1 (out, in cash) for period t, decided with returns up to t-1. While in, go out
    when the cumulative return of the last `window` periods is below -gamma; while out, re-enter when the last
    period's return is at least delta. Returns an int array aligned with r."""
    r = np.asarray(r, float)
    s = np.zeros(len(r), dtype=int)
    csum = np.concatenate([[0.0], np.cumsum(r)])
    for t in range(1, len(r)):
        prev = s[t - 1]
        if prev == 0:
            lo = max(0, t - window)
            s[t] = 1 if (t - lo == window and csum[t] - csum[lo] < -gamma) else 0
        else:
            s[t] = 0 if r[t - 1] >= delta else 1
    return s


def stopping_premium(r, s, rf):
    """Delta_mu = mean of the stopped book minus mean of the book, and the identity p_o (rf - E[r | s = 1])."""
    r = np.asarray(r, float)
    s = np.asarray(s, int)
    stopped = (1 - s) * r + s * rf
    p_o = s.mean()
    cond = r[s == 1].mean() if s.any() else 0.0
    return {"delta_mu": float(stopped.mean() - r.mean()), "identity": float(p_o * (rf - cond)), "p_o": float(p_o),
            "cond_mean_when_out": float(cond)}


def ar1_returns(n, mu, sigma, rho, seed):
    rng = np.random.default_rng(seed)
    e = rng.normal(0.0, sigma * math.sqrt(1 - rho * rho), n)
    r = np.empty(n)
    r[0] = mu + rng.normal(0.0, sigma)
    for t in range(1, n):
        r[t] = mu + rho * (r[t - 1] - mu) + e[t]
    return r


def stop_check(n=400_000, mu=5e-4, sigma=0.01, rf=0.0, gamma=0.02, delta=0.0, window=5, seed=7):
    out = {}
    for rho in (0.0, 0.2, -0.2):
        r = ar1_returns(n, mu, sigma, rho, seed)
        s = stop_states(r, gamma, delta, window)
        sp = stopping_premium(r, s, rf)
        # one-step AR(1) conditional mean: E[r_t | s_t = 1] = mu + rho (E[r_{t-1} | s_t = 1] - mu)
        idx = np.where(s[1:] == 1)[0] + 1
        sp["ar1_cond_pred"] = float(mu + rho * (r[idx - 1].mean() - mu)) if len(idx) else 0.0
        sp["rw_prop1"] = float(-sp["p_o"] * (mu - rf))
        out[f"rho_{rho:+.1f}"] = sp
    return out


# 2. Fung-Hsieh lookback straddle -------------------------------------------------------------------------------------
def lookback_call(s0, smin, r, q, sigma, t):
    """Goldman-Sosin-Gatto floating-strike lookback call (pays S_T - S_min), Hull's notation; requires r != q."""
    sq = sigma * math.sqrt(t)
    k = sigma * sigma / (2.0 * (r - q))
    a1 = (math.log(s0 / smin) + (r - q + sigma * sigma / 2.0) * t) / sq
    a2 = a1 - sq
    a3 = (math.log(s0 / smin) + (-r + q + sigma * sigma / 2.0) * t) / sq
    y1 = -2.0 * (r - q - sigma * sigma / 2.0) * math.log(s0 / smin) / (sigma * sigma)
    return (s0 * math.exp(-q * t) * ncdf(a1) - s0 * math.exp(-q * t) * k * ncdf(-a1)
            - smin * math.exp(-r * t) * (ncdf(a2) - k * math.exp(y1) * ncdf(-a3)))


def lookback_put(s0, smax, r, q, sigma, t):
    """Goldman-Sosin-Gatto floating-strike lookback put (pays S_max - S_T), Hull's notation; requires r != q."""
    sq = sigma * math.sqrt(t)
    k = sigma * sigma / (2.0 * (r - q))
    b1 = (math.log(smax / s0) + (-r + q + sigma * sigma / 2.0) * t) / sq
    b2 = b1 - sq
    b3 = (math.log(smax / s0) + (r - q - sigma * sigma / 2.0) * t) / sq
    y2 = 2.0 * (r - q - sigma * sigma / 2.0) * math.log(smax / s0) / (sigma * sigma)
    return (smax * math.exp(-r * t) * (ncdf(b1) - k * math.exp(y2) * ncdf(-b3))
            + s0 * math.exp(-q * t) * k * ncdf(-b2) - s0 * math.exp(-q * t) * ncdf(b2))


def lookback_straddle(s0, r, q, sigma, t):
    """Fung-Hsieh PTFS cost at inception: lookback call + lookback put with S_min = S_max = S0."""
    return lookback_call(s0, s0, r, q, sigma, t) + lookback_put(s0, s0, r, q, sigma, t)


def lookback_mc(s0, r, sigma, t, steps=2000, paths=20000, seed=11):
    """Risk-neutral Monte Carlo of e^{-rT} E[S_max - S_min], discrete extremes shifted by the BGK correction."""
    rng = np.random.default_rng(seed)
    dt = t / steps
    drift = (r - sigma * sigma / 2.0) * dt
    vol = sigma * math.sqrt(dt)
    shift = math.exp(BGK * vol)
    acc = []
    for _ in range(max(1, paths // 5000)):
        z = rng.standard_normal((min(5000, paths), steps))
        logs = np.cumsum(drift + vol * z, axis=1)
        smax = s0 * np.maximum(np.exp(logs.max(axis=1)) * shift, shift)
        smin = s0 * np.minimum(np.exp(logs.min(axis=1)) / shift, 1.0 / shift)
        acc.append(smax - smin)
    pay = np.concatenate(acc)
    return float(math.exp(-r * t) * pay.mean()), float(math.exp(-r * t) * pay.std() / math.sqrt(len(pay)))


def bm_range_mc(sigma=1.0, t=1.0, steps=2000, paths=20000, seed=12):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((paths, steps)) * sigma * math.sqrt(t / steps)
    w = np.cumsum(z, axis=1)
    rng_ = np.maximum(w.max(axis=1), 0) - np.minimum(w.min(axis=1), 0) + 2 * BGK * sigma * math.sqrt(t / steps)
    return float(rng_.mean()), float(rng_.std() / math.sqrt(paths))


def lookback_check(quick=False):
    hull_c = lookback_call(50.0, 50.0, 0.10, 0.0, 0.40, 0.25)
    hull_p = lookback_put(50.0, 50.0, 0.10, 0.0, 0.40, 0.25)
    mc, mc_se = lookback_mc(50.0, 0.10, 0.40, 0.25, steps=500 if quick else 2000, paths=10000 if quick else 20000)
    rmc, rse = bm_range_mc(steps=500 if quick else 2000, paths=10000 if quick else 20000)
    # crypto illustration: a one-month lookback straddle at 50% and 80% annual volatility, r 4%
    btc = {f"sigma_{int(s * 100)}": lookback_straddle(1.0, 0.04, 0.0, s, 1.0 / 12.0) for s in (0.5, 0.8)}
    return {"hull_call": hull_c, "hull_put": hull_p, "hull_printed": [8.04, 7.79], "straddle": hull_c + hull_p,
            "mc_straddle": mc, "mc_se": mc_se, "bm_range_mc": rmc, "bm_range_se": rse,
            "bm_range_theory": 2.0 * math.sqrt(2.0 / math.pi), "one_month_straddle_frac_of_spot": btc}


# 3. CPPI --------------------------------------------------------------------------------------------------------------
def cppi_closed_form(st_over_s0, v0, f0, m, r, sigma, t):
    """Continuous-rebalancing CPPI value: F0 e^{rT} + C0 (S_T/S0)^m exp{(1 - m)(r + m sigma^2 / 2) T}."""
    c0 = v0 - f0
    return f0 * math.exp(r * t) + c0 * st_over_s0 ** m * math.exp((1.0 - m) * (r + m * sigma * sigma / 2.0) * t)


def cppi_discrete(prices, v0, f0, m, r, dt, cap=None):
    """Rebalance every step to exposure m * max(V - F, 0) (optionally capped at cap * V); the rest earns r.
    Returns the value path and the number of periods that ended below the floor."""
    prices = np.asarray(prices, float)
    v, f = v0, f0
    path = [v]
    breaches = 0
    g = math.exp(r * dt)
    for i in range(1, len(prices)):
        e = m * max(v - f, 0.0)
        if cap is not None:
            e = min(e, cap * v)
        v = e * prices[i] / prices[i - 1] + (v - e) * g
        f = f * g
        breaches += int(v < f)
        path.append(v)
    return np.array(path), breaches


def cppi_gap_cushion(cushion, m, drop):
    """Cushion after one rebalancing period with a fall `drop` (fraction) and a negligible cash return."""
    return cushion * (1.0 - m * drop)


def cppi_check(quick=False, seed=13):
    rng = np.random.default_rng(seed)
    steps = 5000 if quick else 20000
    t, mu, sigma, r, m, v0, f0 = 1.0, 0.08, 0.5, 0.04, 4.0, 100.0, 90.0
    dt = t / steps
    errs = []
    for _ in range(5):
        z = rng.standard_normal(steps)
        logs = np.concatenate([[0.0], np.cumsum((mu - sigma * sigma / 2) * dt + sigma * math.sqrt(dt) * z)])
        prices = np.exp(logs)
        path, br = cppi_discrete(prices, v0, f0, m, r, dt)
        cf = cppi_closed_form(prices[-1], v0, f0, m, r, sigma, t)
        errs.append(abs(path[-1] - cf) / cf)
    return {"max_rel_err_discrete_vs_closed": float(max(errs)), "steps": steps,
            "gap_cushion_m4_drop30": cppi_gap_cushion(1.0, 4.0, 0.30),
            "gap_threshold_m": {str(k): 1.0 / k for k in (2, 3, 4, 5)},
            "expected_cushion_growth": float(math.exp((r + m * (mu - r)) * t))}


# 4. Kelly under skew --------------------------------------------------------------------------------------------------
def kelly_two_point(p, a, loss):
    """Growth-optimal fraction for a bet that gains a (fraction) with probability p and loses `loss` otherwise."""
    return p / loss - (1.0 - p) / a


def kelly_exact(x, w):
    """argmax_f sum w log(1 + f x) by bisection on the derivative, f in [0, f_max) with 1 + f min(x) > 0."""
    x = np.asarray(x, float)
    w = np.asarray(w, float) / np.sum(w)
    if np.dot(w, x) <= 0:
        return 0.0
    hi = (-1.0 / x.min()) * (1 - 1e-12) if x.min() < 0 else 1e6
    lo = 0.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if np.dot(w, x / (1 + mid * x)) > 0:
            lo = mid
        else:
            hi = mid
    return lo


def raw_moments(x, w):
    x = np.asarray(x, float)
    w = np.asarray(w, float) / np.sum(w)
    return [float(np.dot(w, x ** k)) for k in (1, 2, 3)]


def kelly_mv(x, w):
    m1, m2, _ = raw_moments(x, w)
    return m1 / m2


def kelly_cubic(x, w):
    """Root near mu1/mu2 of mu1 - f mu2 + f^2 mu3 = 0 (third-order expansion of E log(1 + f X))."""
    m1, m2, m3 = raw_moments(x, w)
    if abs(m3) < 1e-18:
        return m1 / m2
    disc = m2 * m2 - 4 * m1 * m3
    if disc < 0:
        return float("nan")
    return (m2 - math.sqrt(disc)) / (2 * m3)


def vince_optimal_f(trades):
    """Vince's optimal f: maximise TWR = prod(1 + f * trade / |largest loss|) over f in (0, 1)."""
    trades = np.asarray(trades, float)
    worst = -trades.min()
    return kelly_exact(trades / worst, np.ones(len(trades)))


def prob_fall_to(x, c):
    """GBM, a fraction c of the Kelly fraction: probability that wealth ever falls to x (< 1) of its start."""
    return x ** (2.0 / c - 1.0)


def prob_fall_mc(x, c, theta=1.0, t=40.0, steps=4000, paths=4000, seed=17):
    """Monte Carlo of the same probability for log-wealth drift theta^2 c (1 - c/2), volatility c theta (excess of
    cash), with the BGK shift for discrete monitoring."""
    rng = np.random.default_rng(seed)
    nu, s = theta * theta * c * (1 - c / 2), c * theta
    dt = t / steps
    barrier = math.log(x) + BGK * s * math.sqrt(dt)       # discrete monitoring misses crossings: move barrier in
    hits = 0
    for _ in range(max(1, paths // 1000)):
        z = rng.standard_normal((1000, steps))
        w = np.cumsum(nu * dt + s * math.sqrt(dt) * z, axis=1)
        hits += int((w.min(axis=1) <= barrier).sum())
    return hits / (1000 * max(1, paths // 1000))


def kelly_check(quick=False):
    carry_like = ([0.01, -0.30], [0.98, 0.02])          # frequent small gains, rare large loss (negative skew)
    trend_like = ([-0.01, 0.30], [0.95, 0.05])          # frequent small losses, rare large gain (positive skew)
    out = {"binary_p05_b2": kelly_two_point(0.5, 2.0, 1.0)}
    for name, (x, w) in (("carry_like", carry_like), ("trend_like", trend_like)):
        out[name] = {"exact": kelly_exact(x, w), "two_point": kelly_two_point(w[1] if name == "trend_like" else w[0],
                                                                              max(x), -min(x)),
                     "mean_variance": kelly_mv(x, w), "cubic": kelly_cubic(x, w)}
    # continuous Kelly: maximise r + f (mu - r) - f^2 sigma^2 / 2 numerically
    mu, r, sig = 0.10, 0.04, 0.30
    grid = np.linspace(0, 3, 300001)
    g = r + grid * (mu - r) - grid ** 2 * sig ** 2 / 2
    out["continuous"] = {"numeric": float(grid[g.argmax()]), "theory": (mu - r) / sig ** 2}
    out["vince_two_trades"] = vince_optimal_f([2.0, -1.0])
    out["vince_nine_trades"] = vince_optimal_f([9, 18, 7, 1, 10, -5, -3, -17, -7])
    out["prob_fall_half"] = {f"c_{c}": {"theory": prob_fall_to(0.5, c),
                                        "mc": prob_fall_mc(0.5, c, paths=2000 if quick else 4000,
                                                           steps=2000 if quick else 4000)}
                             for c in (1.0, 0.5)}
    return out


# 5. Power of each card's planned test (lab.power.mde, one-sided 5%, 80%) ----------------------------------------------
POWER_INPUTS = {
    # card: (sigma per cluster, clusters, unit, source of sigma, sample)
    "M930 CPPI on the carry book (mean difference vs constant leverage)": (
        7.35 * 0.5, 270, "bp/day",
        "R510 look 1 net 3.97 bp/day, t 2.96, 30 days (UNIT_RULES sec. 5) -> sd_eff 7.35; difference series assumed"
        " half of it", "Kraken pairs 2026-01..09"),
    "M931 Turtle pyramiding vs fixed size on the trend book": (
        104.2, 1977, "bp/day", "R800 W1 alpha 7.38 bp/day, t 3.58, 2,556 days (experiments/e_tsmom_long/FINDINGS.md:31)"
        " -> sd 104.2", "2021-05..2026-09 (W2, 1,977 days)"),
    "M932 Kaminski-Lo stop on carry pairs (stopped minus unstopped)": (
        7.35, 600, "bp/day", "as M930 (R510 sd_eff 7.35)", "pair days 2024-06..2026-09, clustered by day"),
    "M935 Fung-Hsieh price of trend (realised range minus lookback-straddle price)": (
        10.0, 67, "% of spot per month", "assumed 10% per month (not measured)", "DVOL months 2021-03..2026-09"),
    "M936 crypto value (52-week reversal) on Binance perps": (
        6.0, 220, "% per week", "assumed 6% per week long-short sd (not measured)", "weeks 2022-01..2026-09"),
    "M937 Wikipedia attention shock": (
        10.0, 450, "% per week (BTC/ETH/top coins pooled)", "assumed 10% per week (not measured)",
        "weeks 2017-01..2026-09 (pageviews exist from 2015-07)"),
}


def power_rows():
    rows = {}
    for card, (sigma, n, unit, src, sample) in POWER_INPUTS.items():
        rows[card] = {"mde": float(lab_power.mde(sigma, n)), "sigma": sigma, "n": n, "unit": unit,
                      "sigma_source": src, "sample": sample}
    return rows


def run(out, quick=False):
    res = {"stop_premium": stop_check(n=100_000 if quick else 400_000), "lookback": lookback_check(quick),
           "cppi": cppi_check(quick), "kelly": kelly_check(quick), "power": power_rows()}
    out.mkdir(parents=True, exist_ok=True)
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "docs" / "reviews" / "method_atlas_traders_20261223"))
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    res = run(Path(a.out), a.quick)
    print(json.dumps(res, indent=1, default=float)[:8000])


if __name__ == "__main__":
    main()
