"""Corrected R1458 look. The frozen runner `scripts/run_resting_1x_fwd.py` is left as frozen.

The look prints every line PREREG.md:21 promises. It uses the corrected time order in `run_resting_1x_ordered.py`.
No price is read before 8 June 2027.

usage: python scripts/run_resting_1x_fwd_fixed.py look
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lab.prereg import verify                                                     # noqa: E402
import run_resting_1x as frozen                                                  # noqa: E402
import run_resting_1x_fwd as fwd                                                 # noqa: E402
import run_resting_1x_ordered as ordered                                         # noqa: E402
import run_resting_fwd as F                                                      # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE = ROOT / "experiments/resting_1x_fwd"
LOOK = "2027-06-08"
CASH = 0.24


def promised(a, taken, uncapped, days):
    """Every line R1458's page prints beside the word. `a` is the capped account, `uncapped` is R1425 with no cap."""
    best = a.nlargest(min(5, len(a))).index
    without_best = a.drop(best)
    if len(taken):
        contrib = (frozen.SHARE * (taken.bare - frozen.COST)).groupby(taken.coin).sum()
        top = contrib.max()
        largest = sorted(contrib[contrib == top].index)[0]
        without_coin = frozen.account(taken[taken.coin != largest], days)
    else:
        largest, without_coin = "", a
    return "\n".join([
        f"word (decides): {fwd.verdict(a)}",
        rest.line("gross cap 2,000 EUR", a),
        rest.line("  costs twice", frozen.account(taken, days, cost=2 * F.COST)),
        rest.line("  costs three times", frozen.account(taken, days, cost=3 * F.COST)),
        rest.line("  without the five best closures", without_best),
        rest.line(f"  without the largest coin ({largest})", without_coin),
        rest.line("  uncapped R1425 account", uncapped),
        f"cash: {CASH:.2f} EUR a day on 2,000",
        f"{len(a)} closures, {len(taken)} fills taken",
    ])


def accounts(p, days):
    fills = fwd.candle_fills(p, days)
    panels = frozen.panels_of(p, days)
    taken = ordered.walk(fills, panels, enforce=True) if len(fills) else fills
    uncapped = frozen.account(fills, days)
    return frozen.account(taken, days), taken, uncapped


def look(lane=LANE, now=None, parent=ROOT / "experiments/resting_fwd/results/look.txt", get=F.fetch):
    verify(Path(lane) / "PREREG.md")
    out, now = Path(lane) / "results/look.txt", now or datetime.now(timezone.utc)
    if f"{now:%Y-%m-%d}" < LOOK:
        sys.exit("not before 8 June 2027")
    if out.exists():
        sys.exit("already read")
    if not Path(parent).exists():
        sys.exit("R1425 reads first")
    p, _ = get(F.LAST)
    days = F.closures()
    a, taken, uncapped = accounts(p, days)
    text = promised(a, taken, uncapped, days)
    out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    {"look": look}[sys.argv[1]]()
