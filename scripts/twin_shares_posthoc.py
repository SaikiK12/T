"""After R581's single read: what could make it false, and what it opens. It decides nothing: every year used here is spent.

    python scripts/twin_shares_posthoc.py > experiments/twin_shares_v1/results/posthoc.txt      # needs data/twin_shares/ (private quotes, cut at 2026-09-30)

"Thin" is the class with the wider spread on 2026-12-23, "liquid" the other one: a label of today, put on all years.
"""
from __future__ import annotations

import math

import numpy as np

import run_twin_shares as R

READ, LEARN = ("2020-01-01", R.CUT), ("2012-01-01", R.LEARN_END)
ALL, PLAIN = list(R.PAIRS), R.in_land(R.PLAIN)
without = lambda names, *out: [n for n in names if n not in out]
say = lambda s: f"{s['mean']:+.2f} (error {s['se']:.2f}, t {s['t']:+.2f})"
# prices of both classes on the last trading day of the year at the home exchange, printed in the companies' yearly reports: Carlsberg 2019, 2021, 2022, 2023, 2025
# ("Share price, year-end"), Draegerwerk 2024 ("Aktienkurs am Berichtsstichtag")
OFFICIAL = {"Carlsberg": {"2019": (956.0, 993.8), "2021": (1215.0, 1129.5), "2022": (1125.0, 923.2), "2023": (1120.0, 846.8), "2025": (940.0, 835.0)},
            "Draegerwerk": {"2023": (44.70, 51.80), "2024": (41.20, 46.50)}}


def whole(b: dict) -> np.ndarray:
    """Gain of each place with every move counted: the code took Kelly's 2026-02-05 for a split and left it out, it was a rise and fall of the class with the votes."""
    return b["raw"] / 2 / b["raw"].shape[1]


def thin_side(b: dict) -> np.ndarray:
    h = R.spreads(b["names"])
    return np.where(h[:, 0] >= h[:, 1], 1, -1)[b["who"]] == b["side"]


def split_day() -> None:
    print("1. THE DAY LEFT OUT AS A SPLIT (Kelly, 2026-02-05, -11,174 bp of a gap held) put back: net, bp a day, as frozen | every move counted, and the word it would have")
    rows = [("all 56 pairs", ALL, {}), ("25 ordinary pairs", PLAIN, {}), ("other 31", without(ALL, *PLAIN), {}), ("without Gray", without(ALL, "Gray"), {}), ("without Gray and Kelly", without(ALL, "Gray", "Kelly"), {}),
            ("decided and filled at the same close", ALL, dict(delay=0)), ("2 days late", ALL, dict(delay=2)), ("5 days late", ALL, dict(delay=5)), ("spreads x2", ALL, dict(mult=2.0)), ("spreads x3", ALL, dict(mult=3.0)),
            ("spreads of closed hours", ALL, dict(shut=True)), ("habit over 125 closes", ALL, dict(windows=(125,))), ("habit over 500", ALL, dict(windows=(500,))), ("habit of all the past", ALL, dict(windows=(10 ** 6,))),
            ("3 places", ALL, dict(places=3)), ("10 places", ALL, dict(places=10)), ("1 place", ALL, dict(places=1)), ("3 places of 666 euros", ALL, dict(places=3, fee=30.0)), ("25 pairs, 3 places of 666 euros", PLAIN, dict(places=3, fee=30.0))]
    keep = {}
    for lab, names, kw in rows:
        b = R.read(names, *READ, **kw)
        x = whole(b).sum(axis=1) - b["cost"]
        s = R.score(b["days"], x, b["on"])
        left = int(((b["part"] == 0) & (np.abs(b["raw"]) > 1)).sum())
        print(f"   {lab}: {say(b['s'])} | {say(s)} {R.word(s)}{'' if left else ' (no day was left out)'}")
        keep[lab] = (b, x)
    b, x = keep["all 56 pairs"]
    on, days = b["on"], b["days"]
    print(f"   all pairs, every move counted: before costs {say(R.score(days, x + b['cost'], on))}; by year", {y: round(float(x[[i for i in np.where(on)[0] if days[i][:4] == y]].mean()), 2) for y in sorted({t[:4] for t in days if t >= READ[0]})})
    z = x[on]
    month = {}
    for i in np.where(on)[0]:
        month[days[i][:7]] = month.get(days[i][:7], 0.0) + x[i]
    order = sorted(month, key=month.get)
    print(f"   days: {np.mean(z > 0):.0%} above zero, best {z.max():+.0f}, worst {z.min():+.0f}, skew {((z - z.mean()) ** 3).mean() / z.std() ** 3:+.1f}; months: {np.mean([v > 0 for v in month.values()]):.0%} of {len(month)} above zero, worst {order[0]} {month[order[0]]:+.0f}, "
          f"best {order[-1]} {month[order[-1]]:+.0f}, {month[order[-1]] / z.sum():.0%} of the total")
    f = keep["habit of all the past"]
    print(f"   habit that moves less habit fixed, every move counted: {say(R.score(days, x - f[1], on & f[0]['on']))}")
    p, n = keep["25 ordinary pairs"][0], {}
    for i, k in zip(*np.where(p["who"] >= 0)):
        n[PLAIN[p["who"][i, k]]] = n.get(PLAIN[p["who"][i, k]], 0.0) + p["part"][i, k] / p["on"].sum()
    print(f"   25 pairs before costs {sum(n.values()):+.2f}, of which", {k: round(float(n[k]), 2) for k in sorted(n, key=n.get, reverse=True)[:4]})
    keep, R.SPLITS = R.SPLITS, (1e9,)
    try:
        b = R.read(ALL, *READ)
    finally:
        R.SPLITS = keep
    print(f"   the rule played again with no split known at all: {say(b['s'])} -> {R.verdict(b['days'], b)[0]}")


