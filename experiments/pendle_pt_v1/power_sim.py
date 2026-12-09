"""R549 power, on the decision as written (scripts/run_pendle_pt.py decide), from assumed inputs only.

Every input here is assumed, none measured:
- positions N and issuers K (argv); issuer sizes skewed (weight 1/k^0.8), as a few issuers list many markets;
- implied ~ U(8%, 18%) a year, days held ~ U(45, 270);
- an issuer fails during the sample with probability q; each of its positions is hit with probability HIT (0.5 by
  default: a position that matured before the failure escapes); a hit recovers 1 - L of face, L ~ U(0.5, 0.99);
  HIT 0.1 gives the sparse-hit books where the null refits with s = 1 (critic 2, B4);
- 50 bp a position; one price reading (missing prices are not simulated);
- failures independent across issuers, the same assumption as the runner's null (contagion is not simulated).
q is set so that the true book yield is each target in bp per capital-day. Each repetition runs the runner's own
decision: null_draws (B = 1,000 here, 10,000 in the run), top_trim, leave_out and decide.
Monte Carlo error at 400 repetitions is about ±0.025.

Usage: python experiments/pendle_pt_v1/power_sim.py N K [reps] [hit] [targets]
       python experiments/pendle_pt_v1/power_sim.py universe FRAC [reps] [hit] [targets]
targets is a comma list of true yields in bp/day (default 3,2,1.52,1,0); the forecast uses the bins' midpoints.
The second form takes the issuers and their market counts from universe.csv (fixed fields only; the book's type-0
markets) and keeps each market with probability FRAC, the share that the filter is assumed to buy.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import run_pendle_pt as rp  # noqa: E402

UNIVERSE = sys.argv[1:2] == ["universe"]
if UNIVERSE:
    import csv
    with open(Path(__file__).with_name("universe.csv")) as f:
        LABELS = [r["issuer"] for r in csv.DictReader(f) if r["asset_type"] == "0"]
    FRAC = float(sys.argv[2])
    N, K = round(len(LABELS) * FRAC), len(set(LABELS))
else:
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 50
REPS = int(sys.argv[3]) if len(sys.argv) > 3 else 400
HIT = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
TARGETS = [float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else [3.0, 2.0, 1.52, 1.0, 0.0]
B = 1000
C = 1 + rp.COST_1X


def draw(rng, n, k, q, real=False):
    if real:
        ids = {x: i for i, x in enumerate(sorted(set(LABELS)))}
        keep = rng.random(len(LABELS)) < FRAC
        iss = np.array([ids[x] for x, kept in zip(LABELS, keep) if kept])
        n, k = len(iss), len(ids)
    else:
        w = 1 / np.arange(1, k + 1) ** 0.8
        iss = rng.choice(k, size=n, p=w / w.sum())
    imp = rng.uniform(0.08, 0.18, n)
    days = rng.uniform(45, 270, n)
    p0 = (1 + imp) ** (-days / 365)
    failed = rng.random(k) < q
    hit = failed[iss] & (rng.random(n) < HIT)
    e = np.where(hit, 1 - rng.uniform(0.5, 0.99, n), 1.0)
    return iss, days, e / (p0 * C) - 1, 1 / (p0 * C), e


def true_y(q, rng):
    _, d, r, _, _ = draw(rng, 400_000, 4000, q)
    return 1e4 * r.mean() / d.mean()


def main():
    rng = np.random.default_rng(549)
    y0, y1 = true_y(0.0, rng), true_y(1.0, rng)
    slope = y0 - y1
    print(f"{'universe issuers, ' if UNIVERSE else ''}assumed N={N} K={K} hit share {HIT}; "
          f"true Y with no failure {y0:.2f} bp/day, with every issuer failed {y1:.2f}")
    print("| true Y (bp/day) | q (issuers failing) | P(PROMISING) | P(CLOSED) | P(OPEN) |")
    print("|---|---|---|---|---|")
    for target in TARGETS:
        q = (y0 - target) / slope
        if not 0 <= q <= 1:
            print(f"| {target} | unreachable | | | |")
            continue
        tally = {"PROMISING": 0, "CLOSED": 0, "OPEN": 0}
        for _ in range(REPS):
            iss, d, r, w, e = draw(rng, N, K, q, real=UNIVERSE)
            ps = [{"issuer": int(i), "days": float(a), "r": float(b), "w": float(c), "r0": float(c) - 1,
                   "e": float(f)} for i, a, b, c, f in zip(iss, d, r, w, e)]
            y = rp.y_bp(ps)
            null, _, _ = rp.null_draws(ps, b=B, seed=int(rng.integers(1 << 31)))
            l2o, _ = rp.leave_out(ps)
            v = rp.decide(y, null, y, null, rp.top_trim(ps), l2o, rp.y_bp(ps, "r0"))[0]
            tally["CLOSED" if v.startswith("CLOSED") else v] += 1
        print(f"| {target:.2f} | {q:.3f} | {tally['PROMISING'] / REPS:.2f} | {tally['CLOSED'] / REPS:.2f} | "
              f"{tally['OPEN'] / REPS:.2f} |")


if __name__ == "__main__":
    main()
