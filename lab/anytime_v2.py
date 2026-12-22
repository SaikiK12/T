"""lab.anytime v2: identical to the frozen lab/anytime.py except that long_run_sd uses the exact integer
bandwidth floor(n^(1/3)) its docstring states.

Bug fixed (BUGINFER audit, 2026-12-22): the frozen module computes the bandwidth as int(math.floor(n ** (1/3))).
In floating point 64 ** (1/3) = 3.9999999999999996, so at every perfect cube n = 64, 125, 216, 343, 512, 729, ...
the frozen bandwidth is one lag short of floor(n^(1/3)). Only those days' e-values change. On 20,000 simulated
720-day null paths per process the first-crossing day changed on a handful of paths (see
tests/test_audit_inference_selection.py). Lanes already registered on lab.anytime keep the frozen module.
"""
import math

import numpy as np

from lab.anytime import DEFAULT, halfnormal_log_e, log_phi, tune_rho  # noqa: F401  (unchanged, re-exported)


def _icbrt(n):
    """Exact floor of the cube root of a non-negative integer n."""
    n = int(n)
    b = int(round(n ** (1.0 / 3.0)))
    while b > 0 and b ** 3 > n:
        b -= 1
    while (b + 1) ** 3 <= n:
        b += 1
    return b


def long_run_sd(x):
    """Bartlett (Newey-West) long-run sd of x around its mean, bandwidth floor(n^(1/3)) computed exactly."""
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    b = min(_icbrt(n), n - 1) if n > 0 else 0
    v = float(d @ d) / n
    for k in range(1, b + 1):
        v += 2.0 * (1 - k / (b + 1)) * float(d[k:] @ d[:-k]) / n
    return math.sqrt(max(v, 1e-24))


def monitor(x, tstar=DEFAULT["tstar"], alpha=DEFAULT["alpha"], burn=DEFAULT["burn"],
            threshold=DEFAULT["threshold"]):
    """Same contract as lab.anytime.monitor, using this module's long_run_sd."""
    x = np.asarray(x, float)
    rho, _ = tune_rho(tstar, alpha)
    out, first = [], None
    for n in range(1, len(x) + 1):
        if n < burn:
            out.append(None)
            continue
        s = float(x[:n].sum()) / long_run_sd(x[:n])
        le = float(halfnormal_log_e([s], n, rho)[0])
        out.append(le)
        if first is None and le >= math.log(threshold):
            first = n
    return {"log_e": out, "first_cross": first, "rho": rho}
