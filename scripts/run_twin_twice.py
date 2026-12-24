"""R586 `twin_twice_v1` (TWIN8, M614): a rare share bought with cash when it is cheap twice, far under its habit and under the ordinary share of the same company; five whole places.

    python scripts/run_twin_twice.py old             # the exchange's files of 1986 to 1993, kept whole in data/b3_twins/raw/, cut to the lines of shares (private copy)
    python scripts/run_twin_twice.py count           # lines, calls, costs and places filled by year on the shares nobody here has read; no gain
    python scripts/run_twin_twice.py learn           # the rule and its neighbours on the shares already read by R582
    python scripts/run_twin_twice.py worlds 300      # the mark and the power: the shares to be read with the direction of every gap drawn at random
    python scripts/run_twin_twice.py freeze          # fingerprints of the protocol, the code and the data
    python scripts/run_twin_twice.py run             # the read (needs PREREG.sha256, refuses a second time)

Gaps and gains are in basis points (bp). A gain is what the rare share does above the most traded share of the same company, that one taken at the middle of its closing quotes, less the orders. The number
that decides counts all the money of the five places every day, whether a place is out or not. What a command prints is kept in experiments/twin_twice_v1/results/.
"""
from __future__ import annotations

import collections
import contextlib
import copy
import csv
import gzip
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                    # noqa: E402  frozen in R582: the market, the habit, the errors

ROOT = Path(__file__).resolve().parents[1]
LANE = ROOT / "experiments" / "twin_twice_v1"
RAW = B.DATA / "raw"

PLACES, ENTER, FAR, FEE = 5, 800.0, 500.0, 10.0                # places; bp under its habit; most an order may cost; broker 0.07% and exchange 0.03% an order
SMALL, READ = 15_000.0, 100_000.0                              # reais traded a day by the rare class: the smallest taken, and the smallest R582 looked at
WIDE = 1.5                                                     # quotes give a middle when the ask is at most this many times the bid: one step of price at 0.02 real; wider, the bid is a filler
PART = 0.8                                                     # the same 15,000 reais of 1995, in ten-thousandths of what all these shares trade in a day, for the years of the old moneys
OLD, NEW = ("1990-01-02", "1993-12-31"), ("1995-01-03", "2026-09-30")
SPENT = (("1995-01-03", "2002-12-31"), ("2003-01-01", "2007-12-31"), ("2008-01-02", "2019-12-31"), ("2020-01-02", "2026-09-30"))
MARK, LEAST = 1.75, 2.0                                        # errors above zero for PAYS (`worlds`); bp a day of all the money: 0.40 euro a day on 2,000


def old() -> None:
    for y in range(1986, 1994):
        raw, out = RAW / f"COTAHIST_A{y}.ZIP", B.DATA / f"{y}.csv.gz"
        if out.exists() or not raw.exists():
            continue
        with zipfile.ZipFile(raw) as z, z.open(z.namelist()[0]) as fh:
            kept = [r for r in map(B.parse, io.TextIOWrapper(fh, "latin-1")) if r]
        with gzip.GzipFile(out, "wb", mtime=0) as gz, io.TextIOWrapper(gz, "utf-8", newline="") as txt:
            w = csv.writer(txt, lineterminator="\n")
            w.writerow(B.FIELDS)
            w.writerows(kept)
        print(y, len(kept), "lines kept", len({r[0] for r in kept}), "days", flush=True)


def before(first: int = 1989, last: int = 1993) -> list[dict]:
    """The shares of the old moneys, under their codes of the day; value: ten-thousandths of what all of them traded that day."""
    out, total = [], collections.Counter()
    for y in range(first, last + 1):
        with gzip.open(B.DATA / f"{y}.csv.gz", "rt") as fh:
            out += [r for r in csv.DictReader(fh) if B.sound(r["code"], r["kind"])]
    for r in out:
        total[r["date"]] += float(r["value"])
    return [dict(r, value=1e4 * float(r["value"]) / total[r["date"]] if total[r["date"]] else 0.0) for r in out]


