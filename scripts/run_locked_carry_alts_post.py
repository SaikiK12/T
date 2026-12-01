"""R536 post run (DEVIATIONS.md item 1): the frozen runner, re-run with one change to R335's calendar summary.

A calendar year with no eligible hour (a coin whose quarterlies were delisted) gets an empty calendar row instead of a
percentile of an empty array. The engine, the books, the checks and the verdict are the frozen code's. The PREREG and
every input hash are verified first. Output goes to experiments/locked_carry_alts_v1/results/ and post.log.

usage: python scripts/run_locked_carry_alts_post.py --run
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import run_locked_carry as L  # noqa: E402
from scripts import run_locked_carry_alts as A  # noqa: E402

_percentile = np.percentile


def _safe_percentile(a, q, *args, **kwargs):
    """np.percentile, but NaN for an empty array (a year with no eligible contract)."""
    if np.size(a) == 0:
        return np.nan
    return _percentile(a, q, *args, **kwargs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if not a.run:
        ap.error("use --run")
    L.np.percentile = _safe_percentile            # the only change (DEVIATIONS.md item 1)
    sys.argv = [sys.argv[0], "--run"]
    A.main()


if __name__ == "__main__":
    main()
