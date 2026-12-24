"""R587 (RIGHTS2, M615): new shares quoted apart until they are registered, bought when they cost less than the share they become.

In Warsaw the shares of a capital increase are quoted on a line of their own, name ending in PDA ("prawa do akcji"), from
their allotment to their registration, two to eight weeks later, when each becomes one ordinary share. The rule buys that
line when it closes 3% or more under the ordinary share, waits for the conversion and sells the ordinary share. Two versions:
EARLY buys at the first such close; LATE only looks at the last close but one, when the exchange has given the last day.
Protocol: experiments/new_shares_v1/PREREG.md.

    python scripts/run_new_shares.py fetch <xls folder>   # once: the exchange's files -> data/gpw_new_shares/*.csv.gz (needs xlrd)
    python scripts/run_new_shares.py count                # dates, numbers, sizes, costs: no gain and no sign
    python scripts/run_new_shares.py freeze               # once
    python scripts/run_new_shares.py run                  # once, after the freeze
"""
from __future__ import annotations

import bisect
import collections
import csv
import datetime as dt
import glob
import gzip
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "new_shares_v1"
DATA = ROOT / "data" / "gpw_new_shares"
END = "2026-09-30"      # nothing later is kept
GAP, MOST = 0.03, 0.50  # the new share is bought when the ordinary one closes 3% to 50% above it
FEE = 85.0              # bp an order: 5 zlotys on 400 euros and the exchange (35), half a spread (50)
SMALL = 10_000.0        # zlotys the new share must trade on the day of the signal
FIRST = "2002-01-01"    # events that begin before are left out: until 2001 the file has no low and no high
KNOWN = "2026-09-20"    # a line still quoted after this day has no end that can be seen here
BAR = 2.24              # two numbers are read: 5% shared between them, two-sided
ONCE = "2011-01-01"     # before it the exchange counted each trade twice in the turnover
FIELDS = ("day", "name", "isin", "open", "high", "low", "close", "change", "volume", "trades", "turnover")