def yardsticks() -> None:
    print("2. AGAINST WHAT? Net gain of the rule, bp a day, every move counted; before costs, what is made while it holds each class")
    fewer = ("Gray", "Kelly")
    for lab, names, kw in (("all 56 pairs", ALL, {}), ("without Gray and Kelly", without(ALL, *fewer), {}), ("25 ordinary pairs", PLAIN, {}), ("25 without Carlsberg", without(PLAIN, "Carlsberg"), {}), ("all, 1 place of 2,000 euros", ALL, dict(places=1)),
                           ("25, 1 place of 2,000 euros", PLAIN, dict(places=1)), ("all, 3 places of 666 euros", ALL, dict(places=3, fee=30.0)), ("25, 3 places of 666 euros", PLAIN, dict(places=3, fee=30.0))):
        for when, span in (("learning", LEARN), ("read", READ)):
            if when == "learning" and lab != "all 56 pairs":
                continue
            b = R.read(names, *span, **kw)
            thin = thin_side(b)
            in_thin, in_liquid = (np.where(m, whole(b), 0).sum(axis=1) for m in (thin, ~thin))
            s = lambda x: say(R.score(b["days"], x, b["on"]))
            print(f"   {lab}, {when}: thin class held {thin[b['on']].mean():.0%} of the time; before costs {s(in_thin)} there, {s(in_liquid)} in the liquid class")
            print(f"      net against half of each {s(in_thin + in_liquid - b['cost'])}; against the liquid class {s(2 * in_thin - b['cost'])}; against the thin class {s(2 * in_liquid - b['cost'])}")


def asked_for() -> None:
    """What the reader of the finished page asked for (2026-12-23)."""
    print("2b. ASKED BY THE PAGE'S READER, every move counted, net, bp a day")
    b = R.read(PLAIN, *READ)
    thin, other = thin_side(b), np.isin(b["who"], [PLAIN.index("Volvo")])
    flip = np.where(other, ~thin, thin)                                                              # Volvo's two classes have the same spread: the other one called thin
    print(f"   25 ordinary pairs against the liquid class, Volvo's other class called the liquid one: {say(R.score(b['days'], 2 * np.where(flip, whole(b), 0).sum(axis=1) - b['cost'], b['on']))}")
    for lab, names in (("25 ordinary pairs", PLAIN), ("all but Gray and Kelly", without(ALL, "Gray", "Kelly"))):
        b = R.read(names, *READ)
        x, year = whole(b).sum(axis=1) - b["cost"], np.array([t[:4] for t in b["days"]])
        by = {str(y): float(x[b["on"] & (year == y)].mean()) for y in sorted(set(year[b["on"]]))}
        best = max(by, key=by.get)
        s = R.score(b["days"], x, b["on"] & (year != best))
        print(f"   {lab} by year", {y: round(v, 2) for y, v in by.items()}, f"; without its best year, {best}: {say(s)} {R.word(s)}")


