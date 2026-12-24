"""How long should a habit remember, and what is left of the gain for 2,000 euros? Looked at after the reads of R582 and R583, on years already read. It decides nothing.

    python scripts/twin_brazil_posthoc.py seen > experiments/twin_memory_v1/results/seen.txt         # a minute and a half; needs data/b3_twins/ and data/twin_shares/ (private quotes)
    python scripts/twin_brazil_posthoc.py pieces >> experiments/twin_memory_v1/results/seen.txt      # a minute and a half
    python scripts/twin_brazil_posthoc.py after > experiments/twin_brazil_v1/results/after.txt       # a minute and a half; written after the last look, opens 2020 to 2026
    python scripts/twin_brazil_posthoc.py formula > experiments/twin_memory_v1/results/formula.txt   # a minute; the same
    python scripts/twin_brazil_posthoc.py fills > experiments/twin_brazil_v1/results/fills.txt       # a minute; asked by the readers of the results: four ways to pass the order
    python scripts/twin_brazil_posthoc.py spread > experiments/twin_korea_v1/results/spread.txt      # half a minute; which formula guesses a spread where the quotes are real, for R585 where there are none
    python scripts/twin_brazil_posthoc.py markets > experiments/twin_korea_v1/results/after.txt      # a minute; after R585's read: the three markets side by side, the move all rare shares share, 2,000 euros at the real fee

Net gain of a day out = what the gap gives back in a day, less the cost of a call spread over the days it lasts: net(N) = g(N) - C / H(N), N closes of memory. A habit that forgets
walks towards the price and closes the call without a gain, so H grows with N; a habit that never forgets waits for a level that may be gone, so g can fall with N.
"""
from __future__ import annotations

import collections
import copy
import json
import sys
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                     # noqa: E402
import run_twin_memory as R583                                  # noqa: E402
import run_twin_shares as R                                     # noqa: E402
import twin_shares_posthoc as P                                 # noqa: E402

LAST = 2019                                                      # nothing later is opened by `seen` and `pieces`, written before the last look
MEMORY = {"60": (60,), "125": (125,), "250": (250,), "500": (500,), "1,000": (1000,), "1,500": (1500,), "2,500": (2500,), "all the past": (10 ** 6,), "R582: 125, 250, 500": (125, 250, 500)}
SPANS = {"1995-2002 and 2008-2019": B.FIRST_LOOK, "1995-2002": (B.FIRST_LOOK[0],), "2003-2007": B.LEARN, "2008-2012": (("2008-01-02", "2012-12-31"),), "2013-2019": (R583.SEEN,), "2008-2019": (("2008-01-02", "2019-12-31"),)}
K = np.array([1, 2, 3, 5, 10, 20, 40, 60, 90, 125, 180, 250, 350, 500, 700, 1000, 1400])


def mean(books, what="gain", places=0) -> str:
    return B.say(B.ratio(B.quarters(books, what, places)))


def channels(books, trades) -> str:
    """Net, what the gap gives back a day, cost of a call, days a call lasts: days and costs in whole places."""
    q, g = B.quarters(books), B.quarters(books, "gross")
    days, n = q[:, 1].sum(), max(trades, 1)
    return f"net {B.say(B.ratio(q))} | gross {g[:, 0].sum() / days:+.2f} less {(g[:, 0].sum() - q[:, 0].sum()) / n:.0f} bp a call over {days / n:.0f} days | {trades} calls, {days:.0f} place-days, sum {q[:, 0].sum():+.0f}"


def brazil(name: str) -> dict:
    M = B.HERE
    D = B.kept(np.column_stack([B.distance(M.gap[:, j], windows=MEMORY[name]) for j in range(M.gap.shape[1])]))
    out = {}
    for lab, spans in SPANS.items():
        if lab not in ("1995-2002 and 2008-2019", "2003-2007") and name not in ("all the past", "R582: 125, 250, 500"):
            continue
        b, five, one = ([B.play(M, *q, dist=D, places=k) for q in spans] for k in (None, 5, 1))
        out[lab] = dict(line=f"{channels(b, sum(len(x['trades']) for x in b))} | no right days {mean(B.less(b, 'off'))} | of all the money: 5 places {mean(five, places=5)}, 1 place {mean(one, places=1)}",
                        quarters=R583.by_quarter(b), b=b if lab == "1995-2002 and 2008-2019" and name == "all the past" else None)
    return out


def europe(names, start: str, end: str, windows, places: int | None = None, sized: bool = True, fee: float = B.FEE) -> dict:
    """R582's rule on R581's pairs, against the liquid class: middle quotes, spreads of 2026-12-23. fee: bp of a whole place a change."""
    half, T = R.spreads(P.ALL).sum(axis=1), P.Thin()
    T.x = np.column_stack([R.distance(T.V[:, j], windows=windows) for j in range(T.V.shape[1])]) * np.where(R.spreads(P.ALL)[:, 0] >= R.spreads(P.ALL)[:, 1], 1, -1)
    for t in range(1, len(T.x)):                                                                 # the last distance known, one day old at most here
        gone = np.isnan(T.x[t]) & (T.seg[t] == T.seg[t - 1])
        T.x[t] = np.where(gone, T.x[t - 1], T.x[t])
    S = B.kept(np.column_stack([B.swing(T.V[:, j]) for j in range(T.V.shape[1])]))
    a, z = next(i for i, t in enumerate(T.days) if t >= start), sum(t <= end for t in T.days)
    gain, gross, out, on, held, trades = np.zeros(z), np.zeros(z), np.zeros(z), np.zeros(z, bool), {}, []
    J = [P.ALL.index(q) for q in names]
    for t in range(max(a, 1), z - 1):
        x, quoted, same = T.x[t - 1], ~np.isnan(T.V[t]), T.seg[t] == T.seg[t - 1]
        for j in [j for j in held if quoted[j] and not (same[j] and x[j] < 0)]:
            h = held.pop(j)
            gain[t - 1] -= h["part"] * h["cost"]
            trades.append(h)
        can = []
        for j in J:
            if j in held or not quoted[j] or not same[j] or not x[j] <= -B.ENTER or np.isnan(S[t - 1, j]):
                continue
            part = min(1.0, B.CALM / max(S[t - 1, j], 1)) if sized else 1.0
            c = fee / part + half[j]
            if -x[j] / 2 > 2 * c and c <= 500:
                can.append((2 * c + x[j] / 2, j, part, c))
        for _, j, part, c in sorted(can):
            if len(held) < (places or len(J)):
                held[j] = dict(name=P.ALL[j], part=part, cost=c)
                gain[t] -= part * c
        for j, h in held.items():
            move = h["part"] * (T.premium[t + 1, j] - T.premium[t, j])
            gain[t], gross[t], out[t] = gain[t] + move, gross[t] + move, out[t] + h["part"]
        on[t] = True
    gain[z - 2] -= sum(h["part"] * h["cost"] for h in held.values())
    return dict(days=T.days[:z], gain=gain, gross=gross, out=out, on=on, trades=trades + list(held.values()))


