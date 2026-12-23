"""R930 x_revtop_v1 T2 and T3 (REV-READ 2026-12-23): cloning GMX v2 top traders against a closed rule library, and
running each clone at retail costs.

The lane's frozen PREREG (experiments/x_revtop_v1/PREREG.md, sections T2 and T3) fixes every constant here. All
functions are pure; the runner (scripts/run_x_revtop.py) reads rows with bounds before 2026-10-01 and passes arrays in.

Time convention. A global hour grid g0 + i * 3600 holds bar starts. Bar i closes at its hour end g0 + (i + 1) * 3600.
A signal at index i uses bars 0..i only (closed by the hour end). The exposure at index i is the state after the last
position change at or before the hour end.
"""
import math

import numpy as np
import pandas as pd
from scipy import stats

HOUR = 3600
DAY = 86400
WEEK = 7 * DAY
RULES = ("TSMOM_1d", "TSMOM_7d", "TSMOM_30d", "MR_1h", "MR_1d", "CARRY", "BASIS", "BREAKOUT_20d", "CASCADE_FADE",
         "LISTING_SHORT")
FAMILY = {"TSMOM_1d": "TSMOM", "TSMOM_7d": "TSMOM", "TSMOM_30d": "TSMOM", "MR_1h": "MR", "MR_1d": "MR",
          "CARRY": "CARRY", "BASIS": "BASIS", "BREAKOUT_20d": "BREAKOUT", "CASCADE_FADE": "CASCADE_FADE",
          "LISTING_SHORT": "LISTING"}
SD_WINDOW = 720            # trailing 30 days of hourly bars, ending at the previous bar
BREAK_WINDOW = 480         # prior 20 days of hourly highs and lows
FADE_HOLD = 24             # CASCADE_FADE holds 24 hours from the event bar's close
LISTING_DAYS = 30
MARKET_MIN_SHARE = 0.05    # T2 markets: at least 5% of formation fill volume, at most 5 per trader
MARKET_MAX = 5
A_MIN = 0.30
C_MIN = 0.30
TWO_SIDED_SHARE = 0.20
TWO_SIDED_AR = 0.5
HEDGED_SHARE = 0.50
HEDGED_NET = 0.25
BETA_MIN = 0.80
INCREASE = (2, 3, 8)       # GMX OrderType MarketIncrease, LimitIncrease, StopIncrease
DECREASE = (4, 5, 6)       # MarketDecrease, LimitDecrease, StopLossDecrease
LIQUIDATION = 7
COST_BP = 4.5              # Hyperliquid tier-0 taker, per side, no rebate
TAX = 0.314                # French flat tax on a positive annual gain, no loss refund
LIVRET_A = 0.017           # 1.70%/yr tax-free
CASH_BP_DAY = 1.13
STAKE_BP_DAY = 1.52
T_PASS = 2.0
NW_LAG = 4


def sgn(x):
    """Sign with NaN mapped to 0."""
    x = np.asarray(x, dtype=float)
    return np.where(np.isnan(x), 0.0, np.sign(x))


def _trail(series, n, how):
    r = series.rolling(n, min_periods=n)
    return (r.std(ddof=1) if how == "sd" else r.mean()).shift(1)


