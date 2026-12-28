"""R1429 (M651), `experiments/resting_okx_fwd/PREREG.md`: R1425's rule, one waiting purchase and one waiting sale at a time while New York is shut, on OKX Europe's own share contracts, at the cost recorded there for each. One look, from 8 June 2027.

usage: python scripts/run_resting_okx.py design    the same names, dates and costs on trade.xyz's bars (already read), and the power
       python scripts/run_resting_okx.py count     contracts a closure so far, from their first days: no price
       python scripts/run_resting_okx.py look      the answer, once, after R1425's look"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import record_okx_share_4h as okx                                                # noqa: E402
import run_busy_weekend as busy                                                  # noqa: E402
import run_resting_fwd as fwd                                                    # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE = ROOT / "experiments/resting_okx_fwd"
FIRST, NEW, LAST = "2026-07-03", "2027-01-01", "2027-06-04"                       # Fridays; from NEW on no rule of ours had been chosen on the date
FEES = 7.                                                                        # bp: 2 for an order that waits, 5 to cross at the end (OKX Europe's standard account); half the spread at 1,000 dollars comes from universe.csv
COPY = ROOT / "data/okx_share_4h"                                                # the robot's copy: git archive origin/claude/okx-xperp-data share_4h | tar -x --strip-components=1 -C data/okx_share_4h
PARENT = ROOT / "experiments/resting_fwd/results/look.txt"
ms = lambda s: int(pd.Timestamp(s).value // 10 ** 6)                              # noqa: E731


def universe():
    return pd.read_csv(LANE / "universe.csv")


def fetch(copy=COPY, ask=okx.okx.get):
    """Four-hour candles in the shape R1425's program reads: `v` times the close is what traded, in dollars. What OKX no longer serves comes from the robot's copy. An error or a missing first week stops the program before anything is written."""
    files = sorted(Path(copy).glob("*.csv"))
    if not files:
        sys.exit("bring the robot's copy first")
    kept, rows, gone = pd.concat([pd.read_csv(f) for f in files]), [], []
    for r in universe().itertuples():
        start = ms(r.first)
        got = pd.DataFrame(okx.bars(r.instId, start, ask, "&adjust=forward") or [], columns=okx.COLS).astype(dict.fromkeys(okx.COLS[1:], float))
        gone += [r.coin] * (not len(got))
        got = pd.concat([kept[(kept.instId == r.instId) & (kept.ts < (got.ts.min() if len(got) else np.inf))], got]).assign(coin=r.coin)
        if not len(got) or got.ts.min() > start + 48 * rest.HOUR:
            sys.exit(f"{r.coin}: its first days are missing")
        rows.append(got[got.dollars > 0])
    p = pd.concat(rows).rename(columns={"ts": "t"}).sort_values(["coin", "t"], ignore_index=True)
    return p.assign(t=p.t.astype("int64"), v=p.dollars / p.c, n=1)[["coin", "t", "o", "h", "l", "c", "v", "n"]], gone


def costs(u):
    return (u.set_index("coin").half_bp + FEES).to_dict()


def account(p, days, cost, times=1., **how):
    """R1425's account with each contract's own cost."""
    a, q = fwd.account(p, days, cost=0., **how)
    return a - fwd.SHARE * times * q.coin.map(cost).groupby(q.friday).sum().reindex(a.index, fill_value=0.), q


def word(a, alive, fills=1):
    """R1425's word on all the closures; no PAYS unless those from January 2027 on stand by themselves, at a t of 1 or more."""
    if not fills:
        return "none, no fill"
    if min(alive) < fwd.ALIVE:
        return f"none, {min(alive)} contracts alive on one closure"
    w, new = rest.word(a), a[a.index >= pd.Timestamp(NEW)]
    return "UNDECIDED, the new closures do not stand alone" if w == "PAYS" and not rest.late.tstat(new) >= 1 else w


def odds(a, days, past, new, rng, m=20000):
    """Chances of the two words when `past` of the design's mean is real on the closures of 2026 and `new` of it on those of 2027."""
    z, late = a.to_numpy(), np.array([s >= pd.Timestamp(NEW) for s, _ in days])
    s = rng.choice(z - z.mean(), (m, len(days))) + z.mean() * np.where(late, new, past)
    t = lambda x: x.mean(1) / x.std(1, ddof=1) * x.shape[1] ** .5                 # noqa: E731
    return ((t(s) >= student.ppf(.95, len(days) - 1)) & (t(s[:, late]) >= 1)).mean(), (s.mean(1) <= 0).mean()


