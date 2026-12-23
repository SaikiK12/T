"""Break model for a dated venue rule change (STEPDECAY, R923, M1307) and the step-versus-decay forward rule (M1308).

Interrupted time series on a daily series y_d:
    y_d = a + b tau_d + c P_d + d (tau_d - tau_E) P_d + e_d,   P_d = 1[day >= E],   tau in days
with Newey-West (Bartlett) errors. `c` is the level shift at the event, `b` the pre-event slope per day, `b + d` the
post-event slope. A trailing-window series gets a "donut": the days whose window straddles the event are left out of
the fit (E .. E + donut - 1). The placebo fits the same model at every other date far enough from the event.

The forward rule compares two forecasts of a book's forward net from its post-event level N_post: the step model
(the level holds: share 1) and an exponential decay with a given half-life (share = mean of exp(-lambda t) over the
forward days over the same mean over the post-event days). PASS when the forward net is at least the midpoint.

Pure functions only (tests/test_x_stepdecay.py). Paper research; nothing here places an order or reads a key.
"""
import math

import numpy as np

DAYS_PER_MONTH = 30.4375


def nw_ols(y, X, lag):
    """OLS coefficients and Newey-West (Bartlett kernel, `lag` row lags) covariance."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    xtx_inv = np.linalg.inv(X.T @ X)
    b = xtx_inv @ (X.T @ y)
    u = X * (y - X @ b)[:, None]
    s = u.T @ u
    for j in range(1, int(lag) + 1):
        if j >= len(y):
            break
        g = u[j:].T @ u[:-j]
        s += (1.0 - j / (lag + 1.0)) * (g + g.T)
    return b, xtx_inv @ s @ xtx_inv


def its_fit(y, day, e_day, lag=21, donut=0):
    """Fit the break model; `day` is an integer day index (any origin), `e_day` the event's day index.
    Returns a dict with the coefficients, their NW SEs and t, the post-event slope and the sample sizes."""
    y = np.asarray(y, float)
    day = np.asarray(day, np.int64)
    keep = np.isfinite(y) & ~((day >= e_day) & (day < e_day + donut))
    y, day = y[keep], day[keep]
    tau = (day - day[0]).astype(float)
    tau_e = float(e_day - day[0])
    p = (day >= e_day).astype(float)
    X = np.column_stack([np.ones(len(y)), tau, p, (tau - tau_e) * p])
    b, V = nw_ols(y, X, lag)
    se = np.sqrt(np.maximum(np.diag(V), 0.0))
    g = np.array([0.0, 1.0, 0.0, 1.0])
    se_post = float(math.sqrt(max(g @ V @ g, 0.0)))
    t = lambda x, s: float(x / s) if s > 0 else float("nan")
    return {"a": float(b[0]), "b": float(b[1]), "c": float(b[2]), "d": float(b[3]),
            "se_b": float(se[1]), "se_c": float(se[2]), "se_d": float(se[3]),
            "t_b": t(b[1], se[1]), "t_c": t(b[2], se[2]), "t_d": t(b[3], se[3]),
            "post_slope": float(b[1] + b[3]), "se_post": se_post, "t_post": t(b[1] + b[3], se_post),
            "n": int(len(y)), "n_pre": int((p == 0).sum()), "n_post": int((p == 1).sum())}


def fall_parts(fit, day_from, day_to, e_day):
    """Decompose the fitted fall of y from `day_from` to `day_to` (positive = y fell) into the pre-event trend
    extrapolated over the whole span (-b x span), the level shift (-c) and the slope change (-d x days after E)."""
    span = float(day_to - day_from)
    pre = -fit["b"] * span
    step = -fit["c"]
    slope = -fit["d"] * float(max(day_to - e_day, 0))
    tot = pre + step + slope
    return {"span_days": span, "pre_trend": pre, "level_shift": step, "slope_change": slope, "fitted_fall": tot,
            "step_share_of_fitted_fall": (step / tot) if tot != 0 else float("nan")}


def placebo(y, day, e_day, lag=21, donut=0, min_gap=30, min_side=30):
    """The break model at every other date E' with |E' - E| >= min_gap and >= min_side fitted days on each side.
    Returns the event fit, the placebo shifts, the one-sided p (share of shifts at least as negative as the event's,
    the event included) and the event's rank from the most negative."""
    y = np.asarray(y, float)
    day = np.asarray(day, np.int64)
    ok = np.isfinite(y)
    ev = its_fit(y, day, e_day, lag, donut)
    cs = []
    for e2 in day[ok]:
        if abs(int(e2) - int(e_day)) < min_gap:
            continue
        n_pre = int((ok & (day < e2)).sum())
        n_post = int((ok & (day >= e2 + donut)).sum())
        if n_pre < min_side or n_post < min_side:
            continue
        cs.append((int(e2), its_fit(y, day, int(e2), lag, donut)["c"]))
    c = np.array([x[1] for x in cs], float)
    p = float((1 + (c <= ev["c"]).sum()) / (1 + len(c)))
    rank = int(1 + (c < ev["c"]).sum())
    return {"event": ev, "placebo": cs, "n_placebo": int(len(c)), "p_one_sided": p, "rank_most_negative": rank}