def european(names, start: str, end: str, windows) -> str:
    b = europe(names, start, end, windows)
    return channels([b], len(b["trades"])) + f", {len({h['name'] for h in b['trades']})} companies" if b["trades"] else "no call"


def travel(G: np.ndarray, ok: np.ndarray, least: int = 700) -> np.ndarray:
    """Mean squared move of each line over K closes, over its own at 20."""
    rows = []
    for j in range(G.shape[1]):
        w = G[~np.isnan(G[:, j]) & ok, j]
        if len(w) >= least:
            q = np.array([np.mean((w[k:] - w[:-k]) ** 2) if len(w) > k + 200 else np.nan for k in K])
            rows.append(q / q[5])
    return np.array(rows)


def one_unit(T) -> np.ndarray:
    """The owner's gaps with their splits taken out."""
    G = T.V.copy()
    for j in range(G.shape[1]):
        at = np.where(~np.isnan(G[:, j]))[0]
        G[at, j] = np.concatenate([[0], np.cumsum(np.where(np.diff(T.seg[at, j]) != 0, 0, np.diff(G[at, j])))])
    return G


def fit(r: np.ndarray) -> tuple:
    """v(k) = P k + 2 X (1 - f^k) + 2 E, least squares on its logarithm: P stays for good (a day), X comes back with half-life ln 2 / -ln f, E is the noise of the quotes."""
    best = (np.inf,)
    for half in (3, 5, 8, 12, 20, 30, 45, 60, 90, 125, 180, 250, 350, 500):
        b = 2 * (1 - 0.5 ** (K / half))
        for p in np.concatenate([[0], np.geomspace(1e-5, 0.05, 60)]):
            for e in (0, .01, .02, .04, .06, .08, .1, .13, .16, .2, .25, .3):
                rest = r - p * K - 2 * e
                x = max((b * rest / r ** 2).sum() / (b * b / r ** 2).sum(), 1e-9)
                miss = ((np.log(p * K + x * b + 2 * e) - np.log(r)) ** 2).sum()
                if miss < best[0]:
                    best = (miss, p, x, half, e)
    return best[1:]


def wanders(Q: np.ndarray, seed: int | None = None) -> tuple:
    """What stays for good, as a share of the travel over 1,000 closes, and the memory with the least error, sqrt(3 (2 T X + E) / P)."""
    at = np.arange(len(Q)) if seed is None else np.random.default_rng(seed).integers(0, len(Q), len(Q))
    p, x, half, e = fit(np.nanmedian(Q[at], axis=0))
    return 1000 * p / (1000 * p + 2 * x * (1 - 0.5 ** (1000 / half)) + 2 * e), half, np.sqrt(3 * (2 * x / (1 - 0.5 ** (1 / half)) + e) / p) if p else np.inf


def by_size(q: np.ndarray, k: int) -> float:
    """Error of the net with k quarters in each piece."""
    return B.ratio(np.add.reduceat(q, np.arange(0, len(q), k)))["se"]


def one_world(seed: int) -> list[float]:
    q = B.quarters([B.play(R583.recalls(B.turned(B.HERE, np.random.default_rng(90_000 + seed), 0.0, False)), *R583.SEEN)])
    return [B.ratio(q)["mean"], *(by_size(q, k) for k in (1, 2, 4))]


def pieces(worlds: int = 150) -> None:
    print("5. ARE QUARTERS INDEPENDENT PIECES, when a place is held a year?")
    B.HERE = M = B.Market(B.rows(1994, LAST))
    for lab, X in (("all the past", R583.recalls(M)), ("R582's habit", M)):
        for span in ("1995-2002 and 2008-2019", "2013-2019"):
            q = B.quarters([B.play(X, *s) for s in SPANS[span]])
            e = q[:, 0] - B.ratio(q)["mean"] * q[:, 1]
            print(f"   {lab}, {span}: link of the residuals 1, 2, 3, 4 quarters apart {[round(float(np.corrcoef(e[:-k], e[k:])[0, 1]), 2) for k in (1, 2, 3, 4)]}; error with quarters {by_size(q, 1):.2f}, half-years {by_size(q, 2):.2f}, years {by_size(q, 4):.2f}")
    with ProcessPoolExecutor(3) as ex:
        w = np.array(list(ex.map(one_world, range(worlds), chunksize=5)))
    print(f"   {worlds} worlds where nothing comes back, all the past, 2013-2019: true spread of the net {w[:, 0].std(ddof=1):.2f}; error given with quarters, half-years, years: {', '.join(f'{x:.2f}' for x in np.sqrt((w[:, 1:] ** 2).mean(axis=0)))}")


