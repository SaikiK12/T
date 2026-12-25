"""x_carrylife_v1 (R943): pure functions of the carry's birth-death model (CARRY_KHL's paying coins).

A lane module (UNIT_RULES section 3: new helpers go in a new module, never appended to a shared one). The runner
(scripts/run_x_carrylife.py) reads the data and runs R275's book; everything here is arithmetic on arrays, and
tests/test_carrylife.py holds a hand-computed case for each money, sign or counting rule.

Units
- Time: int64 ms UTC. Weeks start Monday 00:00 UTC. Age: weeks (or months of 30.4375 days) since the coin's Kraken
  listing, measured at the week's start.
- Gap D: bp/day of notional, 1e4 x 24 x (Kraken hourly rate - Hyperliquid hourly rate), averaged over the week's
  matched settled hours. Signed D = s x D, s = +1 when R275's rule shorts Kraken (Kraken's trailing 14-day funding
  above Hyperliquid's) and -1 when it is long Kraken, so signed D > 0 is what the rule earns.
- Book net: R275's rule per unit of book capital (2 legs x K slots), bp/day: (gross - cost x legs) / (2 K) x 1e4,
  gross a fraction of one leg's notional, cost per leg-side a fraction of notional (7 / 14 / 21 bp at 1x / 2x / 3x).
  A coin's weekly contribution is the sum of its daily net over the week's 7 days divided by 7 (bp/day of book
  capital), so the book's weekly income is the sum of its coins' contributions.
"""
from __future__ import annotations

import math

import numpy as np

DAY = 86_400_000
H = 3_600_000
WEEK = 7 * DAY
MONTH_DAYS = 30.4375
EDGES_M = (3.0, 6.0, 12.0, 24.0)                 # age buckets in months: 0-3, 3-6, 6-12, 12-24, 24+
BUCKETS = ("0-3", "3-6", "6-12", "12-24", "24+")
COSTS = {"1x": 7e-4, "2x": 14e-4, "3x": 21e-4}   # per leg-side, fraction of notional (R275, R508)
CASH_BP = 1.13                                   # 3-month T-bill, bp/day (docs/reviews/yields_20261203.md)
DEATH_WEEKS = 4                                  # a death: 4 consecutive weeks not held after a held week


