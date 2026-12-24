"""The law of the gap between two shares of one company, on the three markets already read (Brazil 1995-2026, Korea 2020-2026, the owner's pairs 2010-2026). Learning: no rule is judged here.

    python scripts/measure_twin_gap.py > experiments/twin_twice_v1/results/gap_law.txt          # about two minutes

1. How far does a gap move in h days? Usual move (root of the mean square; the middle line) = s x h^H. H = 1/2: a free walk, nothing comes back. H = 0: a fixed level. In between: it comes back, ever more slowly.
2. What does such a memory say of the next h days? The best forecast for an exponent H (Carl Nuzman, Vincent Poor, 2000; used on volatility by Jim Gatheral, Thibault Jaisson, Mathieu Rosenbaum, 2018):
       expected gap in h days = sum over the past of x(t - s) w(s), with w(s) proportional to 1 / ((s + h) s^(H + 1/2)),
   beside the rule's habit, the mean of 125, 250 and 500 closes. Slope of the real move on the expected one (1: exact), one day skipped, and the share of the moves it explains.
3. Which level pulls a gap: its own habit, or the price of the ordinary share? Mean move a day over the next twenty days, one skipped, on both distances at once.
Gaps in basis points; moves cut at 6,000 bp; errors with the quarters of the year as independent pieces. The line-days are those on which the rule could choose the line.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                    # noqa: E402
import run_twin_korea as Q                                     # noqa: E402
import run_twin_shares as R                                    # noqa: E402
import twin_brazil_posthoc as L                                # noqa: E402
import twin_shares_posthoc as P                                # noqa: E402

END = "2026-09-30"
DAYS = np.array([1, 2, 5, 10, 20, 40, 60, 90, 125, 180, 250, 375, 500])
SPANS = {"Brazil": (("1995-01-03", "2002-12-31"), ("2003-01-01", "2007-12-31"), ("2008-01-02", "2019-12-31"), ("2020-01-02", END), ("1995-01-03", END)),
         "Korea": (("2020-07-01", END),), "Owner's pairs": (("2010-01-01", "2019-12-31"), ("2020-01-02", END))}


def markets() -> dict:
    """name -> days, gap, distance from the habit, side of the rare share, line-days that may be chosen."""
    out = {}
    M = B.Market(r for r in B.rows(1994, 2026) if r["date"] <= END)
    out["Brazil"] = (M.days, M.gap, M.dist, M.side, M.fit)
    rows = list(Q.shares())
    with Q.korean():
        K = B.Market(iter(rows))
    out["Korea"] = (K.days, K.gap, K.dist, K.side, K.fit)
    T, half = P.Thin(), R.spreads(P.ALL)
    dist = B.kept(np.column_stack([R.distance(v) for v in T.V.T]))
    out["Owner's pairs"] = (T.days, L.one_unit(T), dist, np.tile(np.where(half[:, 0] >= half[:, 1], 1, -1), (len(T.days), 1)), ~np.isnan(dist))
    return out


def moves(F: np.ndarray, ok: np.ndarray, lo: int, hi: int) -> np.ndarray:
    """Usual move over each of DAYS, starting on a line-day of the span and ending inside it; lines with 120 such days at least, five lines at least."""
    out = np.full(len(DAYS), np.nan)
    for k, h in enumerate(DAYS):
        if hi - h - lo < 100:
            continue
        d = np.clip(F[lo + h:hi] - F[lo:hi - h], -6000, 6000)
        m = ok[lo:hi - h] & ~np.isnan(d)
        n = m.sum(axis=0)
        if (n > 120).sum() >= 5:
            out[k] = np.sqrt(np.median((np.where(m, d, 0.0) ** 2).sum(axis=0)[n > 120] / n[n > 120]))
    return out


def exponent(v: np.ndarray, lo: int, hi: int) -> float:
    m = ~np.isnan(v) & (DAYS >= lo) & (DAYS <= hi)
    return float(np.polyfit(np.log(DAYS[m]), np.log(v[m]), 1)[0]) if m.sum() > 2 else float("nan")


def weights(h: int, H: float, n: int = 1500) -> np.ndarray:
    """What each past close weighs in the gap expected h days ahead; the first one takes the last day's integral, whose edge is infinite but sums."""
    a, g = H + 0.5, np.geomspace(1e-4, 1, 200)
    first = np.trapezoid(1 / ((g + h) * g ** a), g) + 1e-4 ** (1 - a) / (1 - a) / h
    s = np.arange(1, n) + 0.5
    return np.concatenate([[first], 1 / ((s + h) * s ** a)])


