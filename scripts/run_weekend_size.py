"""R1415: on R530's own week-ends, does an amount in proportion to the size of the relative move beat the same amount in every contract?
Protocol: experiments/weekend_size_fwd/PREREG.md. Reads R530's journal once, on the day R530 has given its own last word; fetches nothing.

usage: python scripts/run_weekend_size.py design    the week-ends already read (R462, R1400) and the power
       python scripts/run_weekend_size.py look      the answer, once R530's status is PASS or NULL"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
LANE, JOURNAL = ROOT / "experiments/weekend_size_fwd", ROOT / "experiments/xyzbal_fwd/journal"
MOVE, LEAST, COST = 50.0, 5, 7.85                                   # R530's: bp of relative move that trades, contracts needed, bp a round trip (the look uses each trade's own recorded cost)
WHOLE, ONE = 2.9, .15                                               # a small account: the whole book and one contract, times the capital


def amounts(size, total, cap):
    """In proportion to size, none above cap, summing to total (at most cap times their number)."""
    w, free, left = np.zeros(len(size)), np.ones(len(size), bool), total
    while free.any() and left > 1e-12:
        a, i = left * size[free] / size[free].sum(), np.flatnonzero(free)
        over = a >= cap
        if not over.any():
            w[i] = a
            break
        w[i[over]], free[i[over]] = cap, False
        left -= cap * over.sum()
    return w


def weekends(t):
    """t: one row a trade, columns friday, rel_bp, side (+1 bought, -1 sold), net (bp, after costs). One row a week-end with both sides:
    equal and by size in bp of the gross amount; acc_equal and acc_size in bp of the capital of a small account."""
    out = []
    for f, g in t.groupby("friday"):
        legs = [g[g.side == s] for s in (1, -1)]
        if not all(len(x) for x in legs):
            continue
        half = min(WHOLE / 2, ONE * min(map(len, legs)))
        r = [(x.net.mean(), np.average(x.net, weights=x.rel_bp.abs()), half * x.net.mean(), (amounts(x.rel_bp.abs().to_numpy(), half, ONE) * x.net).sum()) for x in legs]
        out.append((str(f)[:10], (r[0][0] + r[1][0]) / 2, (r[0][1] + r[1][1]) / 2, r[0][2] + r[1][2], r[0][3] + r[1][3]))
    return pd.DataFrame(out, columns=["friday", "equal", "size", "acc_equal", "acc_size"]).set_index("friday")


def tstat(x):
    return np.mean(x) / np.std(x, ddof=1) * np.sqrt(len(x))


def word(diff):
    """diff: by size less equal, bp of the gross amount, one number a week-end."""
    if np.mean(diff) <= 0:
        return "EQUAL"
    return "SIZE" if tstat(diff) >= student.ppf(.95, len(diff) - 1) else "UNDECIDED"


def report(w):
    d, k = (w["size"] - w["equal"]).to_numpy(), .2 * 45 / 365
    out = [f"word: {word(d)}",
           f"{len(w)} week-ends: equal {w['equal'].mean():+.1f} bp (deviation {w['equal'].std():.0f}), by size {w['size'].mean():+.1f} ({w['size'].std():.0f}); difference {d.mean():+.1f} (deviation {np.std(d, ddof=1):.0f}, t {tstat(d):+.2f}), "
           f"above zero {np.mean(d > 0):.0%}, without the best {np.sort(d)[:-1].mean():+.1f}, without the best three {np.sort(d)[:-3].mean():+.1f}",
           f"2,000 euros, one contract at most {ONE} of the capital, {WHOLE} times in all: equal {k * w.acc_equal.mean():+.2f} euros a day (worst week-end {.2 * w.acc_equal.min():+.0f}), by size {k * w.acc_size.mean():+.2f} ({.2 * w.acc_size.min():+.0f})"]
    return out


def trades(d):
    """R530's trades from one row a contract: friday, move (bp), after (bp, what a buyer earns before costs)."""
    g = d.groupby("friday").move
    d = d.assign(rel_bp=d.move - g.transform("median"))[g.transform("size") >= LEAST]
    d = d[d.rel_bp.abs() >= MOVE]
    d["side"] = -np.sign(d.rel_bp)
    return d.assign(net=d.side * d.after - COST)


