"""The law of the gap between two shares of one company, on the three markets already read (Brazil 1995-2026, Korea 2020-2026, the owner's pairs 2010-2026). Learning: no rule is judged here.

    python scripts/measure_twin_gap.py > experiments/twin_twice_v1/results/gap_law.txt          # about two minutes

1. How far does a gap move in h days? Usual move (root of the mean square; the middle line) = s x h^H. H = 1/2: a free walk, nothing comes back. H = 0: a fixed level. In between: it comes back, ever more slowly.
2. What does such a memory say of the next h days? The best forecast for an exponent H (Carl Nuzman, Vincent Poor, 2000; used on volatility by Jim Gatheral, Thibault Jaisson, Mathieu Rosenbaum, 2018):
       expected gap in h days = sum over the past of x(t - s) w(s), with w(s) proportional to 1 / ((s + h) s^(H + 1/2)),
   beside the rule's habit, the mean of 125, 250 and 500 closes. Slope of the real move on the expected one (1: exact), one day skipped, and the share of the moves it explains.
3. Which level pulls a gap: its own habit, or the price of the ordinary share? Mean move a day over the next twenty days, one skipped, on both distances at once.
    python scripts/measure_twin_gap.py after > experiments/twin_twice_v1/results/after.txt     # half a minute: R586 after its read, without its false gain
    python scripts/measure_twin_gap.py cash fresh; ... cash read; ... cash korea               # a minute and a half, 15 seconds for Korea: what a buyer who had cash is paid (results/cash.txt)
    python scripts/measure_twin_gap.py law > experiments/twin_twice_v1/results/gap_pays.txt     # what a gap that comes back pays: formula, simulation, table
    python scripts/measure_twin_gap.py who > experiments/new_shares_v1/results/who.txt          # five seconds, after R587's read: which side closes the gap of Warsaw's new shares on the last day

Gaps in basis points; moves cut at 6,000 bp; errors with the quarters of the year as independent pieces. The line-days are those on which the rule could choose the line.
"""
from __future__ import annotations

import math
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_new_shares as W                                     # noqa: E402
import run_twin_brazil as B                                    # noqa: E402
import run_twin_korea as Q                                     # noqa: E402
import run_twin_shares as R                                    # noqa: E402
import twin_brazil_posthoc as L                                # noqa: E402
import twin_shares_posthoc as P                                # noqa: E402

END = "2026-09-30"
DAYS = np.array([1, 2, 5, 10, 20, 40, 60, 90, 125, 180, 250, 375, 500])
SPANS = {"Brazil": (("1995-01-03", "2002-12-31"), ("2003-01-01", "2007-12-31"), ("2008-01-02", "2019-12-31"), ("2020-01-02", END), ("1995-01-03", END)),
         "Korea": (("2020-07-01", END),), "Owner's pairs": (("2010-01-01", "2019-12-31"), ("2020-01-02", END))}


def markets() -> dict:
    """name -> days, gap, distance from the habit, side of the rare share, line-days that may be chosen."""
    out = {}
    M = B.Market(r for r in B.rows(1994, 2026) if r["date"] <= END)
    out["Brazil"] = (M.days, M.gap, M.dist, M.side, M.fit)
    rows = list(Q.shares())
    with Q.korean():
        K = B.Market(iter(rows))
    out["Korea"] = (K.days, K.gap, K.dist, K.side, K.fit)
    T, half = P.Thin(), R.spreads(P.ALL)
    dist = B.kept(np.column_stack([R.distance(v) for v in T.V.T]))
    out["Owner's pairs"] = (T.days, L.one_unit(T), dist, np.tile(np.where(half[:, 0] >= half[:, 1], 1, -1), (len(T.days), 1)), ~np.isnan(dist))
    return out


def moves(F: np.ndarray, ok: np.ndarray, lo: int, hi: int) -> np.ndarray:
    """Usual move over each of DAYS, starting on a line-day of the span and ending inside it; lines with 120 such days at least, five lines at least."""
    out = np.full(len(DAYS), np.nan)
    for k, h in enumerate(DAYS):
        if hi - h - lo < 100:
            continue
        d = np.clip(F[lo + h:hi] - F[lo:hi - h], -6000, 6000)
        m = ok[lo:hi - h] & ~np.isnan(d)
        n = m.sum(axis=0)
        if (n > 120).sum() >= 5:
            out[k] = np.sqrt(np.median((np.where(m, d, 0.0) ** 2).sum(axis=0)[n > 120] / n[n > 120]))
    return out