def price_signals(close, high=None, low=None):
    """The library's price rules on one hourly bar series (NaN = missing bar; its signal is 0).

    TSMOM_k: sign of the trailing k-hour return. MR_1h: -sign(1 h return) when |r1| > 2 x trailing 30-day sd of r1.
    MR_1d: -sign(24 h return) when |r24| > 1 x trailing 30-day sd of r24. BREAKOUT_20d: +1 after a close above the
    prior 480 h high, -1 after a close below the prior 480 h low, held until the opposite break. CASCADE_FADE: +1 (-1)
    for 24 h after a 1 h return below -3 (above +3) x its trailing 30-day sd (the latest event wins)."""
    c = pd.Series(np.asarray(close, dtype=float))
    hi = pd.Series(np.asarray(close if high is None else high, dtype=float))
    lo = pd.Series(np.asarray(close if low is None else low, dtype=float))
    n = len(c)
    out = {}
    for name, k in (("TSMOM_1d", 24), ("TSMOM_7d", 168), ("TSMOM_30d", 720)):
        out[name] = sgn((c / c.shift(k) - 1.0).values)
    r1 = c / c.shift(1) - 1.0
    sd1 = _trail(r1, SD_WINDOW, "sd")
    out["MR_1h"] = np.where((r1.abs() > 2.0 * sd1).values, -sgn(r1.values), 0.0)
    r24 = c / c.shift(24) - 1.0
    sd24 = _trail(r24, SD_WINDOW, "sd")
    out["MR_1d"] = np.where((r24.abs() > 1.0 * sd24).values, -sgn(r24.values), 0.0)
    ph = hi.rolling(BREAK_WINDOW, min_periods=BREAK_WINDOW).max().shift(1)
    pl = lo.rolling(BREAK_WINDOW, min_periods=BREAK_WINDOW).min().shift(1)
    ev = np.where((c > ph).values, 1.0, np.where((c < pl).values, -1.0, np.nan))
    out["BREAKOUT_20d"] = pd.Series(ev).ffill().fillna(0.0).values
    fade = np.where((r1 < -3.0 * sd1).values, 1.0, np.where((r1 > 3.0 * sd1).values, -1.0, 0.0))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(fade != 0, pos, -10 ** 9))
    held = fade[np.clip(last, 0, None)]
    out["CASCADE_FADE"] = np.where((pos - last) < FADE_HOLD, held, 0.0)
    miss = c.isna().values
    for k in out:
        out[k] = np.where(miss, 0.0, out[k])
    return out


def carry_signal(rate, settle, grid_end):
    """CARRY: -sign(mean hourly funding rate over the trailing 24 h); a rate counts once settled (settle <= hour end).

    rate[i] is the per-hour rate of the hour starting at bar i, settle[i] its settlement time (s); grid_end[i] the
    hour end of bar i. 0 when no settled rate is in the window."""
    rate = np.asarray(rate, dtype=float)
    settle = np.asarray(settle, dtype=float)
    n = len(rate)
    out = np.zeros(n)
    for i in range(n):
        lo = max(0, i - 23)
        w = rate[lo:i + 1]
        ok = (~np.isnan(w)) & (settle[lo:i + 1] <= grid_end[i])
        if ok.any():
            out[i] = -np.sign(w[ok].mean())
    return out


def carry_signal_fast(rate, settle, grid_end):
    """Vectorised carry_signal (same result; the known-answer test checks both)."""
    rate = np.asarray(rate, dtype=float)
    settle = np.asarray(settle, dtype=float)
    n = len(rate)
    # rows settled by the hour end of i: settle[j] <= grid_end[i]; a 24-row window i-23..i
    num = np.zeros(n)
    cnt = np.zeros(n)
    for lag in range(24):
        j = np.arange(n) - lag
        okj = j >= 0
        jj = np.where(okj, j, 0)
        good = okj & ~np.isnan(rate[jj]) & (settle[jj] <= grid_end)
        num += np.where(good, rate[jj], 0.0)
        cnt += good
    with np.errstate(invalid="ignore", divide="ignore"):
        m = np.where(cnt > 0, num / np.where(cnt > 0, cnt, 1.0), np.nan)
    return -sgn(m)


def basis_signal(perp_close, spot_close):
    """BASIS (BTC, ETH): -sign(premium - its trailing 30-day mean), premium = perp / spot - 1 at the hour close."""
    p = pd.Series(np.asarray(perp_close, dtype=float) / np.asarray(spot_close, dtype=float) - 1.0)
    m = _trail(p, SD_WINDOW, "mean")
    return -sgn((p - m).values)


