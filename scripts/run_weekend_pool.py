"""R1411 (M636), `experiments/weekend_pool_v1/PREREG.md`: three week-end books held together in equal amounts (shares against their median, R530; near-twins, R1404; funds against their share, R1408).
Nothing new is traded or chosen: each book is computed by its own frozen program, and only after that program has read by itself.

usage: python scripts/run_weekend_pool.py power | look 1|2"""
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
LANE, STOCK, TWIN, FUND = (ROOT / "experiments" / n for n in ("weekend_pool_v1", "xyzbal_fwd", "twin_weekend_fwd2", "fund_weekend_fwd"))
BOOKS, FIRST, TIMES, CASH = ["shares", "twins", "funds"], "2026-12-04", 5, 1.21   # TIMES: all legs of the three books, in times the capital
LOOKS = {1: ("2027-05-07", "2027-06-01", .015), 2: ("2027-08-06", "2027-08-31", .035)}   # last Friday, day from which it may be read, one-sided level
DUE = {1: 18, 2: 28}                                                          # week-ends R530 must have scored by then (its holidays left out)


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if x.std(ddof=1) > 0 else 0.


def together(w):
    """A week-end's number: a third of each book, zero for a book that did not trade."""
    return w[BOOKS].fillna(0.).mean(axis=1)


def word(w, look):
    x = together(w)
    if tstat(x) >= student.ppf(1 - LOOKS[look][2], len(x) - 1) and w[["twins", "funds"]].fillna(0.).to_numpy().mean() > 0:
        return "PAYS"
    if x.mean() <= 0:
        return "FADED"
    return "CONTINUE" if look == 1 else "UNDECIDED"


def friday(day):
    """The Friday before a reopening."""
    return day - pd.Timedelta(days=(day.dayofweek - 4) % 7)


def waiting(look, stock=STOCK, twin=TWIN, fund=FUND):
    """The books that have not read by themselves as far as this look goes."""
    s, late = json.loads((stock / "journal/status.json").read_text()), []
    if s["state"] not in ("PASS", "NULL") and f"look_{(20, 30)[look - 1]}" not in s:
        late.append("R530")
    for name, lane, last in (("R1404", twin, ("PAYS", "FADED", "UNDECIDED")), ("R1408", fund, ("FADED", "UNDECIDED"))):   # R1408 reads on after a PAYS
        first = [p.read_text().splitlines()[0] for k in range(1, look + 2) if (p := lane / f"results/look{k}.txt").exists()]
        if len(first) < look + 1 and not any(f.endswith(last) for f in first):
            late.append(name)
    return late


def books(look):
    """Each book's gain a Friday, bp of its own legs, after fees, books and payments."""
    import run_fund_weekend_fwd as F
    import run_twin_fwd as W
    fridays = pd.date_range(FIRST, LOOKS[look][0], freq="W-FRI")
    monday = f"{fridays[-1] + pd.Timedelta(days=3):%Y-%m-%d}"
    if W.day("books", monday) is None or F.lighter(monday) is None:
        sys.exit("the last week-end is not here: git fetch origin claude/xyz-books-data")
    j = pd.read_csv(STOCK / "journal/weekends.csv", parse_dates=["friday"])
    if (n := int((j.friday <= fridays[-1]).sum())) != DUE[look]:
        sys.exit(f"R530 has scored {n} week-ends of {DUE[look]}")
    j = j[j.status == "ok"].set_index("friday").net_1x.astype(float)
    f = F.nights(F.table(monday))
    f.index = [friday(d) for d in f.index]
    return pd.DataFrame({"shares": j, "twins": W.weeks(W.rows(fridays)), "funds": f}).reindex(fridays)


def line(name, x):
    return (f"{name:42s} {x.mean():+6.1f} bp a week-end (t {tstat(x):+.2f}), above zero {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, skew {x.skew():+.1f}, without the best {x.drop(x.idxmax()).mean():+.1f}")


def report(w, look):
    x = together(w)
    day = TIMES * x.mean() / 7
    out = [f"look {look}, {len(w)} Fridays to {w.index[-1]:%Y-%m-%d}: {word(w, look)}", line("a third of each (decides)", x),
           f"all legs {TIMES} times the capital: {day:+.2f} bp of the capital a day, {day * .2:+.2f} euros on 2,000 (cash {CASH}, 0.24)"]
    out += [line(f"  {b}, {int(w[b].notna().sum())} week-ends traded", w[b].fillna(0.)) for b in BOOKS]
    out += [line(f"  without {b}", w[[c for c in BOOKS if c != b]].fillna(0.).mean(axis=1)) for b in BOOKS]
    out.append("  links between the books: " + ", ".join(f"{a} and {b} {w[a].corr(w[b]):+.2f}" for a, b in (("shares", "twins"), ("shares", "funds"), ("twins", "funds"))))
    out += [f"  {d:%Y-%m-%d} " + " ".join(f"{b} {v:+7.1f}" for b, v in r.items()) for d, r in w.iterrows()]
    return "\n".join(out)


def look(n):
    since = LOOKS[n][1]
    if f"{datetime.now(UTC):%Y-%m-%d}" < since:
        sys.exit(f"look {n} opens on {since}")
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")
    path, before = LANE / f"results/look{n}.txt", LANE / "results/look1.txt"
    if path.exists():
        sys.exit("already read")
    if n == 2 and (not before.exists() or "CONTINUE" not in before.read_text().splitlines()[0]):
        sys.exit("look 1 did not say CONTINUE")
    if late := waiting(n):
        sys.exit(f"these books read first, by their own programs: {late}")
    path.write_text(report(books(n), n) + "\n")
    print(path.read_text())


