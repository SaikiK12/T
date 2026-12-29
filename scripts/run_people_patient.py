"""R1439, people_patient_v1: the order only people can take, hedged elsewhere at once, then closed by waiting, not by selling in a hurry.

One lot of at most 2,000 dollars at a time on Paradex. Empty: two orders 20 bp each side of the fair price. Served: the opposite position is taken
elsewhere, and an order 2 bp from the fair price waits on the other side until a person takes the lot back; then the hedge is closed.

usage: python scripts/run_people_patient.py fetch [SECONDS] | seen | power | read
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_norun as n  # noqa: E402

r = n.r; HERE = R / "experiments/people_patient_v1"; DATA = R / "data/paradex_new"; OLD, AUTUMN = n.DATA, n.OLD
FAR, NEAR, LOT, DUST, AGE, WAIT, FEE, HEDGE, END = 20.0, 2.0, 2000.0, 50.0, 1, 2, 0.5, 1.0, 15.0     # bp; dollars; seconds; bp of the dollars traded, each way
span = lambda a, b: [str(d.date()) for d in pd.date_range(a, b)]
WINTER = [d for d in span("2025-10-01", "2026-03-31") if d not in set(n.DAYS)]; SPRING, FALL = span("2026-04-01", "2026-08-31"), span("2026-10-01", "2026-12-27")
FRESH, ETHER = [(c, d, DATA) for d in WINTER for c in ("BTC", "ETH")], [("ETH", d, DATA) for d in SPRING + FALL]
SEEN = {"autumn, Bitcoin": [("BTC", d, AUTUMN) for d in span("2026-09-01", "2026-12-27")], "winter, one day in three": [(c, d, OLD) for d in n.DAYS for c in ("BTC", "ETH")]}


def fetch(limit=100.0):
    """Private copy with the pieces of run_people_norun.fetch. Prints counts only."""
    n.DATA = DATA
    for coins, days in ((("ETH",), FALL + SPRING), (("BTC", "ETH"), WINTER)): n.COINS, n.DAYS = coins, days; n.fetch(limit)


def play(x, b, m, far=FAR, near=NEAR, lot=LOT, age=AGE, wait=WAIT):
    """Every service of the day: second, side (+1 we buy), dollars, our price, the hedge's price `wait` whole seconds after the second of the service.
    The lot is held in coins; under DUST dollars at our price it counts as nothing and goes with the next lot."""
    z = x[x.kind == "RPI"]; t, p, usd = z.s.to_numpy(), z.price.to_numpy(), z.usd.to_numpy(); s = np.where(z.side == "SELL", 1.0, -1.0); sec = np.floor(t).astype(int)
    fair = r.fair(sec, b, m, age); gap = 1e4 * s * (1 - p / fair); held, free, out = 0.0, -1.0, []
    for i in np.where((sec >= n.OPEN) & (sec < n.SHUT) & (gap > min(near, far) - 1e-6))[0]:
        worth = abs(held) * fair[i]; back = held * s[i] < 0 and worth >= DUST; q = fair[i] * (1 - s[i] * (near if back else far) / 1e4); room = abs(held) * q if back else lot - (worth if held * s[i] > 0 else 0)
        if t[i] <= free or s[i] * (q - p[i]) <= 0 or room < DUST: continue
        j = np.arange(i, np.searchsorted(t, t[i] + 1, "right")); got = min(room, usd[j[(s[j] == s[i]) & (s[i] * (q - p[j]) > 0)]].sum())
        out.append((t[i], s[i], got, q, b[min(sec[i] + wait, 86_399)])); held += s[i] * got / q; free = t[i] + 1
    return pd.DataFrame(out, columns="t s usd q h".split())


def money(f, b, m, fee=FEE, hedge=HEDGE, end=END):
    """Dollars of the day, cash only: what the lots brought on Paradex and what the hedge brought; what is left at 23:20 leaves at Paradex's mark, `end` bp worse."""
    coin = f.s * f.usd / f.q; left = coin.sum(); mark, last = m[n.SHUT // 60], b[n.SHUT]; tail = abs(left) * mark
    gain = (coin * (f.h - f.q)).sum() + left * (mark - last) - tail * end / 1e4                     # sum of -coin*q (Paradex) + coin*h (hedge), then both sides closed on what is left
    return gain - (f.usd.sum() + tail) * (fee + hedge) / 1e4, tail


def quick(x, b, m):
    """The same first order, sold back in a hurry as in R1436 to R1438, without a hedge."""
    w = n.lots(x, b, m, run=None, k=FAR, age=AGE); return float((w.usd * w.net).sum() / 1e4)


SIDE = {"hedge 4 s after": ({"wait": 4}, {}), "hedge 10 s after": ({"wait": 10}, {}), "our price 2 s old": ({"age": 2}, {}), "open at 15 bp": ({"far": 15.0}, {}), "open at 30 bp": ({"far": 30.0}, {}), "close at 10 bp": ({"near": 10.0}, {}),
        "hedge at 2 bp each way": ({}, {"hedge": 2.0}), "hedge at 5 bp each way": ({}, {"hedge": 5.0}), "500 dollars a lot": ({"lot": 500.0}, {})}


def one(job):
    c, d, folder = job; x, b, m = n.day(c, d, folder); f = play(x, b, m); g, tail = money(f, b, m); row = {"coin": c, "day": d, "gain": g, "left": tail, "services": len(f), "usd": f.usd.sum(), "quick": quick(x, b, m)}
    for name, (how, cost) in SIDE.items(): row[name] = money(play(x, b, m, **how) if how else f, b, m, **cost)[0]
    return row


def book(jobs):
    with ProcessPoolExecutor(3) as p: return pd.DataFrame(p.map(one, jobs, chunksize=4))


def stat(y): y = y.to_numpy(float); return y.mean(), y.mean() / y.std(ddof=1) * len(y) ** 0.5 if y.std() > 0 else 0.0


def five(y): return y.nsmallest(5).mean()


def word(q, ether=None):
    """The page's words, on the day's sum of both coins; PAYS also asks that Ether alone in 2026 is above zero."""
    y, z = q.groupby("day").gain.sum(), q.groupby("day").quick.sum(); a, t = stat(y); first = "UNDECIDED"
    if q.services.sum() < 100: first = "TOO FEW"
    elif t <= -2 or y.min() <= -200: first = "LOSES"
    elif t >= 2: first = "TOO SMALL" if a < 1.2 else "PAYS" if y.sum() - y.nlargest(5).sum() > 0 and (ether is None or ether.gain.sum() > 0) else "UNDECIDED"
    return first, "CUT" if five(y) >= five(z) / 2 and y.sum() >= z.sum() and first not in ("TOO FEW", "LOSES") else "NOT CUT"


def report(q, ether=None):
    y, z = q.groupby("day").gain.sum(), q.groupby("day").quick.sum(); D = len(y); o = []
    line = lambda name, v: f"{name}: {stat(v)[0]:+.2f} $ a day, t {stat(v)[1]:+.2f}, worst day {v.min():+.1f}, five worst {five(v):+.1f} on average, best {v.max():+.1f}, days won {100 * (v > 0).mean():.0f}%, skew {v.skew():+.1f}, without the five best days {(v.sum() - v.nlargest(5).sum()) / D:+.2f}"
    o += [line("THE RULE, hedged and patient", y), f"  {D} days, {q.services.sum()} services, {q.usd.sum() / D:,.0f} $ served a day, {(q.left > 1).sum()} coin-days with something left at 23:20", line("the same order sold in a hurry, no hedge", z), line("the difference, day by day", y - z)]
    o += ["by month: " + ", ".join(f"{k} {v:+.0f} ({z.groupby(z.index.str[:7]).sum()[k]:+.0f} in a hurry)" for k, v in y.groupby(y.index.str[:7]).sum().items()), "worst days, and the same days in a hurry: " + ", ".join(f"{k} {v:+.0f} / {z[k]:+.0f}" for k, v in y.nsmallest(5).items())]
    o += [line(f"{c} alone", g.groupby("day").gain.sum()) for c, g in q.groupby("coin") if q.coin.nunique() > 1] + [line(f"beside, {k}", q.groupby("day")[k].sum()) for k in SIDE]
    return "\n".join(o) + "\nWORD: {}; the losses: {}".format(*word(q, ether))


def seen(): return "\n\n".join(f"== {k}\n{report(book(j))}" for k, j in SEEN.items())


def power(draws=4000):
    """Made-up reads of the 121 days, five seen winter days in a row at a time, with the whole gain, half of it and none; Ether's own condition is left out."""
    g = np.random.default_rng(1439); w = book(SEEN["winter, one day in three"]).groupby("day").gain.sum().to_numpy(); o = []
    for name, f in (("as seen", 1.0), ("half", 0.5), ("nothing", 0.0)):
        v = w - w.mean() * (1 - f); c = {}
        for _ in range(draws):
            y = pd.Series(np.concatenate([v[np.arange(j, j + 5) % len(v)] for j in g.integers(0, len(v), len(WINTER) // 5 + 1)])[:len(WINTER)]); a, t = stat(y)
            k = "LOSES" if t <= -2 or y.min() <= -200 else "UNDECIDED" if t < 2 else "TOO SMALL" if a < 1.2 else "PAYS" if y.sum() > y.nlargest(5).sum() else "UNDECIDED"; c[k] = c.get(k, 0) + 1 / draws
        o.append(f"{name}, {v.mean():+.2f} a day: " + ", ".join(f"{k} {x:.2f}" for k, x in sorted(c.items(), key=lambda z: -z[1])))
    return "\n".join(o)


def read():
    out = HERE / "results/read.txt"
    if out.exists(): sys.exit("already read")
    if not (HERE / "PREREG.sha256").exists(): sys.exit("not frozen")
    e = book(ETHER); s = "== Bitcoin and Ether, 121 days of winter\n" + report(book(FRESH), e) + "\n\n== Ether alone, 2026: no word of its own\n" + report(e).rsplit("\nWORD", 1)[0]; out.write_text(s + "\n"); return s


if __name__ == "__main__":
    w = sys.argv[1]; s = fetch(*map(float, sys.argv[2:])) if w == "fetch" else {"seen": seen, "power": power, "read": read}[w]()
    if s: print(s)