def listing_signal(grid_end, listing_ts):
    """LISTING_SHORT: -1 from the market's first GMX trade on disk for 30 days, else 0."""
    g = np.asarray(grid_end, dtype=float)
    return np.where((g >= listing_ts) & (g < listing_ts + LISTING_DAYS * DAY), -1.0, 0.0)


def position_state(ts, size_after, is_long, grid_end):
    """Signed size of one position (USD) at each hour end: the last change at or before it, 0 before any change."""
    ts = np.asarray(ts)
    order = np.argsort(ts, kind="stable")
    ts = ts[order]
    sz = np.asarray(size_after, dtype=float)[order]
    j = np.searchsorted(ts, np.asarray(grid_end), side="right") - 1
    val = np.where(j >= 0, sz[np.clip(j, 0, None)], 0.0)
    return val if is_long else -val


def exposure(pos, markets, grid_end):
    """E (markets x hours, signed USD), gross long and gross short (hours) from one trader's position changes.

    pos: rows with ts, market, collateral_token, is_long, size_after_usd. A position is (market, collateral, side)."""
    E = np.zeros((len(markets), len(grid_end)))
    gl = np.zeros(len(grid_end))
    gs = np.zeros(len(grid_end))
    mi = {m: k for k, m in enumerate(markets)}
    sub = pos[pos.market.isin(markets)]
    for (m, col, lg), g in sub.groupby(["market", "collateral_token", "is_long"], sort=True):
        v = position_state(g.ts.values, g.size_after_usd.values, bool(lg), grid_end)
        E[mi[m]] += v
        if lg:
            gl += v
        else:
            gs -= v
    return E, gl, gs


def fill_direction(order_type, is_long):
    """+1 for a fill that raises long or cuts short exposure (a buy), -1 otherwise; 0 for swaps and liquidations."""
    ot = np.asarray(order_type)
    lg = np.asarray(is_long, dtype=bool)
    inc = np.isin(ot, INCREASE)
    dec = np.isin(ot, DECREASE)
    return np.where(inc, np.where(lg, 1, -1), np.where(dec, np.where(lg, -1, 1), 0))


def two_sided_share(hour_idx, market, d):
    """Share of trading hours (hours with a directional fill) holding both a buy and a sell in one market."""
    f = pd.DataFrame({"h": np.asarray(hour_idx), "m": np.asarray(market), "d": np.asarray(d)})
    f = f[f.d != 0]
    if f.empty:
        return 0.0
    g = f.groupby(["h", "m"]).d.agg(["min", "max"])
    both = (g["min"] < 0) & (g["max"] > 0)
    hours_both = both.groupby(level=0).any()
    return float(hours_both.mean())


def ar1_pooled(E):
    """Pooled AR(1) coefficient of hourly exposure over a trader's markets (per-market demeaned)."""
    num = den = 0.0
    for e in np.atleast_2d(E):
        if len(e) < 3:
            continue
        x, y = e[:-1] - e.mean(), e[1:] - e.mean()
        num += float(x @ y)
        den += float(x @ x)
    return num / den if den > 0 else float("nan")


def hedged_share(gl, gs):
    """Share of exposure hours holding both sides with |net| <= 0.25 x gross."""
    gl = np.asarray(gl, dtype=float)
    gs = np.asarray(gs, dtype=float)
    gross = gl + gs
    exp_h = gross > 0
    if not exp_h.any():
        return 0.0
    ok = (gl > 0) & (gs > 0) & (np.abs(gl - gs) <= HEDGED_NET * gross)
    return float(ok[exp_h].mean())


def beta_score(y):
    """|mean y| over hours with y != 0 (pooled over markets) and its sign."""
    y = np.asarray(y, dtype=float).ravel()
    nz = y[y != 0]
    if not len(nz):
        return 0.0, 0
    m = float(nz.mean())
    return abs(m), int(np.sign(m))