def seen():
    """The same three books on weeks already read, before costs: shares R462 (May to November 2026), twins R1402, funds R1407 on MEXC. bp of legs, a Friday; empty when nothing traded."""
    import run_fund_weekend as f
    import run_twin_weekend as w
    from run_twin_fwd import PAIRS
    e, s = pd.read_csv(ROOT / "experiments/xyzwknd_v1/results/events.csv", parse_dates=["F"]), {}
    for d, x in e[e.etf == 0].groupby("F"):
        rel, move = x.W - x.W.median(), x.s * x.g_x1
        if len(x) >= 5 and (rel <= -50).any() and (rel >= 50).any():
            s[d] = (move[rel <= -50].mean() - move[rel >= 50].mean()) / 2
    k = w.trades(pd.concat([w.pair_rows(n, w.PAIRS[n], pd.date_range("2025-10-31", "2026-11-06", freq="W-FRI")) for n in PAIRS]))
    a, _ = f.load()
    b = f.weekends(f.table(a, {q: pd.Series({u: float(m)}) for q, (u, m) in f.EXACT.items()}, f.FRIDAYS_A, f.SIDE_A, None, True), "gross")
    b.index = [friday(d) for d in b.index]
    out = {"shares": pd.Series(s), "twins": w.weeks(k, "gross"), "funds": b}
    return {q: x.reindex(pd.date_range(x.index[0], x.index[-1], freq="W-FRI")) for q, x in out.items()}


COST, SHUT = {"shares": 8., "twins": 4., "funds": 5.}, {1: 5, 2: 8}            # bp of legs there and back; Fridays without a share trade (holidays) up to each look


def power(draws=1000):
    s, n = seen(), {k: len(pd.date_range(FIRST, LOOKS[k][0], freq="W-FRI")) for k in LOOKS}
    s["shares"] = s["shares"].dropna()                                        # its empty Fridays are holidays, set apart below
    for b, x in s.items():
        print(f"{b}: {x.notna().sum()} week-ends traded, {x.mean():+.1f} bp before costs (deviation {x.std():.1f})")
    both = pd.DataFrame(s).dropna()
    print(f"links on the {len(both)} Fridays where all three traded: " + ", ".join(f"{a} and {b} {both[a].corr(both[b]):+.2f}" for a, b in (("shares", "twins"), ("shares", "funds"), ("twins", "funds"))))
    full, late = {b: s[b].mean() for b in BOOKS}, {"shares": s["shares"]["2026-08-01":].mean(), "twins": s["twins"].dropna()[-18:].mean(), "funds": s["funds"]["2026-08-01":].mean()}
    print("latest sizes (shares and funds since August, twins' last 18): " + ", ".join(f"{b} {v:+.1f}" for b, v in late.items()) + f"; Fridays at each look {n}")
    part = lambda d, k: {b: k * v for b, v in d.items()}  # noqa: E731
    kept = [1 - SHUT[2] / n[2], s["twins"].notna().mean(), 1.]
    even = sum(k * COST[b] for k, b in zip(kept, BOOKS)) / sum(k * full[b] for k, b in zip(kept, BOOKS))
    cases = [("as seen", full, True), ("half", part(full, .5), True), ("a quarter", part(full, .25), True), ("costs just covered", part(full, even), True), ("nothing", part(full, 0), True),
             ("latest sizes", late, True), ("half the latest", part(late, .5), True), ("half, whole Fridays drawn", part(full, .5), False)]
    for name, size, apart in cases:
        rng, end, net = np.random.default_rng(1411), [], []
        for _ in range(draws):
            w = pd.DataFrame({b: s[b].to_numpy()[rng.integers(len(s[b]), size=n[2])] for b in BOOKS}) if apart else both.iloc[rng.integers(len(both), size=n[2])].reset_index(drop=True)
            w = w - pd.Series({b: s[b].mean() - size[b] + COST[b] for b in BOOKS})
            w.loc[rng.choice(n[1], SHUT[1], replace=False), "shares"] = np.nan
            w.loc[n[1] + rng.choice(n[2] - n[1], SHUT[2] - SHUT[1], replace=False), "shares"] = np.nan
            net.append(together(w).mean())
            a = word(w[:n[1]], 1)
            end.append((a, a if a != "CONTINUE" else word(w, 2)))
        e = pd.DataFrame(end, columns=["one", "two"])
        print(f"  {name:26s} net {np.mean(net):+5.1f} a week-end, {TIMES * np.mean(net) / 35:+.2f} euros a day on 2,000: PAYS at look 1 {np.mean(e.one == 'PAYS'):.0%}, by look 2 {np.mean(e.two == 'PAYS'):.0%}; "
              f"FADED {np.mean(e.one == 'FADED'):.0%}, {np.mean(e.two == 'FADED'):.0%}; UNDECIDED {np.mean(e.two == 'UNDECIDED'):.0%}")
    v = {b: (s[b].std() / 3) ** 2 for b in BOOKS}
    print("part of the sum's variance with no link: " + ", ".join(f"{b} {x / sum(v.values()):.0%}" for b, x in v.items()))


if __name__ == "__main__":
    if sys.argv[1:] == ["power"]:
        power()
    elif len(sys.argv) == 3 and sys.argv[1] == "look" and sys.argv[2] in "12":
        look(int(sys.argv[2]))
    else:
        print(__doc__)
