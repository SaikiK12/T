"""R630 x_dynscreen_v1: a gate-0 screen of four adaptive carry rules against R275's static rule (seen data).

Specification: experiments/x_dynscreen_v1/PREREG.md (frozen before this file was written). Candidates, on the v3 engine
(lab/xfund_v3.py, dead-leg fix), R565's 203 coins, the ten venue pairs that decided R565 (G10) and the four Kraken pairs
(K4, reported), data/allvenue_funding rows before 2026-10-01:
  C1  Adams-MacKay BOCPD exit and re-entry on each coin's gap (H 1/30, known robust sd, kappa0 1)       M1200
  C2  Gibbs-Candes adaptive conformal hold on the next-7-day payment (gamma 0.005; C2b 0.05)             M1204
  C3  discounted Gaussian Thompson sampling, Mondays, discount 0.95, five seeds (C3CTL: trailing mean)  M1208
  C4  R275's rule on a 60-day mean (C4b: 90 days)                                                      M1239
Controls: R275 (14 days, 5%, 2.5%, K20) and R565's band rule (lab.carry_band) ported to v3.
Every signal is computed from data up to the decision day only (tests/test_x_dynscreen.py perturbs the future).

usage: python scripts/run_x_dynscreen.py run      (once; writes experiments/x_dynscreen_v1/results/)
       python scripts/run_x_dynscreen.py dry      (synthetic universe; writes nothing)
"""
import hashlib
import json
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import carry_band as cb  # noqa: E402
from lab import prereg  # noqa: E402
from lab import xfund  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402
from lab.events import clustered_t  # noqa: E402
from lab.vault_nav import tbill_daily_series  # noqa: E402

LANE = ROOT / "experiments" / "x_dynscreen_v1"
PREREG = LANE / "PREREG.md"
POOL = ROOT / "data" / "allvenue_funding"
SYMBOLS = ROOT / "experiments" / "carry_band_v1" / "symbols.csv"
DTB3 = ROOT / "experiments" / "a_wfcarry_v1" / "inputs" / "tbill_dtb3_20261221.csv"
DAY, H = xfund.DAY, xfund.H
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)
T0, LAST, END_MS = ms("2021-01-01"), ms("2026-09-30"), ms("2026-10-01")
K = 20
COSTS = {"1x": 0.0007, "2x": 0.0014, "3x": 0.0021}
RT_BP = 4 * 14.0                      # round trip at 2x, bp of one leg's notional
HURDLE = RT_BP / 14.0                 # 4.0 bp/day
TH_BP = 0.05 / 365 * 1e4              # 5%/yr in bp/day (1.37)
G10 = [("deribit", b) for b in ("binance", "gate", "hyperliquid", "kucoin")] + [
    ("binance", "gate"), ("binance", "hyperliquid"), ("binance", "kucoin"), ("gate", "hyperliquid"),
    ("gate", "kucoin"), ("hyperliquid", "kucoin")]
K4 = [("kraken", b) for b in ("binance", "gate", "hyperliquid", "kucoin")]
PRIMARY = ["C1", "C2", "C3", "C4"]
REPORTED = ["C2b", "C4b", "C3CTL", "BAND"]
BOCPD_H, KAPPA0, RMAX, NEW_RUN = 1 / 30, 1.0, 400, 7
SIG_WIN, SIG_MIN, SIG_FLOOR = 180, 30, 0.5
ACI_ALPHA, ACI_GAMMA, ACI_GAMMA_B, ACI_WIN, ACI_MIN, ACI_H = 0.10, 0.005, 0.05, 180, 100, 7
TS_DISC, TS_N0, TS_SW_FLOOR, TS_MIN_OBS, TS_SEEDS, TS_SEED0 = 0.95, 1.0, 0.5, 4, 5, 20261223
T_MIN = 2.0