def report(p, days, cost):
    a, q = account(p, days, cost)
    alive = [len(hol.panel(p, *d)[0]) for d in days]
    best = q.groupby("coin").bare.sum().nlargest(5).index
    text = [f"word (decides): {word(a, alive, len(q))}", f"{len(a)} closures of {min(alive)} to {max(alive)} contracts, {len(q)} fills, {(q.bare > 0).mean():.0%} above zero, skew {a.skew():+.1f}",
            rest.line("one order a side, OKX Europe's costs", a), rest.line("  costs twice", account(p, days, cost, 2.)[0]), rest.line("  filled only 20 bp beyond", account(p, days, cost, through=20.)[0]),
            rest.line(f"  without its five best contracts ({', '.join(best)})", account(p[~p.coin.isin(best)], days, cost)[0])]
    text += [rest.line(name, x) for name, x in (("  closures of 2026, the season that chose the rule elsewhere", a[a.index < pd.Timestamp(NEW)]), ("  closures of 2027", a[a.index >= pd.Timestamp(NEW)])) if len(x) > 1]
    step = p.groupby("coin").c.transform(lambda c: np.log(c).diff().abs() * 1e4)
    text.append(f"steps of more than {fwd.SPLIT:.0f} bp between two bars (a split, or a true move): " + (", ".join(f"{c} {pd.Timestamp(t, unit='ms'):%Y-%m-%d}" for c, t in p.loc[step > fwd.SPLIT, ["coin", "t"]].to_numpy()) or "none"))
    held = q.groupby("friday").size()
    return text + [f"  {s:%Y-%m-%d} {n:2d} contracts, {held.get(s, 0):2d} fills, account {x:+5.0f}" for (s, x), n in zip(a.items(), alive)], a


def design(lane=LANE):
    u, got = universe(), pd.concat([busy.panel(x)[0] for x in ("learn", "ask")]).drop_duplicates(["coin", "t"])
    first = {r.coin: ms(r.first) for r in u.itertuples()}
    p = got[[t >= first.get(c, np.inf) for c, t in zip(got.coin, got.t)]]
    text, a = report(p, fwd.closures(FIRST, "2026-11-06"), costs(u))
    text[0], rng, days = "trade.xyz's own bars, OKX's names, dates and costs: no word", np.random.default_rng(1428), fwd.closures(FIRST, LAST)
    text += [f"{len(days)} closures, {x:.0%} of that gain real in 2026 and {y:.0%} in 2027: PAYS {h:.0%}, LOSES {z:.0%}" for x, y in ((1, 1), (.5, .5), (.25, .25), (1, 0), (.5, 0), (0, 0)) for h, z in [odds(a, days, x, y, rng)]]
    out = Path(lane) / "results/design.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


def count():
    f, d = pd.to_datetime(universe()["first"]), fwd.closures(FIRST, LAST)
    print(len(d), "closures;", [int((f <= s - pd.Timedelta(days=7)).sum()) for s, _ in d])


def look(lane=LANE, now=None, parent=PARENT, source=fetch):
    fwd.frozen(lane)
    out, now = Path(lane) / "results/look.txt", now or datetime.now(timezone.utc)
    if f"{now:%Y-%m-%d}" < "2027-06-08":
        sys.exit("not before 8 June 2027")
    if out.exists():
        sys.exit("already read")
    if f"{now:%Y-%m-%d}" < "2027-09-01" and not Path(parent).exists():
        sys.exit("R1425 reads first")
    p, gone = source()
    text, a = report(p, fwd.closures(FIRST, LAST), costs(universe()))
    text.insert(2, f"contracts OKX no longer serves, read from the robot's copy: {', '.join(gone) or 'none'}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    a.rename("bp").to_csv(Path(lane) / "results/closures.csv", index_label="start")
    print("\n".join(text))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("design", "count", "look"):
        sys.exit(__doc__)
    {"design": design, "count": count, "look": look}[sys.argv[1]]()
