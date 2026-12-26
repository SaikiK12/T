"""R946 x_ruleseq_v1: forward judging rules compared on made-up books at one false-pass rate (PREREG).

usage: python scripts/run_x_ruleseq.py [--paths 20000]
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import anytime, prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_ruleseq_v1"
DAYS, FALL, MEANS = 180, -300.0, (0.0, 1.13, 3.33, 6.65)
PRIOR = (3.33, 3.33)
RHO = None  # the e-value's mixing sd, tuned once (lab.anytime)


def parent_noise() -> np.ndarray:
    x = pd.read_csv(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv").net_1x.to_numpy(float) * 1e4
    return x - x.mean()


def blocks(noise: np.ndarray, paths: int, rng, block: int = 10) -> np.ndarray:
    start = rng.integers(len(noise), size=(paths, (DAYS + block - 1) // block))
    return noise[(start[:, :, None] + np.arange(block)).reshape(paths, -1)[:, :DAYS] % len(noise)]


def book(shape: str, paths: int, rng, noise: np.ndarray) -> np.ndarray:
    """(paths, DAYS) of noise with mean 0, in bp; the true mean is added by the caller."""
    if shape == "S":
        return blocks(noise, paths, rng)
    if shape == "C":
        return np.where(rng.random((paths, DAYS)) < 0.05, 78.5, -4.13)
    if shape == "H":
        return np.where(rng.random((paths, DAYS)) < 0.02, -126.0, 2.57)
    if shape == "pooled":
        common, one, two = (blocks(noise, paths, rng) for _ in range(3))
        return np.sqrt(0.4) * common + np.sqrt(0.6) * (one + two) / 2
    raise ValueError(shape)


class Sums:
    """Running sums that give the mean and the Bartlett long-run variance of the first n days of every path."""

    def __init__(self, x: np.ndarray, lags: int = 10):
        self.x, self.cum = x, np.cumsum(x, axis=1)
        self.square = np.cumsum(x * x, axis=1)
        self.cross = {k: np.cumsum(x[:, k:] * x[:, :-k], axis=1) for k in range(1, lags + 1)}
        peak = np.maximum.accumulate(np.maximum(self.cum, 0.0), axis=1)
        self.fall = np.minimum.accumulate(self.cum - peak, axis=1)

    def total_square(self, n: int, lag: int) -> tuple[np.ndarray, np.ndarray]:
        """(mean, sum z^2 + 2 sum of Bartlett-weighted autocovariance sums) over the first n days."""
        cum = self.cum
        mean = cum[:, n - 1] / n
        total = self.square[:, n - 1] - n * mean**2
        for k in range(1, min(lag, n - 1) + 1):
            later = cum[:, n - 1] - cum[:, k - 1]  # x[k..n-1]
            earlier = cum[:, n - k - 1]            # x[0..n-k-1]
            auto = self.cross[k][:, n - k - 1] - mean * (later + earlier) + (n - k) * mean**2
            total = total + 2.0 * (1.0 - k / (lag + 1.0)) * auto
        return mean, np.maximum(total, 1e-12)

    def t(self, n: int, lag: int = 10) -> tuple[np.ndarray, np.ndarray]:
        mean, total = self.total_square(n, lag)
        return mean, mean / (np.sqrt(total) / n)


def eligible(s: Sums, n: int) -> np.ndarray:
    """Paths that may still pass on day n: no fall under the limit yet, and above zero at day 90 once past it."""
    ok = s.fall[:, n - 1] > FALL
    if n > 90:
        ok &= s.cum[:, 89] > 0
    return ok


def statistics(s: Sums, rule: str) -> tuple[list[int], np.ndarray]:
    """(look days, (paths, looks) statistic of `rule`, -inf where a path may not pass)."""
    if rule == "R0":
        days, values = [90, 180], [s.t(n)[1] for n in (90, 180)]
    elif rule == "R1":
        days, values = [180], [s.t(180)[1]]
    elif rule == "R2":
        days = [60, 90, 120, 150, 180]
        values = [s.t(n)[1] / np.sqrt(DAYS / n) for n in days]
    elif rule == "R3":
        days, values = list(range(30, DAYS + 1)), []
        for n in days:
            mean, total = s.total_square(n, int(np.floor(n ** (1 / 3))))
            scaled = s.cum[:, n - 1] / np.sqrt(total / n)
            values.append(anytime.halfnormal_log_e(scaled, n, RHO))
    elif rule == "R4":
        days, values = list(range(30, DAYS + 1, 10)), []
        for n in days:
            mean, total = s.total_square(n, 10)
            var = total / n**2
            gain = 1.0 / (1.0 / PRIOR[1] ** 2 + 1.0 / var)
            post = gain * (PRIOR[0] / PRIOR[1] ** 2 + mean / var)
            values.append(post / np.sqrt(gain))  # P(mu > 0) is its normal cdf: same order, same threshold
    else:
        raise ValueError(rule)
    stat = np.column_stack(values)
    stat[~np.column_stack([eligible(s, n) for n in days])] = -np.inf
    return days, stat


def passes(days: list[int], stat: np.ndarray, bar: float) -> tuple[float, float]:
    """(share of paths that pass, mean day of the pass among them)."""
    hit = stat >= bar
    any_hit = hit.any(axis=1)
    first = np.asarray(days)[hit.argmax(axis=1)]
    return float(any_hit.mean()), float(first[any_hit].mean()) if any_hit.any() else float("nan")


def reference(s: Sums) -> tuple[float, float]:
    """R514 as written: each day from 30 to 60, FAIL at or below zero, else PASS at t (lag 5) >= 2."""
    paths = s.x.shape[0]
    open_, day = np.ones(paths, bool), np.zeros(paths)
    for n in range(30, 61):
        mean, t = s.t(n, 5)
        win = open_ & (mean > 0) & (t >= 2.0)
        day[win] = n
        open_ &= ~win & (mean > 0)
    won = day > 0
    return float(won.mean()), float(day[won].mean()) if won.any() else float("nan")


def run(paths: int, out: Path | None = None) -> dict:
    global RHO
    RHO = anytime.tune_rho(90.0, 0.025)[0]
    noise = parent_noise()
    rows = []
    size = np.random.default_rng([946, 1])
    calib = Sums(book("S", paths, size, noise))
    days, stat = statistics(calib, "R0")
    alpha = passes(days, stat, 2.5)[0]
    bars = {"R0": 2.5}
    for rule in ("R1", "R2", "R3", "R4"):
        best = statistics(calib, rule)[1].max(axis=1)
        bars[rule] = float(np.quantile(best, 1 - alpha, method="higher"))
    for i, shape in enumerate(("S", "C", "H", "pooled")):
        rng = np.random.default_rng([946, 2, i])
        noise_block = book(shape, paths, rng, noise)
        for mu in MEANS:
            s = Sums(noise_block + mu)
            for rule in ("R0",) if shape == "pooled" else ("R0", "R1", "R2", "R3", "R4"):
                share, day = passes(*statistics(s, rule), bars[rule])
                rows.append({"shape": shape, "mu": mu, "rule": rule, "pass": share, "day": day})
            if shape != "pooled":
                share, day = reference(s)
                rows.append({"shape": shape, "mu": mu, "rule": "R514", "pass": share, "day": day})
    table = pd.DataFrame(rows)
    at = {(r["shape"], r["mu"], r["rule"]): (r["pass"], r["day"]) for _, r in table.iterrows()}
    verdict = {}
    for rule in ("R1", "R2", "R3", "R4"):
        p, d = at["S", 3.33, rule]
        p0, d0 = at["S", 3.33, "R0"]
        better = p >= p0 + 0.05 or (p >= p0 - 0.02 and d <= 0.75 * d0)
        safe = all(at[sh, 0.0, rule][0] <= at[sh, 0.0, "R0"][0] + 0.01 for sh in ("C", "H"))
        verdict[rule] = bool(better and safe)
    result = {"alpha": alpha, "bars": bars, "rho": RHO, "beats": verdict, "table": table}
    if out is not None:
        out.mkdir(exist_ok=True)
        table.to_csv(out / "table.csv", index=False, float_format="%.4f", lineterminator="\n")
        with (out / "bars.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["rule", "bar", "beats_R0"])
            w.writerow(["false_pass_R0_calibration", f"{alpha:.4f}", ""])
            for rule, bar in bars.items():
                w.writerow([rule, f"{bar:.4f}", verdict.get(rule, "")])
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=20000)
    a = ap.parse_args(argv)
    prereg.verify(LANE / "PREREG.md")
    r = run(a.paths, LANE / "results")
    print(f"R0 false pass on S (calibration): {r['alpha']:.3%}; rho {r['rho']:.3f}; bars "
          + ", ".join(f"{k} {v:.3f}" for k, v in r["bars"].items()))
    t = r["table"]
    for shape in ("S", "C", "H", "pooled"):
        part = t[t["shape"] == shape]
        print(f"\n{shape}: pass rate (mean day of pass)")
        for rule in part.rule.unique():
            cells = part[part.rule == rule].sort_values("mu")
            print(f"  {rule:5} " + "  ".join(f"mu {c.mu:4.2f}: {c['pass']:6.1%} ({c.day:3.0f})" for _, c in cells.iterrows()))
    print("\nbeats R0:", r["beats"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
