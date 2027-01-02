"""R1453: R1452's orders, 1% from the last trade on trade.xyz's index, metal and currency contracts, on the week-ends of January to June 2027. One look, from 8 June 2027, after R1425's.

usage: python scripts/run_resting_futures_fwd.py seen           the 49 week-ends already read, cut to what the recorder keeps
       python scripts/run_resting_futures_fwd.py count DIR      week-ends recorded, no price   (DIR: git archive origin/claude/xyz-minutes-data | tar -x -C DIR)
       python scripts/run_resting_futures_fwd.py look DIR       the look, once"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import record_xyz_minutes as recorder  # noqa: E402
import run_resting_futures as rule  # noqa: E402
from lab import money  # noqa: E402

LANE = ROOT / "experiments/resting_futures_fwd"
FIRST, LAST, OPEN, ALONE = "2027-01-02", "2027-06-05", "2027-06-08", "2027-09-01"       # Saturdays, both included; first day of the look; day from which it no longer waits for R1425's
NEED, ALIVE, WORST = 18, 9, .10                                                         # whole week-ends without which there is no word; contracts of the eleven that must be in a week-end's file; imagined worst week-end
NAMES = [c for c, k in rule.KIND.items() if k != "energy"]


def shut(sat):
    """From Saturday 00:00 UTC to Sunday 18:00, New York; out by Sunday 20:00."""
    _, b, end = rule.shut(sat)
    return sat, b, end


def play(x, **kw):
    """R1452's own program. Every contract is old enough; it must have traded in the hour before Saturday 00:00, the first one recorded."""
    out, sats = [], rule.saturdays(x.d)
    keep, rule.SEASON = rule.SEASON, -7
    try:
        for s in sats:
            out.append(rule.play(x[(x.d >= s - pd.Timedelta(hours=1)) & (x.d < s + pd.Timedelta(hours=54))], window=shut, **kw)[0])
    finally:
        rule.SEASON = keep
    return pd.concat(out, ignore_index=True), sats


def read(folder):
    """The recorder's whole week-ends; its minutes count from 23:00 UTC on the eve of the first closed day. Left out: a file with fewer than nine of the eleven contracts, or that stops more than ten minutes before the way out."""
    out, left = [], []
    for f in sorted((Path(folder) / "minutes").glob("*.csv.gz")):
        sat = pd.Timestamp(f.name[:10])
        if not pd.Timestamp(FIRST) <= sat <= pd.Timestamp(LAST):
            continue
        friday = f"{sat - pd.Timedelta(days=1):%Y-%m-%d}" in recorder.HOLIDAYS
        z = pd.read_csv(f)
        z = z[z.coin.isin(NAMES)]
        z = pd.DataFrame(dict(coin=z.coin, d=sat - pd.Timedelta(hours=1 + 24 * friday) + pd.to_timedelta(z.minute, unit="min"), open=z.o, high=z.h, low=z.l, close=z.c, volume=z.v))
        whole = z.coin.nunique() >= ALIVE and z.d.max() >= shut(sat)[2] - pd.Timedelta(minutes=10)
        (out if whole else left).append(z if whole else f.name[:10])
    return pd.concat(out).sort_values(["coin", "d"], kind="stable"), left


def seen():
    out = []
    for name in ("winter", "pilot"):
        x = rule.load(name)
        x = x[x.coin.isin(NAMES)]
        born = x.groupby("coin").d.transform("min") + pd.Timedelta(days=7)
        first = x.d.min().normalize() + pd.Timedelta(days=7)
        sat = (x.d + pd.Timedelta(hours=1)).dt.normalize() - pd.to_timedelta((x.d + pd.Timedelta(hours=1)).dt.dayofweek.sub(5) % 7, unit="D")
        out.append(x[(sat >= born) & (sat >= first)])
    return out