def sha(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def fetch(folder: str) -> None:
    """The exchange's xls files, one per name, kept as they are but for the days after END. A security number of new shares that changed its line's name keeps the first one.
    links.json gives, for each line of new shares, the names its company's share had: they are joined under the line's own name, one row a day, on the issuer's part of the security number."""
    import xlrd
    DATA.mkdir(parents=True, exist_ok=True)

    def rows(f: str) -> list[list]:
        b = xlrd.open_workbook(f, ignore_workbook_corruption=True, logfile=open(os.devnull, "w")).sheet_by_index(0)
        head = [str(c.value).strip() for c in b.row(0)][:12]
        assert head == ["Data", "Nazwa", "ISIN", "Waluta", "Kurs otwarcia", "Kurs max", "Kurs min", "Kurs zamknięcia", "Zmiana", "Wolumen", "Liczba Transakcji", "Obrót"], head
        return [[b.cell_value(i, j) for j in (0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11)] for i in range(1, b.nrows) if b.cell_value(i, 0) <= END]

    def keep(kind: str, lines: dict[str, list[list]]) -> None:
        with gzip.open(DATA / f"{kind}.csv.gz", "wt", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(("line",) + FIELDS)
            w.writerows([line, *r] for line, x in sorted(lines.items()) for r in x)
        print(kind, len(lines), "lines,", sum(map(len, lines.values())), "rows")

    path = lambda code, name: os.path.join(folder, f"{code}_" + re.sub(r"[^A-Za-z0-9.\-]", "_", name) + ".xls")
    of = lambda code: {os.path.basename(f)[len(code) + 1:-4]: rows(f) for f in sorted(glob.glob(os.path.join(folder, f"{code}_*.xls")))}
    found, new, first = of("37"), collections.defaultdict(list), {}
    for line, x in sorted(found.items(), key=lambda kv: kv[1][0][0] if kv[1] else END):
        for r in x:
            new[first.setdefault(r[2], line)].append(r)
    keep("new", {line: sorted(x) for line, x in new.items()}), keep("rights", of("17")), keep("index", of("1"))
    links = json.load(open(os.path.join(folder, "links.json")))
    joined = {}
    for own in sorted({base(line) for line in new}):
        mine = {r[2] for line, x in new.items() if base(line) == own for r in x}
        names = {n for line, x in found.items() if {r[2] for r in x} & mine for n in links.get(line, [])}
        issuer, day = {i[:7] for i in mine}, {}
        for name in sorted(names, key=lambda n: (n == own, n)):  # on a day two names have, the line's own holds
            day |= {r[0]: r for r in rows(path("10", name)) if r[2][:7] in issuer or name == own}
        if day:
            joined[own] = [day[d] for d in sorted(day)]
    keep("ordinary", joined)


def load(kind: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = collections.defaultdict(list)
    with gzip.open(DATA / f"{kind}.csv.gz", "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            out[r["line"]].append({k: (r[k] if k in ("day", "name", "isin") else float(r[k] or 0)) for k in FIELDS})
    for rows in out.values():
        rows.sort(key=lambda r: r["day"])
    return dict(out)


def value(r: dict) -> float:
    """Zlotys traded that day, each trade counted once."""
    return 1000 * r["turnover"] / (2 if r["day"] < ONCE else 1)


def average(r: dict) -> float:
    """The day's average price: value over shares, never outside the day's own low and high (small sums are rounded to 10 zlotys)."""
    return min(max(value(r) / r["volume"], r["low"]), r["high"])


def base(line: str) -> str:
    return re.sub(r"-PDA[A-Z0-9]*$", "", line)


def events(new: dict[str, list[dict]], ordinary: dict[str, list[dict]]) -> list[dict]:
    """One event a security number of a line, from its first row to its last; the ordinary share must have had 20 sessions before it."""
    out = []
    for line, rows in sorted(new.items()):
        old = ordinary.get(base(line))
        if not old:
            continue
        days = [r["day"] for r in old]
        for isin in dict.fromkeys(r["isin"] for r in rows):
            s = [r for r in rows if r["isin"] == isin]
            if FIRST <= s[0]["day"] and s[-1]["day"] <= KNOWN and bisect.bisect_left(days, s[0]["day"]) >= 20:
                out.append({"line": line, "isin": isin, "first": s[0]["day"], "last": s[-1]["day"], "new": s, "old": old})
    return out


def split(old: list[dict], a: str, b: str) -> float:
    """Shares held at the close of b for one share at the close of a: the exchange's own reference prices show a split or a grouping (by half or more). Dividends and rights are not added."""
    many = 1.0
    for x, y in zip(old, old[1:]):
        if a < y["day"] <= b and x["close"] > 0 and y["close"] > 0:
            f = x["close"] * (1 + y["change"] / 100) / y["close"]
            if f >= 1.5 or f <= 1 / 1.5:
                many *= f
    return many


def way_out(e: dict, wait: int = 0) -> dict | None:
    """The ordinary share's first traded session after the last one of the new line, however late, or `wait` traded sessions later."""
    after = [r for r in e["old"] if r["day"] > e["last"] and r["volume"] > 0 and r["turnover"] > 0]
    return after[min(wait, len(after) - 1)] if after else None


def trade(e: dict, wig: dict[str, float], late: bool, gap: float = GAP, wait: int = 0, small: float = SMALL) -> dict | None:
    """The first call of an event: signal on two closes of one day, bought at the next session's average, sold at the ordinary share's average after the conversion; worth nothing if it never trades again.
    LATE looks at the last session but one only, when the last is the exchange's next session."""
    old, calendar = {r["day"]: r for r in e["old"]}, sorted(wig)
    if late and (len(e["new"]) < 3 or calendar[bisect.bisect_right(calendar, e["new"][-2]["day"])] != e["last"]):
        return None
    for i, n in enumerate(e["new"]):
        o = old.get(n["day"])
        if i == 0 or late and i != len(e["new"]) - 2 or not o or n["volume"] <= 0 or o["volume"] <= 0 or value(n) < small:
            continue
        g = o["close"] / n["close"] - 1
        if not gap <= g <= MOST:
            continue
        buy = next((r for r in e["new"][i + 1:i + 4] if r["volume"] > 0 and r["turnover"] > 0), None)
        if buy is None:
            continue
        sell, same = way_out(e, wait), old.get(buy["day"])
        end = sell["day"] if sell else calendar[-1]
        many = split(e["old"], buy["day"], end)
        market = 10_000 * (wig[end] / wig[buy["day"]] - 1)
        got = 10_000 * (average(sell) * many / average(buy) - 1) if sell else -10_000.0
        return {"line": e["line"], "signal": n["day"], "in": buy["day"], "out": sell["day"] if sell else "never", "gap": g, "got": got, "market": market, "net": got - market - 2 * FEE,
                "worst": (10_000 * (sell["low"] * many / buy["high"] - 1) if sell else -10_000.0) - market - 2 * FEE,
                "closed": 10_000 * (average(same) / average(buy) - 1) if same and same["volume"] > 0 and same["turnover"] > 0 else float("nan")}
    return None


def score(x: np.ndarray, months: list[str]) -> dict:
    """Mean of the calls and its error, the calls bought in one month counted as one piece."""
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else 0.0, "se": float("nan"), "t": float("nan")}
    piece: dict[str, float] = collections.defaultdict(float)
    for v, m in zip(x - x.mean(), months):
        piece[m] += float(v)
    g = len(piece)
    se = float(np.sqrt(sum(v * v for v in piece.values()) * g / (g - 1)) / n) if g > 1 else float("nan")
    return {"n": n, "mean": float(x.mean()), "se": se, "t": float(x.mean() / se) if se else float("nan")}


def word(s: dict, without: float) -> str:
    if s["t"] >= BAR:
        return "PAYS" if without > 0 else "PAYS, BUT BY THREE CALLS"
    return "LOSES" if s["t"] <= -BAR else "UNDECIDED"


def market() -> tuple[list[dict], dict[str, float]]:
    return events(load("new"), load("ordinary")), {r["day"]: r["close"] for r in load("index")["WIG"]}


def noise(E: list[dict], wig: dict[str, float], late: bool) -> np.ndarray:
    """How far the ordinary share ends from the market between a purchase and the sale, over every event, without its sign (bp)."""
    out = []
    for e in E:
        old, b = {r["day"]: r for r in e["old"]}, way_out(e)
        a = next((old[r["day"]] for r in (e["new"][-1:] if late else e["new"][2:]) if r["day"] in old and old[r["day"]]["volume"] > 0 and old[r["day"]]["turnover"] > 0), None)
        if a and b:
            out.append(abs(10_000 * (average(b) * split(e["old"], a["day"], b["day"]) / average(a) - 1) - 10_000 * (wig[b["day"]] / wig[a["day"]] - 1)))
    return np.array(out)


def count() -> None:
    """Dates, numbers, sizes and costs. No gap's size, no gain."""
    E, wig = market()
    print(f"{len(E)} events with an ordinary share quoted beside them, {min(e['first'] for e in E)} to {max(e['last'] for e in E)}, {len({base(e['line']) for e in E})} companies")
    by = collections.Counter(e["first"][:4] for e in E)
    print("by year:", ", ".join(f"{y} {n}" for y, n in sorted(by.items())))
    q = lambda v: ", ".join(f"{np.quantile(v, p):,.0f}" for p in (0.1, 0.25, 0.5, 0.75, 0.9))
    print("sessions of an event (a tenth, a quarter, half, three quarters, nine tenths under):", q([len(e["new"]) for e in E]))
    print("zlotys the new share trades on its middle day:", q([np.median([value(r) for r in e["new"]]) for e in E]))
    apart = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
    print("events whose ordinary share never trades again:", ", ".join(e["line"] + " " + e["last"] for e in E if way_out(e) is None) or "none")
    print("calendar days from the last session of the new share to the sale:", dict(sorted(collections.Counter(apart(e["last"], way_out(e)["day"]) for e in E if way_out(e)).items())))
    print("security numbers with more than 30 days between two sessions:", ", ".join(f"{e['line']} {a['day']} {b['day']}" for e in E for a, b in zip(e["new"], e["new"][1:]) if apart(a["day"], b["day"]) > 30) or "none")
    calendar = sorted(wig)
    gone = [sum(e["first"] < d < e["last"] for d in calendar) + 2 - len(e["new"]) for e in E if len(e["new"]) > 1]
    print(f"events with a row for each session of the exchange: {sum(g == 0 for g in gone)} of {len(gone)}; rows missing in the others: {sorted(g for g in gone if g)}")
    print("sessions of the new shares without a trade:", f"{np.mean([r['volume'] <= 0 for e in E for r in e['new']]):.0%}")
    many = []
    for e in E:
        end = way_out(e)
        inside = [r for r in e["old"] if e["first"] <= r["day"] <= (end["day"] if end else e["last"])]
        many += [f"{e['line']} {y['day']} {f:.4g}" for x, y in zip(inside, inside[1:]) if (f := split([x, y], x["day"], y["day"])) != 1]
    print("splits and groupings between a first session and a sale (shares for one):", ", ".join(many) or "none")
    for late in (False, True):
        T, x = [t for t in (trade(e, wig, late) for e in E) if t], noise(E, wig, late)
        years = collections.Counter(t["in"][:4] for t in T)
        print(f"{'LATE' if late else 'EARLY'}: {len(T)} calls in {len({t['in'][:7] for t in T})} months ({', '.join(f'{y} {n}' for y, n in sorted(years.items()))})")
        print(f"   ordinary share against the market from a purchase to the sale, without its sign: middle {np.median(x):,.0f} bp, root of the mean square {np.sqrt((x ** 2).mean()):,.0f} bp ({len(x)} events)")
    odd = sum(1 for e in E for x, y in zip(e["old"], e["old"][1:]) if e["first"] <= y["day"] <= e["last"] and x["close"] and y["close"] and abs(x["close"] * (1 + y["change"] / 100) / y["close"] - 1) > 0.005)
    print("days inside the events on which the exchange moved the ordinary share's reference price by more than 0.5%:", odd)


def tell(rows: list[dict], label: str, key: str = "net") -> dict:
    s = score(np.array([r[key] for r in rows]), [r["in"][:7] for r in rows])
    print(f"   {label}: {s['n']} calls, {s['mean']:+.0f} bp a call (error {s['se']:.0f}), t {s['t']:+.1f}")
    return s


def read(E: list[dict], wig: dict[str, float], late: bool) -> list[dict]:
    """One version, with everything that is told beside its number."""
    T = [t for t in (trade(e, wig, late) for e in E) if t]
    print("LATE" if late else "EARLY")
    s = tell(T, "THE NUMBER, above the market after costs")
    best = sorted(T, key=lambda t: -t["net"])
    without = float(np.mean([t["net"] for t in best[3:]])) if len(best) > 3 else float("nan")
    print(f"   without the three best {without:+.0f}; middle {np.median([t['net'] for t in T]):+.0f}; above zero {np.mean([t['net'] > 0 for t in T]):.0%}; worst {best[-1]['net']:+.0f}; best {best[0]['net']:+.0f}")
    print("   WORD:", word(s, without))
    for t in T:
        t["cash"], t["swap"], t["own"], t["twice"] = t["got"] - 2 * FEE, t["closed"] - 2 * FEE, t["got"] - t["market"] - t["closed"], t["net"] - 2 * FEE
    J = [t for t in T if t["closed"] == t["closed"]]
    tell(T, "the market not taken off", "cash")
    tell(J, "the gap on the day of purchase less two orders: what a holder of the ordinary share gains by swapping", "swap")
    tell(J, "the ordinary share's own move above the market, purchase to sale", "own")
    tell(T, "costs twice as high", "twice")
    tell(T, "bought at the day's high, sold at the day's low", "worst")
    for w in (3, 5):
        tell([t for t in (trade(e, wig, late, wait=w) for e in E) if t], f"sold {w} sessions later")
    for g in (0.01, 0.05, 0.10):
        tell([t for t in (trade(e, wig, late, gap=g) for e in E) if t], f"bought from {g:.0%} under")
    for a, b in (("1990", "2006"), ("2007", "2008"), ("2009", "2010"), ("2011", "2026")):
        tell([t for t in T if a <= t["in"][:4] <= b], f"bought {a}-{b}")
    return T


def run() -> None:
    want = {f: h for h, f in (x.split() for x in (LANE / "PREREG.sha256").read_text().splitlines())}
    for f, h in (want | json.loads((LANE / "inputs.json").read_text())).items():
        if sha(f) != h:
            sys.exit(f"{f} is not the frozen one")
    (LANE / "results").mkdir(exist_ok=True)
    if (LANE / "results" / "calls.csv").exists():
        sys.exit("already read")
    E, wig = market()
    print(len(E), "events")
    with open(LANE / "results" / "calls.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["version", "line", "signal", "in", "out", "gap_bp", "got_bp", "market_bp", "net_bp", "closed_bp"])
        for late in (False, True):
            for t in read(E, wig, late):
                w.writerow(["late" if late else "early", t["line"], t["signal"], t["in"], t["out"], *(round(x, 1) for x in (10_000 * t["gap"], t["got"], t["market"], t["net"], t["closed"]))])


def freeze() -> None:
    if (LANE / "PREREG.sha256").exists():
        sys.exit("already frozen")
    (LANE / "inputs.json").write_text(json.dumps({f"data/gpw_new_shares/{k}.csv.gz": sha(f"data/gpw_new_shares/{k}.csv.gz") for k in ("new", "ordinary", "index")}, indent=1) + "\n")
    mine = ("experiments/new_shares_v1/PREREG.md", "scripts/run_new_shares.py", "tests/test_new_shares.py", "experiments/new_shares_v1/inputs.json")
    (LANE / "PREREG.sha256").write_text("".join(f"{sha(f)}  {f}\n" for f in mine))


if __name__ == "__main__":
    todo = {"count": count, "freeze": freeze, "run": run}
    fetch(sys.argv[2]) if sys.argv[1] == "fetch" else todo[sys.argv[1]]()
