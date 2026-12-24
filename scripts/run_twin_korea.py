"""R585 `twin_korea_v1` (TWIN5, M613): R582's rule in Korea, a preference share against the ordinary share of the same company.

    python scripts/run_twin_korea.py fetch          # daily prices of every pair from aikstockdata.com, cut at 2026-09-30 before anything is written, into data/twin_korea/ (private copy)
    python scripts/run_twin_korea.py count          # lines, days, costs, calls and the size of the largest moves by year; no gain
    python scripts/run_twin_korea.py worlds 300     # the mark and the power: the same years with the direction of every gap drawn at random
    python scripts/run_twin_korea.py freeze         # fingerprints of the protocol, the code and the data
    python scripts/run_twin_korea.py run            # the one read (needs PREREG.sha256, refuses a second time)
    python scripts/run_twin_korea.py play FOLDER    # the deciding number and every trade on another folder of the same form (made-up prices, to compare two programs)

The rule, its measure and its readings are scripts/run_twin_brazil.py, frozen. This file gives it Korea: the pairs, a spread guessed from volatility and traded value, the tax, the fee.
Source to quote: 한국주식데이터(aikstockdata.com), from the Financial Services Commission's public data portal. Licence aiksd-public-1.1: non-profit use with the source named, no commercial redistribution.
"""
from __future__ import annotations

import bisect
import contextlib
import csv
import functools
import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                     # noqa: E402  R582: the rule, frozen
import run_twin_memory as F                                     # noqa: E402  R583: the habit that never forgets, frozen
import twin_brazil_posthoc as L                                 # noqa: E402  four ways to pass the order, read beside

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "twin_korea"
LANE = ROOT / "experiments" / "twin_korea_v1"
CUT = "20260930"
SITE = "https://aikstockdata.com/data/public/"
AGENT = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-reader"}
FIELDS = ("date", "open", "high", "low", "close", "volume")


def get(path: str) -> dict:
    for wait in (0, 20, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=AGENT), timeout=60) as r:
                return json.load(r)
        except OSError as e:
            print(path, type(e).__name__, e, flush=True)
    raise SystemExit(f"{path}: refused three times, stopped")


def pairs() -> dict[str, dict]:
    """A preference share has the first five digits of its ordinary share and another last digit; the ordinary one ends in 0."""
    names = {c: (n, m) for c, n, m in get("search_index_rows.json")["rows"]}
    return {c: dict(ordinary=c[:5] + "0", name=names[c][0], company=names[c[:5] + "0"][0], market=names[c][1]) for c in sorted(names) if c[-1] != "0" and c[:5] + "0" in names}


