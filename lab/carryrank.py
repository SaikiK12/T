"""Cross-sectional funding carry and momentum on daily perps (R944 x_carryrank_v1, after Dong 2026, Algorithm 1).

Day d is the bar opened at d 00:00 UTC. A signal formed at the close of d (d+1 00:00) is traded at that close; the new
weights earn day d+1's price return and the funding settled in (d+1 00:00, d+2 00:00]. Longs pay positive funding.
"""
import numpy as np

TRANCHES = 7


def midranks(x: np.ndarray) -> np.ndarray:
    """Tie-averaged ranks scaled to [-1, 1]; NaN stays NaN."""
    out = np.full(x.shape, np.nan)
    ok = np.flatnonzero(~np.isnan(x))
    n = ok.size
    if n == 0:
        return out
    if n == 1:
        out[ok] = 0.0
        return out
    v = x[ok]
    order = np.argsort(v, kind="mergesort")
    ranks = np.empty(n)
    sv = v[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sv[j + 1] == sv[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2
        i = j + 1
    out[ok] = 2 * ranks / (n - 1) - 1
    return out


def quartile_weights(score: np.ndarray, share: float = 0.25) -> np.ndarray:
    """+0.5 over the top `share` of scores, -0.5 over the bottom; a tied or cut name takes its equal part."""
    w = np.zeros(score.shape)
    ok = np.flatnonzero(~np.isnan(score))
    k = share * ok.size
    if k <= 0:
        return w
    for sign in (1.0, -1.0):
        v = sign * score[ok]
        order = np.argsort(-v, kind="mergesort")
        mass = np.zeros(ok.size)
        left, i = k, 0
        while i < ok.size and left > 1e-12:
            j = i
            while j + 1 < ok.size and v[order[j + 1]] == v[order[i]]:
                j += 1
            group = order[i:j + 1]
            take = min(left, group.size)
            mass[group] = take / group.size
            left -= take
            i = j + 1
        w[ok] += sign * 0.5 * mass / k
    return w


def linear_weights(score: np.ndarray) -> np.ndarray:
    """Weights proportional to the demeaned score, 0.5 long and 0.5 short."""
    w = np.zeros(score.shape)
    ok = ~np.isnan(score)
    if ok.sum() < 2:
        return w
    z = score[ok] - score[ok].mean()
    pos, neg = z[z > 0].sum(), -z[z < 0].sum()
    if pos <= 0 or neg <= 0:
        return w
    w[ok] = np.where(z > 0, 0.5 * z / pos, 0.5 * z / neg)
    return w


def unit_gross(w: np.ndarray) -> np.ndarray:
    g = np.abs(w).sum()
    return w / g if g > 0 else w


def eligible(volume: np.ndarray, close: np.ndarray, dollar: np.ndarray, d: int, top: int | None) -> np.ndarray:
    """Boolean mask at the close of day d: traded on d, 20 traded days in the last 30, largest mean dollar volume."""
    lo = max(0, d - 29)
    traded = np.nan_to_num(volume[lo:d + 1]) > 0
    mask = (traded.sum(axis=0) >= 20) & traded[-1] & (np.nan_to_num(close[d]) > 0)
    if top is None or mask.sum() <= top:
        return mask
    mean_dv = np.nan_to_num(dollar[lo:d + 1]).mean(axis=0)
    idx = np.flatnonzero(mask)
    keep = idx[np.argsort(-mean_dv[idx], kind="mergesort")[:top]]
    out = np.zeros(mask.shape, bool)
    out[keep] = True
    return out


def carry_score(funding: np.ndarray, d: int, mask: np.ndarray) -> np.ndarray:
    """Average rank of minus the mean daily funding over 3, 7 and 14 days (higher = cheaper to hold long)."""
    parts = []
    for k in (3, 7, 14):
        f = -funding[d - k + 1:d + 1].mean(axis=0)
        parts.append(midranks(np.where(mask, f, np.nan)))
    return np.mean(parts, axis=0)


def mom_score(close: np.ndarray, d: int, mask: np.ndarray) -> np.ndarray:
    """Average rank of the 7, 14 and 28 day price returns."""
    parts = []
    for k in (7, 14, 28):
        with np.errstate(invalid="ignore", divide="ignore"):
            r = close[d] / close[d - k] - 1
        parts.append(midranks(np.where(mask & np.isfinite(r), r, np.nan)))
    return np.mean(parts, axis=0)


def backtest(close, funding, targets, cost: float) -> dict:
    """Daily net of 7 staggered tranches of `targets[d]` (weights formed at the close of d).

    close, funding: (days, coins); targets: dict d -> weights. Returns price, funding, cost and net series for days
    d+1 and the turnover. A held coin without a price on a day returns 0 that day.
    """
    days = sorted(targets)
    prev = None
    out = {"day": [], "price": [], "funding": [], "cost": [], "turnover": []}
    book = []
    for d in days:
        book.append(targets[d])
        book = book[-TRANCHES:]
        w = unit_gross(np.mean(book, axis=0))
        drifted = np.zeros_like(w) if prev is None else prev
        turnover = float(np.abs(w - drifted).sum())
        if d + 1 >= close.shape[0]:
            break
        with np.errstate(invalid="ignore", divide="ignore"):
            r = close[d + 1] / close[d] - 1
        r = np.where(np.isfinite(r), r, 0.0)
        price = float(w @ r)
        fund = float(-(w @ np.nan_to_num(funding[d + 1])))
        c = cost * turnover
        net = price + fund - c
        out["day"].append(d + 1)
        out["price"].append(price)
        out["funding"].append(fund)
        out["cost"].append(c)
        out["turnover"].append(turnover)
        prev = w * (1 + r) / (1 + net)
    return {k: np.asarray(v) for k, v in out.items()}


def nw_t(x: np.ndarray, lag: int = 7) -> float:
    """Newey-West t of the mean with a Bartlett kernel."""
    x = np.asarray(x, float)
    n = x.size
    e = x - x.mean()
    s = e @ e / n
    for h in range(1, lag + 1):
        s += 2 * (1 - h / (lag + 1)) * (e[h:] @ e[:-h]) / n
    return float(x.mean() / np.sqrt(s / n)) if s > 0 else 0.0


def summary(series: np.ndarray, cash_daily: float) -> dict:
    x = np.asarray(series, float)
    sd = x.std(ddof=1)
    return {"days": int(x.size), "bp_day": float(x.mean() * 1e4), "annual_pct": float(x.mean() * 365 * 100),
            "vol_pct": float(sd * np.sqrt(365) * 100), "sharpe": float(x.mean() / sd * np.sqrt(365)) if sd else 0.0,
            "t": nw_t(x), "excess_cash_bp_day": float((x.mean() - cash_daily) * 1e4),
            "t_excess_cash": nw_t(x - cash_daily), "max_drawdown_pct": float(_drawdown(x) * 100)}


def _drawdown(x: np.ndarray) -> float:
    path = np.cumsum(x)
    return float((np.maximum.accumulate(np.concatenate([[0.0], path]))[1:] - path).max()) if x.size else 0.0