class Shares(B.Market):
    """R582's lines (a company, one class against another), with the cost of each share alone: bought at the closing ask, sold at the closing bid, in bp of its worth."""

    def __init__(self, source, worth: float, below: float = float("inf")):
        source, keep = list(source), B.WORTH
        try:
            B.WORTH = worth
            super().__init__(source)
        finally:
            B.WORTH = keep
        at, (T, n) = {d: i for i, d in enumerate(self.days)}, self.gap.shape
        col = {c: k for k, c in enumerate(sorted({c for x in self.lines for c in x}))}
        buy, sell, own, val = *(np.full((T, len(col)), np.nan) for _ in range(3)), np.zeros((T, len(col)))
        for r in source:
            if (k := col.get(r["code"])) is not None:
                i, last, bid, ask = at[r["date"]], float(r["last"]), float(r["bid"]), float(r["ask"])
                w, val[i, k] = B.worth(last, bid, ask), float(r["value"])
                own[i, k] = 1e4 * np.log(w)
                if bid > 0 and ask >= bid:
                    buy[i, k], sell[i, k] = 1e4 * np.log(ask / w), 1e4 * np.log(w / bid)
        near = buy + sell <= 1e4 * np.log(WIDE) + 1e-6
        mid, half = np.where(near, (buy - sell) / 2, 0.0), np.where(near, (buy + sell) / 2, np.nan)
        a, b = ([col[x[u]] for x in self.lines] for u in (0, 1))
        traded = B.back(val) / B.BACKWARD
        self.buy, self.sell = (buy[:, a], buy[:, b]), (sell[:, a], sell[:, b])
        self.mid, self.half = (mid[:, a], mid[:, b]), (half[:, a], half[:, b])              # the middle of its quotes above its worth (nothing without quotes), and half of its spread
        self.own = tuple(B.filled(own)[:, k] for k in (a, b))                                # its last worth, by ratio
        self.usually = tuple(np.column_stack([B.usual(x[:, j]) for j in range(n)]) for x in self.sell)
        self.traded = np.where(self.side > 0, traded[:, a], traded[:, b])
        self.calls = self.fit & (self.traded < below)                                      # line-days on which a place may be opened
        self.shut = np.zeros((T, n), bool)                                                  # line-days that belong to something already looked at


def closed(M: Shares, seen: dict) -> Shares:
    """The same lines, shut from the day a place already looked at was opened to the eve of the day it was sold: what the line gains from one close to the next in between is known."""
    W, day = copy.copy(M), np.array(M.days)
    W.shut = M.shut.copy()
    for j, x in enumerate(M.lines):
        for a, z in seen.get(x, ()):
            W.shut[(day >= a) & (day < z), j] = True
    return W


