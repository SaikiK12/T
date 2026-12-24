"""REVERSE-3 R932 (experiments/x_revclimb_v1): T1 labels and the T2-T4 functions, pure.

New lane module written at the read (REV3-READ, 2026-12-24) per the frozen PREREG (sha256 f5b61bc1); it edits no
shared or frozen module: lab/revclimb.py (T1) and lab/revtop_clone.py (R930: exposure, fill_direction, clone_leg) are
used unchanged. Known-answer tests: tests/test_revclimb_labels.py.

- T1 labels: L6 clip (cell_clip), the persistence curve in USD (week_curve_usd).
- T2 climb anatomy: exact attribution P = BETA + SELECTION + TIMING_SIGN + SIZING (attribution); behaviour
  measures (leverage, concentration, add_shares for pyramiding / martingale, disposition, house_money); the
  drawdown leg of the blow-up base rate (drawdown_hit).
- T3 information set: hourly buy / sell / none labels (hour_labels), pre-jump positioning numerators (prejump) and
  the circular timing shuffle (circular_shift); log-loss skill and buy-versus-sell AUC.
- T4 decoded strategy: exposure classes and the policy position P(long) - P(short) from a saved model (softmax).
"""
import math

import numpy as np
from scipy import stats

HOUR = 3600
JUMP_LO = 1 * HOUR          # pre-jump entries: fills 1..6 hours before the jump bar opens (inclusive)
JUMP_HI = 6 * HOUR
DRAWDOWN_SHARE = 0.5        # blow-up: cumulative follow-up mtm pnl <= -50% of the climb's largest max capital
FEATURES = ("r_1h", "r_4h", "r_24h", "r_7d", "r_30d", "rv_24h", "z_1h", "z_log_volume", "taker_buy_share",
            "funding_24h_mean_settled", "basis_dev_30d", "macro_within_1h")
HOUR_PAIR = ("hour_sin", "hour_cos")             # the hour of day, one feature counted as a (sin, cos) pair
COLUMNS = FEATURES + HOUR_PAIR                    # 13 features, 14 columns
NAN = float("nan")


# ------------------------------------------------------------------------------------------------ T1 labels
def cell_clip(mtm, top, ctrl, sd, w, h, clip):
    """lab/revclimb.cell's sd-unit (TOP, CTRL, D) with another clip (label L6); clip = 10 gives cell's values."""
    def y(idx):
        idx = np.asarray(idx, dtype=int)
        s = mtm[idx, w + 1:w + h + 1].sum(axis=1)
        return np.clip(s / (sd[idx] * math.sqrt(h)), -clip, clip)

    yt = y(top)
    yc = np.array([y(ctrl[int(i)]).mean() if len(ctrl[int(i)]) else np.nan for i in top])
    ok = ~np.isnan(yc)
    if not ok.any():
        return {"top": float(yt.mean()), "ctrl": NAN, "diff": NAN}
    return {"top": float(yt.mean()), "ctrl": float(yc[ok].mean()), "diff": float(yt[ok].mean() - yc[ok].mean())}


def week_curve_usd(mtm, top, ctrl, w, k_max=26):
    """Per later week k = 1..k_max, in USD: excess (top mean minus the mean of the controls' means, over top accounts
    with controls) and raw (top mean), as lab/revclimb.week_curve without the sd scaling and clip."""
    ex, raw = np.empty(k_max), np.empty(k_max)
    for k in range(1, k_max + 1):
        col = w + k
        yt = mtm[np.asarray(top, dtype=int), col]
        yc = np.array([mtm[ctrl[int(i)], col].mean() if len(ctrl[int(i)]) else np.nan for i in top])
        ok = ~np.isnan(yc)
        ex[k - 1] = yt[ok].mean() - yc[ok].mean() if ok.any() else np.nan
        raw[k - 1] = yt.mean()
    return ex, raw


