"""R563 amendment 1 (2026-12-17, before step 4's decision): a halted coin is not a card. See AMENDMENT_1.md.

replay.py stays frozen and is imported unchanged; this file replaces its `schedule` only. Each day's six cards are
still drawn by the frozen code from the same coins with the same seed, so no draw changes; a drawn coin whose last
complete UTC day before the decision time has zero quote volume (Binance halted it and kept printing flat bars) is
removed from that day's cards. Its call and trades are then refused, and score drops it from every set it reads.
Commands: `python amend1.py show|submit FILE|score`, the same arguments as replay.py.
"""
from functools import lru_cache

import replay as r

_frozen_schedule = r.schedule


def halted(sym, D):
    dd = r.daily(sym, D)
    return len(dd) == 0 or float(dd.qv.iloc[-1]) == 0.0


@lru_cache(maxsize=None)
def schedule(practice):
    return tuple((D, tuple(s for s in syms if not halted(s, D))) for D, syms in _frozen_schedule(practice))


r.schedule = schedule

if __name__ == "__main__":
    r.main()