def hold(M: Shares, start: str, end: str, places: int = PLACES, enter: float = ENTER, delay: int = 1, mult: float = 1.0, fee: float = FEE, which: str = "under", move: float | None = None,
         sized: bool = False, lost: float = FAR, last: bool = False, four: bool = False) -> dict:
    """The rule. At the close of a day, a place without a share takes the rare share that, at the close `delay` days before, stood `enter` bp or more under its habit and under the ordinary one
    (`which`: under, above, all), when both trade and half of the distance pays the closing ask and the usual bid of the way out; the one that leaves the most first, one a company. It is sold at the
    closing bid when the distance is gone, on a day both trade, when its line is shut, or when the two shares have not both traded for sixty days: what it did alone since then counts. move: a place also leaves for a gap wider by `move` times the cost of the
    two orders. sized: only the part CALM / swing of a place goes in. lost: what a share without quotes for sixty days is sold for, under its last worth. leap: gain owed to moves above JUMP in a day. The ordinary share is the yardstick, at the middle of its quotes: its
    last trade can sit at the ask the day a place is opened and at the bid the day it is sold, which nobody gains. last: at its worth, like the rare one. four: it is sold at its bid to buy the rare
    share and bought back at its ask, 500 bp when it has no quotes."""
    F, X = B.filled(M.gap), M.side * M.dist
    G = (F, F) if last else (B.filled(M.gap - M.mid[1]), B.filled(M.gap + M.mid[0]))         # what is held against the middle of the other's quotes: the first class held, the second
    low = {"under": M.side * F < 0, "above": M.side * F >= 0, "all": np.ones(F.shape, bool)}[which]
    a, z = next(i for i, d in enumerate(M.days) if d >= start), sum(d <= end for d in M.days)
    u = lambda s: 0 if s > 0 else 1                                                         # which class of the line is the rare one
    part = lambda t, j: min(1.0, B.CALM / max(M.swing[t, j], 1.0)) if sized else 1.0
    swap = lambda t, j, s: fee + mult * float(np.nan_to_num(M.half[1 - u(s)][t, j], nan=FAR)) if four else 0.0
    gain, gross, out, off, leap, held, trades = *(np.zeros(z) for _ in range(5)), {}, []
    on = np.zeros(z, bool)
    on[max(a, delay):z] = True

    def leave(j: int, t: int, c: float, why: str) -> None:
        h = held.pop(j)
        c += swap(t, j, h["side"])
        gain[t] -= h["part"] * c
        h["path"][-1] -= h["part"] * c
        trades.append({**h, "line": M.lines[j], "to": M.days[t], "net": h["gross"] - h["paid"] - c, "end": why})

    for t in range(max(a, delay), z):
        for j, h in held.items():
            g = h["side"] * (G[u(h["side"])][t, j] - G[u(h["side"])][t - 1, j])
            h["gross"] += g
            gain[t] += h["part"] * g
            h["path"].append(h["part"] * g)
            gross[t] += h["part"] * g
            off[t] += h["part"] * g if M.right[t, j] else 0.0
            leap[t] += h["part"] * g if abs(g) > B.JUMP else 0.0
            out[t] += h["part"]
        if t == z - 1:
            break
        for j in list(held):
            h = held[j]
            c = fee + mult * M.sell[u(h["side"])][t, j]
            h["quiet"] = 0 if not np.isnan(c) else h["quiet"] + 1
            h["alone"] = 0 if not np.isnan(M.gap[t, j]) else h["alone"] + 1
            now = float(np.nan_to_num(c if not np.isnan(c) else fee + mult * M.usually[u(h["side"])][t, j], nan=FAR))
            if M.shut[t, j]:
                leave(j, t, now, "looked at")
            elif h["quiet"] > 60:                                                             # sixty days without two quotes: sold at the last worth, less `lost`
                leave(j, t, lost, "no quotes")
            elif h["alone"] > 60:                                                             # sixty days without a gap of the day: the other share is gone, its last worth stays the yardstick
                x = M.own[u(h["side"])][:, j]
                g = float(x[t] - x[t - h["alone"]])
                h["gross"] += g
                gain[t] += h["part"] * g
                gross[t] += h["part"] * g
                h["path"][-1] += h["part"] * g
                leave(j, t, now, "one share alone")
            elif h["side"] * M.dist[t - delay, j] >= 0 and c <= FAR and h["alone"] == 0:
                leave(j, t, c, "back")
        can = []
        for j in np.where(M.calls[t - delay] & low[t - delay] & (X[t - delay] <= -enter) & ~M.shut[t] & ~np.isnan(M.gap[t]))[0]:
            s = int(M.side[t - delay, j])
            c, o = fee + mult * M.buy[u(s)][t, j], fee + mult * M.usually[u(s)][t, j]
            if c <= FAR and -X[t - delay, j] / 2 > c + o:                                   # false when a quote is missing
                can.append((c + o + X[t - delay, j] / 2, j, c, s))
        for _, j, c, s in sorted(can):
            if j in held or M.firm[j] in {M.firm[k] for k in held}:
                continue
            if len(held) >= places:
                if move is None:
                    break
                old_ = []
                for k, h in held.items():
                    o = fee + mult * M.sell[u(h["side"])][t, k]
                    more = min(h["side"] * M.dist[t - delay, k], 0.0) - X[t - delay, j]
                    if o <= FAR and more > move * (o + c):
                        old_.append((-(more - move * o), k, o))
                if not old_:
                    continue
                _, k, o = min(old_)
                leave(k, t, o, "moved")
            w, c = part(t - delay, j), c + swap(t, j, s)
            held[j] = dict(side=s, since=M.days[t], at=float(X[t - delay, j]), premium=float(s * F[t - delay, j]), part=w, gross=0.0, paid=c, quiet=0, alone=0, first=t, path=[-w * c])
            gain[t] -= w * c
    for j in list(held):
        c = float(np.nan_to_num(fee + mult * M.usually[u(held[j]["side"])][z - 1, j], nan=FAR))
        leave(j, z - 1, c, "still held")
    return dict(days=M.days[:z], gain=gain, gross=gross, out=out, off=off, leap=leap, on=on, trades=trades, places=places)


