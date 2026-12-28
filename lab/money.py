"""The money rule of 2026-12-22 (docs/GATES_ADDENDA.md), adopted on 2026-12-26 on the owner's delegation.

Stake only while the mean is two standard errors above zero with one imagined worst loss added to the record, on at
least 20 results. Results that lean on each other are summed by week first, and the imagined loss then counts twice, as
tested in `scripts/rule_check.py` (`gate`, `turn`, `lean`). The stake is 20% divided by the worst loss, never more
than all of the card's maximum. Read again as results come: under two errors, the stake is zero.

Added at adoption, stricter only: the imagined loss is never smaller than the worst result already seen.
`lab.gate.go_real()` stays for the lanes frozen with it and is printed beside, without deciding.
"""
import numpy as np

BAR, MIN_RESULTS, AT_RISK = 2.0, 20, 0.20


def decide(returns, worst_loss: float, week=None) -> dict:
    """returns: scored paper results as fractions of the stake at 1x, oldest first. worst_loss: the largest single loss
    one can imagine, a positive fraction, written on the card before the first paper result. week: one key per result,
    given when results of a same week lean on each other."""
    r = np.asarray(returns, dtype=float)
    if r.ndim != 1 or not np.isfinite(r).all():
        raise ValueError("returns must be a finite one-dimensional series")
    if not 0 < worst_loss <= 1:
        raise ValueError("worst_loss must be a fraction of the stake in (0, 1]")
    worst = max(float(worst_loss), -float(r.min()) if r.size else 0.0)
    imagined = worst
    if week is not None:
        keys = list(week)
        if len(keys) != r.size:
            raise ValueError("week must give one key per result")
        sums: dict = {}
        for key, value in zip(keys, r):
            sums[key] = sums.get(key, 0.0) + value
        r, imagined = np.array(list(sums.values())), 2 * worst
    t = float("nan")
    if r.size:
        z = np.append(r, -imagined)
        t = float(z.mean() * np.sqrt(z.size) / max(z.std(ddof=1), 1e-9))
    passed = bool(r.size >= MIN_RESULTS and t >= BAR)
    return {"pass": passed, "stake": min(1.0, AT_RISK / worst) if passed else 0.0, "n": int(r.size), "t": t,
            "worst": worst}