def agreement_coverage(y, s):
    """Agreement A = sum(y s) / sum|y s| and coverage C = share of exposure hours (y != 0) with s != 0."""
    y = np.asarray(y, dtype=float).ravel()
    s = np.asarray(s, dtype=float).ravel()
    ys = y * s
    den = np.abs(ys).sum()
    a = float(ys.sum() / den) if den > 0 else 0.0
    ex = y != 0
    c = float((s[ex] != 0).mean()) if ex.any() else 0.0
    return a, c


def ols_fit(y, X):
    """OLS of y on X plus an intercept (least squares, rank-safe): coefficients and in-sample R2."""
    y = np.asarray(y, dtype=float)
    Z = np.column_stack([np.ones(len(y)), np.asarray(X, dtype=float)])
    b, *_ = np.linalg.lstsq(Z, y, rcond=None)
    sst = float(((y - y.mean()) ** 2).sum())
    sse = float(((y - Z @ b) ** 2).sum())
    return b, (1.0 - sse / sst) if sst > 0 else float("nan")


def oos_r2(b, y, X):
    """1 - SSE/SST of fixed coefficients on new rows (SST around the new rows' mean)."""
    y = np.asarray(y, dtype=float)
    Z = np.column_stack([np.ones(len(y)), np.asarray(X, dtype=float)])
    sst = float(((y - y.mean()) ** 2).sum())
    sse = float(((y - Z @ b) ** 2).sum())
    return (1.0 - sse / sst) if sst > 0 else float("nan")


def classify(two_share, ar1, hedge_share, rule_ac, beta_abs, beta_sign):
    """Frozen typing order: TWO_SIDED, HEDGED, RULE (largest A among rules with C >= 0.30, if A >= 0.30), BETA,
    UNKNOWN. rule_ac: {rule: (A, C)} in library order (ties keep the first). Returns (type, best rule or None)."""
    if two_share >= TWO_SIDED_SHARE and (not np.isnan(ar1)) and ar1 < TWO_SIDED_AR:
        return "TWO_SIDED", None
    if hedge_share >= HEDGED_SHARE:
        return "HEDGED", None
    best, best_a = None, -np.inf
    for r in RULES:
        if r not in rule_ac:
            continue
        a, c = rule_ac[r]
        if c >= C_MIN and a > best_a:
            best, best_a = r, a
    if best is not None and best_a >= A_MIN:
        return FAMILY[best], best
    if beta_abs >= BETA_MIN:
        return ("BETA_LONG" if beta_sign > 0 else "BETA_SHORT"), None
    return "UNKNOWN", None


def bar_index(t, g0, step):
    """Index of the last bar completed at or before time t (bar k spans g0 + k step .. g0 + (k + 1) step)."""
    return np.floor((np.asarray(t, dtype=float) - g0) / step).astype(np.int64) - 1


def markout_bp(d, t, close, g0, step, h, cut):
    """d x (P(t + h) / P(t) - 1) in bp, P = close of the last bar completed before the time; NaN when a price is
    missing or t + h reaches the cut."""
    t = np.asarray(t, dtype=float)
    i0 = bar_index(t, g0, step)
    i1 = bar_index(t + h, g0, step)
    n = len(close)
    ok = (i0 >= 0) & (i1 < n) & (i1 >= 0) & (t + h < cut)
    p0 = np.where(ok, close[np.clip(i0, 0, n - 1)], np.nan)
    p1 = np.where(ok, close[np.clip(i1, 0, n - 1)], np.nan)
    return np.asarray(d, dtype=float) * (p1 / p0 - 1.0) * 1e4