def money(books: list[dict], what: str = "gain") -> dict:
    """bp a day of all the money, and its error with the quarters of the year as independent pieces."""
    return B.ratio(B.quarters(books, what, places=books[0]["places"]))


def places_out(books: list[dict]) -> dict:
    return B.ratio(B.quarters(books))


def word(s: dict) -> str:
    if s["mean"] - MARK * s["se"] > 0:
        return "PAYS"
    return "DOES NOT PAY" if s["mean"] + MARK * s["se"] < LEAST else "UNDECIDED"


LOOKED = ("experiments/twin_brazil_v1/results/run_trades.csv", "experiments/twin_brazil_v1/results/last_trades.csv", "experiments/twin_brazil_v1/results/learn_trades.csv",
          "experiments/twin_memory_v1/results/run_trades.csv", "experiments/twin_twice_v1/results/learn_seen.csv")


def already() -> dict[tuple[str, str], list[tuple[str, str]]]:
    """Line -> the days, first and last, on which a place sat in it in something already looked at: the lists of R582 and R583, and what `learn` writes."""
    out = collections.defaultdict(list)
    for f in LOOKED:
        with open(ROOT / f) as fh:
            for r in csv.DictReader(fh):
                out[r["first"], r["other"]].append((r["in"], r["out"]))
    return out


def yearly(b: list[dict]) -> dict:
    """The number again, its error with the calendar years, not the quarters, as independent pieces."""
    y = collections.OrderedDict()
    for x in b:
        for d, g in zip(np.array(x["days"])[x["on"]], x["gain"][x["on"]]):
            v = y.setdefault(d[:4], [0.0, 0.0])
            v[0] += g
            v[1] += x["places"]
    return B.ratio(np.array(list(y.values())))


def decide(every: dict, quiet: dict, last: dict) -> str:
    """The word said both with every day and without the days on which a right goes off one of the two shares; PAYS also needs the newest set, alone, one error above zero."""
    w = {word(every), word(quiet)}
    w = w.pop() if len(w) == 1 else "UNDECIDED"
    return "UNDECIDED" if w == "PAYS" and last["t"] < 1 else w


def three(b: list[dict]) -> list[np.ndarray]:
    """Quarters of the money: every day, without the days of a right, the newest set alone."""
    return [B.quarters(x, places=b[0]["places"]) for x in (b, B.less(b, "off"), b[-1:])]


def verdict(b: list[dict]) -> tuple[str, list[dict]]:
    s = [B.ratio(q) for q in three(b)]
    return decide(*s), s


def fresh() -> list[tuple[Shares, tuple[str, str]]]:
    """The shares nobody here has read: every line of 1990 to 1993, then the lines whose rare class trades less than R582 asked for, shut while a place already looked at sat in them."""
    return [(Shares(before(), PART), OLD), (closed(Shares((r for r in B.rows(1994, 2026) if r["date"] <= NEW[1]), SMALL, READ), already()), NEW)]


def spent() -> list[tuple[Shares, tuple[str, str]]]:
    M = Shares((r for r in B.rows(1994, 2026) if r["date"] <= NEW[1]), READ)
    return [(M, q) for q in SPENT]


def books(them, **kw) -> list[dict]:
    return [hold(M, *q, **kw) for M, q in them]