def seen() -> None:
    print("Looked at on 2026-12-23 after R582's first look, on years already read. It decides nothing. Errors: quarters as pieces. Gains in bp of a whole place, above the most traded class.")
    B.HERE = M = B.Market(B.rows(1994, LAST))
    year = np.array([int(d[:4]) for d in M.days])
    lines = {"Brazil 1995-2019": year >= 1995, "Brazil 1995-2006": (year >= 1995) & (year <= 2006), "Brazil 2007-2019": year >= 2007}
    with ProcessPoolExecutor(3) as ex:
        got = {k: ex.submit(brazil, k) for k in reversed(MEMORY)}
        euro = {(lab, span[0][:4], k): ex.submit(european, names, *span, MEMORY[k]) for lab, names in (("56 pairs", P.ALL), ("25 ordinary pairs", P.PLAIN)) for span in (("2010-01-01", R.LEARN_END), P.READ) for k in MEMORY}
        Q, T = {k: travel(M.gap, ok) for k, ok in lines.items()}, P.Thin()
        again = {(k, s): ex.submit(wanders, Q[k], s) for k in lines for s in [None, *range(30)]}
        got, euro, again = ({k: v.result() for k, v in d.items()} for d in (got, euro, again))
    print("1. BRAZIL, R582's rule, by the number of closes its habit remembers")
    for lab in SPANS:
        print(f"   {lab}")
        for k in MEMORY:
            if lab in got[k]:
                print(f"      {k:20s} {got[k][lab]['line']}")
    print("2. BRAZIL, all the past less R582's habit, paired by quarter")
    for lab in SPANS:
        print(f"   {lab}: {B.say(R583.paired(got['all the past'][lab]['quarters'], got['R582: 125, 250, 500'][lab]['quarters']))}")
    b = got["all the past"]["1995-2002 and 2008-2019"]["b"]
    firm = collections.Counter()
    for q in (q for x in b for q in x["trades"]):
        firm[q["line"][0][:4]] += q["part"] * q["net"]
    print("   all the past, by year (gain, place-days):", B.by_year(b), f"| {len(firm)} companies, best", firm.most_common(1)[0][0], f"{firm.most_common(1)[0][1] / sum(firm.values()):.0%} of the sum")
    print("3. THE OWNER'S PAIRS, middle quotes and spreads of 2026-12-23, against the liquid class")
    for (lab, y, k), s in euro.items():
        print(f"   {lab}, from {y}, {k:20s} {s}")
    print("4. HOW FAR A GAP TRAVELS: mean squared move over k closes, middle line, over that of 20 closes (a price that wanders freely: k / 20)")
    for k in lines:
        share, half, best = again[k, None]
        rest = np.array([again[k, s] for s in range(30)])
        print(f"   {k}, {len(Q[k])} lines:", dict(zip(K.tolist(), np.nanmedian(Q[k], axis=0).round(2).tolist())))
        print(f"      fitted: {share:.0%} of the travel over 1,000 closes never comes back, half of the rest comes back in {half} closes; least error at {best:.0f} closes of memory; lines drawn again 30 times, 10% / 50% / 90%: "
              f"{' / '.join(f'{x:.0%}' for x in np.percentile(rest[:, 0], [10, 50, 90]))} and {' / '.join(f'{x:.0f}' for x in np.sort(rest[:, 2])[[3, 15, 26]])} closes")
    q = travel(one_unit(T), T.year >= "2010")
    print(f"   the owner's pairs 2010-2026, {len(q)} lines:", dict(zip(K.tolist(), np.nanmedian(q, axis=0).round(2).tolist())))


def lived(books: list[dict], k: int) -> str:
    """What the holder of k places of the same money lives, on top of the shares: a year is 252 days of trading."""
    q, g = B.ratio(B.quarters(books, places=k)), np.concatenate([b["gain"][b["on"]] for b in books]) / k
    way, year = np.cumsum(g), collections.defaultdict(float)
    for b in books:
        for t in np.where(b["on"])[0]:
            year[b["days"][t][:4]] += b["gain"][t] / k
    n, out = sum(len(b["trades"]) for b in books), sum(b["out"][b["on"]].sum() for b in books) / k / len(g)
    return (f"{B.say(q)} bp a day of trading = {q['mean'] * 2.52:+.1f}% a year (error {q['se'] * 2.52:.1f}) | {n / len(g) * 252:.1f} calls a year, out {out:.0%} | deepest fall {np.min(way - np.maximum.accumulate(way)) / 100:.0f}% | "
            f"worst year {min(year.values()) / 100:+.0f}%, best {max(year.values()) / 100:+.0f}%, {sum(v < 0 for v in year.values())} of {len(year)} below zero")


def shape(books: list[dict], k: int) -> str:
    """The yield line: days and months above zero, worst and best, skew, share of the gain made by the best month."""
    g, m = np.concatenate([b["gain"][b["on"]] for b in books]) / k, collections.defaultdict(float)
    for b in books:
        for t in np.where(b["on"])[0]:
            m[b["days"][t][:7]] += b["gain"][t] / k
    v, some = np.array(list(m.values())), g[g != 0]
    return (f"days above zero {np.mean(some > 0):.0%} of the {len(some) / len(g):.0%} with a move, months {np.mean(v > 0):.0%}; worst day {g.min():+.0f} bp, best {g.max():+.0f}, skew of days {np.mean((g - g.mean()) ** 3) / g.std() ** 3:+.1f}, of months "
            f"{np.mean((v - v.mean()) ** 3) / v.std() ** 3:+.1f}; worst month {v.min():+.0f} ({min(m, key=m.get)}), best {v.max():+.0f} ({max(m, key=m.get)}, {v.max() / v.sum():.0%} of the gain)")


SMALL = ((5, 50.0), (3, 30.0), (2, 20.0), (1, 10.0))                                               # 2,000 euros in k places, two orders of 1 euro a change
AFTER = {"1995-2002": (B.LAST_LOOK[0],), "2003-2007": B.LEARN, "2008-2012": SPANS["2008-2012"], "2013-2019": SPANS["2013-2019"], "2020-2026": R583.SPAN}


def slice_of(a: tuple) -> str:
    lab, lo, hi, side = a
    W = copy.copy(B.HERE)
    W.fit = W.fit & (B.HERE.rare >= lo) & (B.HERE.rare < hi) & ((W.side == side) if side else True)
    s = {n: [B.play(W, *q) for q in spans] for n, spans in (("all", B.LAST_LOOK), ("to 2019", B.FIRST_LOOK), ("2020-2026", R583.SPAN))}
    return f"   {lab:42s} " + " | ".join(f"{n} {mean(b)}, {sum(len(x['trades']) for x in b)} calls, sum {sum(x['gain'].sum() for x in b):+.0f}" for n, b in s.items())


def small(a: tuple) -> str:
    where, lab, spans, k, fee, sized = a
    b = [B.play(B.HERE, *q, places=k, sized=sized, fee=fee) if where == "Brazil" else europe(P.ALL, *q, (125, 250, 500), k, sized, fee) for q in spans]
    return f"   {where} {lab}, {k} place{'s' if k > 1 else ''} of {2000 // k} euros, {'the part 300 / swing' if sized else 'whole places':20s} {lived(b, k)}"


