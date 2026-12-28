"""R1425 (M647), `experiments/resting_fwd/PREREG.md`: one waiting purchase and one waiting sale at a time while New York is shut, on closures from 1 January 2027 on. One look, from 8 June 2027.

usage: python scripts/run_resting_fwd.py count     closures so far and contracts to follow, no price
       python scripts/run_resting_fwd.py look      the answer, once, after R1416's look of the same day
       python scripts/run_resting_fwd.py money     after a PAYS: the money rule on every closure so far (may be run again)"""
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_holiday as hol                                                # noqa: E402
import run_resting_lighter as lighter                                            # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402
import run_xyzwinter as winter                                                   # noqa: E402
from lab import money, sessions                                                  # noqa: E402

LANE = ROOT / "experiments/resting_fwd"
FIRST, LAST = "2027-01-01", "2027-06-04"                                         # Fridays, both included
AWAY, THROUGH, COST, SHARE, LEVERAGE, MOST = 200., 5., 7.85, .30, 5, 14          # bp, bp, bp a fill, of the capital a fill, isolated, fills a closure
SMALL, KNOCK, WORST, SPLIT, ALIVE = 3000., 1500., .12, 3000., 10                 # dollars traded in the bar of the fill; bp against us that ends an isolated line; imagined worst closure; a step no price makes (a share split); contracts needed
BAR, MONTH = rest.BAR, 28 * 6 * rest.BAR


def closures(first=FIRST, last=LAST):
    """[(first closed day, four-hour bars)]: Saturday and Sunday, and the Friday or the Monday when New York keeps it as a holiday."""
    off, out = set(sessions.NYSEHolidays().holidays(first, pd.Timestamp(last) + pd.Timedelta(days=5))), []
    for f in pd.date_range(first, last, freq="W-FRI"):
        out.append((f, 18) if f in off else (f + pd.Timedelta(days=1), 18 if f + pd.Timedelta(days=3) in off else 12))
    return out


