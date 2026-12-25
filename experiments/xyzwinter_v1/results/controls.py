"""After the read, no word: is R1400's gain a bounce of the last trade, or does it come when outside prices return?
The same book played at every other four-hour mark of the week-end, on the winter's candles and on the seen ones. python experiments/xyzwinter_v1/results/controls.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import run_xyzwinter as W  # noqa: E402

H = 3_600_000


def at(p, days, entry, hold=4):
    """Move from Saturday 00:00 UTC to `entry` hours later, then the return over the next `hold` hours, from the last trade and from the next one."""
    out = []
    px = {c: g.set_index("t") for c, g in p.groupby("coin")}
    for f in days:
        s = int(pd.Timestamp(f).value // 10 ** 6)
        for c, g in px.items():
            ends = [s + W.DAY + h * H - W.BAR for h in (0, entry, entry + hold)]
            if g.index.min() <= s - 6 * W.DAY and all(t in g.index and g.n[t] > 0 for t in ends):
                a, b, x = (g.loc[t] for t in ends)
                o = g.o.get(ends[1] + W.BAR, np.nan)
                out.append((pd.Timestamp(f), c, 1e4 * np.log(b.c / a.c), 1e4 * (x.c / b.c - 1), 1e4 * (x.c / o - 1), b.n, b.v * b.c))
    return pd.DataFrame(out, columns="friday coin move after after_next n usd".split())


def show(lab, p, days):
    print(lab)
    for h in (12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60):
        d = at(p, days, h)
        x, y = W.book(d).gross, W.book(d, "after_next").gross
        when = pd.Timestamp("2026-01-03") + pd.Timedelta(hours=h)
        print(f"  {when:%A %H:%M} UTC: {len(x):2d} week-ends, before costs {x.mean():+6.1f} bp (t {W.tstat(x):+.2f}), from the next trade {y.mean():+6.1f} (t {W.tstat(y):+.2f})" + ("   <- the rule" if h == 48 else ""))


def seen():
    """The candles of the week-ends R462 had read (April 24 to September 28, 2026), fetched before the freeze for the design."""
    f = W.DATA / "seen.parquet"
    if not f.exists():
        ms = lambda x: int(pd.Timestamp(x).value // 10 ** 6)
        rows = [r for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin for r in W.candles(c, ms("2026-04-24"), ms("2026-09-29"))]
        W.DATA.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows, columns="coin t o h l c v n".split()).to_parquet(f, index=False)
    return pd.read_parquet(f)


if __name__ == "__main__":
    w, s = pd.read_parquet(W.DATA / "winter.parquet"), seen()
    show("winter, December 2025 to April 2026", w, W.days(W.FIRST, W.LAST))
    show("May to September 2026", s, W.days("2026-05-01", "2026-09-25"))
    d = at(w, W.days(W.FIRST, W.LAST), 48)
    for lab, p, days in (("winter", w, W.days(W.FIRST, W.LAST)), ("May to September", s, W.days("2026-05-01", "2026-09-25"))):
        d, early = at(p, days, 48), at(p, days, 44, 8)[["friday", "coin", "move"]]
        cut = d.drop(columns="move").merge(early, on=["friday", "coin"])
        print(f"{lab}: choice made four hours earlier, same entry and exit: " + "; ".join(f"{k} {W.book(cut, c).gross.mean():+.1f} bp before costs (t {W.tstat(W.book(cut, c).gross):+.2f}, {len(W.book(cut, c))} week-ends)" for k, c in (("last trade", "after"), ("next trade", "after_next"))))
        back = [W.book(at(p, days, h), k).gross.mean() for k in ("after", "after_next") for h in range(12, 61, 4) if h != 48]
        print(f"  mean of the twelve other hours: {np.mean(back[:12]):+.1f} bp from the last trade, {np.mean(back[12:]):+.1f} from the next")
        b = W.book(d)
        d["rel"] = d.move - d.groupby("friday").move.transform("median")
        t = d[(d.rel.abs() >= W.MOVE) & d.friday.isin(b.index)].copy()
        busy = t.usd >= t.usd.median()
        for name, g in (("every trade counted once", t), ("the busier half (over %.0f dollars traded in the four hours before)" % t.usd.median(), t[busy]), ("the thinner half", t[~busy]), ("bought", t[t.rel < 0]), ("sold", t[t.rel > 0])):
            for c in ("after", "after_next"):
                x = -np.sign(g.rel) * g[c]
                u = (x - x.mean()).groupby(g.friday).sum()
                print(f"  {name}, {'last' if c == 'after' else 'next'} trade: {x.mean():+.1f} bp before costs (error {(u @ u) ** .5 / len(x):.1f} with week-ends kept whole, {len(x)} trades)")
        few = b.trades <= 3
        print(f"  week-ends with more than 3 trades: {(b.gross[~few] - W.COST).mean():+.1f} bp after costs ({(~few).sum()}, t {W.tstat(b.gross[~few] - W.COST):+.2f})")