def expected(gap: np.ndarray, h: int, H: float = 1 / 3) -> np.ndarray:
    """Move expected over the next h days: the law's level less the median of the last five closes; known from the 112th close on."""
    W, out = weights(h, H), np.full(gap.shape, np.nan)
    for j in range(gap.shape[1]):
        at = np.where(~np.isnan(gap[:, j]))[0]
        if len(at) >= B.FIRST:
            m = np.median(np.lib.stride_tricks.sliding_window_view(gap[at, j], B.SMOOTH), axis=1)
            total = np.cumsum(np.concatenate([W, np.zeros(max(0, len(m) - len(W)))]))[:len(m)]
            i = np.arange(B.FIRST - 1, len(at)) - (B.SMOOTH - 1)
            out[at[i + B.SMOOTH - 1], j] = (np.convolve(m, W)[:len(m)] / total - m)[i]
    return B.kept(out)


def slopes(y: np.ndarray, X: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Least squares without a constant; errors with each quarter as one piece; share of the squares explained."""
    A = X.T @ X
    b = np.linalg.solve(A, X.T @ y)
    e = y - X @ b
    g = [X[q == k].T @ e[q == k] for k in np.unique(q)]
    V = np.linalg.solve(A, np.linalg.solve(A, sum(np.outer(x, x) for x in g)).T) * len(g) / max(len(g) - 1, 1)
    return b, np.sqrt(np.diag(V)), 1 - (e ** 2).sum() / (y ** 2).sum()


def ahead(F: np.ndarray, h: int) -> np.ndarray:
    """Move of the gap from tomorrow's close to the close h days later."""
    out = np.full(F.shape, np.nan)
    out[:len(F) - 1 - h] = np.clip(F[1 + h:] - F[1:len(F) - h], -6000, 6000)
    return out


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    every = markets()
    quarter = {k: np.array([d[:4] + str((int(d[5:7]) - 1) // 3) for d in v[0]]) for k, v in every.items()}
    on = lambda k, a, z: ((np.array(every[k][0]) >= a) & (np.array(every[k][0]) <= z))[:, None]
    print("1. Usual move of a gap over h days, bp, and the exponent H of h (0: a fixed level, 1/2: a free walk)")
    print("   days:", *DAYS)
    for k, spans in SPANS.items():
        days, gap, _, _, fit = every[k]
        for a, z in spans:
            v = moves(B.filled(gap), fit, *(int(np.searchsorted(days, x)) for x in (a, z)))
            print(f"   {k}, {a[:4]}-{z[:4]}:", *("-" if np.isnan(x) else f"{x:.0f}" for x in v), "| H, 1 to 20 days", f"{exponent(v, 1, 20):.2f}, 20 to 125", f"{exponent(v, 20, 125):.2f}, 125 to 500", f"{exponent(v, 125, 500):.2f}, all {exponent(v, 1, 500):.2f}")
    print("2. Slope of the real move on the expected one (error), and the share of the moves explained: the law with H = 1/3, nothing fitted | the habit of 125, 250 and 500 closes")
    for k, spans in SPANS.items():
        _, gap, dist, _, fit = every[k]
        F = B.filled(gap)
        for h in (20, 60, 125):
            law, y = expected(gap, h), ahead(F, h)
            for a, z in spans[-1:]:
                m = fit & on(k, a, z) & ~np.isnan(law) & ~np.isnan(dist) & ~np.isnan(y)
                q = np.broadcast_to(quarter[k][:, None], m.shape)[m]
                r = [slopes(y[m], np.clip(x[m], -4000, 4000)[:, None], q) for x in (law, -dist)]
                print(f"   {k}, {a[:4]}-{z[:4]}, {h} days ahead: " + " | ".join(f"{b[0]:.2f} ({s[0]:.2f}), {c:.1%}" for b, s, c in r))
    print("3. What pulls a rare share, % of each distance a day (t): its habit | the price of the ordinary share")
    for title, cond in (("every line-day", lambda z: z > -1e9), ("rare share 400 bp or more under its habit", lambda z: z >= 400), ("400 bp or more above it", lambda z: z <= -400)):
        acc = []
        for k, spans in SPANS.items():
            _, gap, dist, side, fit = every[k]
            F = B.filled(gap)
            y, z, p = side * ahead(F, 20) / 20, np.clip(-side * dist, -2000, 2000), np.clip(-side * F, -5000, 5000)
            for a, e in spans[:-1] if len(spans) > 2 else spans:
                m = fit & on(k, a, e) & ~np.isnan(y) & ~np.isnan(z) & ~np.isnan(gap) & cond(z)
                acc.append(slopes(y[m], np.column_stack([z[m], p[m]]), np.broadcast_to(quarter[k][:, None], m.shape)[m])[:2])
        b, s = np.array([x[0] for x in acc]), np.array([x[1] for x in acc])
        w = 1 / s ** 2
        pooled = (w * b).sum(axis=0) / w.sum(axis=0)
        print(f"   {title}: " + " | ".join(f"{100 * x:+.3f} ({t:+.1f}), above zero in {int((b[:, i] > 0).sum())} of {len(b)} windows" for i, (x, t) in enumerate(zip(pooled, pooled * np.sqrt(w.sum(axis=0))))))


if __name__ == "__main__":
    main()