# ---------------------------------------------------------------- pure pieces (tests/test_x_dynscreen.py)
def robust_sigma(x, floor=SIG_FLOOR):
    """1.4826 x the median absolute deviation of the finite values of x, at least `floor`."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return math.nan
    return max(1.4826 * float(np.median(np.abs(x - np.median(x)))), floor)


def month_first(t0_ms, nd):
    """True on the first day of each calendar month (day d's instant is t0 + d days)."""
    return pd.to_datetime(t0_ms + np.arange(nd) * DAY, unit="ms").day.to_numpy() == 1


def sigmas(y, t0_ms, win=SIG_WIN, min_obs=SIG_MIN, floor=SIG_FLOOR):
    """days x coins: robust sd of each coin's gap, refit on the 1st of each month from the last `win` days (at least
    `min_obs` observed), carried forward; NaN before the first fit. Uses rows up to and including the day."""
    nd, n = y.shape
    out = np.full((nd, n), np.nan)
    cur = np.full(n, np.nan)
    first = month_first(t0_ms, nd)
    for d in range(nd):
        if first[d]:
            w = y[max(d + 1 - win, 0): d + 1]
            ok = np.isfinite(w).sum(axis=0) >= min_obs
            for c in np.flatnonzero(ok):
                cur[c] = robust_sigma(w[:, c], floor)
        out[d] = cur
    return out


class Bocpd:
    """Adams-MacKay Algorithm 1 for many series at once: Gaussian data of known sd sigma (per series, may change),
    mean ~ N(mu0, sigma^2 / kappa0), constant hazard. Run length r counts the data of the current run (r = 0 has the
    prior), as scripts/atlas_checks.bocpd; runs longer than rmax are merged into rmax."""

    def __init__(self, n, hazard=BOCPD_H, mu0=0.0, kappa0=KAPPA0, rmax=RMAX):
        self.h, self.mu0, self.k0, self.rmax = hazard, mu0, kappa0, rmax
        self.P = np.zeros((n, rmax + 1))
        self.S = np.zeros((n, rmax + 1))
        self.on = np.zeros(n, bool)
        self.r = np.arange(rmax + 1, dtype=float)

    def start(self, c):
        self.P[c] = 0.0
        self.P[c, 0] = 1.0
        self.S[c] = 0.0
        self.on[c] = True

    def means(self):
        return (self.k0 * self.mu0 + self.S) / (self.k0 + self.r)

    def update(self, x, sigma):
        """One step for the series that are on and observed (finite x and sigma)."""
        x, sigma = np.asarray(x, float), np.asarray(sigma, float)
        idx = np.flatnonzero(self.on & np.isfinite(x) & np.isfinite(sigma))
        if not len(idx):
            return
        P, S, xs, sg = self.P[idx], self.S[idx], x[idx, None], sigma[idx, None]
        mean = (self.k0 * self.mu0 + S) / (self.k0 + self.r)
        var = sg ** 2 * (1.0 + 1.0 / (self.k0 + self.r))
        logpred = -0.5 * (xs - mean) ** 2 / var - 0.5 * np.log(2 * math.pi * var)
        top = np.max(np.where(P > 0, logpred, -np.inf), axis=1, keepdims=True)
        top = np.where(np.isfinite(top), top, 0.0)
        w = np.where(P > 0, P * np.exp(np.minimum(logpred - top, 0.0)), 0.0)   # empty run lengths stay empty
        growth = w * (1.0 - self.h)
        new = np.zeros_like(P)
        newS = np.zeros_like(S)
        new[:, 0] = (w * self.h).sum(axis=1)
        new[:, 1:] = growth[:, :-1]
        newS[:, 1:] = S[:, :-1] + xs
        g_last, g_prev = growth[:, -1], growth[:, -2]          # merge the run that would reach rmax + 1
        tot = g_prev + g_last
        merged = np.where(tot > 0, (g_prev * (S[:, -2] + xs[:, 0]) + g_last * (S[:, -1] + xs[:, 0])) /
                          np.where(tot > 0, tot, 1.0), S[:, -1] + xs[:, 0])
        new[:, -1] = tot
        newS[:, -1] = merged
        z = new.sum(axis=1, keepdims=True)
        bad = ~(z[:, 0] > 0) | ~np.isfinite(z[:, 0])
        new = np.where(bad[:, None], P, new / np.where(z > 0, z, 1.0))
        newS = np.where(bad[:, None], S, newS)
        self.P[idx], self.S[idx] = new, newS

    def signals(self, new_run=NEW_RUN):
        """(p_new, mu_run, mu_new) per series: P(r < new_run), the posterior mean of the current run's mean, and the
        same over r < new_run renormalized. NaN where the series is off."""
        m = self.means()
        p_new = self.P[:, :new_run].sum(axis=1)
        mu_run = (self.P * m).sum(axis=1)
        mu_new = np.where(p_new > 0, (self.P[:, :new_run] * m[:, :new_run]).sum(axis=1) / np.where(p_new > 0, p_new, 1),
                          np.nan)
        off = ~self.on
        return (np.where(off, np.nan, p_new), np.where(off, np.nan, mu_run), np.where(off, np.nan, mu_new))


def bocpd_signals(y, sig, hazard=BOCPD_H):
    """days x coins arrays (p_new, mu_run, mu_new) after each day's update; a coin starts on its first sigma."""
    nd, n = y.shape
    b = Bocpd(n, hazard)
    out = [np.full((nd, n), np.nan) for _ in range(3)]
    for d in range(nd):
        for c in np.flatnonzero(~b.on & np.isfinite(sig[d])):
            b.start(c)
        b.update(y[d], sig[d])
        for o, s in zip(out, b.signals()):
            o[d] = s
    return out


def aci_quantile(scores, a):
    if a <= 0:
        return math.inf
    if a >= 1:
        return -math.inf
    return float(np.quantile(np.asarray(scores, float), 1 - a, method="higher"))


def aci_path(m14, Y, elig, gamma, alpha=ACI_ALPHA, horizon=ACI_H, win=ACI_WIN, min_n=ACI_MIN):
    """Gibbs-Candes ACI pooled over the coins of a pair. m14, Y: days x coins (bp/day; bp over (d, d+horizon]);
    elig: days x coins bool (forecast made on day d). The score of a forecast made on day d, e = 7|m14| - sign(m14) Y,
    becomes known on day d + horizon. Returns (Q, alpha, n) by day: Q[d] uses scores known by day d and alpha[d],
    alpha[d + 1] = alpha[d] + gamma (alpha - err_d), err_d the share of day-(d - horizon) forecasts with e > Q[d - h].
    Q is NaN until `min_n` scores are known. E[d] = err_d (NaN on days without an update)."""
    nd, _ = m14.shape
    Q, A, N, E = np.full(nd, np.nan), np.full(nd, np.nan), np.zeros(nd, int), np.full(nd, np.nan)
    e = horizon * np.abs(m14) - np.sign(m14) * Y
    known = deque()                                      # (completion day, scores)
    pool, a = [], alpha
    for d in range(nd):
        f = d - horizon
        if f >= 0:
            ok = elig[f] & np.isfinite(e[f])
            s = e[f][ok]
            if len(s):
                known.append((d, s))
                if not np.isnan(Q[f]):
                    a_err = float((s > Q[f]).mean())
                else:
                    a_err = None
            else:
                a_err = None
        else:
            a_err = None
        while known and known[0][0] <= d - win:
            known.popleft()
        n = sum(len(s) for _, s in known)
        A[d], N[d] = a, n
        if n >= min_n:
            Q[d] = aci_quantile(np.concatenate([s for _, s in known]), a)
        if a_err is not None:
            E[d] = a_err
            a = a + gamma * (alpha - a_err)
    return Q, A, N, E


def ts_posteriors(y, mondays, disc=TS_DISC, n0=TS_N0, min_obs=TS_MIN_OBS):
    """For each Monday index w (day mondays[w]) and coin: discounted Gaussian posterior (N, S) after that Monday's
    update. Shrink toward the prior N(0, .) each week (N <- disc N + (1 - disc) n0, S <- disc S), then add the mean gap
    of days d-6..d when at least min_obs are observed."""
    nd, n = y.shape
    Ns, Ss = np.zeros((len(mondays), n)), np.zeros((len(mondays), n))
    N, S = np.full(n, n0), np.zeros(n)
    for w, d in enumerate(mondays):
        blk = y[max(d - 6, 0): d + 1]
        cnt = np.isfinite(blk).sum(axis=0)
        r = np.where(cnt > 0, np.nansum(blk, axis=0) / np.maximum(cnt, 1), 0.0)
        N, S = ts_step(N, S, r, cnt >= min_obs, disc, n0)
        Ns[w], Ss[w] = N, S
    return Ns, Ss


def ts_step(N, S, r, obs, disc=TS_DISC, n0=TS_N0):
    """One week of nonstationary Gaussian Thompson sampling (Russo et al. sec. 6.3): shrink the natural parameters
    toward the prior N(0, sigma^2 / n0), then add the observed rewards (obs: bool per arm)."""
    N = disc * np.asarray(N, float) + (1 - disc) * n0
    S = disc * np.asarray(S, float)
    obs = np.asarray(obs, bool)
    return N + obs, S + np.where(obs, r, 0.0)


def window_mean_bp(a, b, d, L):
    """Signed L-day mean gap of venue b minus venue a, bp/day, from the engine's funding windows; None if short."""
    fa, fb = a.window(d, L), b.window(d, L)
    return None if fa is None or fb is None else (fb - fa) / L * 1e4


# ---------------------------------------------------------------- books on lab.xfund_v3
def gaps(u, vset):
    """days x coins: funding of vset[1] minus vset[0], bp a day; NaN unless both settled that day (R565's gaps)."""
    y = np.full((u.nd, len(u.keys)), np.nan)
    for c in range(len(u.keys)):
        p, q = u.series[c][vset[0]], u.series[c][vset[1]]
        if p is None or q is None:
            continue
        both = (np.diff(p.cumn) > 0) & (np.diff(q.cumn) > 0)
        d = np.flatnonzero(both) + 1
        y[d, c] = ((q.cumf[d] - q.cumf[d - 1]) - (p.cumf[d] - p.cumf[d - 1])) * 1e4
    return y


def m14_array(u, vset, L=14):
    out = np.full((u.nd, len(u.keys)), np.nan)
    for c in range(len(u.keys)):
        a, b = u.series[c][vset[0]], u.series[c][vset[1]]
        if a is None or b is None:
            continue
        for d in range(L, u.nd):
            x = window_mean_bp(a, b, d, L)
            if x is not None:
                out[d, c] = x
    return out


def outcome7(u, vset, h=ACI_H):
    """days x coins: funding of vset[1] minus vset[0] over (d, d + h], bp; NaN past the last day."""
    out = np.full((u.nd, len(u.keys)), np.nan)
    for c in range(len(u.keys)):
        a, b = u.series[c][vset[0]], u.series[c][vset[1]]
        if a is None or b is None:
            continue
        out[: u.nd - h, c] = ((b.cumf[h:] - b.cumf[:-h]) - (a.cumf[h:] - a.cumf[:-h])) * 1e4
    return out


def eligible_array(u, vset, L=14):
    out = np.zeros((u.nd, len(u.keys)), bool)
    for d in range(L, u.nd):
        for c in range(len(u.keys)):
            out[d, c] = u.candidate(c, vset, d, L) is not None
    return out


def prices_ok(u, c, lo, hi, d):
    a, h = u.series[c][lo], u.series[c][hi]
    return math.isfinite(a.val[d]) and math.isfinite(h.val[d]) and a.val[d] > 0 and h.val[d] > 0


def make_pos(u, c, lo, hi, d, score_bp):
    return v3.Position(c, lo, hi, d, abs(score_bp) * 365 / 1e4, pl_e=float(u.series[c][lo].val[d]),
                       ph_e=float(u.series[c][hi].val[d]))


class SignalBook(v3.Book):
    """v3 book whose entries come from a signed signal (bp/day) and whose spread exit is `hold() is False`."""

    def forced(self, u, d, p):
        a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
        return v3.exit_reason(a, h, p, d, self.stale_days, self.blowout), a.fresh[d] and h.fresh[d]

    def hold(self, u, d, p):
        raise NotImplementedError

    def signal(self, u, d):
        """{coin: signed score bp/day} of the coins that may enter today."""
        raise NotImplementedError

    def exits(self, u, d, forced_fn=None):
        out, keep = [], []
        for p in self.open:
            why, fresh = self.forced(u, d, p)
            if why is None and fresh and not self.hold(u, d, p):
                why = "spread"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c, s in self.signal(u, d).items():
            if c in held or u.candidate(c, self.vset, d, 14) is None:
                continue
            lo, hi = (self.vset[0], self.vset[1]) if s > 0 else (self.vset[1], self.vset[0])
            if prices_ok(u, c, lo, hi, d):
                cs.append((-abs(s), c, lo, hi, s))
        new = [make_pos(u, c, lo, hi, d, s) for _, c, lo, hi, s in sorted(cs)[: self.slots - len(self.open)]]
        self.open.extend(new)
        return new


def side(book, p):
    return 1.0 if p.hi == book.vset[1] else -1.0


class BocpdBook(SignalBook):
    def __init__(self, vset, sig):
        super().__init__(vset, 14, 0.05, K)
        self.p_new, self.mu_run, self.mu_new = sig

    def hold(self, u, d, p):
        pn, mn = self.p_new[d, p.coin], self.mu_new[d, p.coin]
        if not np.isfinite(pn):
            return True
        return not (pn > 0.5 and side(self, p) * mn < HURDLE)

    def signal(self, u, d):
        """|mu_run| >= h, unless the exit rule would close that side today (a held pair must satisfy hold())."""
        m, pn, mn = self.mu_run[d], self.p_new[d], self.mu_new[d]
        out = {}
        for c in np.flatnonzero(np.abs(np.nan_to_num(m)) >= HURDLE):
            if pn[c] > 0.5 and np.sign(m[c]) * mn[c] < HURDLE:
                continue
            out[int(c)] = float(m[c])
        return out


class AciBook(v3.Book):
    """R275's entries; hold while 7 x s x m14 - Q >= 0; R275's own exit until Q exists (Q NaN). Q = +inf (alpha <= 0)
    leaves every pair, Q = -inf (alpha >= 1) holds every pair. An entry must satisfy the hold rule on its own day."""

    def __init__(self, vset, m14, Q):
        super().__init__(vset, 14, 0.05, K)
        self.m14, self.Q = m14, Q

    def lower_ok(self, d, c, s):
        m = self.m14[d, c]
        return bool(np.isfinite(m) and ACI_H * s * m - self.Q[d] >= 0)

    def entries(self, u, d):
        if np.isnan(self.Q[d]):
            return super().entries(u, d)
        if len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c in range(len(u.keys)):
            if c in held:
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is None or x.spread < self.threshold or not prices_ok(u, c, x.lo, x.hi, d):
                continue
            if self.lower_ok(d, c, 1.0 if x.hi == self.vset[1] else -1.0):
                cs.append((c, x))
        cs.sort(key=lambda z: (-z[1].spread, z[0]))
        new = []
        for c, x in cs[: self.slots - len(self.open)]:
            a, h = u.series[c][x.lo], u.series[c][x.hi]
            new.append(v3.Position(c, x.lo, x.hi, d, x.spread, pl_e=float(a.val[d]), ph_e=float(h.val[d])))
        self.open.extend(new)
        return new

    def exits(self, u, d, forced_fn=None):
        if np.isnan(self.Q[d]):
            return super().exits(u, d, forced_fn)
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            why = v3.exit_reason(a, h, p, d, self.stale_days, self.blowout)
            if why is None and a.fresh[d] and h.fresh[d] and not self.lower_ok(d, p.coin, side(self, p)):
                why = "spread"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out


class WeeklyBook(v3.Book):
    """Mondays: hold the top K eligible coins by z = |theta| - HURDLE with z >= 5%/yr, direction sign(theta); the
    others leave. Other days: v3 forced exits only. theta(w) is a days x coins array on Mondays (NaN: not a choice)."""

    def __init__(self, vset, monday, theta):
        super().__init__(vset, 14, 0.05, K)
        self.monday, self.theta, self.pick = monday, theta, None

    def choose(self, u, d):
        th = self.theta(d)
        cs = []
        for c in np.flatnonzero(np.isfinite(th)):
            z = abs(th[c]) - HURDLE
            if z < TH_BP or u.candidate(int(c), self.vset, d, 14) is None:
                continue
            lo, hi = (self.vset[0], self.vset[1]) if th[c] > 0 else (self.vset[1], self.vset[0])
            if prices_ok(u, int(c), lo, hi, d):
                cs.append((-z, int(c), lo, hi, float(th[c])))
        return sorted(cs)[: self.slots]

    def exits(self, u, d, forced_fn=None):
        out, keep = [], []
        self.pick = self.choose(u, d) if self.monday[d] else None
        want = {(c, lo, hi) for _, c, lo, hi, _ in self.pick} if self.pick is not None else None
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            why = v3.exit_reason(a, h, p, d, self.stale_days, self.blowout)
            if why is None and want is not None and (p.coin, p.lo, p.hi) not in want:
                why = "spread"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if self.pick is None or len(self.open) >= self.slots:
            return []
        held = {p.coin for p in self.open}
        new = []
        for _, c, lo, hi, th in self.pick:
            if c in held or len(self.open) + len(new) >= self.slots:
                continue
            new.append(make_pos(u, c, lo, hi, d, th))
        self.open.extend(new)
        return new


class BandV3(v3.Book):
    """R565's band book (scripts/run_carry_band.py BandBook) with lab.xfund_v3's exits and positions."""

    def __init__(self, vset, y, gamma=28.0, window=180, min_days=60, min_coins=5):
        super().__init__(vset, 14, 0.0, K)
        self.y, self.gamma, self.window, self.min_days, self.min_coins = y, gamma, window, min_days, min_coins
        self.p, self.m, self.fits, self.first = None, None, [], None

    def refit(self, u, d):
        if self.first is None:
            self.first = month_first(u.t0, u.nd)
        if self.p is not None and not self.first[d]:
            return
        cols = [c for c in range(len(u.keys)) if u.candidate(c, self.vset, d, 14) is not None]
        if len(cols) < self.min_coins:
            return
        w = self.y[max(d + 1 - self.window, 0): d + 1][:, cols]
        if int(np.isfinite(w).any(axis=1).sum()) < self.min_days:
            return
        p = cb.fit(w, self.gamma, self.slots)
        if p is None:
            return
        self.p, self.m = p, cb.filtered(self.y, p["lam"])
        self.fits.append({"day": d, "coins": len(cols), **p})

    def exits(self, u, d, forced_fn=None):
        self.refit(u, d)
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            why = v3.exit_reason(a, h, p, d, self.stale_days, self.blowout)
            if why is None and a.fresh[d] and h.fresh[d]:
                m = self.m[d, p.coin] * (1.0 if p.hi == self.vset[1] else -1.0)
                if not m > self.p["a"]:
                    why = "spread"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if self.p is None or len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c in np.flatnonzero(np.abs(np.nan_to_num(self.m[d])) >= self.p["b"]):
            c = int(c)
            if c in held or u.candidate(c, self.vset, d, 14) is None:
                continue
            lo, hi = (self.vset[0], self.vset[1]) if self.m[d, c] > 0 else (self.vset[1], self.vset[0])
            if prices_ok(u, c, lo, hi, d):
                cs.append((-abs(self.m[d, c]), c, lo, hi, float(self.m[d, c])))
        new = [make_pos(u, c, lo, hi, d, s) for _, c, lo, hi, s in sorted(cs)[: self.slots - len(self.open)]]
        self.open.extend(new)
        return new


def aci_book(vset, m14, Y, elig, gamma, d0):
    """An AciBook and its coverage diagnostics from day d0: realized miscoverage, shares of days at +inf / -inf."""
    Q, A, N, E = aci_path(m14, Y, elig, gamma)
    b = AciBook(vset, m14, Q)
    q, e = Q[d0:], E[d0:]
    b.diag = {"miscoverage": float(np.nanmean(e)) if np.isfinite(e).any() else math.nan,
              "share_alpha_le_0": float(np.mean(np.isposinf(q))), "share_alpha_ge_1": float(np.mean(np.isneginf(q))),
              "share_no_Q": float(np.mean(np.isnan(q))), "Q_median": float(np.nanmedian(q[np.isfinite(q)]))
              if np.isfinite(q).any() else math.nan}
    return b


def first_fit_day(u, vset, y):
    b = BandV3(vset, y)
    for d in range(v3.window_start(u, vset, 14), u.nd - 1):
        if int(np.isfinite(y[max(d + 1 - 180, 0): d + 1]).any(axis=1).sum()) < 60:
            continue
        b.refit(u, d)
        if b.p is not None:
            return d
    return None


def books(u, vset, pair_index=0):
    """{name: [book, ...]} for one pair (C3 has five sub-books), and d0, or (None, None) without a band fit."""
    y = gaps(u, vset)
    d_band = first_fit_day(u, vset, y)
    if d_band is None:
        return None, None
    d0 = max(d_band, v3.window_start(u, vset, 90))
    if d0 >= u.nd - 2:
        return None, None
    sig = sigmas(y, u.t0)
    m14 = m14_array(u, vset)
    elig = eligible_array(u, vset)
    Y = outcome7(u, vset)
    days = pd.to_datetime(u.t0 + np.arange(u.nd) * DAY, unit="ms")
    monday = np.asarray(days.weekday == 0)
    mondays = np.flatnonzero(monday)
    widx = {int(d): w for w, d in enumerate(mondays)}
    Ns, Ss = ts_posteriors(y, mondays)
    sw = np.maximum(sig / math.sqrt(7), TS_SW_FLOOR)
    out = {"R275": [v3.Book(vset, 14, 0.05, K)], "BAND": [BandV3(vset, y)],
           "C1": [BocpdBook(vset, bocpd_signals(y, sig))],
           "C2": [aci_book(vset, m14, Y, elig, ACI_GAMMA, d0)],
           "C2b": [aci_book(vset, m14, Y, elig, ACI_GAMMA_B, d0)],
           "C4": [v3.Book(vset, 60, 0.05, K)], "C4b": [v3.Book(vset, 90, 0.05, K)]}
    out["C3CTL"] = [WeeklyBook(vset, monday, lambda d: m14[d])]
    c3 = []
    for i in range(TS_SEEDS):
        z = np.random.default_rng(TS_SEED0 + i + 1000 * pair_index).standard_normal(Ns.shape)

        def theta(d, z=z):
            w = widx[int(d)]
            return np.where(np.isfinite(sw[d]), Ss[w] / Ns[w] + sw[d] / np.sqrt(Ns[w]) * z[w], np.nan)
        c3.append(WeeklyBook(vset, monday, theta))
    out["C3"] = c3
    return out, d0


# ---------------------------------------------------------------- data
def contract_map(venue, keys):
    c = pd.read_csv(POOL / venue / "contracts.csv")
    if "dex" in c.columns:
        c = c[c.dex.isna()]
    c = c[c.asset.isin(keys)].drop_duplicates("asset")
    return dict(zip(c.asset, c.symbol))


def read_rows(path, cols):
    x = pd.read_parquet(path, columns=cols)
    return x[x.t < END_MS]


def load_universe(venues, manifest=None):
    """xfund.Universe over R565's coins for `venues`, allvenue_funding rows before 2026-10-01 only."""
    keys = pd.read_csv(SYMBOLS, dtype=str).key.tolist()
    nd = (LAST - T0) // DAY + 1
    maps = {v: contract_map(v, set(keys)) for v in venues}
    series = []
    f64 = lambda s: s.to_numpy(np.float64)
    for k in keys:
        row = []
        for v in venues:
            sym, daily = maps[v].get(k), None
            if sym is not None:
                bp, fp = POOL / v / "bars" / f"{sym}.parquet", POOL / v / "funding" / f"{sym}.parquet"
                if bp.exists() and fp.exists():
                    b, f = read_rows(bp, ["t", "close", "volume"]), read_rows(fp, ["t", "rate"])
                    if manifest is not None:
                        for kind, p, x in (("bars", bp, b), ("funding", fp, f)):
                            manifest.append({"venue": v, "symbol": sym, "kind": kind, "rows_used": len(x),
                                             "last_t_used": int(x.t.max()) if len(x) else None,
                                             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
                    if len(b) and len(f):
                        close, fresh = v2.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * H, T0, nd)
                        fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), T0, nd)
                        daily = v2.Daily.build(close, fresh, fs, n)
            row.append(daily)
        series.append(row)
    return xfund.Universe(keys, list(venues), series, T0, nd, 30, 0.9, 20)


