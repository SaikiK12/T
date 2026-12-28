"""Replay R1422's already-read week-ends at the measured maker-in taker-out cost.
Does not open a week-end from 13 November 2026. Fetches 4-hour candles only through 9 November 2026.

usage: python scripts/recost_resting_weekend.py
"""
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_busy_weekend as busy                                                  # noqa: E402
import run_late_hours as late                                                    # noqa: E402
import run_resting_weekend as r                                                  # noqa: E402
import run_xyzwinter as x                                                        # noqa: E402

DATA = late.DATA
MEASURED = 4.25                                                               # bp a fill, median maker-taker before Bruce, cost.txt
CHARGED = r.COST


def fetch_seen():
    DATA.mkdir(parents=True, exist_ok=True)
    late.fetch()
    winter = DATA / "winter.parquet"
    if not winter.exists():
        x.fetch()
    seen = DATA / "seen.parquet"
    if not seen.exists():
        # R1422's ask panel is winter plus autumn; listed() needs seen.parquet. Build it from the same public candles.
        ms = lambda s: int(pd.Timestamp(s).value // 10 ** 6)
        rows = []
        for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
            rows += x.candles(c, ms("2026-04-24"), ms("2026-09-16"))
            time.sleep(.3)
        pd.DataFrame(rows, columns="coin t o h l c v n".split()).to_parquet(seen, index=False)


def panel():
    fetch_seen()
    return busy.panel("ask")


def main():
    p, days = panel()
    w = r.panel(p, days)
    weeks, q = sorted(w), r.fills(w)
    charged = r.account(q, weeks, cost=CHARGED)
    measured = r.account(q, weeks, cost=MEASURED)
    twice = r.account(q, weeks, cost=2 * MEASURED)
    lines = [
        "R1422 replayed on its 26 week-ends, fetched again from public 4-hour candles to 9 November 2026",
        f"fills {len(q)}, week-ends {len(weeks)}",
        r.line(f"charged {CHARGED:.2f} bp a fill, as frozen", charged),
        r.line(f"measured maker-in taker-out {MEASURED:.2f} bp a fill", measured),
        r.line("measured cost twice", twice),
        f"gain from the cheaper cost: {measured.mean() - charged.mean():+.1f} bp of capital a week-end",
        f"word at the charged cost: {r.word(charged)}; at the measured cost: {r.word(measured)}",
    ]
    text = "\n".join(lines) + "\n"
    out = ROOT / "docs/reviews/better_bp_resting_20261228/recost.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
