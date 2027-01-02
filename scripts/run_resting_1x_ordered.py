"""Corrected time order for R1457. The frozen runner `scripts/run_resting_1x.py` is left as frozen.

`minute` is counted from the start of the fill's own four-hour bar. The frozen walk sorted by minute first, so a fill
late in the weekend could be taken before an earlier bar. This file sorts by bar, then minute, then coin, then side,
and holds a line only after it has opened.

usage: python scripts/run_resting_1x_ordered.py insample
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lab.prereg import verify                                                     # noqa: E402
import run_resting_1x as frozen                                                  # noqa: E402
import run_resting_fwd as F                                                      # noqa: E402

LANE = ROOT / "experiments/resting_1x_v1"


def walk(fills, panels, share=frozen.SHARE, cap=frozen.CAPITAL, enforce=True):
    """First come, first served in true time order. A line is held only after its own fill."""
    notional = share * cap
    taken = []
    for start, g in fills.groupby("start", sort=True):
        g = g.sort_values(["bar", "minute", "coin", "side"], kind="mergesort")
        held = []                                                                # (open_bar, open_minute, release_bar, notional)
        panel = panels[pd.Timestamp(start)]
        names, c, h, lo, m = panel
        for r in g.itertuples(index=False):
            now = (int(r.bar), float(r.minute))
            held = [x for x in held if (x[0], x[1]) <= now and (x[2] is None or x[2] > r.bar)]
            gross = sum(x[3] for x in held)
            if enforce and gross + notional > cap + 1e-9:
                continue
            i = names.index(r.coin)
            gap = max(frozen.side_gap(c[i, r.bar - 1], m[r.bar - 1], r.side), 0.)
            at = c[i, r.bar - 1] - r.side * gap
            release = frozen.knock_bar(panel, r.coin, r.side, r.bar, at)
            held.append((int(r.bar), float(r.minute), release, notional))
            taken.append(r)
    return pd.DataFrame(taken, columns=fills.columns) if taken else fills.iloc[0:0]


def robustness(served, panels, days, walk_fn):
    capped_fills = walk_fn(served, panels, enforce=True)
    capped = frozen.account(capped_fills, days)
    best = capped.nlargest(5).index
    without_best = capped.drop(best)
    if len(capped_fills):
        contrib = (frozen.SHARE * (capped_fills.bare - frozen.COST)).groupby(capped_fills.coin).sum()
        top = contrib.max()
        largest = sorted(contrib[contrib == top].index)[0]
    else:
        largest = ""
    without_coin = frozen.account(walk_fn(served[served.coin != largest], panels, enforce=True), days) if largest else capped
    return capped_fills, capped, without_best, largest, without_coin


def report(p, days):
    raw = frozen.served_rows(p, days)
    served = raw[raw.beyond >= frozen.SERVED].copy()
    panels = frozen.panels_of(p, days)
    uncapped = frozen.account(served, days)
    old_fills, old, old_best, old_coin, old_without = robustness(served, panels, days, frozen.walk)
    new_fills, new, new_best, new_coin, new_without = robustness(served, panels, days, walk)
    touched = int(((raw.beyond > 0) & (raw.beyond < frozen.SERVED)).sum())
    text = [
        "label for the published 4.32: leverage 1, in-sample only, young venue (trade.xyz), excluded from real-money ranking; not a new lane",
        "shrink study young-venue median 0.08 (docs/reviews/shrink_20270102/README.md:11)",
        f"opened weekends: {len(days)}, {days[0][0].date()} to {days[-1][0].date()}",
        f"frozen size: SHARE {frozen.SHARE:.2f} of capital a fill (scripts/run_resting_fwd.py:25); notional {frozen.SHARE * frozen.CAPITAL:.0f} EUR; gross cap {frozen.CAPITAL:.0f} EUR",
        f"700 $ served {len(served)} of {len(raw)} {len(served) / max(len(raw), 1):.0%} {frozen.rest.line('', uncapped).strip()}",
        frozen.line("no cap, 700 $ served (must match served.txt:4)", uncapped),
        "wrong order: frozen walk sorted by minute inside the bar, not by time",
        frozen.line("gross cap 2,000 EUR, wrong order", old),
        f"wrong order beside 4.32: {frozen.euros(old):+.2f} EUR a day against {frozen.euros(uncapped):+.2f} with no cap | in-sample, already-opened data, not a test",
        frozen.line("  wrong order, without the five best weekends", old_best),
        frozen.line(f"  wrong order, without the largest coin ({old_coin})", old_without),
        frozen.line("  wrong order, costs x1", frozen.account(old_fills, days, cost=frozen.COST)),
        frozen.line("  wrong order, costs x2", frozen.account(old_fills, days, cost=2 * frozen.COST)),
        frozen.line("  wrong order, costs x3", frozen.account(old_fills, days, cost=3 * frozen.COST)),
        f"wrong order taken: {len(old_fills)}; peak fills {int(old_fills.groupby('start').size().max()) if len(old_fills) else 0}",
        "corrected order: bar, then minute, then coin, then side",
        frozen.line("gross cap 2,000 EUR, first come first served", new),
        f"capped beside 4.32: {frozen.euros(new):+.2f} EUR a day against {frozen.euros(uncapped):+.2f} with no cap | in-sample, already-opened data, not a test",
        frozen.line("  without the five best weekends", new_best),
        frozen.line(f"  without the largest coin ({new_coin})", new_without),
        frozen.line("  costs x1", frozen.account(new_fills, days, cost=frozen.COST)),
        frozen.line("  costs x2", frozen.account(new_fills, days, cost=2 * frozen.COST)),
        frozen.line("  costs x3", frozen.account(new_fills, days, cost=3 * frozen.COST)),
        f"cash: 0.24 EUR a day on 2,000 | corrected {frozen.euros(new):+.2f} | wrong order {frozen.euros(old):+.2f} | no cap {frozen.euros(uncapped):+.2f}",
        f"corrected taken: {len(new_fills)} of {len(served)}; peak fills {int(new_fills.groupby('start').size().max()) if len(new_fills) else 0}",
        f"touched but not served, dropped before the cap: {touched} of {len(raw)}",
        "limit: a knock in the same bar as a later fill frees the place even if the knock is after that fill (optimistic)",
    ]
    return "\n".join(text), uncapped, old, new


def insample():
    verify(LANE / "PREREG.md")
    text, _, _, _ = report(frozen.load_candles(), frozen.opened_days())
    out = LANE / "results"
    out.mkdir(exist_ok=True)
    (out / "insample.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    {"insample": insample}[sys.argv[1]]()