# ---------------------------------------------------------------- run one pair
def run_books(u, vset, pair_index=0):
    """(daily table by date with <book>_<col> columns, trades) or None."""
    bk, d0 = books(u, vset, pair_index)
    if bk is None:
        return None
    parts, trades = [], []
    diag = {n: lst[0].diag for n, lst in bk.items() if hasattr(lst[0], "diag")}
    for name, lst in bk.items():
        rows_all = []
        for i, book in enumerate(lst):
            rows, tr = v3.replay(u, book, d0)
            for kc, c in COSTS.items():
                rows[f"net_{kc}"] = v3.net(rows, K, c)
            rows_all.append(rows.set_index("day")[["gross", "funding", "legs", "held"] + [f"net_{k}" for k in COSTS]])
            trades += [{"book": name, "sub": i, **t} for t in tr]
        mean = sum(rows_all) / len(rows_all)
        parts.append(mean.add_prefix(f"{name}_"))
    t = pd.concat(parts, axis=1)
    t.insert(0, "date", pd.to_datetime(u.t0 + t.index.to_numpy() * DAY, unit="ms"))
    t = t.reset_index()
    t.attrs["diag"] = diag
    return t, pd.DataFrame(trades)


def run_pair(a, b, pair_index):
    try:
        man = []
        u = load_universe([a, b], man)
        r = run_books(u, [0, 1], pair_index)
        return (r, man, dict(r[0].attrs.get("diag", {}))) if r is not None else ("no band fit", man, {})
    except Exception as e:                                                          # noqa: BLE001
        return f"{type(e).__name__}: {e}", [], {}


