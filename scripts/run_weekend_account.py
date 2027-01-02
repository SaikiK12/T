"""R1444 (M664), `experiments/account_v1/PREREG.md`: the account of 2,000 dollars. R1425's week-end orders with each line isolated at 8x instead of 5x, read by the money rule. Two looks.

usage: python scripts/run_weekend_account.py weeks       the calendar, no price
       python scripts/run_weekend_account.py past        the same program on the 42 closures already read
       python scripts/run_weekend_account.py look 1|2    the word, once each"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_fwd as rest                                                   # noqa: E402  R1425: the rule, its costs, its candles
from lab import money                                                            # noqa: E402

LANE = ROOT / "experiments/account_v1"
CAPITAL, LEVERAGE, KNOCK, WORST = 2000., 8, 750., .075                           # dollars; a line, isolated; bp against us that end it (1/8 less 5% kept by the venue); imagined worst closure: two lines lost whole, 2 x 30% / 8
LOOKS = {1: ("2027-06-04", "2027-06-08"), 2: ("2027-09-24", "2027-10-01")}       # last Friday of a closure read; first day the look may be made


def account(p, days, lev=LEVERAGE, knock=KNOCK, cost=rest.COST):
    """bp of capital a closure, and its fills."""
    old = rest.LEVERAGE, rest.KNOCK
    rest.LEVERAGE, rest.KNOCK = lev, knock
    try:
        return rest.account(p, days, cost=cost)
    finally:
        rest.LEVERAGE, rest.KNOCK = old


def alive(p, day, bars):
    """Contracts that still traded when the closure started."""
    at = int(pd.Timestamp(day).value // 10 ** 6) - rest.BAR
    return p[(p.t == at) & (p.n > 0)].coin.nunique()


def lost(q, lev):
    """Lines lost whole, and the most in one closure."""
    z = q[q.bare == -1e4 / lev]
    return f"{len(z)} of {len(q)} lines lost whole, at most {z.groupby('friday').size().max() if len(z) else 0} in a closure"


def word(a, which, since=None):
    """a: bp of capital a closure. since: first closed day after a change of the venue's rule (R1425's change.csv)."""
    new = a[a.index >= pd.Timestamp(since)] if since else a[:0]
    if a.mean() <= 0:
        return "LOSES"
    if money.decide(a.to_numpy() / 1e4, WORST)["pass"] and not (len(new) and new.mean() <= 0):
        return "PAYS"
    return "GO ON" if which == 1 else "NOT YET"


def line(name, a):
    y = a * CAPITAL / 1e4
    fall, m = (y.cumsum().cummax().clip(lower=0) - y.cumsum()).max(), y.resample("ME").sum()
    return (f"{name}: {y.mean() / 7:+.2f} $ a day, t {y.mean() / y.std() * len(y) ** .5:+.2f}; {(y > 0).mean():.0%} of {len(y)} closures above zero, worst {y.min():+.0f}, worst month {m.min():+.0f}, "
            f"red months {(m < 0).sum()} of {len(m)}, deepest fall {fall:.0f}, skew {y.skew():+.1f}, without its five best {(y.sum() - y.nlargest(5).sum()) / len(y) / 7:+.2f}")


def report(p, days, which, since=None):
    left = min(alive(p, *d) for d in days)
    if left < rest.ALIVE:
        return f"WORD at look {which}: none, {left} contracts alive on one closure", None
    a, q = account(p, days)
    gate = money.decide(a.to_numpy() / 1e4, WORST)
    out = [f"WORD at look {which}: {word(a, which, since)}", f"money rule, imagined worst closure {WORST:.1%}: {'PASS' if gate['pass'] else 'not yet'} (t {gate['t']:.2f}, {gate['n']} closures, worst used {gate['worst']:.1%}, stake {gate['stake']:.2f})",
           line("THE ACCOUNT, 8x a line", a), "  " + lost(q, LEVERAGE), "  cash, for comparison: +0.28 $ a day (3-month bill of 18 December 2026)"]
    for n, how in (("  costs twice", dict(cost=2 * rest.COST)), ("  5x a line, R1425's own", dict(lev=5, knock=1500.)), ("  10x a line", dict(lev=10, knock=500.))):
        b, z = account(p, days, **how)
        out.append(line(n, b) + "; " + lost(z, how.get("lev", LEVERAGE)))
    return "\n".join(out + [f"  {k:%Y-%m}: {v:+.0f} $" for k, v in (a * CAPITAL / 1e4).resample("ME").sum().items()]), a


def ready(which, now=None):
    """R1425 reads first. On the day of look 2 it is late or dead (its page: "the platform stops: no look"), and this page goes on alone."""
    now = now or datetime.now(timezone.utc)
    if f"{now:%Y-%m-%d}" < LOOKS[which][1]:
        sys.exit(f"not before {LOOKS[which][1]}")
    rest.frozen(LANE)
    first, mine = rest.LANE / "results/look.txt", LANE / "results"
    if not first.exists() and f"{now:%Y-%m-%d}" < LOOKS[2][1]:
        sys.exit("R1425 reads first")
    if (mine / f"look{which}.txt").exists():
        sys.exit("already read")
    if which == 2 and (first.exists() and "(decides): LOSES" in first.read_text() or "WORD at look 1: GO ON" not in ((mine / "look1.txt").read_text() if (mine / "look1.txt").exists() else "")):
        sys.exit("look 2 only after GO ON at look 1, and not after a LOSES of R1425")


def look(which):
    ready(which)
    last = LOOKS[which][0]
    text, a = report(rest.fetch(last)[0], rest.closures(last=last), which, rest.changed(rest.LANE))
    (LANE / f"results/look{which}.txt").write_text(text + "\n")
    if a is not None:
        a.rename("bp").to_csv(LANE / f"results/closures{which}.csv", index_label="start")
    return text


def past():
    """The 42 plain week-ends already read, 6 December 2025 to 8 November 2026 (R1422, R1421). No long week-end among them."""
    import run_busy_weekend as busy
    a, b = busy.panel("ask"), busy.panel("learn")
    p = pd.concat([a[0], b[0]]).drop_duplicates(["coin", "t"])
    return report(p, [(f + pd.Timedelta(days=1), 12) if f.dayofweek == 4 else (f, 12) for f in sorted(set(pd.to_datetime(list(a[1]) + list(b[1]))))], 2)[0]


if __name__ == "__main__":
    if sys.argv[1] == "weeks":
        for i, (last, day) in LOOKS.items():
            c = rest.closures(last=last)
            print(f"look {i}: {len(c)} closures from {c[0][0].date()} to {c[-1][0].date()}, not before {day}")
    else:
        print({"past": past, "look": lambda i: look(int(i))}[sys.argv[1]](*sys.argv[2:]))
