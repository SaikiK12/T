"""INDEXGAP (R894-R896, experiments/x_indexgap_v1): split Kraken's perp premium over its own real-time index into a
perp term and an index term against a global reference price G.

Identity on any common timestamp: ln(mark/index) = ln(mark/G) - ln(index/G).
- p = 1e4 ln(mark/index): Kraken's premium in bp (funding per day = 3 x average premium, `lab.funding_math.kraken_rate`);
- a = 1e4 ln(mark/G): the perp term (H-FLOW: Kraken's perp trades below the global price);
- c = -1e4 ln(index/G): the index term (H-INDEX: Kraken's index sits above the global price). p = a + c exactly.
"""
from __future__ import annotations

import numpy as np

from lab.funding_math import kraken_rate

BP = 1e4


def terms(mark, index, g):
    """(p, a, c) in bp for prices on common timestamps; p = a + c up to float rounding."""
    mark, index, g = (np.asarray(x, float) for x in (mark, index, g))
    return BP * np.log(mark / index), BP * np.log(mark / g), -BP * np.log(index / g)


def pow10_factor(index, g) -> float:
    """10**k aligning a reference quoted in another unit (Hyperliquid kPEPE = 1000 PEPE): k = round(median log10(index/g))."""
    r = np.log10(np.asarray(index, float) / np.asarray(g, float))
    return float(10.0 ** round(float(np.median(r))))


def var_share(pbar, cbar) -> float:
    """Cross-coin variance decomposition: Cov(pbar, cbar) / Var(pbar), the share of the cross-coin variance of the
    coin-mean premium carried by the index term. The perp term carries 1 minus it, since pbar = abar + cbar."""
    pbar, cbar = np.asarray(pbar, float), np.asarray(cbar, float)
    pc = pbar - pbar.mean()
    return float((pc * (cbar - cbar.mean())).sum() / (pc * pc).sum())


def level_share(pbar, cbar) -> float:
    """Share of the mean coin premium carried by the index term: mean(cbar) / mean(pbar)."""
    return float(np.mean(cbar) / np.mean(pbar))


def boot(pbar, cbar, fn=var_share, n=2000, seed=894):
    """Coin bootstrap: (2.5%, 97.5%) percentile CI and SD of fn over n resamples of coins."""
    pbar, cbar = np.asarray(pbar, float), np.asarray(cbar, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(pbar), size=(n, len(pbar)))
    vals = np.array([fn(pbar[i], cbar[i]) for i in idx])
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi), float(vals.std(ddof=1))


def classify(p_m: float, c_m: float, thresh: float = 0.5) -> str:
    """Class of a Kraken discount coin-month: 'index' if the index term carries at least `thresh` of a negative mean
    premium, 'flow' if it carries less, 'unclassified' if the measured mean premium is not negative."""
    if not p_m < 0:
        return "unclassified"
    return "index" if c_m / p_m >= thresh else "flow"


def funding_bp_day(premium_bp: float) -> float:
    """Funding paid by Kraken longs per day (bp of notional) for a constant premium in bp: 24 x kraken_rate(p)."""
    return 24.0 * kraken_rate(premium_bp / BP) * BP
