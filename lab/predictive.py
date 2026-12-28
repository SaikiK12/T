"""Predictive probability of passing: how a written probability moves as a lane's forward data arrives (R945).

The lane's true gain per observation starts from a Normal(m, tau^2) prior. The data published so far update it
(conjugate normal), each draw of the gain completes the series with noise, and the lane's own frozen rule is applied.
The share of passes is the updated probability (predictive probability of success; Spiegelhalter, Freedman and
Blackburn 1986).
"""
import numpy as np


def resample(noise, n: int, block: int, rng) -> np.ndarray:
    """n values of demeaned noise drawn as whole blocks (circular), so that runs of days stay together."""
    noise = np.asarray(noise, float) - np.mean(noise)
    start = rng.integers(len(noise), size=(n + block - 1) // block)
    return noise[(start[:, None] + np.arange(block)).ravel() % len(noise)][:n]


def mean_error(noise, n: int, block: int, draws: int = 4000, seed: int = 0) -> float:
    """Standard error of a mean of n observations of this noise."""
    rng = np.random.default_rng(seed)
    return float(np.std([resample(noise, n, block, rng).mean() for _ in range(draws)]))


def posterior(m: float, tau: float, mean: float | None, se: float | None) -> tuple[float, float]:
    """Mean and standard deviation of the gain after an observed mean with standard error se (None: no data)."""
    if mean is None:
        return m, tau
    v = 1.0 / (1.0 / tau**2 + 1.0 / se**2)
    return v * (m / tau**2 + mean / se**2), v**0.5


def probability(m, tau, mean, se, complete, draws: int = 1500, seed: int = 945) -> float:
    """P(pass): complete(theta, rng) says whether one world with true gain theta passes."""
    mu, sd = posterior(m, tau, mean, se)
    rng = np.random.default_rng(seed)
    return float(np.mean([complete(theta, rng) for theta in rng.normal(mu, sd, draws)]))