# ---------------------------------------------------------------- read
def contrast(tables, names, book, cost):
    d = pd.concat({n: tables[n].set_index("date")[f"{book}_net_{cost}"] - tables[n].set_index("date")[f"R275_net_{cost}"]
                   for n in names if n in tables}, axis=1).mean(axis=1, skipna=True).dropna()
    return d


def own(tables, names, book, cost):
    return pd.concat({n: tables[n].set_index("date")[f"{book}_net_{cost}"] for n in names if n in tables},
                     axis=1).mean(axis=1, skipna=True).dropna()


def read(d):
    mon = (d.index.year * 12 + d.index.month).to_numpy()
    _, mu, t = clustered_t(d.to_numpy(), mon)
    return {"days": int(len(d)), "months": int(len(np.unique(mon))), "bp_day": float(mu * 1e4), "t": float(t)}


def bill(dates):
    q = pd.read_csv(DTB3, parse_dates=["observation_date"]).set_index("observation_date").DTB3
    return tbill_daily_series(pd.to_numeric(q, errors="coerce"), dates) * 1e4


def turnover(tables, trades, names, book):
    legs = pd.concat({n: tables[n].set_index("date")[f"{book}_legs"] for n in names if n in tables}, axis=1)
    held = pd.concat({n: tables[n].set_index("date")[f"{book}_held"] for n in names if n in tables}, axis=1)
    x = trades[(trades.book == book) & trades.pair.isin(names)]
    life = (x.exit_day - x.entry_day)
    subs = max(int(x["sub"].max()) + 1, 1) if len(x) else 1
    return {"legs_per_pair_day": float(legs.mean(axis=1).mean()), "held_per_pair": float(held.mean(axis=1).mean()),
            "trades": int(len(x) / subs), "mean_hold_days": float(life.mean()) if len(x) else math.nan,
            "exit_reasons": {k: int(v / subs) for k, v in x.reason.value_counts().items()}}


