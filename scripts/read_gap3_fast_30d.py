"""R527's 30-day look, as the December mapping decides (`docs/archive/december_decision_20261125.md`, addendum
2026-11-26b: "R527 at 20 days (10.9%): blocked; at 30 days its own row decides"; addendum 2026-12-15).

Written on 2026-12-15, after R527's PASS at 20 common days and before day 21 existed. The frozen reader
(`scripts/read_combined_gap3_fast.py`) stops at its first passing look, so it keeps returning the 20-day PASS; this
script applies the same §2 rule to the first 30 common scored days, with the frozen reader's own `combine`, lanes and
thresholds.

- PASS if NW t (lag 5) of the combined fund_book on the first 30 days >= 3.0 and their cumulative net_book > 0.
- FAIL if their mean fund_book <= 0, or if any lane's cumulative net_book falls below -3% on any day so far
  (addendum 12-09, point 3: a kill switch after a pass stops the stake).
- NOT CONFIRMED otherwise: no stake from R527; R510 and R509's looks decide the Kraken part.
- RUNNING before 30 common days.

usage: python scripts/read_gap3_fast_30d.py   (prints the count and the verdict only; writes nothing)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.stats import newey_west_t  # noqa: E402
from scripts import read_combined_gap3_fast as r527  # noqa: E402  (frozen: combine, lanes, T_MIN, NW_LAG, KILL)

K = 30


def decide30(c):
    nets = [x for x in c.columns if x.startswith("net_") and x != "net_book"]
    if len(c) and any((c[x].astype(float).cumsum() < r527.KILL).any() for x in nets):
        return "FAIL (a lane's kill switch)"
    if len(c) < K:
        return "RUNNING"
    f, x = c.fund_book.to_numpy(float)[:K], c.net_book.to_numpy(float)[:K]
    if newey_west_t(f, r527.NW_LAG)[2] >= r527.T_MIN and x.sum() > 0:
        return "PASS"
    if f.mean() <= 0:
        return "FAIL"
    return "NOT CONFIRMED"


def main():
    c = r527.combine(*r527.lanes())
    v = decide30(c)
    look = K if len(c) >= K else None
    print(json.dumps({"common_scored_days": int(len(c)), "look": look, "verdict": v}, indent=1))


if __name__ == "__main__":
    main()