def look(folder, now=None):
    now = now or pd.Timestamp.now("UTC").tz_localize(None)
    f = LANE / "results/look.txt"
    assert now >= pd.Timestamp(ALONE) or now >= pd.Timestamp(OPEN) and (ROOT / "experiments/resting_fwd/results/look.txt").exists(), "not before 8 June 2027 and R1425's look"
    assert not f.exists(), "read once already"
    x, left = read(folder)
    q, sats = play(x)
    c = LANE / "change.csv"                                                             # first_closed_day,url,quote,read_on
    text = report(q, sats, x, str(pd.read_csv(c).first_closed_day.min()) if c.exists() else None) + f"\nweek-ends left out, recorded in part: {left or 'none'}"
    f.write_text(text + "\n")
    return text


def report(q, sats, x, since=None):
    """`since`: first closed day under a changed rule of the venue; no PAYS unless the week-ends from it on are above zero."""
    e, net = rule.book(q, sats)
    new = e[e.index >= pd.Timestamp(since)] if since else e[:0]
    w, gate = rule.word(e)[0] if len(e) >= NEED else f"none, {len(e)} week-ends recorded", money.decide(e.to_numpy() / 1e4, WORST)
    if since and w == "PAYS" and not new.mean() > 0:
        w = "UNDECIDED, nothing since the venue's change"
    say = [f"word (decides): {w}" + (f" (since the change of {since}: {len(new)} week-ends, {new.mean():+.1f} bp)" if since else ""), f"money rule with an imagined worst week-end of {WORST:.0%}: {'PASS' if gate['pass'] else 'not yet'}",
           rule.line("THE RULE", q, sats, None), rule.line("costs twice", q, sats, None, 2.), rule.line("costs three times", q, sats, None, 3.)]
    say += [rule.line(k, *play(x, **kw), None) for k, kw in {"passed by 20 bp": dict(beyond=20.), "10,000 dollars in the minutes": dict(need=1e4), "150 bp away": dict(away=150.), "out at the worst price of the last minute": dict(hard=True)}.items()]
    top = net.groupby(q.coin).sum().nlargest(2).index
    say += [rule.line("without the two best contracts", q[~q.coin.isin(top)], sats, None), f"without the three best week-ends {e.sort_values().iloc[:-3].mean():+.1f}; above zero {(e > 0).mean():.0%}; skew {e.skew():+.1f}"]
    return "\n".join(say)


def power(e, weeks, times=20000):
    """The word on `weeks` week-ends drawn from those already read, by share of the gain that is real."""
    rng, v, out = np.random.default_rng(1453), e.to_numpy(), []
    for share in (1., .5, .25, 0.):
        d = v[rng.integers(0, len(v), (times, weeks))] - (1 - share) * v.mean()
        t = d.mean(1) / d.std(1, ddof=1) * weeks ** .5
        out.append(f"{share:.0%}: PAYS {np.mean(t >= rule.stats.t.ppf(.95, weeks - 1)):.0%}, LOSES {np.mean(d.mean(1) <= 0):.0%}")
    return "; ".join(out)


if __name__ == "__main__":
    if sys.argv[1] == "seen":
        a, b = seen()
        (qa, sa), (qb, sb) = play(a), play(b)
        x, q, sats = pd.concat([a, b]), pd.concat([qa, qb], ignore_index=True), sa + sb
        s = "\n".join([report(q, sats, x).replace("word (decides):", "all of it already read, no word counts:"), rule.line("winter 2025-26", qa, sa, None), rule.line("April to November 2026", qb, sb, None),
                       f"power on 23 week-ends, gain real at {power(rule.book(q, sats)[0], 23)}"])
        (LANE / "results/seen.txt").write_text(s + "\n")
        print(s)
    elif sys.argv[1] == "count":
        x, left = read(sys.argv[2])
        print("recorded in part:", left)
        print(x.groupby("coin").d.agg(weekends=lambda d: (d + pd.Timedelta(hours=1)).dt.isocalendar().week.nunique(), minutes="size").to_string())
    elif sys.argv[1] == "look":
        print(look(sys.argv[2]))