def summarize(tables, trades, names):
    out = {}
    for book in ["R275"] + PRIMARY + REPORTED:
        r = {}
        for k in COSTS:
            o = own(tables, names, book, k)
            r[f"own_{k}"] = float(o.mean() * 1e4)
            if book != "R275":
                d = contrast(tables, names, book, k)
                r[f"minus_R275_{k}"] = read(d)
        o2 = own(tables, names, book, "2x")
        b = bill(o2.index)
        r["bill_bp_day"] = float(b.mean())
        r["own_2x_minus_bill"] = float(o2.mean() * 1e4 - b.mean())
        if book != "R275":
            d = contrast(tables, names, book, "2x")
            r["minus_R275_2x_by_year"] = {int(y): float(v.mean() * 1e4) for y, v in d.groupby(d.index.year)}
            srt = d.sort_values()
            r["minus_R275_2x_without_10_best"] = read(srt.iloc[:-10].sort_index()) if len(d) > 20 else None
            r["minus_R275_2x_without_10_best_10_worst"] = read(srt.iloc[10:-10].sort_index()) if len(d) > 30 else None
            r["by_pair_2x"] = {n: float(contrast(tables, [n], book, "2x").mean() * 1e4) for n in names if n in tables}
        r["turnover"] = turnover(tables, trades, names, book)
        out[book] = r
    d = (own(tables, names, "C3", "2x") - own(tables, names, "C3CTL", "2x")).dropna()
    out["C3_minus_C3CTL_2x"] = read(d)
    return out