def second_number() -> None:
    print("3. THE SECOND NUMBER, its neighbours")
    for lab, kw in (("as frozen", {}), ("decided and filled at the same close", dict(delay=0)), ("2 days late", dict(delay=2)), ("5 days late", dict(delay=5)), ("spreads x2", dict(mult=2.0)), ("spreads x3", dict(mult=3.0)),
                    ("spreads of closed hours", dict(shut=True)), ("3 places", dict(places=3)), ("8 places", dict(places=8))):
        print(f"   {lab}: {say(R.read(PLAIN, *READ, **kw)['s'])}; without Carlsberg {say(R.read(without(PLAIN, 'Carlsberg'), *READ, **kw)['s'])}")


def official() -> None:
    print("4. THE SITE'S GAP AGAINST THE HOME EXCHANGE, last day of the year, bp")
    for n, ys in OFFICIAL.items():
        x, y = (R.load(R.PAIRS[n][k]) for k in (2, 4))
        for year, (a, b) in ys.items():
            t = max(d for d in set(x) & set(y) if d[:4] == year)
            home, site = 1e4 * math.log(a / b), 1e4 * math.log(x[t] / y[t])
            print(f"   {n} {t}: home {home:+.0f}, site {site:+.0f}, difference {site - home:+.0f}")


class Thin:
    """Everything seen from somebody who holds the liquid class: distance of the thin class from its habit (negative = cheap), and its premium."""

    def __init__(self):
        self.days, self.V = R.panel(ALL, "2000-01-01", R.CUT)
        n = self.V.shape[1]
        self.seg = np.column_stack([R.segments(self.V[:, j]) for j in range(n)])
        h = R.spreads(ALL)
        side = np.where(h[:, 0] >= h[:, 1], 1, -1)
        F, L, age = self.V.copy(), np.column_stack([R.distance(self.V[:, j]) for j in range(n)]), np.zeros(n, int)
        for t in range(1, len(F)):
            F[t] = np.where(np.isnan(F[t]), F[t - 1], F[t])
            miss = np.isnan(L[t])
            age = np.where(miss, age + 1, 0)
            L[t] = np.where(miss & (age <= 10) & (self.seg[t] == self.seg[t - 1]), L[t - 1], L[t])
        self.x, self.premium = L * side, F * side
        self.year = np.array([t[:4] for t in self.days])

    def curve(self, names, y0, y1, h=20) -> None:
        """Change of the thin class's premium over h days, one day skipped, by its distance today; before costs. A pair-day is a row, not an independent one."""
        edges = [-1e9, -1600, -800, -400, -200, 0, 200, 400, 800, 1600, 1e9]
        m = (self.year >= y0) & (self.year <= y1)
        for lo, hi in zip(edges[:-1], edges[1:]):
            g, n, x = [], [], []
            for j in (ALL.index(q) for q in names):
                d, y, same = self.x[:, j], np.full(len(m), np.nan), np.zeros(len(m), bool)
                y[:-1 - h] = self.premium[1 + h:, j] - self.premium[1:-h, j]
                same[:-1 - h] = self.seg[1 + h:, j] == self.seg[:-1 - h, j]
                ok = m & same & ~np.isnan(d) & ~np.isnan(y) & (d >= lo) & (d < hi)
                if ok.any():
                    g.append(y[ok].mean() / h), n.append(ok.sum()), x.append(d[ok].mean())
            if len(g) > 1:
                print(f"   {y0}-{y1}, thin class at {np.average(x, weights=n):+6.0f}: {np.average(g, weights=n):+6.2f} bp a day, middle pair {np.median(g):+6.2f}, {len(g)} pairs, {sum(n)} pair-days")

    def play(self, names, start, end, enter=800, leave=0, places=5, delay=1, mult=1.0, shut=False) -> tuple[dict, float, list]:
        """Go from the liquid class to the thin one when it is `enter` bp cheap and half of that pays the round trip; go back at -`leave`. Gain against the liquid class."""
        c = R.FEE + mult * R.spreads(ALL, shut).sum(axis=1)                                          # one change
        a, z = next(i for i, t in enumerate(self.days) if t >= start), sum(t <= end for t in self.days)
        net, use, on, held, trades = np.zeros(z), 0, np.zeros(z, bool), {}, []
        for t in range(max(a, delay), z - 1):
            x, quoted, same = self.x[t - delay], ~np.isnan(self.V[t]), self.seg[t] == self.seg[t - delay]
            for j in [j for j in held if quoted[j] and not (same[j] and x[j] < -leave)]:
                net[t] -= c[j] / places
                trades.append((ALL[j], held[j][0], self.days[t], held[j][1] - 2 * c[j]))
                del held[j]
            can = [j for j in map(ALL.index, names) if j not in held and quoted[j] and same[j] and x[j] <= -enter and -x[j] / 2 > 2 * c[j]]
            for j in sorted(can, key=lambda j: 2 * c[j] + x[j] / 2)[:places - len(held)]:
                held[j] = [self.days[t], 0.0]
                net[t] -= c[j] / places
            for j in held:
                m = self.premium[t + 1, j] - self.premium[t, j]                                     # splits and squeezes both count here
                net[t] += m / places
                held[j][1] += m
            use, on[t] = use + len(held) / places, True
        net[z - 2] -= sum(c[j] for j in held) / places
        trades += [(ALL[j], v[0], "still held", v[1] - 2 * c[j]) for j, v in held.items()]
        return R.score(self.days[:z], net, on), use / on.sum(), trades