# ------------------------------------------------------------------------------------------------ T2 attribution
def ols_slope(y, x):
    """OLS slope of y on x with an intercept over finite pairs (NaN with fewer than 3 pairs or no x variance)."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < 3:
        return NAN
    x, y = x[ok], y[ok]
    vx = float(((x - x.mean()) ** 2).sum())
    return float(((x - x.mean()) * (y - y.mean())).sum() / vx) if vx > 0 else NAN


def attribution(E, r, beta, btc):
    """Exact split of the price pnl P = sum_m sum_h E[m, h] r[m, h] (E: signed USD exposure held over hour h, r: that
    hour's return of market m's symbol; NaN returns count 0):
      BETA = sum_m Ebar_m beta_m R_BTC; SELECTION = sum_m Ebar_m (R_m - beta_m R_BTC);
      TIMING_SIGN = sum_m sum_h (s_mh Abar_m - Ebar_m) r_mh; SIZING = sum_m sum_h s_mh (|E_mh| - Abar_m) r_mh,
    Ebar the mean signed exposure, Abar the mean |E|, s the sign, R the summed return over the window."""
    E = np.atleast_2d(np.asarray(E, dtype=float))
    r = np.nan_to_num(np.atleast_2d(np.asarray(r, dtype=float)))
    beta = np.asarray(beta, dtype=float)
    rb = float(np.nan_to_num(np.asarray(btc, dtype=float)).sum())
    ebar = E.mean(axis=1)
    abar = np.abs(E).mean(axis=1)
    s = np.sign(E)
    R = r.sum(axis=1)
    return {"P": float((E * r).sum()),
            "BETA": float((ebar * beta * rb).sum()),
            "SELECTION": float((ebar * (R - beta * rb)).sum()),
            "TIMING_SIGN": float(((s * abar[:, None] - ebar[:, None]) * r).sum()),
            "SIZING": float((s * (np.abs(E) - abar[:, None]) * r).sum())}


# ------------------------------------------------------------------------------------------------ T2 behaviour
def leverage(size_after, collateral_after):
    """Notional-weighted mean of size / collateral after each position change (rows with both > 0)."""
    s = np.asarray(size_after, dtype=float)
    c = np.asarray(collateral_after, dtype=float)
    ok = (s > 0) & (c > 0)
    if not ok.any():
        return NAN
    return float((s[ok] * (s[ok] / c[ok])).sum() / s[ok].sum())


def concentration(E):
    """Time-mean Herfindahl of |E| across markets, over hours with any exposure (NaN when none)."""
    A = np.abs(np.atleast_2d(np.asarray(E, dtype=float)))
    tot = A.sum(axis=0)
    ok = tot > 0
    if not ok.any():
        return NAN
    return float(((A[:, ok] / tot[ok]) ** 2).sum(axis=0).mean())


def add_shares(prev_size, avg_entry, mark, is_long):
    """Increase fills: prev_size (USD before the fill), avg_entry (USD per token of the open position before it),
    mark (last close before the fill), side. Pyramiding = adds into a winning open position (long: mark > entry;
    short: mark < entry), martingale = adds into a losing one; both over all classified increase fills, openings
    (prev_size <= 0) included; fills with an unknown entry or mark are excluded. Returns (pyramiding, martingale, n)."""
    prev = np.asarray(prev_size, dtype=float)
    ent = np.asarray(avg_entry, dtype=float)
    mk = np.asarray(mark, dtype=float)
    lg = np.asarray(is_long, dtype=bool)
    opening = prev <= 0
    priced = np.isfinite(ent) & np.isfinite(mk) & (ent > 0)
    known = opening | priced
    add = ~opening & priced
    win = add & np.where(lg, mk > ent, mk < ent)
    lose = add & np.where(lg, mk < ent, mk > ent)
    n = int(known.sum())
    if n == 0:
        return NAN, NAN, 0
    return float(win.sum() / n), float(lose.sum() / n), n


def disposition(open_ts, close_ts, pnl):
    """Median hours held of positions closed at a loss over the median of those closed at a gain (NaN if either side
    is empty or the gain median is 0)."""
    hrs = (np.asarray(close_ts, dtype=float) - np.asarray(open_ts, dtype=float)) / HOUR
    p = np.asarray(pnl, dtype=float)
    loss, gain = hrs[p < 0], hrs[p > 0]
    if len(loss) == 0 or len(gain) == 0:
        return NAN
    mg = float(np.median(gain))
    return float(np.median(loss)) / mg if mg > 0 else NAN


def house_money(m, vol):
    """OLS slope of the next week's change in log(1 + volume) on 1{mtm pnl of the week > 0}, over consecutive weeks
    of the window (risk taken after gains; Thaler and Johnson 1990)."""
    m = np.asarray(m, dtype=float)
    v = np.asarray(vol, dtype=float)
    return ols_slope(np.log1p(v[1:]) - np.log1p(v[:-1]), (m[:-1] > 0).astype(float))


def drawdown_hit(m_follow, cap_ref, share=DRAWDOWN_SHARE):
    """True if the cumulative follow-up mtm pnl reaches <= -share x cap_ref at any week (cap_ref <= 0: False)."""
    c = np.cumsum(np.asarray(m_follow, dtype=float))
    return bool(cap_ref > 0 and len(c) and c.min() <= -share * cap_ref)


def wilcoxon_p(x):
    """Two-sided Wilcoxon signed-rank p of finite values (zeros dropped); NaN with fewer than 5 non-zero values."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x) & (x != 0)]
    if len(x) < 5:
        return NAN
    return float(stats.wilcoxon(x).pvalue)