def exponent(v: np.ndarray, lo: int, hi: int) -> float:
    m = ~np.isnan(v) & (DAYS >= lo) & (DAYS <= hi)
    return float(np.polyfit(np.log(DAYS[m]), np.log(v[m]), 1)[0]) if m.sum() > 2 else float("nan")


def weights(h: int, H: float, n: int = 1500) -> np.ndarray:
    """What each past close weighs in the gap expected h days ahead; the first one takes the last day's integral, whose edge is infinite but sums."""
    a, g = H + 0.5, np.geomspace(1e-4, 1, 200)
    first = np.trapezoid(1 / ((g + h) * g ** a), g) + 1e-4 ** (1 - a) / (1 - a) / h
    s = np.arange(1, n) + 0.5
    return np.concatenate([[first], 1 / ((s + h) * s ** a)])


def expected(gap: np.ndarray, h: int, H: float = 1 / 3) -> np.ndarray:
    """Move expected over the next h days: the law's level less the median of the last five closes; known from the 112th close on."""
    W, out = weights(h, H), np.full(gap.shape, np.nan)
    for j in range(gap.shape[1]):
        at = np.where(~np.isnan(gap[:, j]))[0]
        if len(at) >= B.FIRST:
            m = np.median(np.lib.stride_tricks.sliding_window_view(gap[at, j], B.SMOOTH), axis=1)
            total = np.cumsum(np.concatenate([W, np.zeros(max(0, len(m) - len(W)))]))[:len(m)]
            i = np.arange(B.FIRST - 1, len(at)) - (B.SMOOTH - 1)
            out[at[i + B.SMOOTH - 1], j] = (np.convolve(m, W)[:len(m)] / total - m)[i]
    return B.kept(out)