def after() -> None:
    """Looked at once the two reads were done: it decides nothing. Where the gain comes from, and what is left of it for 2,000 euros."""
    print("Looked at on 2026-12-23 after the last look of R582 and the read of R583. It decides nothing. bp of a whole place, above the most traded class; errors: quarters as pieces.")
    R582 = [r for r in B.rows(1994, 2026) if r["date"] <= R583.SPAN[0][1]]
    B.HERE = M = B.Market(R582)
    at, code = {d: i for i, d in enumerate(M.days)}, {c: k for k, c in enumerate(sorted({c for x in M.lines for c in x}))}
    val = np.zeros((len(M.days), len(code)))
    for r in R582:
        if r["code"] in code:
            val[at[r["date"]], code[r["code"]]] = float(r["value"])
    val = B.back(val) / B.BACKWARD
    M.rare = np.column_stack([np.where(M.side[:, j] > 0, val[:, code[a]], val[:, code[b]]) for j, (a, b) in enumerate(M.lines)])        # reais traded a day by the rare class
    never = R583.never(M)
    print("1. THE TWO HABITS BY PERIOD: R582's (125, 250, 500 closes), all the past, the second less the first")
    for lab, spans in AFTER.items():
        a, b = ([B.play(M, *q, dist=D) for q in spans] for D in (None, never))
        print(f"   {lab}: {mean(a)} | {mean(b)} | {B.say(R583.paired(R583.by_quarter(b), R583.by_quarter(a)))}")
    for lab, spans in (("2020-2026", R583.SPAN), ("all years read", B.LAST_LOOK)):
        books = [B.play(M, *q) for q in spans]
        firm, W = collections.Counter(), M
        for h in (h for b in books for h in b["trades"]):
            firm[h["line"][0][:4]] += h["part"] * h["net"]
        for k, _ in firm.most_common(5):
            W = B.without(W, k)
        leap = np.concatenate([b["leap"][b["on"]] for b in books])
        print(f"2. {lab}: {len(firm)} companies, the five best make {sum(v for _, v in firm.most_common(5)) / sum(firm.values()):.0%} of the sum, {', '.join(k for k, _ in firm.most_common(5))}; without them {mean([B.play(W, *q) for q in spans])}; "
              f"moves above {B.JUMP:.0f} bp in a day: {leap[leap > 0].sum():+.0f} on {np.sum(leap > 0)} days, {leap[leap < 0].sum():+.0f} on {np.sum(leap < 0)}; without them {mean(B.less(books, 'leap'))}")
    cuts = [("rare class trades 0.1 to 0.3 million reais", 1e5, 3e5, 0), ("0.3 to 1 million", 3e5, 1e6, 0), ("1 to 5 million", 1e6, 5e6, 0), ("above 5 million", 5e6, 1e15, 0), ("above 1 million, together", 1e6, 1e15, 0),
            ("the rare class is the one with votes", 0, 1e15, 1), ("the rare class is a preference share", 0, 1e15, -1)]
    todo = [("Brazil", lab, spans, k, fee, z) for lab, spans in (("1995-2026", B.LAST_LOOK), ("2020-2026", R583.SPAN)) for k, fee in SMALL for z in (True, False)]
    todo += [("56 pairs", lab, spans, k, fee, z) for lab, spans in (("2010-2026", (("2010-01-01", "2026-09-30"),)), ("2020-2026", (P.READ,))) for k, fee in SMALL for z in (True, False)]
    with ProcessPoolExecutor(3) as ex:
        a, b = ex.map(slice_of, cuts), ex.map(small, todo)
        print("3. BY WHAT THE RARE CLASS TRADES A DAY (mean of 125 days) AND BY SIDE, the rule alone on those lines", *a, sep="\n")
        print("4. THE SHAPE, Brazil, 5 places of 400 euros", *(f"   {lab}, {'parts' if z else 'whole places'}: {shape([B.play(M, *q, places=5, sized=z, fee=50.0) for q in spans], 5)}"
                                                                 for lab, spans in (("1995-2026", B.LAST_LOOK), ("2020-2026", R583.SPAN)) for z in (True, False)), sep="\n")
        print("5. 2,000 EUROS, on top of what the most traded shares do. The 56 pairs: middle quotes, spreads of 2026-12-23, years on which the line of 800 bp was found", *b, sep="\n")


def one_formula(a: tuple) -> str:
    """The memory the formula asks for on some years, beside what the two habits made on the same years."""
    lab, start, end = a
    if lab == "Brazil":
        G, years, books = B.HERE.gap, np.array([d[:4] for d in B.HERE.days]), [[B.play(X, start, end)] for X in (B.HERE, R583.recalls(B.HERE))]
    else:
        T = P.Thin()
        G, years, books = one_unit(T), T.year, [[europe(P.ALL, start, end, w)] for w in ((125, 250, 500), (10 ** 6,))]
    Q = travel(G, (years >= start[:4]) & (years <= end[:4]))
    again, (q, z) = np.sort([wanders(Q, s)[2] for s in range(12)]), (R583.by_quarter(b) for b in books)
    return (f"   {lab} {start[:4]}-{end[:4]}, {len(Q)} lines: least error at {wanders(Q)[2]:.0f} closes (lines drawn again 12 times, least / middle / most: {' / '.join(f'{x:.0f}' for x in again[[0, 6, 11]])}) | "
            f"habit of 125, 250, 500 closes {mean(books[0])}, all the past {mean(books[1])}, second less first {B.say(R583.paired(z, q))}")


def formula() -> None:
    print("Looked at on 2026-12-23 after the reads of R582 and R583. It decides nothing. DOES THE FORMULA SAY WHICH MEMORY EARNS MORE? Least-error memory sqrt(3 (2 T X + E) / P), beside the net of the two habits on the same years, bp a day of a whole place out")
    B.HERE = B.Market(r for r in B.rows(1994, 2026) if r["date"] <= R583.SPAN[0][1])
    spans = [("Brazil", *q) for q in (("1995-01-03", "2002-12-31"), ("2008-01-02", "2019-12-31"), *R583.SPAN)] + [("The owner's pairs", "2010-01-01", R.LEARN_END), ("The owner's pairs", *P.READ)]
    with ProcessPoolExecutor(3) as ex:
        print(*ex.map(one_formula, spans), sep="\n")