# ------------------------------------------------------------------------------------------------ T3 information
def hour_labels(ts, d, size, h0, n_hours):
    """Per hour [h0 + k h, h0 + (k + 1) h), k = 0..n_hours-1: sign of the summed d x size of the fills in it
    (1 buy, -1 sell, 0 none)."""
    ts = np.asarray(ts, dtype=np.int64)
    k = (ts - h0) // HOUR
    ok = (k >= 0) & (k < n_hours)
    net = np.zeros(n_hours)
    np.add.at(net, k[ok].astype(int), (np.asarray(d, dtype=float) * np.asarray(size, dtype=float))[ok])
    return np.sign(net).astype(int)


def prejump(ts, sym, d, size, jumps):
    """Per fill: numerator d x size x sum of r_J over the jumps J of its symbol with ts + 1 h <= t_J <= ts + 6 h
    (t_J the jump bar's open), and the count of correctly signed (fill, jump) pairs (d r_J > 0).
    jumps: {symbol: (sorted t_J array, r_J array)}."""
    ts = np.asarray(ts, dtype=np.int64)
    sym = np.asarray(sym)
    d = np.asarray(d, dtype=float)
    size = np.asarray(size, dtype=float)
    num = np.zeros(len(ts))
    good = np.zeros(len(ts))
    for s, (tj, rj) in jumps.items():
        m = sym == s
        if not m.any() or len(tj) == 0:
            continue
        tj = np.asarray(tj, dtype=np.int64)
        rj = np.asarray(rj, dtype=float)
        cr = np.concatenate([[0.0], np.cumsum(rj)])
        cp = np.concatenate([[0], np.cumsum(rj > 0)])
        cn = np.concatenate([[0], np.cumsum(rj < 0)])
        lo = np.searchsorted(tj, ts[m] + JUMP_LO, side="left")
        hi = np.searchsorted(tj, ts[m] + JUMP_HI, side="right")
        num[m] = d[m] * size[m] * (cr[hi] - cr[lo])
        good[m] = np.where(d[m] > 0, cp[hi] - cp[lo], np.where(d[m] < 0, cn[hi] - cn[lo], 0))
    return num, good


def circular_shift(ts, w0, w1, u):
    """Fill times moved by a circular offset u inside the window [w0, w1)."""
    L = np.asarray(w1, dtype=np.int64) - np.asarray(w0, dtype=np.int64)
    return np.asarray(w0, dtype=np.int64) + np.mod(np.asarray(ts, dtype=np.int64) - w0 + np.asarray(u, dtype=np.int64), L)


def logloss(y_idx, P, weight=None):
    """Mean multiclass log-loss of class indices y_idx under probability rows P (clipped at 1e-15)."""
    P = np.asarray(P, dtype=float)
    p = np.clip(P[np.arange(len(P)), np.asarray(y_idx, dtype=int)], 1e-15, 1.0)
    return float(-np.average(np.log(p), weights=weight))


def logloss_skill(y_idx, P, prior):
    """1 - log-loss(P) / log-loss(class-frequency model `prior`)."""
    base = logloss(y_idx, np.tile(np.asarray(prior, dtype=float), (len(y_idx), 1)))
    return 1.0 - logloss(y_idx, P) / base


def auc(score, positive):
    """Mann-Whitney AUC of `score` for positive against negative rows (ties count one half); NaN if a class is empty."""
    score = np.asarray(score, dtype=float)
    pos = np.asarray(positive, dtype=bool)
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return NAN
    rk = stats.rankdata(score)
    return float((rk[pos].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def hour_features(bar_close):
    """(sin, cos) of the UTC hour of day of a bar close."""
    h = (np.asarray(bar_close, dtype=np.int64) // HOUR) % 24
    return np.sin(2 * np.pi * h / 24.0), np.cos(2 * np.pi * h / 24.0)


# ------------------------------------------------------------------------------------------------ T4 policy
def exposure_class(E):
    """1 long, 0 flat, -1 short."""
    return np.sign(np.asarray(E, dtype=float)).astype(int)


def model_proba(model, X):
    """Class probabilities of a saved multinomial logistic model {mean, scale, coef, intercept} (softmax)."""
    z = (np.asarray(X, dtype=float) - np.asarray(model["mean"])) / np.asarray(model["scale"])
    a = z @ np.asarray(model["coef"]).T + np.asarray(model["intercept"])
    a = a - a.max(axis=1, keepdims=True)
    e = np.exp(a)
    return e / e.sum(axis=1, keepdims=True)


def policy_signal(model, X):
    """Position P(long | s) - P(short | s) per row; 0 where a feature is missing."""
    X = np.asarray(X, dtype=float)
    ok = np.isfinite(X).all(axis=1)
    out = np.zeros(len(X))
    if ok.any():
        P = model_proba(model, X[ok])
        cl = list(model["classes"])
        out[ok] = P[:, cl.index(1)] - P[:, cl.index(-1)]
    return out