def slopes(y: np.ndarray, X: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Least squares without a constant; errors with each quarter as one piece; share of the squares explained."""
    A = X.T @ X
    b = np.linalg.solve(A, X.T @ y)
    e = y - X @ b
    g = [X[q == k].T @ e[q == k] for k in np.unique(q)]
    V = np.linalg.solve(A, np.linalg.solve(A, sum(np.outer(x, x) for x in g)).T) * len(g) / max(len(g) - 1, 1)
    return b, np.sqrt(np.diag(V)), 1 - (e ** 2).sum() / (y ** 2).sum()


def ahead(F: np.ndarray, h: int) -> np.ndarray:
    """Move of the gap from tomorrow's close to the close h days later."""
    out = np.full(F.shape, np.nan)
    out[:len(F) - 1 - h] = np.clip(F[1 + h:] - F[1:len(F) - h], -6000, 6000)
    return out


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    every = markets()
    quarter = {k: np.array([d[:4] + str((int(d[5:7]) - 1) // 3) for d in v[0]]) for k, v in every.items()}
    on = lambda k, a, z: ((np.array(every[k][0]) >= a) & (np.array(every[k][0]) <= z))[:, None]
    print("1. Usual move of a gap over h days, bp, and the exponent H of h (0: a fixed level, 1/2: a free walk)")
    print("   days:", *DAYS)
    for k, spans in SPANS.items():
        days, gap, _, _, fit = every[k]
        for a, z in spans:
            v = moves(B.filled(gap), fit, *(int(np.searchsorted(days, x)) for x in (a, z)))
            print(f"   {k}, {a[:4]}-{z[:4]}:", *("-" if np.isnan(x) else f"{x:.0f}" for x in v), "| H, 1 to 20 days", f"{exponent(v, 1, 20):.2f}, 20 to 125", f"{exponent(v, 20, 125):.2f}, 125 to 500", f"{exponent(v, 125, 500):.2f}, all {exponent(v, 1, 500):.2f}")
    print("2. Slope of the real move on the expected one (error), and the share of the moves explained: the law with H = 1/3, nothing fitted | the habit of 125, 250 and 500 closes")
    for k, spans in SPANS.items():
        _, gap, dist, _, fit = every[k]
        F = B.filled(gap)
        for h in (20, 60, 125):
            law, y = expected(gap, h), ahead(F, h)
            for a, z in spans[-1:]:
                m = fit & on(k, a, z) & ~np.isnan(law) & ~np.isnan(dist) & ~np.isnan(y)
                q = np.broadcast_to(quarter[k][:, None], m.shape)[m]
                r = [slopes(y[m], np.clip(x[m], -4000, 4000)[:, None], q) for x in (law, -dist)]
                print(f"   {k}, {a[:4]}-{z[:4]}, {h} days ahead: " + " | ".join(f"{b[0]:.2f} ({s[0]:.2f}), {c:.1%}" for b, s, c in r))
    print("3. What pulls a rare share, % of each distance a day (t): its habit | the price of the ordinary share")
    for title, cond in (("every line-day", lambda z: z > -1e9), ("rare share 400 bp or more under its habit", lambda z: z >= 400), ("400 bp or more above it", lambda z: z <= -400)):
        acc = []
        for k, spans in SPANS.items():
            _, gap, dist, side, fit = every[k]
            F = B.filled(gap)
            y, z, p = side * ahead(F, 20) / 20, np.clip(-side * dist, -2000, 2000), np.clip(-side * F, -5000, 5000)
            for a, e in spans[:-1] if len(spans) > 2 else spans:
                m = fit & on(k, a, e) & ~np.isnan(y) & ~np.isnan(z) & ~np.isnan(gap) & cond(z)
                acc.append(slopes(y[m], np.column_stack([z[m], p[m]]), np.broadcast_to(quarter[k][:, None], m.shape)[m])[:2])
        b, s = np.array([x[0] for x in acc]), np.array([x[1] for x in acc])
        w = 1 / s ** 2
        pooled = (w * b).sum(axis=0) / w.sum(axis=0)
        print(f"   {title}: " + " | ".join(f"{100 * x:+.3f} ({t:+.1f}), above zero in {int((b[:, i] > 0).sum())} of {len(b)} windows" for i, (x, t) in enumerate(zip(pooled, pooled * np.sqrt(w.sum(axis=0))))))


def after() -> None:
    """R586 after its read. The protocol adds what a share left alone did since the last common day; on 1999-06-07 Embraer grouped 100 shares into one while its other class changed code, and the grouping came out as a gain."""
    import copy
    import run_twin_twice as T
    warnings.filterwarnings("ignore")
    them = T.fresh()

    def fixed(way: str) -> list:
        out = []
        for M, q in them:
            W, own = copy.copy(M), tuple(x.copy() for x in M.own)
            if way == "nothing added":
                own = tuple(np.zeros_like(x) for x in own)
            elif way != "as frozen" and ("EMBR3", "EMBR5") in M.lines:
                j = M.lines.index(("EMBR3", "EMBR5"))
                own[0][M.days.index("1999-06-07"):, j] -= 1e4 * np.log(100)
                if way == "less what the other class did under its new code":
                    own[0][M.days.index("1999-08-31"):, j] -= 1e4 * np.log(5.32 / (100 * 0.02))
            W.own = own
            out.append((W, q))
        return out
    print("1. The frozen criteria with what is added for a share left alone, four ways: every day | without right days | 1995-2026 alone")
    for way in ("as frozen", "nothing added", "less the grouping", "less what the other class did under its new code"):
        b = T.books(fixed(way))
        word, s = T.verdict(b)
        print(f"   {way}: {word} | " + " | ".join(f"{x['mean']:+.2f} ({x['se']:.2f}), t {x['t']:+.2f}" for x in s), "| Embraer, net of the place", [round(q["net"]) for x in b for q in x["trades"] if q["line"] == ("EMBR3", "EMBR5") and q["end"] == "one share alone"])
    raw, them = them, fixed("nothing added")
    print("2. The whole read again, nothing added")
    T.save = lambda *_: None
    T.reads(them, "run")
    b = T.books(them)
    print("3. Windows, bp a day of all the money, nothing added")
    for a, z in (("1990", "1993"), ("1995", "2002"), ("2003", "2007"), ("2008", "2019"), ("2020", "2026"), ("2023", "2026")):
        cut = [x for x in (dict(x, on=x["on"] & np.array([a <= d[:4] <= z for d in x["days"]])) for x in b) if x["on"].any()]
        print(f"   {a} to {z}: net {B.say(T.money(cut))} | before costs {B.say(T.money(cut, 'gross'))} | without the moves above {B.JUMP:.0f} bp {B.say(T.money(B.less(cut, 'leap')))}")
    for lab, bs in (("both sets", b), ("1995 to 2026", b[1:])):
        day, month = np.concatenate([(x["gain"] / x["places"])[x["on"]] for x in bs]), {}
        for x in bs:
            for d, g, o in zip(x["days"], x["gain"] / x["places"], x["on"]):
                if o:
                    month[d[:7]] = month.get(d[:7], 0.0) + g
        v, k = np.array(list(month.values())), list(month)
        print(f"   {lab}, by month: days above zero {np.mean(day > 0):.0%}, skew {((day - day.mean()) ** 3).mean() / day.std() ** 3:+.1f}; months above zero {np.mean(v > 0):.0%}, worst {v.min():+.0f} ({k[v.argmin()]}), best {v.max():+.0f} ({k[v.argmax()]}, {v.max() / v.sum():.0%} of the gain) | {day.mean() * 2.52:+.1f}% a year, {day.mean() * .2:+.2f} euros a day on 2,000")
    print("4. Where the gain sits: net of a place, bp (error); both sets")
    R = [dict(q, stay=M.days.index(q["to"]) - M.days.index(q["since"]), worth=float(np.exp(K.own[u][M.days.index(q["since"]), M.lines.index(q["line"])] / 1e4)))
         for (M, _), (K, _), x in zip(them, raw, b) for q in x["trades"] for u in (0 if q["side"] > 0 else 1,)]
    for lab, key, edges in (("distance from the habit at the purchase", "at", (-1e6, -3000, -2000, -1500, -1000, 0)), ("under the ordinary share by", "premium", (-1e6, -5000, -2500, -1000, -500, 0)), ("worth of a share since 1995, reais", "worth", (0, .1, 1, 5, 20, 1e6)), ("days held", "stay", (0, 10, 30, 60, 120, 250, 1e6))):
        for a, z in zip(edges[:-1], edges[1:]):
            v = np.array([q["net"] for q in R if a <= q[key] < z and (key != "worth" or q["since"] > "1995")])
            print(f"   {lab}, {a:g} to {z:g}: {len(v)} places, {v.mean():+.0f} ({v.std(ddof=1) / len(v) ** .5:.0f}), sum {v.sum():+.0f}")



def column(M: B.Market) -> dict[str, int]:
    return {c: k for k, c in enumerate(sorted({c for x in M.lines for c in x}))}


def alone(M: B.Market, source: list[dict], wild: float = np.inf) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each share's own move of the day; is the day free of a right gone off, of a new unit of its price and of a move above `wild`; and the market: the average move of the ordinary shares of the companies that fit the day before."""
    at, col = {d: i for i, d in enumerate(M.days)}, column(M)
    own, tag = np.full((len(at), len(col)), np.nan), np.full((len(at), len(col)), np.nan)
    for r in source:
        if (k := col.get(r["code"])) is not None:
            own[at[r["date"]], k], tag[at[r["date"]], k] = 1e4 * np.log(r["last"]), r["issue"]
    step = lambda x: np.vstack([np.zeros((1, x.shape[1])), np.nan_to_num(np.diff(B.filled(x), axis=0))])
    d, good = step(own), step(tag) == 0
    good &= np.abs(d) <= wild
    one, two = ([col[x[u]] for x in M.lines] for u in (0, 1))
    rare, plain = np.where(M.side > 0, one, two), np.where(M.side > 0, two, one)
    market = np.zeros(len(at))
    for t in range(1, len(at)):
        k = np.unique(plain[t - 1][M.fit[t - 1]])
        k = k[good[t, k]]
        market[t] = d[t, k].mean() if len(k) else 0.0
    return d, good, market


def by_itself(M: B.Market, source: list[dict], wild: float = np.inf) -> tuple[np.ndarray, np.ndarray]:
    """Of each line, what the share that was the rare one two closes before moves above the market in the day, and what the ordinary one does."""
    d, good, market = alone(M, source, wild)
    col, side = column(M), np.vstack([np.zeros((2, len(M.lines)), int), M.side[:-2]])
    one, two = ([col[x[u]] for x in M.lines] for u in (0, 1))
    above = np.where(good, d - market[:, None], 0.0)
    return tuple(np.take_along_axis(above, of, axis=1) for of in (np.where(side > 0, one, two), np.where(side > 0, two, one)))


def owned(M: B.Market, own: tuple, trades: list[dict]) -> tuple[list[dict], np.ndarray]:
    """Of each place of a book, what the share bought did by itself while it was held, above the market, less the two orders: what a buyer who had cash is paid (`net` stays the gain above the ordinary share of the same
    company); and the same day by day, each place counted for its part. The share is the one bought, even when it stops being the rare one. own: what `alone` gives."""
    (d, good, market), at, col = own, {x: i for i, x in enumerate(M.days)}, column(M)
    out, book = [], np.zeros(len(M.days))
    for q in trades:
        i, k, cost = slice(at[q["since"]] + 1, at[q["to"]] + 1), col[q["line"][0 if q["side"] > 0 else 1]], q["gross"] - q["net"]
        above = np.where(good[i, k], d[i, k] - market[i], 0.0)
        out.append(dict(q, days=i.stop - i.start, paid=float(above.sum()) - cost, moves=above))
        book[i] += q["part"] * above
        book[i.stop - 1] -= q["part"] * cost
    return out, book


WINDOWS = ("1990", "1993"), ("1995", "2026"), ("1995", "2002"), ("2003", "2007"), ("2008", "2019"), ("2020", "2026"), ("2023", "2026")


def cash(where: str) -> None:
    """The rule of R586 for a buyer who had cash: its gain above the market, not above the ordinary share of the same company, which falls on its own when it was the dear one. After the reads: nothing here is a test."""
    import run_twin_twice as T
    warnings.filterwarnings("ignore")
    if where == "korea":
        return korea(T)
    rows = lambda source: [dict(r, last=B.worth(float(r["last"]), float(r["bid"]), float(r["ask"]))) for r in source]
    new = rows(r for r in B.rows(1994, 2026) if r["date"] <= T.NEW[1])
    sets = [(M, q, new) for M, q in T.spent()] if where == "read" else [(M, q, src) for (M, q), src in zip(T.fresh(), (rows(T.before()), new))]
    both, each, wide = [], [], []
    for M, (a, z), source in sets:
        M.own = tuple(np.zeros_like(x) for x in M.own)                                      # nothing added for a share left alone: the false gain of R586
        b, end = T.hold(M, a, z), len([d for d in M.days if d <= z])
        (q, book), calm = owned(M, alone(M, source), b["trades"]), owned(M, alone(M, source, 4000.0), b["trades"])[1]
        both.append(dict(b, gain=book[:end], same=b["gain"], fall=b["gain"] - book[:end], calm=calm[:end]))
        each += q
        wide += [(M.days[M.days.index(x["since"]) + 1 + i], x["line"], round(float(x["moves"][i]))) for x in q for i in np.where(np.abs(x["moves"]) > 4000)[0]]
    print(f"Brazil, {'shares read before R586' if where == 'read' else 'the shares of R586'}, five whole places, after costs, bp a day of all the money: above the market {B.say(T.money(both))}; "
          f"above the ordinary share of the same company {B.say(T.money(both, 'same'))}; the second counts the fall of that share under the market, {B.say(T.money(both, 'fall'))}\n"
          f"   moves of a held share above 4,000 bp in a day: {len(wide)}, sum {sum(x[2] for x in wide):+d} bp of a place, largest {sorted(wide, key=lambda x: -abs(x[2]))[:4]}; without them, above the market {B.say(T.money(both, 'calm'))}")
    for a, z in WINDOWS:
        if cut := [x for x in (dict(x, on=x["on"] & np.array([a <= d[:4] <= z for d in x["days"]])) for x in both) if x["on"].any()]:
            print(f"   {a} to {z}: above the market {B.say(T.money(cut))}; without the moves above 4,000 bp {B.say(T.money(cut, 'calm'))}; the fall of the ordinary share {B.say(T.money(cut, 'fall'))}")
    n = sum(int(x["on"].sum()) for x in both)
    for lab, v in (("place by place", np.array([q["paid"] for q in each])), ("those bought since 1995", np.array([q["paid"] for q in each if q["since"] > "1995"]))):
        print(f"   {lab}: {len(v)} places, {v.mean():+.0f} bp above the market on average, middle {np.median(v):+.0f}, above zero {(v > 0).mean():.0%}, worst {v.min():+.0f}, best {v.max():+.0f}")
    print(f"   check: the sum of the places over {n} days and five places gives {sum(q['paid'] for q in each) / 5 / n:+.2f} bp a day of all the money")


def speed(x: np.ndarray, y: np.ndarray, k: np.ndarray) -> tuple[float, float]:
    """Slope of y on x over the lines k of each day, both less their average of the day (five lines at least), each day one independent piece; and its error."""
    w = k.sum(axis=1) >= 5
    k, n = k[w], k[w].sum(axis=1)
    x, y = np.where(k, x[w], 0.0), np.where(k, y[w], 0.0)
    xy, xx = (x * y).sum(axis=1) - x.sum(axis=1) * y.sum(axis=1) / n, (x * x).sum(axis=1) - x.sum(axis=1) ** 2 / n
    b = xy.sum() / xx.sum()
    return float(b), float(np.sqrt(((xy - b * xx) ** 2).sum() * len(n) / (len(n) - 1)) / xx.sum())


def korea(T) -> None:
    """The same in Korea on July 2020 to September 2026 (read by R585): every call in a place of 400 euros, then what a rare share does by its distance, and how long a paper lane would take."""
    source = list(Q.shares())
    M = T.Shares(iter(source), B.WORTH)
    a, z = "2020-07-01", END
    q = owned(M, alone(M, source, 4000.0), T.hold(                                          # no share moves by more in a session there (the limit is 30%): a new unit of price
        M, a, z, places=10 ** 6, fee=65.0, lost=5000.0)["trades"])[0]
    v, days = np.array([x["paid"] for x in q]), np.array([x["days"] for x in q])
    top = np.sort(v)[::-1]
    print(f"Korea, every call in a place of 400 euros: {len(v)} calls, {days.mean():.0f} days held on average, after costs above the market {v.mean():+.0f} bp a call, middle {np.median(v):+.0f}, above zero {(v > 0).mean():.0%}, worst {v.min():+.0f}, "
          f"best {v.max():+.0f}; without the best three {top[3:].mean():+.0f}, without the best ten {top[10:].mean():+.0f}")
    rare, n, on = by_itself(M, source, 4000.0)[0], len(M.days), np.array([a <= d <= z for d in M.days])
    held, X, under = np.zeros((n, len(M.lines)), bool), np.full((n, len(M.lines)), np.nan), np.zeros((n, len(M.lines)), bool)
    for x in q:
        held[M.days.index(x["since"]) + 1:M.days.index(x["to"]) + 1, M.lines.index(x["line"])] = True
    X[2:], under[2:] = -(M.side * M.dist)[:-2], (M.side * B.filled(M.gap))[:-2] < 0
    ok = np.zeros(X.shape, bool)
    ok[2:] = M.fit[:-2] & ~np.isnan(M.gap[1:-1]) & ~np.isnan(M.gap[2:]) & ~M.right[2:]
    ok &= on[:, None] & ~np.isnan(X)
    cost = sum(x["gross"] - x["net"] for x in q) / days.sum()

    def daily(Y: np.ndarray, m: np.ndarray) -> tuple[float, float]:
        """Mean of Y over the line-days of m, and its error with each day as one independent piece."""
        c, g = m.sum(axis=1), np.where(m, Y, 0.0).sum(axis=1)
        k = c > 0
        mean = g[k].sum() / c[k].sum()
        return mean, float(np.sqrt(((g[k] - mean * c[k]) ** 2).sum()) / c[k].sum())
    for lab, Y in (("moves as they are", rare), ("each move counted for 300 bp at most", np.clip(rare, -300, 300))):
        m, e = daily(Y, held & on[:, None])
        print(f"   {lab}: a share held by the rule {m:+.2f} bp a day above the market (error {e:.2f}), before costs of {cost:.2f}; by distance under its habit two closes before:")
        for lo, hi in ((-np.inf, -1500), (-1500, -800), (-800, 800), (800, 1500), (1500, np.inf)):
            k = ok & (X >= lo) & (X < hi)
            print(f"      {lo:>5g} to {hi:>5g} bp: " + " (".join(f"{x:+.1f}" if i == 0 else f"{x:.1f})" for i, x in enumerate(daily(Y, k))) + f"; under the ordinary share as well " + " (".join(f"{x:+.1f}" if i == 0 else f"{x:.1f})" for i, x in enumerate(daily(Y, k & under))))
    x, y = np.clip(X, -1500, 1500), np.clip(rare, -300, 300)
    print("   the part of its distance that a rare share takes back by itself in a day (distance cut at 1,500 bp, move at 300, both less their average of the day, five lines at least): " + "; ".join(
        f"{lab} {100 * b:+.2f}% (error {100 * e:.2f})" for lab, k in (("all lines", ok), ("those above their habit", ok & (X < 0)), ("those under it", ok & (X > 0))) for b, e in [speed(x, y, k)]))
    m, e = daily(rare, held & on[:, None])
    sd, net = e * np.sqrt(on.sum()), m - cost
    for lab, g in (("as large as in these years", net), ("half of it", net / 2)):
        print(f"   years of paper to tell a net gain {lab} ({g:.1f} bp a day held) from zero, two errors, half of the time: {(2 * sd / g) ** 2 / 246:.0f}; four times out of five: {((2 + 0.84) * sd / g) ** 2 / 246:.0f}")


def cycle(A: float, n: int = 4000) -> tuple[float, float]:
    """In units of 1 / k: mean time from the habit down to A standard deviations and back (Bertram, 2010), and the part of it spent on the way back, while the share is held."""
    u = (np.arange(n) + 0.5) * A / n
    w = np.sqrt(2 * np.pi) * np.exp(u * u / 2) * A / n
    return float(w.sum()), float((w * np.array([math.erfc(x / math.sqrt(2)) / 2 for x in u])).sum())


def law() -> None:
    """What a gap that comes back pays someone with cash who buys it A standard deviations under its habit and sells it at the habit: the formula, a simulation, a table."""
    k, S, c, A = 0.005, 1200.0, 150.0, 1.0
    T, H = cycle(A)
    print(f"formula, k {k:.1%} a day, S {S:g}, c {c:g}, A {A:g}: {k * (A * S - c) / T:.2f} bp a day a line watched, {k * (A * S - c) / H:.2f} a day held, {H / k:.0f} days held, {252 * k / T:.2f} calls a year")
    rng, n, days, sd = np.random.default_rng(1), 400, 20000, S * math.sqrt(2 * k)
    x, held, gain, out, calls = rng.normal(0, S, n), np.zeros(n, bool), 0.0, 0, 0
    for _ in range(days):
        dx = -k * x + sd * rng.normal(size=n)
        gain, out, x = gain + dx[held].sum(), out + held.sum(), x + dx
        new = ~held & (x <= -A * S)
        calls, held = calls + new.sum(), (held | new) & ~(held & (x >= 0))
    print(f"simulated, 400 lines, 20,000 days: {(gain - c * calls) / n / days:.2f}, {(gain - c * calls) / out:.2f}, {out / calls:.0f}, {calls / n / days * 252:.2f}")
    print("half-life in days | S | c | net a day held at two S | days held | gain / risk a year of one place")
    T, H = cycle(2.0)
    for half, S, c in ((139, 1200, 150), (139, 3000, 150), (60, 800, 100), (30, 600, 100), (15, 400, 100)):
        k = math.log(2) / half
        net = k * (2 * S - c) / H
        print(f"{half} | {S} | {c} | {net:.1f} | {H / k:.0f} | {net / (S * math.sqrt(2 * k)) * math.sqrt(252):.2f}")


def last_days(E: list[dict], wig: dict[str, float]) -> np.ndarray:
    """R587's events, chosen by its rule or not: gap at the close of the last day but one, then the move of the ordinary share and of the new one to the sale, above the index (bp, logarithms). Both trade that day, the new one for 10,000 zlotys or more."""
    out = []
    for e in E:
        o = {r["day"]: r for r in e["old"]}.get(e["new"][-2]["day"]) if len(e["new"]) > 2 else None
        n, s = e["new"][-2] if o else None, W.way_out(e)
        if o and s and n["volume"] > 0 and o["volume"] > 0 and W.value(n) >= W.SMALL:
            end = math.log(W.average(s)) - math.log(wig[s["day"]] / wig[n["day"]])
            out.append([1e4 * math.log(o["close"] / n["close"]), 1e4 * (end - math.log(o["close"])), 1e4 * (end - math.log(n["close"]))])
    return np.array(out)


def pulls(gap: np.ndarray, move: np.ndarray) -> tuple[float, float, float, float]:
    """move = a + b x gap, with the errors that let each event have its own size: a, its error, b, its error."""
    A = np.column_stack([np.ones(len(gap)), gap])
    b = np.linalg.lstsq(A, move, rcond=None)[0]
    v = np.linalg.inv(A.T @ A) @ (A.T * (move - A @ b) ** 2) @ A @ np.linalg.inv(A.T @ A)
    return b[0], v[0, 0] ** 0.5, b[1], v[1, 1] ** 0.5


def who() -> None:
    E, wig = W.market()
    X = last_days(E, wig)
    g = X[:, 0]
    print(f"{len(X)} of {len(E)} events: gap at the close of the last day but one, ordinary share over the new one: middle {np.median(g):+.0f} bp, mean {g.mean():+.0f}, a tenth under {np.quantile(g, 0.1):+.0f}, a tenth over {np.quantile(g, 0.9):+.0f}, above zero {np.mean(g > 0):.0%}")
    print("from that close to the sale, above the index, before costs (error):")
    for lo, hi in ((-1e9, 0), (0, 100), (100, 300), (300, 600), (600, 1e9)):
        x = X[(g >= lo) & (g < hi)]
        m, e = x.mean(0), x.std(0, ddof=1) / len(x) ** 0.5
        print(f"   gap {'under 0' if lo < -1e8 else f'{lo:.0f} or more' if hi > 1e8 else f'{lo:.0f} to {hi:.0f}':>12}: {len(x):>3} events, mean gap {m[0]:+6.0f}; ordinary share {m[1]:+6.0f} ({e[1]:.0f}), new share {m[2]:+6.0f} ({e[2]:.0f})")
    print("part of the gap taken by the new share, what a buyer with cash is paid; the rest is the fall of the ordinary share:")
    for lo in (200, 300, 600):
        k = g >= lo
        print(f"   gap {lo} or more: {k.sum()} events; the middle one {np.median(X[k, 2] / g[k]):.0%}; all their moves over all their gaps {X[k, 2].sum() / g[k].sum():.0%}, without the widest gap ({g.max():.0f} bp) {X[k & (g < g.max()), 2].sum() / g[k & (g < g.max())].sum():.0%}")
    for lab, k in (("all", g < 1e9), ("the two gaps of 3,000 bp or more left out", np.abs(g) < 3000)):
        a, ea, b, eb = pulls(g[k], X[k, 2])
        print(f"   as a line, {lab}: move of the new share = {a:+.0f} ({ea:.0f}) {b:+.2f} ({eb:.2f}) x gap ({k.sum()} events)")
    print("gap by session before the end, both traded that day, events of 31 sessions or more (last session: 1):")
    for back in (30, 20, 15, 10, 8, 6, 4, 2, 1):
        v = []
        for e in E:
            n = e["new"][-back] if len(e["new"]) > 30 else None
            o = {r["day"]: r for r in e["old"]}.get(n["day"]) if n else None
            if o and n["volume"] > 0 and o["volume"] > 0:
                v.append(1e4 * math.log(o["close"] / n["close"]))
        v = np.array(v)
        print(f"   {back:>2}: {len(v)} events, middle {np.median(v):+.0f}, mean (cut at 5,000) {np.clip(v, -5000, 5000).mean():+.0f}, 300 or more {np.mean(v >= 300):.0%}")


if __name__ == "__main__":
    {"after": after, "cash": lambda: cash(sys.argv[2]), "law": law, "who": who}.get("".join(sys.argv[1:2]), main)()