def gate0(s):
    v = {}
    for c in PRIMARY:
        d = s[c]["minus_R275_2x"]
        ok = d["bp_day"] > 0 and d["t"] >= T_MIN and s[c]["own_2x_minus_bill"] > 0
        v[c] = "PASS0" if ok else ("NULL0 (HARM0 noted)" if d["t"] <= -T_MIN else "NULL0")
    for c in ("C2b", "C4b"):
        d = s[c]["minus_R275_2x"]
        v[c + " (secondary, reported)"] = ("would pass" if d["bp_day"] > 0 and d["t"] >= T_MIN and
                                          s[c]["own_2x_minus_bill"] > 0 else "would not pass")
    return v


def run():
    from concurrent.futures import ProcessPoolExecutor
    sha = prereg.verify(PREREG)
    out = LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    try:
        (out / ".read_started").touch(exist_ok=False)
    except FileExistsError:
        sys.exit("already started once: this lane is read one time")
    todo = G10 + K4
    with ProcessPoolExecutor(3) as ex:
        got = list(ex.map(run_pair, [a for a, _ in todo], [b for _, b in todo], range(len(todo))))
    names = ["+".join(p) for p in todo]
    tables, trades, left, man, diags = {}, [], {}, [], {}
    for n, (r, m, dg) in zip(names, got):
        man += m
        if isinstance(r, tuple):
            tables[n] = r[0]
            diags[n] = dg
            trades.append(r[1].assign(pair=n))
        else:
            left[n] = r
    trades = pd.concat(trades) if trades else pd.DataFrame()
    pd.DataFrame(man).drop_duplicates(["venue", "symbol", "kind"]).to_csv(out / "inputs.csv", index=False,
                                                                       lineterminator="\n")
    pd.concat([t.assign(pair=n) for n, t in tables.items()]).to_csv(
        out / "daily.csv.gz", index=False, float_format="%.7g", lineterminator="\n",
        compression={"method": "gzip", "mtime": 0})
    trades.to_csv(out / "trades.csv.gz", index=False, float_format="%.7g", lineterminator="\n",
                  compression={"method": "gzip", "mtime": 0})
    g10 = [n for n in ("+".join(p) for p in G10) if n in tables]
    k4 = [n for n in ("+".join(p) for p in K4) if n in tables]
    res = {"prereg_sha256": sha, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "left_out": left, "G10_pairs_run": g10, "K4_pairs_run": k4, "aci_diagnostics": diags}
    res["G10"] = summarize(tables, trades, g10) if g10 else None
    res["gate0"] = gate0(res["G10"]) if len(g10) >= 8 else "INCOMPLETE"
    res["K4"] = summarize(tables, trades, k4) if k4 else None
    (out / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({"gate0": res["gate0"], "left_out": left}, indent=1))
    for b in ["R275"] + PRIMARY + REPORTED:
        s = res["G10"][b]
        line = f"{b:6} own 1x/2x/3x {s['own_1x']:6.2f} {s['own_2x']:6.2f} {s['own_3x']:6.2f} bill {s['bill_bp_day']:.2f}"
        if b != "R275":
            line += " | minus R275 " + " ".join(f"{s[f'minus_R275_{k}']['bp_day']:+.2f} (t {s[f'minus_R275_{k}']['t']:.2f})"
                                                for k in COSTS)
        line += f" | legs/pair/day {s['turnover']['legs_per_pair_day']:.2f} held {s['turnover']['held_per_pair']:.1f}"
        print(line)