def steps(p, start, names):
    """Each contract's usual four-hour step: its mean distance to the middle contract's move, over the 28 days before the closure."""
    t = int(pd.Timestamp(start).value // 10 ** 6)
    w = p[(p.t >= t - MONTH - BAR) & (p.t < t) & (p.n > 0)].pivot_table(index="t", columns="coin", values="c")
    r = 1e4 * np.log(w).diff()
    r = r.sub(r.median(axis=1), axis=0).abs()
    return r.where(r < SPLIT).mean().reindex(names).to_numpy()


def dollars(p, start, names, end):
    t = int(pd.Timestamp(start).value // 10 ** 6) - BAR
    q = p[(p.t >= t) & (p.t <= t + end * BAR)]
    return q.assign(d=q.v * q.c).pivot_table(index="coin", columns="t", values="d", aggfunc="sum").reindex(index=names, columns=[t + k * BAR for k in range(end + 1)]).fillna(0).to_numpy()


def book(panel, usual, traded, each=1, away=AWAY, through=THROUGH):
    """The fills of one closure: [coin, side, bar, bp gained before costs]. At most `each` orders a side less what is already held that way."""
    names, c, h, lo, m = panel
    end, done, net, out = c.shape[1] - 1, set(), 0, []
    for k in range(1, end):
        new = []
        for side in (1, -1):
            near = []
            for i, n in enumerate(names):
                if (i, side) in done or not usual[i] > 0:
                    continue
                gap = max(side * (c[i, k - 1] - m[k - 1]) + away, 0.)            # how far the last price must still go to reach the order
                near.append((gap / usual[i], n, i, c[i, k - 1] - side * gap))
            for _, n, i, at in sorted(near)[:max(each - side * net, 0)]:
                if side * ((lo if side > 0 else h)[i, k] - at) < -through and traded[i, k] >= SMALL:
                    new.append((n, side, i, at))
        for n, side, i, at in sorted(new)[:MOST - len(out)]:
            done.add((i, side))
            net += side
            worst = max((at - lo[i, k:end + 1]).max() if side > 0 else (h[i, k:end + 1] - at).max(), 0.)
            out.append((n, side, k, -1e4 / LEVERAGE if worst >= KNOCK else side * (c[i, end] - at)))
    return out


def account(p, days, cost=COST, **how):
    """bp of capital a closure, and its fills. A closure without a fill gives 0."""
    total, q = {}, []
    for start, bars in days:
        w = hol.panel(p, start, bars)
        f = book(w, steps(p, start, w[0]), dollars(p, start, w[0], bars + 1), **how)
        total[pd.Timestamp(start)] = SHARE * sum(x[3] - cost for x in f)
        q += [(pd.Timestamp(start), *x) for x in f]
    return pd.Series(total, dtype=float), pd.DataFrame(q, columns="friday coin side bar bare".split())


def verdict(a, q, alive, since=None):
    """The word. `since`: first closure under a changed venue rule (change.csv); no PAYS unless the closures from it on are above zero."""
    if not len(q):
        return "none, no fill"
    if min(alive) < ALIVE:
        return f"none, {min(alive)} contracts alive on one closure"
    w, new = rest.word(a), a[a.index >= pd.Timestamp(since)] if since else a[:0]
    return "UNDECIDED, nothing since the venue's change" if w == "PAYS" and len(new) and new.mean() <= 0 else w


def changed(lane):
    f = Path(lane) / "change.csv"                                                # first_closed_day,url,quote,read_on; written when the venue's list of changes shows it, before the look
    return str(pd.read_csv(f).first_closed_day.min()) if f.exists() else None


def report(p, lit, days, since=None):
    a, q = account(p, days)
    alive = [len(hol.panel(p, *d)[0]) for d in days]
    big = q.groupby("coin").bare.sum().nlargest(5).index if len(q) else []
    gate = money.decide(a.to_numpy() / 1e4, WORST)
    text = [f"word (decides): {verdict(a, q, alive, since)}",
            f"money rule with an imagined worst closure of {WORST:.0%}: {'PASS' if gate['pass'] else 'not yet'} (t {gate['t']:.2f}, stake {gate['stake']:.2f}, worst {gate['worst']:.1%})",
            f"{len(a)} closures, {len(q)} fills, {(q.bare > 0).mean():.0%} above zero, skew {a.skew():+.1f}", rest.line("one order a side, trade.xyz", a)]
    for name, how in (("  costs twice", dict(cost=2 * COST)), ("  filled only 20 bp beyond", dict(through=20.)), ("  three orders a side", dict(each=3))):
        text.append(rest.line(name, account(p, days, **how)[0]))
    text += [rest.line(f"  without its five best contracts ({', '.join(big)})", account(p[~p.coin.isin(big)], days)[0]), rest.line("  first half of the closures", a.iloc[:len(a) // 2]),
             rest.line("  second half", a.iloc[len(a) // 2:]), rest.line("one order a side, Lighter", account(lit, days)[0])]
    if len(q):
        one = q.loc[q.bare.idxmax()]
        text.append(f"  its best line, {one.coin} on {one.friday:%Y-%m-%d}: {one.bare:+.0f} bp; the mean without it {a.mean() - SHARE * (one.bare - COST) / len(a):+.0f}")
    if since:
        text += [rest.line(name, x) for name, x in ((f"  before the venue's change of {since}", a[a.index < pd.Timestamp(since)]), ("  since", a[a.index >= pd.Timestamp(since)])) if len(x) > 1]
    held = q.groupby("friday").size()
    text += [f"  {s:%Y-%m-%d} {held.get(s, 0):2d} fills, account {x:+5.0f}" for s, x in a.items()]
    return "\n".join(text), a


def fetch(until):
    """Both platforms' four-hour candles from five weeks before the first closure, to the end of the last one."""
    from lab import carrylane
    ms, now = lambda s: int(pd.Timestamp(s).value // 10 ** 6), int(time.time() * 1000)  # noqa: E731
    a, z = ms(FIRST) - MONTH - 7 * 24 * rest.HOUR, min(ms(until) + 5 * 24 * rest.HOUR, now // BAR * BAR)
    rows = []
    for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
        rows += winter.candles(c, a, z - 1)
        time.sleep(.5)
    other = [x for r in lighter.universe().itertuples() for x in lighter.bars(carrylane._lighter, r.coin, r.market_id, a, z)]
    return tuple(pd.DataFrame(x, columns="coin t o h l c v n".split()).query("n > 0") for x in (rows, other))


def frozen(lane):
    if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")


def look(lane=LANE, now=None, parent=ROOT / "experiments/xyzbal_fwd2/results", get=fetch):
    frozen(lane)
    out, now = Path(lane) / "results/look.txt", now or datetime.now(timezone.utc)
    if f"{now:%Y-%m-%d}" < "2027-06-08":
        sys.exit("not before 8 June 2027")
    if out.exists():
        sys.exit("already read")
    if f"{now:%Y-%m-%d}" < "2027-09-01" and not any((Path(parent) / f).exists() for f in ("look_20.txt", "word.txt")):
        sys.exit("R1416 reads first")
    p, lit = get(LAST)
    text, a = report(p, lit, closures(), changed(lane))
    out.write_text(text + "\n")
    a.rename("bp").to_csv(Path(lane) / "results/closures.csv", index_label="start")
    print(text)


def again(lane=LANE, now=None, get=fetch):
    """The money rule is made to be read again as results come. Only after a PAYS."""
    frozen(lane)
    if not (Path(lane) / "results/look.txt").exists() or "(decides): PAYS" not in (Path(lane) / "results/look.txt").read_text():
        sys.exit("only after a PAYS")
    now = pd.Timestamp(now or datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    last = now - pd.Timedelta(days=5)
    a, _ = account(get(last)[0], closures(last=last))
    print(rest.line("every closure so far", a), money.decide(a.to_numpy() / 1e4, WORST))


def count():
    d = closures()
    print(len(d), "closures from", d[0][0].date(), "to", d[-1][0].date(), "|", sum(b == 18 for _, b in d), "of three days")


if __name__ == "__main__":
    {"count": count, "look": look, "money": again}[sys.argv[1]]()
