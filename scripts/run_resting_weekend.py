"""R1422 (M644), `experiments/resting_weekend_v1/PREREG.md`: orders left waiting far from the price while New York is shut, on trade.xyz's share contracts, one read.
Every four hours, one order to buy 200 bp under and one to sell 200 bp above the contract's Friday price moved by the middle contract; what is filled is closed on Monday 04:00 UTC.

usage: python scripts/run_resting_weekend.py design    the learning week-ends (1 May to 11 September 2026): size, controls, power
       python scripts/run_resting_weekend.py read      the 26 other week-ends, once"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_busy_weekend as busy                                                  # noqa: E402
import run_late_hours as late                                                    # noqa: E402

LANE = ROOT / "experiments/resting_weekend_v1"
AWAY, THROUGH = 200., 5.                                                         # bp: distance of the order; how far beyond it the market must trade before it counts as filled
COST, HEDGE = 7.85, 4.                                                           # bp a fill: in and out as in R530's page, though the entry waits; the index contract of an ideal hedge
SHARE, MOST, LEAST, YEAR = .15, 19, 5, 45                                        # part of the capital in one fill; fills held at most; contracts a week-end needs; plain week-ends a year
BAR, HOUR = late.BAR, late.HOUR


def panel(p, days):
    """{Friday: (names, close, high, low, middle)} in bp of each contract's price at Saturday 00:00 UTC. Column 0 is the bar that ends then, 12 the one that ends Monday 00:00, 13 Monday 04:00.
    A contract counts from seven days after its first candle, with a trade in bar 0. A bar without a trade keeps the last price."""
    px, out = {c: g.set_index("t") for c, g in p.groupby("coin")}, {}
    for f in days:
        s = int(pd.Timestamp(f).value // 10 ** 6) + 24 * HOUR
        at = [s + (k - 1) * BAR for k in range(14)]
        names = [c for c, g in px.items() if g.index.min() <= s - 7 * 24 * HOUR and g.n.get(at[0], 0) > 0]
        if len(names) < LEAST:
            continue
        c, h, lo = (np.stack([px[n][k].reindex(at).to_numpy(float) for n in names]) for k in "chl")
        c = pd.DataFrame(c).ffill(axis=1).to_numpy()
        h, lo = np.where(np.isnan(h), c, h), np.where(np.isnan(lo), c, lo)
        c, h, lo = (1e4 * np.log(x / c[:, :1]) for x in (c, h, lo))
        out[pd.Timestamp(f)] = names, c, h, lo, np.median(c, 0)
    return out


def fills(w, away=AWAY, through=THROUGH):
    """First fill of each contract on each side. `bare`: from the order's price to Monday 04:00 UTC. `gain`: the same less the middle contract's move since the end of the bar of the fill (the hedge)."""
    out = []
    for f, (names, c, h, lo, m) in w.items():
        for i, n in enumerate(names):
            for side in (1, -1):
                for k in range(1, 13):
                    at = m[k - 1] - side * away
                    if side * (c[i, k - 1] - at) <= 0:                           # the price is already beyond: the order waits at the last price
                        at = c[i, k - 1]
                    if side * ((lo if side > 0 else h)[i, k] - at) < -through:
                        bare = side * (c[i, 13] - at)
                        out.append((f, n, side, k, bare - side * (m[13] - m[k]), bare))
                        break
    return pd.DataFrame(out, columns="friday coin side bar gain bare".split())


def account(q, weeks, col="bare", cost=COST):
    """Bp of the capital, one number a week-end: SHARE of the capital in each fill, the first MOST of them (by bar, then by name); 0 on a week-end without a fill."""
    k = q.sort_values(["friday", "bar", "coin", "side"]).groupby("friday").head(MOST)
    return (SHARE * (k[col] - cost)).groupby(k.friday).sum().reindex(weeks, fill_value=0.)


def sunday(d, weeks, by_size=True, cost=7.85):
    """Today's rule (R1416's) on the same account: half of 2.9 times the capital on each side, one contract at most SHARE."""
    out = {}
    for f, g in d[d.rel.abs() >= late.MOVE].groupby("friday"):
        side = [g[g.rel < 0], g[g.rel > 0]]
        if len(side[0]) and len(side[1]):
            w = [s.rel.abs() if by_size else s.rel * 0 + 1 for s in side]
            out[f] = sum(((x / x.sum() * 1.45).clip(upper=SHARE) * (-np.sign(s.rel) * s.after - cost)).sum() for x, s in zip(w, side))
    return pd.Series(out, dtype=float).reindex(weeks, fill_value=0.)


def word(x):
    if x.mean() <= 0:
        return "LOSES"
    return "PAYS" if late.tstat(x) >= student.ppf(.95, len(x) - 1) else "UNDECIDED"


def line(name, x):
    return f"{late.line(name, x)}; {x.mean() * YEAR / 365 * .2:+.2f} euros a day on 2,000"


def report(p, days):
    w = panel(p, days)
    weeks, q = sorted(w), fills(w)
    a, d = account(q, weeks), late.moves(p, days)
    s = sunday(late.table(d, d), weeks)
    each = q.groupby("friday").gain.agg(["mean", "size"]).reindex(weeks).fillna(0)
    text = [f"word (decides): {word(a)}", f"{len(weeks)} week-ends, {min(len(x[0]) for x in w.values())} to {max(len(x[0]) for x in w.values())} contracts, {len(q)} fills",
            line("account, no hedge, after costs, bp of capital", a), line("  with an ideal hedge (the middle contract)", account(q, weeks, "gain", COST + HEDGE)), line("  costs twice", account(q, weeks, cost=2 * COST)),
            *(line(f"  filled only when traded {x:.0f} bp beyond", account(fills(w, through=x), weeks)) for x in (20., 50.)), line("  orders at 300 bp", account(fills(w, 300.), weeks)),
            line("today's Sunday rule, by size, same account", s), late.line("waiting orders less today's rule", a - s),
            late.line("before costs, hedged, bp a fill, mean of the week-end", q.groupby("friday").gain.mean()),
            f"fills: {(q.gain > 0).mean():.0%} above zero, middle {q.gain.median():+.0f}, worst {q.gain.min():+.0f}, best {q.gain.max():+.0f}; bought {q[q.side > 0].gain.mean():+.0f} ({(q.side > 0).sum()}), sold {q[q.side < 0].gain.mean():+.0f} ({(q.side < 0).sum()})"]
    if len(q):
        best = q.groupby("coin").bare.sum().nlargest(5).index
        text += [line(f"  account without its five best contracts ({', '.join(best)})", account(q[~q.coin.isin(best)], weeks))]
    if len(a) > 5:
        text.append(line("  account without its three best week-ends", a.drop(a.nlargest(3).index)))
    text += [f"  {f:%Y-%m-%d} {len(w[f][0]):2d} contracts, {each['size'][f]:2.0f} fills, {each['mean'][f]:+5.0f} a fill, account {a[f]:+5.0f}, today's rule {s[f]:+5.0f}" for f in weeks]
    return text, a, w


def controls(p, days):
    """The same rule and the same 52 hours while New York is open: what a waiting order meets when others know more."""
    out = []
    for off, name in ((3, "Monday to Wednesday"), (4, "Tuesday to Thursday")):
        w = panel(p, [pd.Timestamp(f) + pd.Timedelta(days=off) for f in days[:-1]])
        out.append(line(f"control, New York open, {name}", account(fills(w), sorted(w))))
    return out


def odds(x, n, share, rng, m=20000):
    z = x.to_numpy()
    s = rng.choice(z - z.mean() * (1 - share), (m, n))
    t = s.mean(1) / s.std(1, ddof=1) * np.sqrt(n)
    return (t >= student.ppf(.95, n - 1)).mean(), (s.mean(1) <= 0).mean()


def main(what, lane=LANE, source=busy.panel):
    out = Path(lane) / f"results/{what}.txt"
    if what == "read":
        if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
            sys.exit("the page changed after its freeze")
        if out.exists():
            sys.exit("already read")
    p, days = source("learn" if what == "design" else "ask")
    text, a, _ = report(p, days)
    if what == "design":
        text[0] = "learning week-ends, no word"
        text += controls(p[p.t < int(pd.Timestamp("2026-09-15").value // 10 ** 6)], days)
        rng = np.random.default_rng(1422)
        text += [f"26 week-ends, {s:.0%} of the gain real: PAYS {h:.0%}, LOSES {n:.0%}" for s in (1, .5, .25, 0) for h, n in [odds(a, 26, s, rng)]]
    else:
        for name, part in (("last winter", [f for f in days if str(f) < busy.LEARN[0]]), ("since 18 September", [f for f in days if str(f) > busy.LEARN[1]])):
            if part:
                text += ["", name + ":"] + report(p, part)[0][1:14]
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1])
