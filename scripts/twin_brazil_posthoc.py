"""How long should a habit remember? Looked at after the first look of R582, on years already read only (Brazil 1994-2019, the owner's pairs as R581 read them). It decides nothing.

    python scripts/twin_brazil_posthoc.py seen > experiments/twin_memory_v1/results/seen.txt         # a minute and a half; needs data/b3_twins/ and data/twin_shares/ (private quotes)
    python scripts/twin_brazil_posthoc.py pieces >> experiments/twin_memory_v1/results/seen.txt      # a minute and a half

Net gain of a day out = what the gap gives back in a day, less the cost of a call spread over the days it lasts: net(N) = g(N) - C / H(N), N closes of memory. A habit that forgets
walks towards the price and closes the call without a gain, so H grows with N; a habit that never forgets waits for a level that may be gone, so g can fall with N.
"""
from __future__ import annotations

import collections
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                     # noqa: E402
import run_twin_memory as R583                                  # noqa: E402
import run_twin_shares as R                                     # noqa: E402
import twin_shares_posthoc as P                                 # noqa: E402

LAST = 2019                                                      # nothing later is opened here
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


def european(names, start: str, end: str, windows) -> str:
    """R582's rule on R581's pairs, against the liquid class: middle quotes, spreads of 2026-12-23."""
    half, T = R.spreads(P.ALL).sum(axis=1), P.Thin()
    T.x = np.column_stack([R.distance(T.V[:, j], windows=windows) for j in range(T.V.shape[1])]) * np.where(R.spreads(P.ALL)[:, 0] >= R.spreads(P.ALL)[:, 1], 1, -1)
    for t in range(1, len(T.x)):                                                                 # the last distance known, one day old at most here
        gone = np.isnan(T.x[t]) & (T.seg[t] == T.seg[t - 1])
        T.x[t] = np.where(gone, T.x[t - 1], T.x[t])
    S = B.kept(np.column_stack([B.swing(T.V[:, j]) for j in range(T.V.shape[1])]))
    a, z = next(i for i, t in enumerate(T.days) if t >= start), sum(t <= end for t in T.days)
    gain, gross, out, on, held, calls = np.zeros(z), np.zeros(z), np.zeros(z), np.zeros(z, bool), {}, set()
    n, J = 0, [P.ALL.index(q) for q in names]
    for t in range(max(a, 1), z - 1):
        x, quoted, same = T.x[t - 1], ~np.isnan(T.V[t]), T.seg[t] == T.seg[t - 1]
        for j in [j for j in held if quoted[j] and not (same[j] and x[j] < 0)]:
            part, c = held.pop(j)
            gain[t - 1] -= part * c
        for j in J:
            if j in held or not quoted[j] or not same[j] or not x[j] <= -B.ENTER or np.isnan(S[t - 1, j]):
                continue
            part = min(1.0, B.CALM / max(S[t - 1, j], 1))
            c = B.FEE / part + half[j]
            if -x[j] / 2 > 2 * c and c <= 500:
                held[j], n = (part, c), n + 1
                calls.add(j)
                gain[t] -= part * c
        for j, (part, _) in held.items():
            move = part * (T.premium[t + 1, j] - T.premium[t, j])
            gain[t], gross[t], out[t] = gain[t] + move, gross[t] + move, out[t] + part
        on[t] = True
    gain[z - 2] -= sum(part * c for part, c in held.values())
    return channels([dict(days=T.days[:z], gain=gain, gross=gross, out=out, on=on)], n) + f", {len(calls)} companies" if n else "no call"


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


if __name__ == "__main__":
    {"seen": seen, "pieces": pieces}[sys.argv[1]]()