# ---------------------------------------------------------------- calendar and age
def monday_on_or_after(t_ms):
    """The first Monday 00:00 UTC at or after t_ms (1970-01-01 was a Thursday: weekday = (days + 3) % 7)."""
    t_ms = int(t_ms)
    d = -(-t_ms // DAY)                                   # ceil to a day boundary
    wd = (d + 3) % 7                                      # 0 = Monday
    return int((d + (7 - wd) % 7) * DAY)


def week_starts(first_ms, cut_ms):
    """Monday starts of the full weeks [s, s + 7 d) with s >= the first Monday at or after first_ms and s + 7 d <=
    cut_ms."""
    s = monday_on_or_after(first_ms)
    n = max(0, (int(cut_ms) - s) // WEEK)
    return s + np.arange(n, dtype=np.int64) * WEEK


def age_weeks(t_ms, listed_ms):
    return (np.asarray(t_ms, np.float64) - np.asarray(listed_ms, np.float64)) / WEEK


def age_months(t_ms, listed_ms):
    return (np.asarray(t_ms, np.float64) - np.asarray(listed_ms, np.float64)) / DAY / MONTH_DAYS


def bucket(age_m):
    """Age bucket index 0..4 (0-3, 3-6, 6-12, 12-24, 24+ months); -1 before the listing or when unknown."""
    a = np.asarray(age_m, np.float64)
    b = np.searchsorted(np.asarray(EDGES_M), a, side="right")
    return np.where(np.isfinite(a) & (a >= 0), b, -1).astype(int)


def log_age(age_w):
    """log(1 + age in weeks): defined in the listing week."""
    return np.log1p(np.maximum(np.asarray(age_w, np.float64), 0.0))


# ---------------------------------------------------------------- the gap
def side_from_trailing(fk14, fh14):
    """R275's side from the trailing 14-day funding sums: +1 short Kraken (Kraken paid more), -1 long Kraken, 0 tie,
    NaN when either sum is missing."""
    fk, fh = np.asarray(fk14, np.float64), np.asarray(fh14, np.float64)
    s = np.sign(fk - fh)
    return np.where(np.isfinite(fk) & np.isfinite(fh), s, np.nan)


def weekly_gap(hour_ms, rk, rh, weeks, min_hours=84):
    """Per week (Monday starts `weeks`): mean of 1e4 x 24 x (rk - rh) over matched hours whose start lies in
    [s, s + 7 d), in bp/day; NaN when fewer than `min_hours` matched hours."""
    h = np.asarray(hour_ms, np.int64)
    d = 1e4 * 24.0 * (np.asarray(rk, np.float64) - np.asarray(rh, np.float64))
    w = np.asarray(weeks, np.int64)
    i = np.searchsorted(w, h, side="right") - 1
    ok = (i >= 0) & (h < w[i.clip(0)] + WEEK) & np.isfinite(d)
    s = np.bincount(i[ok], weights=d[ok], minlength=len(w))
    n = np.bincount(i[ok], minlength=len(w))
    out = np.full(len(w), np.nan)
    keep = n >= min_hours
    out[keep] = s[keep] / n[keep]
    return out


def trailing_mean(x, k=4):
    """Mean of x[w - k + 1 .. w] over present (finite) values, per row of a coins x weeks array; NaN when none."""
    x = np.asarray(x, np.float64)
    out = np.full(x.shape, np.nan)
    for w in range(x.shape[1]):
        v = x[:, max(0, w - k + 1):w + 1]
        n = np.isfinite(v).sum(axis=1)
        s = np.nansum(v, axis=1)
        out[:, w] = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    return out


# ---------------------------------------------------------------- the book per coin
def coin_day_net(trades, keys, day0, n_rows, k, cost):
    """Per coin and book day: net in bp/day of book capital, and held (open over the interval d -> d + 1).

    trades: R926-style dicts {coin, entry_day, exit_day, gross} where `gross` lists the trade's daily gross (a fraction
    of one leg's notional) for the intervals entry_day .. exit_day - 1. Legs: 2 on the entry day, 2 on the exit day;
    a trade still open at the end pays its 2 closing legs on the last row (lab.xfund.replay). Days are book day
    indices; row r is day day0 + r."""
    idx = {c: i for i, c in enumerate(keys)}
    gross = np.zeros((len(keys), n_rows))
    legs = np.zeros((len(keys), n_rows))
    held = np.zeros((len(keys), n_rows), bool)
    for t in trades:
        c, e = idx[t["coin"]], int(t["entry_day"]) - day0
        g = np.asarray(t["gross"], np.float64)
        gross[c, e:e + len(g)] += g
        held[c, e:e + len(g)] = True
        legs[c, e] += 2.0
        x = t.get("exit_day")
        legs[c, (int(x) - day0) if x is not None else n_rows - 1] += 2.0
    return (gross - cost * legs) / (2.0 * k) * 1e4, held


def weekly_sum(x, day_ms, weeks):
    """Per row of a coins x days array: the sum over the days whose start lies in [s, s + 7 d) of each week."""
    x = np.asarray(x, np.float64)
    dm = np.asarray(day_ms, np.int64)
    w = np.asarray(weeks, np.int64)
    i = np.searchsorted(w, dm, side="right") - 1
    ok = (i >= 0) & (dm < w[i.clip(0)] + WEEK)
    out = np.zeros((x.shape[0], len(w)))
    for j in np.flatnonzero(ok):
        out[:, i[j]] += x[:, j]
    return out


def weekly_contribution(net_days, day_ms, weeks):
    """A coin's weekly contribution: the sum of its daily net (bp/day of book capital) over the week / 7."""
    return weekly_sum(net_days, day_ms, weeks) / 7.0


def held_weekly(held_days, day_ms, weeks):
    """Held in a week: open over at least one of the week's book intervals."""
    return weekly_sum(np.asarray(held_days, np.float64), day_ms, weeks) > 0


# ---------------------------------------------------------------- births and deaths
def death_outcome(held, in_universe=None, k=DEATH_WEEKS):
    """Per held coin-week w: 1.0 if the coin dies after w, 0.0 if it is held again within w + 1 .. w + k, NaN when
    not held at w or when the outcome is censored (fewer than k weeks observed after w and no held week among them).
    A death is either k consecutive weeks not held (gap death, type 1) or leaving the universe (a venue's last row,
    type 2) within w + 1 .. w + k before any held week. Returns (y, type) with type 0 where y is not 1."""
    held = np.asarray(held, bool)
    C, W = held.shape
    inu = np.ones_like(held) if in_universe is None else np.asarray(in_universe, bool)
    y = np.full((C, W), np.nan)
    typ = np.zeros((C, W), int)
    for c in range(C):
        for w in np.flatnonzero(held[c]):
            fate = "open"                                 # open: no held week and no exit seen yet
            for v in range(w + 1, min(W, w + k + 1)):
                if held[c, v]:
                    fate = "held_again"
                    break
                if not inu[c, v]:
                    fate = "venue_exit"
                    break
            if fate == "held_again":
                y[c, w] = 0.0
            elif fate == "venue_exit":
                y[c, w], typ[c, w] = 1.0, 2
            elif w + k <= W - 1:                          # all k later weeks observed and not held: gap death
                y[c, w], typ[c, w] = 1.0, 1
    return y, typ


def births(held, new_listing):
    """(first held week index or -1, birth event) per coin. Only a coin listed on Kraken after the panel's start
    counts a birth; a coin present at the start is a left-censored birth with delayed entry (no event)."""
    held = np.asarray(held, bool)
    first = np.array([int(np.flatnonzero(r)[0]) if r.any() else -1 for r in held])
    return first, (first >= 0) & np.asarray(new_listing, bool)


def revivals(held, k=DEATH_WEEKS):
    """Held weeks that follow at least k consecutive weeks not held after an earlier held week (a dead gap
    reopening), per coin."""
    held = np.asarray(held, bool)
    out = np.zeros(held.shape[0], int)
    for c in range(held.shape[0]):
        hw = np.flatnonzero(held[c])
        out[c] = int((np.diff(hw) > k).sum()) if len(hw) > 1 else 0
    return out


# ---------------------------------------------------------------- the age profile
def profile(bkt, held, contrib, mask=None, nb=len(BUCKETS)):
    """Per age bucket over coin-weeks (mask): coin-weeks n, held share q, mean contribution when held g (bp/day of
    book capital per held coin-week), unconditional mean contribution pi, and the bucket's share of the income."""
    b = np.asarray(bkt).ravel()
    h = np.asarray(held, bool).ravel()
    x = np.asarray(contrib, np.float64).ravel()
    m = (b >= 0) & np.isfinite(x) if mask is None else np.asarray(mask, bool).ravel() & (b >= 0) & np.isfinite(x)
    tot = float(x[m].sum())
    out = []
    for j in range(nb):
        s = m & (b == j)
        n, nh = int(s.sum()), int((s & h).sum())
        out.append({"bucket": BUCKETS[j], "coin_weeks": n, "held_weeks": nh,
                    "q": nh / n if n else float("nan"),
                    "g": float(x[s & h].mean()) if nh else float("nan"),
                    "pi": float(x[s].mean()) if n else float("nan"),
                    "income_share": float(x[s].sum()) / tot if tot != 0 else float("nan")})
    return out


def project(ages_m, q, g, s_star, births_per_month, months, half_life=None, lag_months=0.0):
    """Slot-aware renewal projection of the book's income, bp/day of book capital, months h = 1..months.

    The book stays full (R508, R923, R926: 20 slots held every day), so its income is s_star (coins held per week)
    times the mean contribution of a held coin, the coins weighted by their held share: P_h = s_star x
    sum_i q(b_i) g(b_i) / sum_i q(b_i), over the coins alive at the origin (ages ages_m + h - 0.5) and the expected
    births (births_per_month in each month j <= h, age h - j + 0.5). With half_life (months), the level also decays
    by 2^(-(h - 0.5 + lag_months) / half_life), lag_months being the estimation window's centre before the origin.
    Buckets whose q or g is NaN carry no weight."""
    q, g = np.asarray(q, np.float64), np.asarray(g, np.float64)
    ok = np.isfinite(q) & np.isfinite(g)
    qq, gg = np.where(ok, q, 0.0), np.where(ok, g, 0.0)
    a0 = np.asarray(ages_m, np.float64)
    out = []
    for h in range(1, months + 1):
        b = bucket(a0 + h - 0.5)
        b = b[b >= 0]
        w = qq[b].sum()
        wg = (qq[b] * gg[b]).sum()
        if births_per_month > 0:
            bb = bucket(h - np.arange(1, h + 1) + 0.5)
            w += births_per_month * qq[bb].sum()
            wg += births_per_month * (qq[bb] * gg[bb]).sum()
        p = s_star * wg / w if w > 0 else 0.0
        if half_life:
            p *= 2.0 ** (-(h - 0.5 + lag_months) / half_life)
        out.append(float(p))
    return np.array(out)


def kill_states(p, hurdle=CASH_BP, watch_mult=2.0, consecutive=2):
    """Monthly kill states from projected incomes p (bp/day at 2x): KILL once p < hurdle for `consecutive`
    consecutive months (sticky), WATCH when p < watch_mult x hurdle, OK otherwise; NO_DATA for a NaN (which breaks
    a run)."""
    out, run, killed = [], 0, False
    for x in np.asarray(p, np.float64):
        if killed:
            out.append("KILL")
            continue
        if not np.isfinite(x):
            out.append("NO_DATA")
            run = 0
            continue
        run = run + 1 if x < hurdle else 0
        if run >= consecutive:
            killed = True
            out.append("KILL")
        elif x < watch_mult * hurdle:
            out.append("WATCH")
        else:
            out.append("OK")
    return out


def months_until(states, target="KILL"):
    """1-based index of the first month in `states` equal to target (or, for WATCH, WATCH or KILL); None if never."""
    hit = ("WATCH", "KILL") if target == "WATCH" else (target,)
    for i, s in enumerate(states):
        if s in hit:
            return i + 1
    return None


# ---------------------------------------------------------------- the hazard
def standardize(train, test):
    """Fill NaN with the train column median, then centre and scale by the train mean and sd (sd 0 -> 1)."""
    tr, te = np.array(train, np.float64), np.array(test, np.float64)
    med = np.nanmedian(tr, axis=0) if tr.size else np.zeros(tr.shape[1])
    med = np.where(np.isfinite(med), med, 0.0)
    for X in (tr, te):
        r, c = np.where(~np.isfinite(X))
        X[r, c] = med[c]
    mu, sd = tr.mean(axis=0), tr.std(axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    return (tr - mu) / sd, (te - mu) / sd


def logit_fit(X, y, lam=1.0, iters=100, tol=1e-10):
    """Ridge logistic regression by Newton steps; X without the intercept (added here, unpenalized). Returns beta
    with the intercept first."""
    X = np.c_[np.ones(len(X)), np.asarray(X, np.float64)]
    y = np.asarray(y, np.float64)
    pen = np.full(X.shape[1], float(lam))
    pen[0] = 0.0
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        grad = X.T @ (y - p) - pen * b
        Hs = (X * (p * (1 - p))[:, None]).T @ X + np.diag(pen)
        step = np.linalg.solve(Hs, grad)
        b += step
        if np.max(np.abs(step)) < tol:
            break
    return b


def logit_predict(X, b):
    X = np.c_[np.ones(len(X)), np.asarray(X, np.float64)]
    return 1.0 / (1.0 + np.exp(-(X @ np.asarray(b, np.float64))))


def auc(y, p):
    """Area under the ROC curve (Mann-Whitney, average ranks for ties); NaN without both classes."""
    y, p = np.asarray(y, np.float64), np.asarray(p, np.float64)
    n1, n0 = int((y == 1).sum()), int((y == 0).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(p, kind="mergesort")
    ranks = np.empty(len(p))
    ps = p[order]
    i = 0
    while i < len(ps):
        j = i
        while j + 1 < len(ps) and ps[j + 1] == ps[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def brier(y, p):
    y, p = np.asarray(y, np.float64), np.asarray(p, np.float64)
    return float(np.mean((p - y) ** 2)) if len(y) else float("nan")


def block_draws(groups, B, seed):
    """B bootstrap draws of row indices, resampling whole groups (weeks) with replacement."""
    g = np.asarray(groups)
    uniq = np.unique(g)
    rows = {u: np.flatnonzero(g == u) for u in uniq}
    rng = np.random.default_rng(seed)
    for _ in range(B):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        yield np.concatenate([rows[u] for u in pick])


# ---------------------------------------------------------------- the age slope (T1)
def demean(x, groups):
    """x minus its group mean (one-way fixed effect)."""
    x = np.asarray(x, np.float64)
    g = np.asarray(groups)
    _, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x)
    n = np.bincount(inv)
    return x - (s / n)[inv]


def _cluster_meat(Xe, groups):
    _, inv = np.unique(np.asarray(groups), return_inverse=True)
    G = inv.max() + 1
    S = np.zeros((G, Xe.shape[1]))
    np.add.at(S, inv, Xe)
    return S.T @ S, G


def twoway_fe_slope(y, x, week, coin):
    """OLS of y on x (one column or several) with week fixed effects (demeaning), standard errors clustered two ways
    by week and coin (Cameron-Gelbach-Miller: V_week + V_coin - V_cell, each with the G / (G - 1) factor; a coin-week
    is its own cell). Returns dict beta, se, t, n, weeks, coins (arrays for several columns)."""
    y = demean(y, week)
    X = np.asarray(x, np.float64)
    X = X[:, None] if X.ndim == 1 else X
    X = np.column_stack([demean(X[:, j], week) for j in range(X.shape[1])])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    Xe = X * e[:, None]
    V = np.zeros((X.shape[1], X.shape[1]))
    Gs = {}
    for name, grp, sign in (("week", week, 1.0), ("coin", coin, 1.0),
                            ("cell", np.char.add(np.asarray(week).astype(str), np.char.add("|", np.asarray(coin).astype(str))), -1.0)):
        M, G = _cluster_meat(Xe, grp)
        Gs[name] = int(G)
        V += sign * (G / (G - 1.0) if G > 1 else 1.0) * (XtX_inv @ M @ XtX_inv)
    d = np.diag(V)
    se = np.sqrt(np.where(d > 0, d, np.nan))
    return {"beta": b, "se": se, "t": b / se, "n": int(len(y)), "weeks": Gs["week"], "coins": Gs["coin"]}


def holm(pvals, alpha=0.05):
    """Holm step-down: (reject flags, adjusted p) in the input order."""
    p = np.asarray(pvals, np.float64)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * p[i]))
        adj[i] = run
    return adj <= alpha, adj


def norm_sf(z):
    """Upper tail of the standard normal."""
    return 0.5 * math.erfc(z / math.sqrt(2.0))
