"""R1437: R1436's order, alone at 50 bp from Bitcoin's fair price on Paradex, on the five months before September 2026. One read.

usage: python scripts/run_people_far.py fetch | power | read"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402
import run_people_only as p  # noqa: E402  frozen with R1436: same fair price, same service, same resale

LANE, K, WINDOW, TAIL, SPENT = R / "experiments/people_far_v1", 50, ("2026-04-01", "2026-08-31"), "2026-09-01", ("2026-09-01", "2026-12-27")


def judge(q, first, start, last):
    """Every lot from `start` on, days counted; the words of R1434."""
    day = (pd.Timestamp(first) + pd.to_timedelta(q.s, unit="s")).dt.strftime("%Y-%m-%d"); q = q.assign(day=day, gain=q.usd * q.net / 1e4); q = q[(q.day >= start) & (q.day <= last)]; y, mean, t = a.score(q.day, q.gain, start, last)
    total = q.gain.sum(); bare = min(total - q.gain.nlargest(5).sum(), total - y.max()); return y, mean, t, bare, a.word(len(q), mean, t, bare, y.min()), q


def line(name, q, first, start, last):
    y, mean, t, bare, word, q = judge(q, first, start, last); return f"{name}: {mean:+.2f} $ a day, t {t:+.2f}, {len(q)} lots on {q.day.nunique()} days, {q.usd.sum():,.0f} $, {q.gain.sum() / max(q.usd.sum(), 1) * 1e4:+.1f} bp a dollar, {100 * (q.net > 0).mean():.0f}% won, worst day {y.min():+.1f}, best {y.max():+.1f}, days won {100 * (y > 0).mean():.0f}%, skew {y.skew():+.1f}, without the best five lots or the best day {bare:+.0f} $", word, y


def power(n=4000):
    """The spent days (September to 27 December) drawn over 153 days, through the program's own words."""
    d, b, m = p.load(*SPENT, tail="2026-12-28"); y, _, _, _, _, q = judge(p.lots(d, b, m, K), SPENT[0], *SPENT); rng = np.random.default_rng(1); print(line("spent days, 1 September to 27 December (they suggested it)", p.lots(d, b, m, K), SPENT[0], *SPENT)[0]); edge = q.gain.sum() / q.usd.sum() * 1e4
    for name, thin, keep in (("as they were", 1, 1), ("half the lots", .5, 1), ("a fifth of the lots", .2, 1), ("half the gain a dollar", 1, .5), ("no gain a dollar", 1, 0)):
        P = [(q.gain - (1 - keep) * edge * q.usd / 1e4)[q.day == x].to_numpy() for x in y.index]; W = {}
        for _ in range(n):
            g = [z[rng.random(len(z)) < thin] for z in (P[i] for i in rng.integers(0, len(P), 153))]; v = np.array([z.sum() for z in g]); z = np.concatenate(g); s = v.std(ddof=1); w = a.word(len(z), v.mean(), v.mean() / (s / 153 ** .5) if s > 0 else 0.0, min(z.sum() - np.sort(z)[-5:].sum(), z.sum() - v.max()), v.min()); W[w] = W.get(w, 0) + 1 / n
        print(f"{name}: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(W.items(), key=lambda x: -x[1])))


def read():
    p.frozen(LANE); f = LANE / "results/read.txt"
    if f.exists(): sys.exit("already read: " + str(f))
    d, b, m = p.load(*WINDOW, tail=TAIL); q = p.lots(d, b, m, K); text, word, y = line("THE RULE, 50 bp", q, WINDOW[0], *WINDOW); o = [text, "by month: " + ", ".join(f"{k} {v:+.0f}" for k, v in y.groupby(y.index.str[:7]).sum().items())]
    for name, k, kw in (("beside, 30 bp", 30, {}), ("beside, 500 $ a lot", K, dict(cap=500.0)), ("beside, fair price one second old", K, dict(age=1)), ("beside, five seconds old", K, dict(age=5)), ("beside, sold after 60 seconds", K, dict(wait=60)), ("beside, every sale 5 bp worse", K, dict(worse=5.0)), ("beside, every lot sold at the worst of the trades that cover it", K, dict(worst=True))): o.append(line(name, p.lots(d, b, m, k, **kw), WINDOW[0], *WINDOW)[0])
    text = "\n".join(o) + f"\nWORD: {word}"; f.write_text(text + "\n"); print(text)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch": p.fetch(*WINDOW)
    elif what == "power": power()
    elif what == "read": read()
    else: sys.exit(__doc__)