def oracle_edge_bp(d, t, size_usd, tokens_raw, decimals, close, g0, step, scale=1.0):
    """d x (P_B(t) - P_exec) / P_B(t) in bp; P_exec = size_usd / (tokens / 10^decimals); P_B per token (a 1000-prefixed
    Binance symbol is divided by `scale` = 1000)."""
    i0 = bar_index(t, g0, step)
    n = len(close)
    ok = (i0 >= 0) & (i0 < n)
    pb = np.where(ok, close[np.clip(i0, 0, n - 1)], np.nan) / scale
    tok = np.asarray([abs(int(x)) for x in tokens_raw], dtype=float) / 10.0 ** decimals
    with np.errstate(divide="ignore", invalid="ignore"):
        px = np.where(tok > 0, np.asarray(size_usd, dtype=float) / tok, np.nan)
    return np.asarray(d, dtype=float) * (pb - px) / pb * 1e4


def vw_mean(x, w):
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    ok = ~np.isnan(x) & (w > 0)
    return float((x[ok] * w[ok]).sum() / w[ok].sum()) if ok.any() else float("nan")


def group_markout(df, col):
    """Equal-weight mean over traders of each trader's volume-weighted markout, with a calendar-day clustered se.

    df: one row per fill with trader, day, weight (USD) and the markout column. The estimate is sum_i w_i x_i with
    w_i = 1/N x vol_i / vol_trader; its variance is sum over days of (sum_i in day w_i (x_i - trader mean))^2."""
    f = df[~df[col].isna() & (df.weight > 0)]
    if f.empty:
        return {"mean": float("nan"), "se": float("nan"), "t": float("nan"), "traders": 0, "fills": 0}
    vt = f.groupby("trader").weight.transform("sum")
    mt = (f[col] * f.weight).groupby(f.trader).sum() / f.weight.groupby(f.trader).sum()
    ntr = f.trader.nunique()
    w = f.weight / vt / ntr
    est = float((w * f[col]).sum())
    e = w * (f[col] - f.trader.map(mt))
    var = float((e.groupby(f.day).sum() ** 2).sum())
    se = math.sqrt(var) if var > 0 else float("nan")
    return {"mean": est, "se": se, "t": est / se if se and se > 0 else float("nan"), "traders": int(ntr),
            "fills": int(len(f))}


def hour_chi2(hours):
    """Chi-square of fill counts by UTC hour against uniform (23 df): statistic and p."""
    c = np.bincount(np.asarray(hours, dtype=int) % 24, minlength=24).astype(float)
    if c.sum() == 0:
        return float("nan"), float("nan")
    e = c.sum() / 24.0
    chi = float(((c - e) ** 2 / e).sum())
    return chi, float(stats.chi2.sf(chi, 23))


def near_share(t, releases, half=2 * HOUR):
    """Share of times within +-half of any release."""
    t = np.sort(np.asarray(t, dtype=float))
    r = np.sort(np.asarray(releases, dtype=float))
    if not len(t) or not len(r):
        return 0.0
    j = np.searchsorted(r, t)
    lo = np.abs(t - r[np.clip(j - 1, 0, len(r) - 1)])
    hi = np.abs(r[np.clip(j, 0, len(r) - 1)] - t)
    return float((np.minimum(lo, hi) <= half).mean())


def span_near_share(t0, t1, releases, half=2 * HOUR):
    """Share of the span [t0, t1] within +-half of a release (merged intervals)."""
    if t1 <= t0:
        return 0.0
    iv = sorted((max(t0, r - half), min(t1, r + half)) for r in releases if r + half > t0 and r - half < t1)
    tot, cur_a, cur_b = 0.0, None, None
    for a, b in iv:
        if cur_b is None or a > cur_b:
            if cur_b is not None:
                tot += cur_b - cur_a
            cur_a, cur_b = a, b
        else:
            cur_b = max(cur_b, b)
    if cur_b is not None:
        tot += cur_b - cur_a
    return tot / (t1 - t0)