def lead() -> None:
    T = Thin()
    print("5. WHAT THE THIN CLASS DOES AFTER A GIVEN DISTANCE, against the liquid one, 20 days, before costs")
    for y in (("2010", "2019"), ("2020", "2026")):
        T.curve(ALL, *y)
    c = 2 * (R.FEE + R.spreads(ALL).sum(axis=1))
    near = np.abs(T.x[T.year >= "2020"])
    print(f"   usual distance, middle of all pair-days since 2020: {np.nanmedian(near):.0f} bp; days to close half of a gap, from the shares that came back:",
          {g: [round(d * math.log(2) / -math.log(1 - v)) for d, v in q.items()] for g, q in (("all, 20, 60, 120 days", {20: .0969, 60: .2181, 120: .3017}), ("25 pairs", {20: .1047, 60: .2341, 120: .4786}))})
    print(f"   there and back costs, middle pair: {np.median(c):.0f} bp of all, {np.median([c[ALL.index(n)] for n in PLAIN]):.0f} of the 25")
    print("6. THE LEAD, chosen on these same years: sit in the liquid class, go to the thin one only when it is far under its habit. Net against the liquid class, bp a day over all places")
    for lab, names in (("all", ALL), ("without Gray and Kelly", without(ALL, "Gray", "Kelly")), ("25 ordinary pairs", PLAIN)):
        for name, kw in (("in at 400", dict(enter=400)), ("in at 600", dict(enter=600)), ("in at 800", {}), ("in at 1000", dict(enter=1000)), ("2 days late", dict(delay=2)), ("5 days late", dict(delay=5)),
                         ("spreads x2", dict(mult=2.0)), ("spreads x3", dict(mult=3.0)), ("spreads of closed hours", dict(shut=True)), ("one place", dict(places=1))):
            out = []
            for start, end in (("2010-01-01", R.LEARN_END), READ):
                s, use, tr = T.play(names, start, end, **kw)
                g = np.array([q[3] for q in tr] or [np.nan])
                out.append(f"{start[:4]}-{end[:4]} {say(s)}, {len(tr)} trades of {g.mean():+.0f}, worst {g.min():+.0f}, in use {use:.0%}")
            print(f"   {lab}, {name}: " + "; ".join(out))
    print("   every trade since 2020, in at 800, five places, all pairs:")
    for q in sorted(T.play(ALL, *READ)[2], key=lambda q: q[1]):
        print(f"      {q[0]}, {q[1]} to {q[2]}: {q[3]:+.0f}")


if __name__ == "__main__":
    for part in (split_day, yardsticks, asked_for, second_number, official, lead):
        part()
