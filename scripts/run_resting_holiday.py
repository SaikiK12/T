"""R1424 (M646), `experiments/resting_holiday_v1/PREREG.md`: R1422's waiting orders over the seven long week-ends of 2026 (three closed days instead of two), never read before. One read.

usage: python scripts/run_resting_holiday.py count     contracts alive on each long week-end, no price
       python scripts/run_resting_holiday.py read      the answer, once"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_busy_weekend as busy                                                  # noqa: E402
import run_late_hours as late                                                    # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE = ROOT / "experiments/resting_holiday_v1"
SHUT = {"Martin Luther King": "2026-01-17", "Presidents": "2026-02-14", "Good Friday": "2026-04-03", "Memorial Day": "2026-05-23",
        "Juneteenth": "2026-06-19", "Independence Day": "2026-07-03", "Labor Day": "2026-09-05"}      # first of the three closed days, 00:00 UTC


def panel(p, first, bars=18):
    """R1422's panel for a closure that starts at `first`, 00:00 UTC, and lasts `bars` four-hour bars. Column 0 ends at the start; the last column is the bar after the closure."""
    px, s = {c: g.set_index("t") for c, g in p.groupby("coin")}, int(pd.Timestamp(first).value // 10 ** 6)
    at = [s + (k - 1) * rest.BAR for k in range(bars + 2)]
    names = [c for c, g in px.items() if g.index.min() <= s - 7 * 24 * rest.HOUR and g.n.get(at[0], 0) > 0]
    c, h, lo = (np.stack([px[n][k].reindex(at).to_numpy(float) for n in names]) for k in "chl")
    c = pd.DataFrame(c).ffill(axis=1).to_numpy()
    h, lo = np.where(np.isnan(h), c, h), np.where(np.isnan(lo), c, lo)
    c, h, lo = (1e4 * np.log(x / c[:, :1]) for x in (c, h, lo))
    return names, c, h, lo, np.median(c, 0)


def fills(key, names, c, h, lo, m, away=rest.AWAY, through=rest.THROUGH):
    """R1422's `fills` for a closure of any length."""
    out, end = [], c.shape[1] - 1
    for i, n in enumerate(names):
        for side in (1, -1):
            for k in range(1, end):
                at = m[k - 1] - side * away
                if side * (c[i, k - 1] - at) <= 0:
                    at = c[i, k - 1]
                if side * ((lo if side > 0 else h)[i, k] - at) < -through:
                    bare = side * (c[i, end] - at)
                    out.append((key, n, side, k, bare - side * (m[end] - m[k]), bare))
                    break
    return pd.DataFrame(out, columns="friday coin side bar gain bare".split())


def read(lane=LANE, p=None):
    out = Path(lane) / "results/read.txt"
    if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    if out.exists():
        sys.exit("already read")
    p = busy.panel("ask")[0] if p is None else p
    w = {pd.Timestamp(d): panel(p, d) for d in SHUT.values()}
    q, weeks = pd.concat([fills(f, *x) for f, x in w.items()]), sorted(w)
    each = (q.groupby("friday").gain.mean() - rest.COST - rest.HEDGE).reindex(weeks, fill_value=0.)
    a, ideal = rest.account(q, weeks), rest.account(q, weeks, "gain", rest.COST + rest.HEDGE)
    top = q.groupby("coin").gain.sum().nlargest(5).index
    size = q.groupby("friday").size().reindex(weeks, fill_value=0)
    text = [f"word (decides): {rest.word(each) if len(q) else 'none, no fill'}", f"{len(weeks)} long week-ends, {len(q)} fills",
            late.line("after costs, ideal hedge, bp a fill, mean of the week-end", each),
            late.line("  without its five best contracts", (q[~q.coin.isin(top)].groupby("friday").gain.mean() - rest.COST - rest.HEDGE).reindex(weeks, fill_value=0.)),
            rest.line("account, no hedge, bp of capital", a), rest.line("account, ideal hedge", ideal),
            f"fills: {(q.gain > 0).mean():.0%} above zero, middle {q.gain.median():+.0f}, worst {q.gain.min():+.0f}, best {q.gain.max():+.0f}"]
    text += [f"  {n:20s} {len(w[pd.Timestamp(d)][0]):2d} contracts, {size[pd.Timestamp(d)]:2d} fills, {each[pd.Timestamp(d)]:+5.0f} a fill, account {a[pd.Timestamp(d)]:+5.0f}" for n, d in SHUT.items()]
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


def count():
    p = busy.panel("ask")[0]
    print({n: len(panel(p, d)[0]) for n, d in SHUT.items()})


if __name__ == "__main__":
    {"count": count, "read": read}[sys.argv[1]]()