def clone_leg(sig, ret, fund, cost_bp, delay=1):
    """Hourly net return of a 1x leg that holds sign `sig` decided at bar i's close and filled `delay` bars later.

    pos[k] = sig[k - 1 - delay] is held over bar k (close k-1 -> close k) and earns pos x ret[k]; a change of position
    pays cost_bp per unit of turnover at the fill; funding: a long pays fund[k] (rate of the hour starting at bar k).
    Missing returns and rates count as 0. Returns (net, gross, cost, funding) arrays."""
    sig = np.asarray(sig, dtype=float)
    n = len(sig)
    pos = np.zeros(n)
    lag = 1 + delay
    if n > lag:
        pos[lag:] = sig[:-lag]
    r = np.nan_to_num(np.asarray(ret, dtype=float))
    f = np.nan_to_num(np.asarray(fund, dtype=float))
    gross = pos * r
    cost = np.abs(np.diff(np.concatenate([[0.0], pos]))) * cost_bp * 1e-4   # booked in the first bar held
    funding = -pos * f
    return gross - cost + funding, gross, cost, funding


def weekly_sums(x, hour_starts, week0, n_weeks):
    """Sum of an hourly series into weeks [week0 + w WEEK, week0 + (w + 1) WEEK), w = 0..n_weeks-1."""
    w = np.floor((np.asarray(hour_starts, dtype=float) - week0) / WEEK).astype(int)
    ok = (w >= 0) & (w < n_weeks)
    out = np.zeros(n_weeks)
    np.add.at(out, w[ok], np.asarray(x, dtype=float)[ok])
    return out


def nw_t(x, lag=NW_LAG):
    """Mean, Newey-West (Bartlett) long-run sd and t of the mean (as lab/revtop.nw_t)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    e = x - x.mean()
    lr = e @ e / n
    for j in range(1, lag + 1):
        lr += 2.0 * (1.0 - j / (lag + 1.0)) * (e[j:] @ e[:-j]) / n
    lrsd = math.sqrt(max(lr, 0.0))
    return float(x.mean()), lrsd, (float(x.mean()) / (lrsd / math.sqrt(n)) if lrsd > 0 else float("nan"))


def ols_nw(y, x, lag=NW_LAG):
    """OLS y = a + b x with Newey-West (Bartlett) standard errors: (a, t_a, b, t_b)."""
    y = np.asarray(y, dtype=float)
    X = np.column_stack([np.ones(len(y)), np.asarray(x, dtype=float)])
    b = np.linalg.solve(X.T @ X, X.T @ y)
    u = y - X @ b
    g = X * u[:, None]
    S = g.T @ g
    for j in range(1, lag + 1):
        w = 1.0 - j / (lag + 1.0)
        G = g[j:].T @ g[:-j]
        S += w * (G + G.T)
    inv = np.linalg.inv(X.T @ X)
    V = inv @ S @ inv
    se = np.sqrt(np.diag(V))
    return float(b[0]), float(b[0] / se[0]), float(b[1]), float(b[1] / se[1])


def holm_adjust(p):
    """Holm step-down adjusted p values (same order as the input)."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i])
        adj[i] = min(1.0, run)
    return adj


def after_tax(annual):
    """Annual return after the French flat tax: x (1 - 0.314) when positive, no refund of a loss."""
    return annual * (1.0 - TAX) if annual > 0 else annual


def t3_verdict(net1, net2, t_holm_ok):
    """REPRODUCIBLE: after-tax 1x annual net > Livret A, 2x-cost net > 0 and the Holm-adjusted NW t passes;
    BELOW_HURDLE: 1x net positive otherwise; LOSS: 1x net <= 0."""
    if after_tax(net1) > LIVRET_A and net2 > 0 and t_holm_ok:
        return "REPRODUCIBLE"
    if net1 > 0:
        return "BELOW_HURDLE"
    return "LOSS"


def wilson(k, n, z=1.959964):
    """Wilson 95% interval of a binomial share."""
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, mid - half, mid + half