def count() -> None:
    print("year | lines that may be chosen on some day | line-days | rare class quoted | cost of an order for it, middle | line-days 800 bp under the habit | and under the ordinary share | half of it pays the two orders | in lines")
    for M, (a, z) in fresh():
        i = np.where(M.side > 0, M.buy[0], M.buy[1]) + FEE
        o = np.where(M.side > 0, M.usually[0], M.usually[1]) + FEE
        X, low = M.side * M.dist, M.side * B.filled(M.gap) < 0
        for y in sorted(set(M.year[[a <= d <= z for d in M.days]])):
            m = (M.year == y)[:, None] & M.calls & ~M.shut
            far = m & (X <= -ENTER)
            pays = far & low & (i <= FAR) & (-X / 2 > i + o)
            print(y, "|", int(m.any(axis=0).sum()), "|", int(m.sum()), "|", f"{(m & ~np.isnan(i)).sum() / max(m.sum(), 1):.2f}", "|", round(float(np.nanmedian(np.where(m, i, np.nan)))) if (m & ~np.isnan(i)).any() else "-", "|",
                  int(far.sum()), "|", int((far & low).sum()), "|", int(pays.sum()), "|", int(pays.any(axis=0).sum()))
        b = hold(M, a, z)
        out = collections.defaultdict(list)
        for d, x, on in zip(b["days"], b["out"], b["on"]):
            if on:
                out[d[:4]].append(x)
        ends = [(M.days.index(d), M.lines.index(q["line"]), int(q["side"] > 0)) for q in b["trades"] for d in (q["since"], q["to"])]
        w = np.array([M.half[o][t, j] for t, j, o in ends])
        print(f"the ordinary share on the days a place is opened or sold: a middle of its quotes in {np.mean(~np.isnan(w)):.0%}, half of its spread {np.nanmedian(w):.0f} bp in the middle, above 500 bp in {np.mean(np.nan_to_num(w) > 500):.0%}")
        print("places filled, average of the year:", {y: round(float(np.mean(v)), 1) for y, v in out.items()}, "| of all days:", round(float(b["out"][b["on"]].mean()), 2), "| places opened:", len(b["trades"]), "| companies:",
              len({q["line"][0][:4] for q in b["trades"]}), "| ends:", dict(collections.Counter(q["end"] for q in b["trades"])), "| line-days that may be chosen:", int(M.calls[[a <= d <= z for d in M.days]].sum()),
              "of them shut:", int((M.calls & M.shut)[[a <= d <= z for d in M.days]].sum()))
        step = np.abs(np.diff(B.filled(M.gap), axis=0))
        big = step[(M.calls & ~M.shut)[1:] & (step > B.JUMP)]
        print(f"moves of a gap above {B.JUMP:.0f} bp in a day, size only: {len(big)}, above 6,000 bp: {int((big > 6000).sum())}; largest {np.sort(big)[-5:].round()}")


def line(key: str, s: dict, more: str = "") -> dict:
    print(f"{key:78s} {B.say(s)}{more}", flush=True)
    return s


NEAR = (("every rare share 800 bp under its habit, under the ordinary one or not", dict(which="all")), ("only those that stand above the ordinary one", dict(which="above")),
        ("a place leaves for a gap wider by 2.5 times the cost of the move", dict(move=2.5)), ("places cut by the swing", dict(sized=True)), ("three places", dict(places=3)), ("ten places", dict(places=10)),
        ("in at 600 bp", dict(enter=600.0)), ("in at 1,200 bp", dict(enter=1200.0)), ("two days late", dict(delay=2)), ("five days late", dict(delay=5)), ("costs of the quotes x2", dict(mult=2.0)), ("costs of the quotes x3", dict(mult=3.0)),
        ("shares without quotes for sixty days sold 5,000 bp under their last worth", dict(lost=5000.0)), ("the same, 10,000 bp under", dict(lost=10000.0)),
        ("the ordinary share at its last trade, not at the middle of its quotes", dict(last=True)), ("four orders: the ordinary share sold for each purchase, bought back after", dict(four=True)))


