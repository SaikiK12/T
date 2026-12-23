"""How long should a habit remember, and what is left of the gain for 2,000 euros? Looked at after the reads of R582 and R583, on years already read. It decides nothing.

    python scripts/twin_brazil_posthoc.py seen > experiments/twin_memory_v1/results/seen.txt         # a minute and a half; needs data/b3_twins/ and data/twin_shares/ (private quotes)
    python scripts/twin_brazil_posthoc.py pieces >> experiments/twin_memory_v1/results/seen.txt      # a minute and a half
    python scripts/twin_brazil_posthoc.py after > experiments/twin_brazil_v1/results/after.txt       # a minute and a half; written after the last look, opens 2020 to 2026

Net gain of a day out = what the gap gives back in a day, less the cost of a call spread over the days it lasts: net(N) = g(N) - C / H(N), N closes of memory. A habit that forgets
walks towards the price and closes the call without a gain, so H grows with N; a habit that never forgets waits for a level that may be gone, so g can fall with N.
"""
from __future__ import annotations

import collections
import copy
import sys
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


if __name__ == "__main__":
    {"seen": seen, "pieces": pieces, "after": after}[sys.argv[1]]()