def seen():
    """The trades of the week-ends already read: R462's at R530's hours (A, B), and last winter's at the next trade after the hour (R1400)."""
    import run_xyzwinter as x
    e = pd.read_csv(ROOT / "experiments/xyzwknd_v1/results/events.csv").dropna(subset=["W", "c_x1"])
    w = x.moves(pd.read_parquet(x.DATA / "winter.parquet"), x.days(x.FIRST, x.LAST))
    f = [pd.DataFrame({"friday": e.F, "move": e.W, "after": e.s * e.g_x1})[(e["sample"] == k).to_numpy()] for k in "AB"] + [w.rename(columns={"after": "last", "after_next": "after"})]
    return dict(zip(("May to September", "October, November", "last winter"), map(trades, f)))


def summer():
    import run_xyzwinter as x
    return trades(x.moves(pd.read_parquet(x.DATA / "seen.parquet"), x.days("2026-05-01", "2026-09-25")).rename(columns={"after": "last", "after_next": "after"}))


def design():
    t = seen()
    w = {k: weekends(v) for k, v in t.items()}
    for k, v in w.items():
        print(k, *report(v)[1:], sep="\n  ")
    print("May to September again, four-hour candles, at the next trade after the hour (not in the sum below)", *report(weekends(summer()))[1:], sep="\n  ")
    a = pd.concat(w.values())
    print("together", *report(a)[1:], sep="\n  ")
    x = pd.concat(t.values())
    x["gross"], x["bin"] = x.net + COST, pd.cut(x.rel_bp.abs(), [50, 75, 100, 150, 250, 9999], include_lowest=True)
    print("before costs by size of the relative move (trades, bp):", {str(b): (len(g), round(g.gross.mean())) for b, g in x.groupby("bin", observed=True)})
    d, rng = (a["size"] - a["equal"]).to_numpy(), np.random.default_rng(1415)
    for n in (15, 20, 30):
        for part in (1, .5, 0):
            c = pd.Series([word(rng.choice(d - (1 - part) * d.mean(), n)) for _ in range(4000)]).value_counts(normalize=True)
            print(f"{n} week-ends, {part:.0%} of the difference is real: " + ", ".join(f"{k} {c.get(k, 0):.0%}" for k in ("SIZE", "UNDECIDED", "EQUAL")))


def frozen():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def look(journal, folder):
    """Refuses while R530 is pending, and a second time. The week-ends are those of R530's deciding look, in calendar order."""
    out = Path(folder) / "read.txt"
    if out.exists():
        sys.exit("already read")
    s = json.loads((Path(journal) / "status.json").read_text())
    if s["state"] not in ("PASS", "NULL"):
        sys.exit(f"R530 has not given its last word: {s['traded_weekends']} week-ends traded")
    n = 15 if s["reason"].startswith("futility") else 20 if "at 20 " in s["reason"] else 30
    ok = pd.read_csv(Path(journal) / "weekends.csv")
    ok = ok[ok.status == "ok"].sort_values("friday")[:n]
    t = pd.read_csv(Path(journal) / "trades.csv")
    w = weekends(t[t.friday.isin(ok.friday)].rename(columns={"net_1x": "net"}))
    if len(ok) != n or list(w.index) != [str(f)[:10] for f in ok.friday] or not np.allclose(w["equal"], ok.net_1x, rtol=0, atol=1e-6):
        sys.exit("the trades do not give back R530's own net on each week-end")
    text = [f"R530: {s['state']} ({s['reason']})", *report(w)] + [f"  {r.Index} equal {r.equal:+.1f}, by size {r.size:+.1f}" for r in w.itertuples()]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return text[1]


if __name__ == "__main__":
    if sys.argv[1:] == ["design"]:
        design()
    elif sys.argv[1:] == ["look"]:
        frozen()
        look(JOURNAL, LANE / "results")
    else:
        print(__doc__)