def reads(them, name: str) -> dict:
    """The deciding number first, saved at once; then what is read beside it, without a word."""
    out: dict = {}
    b = books(them)
    out["word"], s = verdict(b)
    out["all the money"], out["no right"], out["newest set alone"] = s
    line("1. FIVE WHOLE PLACES, net, bp a day of all the money", s[0], f" | {s[0]['quarters']} quarters, alone {word(s[0])} -> {out['word']}")
    line("   without the days on which a right goes off one of the two shares", s[1], f" -> {word(s[1])}")
    save(dict(out, list=[]), name)
    for (M, q), x in zip(them, b):
        line(f"   {q[0][:4]} to {q[1][:4]}", money([x]), f" | places out {x['out'][x['on']].mean() / x['places']:.0%}, {len(x['trades'])} opened, {len({t['line'][0][:4] for t in x['trades']})} companies")
    line("   with the years as independent pieces", yearly(b))
    line("   a whole place out", places_out(b))
    line("   before costs", money(b, "gross"))
    wild = np.concatenate([x["leap"][x["leap"] != 0] for x in b])
    line(f"   without the moves of a gap above {B.JUMP:.0f} bp in one day", money(B.less(b, "leap")), f" | {len(wild)} days with one, {wild.sum():+.0f} bp of a place in all")
    years = collections.OrderedDict()
    for k, x in enumerate(b):
        for y in sorted({d[:4] for d, o in zip(x["days"], x["on"]) if o}):
            years[y] = dict(x, on=x["on"] & np.array([d[:4] == y for d in x["days"]]))
    out["by year"] = {y: round(float(x["gain"][x["on"]].sum() / x["places"] / x["on"].sum()), 1) for y, x in years.items()}
    print("   by year, bp a day of all the money:", out["by year"])
    best = max(years, key=lambda y: years[y]["gain"][years[y]["on"]].sum())
    line(f"   without its best year, {best}", money([x for y, x in years.items() if y != best]))
    trades = [dict(q, book=k) for k, x in enumerate(b) for q in x["trades"]]
    firm = collections.Counter()
    for q in trades:
        firm[q["book"], q["line"][0][:4]] += q["net"] * q["part"]
    top = firm.most_common(1)[0]
    line(f"   without its best company, {top[0][1]} ({top[1]:+.0f} of {sum(firm.values()):+.0f} bp of a place)", money([hold(without(M, top[0][1]) if k == top[0][0] else M, *q) for k, (M, q) in enumerate(them)]))
    still = [average(M, x) for (M, _), x in zip(them, b)]
    line("   the average rare share that may be chosen, before costs, a place held in it", B.ratio(B.quarters([dict(x, gain=m[:len(x["days"])], out=np.ones(len(x["days"]))) for x, m in zip(b, still)])))
    line("   the rule less that average on the same days, before costs, a place out", B.ratio(B.quarters([dict(x, gain=x["gross"] - x["out"] * m[:len(x["days"])]) for x, m in zip(b, still)])))
    calm = [average(M, x, B.JUMP) for (M, _), x in zip(them, b)]
    line(f"   the same, moves above {B.JUMP:.0f} bp left out of the rule and of the average", B.ratio(B.quarters([dict(x, gain=x["gross"] - x["leap"] - x["out"] * m[:len(x["days"])]) for x, m in zip(b, calm)])))
    g = np.array([q["net"] for q in trades])
    held = np.array([them[q["book"]][0].days.index(q["to"]) - them[q["book"]][0].days.index(q["since"]) for q in trades])
    out["trades"] = dict(n=len(g), mean=float(g.mean()), median=float(np.median(g)), winners=float((g > 0).mean()), days=float(np.median(held)), skew=float(((g - g.mean()) ** 3).mean() / g.std() ** 3), best_ten=float(np.sort(g)[-10:].sum() / g.sum()))
    print("   trades:", {k: round(v, 2) for k, v in out["trades"].items()}, "| ends, with the sum of what they made:", {e: (sum(q["end"] == e for q in trades), round(sum(q["net"] for q in trades if q["end"] == e))) for e in ("back", "looked at", "still held", "no quotes", "one share alone")})
    for q in sorted(trades, key=lambda q: -q["net"])[:6] + sorted(trades, key=lambda q: q["net"])[:6]:
        print(f"      {q['line'][0]}/{q['line'][1]} {'first' if q['side'] > 0 else 'second'} class, {q['since']} to {q['to']}, {q['at']:+.0f} bp from its habit, {q['premium']:+.0f} against the ordinary one: net {q['net']:+.0f} ({q['end']})")
    print("2. Beside it, all the money, same shares")
    open_ = [(copy.copy(M), q) for M, q in them]
    for M, _ in open_:
        M.shut = np.zeros_like(M.shut)
    if name == "run":
        out["as run"] = line("   the rule as someone would have run it, days already looked at included", money(books(open_)), " | not a test")
    sat = [q for x in b for q in x["trades"]]
    for lab, kw in NEAR:
        x = books(them, **kw)
        sat += [q for v in x for q in v["trades"]]
        out[lab] = line("   " + lab, money(x), f" | {', '.join(f'{B.say(money([v]))}' for v in x)}" if len(x) == 2 else f" | {sum(len(v['trades']) for v in x)} opened")
    if name == "learn":
        sat += [q for v in books(them, places=10 ** 6, enter=600.0, which="all") for q in v["trades"]]     # wider than any version looked at in scratch: each call of 600 bp or more in a place of its own
        seen, f = {(*q["line"], q["since"], q["to"]) for q in sat}, LANE / "results" / "learn_seen.csv"
        if f.exists():                                                                       # what an earlier version printed stays seen
            seen |= {tuple(r) for r in csv.reader(f.read_text().splitlines()[1:])}
        with open(f, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["first", "other", "in", "out"])
            w.writerows(sorted(seen))
    x = np.concatenate([q["gain"][q["on"]] / q["places"] for q in b])
    fall = np.cumsum(x) - np.maximum.accumulate(np.cumsum(x))
    print(f"   deepest fall against the ordinary shares: {fall.min():.0f} bp of all the money")
    out["list"] = [(q["since"], q["to"], q["line"][0], q["line"][1], q["side"], round(q["at"]), round(q["premium"]), round(q["gross"], 1), round(q["net"], 1), q["end"]) for q in sorted(trades, key=lambda q: q["since"])]
    return out