HOW = {"screen": "as frozen: the quotes of the close are read, then traded", "limit": "decided the evening before, worst price written on the order", "ceiling": "decided the evening before, nothing done above 500 bp of cost",
       "blind": "decided the evening before, traded at any price"}


def orders(M, start: str, end: str, how: str, dist=None, places: int | None = None, fee: float = B.FEE) -> dict:
    """R582's rule with four ways to pass the order. The distance is always the evening's before; what changes is when the cost is tested. "limit": the pair is bought no dearer, against the price
    of the evening before, than what lets half of the distance pay, and sold at 500 bp under that price at worst."""
    D, F, most = M.dist if dist is None else dist, B.filled(M.gap), places or len(M.lines)
    a, z = next(i for i, d in enumerate(M.days) if d >= start), sum(d <= end for d in M.days)
    quotes = lambda t, j, s, way, w: fee / w + (way[0] if s > 0 else way[1])[t, j]
    into, home, usually = (M.to_a, M.to_b), (M.to_b, M.to_a), (M.usual_b, M.usual_a)
    gain, gross, out, off, leap, held, trades = *(np.zeros(z) for _ in range(5)), {}, []
    for t in range(max(a, 1), z - 1):
        y = t - 1
        for j, h in list(held.items()):
            s = h["side"]
            c, was, since = quotes(t, j, s, home, h["part"]), quotes(y, j, s, home, h["part"]), s * (F[t, j] - F[y, j])
            h["quiet"] = 0 if not np.isnan(c) else h["quiet"] + 1
            gone = h["quiet"] > 60
            good = c <= {"screen": B.FAR, "limit": B.FAR + since, "ceiling": B.FAR if was <= B.FAR else -1, "blind": np.inf if was <= B.FAR else -1}[how]
            if gone or (s * D[y, j] >= 0 and good):
                c = B.FAR if gone else c
                gain[t - 1] -= h["part"] * c
                trades.append({**h, "line": M.lines[j], "to": M.days[t], "net": h["gross"] - h["paid"] - c, "end": "no quotes" if gone else "back"})
                del held[j]
        can = []
        for j in np.where(M.fit[y] & (M.side[y] * D[y] <= -B.ENTER))[0]:
            s, w = int(M.side[y, j]), min(1.0, B.CALM / max(M.swing[y, j], 1.0))
            x, c, was, u = s * D[y, j], quotes(t, j, s, into, w), quotes(y, j, s, into, w), quotes(t, j, s, usually, w)
            pays, dearer = min(B.FAR, -x / 2 - u), s * (F[t, j] - F[y, j])
            good = c < {"screen": pays, "limit": pays - dearer, "ceiling": B.FAR if was < pays else -1, "blind": np.inf if was < pays else -1}[how]
            if j not in held and good:
                can.append((c + u + x / 2, j, c, s, w, x))
        for _, j, c, s, w, x in sorted(can):
            if len(held) < most and M.firm[j] not in {M.firm[k] for k in held}:
                held[j] = dict(side=s, since=M.days[t], at=float(x), part=w, gross=0.0, paid=c, quiet=0)
                gain[t] -= w * c
        for j, h in held.items():
            g = h["side"] * (F[t + 1, j] - F[t, j])
            h["gross"] += g
            gain[t], gross[t], out[t] = gain[t] + h["part"] * g, gross[t] + h["part"] * g, out[t] + h["part"]
            off[t] += h["part"] * g if M.right[t + 1, j] else 0.0
            leap[t] += h["part"] * g if abs(g) > B.JUMP else 0.0
    for j, h in held.items():
        c = float(np.nan_to_num(quotes(z - 1, j, h["side"], usually, h["part"]), nan=B.FAR))
        gain[z - 2] -= h["part"] * c
        trades.append({**h, "line": M.lines[j], "to": M.days[z - 1], "net": h["gross"] - h["paid"] - c, "end": "still held"})
    on = np.zeros(z, bool)
    on[max(a, 1):z - 1] = True
    return dict(days=M.days[:z], gain=gain, gross=gross, out=out, off=off, leap=leap, on=on, trades=trades)


def one_way(a: tuple) -> str:
    how, lab, spans, mark, never = a
    M, dist = B.HERE, R583.never(B.HERE) if never else None
    b, five = ([orders(M, *q, how, dist, *k) for q in spans] for k in ((None,), (5, 50.0)))
    if how == "screen":                                                                                  # the control: the frozen function gives the same books, call by call
        for x, y in zip(b, (B.play(M, *q, dist=dist) for q in spans)):
            assert len(x["trades"]) == len(y["trades"]) and np.allclose(x["gain"], y["gain"]) and np.allclose(x["out"], y["out"]), "the control differs from the frozen rule"
    w, every, plain = B.verdict(b, mark)
    n = sum(len(x["trades"]) for x in b)
    return (f"   {lab}, {how:7s} {B.say(every)}, without right days {B.say(plain)} -> {w} | without moves above 1500 bp {mean(B.less(b, 'leap'))} | before costs {mean(b, 'gross')} | {n} calls, "
            f"mean cost of a call {(sum(x['gross'].sum() for x in b) - sum(x['gain'].sum() for x in b)) / n:.0f} bp of a place | 5 places of 400 euros {mean(five, places=5)}")


def one_memory(name: str) -> str:
    M = B.HERE
    D = B.kept(np.column_stack([B.distance(M.gap[:, j], windows=MEMORY[name]) for j in range(M.gap.shape[1])]))
    b = [B.play(M, *q, dist=D) for q in R583.SPAN]
    return f"   {name:20s} {channels(b, sum(len(x['trades']) for x in b))}"