def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    book = DATA / "pairs.json"
    if not book.exists():
        book.write_text(json.dumps(pairs(), ensure_ascii=False, indent=1))
    P = json.loads(book.read_text())
    seen = DATA / "meta.json"
    meta = json.loads(seen.read_text()) if seen.exists() else {}
    for c in sorted({*P, *(p["ordinary"] for p in P.values())}):
        out = DATA / f"{c}.csv.gz"
        if out.exists() and c in meta:
            continue
        d = get(f"s/{c}_history.json")
        at = [d["columns"].index(f) for f in FIELDS]
        rows = [[r[k] for k in at] for r in d["rows"] if str(r[0]) <= CUT]
        with gzip.open(out, "wt", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(FIELDS)
            w.writerows(rows)
        meta[c] = dict(rows=len(rows), later_rows_not_kept=len(d["rows"]) - len(rows), first=str(rows[0][0]) if rows else None, last=str(rows[-1][0]) if rows else None, snapshot=d.get("snapshot_id"),
                       breaks=[b for b in d.get("breaks", []) if str(b.get("date")) <= CUT], real_moves=[b for b in d.get("big_moves_not_breaks", []) if str(b.get("date")) <= CUT])
        seen.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        time.sleep(2)
    print(len(P), "pairs,", len(meta), "lines;", sum(m["rows"] for m in meta.values()), "rows kept; first dates", sorted({m["first"] for m in meta.values()})[:3], "last dates", sorted({m["last"] for m in meta.values()})[-3:])


# The market, as R582's rule reads it
TAX, FEE, K, EURO, REAL = 20.0, 26.0, 6.0, 1400.0, 260.0          # bp of tax on a sale; bp of 2,000 euros for two orders of 4,000 won (at 1,539); level of the spread; won in a euro and in a real over these years
BEFORE, KNOWN, LIMIT = 63, 20, 0.295                              # rows a spread is guessed from; rows needed; a close this far from the last one is at the daily limit of 30%
DEAD, WORST = 1.1, 3.3                                            # bp a day for the lines that died and are missing: 20 in 6.75 years among 105, nothing left of any; held as often as the others, or each of them on its last day
SPAN = (("2020-07-01", "2026-09-30"),)
MARK = 2.00                                                       # errors above zero: 5% of false alarms (`worlds`), as for R582's two looks together
OLD = ((1e3, 1), (5e3, 5), (1e4, 10), (5e4, 50), (1e5, 100), (5e5, 500), (np.inf, 1000))       # a price under so many won moves by steps of so many: until 2023-01-24
NEW = ((2e3, 1), (5e3, 5), (2e4, 10), (5e4, 50), (2e5, 100), (5e5, 500), (np.inf, 1000))       # and since


def tick(price: np.ndarray, new: np.ndarray) -> np.ndarray:
    """Won by which a price moves; new: since the table of 2023-01-25."""
    steps = [np.array([s for _, s in g], float)[np.searchsorted([top for top, _ in g], price, side="right")] for g in (OLD, NEW)]
    return np.where(new, steps[1], steps[0])


def spread(x: np.ndarray, v: np.ndarray, whole: np.ndarray) -> np.ndarray:
    """Albert Kyle and Anna Obizhaeva's law (2016, equation 19), in bp: K x volatility / cube root of (volatility x euros traded a day), both over the BEFORE rows that come before each one.
    Volatility is the root of the mean square of the moves from close to close, cut at 30%, without the first day of a new unit of price."""
    n = len(x)
    move = np.concatenate([[0.0], np.clip(np.diff(np.log(x)), -0.3, 0.3)])
    i, a = np.arange(n), np.maximum(0, np.arange(n) - BEFORE)
    over = lambda y: (c := np.concatenate([[0.0], np.cumsum(y)]))[i] - c[a]
    with np.errstate(all="ignore"):
        s, value = np.sqrt(over(move ** 2 * whole) / over(whole)), over(x * v) / (i - a)
        w = 1e4 * K * s * (s * value / EURO) ** (-1 / 3)
    return np.where((i >= KNOWN) & (s > 1e-9) & (value > 1), w, np.nan)


def guess(rows: list[tuple], cut: list[str]) -> tuple:
    """Of one share: days, closes, volumes, is the day free of a new unit of price, one step of its price in bp, and its spread in bp, one step at least; missing while too little is known."""
    days, x, v = [r[0] for r in rows], np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    whole = np.array([d not in cut for d in days])
    step = 1e4 * tick(x, np.array(days) >= "20230125") / x
    return days, x, v, whole, step, np.maximum(step, spread(x, v, whole))


def root(code: str) -> str:
    """Four signs for a company, as R582's market wants them: 005930 is 0593, 336260 is D626."""
    return code[1:5] if code[0] == "0" else chr(ord("A") + int(code[0])) + code[2:5]


def read(data: Path, code: str) -> list[tuple]:
    with gzip.open(data / f"{code}.csv.gz", "rt") as f:
        return [(r["date"], float(r["close"]), float(r["volume"])) for r in csv.DictReader(f)]


def joined(plain: dict, other: dict, breaks: set) -> dict:
    """What the closes of `other` are multiplied by, day by day: when the unit of price of one of the two changed and their gap moved by more than JUMP, that move is taken out."""
    days, by, f = sorted(plain.keys() & other.keys()), {}, 1.0
    for a, d in zip([None, *days], days):
        if a and any(a < b <= d for b in breaks):
            move = float(np.log(other[d] / plain[d]) - np.log(other[a] / plain[a]))
            f *= np.exp(-move) if abs(1e4 * move) > B.JUMP else 1.0
        by[d] = f
    return by


def ex_days(days: list[str]) -> list[str]:
    """The last trading day but one of each quarter: the usual day on which a dividend goes off."""
    quarter = lambda d: (d[:4], (int(d[4:6]) - 1) // 3)
    return [a for a, b, c in zip(days, days[1:], [*days[2:], "99991231"]) if quarter(a) == quarter(b) != quarter(c)]


def shares(data: Path = DATA, scale: float = 1.0, free: str = ""):
    """One row for a share and a day with a trade, in the form of R582's files. scale: what the guessed spread is multiplied by, tax kept; free: last digit of the shares that change hands for nothing."""
    P, meta = (json.loads((data / f).read_text()) for f in ("pairs.json", "meta.json"))
    book = {c: read(data, c) for c in meta}
    off = ex_days(sorted({q[0] for rows in book.values() for q in rows}))
    for plain in sorted({p["ordinary"] for p in P.values()}):
        close = lambda c: {d: x for d, x, v in book[c] if v > 0}
        cuts = {c: sorted(str(b["date"]) for b in meta[c]["breaks"]) for c in (plain, *(c for c, p in P.items() if p["ordinary"] == plain))}
        for c, cut in cuts.items():
            by = joined(close(plain), close(c), {*cut, *cuts[plain]}) if c != plain else {}
            days, x, v, whole, _, w = guess(book[c], cut)
            stuck = np.concatenate([[False], whole[1:] & (np.abs(x[1:] / x[:-1] - 1) >= LIMIT)])
            half, tax = (0.0 * w, 0.0) if c[5] == free else (scale * w / 2, TAX)
            f = 1.0
            for i in np.where(v > 0)[0]:
                d = days[i]
                f = by.get(d, f)
                p, none = f * x[i], stuck[i] or np.isnan(w[i])
                yield dict(code=root(c) + c[5], date=f"{d[:4]}-{d[4:6]}-{d[6:]}", last=p, bid=0.0 if none else p * np.exp(-(half[i] + tax) / 1e4), ask=0.0 if none else p * np.exp(half[i] / 1e4),
                           value=x[i] * v[i] / REAL, issue=bisect.bisect(off, d) + bisect.bisect(cut, d))


def word(s: dict, mark: float, dead: float = DEAD) -> str:
    """R582's, with the dead lines paid before PAYS is said."""
    if s["mean"] - dead - mark * s["se"] > 0:
        return "PAYS"
    return "DOES NOT PAY" if s["mean"] + mark * s["se"] < B.LEAST else "UNDECIDED"


@contextlib.contextmanager
def korean():
    """R582's code with Korea's fee, word, rows and folder."""
    kept = B.play, B.FEE, B.word, B.rows, B.LANE
    B.play, B.FEE, B.word, B.rows, B.LANE = functools.partial(B.play, fee=FEE), FEE, word, lambda *_: shares(), LANE
    try:
        yield
    finally:
        B.play, B.FEE, B.word, B.rows, B.LANE = kept


def one_world(a: tuple) -> tuple:
    back, each, seed = a
    books = [B.play(B.turned(B.HERE, np.random.default_rng(30_000 + seed), back, each), *SPAN[0])]
    return B.quarters(books), B.quarters(B.less(books, "off")), B.quarters(books, "gross"), sum(len(b["trades"]) for b in books)


def worlds(n: int) -> None:
    """The mark, from worlds where nothing comes back; the power, from worlds where a share of the distance does."""
    from concurrent.futures import ProcessPoolExecutor
    B.HERE = B.Market(shares())
    plan = [(0.0, False, n), (0.0, True, n), (0.0025, False, n // 3), (0.005, False, n // 3), (0.0075, False, n // 3), (0.01, False, n // 3)]
    with ProcessPoolExecutor(3) as ex:
        every = list(ex.map(one_world, [(b, e, k) for b, e, m in plan for k in range(m)], chunksize=4))
    for back, each, m in plan:
        got, every = every[:m], every[m:]
        s = [B.ratio(g[0]) for g in got]
        c = float(np.mean([x["mean"] for x in s]))
        says = [w[0] if (w := [word(B.ratio(g[k]), MARK) for k in (0, 1)])[0] == w[1] else "UNDECIDED" for g in got]
        print(f"{f'{back:.2%} of the distance comes back a day' if back else 'nothing comes back'}, {'one draw a line' if each else 'one draw for all lines'}: {m} worlds, {np.mean([g[3] for g in got]):.0f} calls, "
              f"{np.mean([len(g[0]) for g in got]):.0f} quarters; net {c:+.2f}, spread {np.std([x['mean'] for x in s], ddof=1):.2f}, error given {np.mean([x['se'] for x in s]):.2f}, before costs {np.mean([B.ratio(g[2])['mean'] for g in got]):+.2f}; "
              + ", ".join(f"{w} {np.mean([x == w for x in says]):.0%}" for w in ("PAYS", "UNDECIDED", "DOES NOT PAY")), flush=True)
        if not back:
            t = np.array([B.ratio(np.column_stack([g[0][:, 0] - c * g[0][:, 1], g[0][:, 1]]))["t"] for g in got])       # moved to a net gain of exactly zero
            print(f"   at a net gain of zero, t under {np.percentile(t, 95):.2f} in 95% of them, under {np.percentile(t, 97.5):.2f} in 97.5%; above the mark {MARK}: {np.mean(t > MARK):.1%}; "
                  f"PAYS, with the dead lines paid: {np.mean([word(B.ratio(np.column_stack([g[0][:, 0] - c * g[0][:, 1], g[0][:, 1]])), MARK) == 'PAYS' for g in got]):.1%}")


def beside(M: B.Market, out: dict) -> None:
    """Read after the deciding number, without a word."""
    say = lambda key, books: (out.__setitem__(key, s := B.ratio(B.quarters(books))), print(f"{key}: {B.say(s)}; before costs {B.say(B.ratio(B.quarters(books, 'gross')))}; {sum(len(b['trades']) for b in books)} calls", flush=True))
    mine, never = [B.play(M, *q) for q in SPAN], [B.play(F.recalls(M), *q) for q in SPAN]
    every, plain = (B.ratio(B.quarters(b)) for b in (mine, B.less(mine, "off")))
    hard = [word(s, MARK, WORST) for s in (every, plain)]
    out["word if each dead line was held on its last day"] = hard[0] if hard[0] == hard[1] else "UNDECIDED"
    print(f"   {WORST} bp a day taken off, what the dead lines cost if each was held on its last day -> {out['word if each dead line was held on its last day']}")
    better = out["   the rule less that average on the same days, before costs"]["mean"]
    out["joins the paper lane"] = bool(every["mean"] > DEAD and better > 0)
    print(f"   section 10: the number less {DEAD} is {every['mean'] - DEAD:+.2f}, the rule less the average rare share {better:+.2f} -> Korea {'joins' if out['joins the paper lane'] else 'stays out of'} the paper lane")
    say("6. a habit that never forgets (R583)", never)
    out["less the habit that never forgets"] = s = F.paired(F.by_quarter(mine), F.by_quarter(never))
    print(f"   the rule less that one: {B.say(s)}")
    say("7. orders that fill at the closing auction's price: tax and fee only", [B.play(B.Market(shares(scale=0.0)), *q) for q in SPAN])
    say("8. bought with cash and sold for cash, one order each way, gain above the ordinary share", [B.play(B.Market(shares(free="0")), *q, fee=FEE / 2) for q in SPAN])
    for key, how in (("9. decided the evening before, worst price written on the order", "limit"), ("10. decided the evening before, traded at any price", "blind")):
        say(key, [L.orders(M, *q, how, fee=FEE) for q in SPAN])
    traded = {(r["code"], r["date"]): r["value"] * REAL for r in shares()}
    size = [2000 * EURO * q["part"] / traded[q["line"][0 if q["side"] > 0 else 1], q[k]] for b in mine for q in b["trades"] for k in ("since", "to") if (q["line"][0 if q["side"] > 0 else 1], q[k]) in traded]
    out["size of the orders"] = float(np.median(size)), float(np.mean(np.array(size) > 0.1))
    print(f"11. the order as a part of what the rare share trades that day, place of 2,000 euros: middle {np.median(size):.1%}, above a tenth in {np.mean(np.array(size) > 0.1):.0%} of the orders")


def count() -> None:
    B.count()
    print("the spread guessed, middle and mean over the days with a trade, and its mean in steps of the price; a study of the exchange's books has 1.8 steps for the most traded shares of 2020, 2.2 to 2.5 for the others")
    meta = json.loads((DATA / "meta.json").read_text())
    got = [(d[:4], c[5] == "0", s, w) for c, m in meta.items() for d, v, s, w in zip(*[guess(read(DATA, c), [str(b["date"]) for b in m["breaks"]])[k] for k in (0, 2, 4, 5)]) if v > 0 and not np.isnan(w)]
    for y in sorted({g[0] for g in got}):
        both = [np.array([(s, w) for year, p, s, w in got if year == y and p == plain]).T for plain in (True, False)]
        print(y, "| " + " | ".join(f"{lab}: {np.median(w):.0f} and {w.mean():.0f} bp, {np.mean(w / s):.1f} steps" for lab, (s, w) in zip(("ordinary shares", "preference shares"), both)))


def freeze() -> None:
    if (LANE / "PREREG.sha256").exists() or "@@" in (LANE / "PREREG.md").read_text():
        sys.exit("already frozen, or a hole is left in the protocol")
    files = sorted(str(f.relative_to(ROOT)) for f in DATA.iterdir())
    (LANE / "inputs.json").write_text(json.dumps({f: B.sha(f) for f in files}, indent=1) + "\n")
    mine = ("experiments/twin_korea_v1/PREREG.md", "scripts/run_twin_korea.py", "tests/test_twin_korea.py", "scripts/run_twin_brazil.py", "scripts/run_twin_memory.py", "scripts/run_twin_shares.py", "experiments/twin_korea_v1/inputs.json")
    (LANE / "PREREG.sha256").write_text("".join(f"{B.sha(f)}  {f}\n" for f in mine))


def run() -> None:
    B.frozen()
    if B.done("run"):
        sys.exit("already read once")

    def work():
        M = B.Market(shares())
        out = B.reads(M, SPAN, MARK, "run")
        B.save(out, "run")                                                                       # the word is on disk before anything is read beside it
        beside(M, out)
        (LANE / "results" / "run.json").write_text(json.dumps(out, indent=1) + "\n")
    B.told("run", work)


def play(folder: str) -> None:
    b = B.play(B.Market(shares(Path(folder))), *SPAN[0])
    w, every, but = B.verdict([b], MARK)
    print(json.dumps(dict(word=w, every=every, without=but, trades=len(b["trades"]))))
    for q in sorted(b["trades"], key=lambda q: (q["since"], q["line"])):
        print(q["line"], q["side"], q["since"], q["to"], round(q["at"], 2), round(q["part"], 4), round(q["gross"], 2), round(q["net"], 2), q["end"])


if __name__ == "__main__":
    what, more = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if what == "fetch":
        fetch()
    elif what in ("count", "worlds", "freeze", "run", "play"):
        with korean():
            {"count": lambda: B.told("count", count), "worlds": lambda: B.told("worlds", lambda: worlds(int(more[0]))), "freeze": freeze, "run": run, "play": lambda: play(more[0])}[what]()
    else:
        raise SystemExit(__doc__)
