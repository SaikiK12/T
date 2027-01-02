"""R1458, `experiments/resting_1x_fwd/PREREG.md`: R1425's forward book with gross notional capped at 2,000 EUR. One look, from 8 June 2027.

usage: python scripts/run_resting_1x_fwd.py count     closures of the forward window, no price
       python scripts/run_resting_1x_fwd.py look      the answer, once, from 8 June 2027
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lab.prereg import verify                                                     # noqa: E402
import run_resting_1x as cap                                                     # noqa: E402
import run_resting_fwd as F                                                      # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE = ROOT / "experiments/resting_1x_fwd"
LOOK = "2027-06-08"


def candle_fills(p, days):
    rows = []
    for start, bars in days:
        w = hol.panel(p, start, bars)
        for i, (n, side, k, bare) in enumerate(F.book(w, F.steps(p, start, w[0]), F.dollars(p, start, w[0], bars + 1))):
            rows.append((pd.Timestamp(start), n, side, k, bare, 0., 800., float(k) + i / 1000.))
    cols = "start coin side bar bare price beyond minute".split()
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


def account_capped(p, days):
    fills = candle_fills(p, days)
    taken = cap.walk(fills, cap.panels_of(p, days), enforce=True) if len(fills) else fills
    return cap.account(taken, days), taken


def verdict(a):
    return rest.word(a)


def count():
    d = F.closures()
    print(len(d), "closures from", d[0][0].date(), "to", d[-1][0].date())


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
    a, taken = account_capped(p, days)
    text = "\n".join([
        f"word (decides): {verdict(a)}",
        rest.line("gross cap 2,000 EUR", a),
        rest.line("  costs twice", cap.account(taken, days, cost=2 * F.COST)),
        rest.line("  costs three times", cap.account(taken, days, cost=3 * F.COST)),
        f"{len(a)} closures, {len(taken)} fills taken",
    ])
    out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    {"count": count, "look": look}[sys.argv[1]]()
