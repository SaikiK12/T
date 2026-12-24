"""R599: four books that do not look alike, held on the same money: carry (Kraken + Hyperliquid), the week-end purchase of volatility, a slow
trend, the sale of a week's insurance. Read only after the four lanes that hold them (R569, R597, R574, R593), from what those lanes leave.
Protocol: experiments/four_books_v1/PREREG.md.

usage: python scripts/run_four_books.py design       weeks already read: sizes, swings, the chance of each word
       python scripts/run_four_books.py look 1|2     refused before the date of the look; once"""
import contextlib
import datetime as dt
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

LANE = ROOT / "experiments/four_books_v1"
SHARE = {"carry": 0.50, "weekend": 0.23, "trend": 0.52, "sale": 0.69}            # of the capital; the last three swing by about 100 bp a week each
CASH = 7 * 1.21e-4                                                              # a week of the 3-month bill of 2026-12-18
DATE = {1: dt.date(2027, 7, 5), 2: dt.date(2028, 4, 5)}
TREND, SALE, WEEKEND = {1: "2027-03-31", 2: "2027-12-15"}, {1: "2027-06-18", 2: "2028-03-17"}, {1: "2027-06-26", 2: "2028-03-25"}
YES, STOP, LAG = {1: 2.0, 2: 1.5}, -1.0, 2
LEAST = {1: dict(carry=30, weekend=20, trend=10, sale=30), 2: dict(carry=30, weekend=40, trend=40, sale=60)}


def whole_weeks(daily):
    """Sums from Saturday to Friday, whole weeks only, named by their Friday."""
    g = daily.groupby(daily.index.to_period("W-FRI").end_time.normalize())
    return g.sum()[g.count() == 7]


def pooled(books, share=SHARE, less=CASH):
    """Weighted sum of each book's mean over its own weeks, less cash, and its error (weeks up to LAG apart linked). books: a table, one line a week, missing where a book has none."""
    x, w = books.to_numpy(float), np.array([share[k] for k in books])
    n, mean = np.sum(~np.isnan(x), axis=0), np.nanmean(x, axis=0)
    e = np.nan_to_num((x - mean) / n) @ w
    var = e @ e + 2 * sum((1 - j / (LAG + 1)) * (e[j:] @ e[:-j]) for j in range(1, LAG + 1))
    return w @ mean - less, np.sqrt(var)


def word(books, look):
    m, s = pooled(books)
    parts = np.array([SHARE[k] for k in books]) * np.nanmean(books.to_numpy(float), axis=0)
    rest = parts.sum() - parts.max()                                            # without the book that gave most
    if m / s >= YES[look] and rest > 0:
        return "PAYS"
    if look == 1:
        return "STOP" if m / s <= STOP else "GO ON"
    return "GONE" if m <= 0 else "UNDECIDED"


def show(lab, books, share=SHARE):
    m, s = pooled(books, share)
    w = sum(share[k] * books[k] for k in books).dropna()                         # the weeks that hold all of them
    p = {k: share[k] * books[k].mean() for k in books}
    d = 1e4 / 7
    print(f"  {lab}: {d * (m + CASH):.2f} bp a day = {0.2 * d * (m + CASH):.2f} euros on 2,000, less cash {d * m:+.2f} (error {d * s:.2f}, t {m / s:+.2f}); by book, bp a day: "
          + ", ".join(f"{k} {d * v:+.2f}" for k, v in p.items())
          + (f"; {len(w)} common weeks: worst {0.2 * 1e4 * w.min():.0f} euros, best {0.2 * 1e4 * w.max():.0f}, above zero {(w > 0).mean():.0%}, skew {w.skew():+.1f}, largest fall {0.2 * 1e4 * (w.cumsum().cummax().clip(lower=0) - w.cumsum()).max():.0f}" if len(w) > 2 else ""))


