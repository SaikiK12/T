"""R1421 (M643), `experiments/busy_weekend_v1/PREREG.md`: does the number of trades of the week-end tell news from a push? One formula, one read.
corrected move = relative move x square root(trades per bar in the week before / trades per bar this week-end), both against the week-end's middle contract.

usage: python scripts/run_busy_weekend.py design    the learning week-ends (1 May to 11 September 2026): every variable tried, size, power
       python scripts/run_busy_weekend.py read      the 26 other week-ends, once"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_late_hours as late                                                    # noqa: E402

LANE = ROOT / "experiments/busy_weekend_v1"
LEARN = ("2026-05-01", "2026-09-11")                                             # Fridays that gave the formula
ASK = (("2025-12-05", "2026-04-24"), ("2026-09-18", "2026-11-06"))               # Fridays that judge it
MOVE, POWER, CAP = 50., .5, 2.                                                   # bp that trades; exponent; the correction stays between 1/CAP and CAP
BAR, HOUR = late.BAR, late.HOUR


def weekends(a, b):
    import run_xyzwinter as x
    return x.days(a, b)


def activity(p, days):
    """log of (trades per bar from Saturday 00:00 to Monday 00:00 UTC, over trades of the middle bar of the seven days before). A bar without a trade counts as zero."""
    px, out = {c: g.set_index("t").n for c, g in p.groupby("coin")}, []
    for f in days:
        s = int(pd.Timestamp(f).value // 10 ** 6) + 24 * HOUR
        for c, n in px.items():
            before, during = n[(n.index >= s - 7 * 24 * HOUR) & (n.index < s)], n[(n.index >= s) & (n.index < s + 48 * HOUR)]
            if len(before) and len(during):
                out.append((pd.Timestamp(f), c, np.log((during.sum() / 12 + 1) / (before.median() + 1))))
    return pd.DataFrame(out, columns=["friday", "coin", "busy"])


def table(p, days):
    d = late.moves(p, days)
    d = late.table(d, d).merge(activity(p, days), on=["friday", "coin"])
    d["busy"] -= d.groupby("friday").busy.transform("median")
    d["corrected"] = d.rel * np.exp(-POWER * d.busy).clip(1 / CAP, CAP)
    return d


def book(d, col, by_size=True):
    """Buy what is MOVE or more under the middle, sell what is as much above, half the money on each side; amounts follow the size of `col`.
    Bp of the gross amount before costs, one number a week-end; 0 when a side is empty."""
    out = {}
    for f, g in d.groupby("friday"):
        side = [g[g[col] <= -MOVE], g[g[col] >= MOVE]]
        w = [s[col].abs() if by_size else s[col] * 0 + 1 for s in side]
        out[f] = (np.average(side[0].after, weights=w[0]) - np.average(side[1].after, weights=w[1])) / 2 if len(side[0]) and len(side[1]) else 0.
    return pd.Series(out)


def word(x):
    """x: corrected book less today's, one number a week-end."""
    if x.mean() <= 0:
        return "NO HELP"
    return "HELPS" if late.tstat(x) >= student.ppf(.95, len(x) - 1) else "UNDECIDED"


def interaction(d):
    """after = a x rel + b x (rel x busy): b above 0 means that a busy week-end's move stays. Errors by week-end."""
    x = np.stack([d.rel.clip(-500, 500), d.rel.clip(-500, 500) * d.busy], 1)
    y, a = d.after.clip(-800, 800).to_numpy(), np.linalg.inv(x.T @ x)
    b = a @ x.T @ y
    u = pd.DataFrame(x * (y - x @ b)[:, None]).groupby(d.friday.to_numpy()).sum().to_numpy()
    return b, np.sqrt(np.diag(a @ u.T @ u @ a))


def report(d):
    a, b = book(d, "rel"), book(d, "corrected")
    s, e = interaction(d)
    k = late.trades(d)
    thirds = k.groupby(pd.qcut(k.busy, 3, labels=["quiet", "middle", "busy"]), observed=True).after.agg(["mean", "size"])
    return [f"word (decides): {word(b - a)}", f"{len(d)} contract-week-ends, {len(k)} trades of today's rule", late.line("corrected less today's rule, amounts by size", b - a),
            late.line("  today's rule by size, before costs", a), late.line("  corrected", b), late.line("equal amounts, corrected less today's", book(d, "corrected", False) - book(d, "rel", False)),
            f"interaction (move x busy): {s[1]:+.3f} (error {e[1]:.3f}); share given back by the middle contract {-s[0]:.2f}",
            "today's trades by activity, bp before costs: " + ", ".join(f"{i} {v['mean']:+.0f} ({v['size']:.0f})" for i, v in thirds.iterrows())]


def odds(x, n, share, rng, m=20000):
    """Chance of each word on n week-ends drawn from the learning ones, their mean set to `share` of what was seen."""
    z = x.to_numpy()
    s = rng.choice(z - z.mean() * (1 - share), (m, n))
    t = s.mean(1) / s.std(1, ddof=1) * np.sqrt(n)
    return (t >= student.ppf(.95, n - 1)).mean(), (s.mean(1) <= 0).mean()


def panel(part):
    p = late.listed()
    if part == "learn":
        return p, weekends(*LEARN)
    w = pd.read_parquet(late.DATA / "winter.parquet")
    return pd.concat([w[w.t < p.t.min()], p]), [f for a in ASK for f in weekends(*a)]


def main(what):
    d = table(*panel("learn" if what == "design" else "ask"))
    text = report(d)
    if what == "design":
        x, rng = book(d, "corrected") - book(d, "rel"), np.random.default_rng(1421)
        text[0] = "learning week-ends, no word"
        text += [f"26 week-ends, {s:.0%} of the difference real: HELPS {h:.0%}, NO HELP {n:.0%}" for s in (1, .5, .25, 0) for h, n in [odds(x, 26, s, rng)]]
    else:
        text += ["", "last winter:"] + report(d[d.friday < LEARN[0]])[2:] + ["", "since 18 September:"] + report(d[d.friday > LEARN[1]])[2:]
    out = LANE / f"results/{what}.txt"
    if what == "read":
        from lab import prereg
        prereg.verify(LANE)
        if out.exists():
            sys.exit("already read")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1])