def fills() -> None:
    """Asked by the two readers of the results (2026-12-23), after every read: it decides nothing. Does the word survive another way to pass the order?"""
    print("Looked at on 2026-12-23 after the reads, asked by the two people who checked them. It decides nothing. bp a day of a whole place out, above the most traded class; errors: quarters as pieces.")
    source = [r for r in B.rows(1994, 2026) if r["date"] <= R583.SPAN[0][1]]
    B.HERE = M = B.Market(source)
    todo = [(h, lab, spans, mark, never) for lab, spans, mark, never in (("all years read", B.LAST_LOOK, B.MARKS[1], False), ("first look", B.FIRST_LOOK, B.MARKS[0], False), ("2020-2026", R583.SPAN, R583.MARK, False),
                                                                        ("2020-2026, never forgets", R583.SPAN, R583.MARK, True)) for h in HOW]
    with ProcessPoolExecutor(3) as ex:
        ways, single = ex.map(one_way, todo), ex.map(one_memory, MEMORY)
        print("1. FOUR WAYS TO PASS THE ORDER", *(f"   {k}: {v}" for k, v in HOW.items()), *ways, sep="\n")
        print("2. ONE WINDOW AT A TIME, Brazil 2020-2026", *single, sep="\n")
    b = [B.play(M, *q) for q in R583.SPAN]
    rare = B.average(M)
    print("3. R582's habit, 2020-2026, less the average rare class on the same days, before costs:", B.say(R583.paired(R583.by_quarter([dict(x, gain=x["gross"]) for x in b]), R583.by_quarter([dict(x, gain=rare[:len(x["out"])] * x["out"]) for x in b]))))
    every = [B.play(M, *q) for q in B.LAST_LOOK]
    print("4. WITHOUT TELEBRAS, whose break-up of 1998 the file does not follow:", mean([B.play(B.without(M, "TELB"), *q) for q in B.LAST_LOOK]))
    day = {(r["date"], r["code"]): float(r["value"]) for r in source}
    calls = [h for x in every for h in x["trades"]]
    rare_of = lambda h: h["line"][0 if h["side"] > 0 else 1]
    v = np.array([(day.get((h["since"], rare_of(h)), 0.0), day.get((h["to"], rare_of(h)), 0.0), h["part"]) for h in calls])
    print("5. REAIS TRADED BY THE RARE CLASS on the day of the way in and of the way out, 10% / 50% / 90% of the calls:", *(" / ".join(f"{q:,.0f}" for q in np.percentile(v[:, k], [10, 50, 90])) for k in (0, 1)),
          *(f"| calls whose part of a place of {place:,} reais ({euros} euros) is more than a tenth of that day's trade: " + " ".join(f"{np.mean(v[:, 2] * place > v[:, k] / 10):.0%}" for k in (0, 1)) for place, euros in ((12_000, "2,000"), (2_400, 400))))
    net = np.array([h["net"] for h in calls])
    print(f"6. THE CALLS, all years read: mean {net.mean():+.0f}, middle {np.median(net):+.0f}, best {net.max():+.0f}, worst {net.min():+.0f}; {np.mean(net > 0):.0%} above zero; {len(calls) / sum(x['on'].sum() for x in every) * 252:.1f} a year, "
          f"{sum(len(x['trades']) for x in b) / sum(x['on'].sum() for x in b) * 252:.1f} since 2020")
    at = {d: i for i, d in enumerate(M.days)}
    print("7. THE THREE MOVES NEAR A TRIPLING, which the protocol prints apart, and what the rule made of them")
    for c, d in (("ARCZ3", "2009-11-17"), ("CTAX3", "2010-06-24"), ("CTAX3", "2010-06-25")):
        for j in (j for j, x in enumerate(M.lines) if c in x and not np.isnan(M.gap[at[d], j])):
            was = max(i for i in range(at[d]) if not np.isnan(M.gap[i, j]))
            in_hand = [h for h in calls if h["line"] == M.lines[j] and at[h["since"]] <= was and at[h["to"]] >= at[d]]
            print(f"   {'/'.join(M.lines[j])}, {M.days[was]} to {d}: the gap moved by {M.gap[at[d], j] - M.gap[was, j]:+.0f} bp;",
                  "; ".join(f"held since {h['since']}, part {h['part']:.2f}, {h['part'] * h['side'] * (M.gap[at[d], j] - M.gap[was, j]):+.0f} bp of a place" for h in in_hand) or "not held")
    print("8. WHAT A HOLDER LIVES, Brazil 2020-2026, five places of 400 euros, orders at 1 euro, on top of the shares")
    for lab, D in (("R582's habit", None), ("never forgets", R583.never(M))):
        five = [B.play(M, *q, places=5, fee=50.0, dist=D) for q in R583.SPAN]
        print(f"   {lab}: {lived(five, 5)} | {shape(five, 5)}")


REAIS = {2005: 3.04, 2008: 2.67, 2010: 2.33, 2012: 2.51, 2014: 3.12, 2016: 3.86, 2018: 4.31, 2020: 5.89, 2021: 6.38, 2022: 5.44, 2023: 5.40, 2024: 5.83, 2025: 6.30}      # for a euro, a year's average, from memory: 10% of error moves K by 3%


def quoted(y: int) -> np.ndarray:
    """By share and piece of 63 days it traded: mean closing spread (at most 50%), volatility, euros a day, and the share of days of the market without a move of its price."""
    by = collections.defaultdict(dict)
    for r in B.rows(y, y):
        by[r["code"]][r["date"]] = [float(r[k]) for k in ("last", "bid", "ask", "value")]
    days, out = sorted({d for q in by.values() for d in q}), []
    for q in by.values():
        at = sorted(q)
        for s in range(0, len(at) - 40, 63):
            w = np.array([q[d] for d in at[s:s + 63]])
            ok = (w[:, 1] > 0) & (w[:, 2] >= w[:, 1])
            if ok.sum() < 30 or w[:, 0].min() <= 0:
                continue
            move = np.clip(np.diff(np.log(w[:, 0])), -0.3, 0.3)
            long = days.index(at[min(s + 62, len(at) - 1)]) - days.index(at[s])                      # days of the market between the first and the last
            out.append((np.minimum(np.log(w[ok, 2] / w[ok, 1]), 0.5).mean(), np.sqrt((move ** 2).mean()), w[:, 3].sum() / len(w) / REAIS[y], 1 - np.count_nonzero(move) / long))
    a = np.array(out)
    return a[(a[:, 0] > 0) & (a[:, 1] > 0) & (a[:, 2] > 3000)]


