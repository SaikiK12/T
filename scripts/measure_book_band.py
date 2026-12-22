"""CEQ4 (docs/reviews/open_questions.md): open and close a whole carry book at thresholds computed from the persistence of
its own yield over cash and the cost of opening it (lab/carry_band.py), against always invested.

Series: R525's published daily net at 1x costs (its inner trading costs), eight pairs without Kraken, bp of capital a
day, less the 3-month bill. Fit on all past days of the eight books together, at 365 days of history and then on the
first day of each month: Kalman gain, AR(1) of the filtered yield, thresholds for a cost of GAMMA to open or close.
The state of day d decides the position of day d + 1. Every change of position pays GAMMA, the first opening included.

usage: python scripts/measure_book_band.py [DGS3MO.csv]"""
import io
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import carry_band as cb  # noqa: E402
from lab.events import clustered_t  # noqa: E402

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd=2020-12-01&coed=2026-09-30"
FIRST = 365


def cash(path=None):
    d = pd.read_csv(path or io.BytesIO(urllib.request.urlopen(URL, timeout=60).read()))
    s = pd.to_numeric(d.iloc[:, 1], errors="coerce")
    s.index = pd.to_datetime(d.iloc[:, 0])
    return s.dropna().asfreq("D").ffill() / 365 * 100               # % a year to bp a day


def fit(past, gamma):
    """(gain, rho, beta, a, b) from a days x books array of yields over cash."""
    y = np.clip(past, -60.0, 60.0)
    rho, vx, ve, _ = cb.moments(y, center=False)
    if not np.isfinite(rho):
        return None
    lam, _ = cb.steady_filter(rho, vx, ve)
    r, beta = cb.ar1(cb.filtered(y, lam), 60.0)
    if not (np.isfinite(r) and np.isfinite(beta) and beta > 0):
        return None
    _, _, a, b = cb.solve(r, beta, 0.0, 0.0, gamma, gamma, n=401, tol=1e-6)
    return lam, r, beta, a, b


def positions(x, gamma, first=FIRST):
    """(0/1 position of each book by day, table of fits). x: days x books, NaN before a book exists."""
    v = x.to_numpy()
    pos, fits, on, p, m = np.full(v.shape, np.nan), [], np.zeros(v.shape[1]), None, None
    for d in range(first, len(x) - 1):
        if p is None or x.index[d].day == 1:
            q = fit(v[: d + 1], gamma)
            if q is not None:
                p, m = q, cb.filtered(v, q[0], 60)
                fits.append((x.index[d], *q))
        if p is None:
            continue
        on = np.where(m[d] >= p[4], 1.0, np.where(m[d] <= p[3], 0.0, on))
        pos[d + 1] = np.where(np.isfinite(m[d]), on, np.nan)
    return pd.DataFrame(pos, x.index, x.columns), pd.DataFrame(fits, columns=["date", "gain", "rho", "beta", "a", "b"])


def earn(x, pos, gamma):
    """Yield over cash of the switched books, bp a day, each change of position charged."""
    before = pos.shift(1).where(pos.shift(1).notna(), 0.0)
    return (pos * x - gamma * (pos - before).abs()).where(pos.notna())


def tstat(d):
    d = d.dropna()
    _, mu, t = clustered_t(d.to_numpy(), (d.index.year * 12 + d.index.month).to_numpy())
    return mu, t, float(student.ppf(0.975, d.index.to_period("M").nunique() - 1))


def main(path=None):
    p = pd.read_csv(ROOT / "experiments/gap_breadth_v1/results/pair_daily_net_1x.csv", index_col="day", parse_dates=True)
    raw = p.drop(columns=[c for c in p if "kraken" in c]) * 1e4
    x = raw.sub(cash(path).reindex(raw.index).ffill(), axis=0)
    for gamma in (7.0, 14.0):
        pos, fits = positions(x, gamma)
        always = pos.where(pos.isna(), 1.0)
        naive = (x.rolling(28).mean().shift(1) > 0).astype(float).where(pos.notna())
        e = {k: earn(x, v, gamma) for k, v in (("always", always), ("band", pos), ("naive28", naive))}
        diff = (e["band"] - e["always"]).mean(axis=1)
        mu, t, crit = tstat(diff)
        print(f"\nGamma {gamma:.0f} bp: band - always {mu:+.2f} bp/day, month-clustered t {t:.2f} (needs {crit:.2f}); "
              f"naive28 - always t {tstat((e['naive28'] - e['always']).mean(axis=1))[1]:.2f}")
        for k, v in e.items():
            b = v.mean(axis=1).dropna()
            mon = b.groupby(b.index.to_period('M')).sum()
            w = {"always": always, "band": pos, "naive28": naive}[k]
            print(f"  {k:8} over cash {b.mean():+.2f} bp/day (t {tstat(b)[1]:.2f}) | invested {w.stack().mean():.0%} | changes a "
                  f"book-year {w.diff().abs().sum().sum() / w.notna().sum().sum() * 365:.1f} | worst month {mon.min():.0f} bp, best "
                  f"{mon.max():.0f} | by year " + " ".join(f"{y}:{g.mean():+.2f}" for y, g in b.groupby(b.index.year)))
        print("  by pair, band - always: " + " ".join(f"{c}:{(e['band'][c] - e['always'][c]).mean():+.2f}" for c in x))
        print(fits.iloc[[0, len(fits) // 3, 2 * len(fits) // 3, -1]].round(2).to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:2])
