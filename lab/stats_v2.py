"""Versioned successor of lab/stats.py (frozen: lanes that pinned it keep it).

lab/stats.newey_west_t is re-exported unchanged. The new function newey_west_t_overlap fixes the size of the
FOUNDATION rule "Newey-West t with lag = horizon" on overlapping h-day returns. For x[d] = the sum of the next h
daily returns, the true autocovariances run to lag h-1 with weights (h-l)/h, so Bartlett weights 1 - l/(h+1)
drop about a third of the long-run variance and inflate t by up to sqrt(1.5) before the small-sample bias
(audit numbers: tests/test_audit_inference_nw.py and the BUGINFER-D report).
"""
import numpy as np

from .stats import newey_west_t  # noqa: F401  unchanged reference, kept for old call sites

__all__ = ["newey_west_t", "newey_west_t_overlap"]


def newey_west_t_overlap(x, lag: int):
    """t-stat of the mean of a calendar-day series of overlapping `lag`-day returns (lag = the horizon h).

    Same conventions as lab.stats.newey_west_t: mean over observed days, gaps (NaN) count as zero deviation,
    calendar lags, returns (n_observed, mean, t), t NaN when undefined. The long-run variance is Hansen-Hodrick:
    uniform weight 1 on calendar lags 1..h-1, the exact support of an MA(h-1) overlap. When that sum is not
    positive (it is not guaranteed PSD) it falls back to Bartlett with lag 2h. lag <= 1 means no overlap.
    """
    x = np.asarray(x, dtype=float)
    ok = ~np.isnan(x)
    n = int(ok.sum())
    if n < 2:
        return n, float("nan"), float("nan")
    mu = float(x[ok].mean())
    if not np.isfinite(mu):
        return n, mu, float("nan")
    z = np.where(ok, x - mu, 0.0)
    h = max(int(lag), 1)
    g0 = float(z @ z)
    gam = [float(z[l:] @ z[:-l]) for l in range(1, min(2 * h, len(z) - 1) + 1)]
    s = g0 + 2.0 * sum(gam[:h - 1])
    if s <= 0.0:
        L = 2 * h
        s = g0 + 2.0 * sum((1.0 - l / (L + 1.0)) * g for l, g in enumerate(gam, start=1))
    if s <= n * (1e-12 * float(np.abs(x[ok]).max())) ** 2:  # constant series: only float noise is left
        return n, mu, float("nan")
    return n, mu, mu / float(np.sqrt(s) / n)