def spread() -> None:
    """Kyle and Obizhaeva: spread = K x volatility x (volatility x euros a day)^(-1/3)? And Fong, Holden and Trzcinka: 2 x volatility x N^-1((1 + share of days without a move) / 2)?"""
    from statistics import NormalDist
    print("year | shares and pieces of 63 days | exponent fitted, usual error in logs, share explained | K when the exponent is 1/3 | the other formula ÷ the real spread, by mean: under 100,000 euros a day, above")
    every = []
    for y in REAIS:
        s, vol, v, still = quoted(y).T
        X = np.column_stack([np.ones(len(s)), np.log(vol * v)])
        b, *_ = np.linalg.lstsq(X, np.log(s / vol), rcond=None)
        e = np.log(s / vol) - X @ b
        fht = 2 * vol * np.array([NormalDist().inv_cdf(min((1 + z) / 2, 0.9999)) for z in np.maximum(still, 0)])
        every.append(len(s))
        print(f"{y} | {len(s)} | {-b[1]:.2f}, {e.std():.2f}, {1 - e.var() / np.log(s / vol).var():.0%} | {np.exp(np.mean(np.log(s / vol) + np.log(vol * v) / 3)):.1f} | "
              + ", ".join(f"{fht[m].mean() / s[m].mean():.2f}" for m in (v < 1e5, v >= 1e5)), flush=True)
    print(sum(every), "shares and pieces in all")


def shared(books: list[dict], F: np.ndarray) -> list[dict]:
    """The same books, whose gain is what the average rare share did while they were out."""
    return [dict(b, gain=b["out"] * F[:len(b["out"])]) for b in books]


def noise(lab: str, M, books: list[dict]) -> None:
    """Net, what the average rare share explains of it, and the net without it: b least squares on the quarters' sums, for each quarter from the others."""
    n, c = B.quarters(books), B.quarters(shared(books, B.average(M)))
    e, h = n[:, 0] - B.ratio(n)["mean"] * n[:, 1], c[:, 0] - B.ratio(c)["mean"] * c[:, 1]
    b = ((e * h).sum() - e * h) / ((h * h).sum() - h * h)
    less = lambda k: B.say(B.ratio(np.column_stack([n[:, 0] - k * c[:, 0], n[:, 1]])))
    print(f"   {lab:22s} net {B.say(B.ratio(n))} | the average rare share, same days {B.say(B.ratio(c))} | net less it {less(1.0)} | less {b.mean():.2f} of it {less(b)} | it explains {1 - ((e - (e * h).sum() / (h * h).sum() * h) ** 2).sum() / (e * e).sum():.0%}")