def calibrated_t(fit, se_cal=None):
    """t of b, c and d: Newey-West when se_cal is None, else coefficient / se_cal[name] (the Monte Carlo SD of the
    coefficient under the series' own AR(1) noise without a break, ar1_power)."""
    if se_cal is None:
        return {k: fit[f"t_{k}"] for k in ("b", "c", "d")}
    return {k: (fit[k] / se_cal[k] if se_cal[k] > 0 else float("nan")) for k in ("b", "c", "d")}


def classify(fit, p_placebo, fall, p_max=0.10, se_cal=None):
    """'Mainly a step' (STEP) when all hold: (i) c < 0 with t <= -2; (ii) the level shift is larger than the
    pre-event trend extrapolated over January-September (fall_parts' level_shift > pre_trend); (iii) the post-event
    slope is not significantly more negative than the pre-event slope (t of d > -2); (iv) placebo p <= p_max.
    Otherwise STEP_UP (c > 0 with t >= 2), SMOOTH (b < 0 with t <= -2), or NONE. t from calibrated_t."""
    t = calibrated_t(fit, se_cal)
    if (fit["c"] < 0 and t["c"] <= -2.0 and fall["level_shift"] > fall["pre_trend"] and t["d"] > -2.0
            and p_placebo <= p_max):
        return "STEP"
    if fit["c"] > 0 and t["c"] >= 2.0:
        return "STEP_UP"
    if fit["b"] < 0 and t["b"] <= -2.0:
        return "SMOOTH"
    return "NONE"


def t1_verdict(s1, s2, hl):
    """T1 (decisive at gate 0): STEP_FORMULA when the gap (S1) and the premium (S2) are both STEP and the HL control
    is not; STEP_MARKET when both are STEP and the HL control also is; STEP_GAP_ONLY when only S1 is; NOT_STEP
    otherwise (the half-life model stands)."""
    if s1 == "STEP" and s2 == "STEP":
        return "STEP_MARKET" if hl == "STEP" else "STEP_FORMULA"
    if s1 == "STEP":
        return "STEP_GAP_ONLY"
    return "NOT_STEP"


def decay_share(post_days, fwd_days, half_life_days):
    """Forward mean over post-event mean of exp(-lambda t), lambda = ln 2 / half-life (origin-free)."""
    lam = math.log(2.0) / float(half_life_days)
    post = np.asarray(post_days, float)
    fwd = np.asarray(fwd_days, float)
    o = post.min()
    return float(np.exp(-lam * (fwd - o)).mean() / np.exp(-lam * (post - o)).mean())


def t2_threshold(s_decay, s_step=1.0):
    """Share of the post-event level that separates the step forecast from the decay forecast (their midpoint)."""
    return 0.5 * (float(s_step) + float(s_decay))


def t2_decide(n_fwd, n_post, s_decay, s_step=1.0):
    """T2 (decisive forward, 14 bp per leg): PASS when the forward net >= the midpoint share x the post-event level;
    UNDECIDABLE when the post-event level is not positive (both forecasts are then <= 0)."""
    if not (n_post > 0):
        return "UNDECIDABLE"
    return "PASS" if n_fwd >= t2_threshold(s_decay, s_step) * n_post else "FAIL"


def monthly_half_life(values):
    """OLS of ln(value) on the month index over months with value > 0: lambda per month, its SE, the half-life in
    months (None when lambda <= 0) and the number of non-positive months left out."""
    v = np.asarray(values, float)
    m = np.arange(len(v), dtype=float)
    keep = v > 0
    x, y = m[keep], np.log(v[keep])
    if len(x) < 3:
        return {"months": int(len(v)), "nonpositive": int((~keep).sum()), "lambda": float("nan"), "se": float("nan"),
                "half_life_months": None}
    X = np.column_stack([np.ones(len(x)), x])
    b, res, _, _ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = float(e @ e) / (len(x) - 2)
    se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    lam = -float(b[1])
    return {"months": int(len(v)), "nonpositive": int((~keep).sum()), "lambda": lam, "se": se,
            "half_life_months": (math.log(2.0) / lam) if lam > 0 else None}


def ar1_power(phi, sigma, n, e_idx, donut=0, lag=21, sims=200, seed=20261223, effect=None):
    """Monte Carlo of the break model on AR(1) noise (no break): the SD of the estimated level shift across draws
    (its true SE), the median NW SE, and the false-STEP rate of t_c <= -2. MDE80 = 2.84 x the true SE."""
    rng = np.random.default_rng(seed)
    day = np.arange(n)
    est, ses, hits = {"b": [], "c": [], "d": []}, [], 0
    for _ in range(sims):
        e = np.empty(n)
        e[0] = rng.normal(0, sigma / math.sqrt(max(1 - phi ** 2, 1e-6)))
        z = rng.normal(0, sigma, n)
        for i in range(1, n):
            e[i] = phi * e[i - 1] + z[i]
        f = its_fit(e, day, e_idx, lag, donut)
        for k in est:
            est[k].append(f[k])
        ses.append(f["se_c"])
        hits += f["t_c"] <= -2.0
    sd = float(np.std(est["c"]))
    return {"phi": float(phi), "sigma": float(sigma), "n": int(n), "sims": int(sims), "true_se_c": sd,
            "true_se_b": float(np.std(est["b"])), "true_se_d": float(np.std(est["d"])),
            "median_nw_se_c": float(np.median(ses)), "false_t_le_minus2": hits / sims, "mde80": 2.84 * sd}