def seen():
    """The weeks already read (April 2024 to September 2026), with the carry of four venues and with Kraken + Hyperliquid's."""
    with contextlib.redirect_stdout(io.StringIO()):
        sys.path.insert(0, str(ROOT / "experiments/vol_week_v1/results"))
        import mix_carry as M
    out = []
    for x in (M.X, M.K):
        w = pd.DataFrame({k: whole_weeks(x[c]) for k, c in (("carry", "carry"), ("weekend", "vol"), ("trend", "trend"), ("sale", "sale"))})
        out.append(w[w.index >= "2024-12-13"])                                  # the sale of the four coins begins
    return out


def design(n=8000):
    a, b = seen()
    print("weeks already read; every book was chosen on part of them")
    for lab, x in (("four venues' carry, December 2024 to September 2026", a), ("Kraken + Hyperliquid's carry, December 2025 to September 2026", b)):
        show(lab, x)
        print("    links between weeks: " + ", ".join(f"{i}/{j} {x[i].corr(x[j]):+.2f}" for k, i in enumerate(x) for j in list(x)[k + 1:]) + "; swing of a week at these shares, bp: " + ", ".join(f"{k} {1e4 * SHARE[k] * x[k].std():.0f}" for k in x))
    rng, e, own = np.random.default_rng(599), (a - a.mean()).to_numpy(), (b.carry - b.carry.mean()).to_numpy()
    N = {1: dict(carry=38, weekend=39, trend=13, sale=38), 2: dict(carry=38, weekend=78, trend=50, sale=77)}
    first, total = dict(carry=0, weekend=0, trend=12, sale=0), N[2]["weekend"]
    mask = {k: np.array([[first[q] <= i < first[q] + N[k][q] for q in a] for i in range(total)]) for k in N}
    draw = lambda v: np.concatenate([v[(s + np.arange(4)) % len(v)] for s in rng.integers(0, len(v), total // 4 + 1)])[:total]  # noqa: E731
    for since, size in (("December 2025, Kraken + Hyperliquid's carry", b.mean()), ("December 2024, four venues' carry", a.mean())):
        print(f"chance of each word; the size seen since {since}, bp a week at these shares: {', '.join(f'{k} {1e4 * SHARE[k] * v:.0f}' for k, v in size.items())}")
        for lab, f in (("the size seen", 1.0), ("half", 0.5), ("a quarter", 0.25), ("only cash", None), ("nothing", 0.0), ("only the week-end purchase pays, three times the size seen", "one")):
            mu = size * f if isinstance(f, float) else size * 0 + CASH / sum(SHARE.values()) if f is None else size * [0, 3, 0, 0]
            c = dict.fromkeys(("PAYS at 1", "STOP", "PAYS at 2", "UNDECIDED", "GONE"), 0)
            for _ in range(n):
                z = draw(e)
                z[:, 0] = draw(own)                                                  # the carry's chance is Kraken + Hyperliquid's own
                t = {k: pd.DataFrame(np.where(m, z + mu.to_numpy(), np.nan), columns=list(a)) for k, m in mask.items()}
                w = word(t[1], 1)
                c["PAYS at 1" if w == "PAYS" else "STOP" if w == "STOP" else {"PAYS": "PAYS at 2"}.get(v := word(t[2], 2), v)] += 1
            print(f"  {lab:62s} " + ", ".join(f"{k} {v / n:.1%}" for k, v in c.items()))


def waiting(k, root=ROOT):
    """The lanes whose own reading is still to come: none of their weeks is opened here before it."""
    e = root / "experiments"
    text = lambda f: (e / f).read_text() if (e / f).exists() else ""  # noqa: E731
    done = {"R569": (e / "kraken_fast_v1/results/daily.csv.gz").exists(), "R574": (e / f"big_trend_fwd_v1/results/days_{TREND[k]}.csv").exists() or k == 2 and '"word": "STOP"' in text(f"big_trend_fwd_v1/results/look_{TREND[1]}.json"),
            "R593": (e / f"vol_paper_v1/results/weeks_{k}.csv").exists() or k == 2 and text("vol_paper_v1/results/word_1.txt").strip() not in ("", "GO ON"),
            "R597": (e / f"vol_weekend_v1/results/look{k}.txt").exists() or k == 2 and bool(text("vol_weekend_v1/results/look1.txt")) and "ANSWER: UNDECIDED" not in text("vol_weekend_v1/results/look1.txt")}
    return [n for n, ok in done.items() if not ok]


def books(k):
    """Weekly gains of the four books on the weeks after 2026-09-30, from what their own lanes left."""
    import run_vol_paper as P
    import run_vol_weekend as V
    r = pd.read_csv(ROOT / "experiments/kraken_fast_v1/results/daily.csv.gz", index_col=0, parse_dates=True)
    carry = whole_weeks(r[r.pair == "kraken+hyperliquid"].fixed20_2x)
    days = lambda j: pd.read_csv(ROOT / f"experiments/big_trend_fwd_v1/results/days_{TREND[j]}.csv", index_col=0, parse_dates=True).book  # noqa: E731
    if (ROOT / f"experiments/big_trend_fwd_v1/results/days_{TREND[k]}.csv").exists():
        trend = whole_weeks(days(k))
    else:                                                                       # stopped at its first look: nothing held, nothing earned, after it
        trend = whole_weeks(days(1).reindex(pd.date_range(days(1).index[0], TREND[2])).fillna(0.0))
    f = ROOT / f"experiments/vol_paper_v1/results/weeks_{k}.csv"
    s = pd.read_csv(f) if f.exists() else pd.DataFrame(P.rows(P.FIRST, SALE[k], P.COINS))
    sale = ((s.gross - s.cost) / 1e4).groupby(pd.to_datetime(s.friday) + pd.Timedelta(days=7)).mean()
    last = pd.Timestamp(WEEKEND[k])
    sats, con = pd.date_range(V.FIRST, last, freq="7D"), V.fetch(last)[0]
    import subprocess
    subprocess.run(["git", "fetch", "-q", "origin", "claude/vol-books-data"], cwd=ROOT, check=True)
    q = pd.read_csv(io.StringIO(subprocess.run(["git", "show", "FETCH_HEAD:vol_books.csv"], cwd=ROOT, check=True, capture_output=True, text=True).stdout))
    q["utc"] = pd.to_datetime(q.utc).dt.tz_localize(None)
    each = [V.leg(d, sats) - V.costs(q, n, sats)[0] for n, d in con.items()]
    weekend = pd.concat(each, axis=1).mean(axis=1, skipna=False).dropna()
    weekend.index = weekend.index.normalize() + pd.Timedelta(days=6)
    return pd.DataFrame({"carry": carry, "weekend": weekend, "trend": trend, "sale": sale})


def look(k):
    if dt.datetime.now(dt.UTC).date() < DATE[k]:
        sys.exit(f"sealed until {DATE[k]}")
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()  # noqa: E731
    for f, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert h(ROOT / f) == x, f
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    out = LANE / f"results/look{k}.txt"
    assert not out.exists(), "already read"
    late = waiting(k)
    assert not late, f"these lanes read first, by their own programs: {late}"
    if k == 2:
        assert "ANSWER: GO ON" in (LANE / "results/look1.txt").read_text(), "the first look has answered"
    b = books(k)
    few = {q: int(b[q].count()) for q in b if b[q].count() < LEAST[k][q]}
    assert not few, f"too few weeks, nothing shown: {few}"
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        print(f"ANSWER: {word(b, k)}; weeks: " + ", ".join(f"{q} {b[q].count()}" for q in b))
        show("the four at the page's shares", b)
        show("a quarter each", b, dict.fromkeys(SHARE, 0.25))
        for q, x in b.items():
            print(f"  {q} alone: {1e4 / 7 * x.mean():+.2f} bp a day of its own capital, a week's swing {1e4 * x.std():.0f} bp")
    with out.open("x") as f:
        f.write(text.getvalue())
    b.to_csv(LANE / f"results/weeks{k}.csv", lineterminator="\n")
    print(text.getvalue())


if __name__ == "__main__":
    {"design": design, "look": lambda: look(int(sys.argv[2]))}[sys.argv[1]]()