def average(M: Shares, x: dict, most: float = float("inf")) -> np.ndarray:
    """What the rare shares that may be chosen gain in a day over the middle of the ordinary ones' quotes, on average, before costs: from the close before to the day's, known the day before; moves above
    `most` left out."""
    step = [np.vstack([np.zeros((1, x.shape[1])), np.diff(B.filled(x), axis=0)]) for x in (M.gap - M.mid[1], M.gap + M.mid[0])]
    side = np.vstack([np.zeros((1, M.gap.shape[1])), M.side[:-1]])
    step = np.where(side > 0, *step)
    ok = np.vstack([np.zeros((1, M.gap.shape[1]), bool), (M.calls & ~M.shut)[:-1]]) & ~(np.abs(step) > most)
    n = ok.sum(axis=1)
    return np.where(n > 0, np.where(ok, side * np.nan_to_num(step), 0.0).sum(axis=1) / np.maximum(n, 1), 0.0)


def without(M: Shares, firm: str) -> Shares:
    W = copy.copy(M)
    W.calls = M.calls & (M.firm != firm)
    return W


HERE: list | None = None                                        # what the worlds are drawn from, shared with the child processes


def turned(M: Shares, rng: np.random.Generator, back: float, each: bool) -> Shares:
    """R582's made-up gaps, each starting where the real one does: the side of the ordinary share it stands on is part of the rule."""
    W = B.turned(M, rng, back, each)
    W.gap = W.gap + np.array([v[~np.isnan(v)][0] for v in M.gap.T])
    W.mid, W.own = (tuple(np.zeros_like(x) for x in M.mid) for _ in range(2))               # the real middles and worths go with the real moves
    return W


def one_world(a: tuple) -> tuple:
    back, each, seed = a
    rng = np.random.default_rng(20_000 + seed)
    x = [hold(turned(M, rng, back, each), *q) for M, q in HERE]
    return three(x), sum(len(b["trades"]) for b in x), [float(b["out"][b["on"]].mean()) for b in x]