# ---------------------------------------------------------------- synthetic universe (dry run and tests)
def synthetic(nd=320, n=8, seed=7, t0=T0):
    """Two venues, n coins: correlated random-walk prices and funding gaps with regime switches."""
    rng = np.random.default_rng(seed)
    series = []
    for c in range(n):
        p = 10 * np.exp(np.cumsum(rng.normal(0, 0.03, nd)))
        q = p * np.exp(rng.normal(0, 0.002, nd))
        lvl = np.repeat(rng.normal(0, 4e-4, nd // 40 + 1), 40)[:nd]
        f0 = rng.normal(1e-4, 5e-5, nd)
        f1 = f0 + lvl + rng.normal(0, 2e-4, nd)
        row = []
        for px, f in ((p, f0), (q, f1)):
            fresh = np.ones(nd, bool)
            fresh[0] = False
            nset = np.ones(nd, int)
            row.append(v2.Daily.build(px, fresh, f, nset))
        series.append(row)
    return xfund.Universe([f"C{c}USDT" for c in range(n)], ["va", "vb"], series, t0, nd, 30, 0.9, 20)


def dry():
    u = synthetic()
    r = run_books(u, [0, 1])
    if r is None:
        print("no band fit on the synthetic universe")
        return
    t, tr = r
    print(f"{len(t)} days; trades by book: {tr.groupby('book').size().to_dict()}")


def main(argv):
    if argv and argv[0] == "run":
        run()
    elif argv and argv[0] == "dry":
        dry()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