def returns(M, spans, cut: float = 2000, h: int = 20) -> str:
    """Share of its distance from the habit that a rare share gives back a day over the next h days, one day skipped: as it is, and less the average rare share of the day. Error by quarters."""
    F, T = B.filled(M.gap), len(M.days)
    y = np.full(F.shape, np.nan)
    y[:T - h - 1] = M.side[:T - h - 1] * (F[1 + h:] - F[1:T - h]) / h
    x = np.clip(M.side * M.dist, -cut, cut)
    ok = np.array([any(a <= d <= z for a, z in spans) for d in M.days])[:, None] & M.fit & ~np.isnan(M.gap) & ~np.isnan(x) & ~np.isnan(y)
    x, y = np.where(ok, x, np.nan), np.where(ok, y, np.nan)
    q, out = np.array([d[:4] + str((int(d[5:7]) - 1) // 3) for d in M.days]), []
    for own in (False, True):
        u, v = (z - np.nanmean(z, axis=1, keepdims=True) if own else z for z in (x, y))
        s = B.ratio(np.array([(np.nansum((u * v)[q == k]), np.nansum((u * u)[q == k])) for k in sorted(set(q[ok.any(axis=1)]))]))
        out.append(f"{-100 * s['mean']:.2f}% (error {100 * s['se']:.2f})")
    return " | less the average rare share of the day ".join(out)


def biggest(books: list[dict]) -> str:
    T, D = [t for b in books for t in b["trades"]], sum(b["out"].sum() for b in books)
    w, firm = np.array([t["net"] * t["part"] for t in T]), collections.Counter()
    for t, x in zip(T, w):
        firm[t["line"][0][:4]] += x
    v, s, tot = np.sort(list(firm.values()))[::-1], np.sort(w)[::-1], w.sum()
    return f"{len(v)} companies, {np.mean(v > 0):.0%} above zero; without the best five of them {(tot - v[:5].sum()) / D:+.2f} a day; {len(s)} calls, without the best five {(tot - s[:5].sum()) / D:+.2f}, without the best and the worst five {(tot - s[:5].sum() - s[-5:].sum()) / D:+.2f}"


def jumps(Q, M, b: dict) -> None:
    """Moves of a gap above JUMP from a day to the next, and the others: the rule and the average rare share, before costs. Then what Korea's upper limit (30% a day) did to the calls."""
    step = np.nan_to_num(np.vstack([np.diff(B.filled(M.gap), axis=0), np.zeros((1, M.gap.shape[1]))]))
    n, z, big = np.maximum(M.fit.sum(axis=1), 1), len(b["out"]), np.abs(step) > B.JUMP
    line = lambda g: B.say(B.ratio(B.quarters([dict(b, gain=g)])))
    for lab, some, mine in (("moves above 1,500 bp", big, b["leap"]), ("all the others", ~big, b["gross"] - b["leap"])):
        f = b["out"] * (np.where(M.fit & some, M.side * step, 0.0).sum(axis=1) / n)[:z]
        print(f"   {lab:21s} the rule {line(mine)} | the average rare share, same days {line(f)} | the rule less it {line(mine - f)}")
    codes = {Q.root(c) + c[5]: c for c in json.loads((Q.DATA / "meta.json").read_text())}
    at, up = {d: i for i, d in enumerate(M.days)}, {}
    for t in b["trades"]:
        rare = t["line"][0 if t["side"] > 0 else 1]
        if rare not in up:
            r = Q.read(Q.DATA, codes[rare])
            up[rare] = {f"{d[:4]}-{d[4:6]}-{d[6:]}" for (_, p, _), (d, q, v) in zip(r, r[1:]) if v > 0 and q / p - 1 >= Q.LIMIT}
    held = [(t["net"] * t["part"], at[t["to"]], [i for i in range(at[t["since"]] + 1, at[t["to"]] + 1) if M.days[i] in up[t["line"][0 if t["side"] > 0 else 1]]]) for t in b["trades"]]
    total, days = sum(w for w, _, _ in held), b["out"].sum()
    for k in (1, 5):
        near = [w for w, e, i in held if i and e - i[-1] <= k]
        print(f"   closed {k} day{'s' * (k > 1)} at most after a close of the rare share at its upper limit: {len(near)} calls of {len(held)}, {sum(near):+.0f} bp of a place = {sum(near) / total:.0%} of the net; the others {(total - sum(near)) / days:+.2f} a day of all the days out")
    print(f"   {sum(bool(i) for *_, i in held)} calls lived such a close, {sum(len(i) for *_, i in held)} times in all")


def markets() -> None:
    import warnings
    import run_twin_korea as Q
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    print("After R585's read, on years read once each. It decides nothing. bp a day of a whole place out unless said; errors by quarters.\n1. THE MOVE THAT ALL RARE SHARES SHARE")
    rows = list(Q.shares())
    with Q.korean():
        K = B.Market(rows)
        kb = [B.play(K, *q) for q in Q.SPAN]                                                     # at Korea's fee
    M = B.Market(r for r in B.rows(1994, 2026) if r["date"] <= Q.SPAN[0][1])
    late = R583.SPAN
    bb, ba = ([B.play(M, *q) for q in s] for s in (late, B.LAST_LOOK))
    for lab, X, b in (("Korea 2020-2026", K, kb), ("Brazil 2020-2026", M, bb), ("Brazil to 2019", M, [B.play(M, *q) for q in B.FIRST_LOOK]), ("Brazil, all years read", M, ba)):
        noise(lab, X, b)
    F, y = B.average(K), collections.OrderedDict()
    for b in kb:
        for i in np.where(b["on"])[0]:
            y.setdefault(b["days"][i][:4], []).append((b["gain"][i], b["gross"][i], b["out"][i] * F[i], b["out"][i]))
    print("   Korea by year, net / before costs / the average rare share / before costs less it:", {k: [round(float(x), 1) for x in (s[0] / s[3], s[1] / s[3], s[2] / s[3], (s[1] - s[2]) / s[3])] for k, v in y.items() for s in [np.sum(v, axis=0)]})
    G, a, z = B.filled(K.gap), np.searchsorted(K.days, "2025-12-31") - 1, len(K.days) - 1
    d = ((G[z] - G[a]) * K.side[z])[K.fit[a] & K.fit[z]]
    d = d[~np.isnan(d)]
    print(f"   Korea, {K.days[a]} to {K.days[z]}, {len(d)} pairs, rare share over the common one: mean {d.mean():+.0f} bp, tenth / middle / ninth tenth {np.percentile(d, 10):+.0f} / {np.median(d):+.0f} / {np.percentile(d, 90):+.0f}, above zero {np.mean(d > 0):.0%}; the average by month", {str(m): round(float(F[[x[:7] == m for x in K.days]].sum())) for m in sorted({x[:7] for x in K.days if x >= "2026"})})
    print("2. SPEED: share of its distance (cut at 2,000 bp) that the rare share gives back a day, over the next 20 days")
    T = P.Thin()
    E = types.SimpleNamespace(days=T.days, gap=one_unit(T), side=np.tile(np.where(R.spreads(P.ALL)[:, 0] >= R.spreads(P.ALL)[:, 1], 1, -1), (len(T.days), 1)),
                              dist=np.column_stack([R.distance(T.V[:, j], windows=(125, 250, 500)) for j in range(T.V.shape[1])]), fit=np.ones(T.V.shape, bool))
    for lab, X, s in (("Korea 2020-2026", K, Q.SPAN), ("Brazil 2020-2026", M, late), ("Brazil 1995-2002, 2008-2019", M, B.FIRST_LOOK), ("Brazil 2003-2007", M, B.LEARN),
                      ("Owner's pairs 2020-2026", E, late), ("Owner's pairs 2010-2019", E, (("2010-01-01", "2019-12-31"),))):
        print(f"   {lab:28s} {returns(X, s)}")
    print("3. THE LARGEST UNITS")
    for lab, b in (("Korea 2020-2026", kb), ("Brazil 2020-2026", bb), ("Brazil, all years read", ba)):
        print(f"   {lab}: {biggest(b)}")
    print("4. ONE BOOK OVER THREE MARKETS, 2020 to September 2026")
    of = lambda books: {(b["days"][i][:4], (int(b["days"][i][5:7]) - 1) // 3): None for b in books for i in np.where(b["on"])[0]}
    e = europe(P.ALL, *late[0], (125, 250, 500))
    T = [dict(zip(of(b), B.quarters(b))) for b in (kb, bb, [e])]
    keys = sorted(set(T[0]) & set(T[1]) & set(T[2]))
    r = np.array([[t[k][0] / t[k][1] if t[k][1] else np.nan for t in T] for k in keys])
    ok = ~np.isnan(r).any(axis=1)
    print(f"   {len(keys)} quarters; links Korea-Brazil, Korea-owner's pairs, Brazil-owner's pairs {[round(float(np.corrcoef(r[ok].T)[i]), 2) for i in ((0, 1), (0, 2), (1, 2))]}")
    print(f"   Korea {B.say(B.ratio(B.quarters(kb)))} | Brazil {B.say(B.ratio(B.quarters(bb)))} | owner's pairs, seen before the rule was made {B.say(B.ratio(B.quarters([e])))}")
    print(f"   a third of the money in each: {B.say(B.ratio(np.column_stack([np.nanmean(r, axis=1), np.ones(len(r))])))} | every place alike: {B.say(B.ratio(np.array([[sum(t[k][0] for t in T), sum(t[k][1] for t in T)] for k in keys])))}")
    print("5. 2,000 EUROS IN KOREA, all the money counted every day, orders at 2.60 euros (4,000 won), four a call")
    for k in (5, 2, 1):
        for sized in (True, False):
            b = B.play(K, *Q.SPAN[0], places=k, sized=sized, fee=2 * 2.60 * k / 2000 * 1e4)
            print(f"   {k} place{'s' * (k > 1)}, {'cut by the swing' if sized else 'whole':16s} {B.say(B.ratio(B.quarters([b], places=k)))} | out {b['out'][b['on']].mean() / k:.0%} | {len(b['trades']) / 6.25:.1f} calls a year | {shape([b], k)}")
    print("6. JUMPS, Korea, before costs unless said")
    jumps(Q, K, kb[0])


if __name__ == "__main__":
    {"seen": seen, "pieces": pieces, "after": after, "formula": formula, "fills": fills, "spread": spread, "markets": markets}[sys.argv[1]]()