def worlds(n: int) -> None:
    """The mark, from worlds where nothing comes back; the power, from worlds where a share of the distance does."""
    global HERE
    from concurrent.futures import ProcessPoolExecutor
    HERE = fresh()
    plan = [(0.0, False, n), (0.0, True, n), (0.0025, False, n // 3), (0.005, False, n // 3), (0.0075, False, n // 3)]
    with ProcessPoolExecutor(3) as ex:
        every = list(ex.map(one_world, [(b, e, k) for b, e, m in plan for k in range(m)], chunksize=4))
    for back, each, m in plan:
        got, every = every[:m], every[m:]
        r = [[B.ratio(q) for q in g[0]] for g in got]
        net = np.mean([[y["mean"] for y in x] for x in r], axis=0)
        said = [decide(*x) for x in r]
        print(f"{'nothing comes back' if not back else f'{back:.2%} of the distance comes back a day'}{', one draw a line' if each else ''}: {m} worlds, {np.mean([g[1] for g in got]):.0f} places opened, filled {np.mean([g[2] for g in got], axis=0).round(2)}; bp a day of all the money: "
              f"net {net[0]:+.2f}, spread {np.std([x[0]['mean'] for x in r], ddof=1):.2f}, error given {np.mean([x[0]['se'] for x in r]):.2f}; newest set alone {net[2]:+.2f}, spread {np.std([x[2]['mean'] for x in r], ddof=1):.2f}; "
              + ", ".join(f"{w} {np.mean([x == w for x in said]):.0%}" for w in ("PAYS", "UNDECIDED", "DOES NOT PAY")) + f"; above zero {np.mean([x[0]['mean'] > 0 for x in r]):.0%}", flush=True)
        if not back:                                                                       # moved to a net gain of exactly zero, the hardest case that is not a gain
            z = [[B.ratio(np.column_stack([q[:, 0] - k * q[:, 1], q[:, 1]])) for q, k in zip(g[0], net)] for g in got]
            print(f"   moved to a net gain of zero: mark for 5% of false alarms {np.percentile([x[0]['t'] for x in z], 95):.2f}, false alarms at {MARK}: the first number alone {np.mean([x[0]['t'] > MARK for x in z]):.1%}, the word {np.mean([decide(*x) == 'PAYS' for x in z]):.1%}")


def save(out: dict, name: str) -> None:
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    with open(LANE / "results" / f"{name}_trades.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["in", "out", "first", "other", "side", "distance_bp", "premium_bp", "gross_bp", "net_bp", "end"])
        w.writerows(out.pop("list"))
    (LANE / "results" / f"{name}.json").write_text(json.dumps(out, indent=1) + "\n")


def freeze() -> None:
    if (LANE / "PREREG.sha256").exists():
        sys.exit("already frozen")
    files = [f"data/b3_twins/{y}.csv.gz" for y in range(1989, 2027)]
    (LANE / "inputs.json").write_text(json.dumps({f: B.sha(f) for f in files}, indent=1) + "\n")
    mine = ("experiments/twin_twice_v1/PREREG.md", "scripts/run_twin_twice.py", "tests/test_twin_twice.py", "scripts/run_twin_brazil.py", "scripts/run_twin_shares.py", "experiments/twin_brazil_v1/old_codes.csv",
            *LOOKED, "experiments/twin_twice_v1/inputs.json")
    (LANE / "PREREG.sha256").write_text("".join(f"{B.sha(f)}  {f}\n" for f in mine))


def told(name: str, work) -> None:
    """Runs `work` and keeps what it prints, as it comes, in results/."""
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    screen = sys.stdout

    class Both:
        def write(self, x):
            screen.write(x), fh.write(x), fh.flush()

        def flush(self):
            screen.flush()

    with open(LANE / "results" / f"{name}.txt", "w") as fh, contextlib.redirect_stdout(Both()):
        work()


def run() -> None:
    want = {f: h for h, f in (x.split() for x in (LANE / "PREREG.sha256").read_text().splitlines())}
    for f, h in (want | json.loads((LANE / "inputs.json").read_text())).items():
        if B.sha(f) != h:
            sys.exit(f"{f} is not the frozen one")
    if any((LANE / "results" / f"run.{x}").exists() for x in ("txt", "json")):
        sys.exit("already read once")
    told("run", lambda: save(reads(fresh(), "run"), "run"))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "worlds":
        told(what, lambda: worlds(int(sys.argv[2])))
    elif what == "count":
        told(what, count)
    elif what == "learn":
        told(what, lambda: save(reads(spent(), what), what))
    elif what in ("old", "freeze", "run"):
        {"old": old, "freeze": freeze, "run": run}[what]()
    else:
        sys.exit(__doc__)
