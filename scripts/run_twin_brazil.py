"""R582 `twin_brazil_v1` (TWIN2, M610): the rare share of a company bought in place of the ordinary one, only when it is far under its habit, at the exchange's own bid and ask.

    python scripts/run_twin_brazil.py fetch 2003 2007      # yearly files of the Brazilian exchange, only the lines of shares kept, into data/b3_twins/ (private copy)
    python scripts/run_twin_brazil.py names                # the exchange changed all its codes on 16 March 1998: old and new ones linked by the ISIN of each share, into old_codes.csv
    python scripts/run_twin_brazil.py count                # lines, days, quotes, costs, calls and the size of the largest moves by year; no gain
    python scripts/run_twin_brazil.py learn                # the rule on the learning years, 2003 to 2007
    python scripts/run_twin_brazil.py worlds 300           # the marks and the power: the years to be read with the direction of every gap drawn at random
    python scripts/run_twin_brazil.py freeze               # fingerprints of the protocol, the code and the data
    python scripts/run_twin_brazil.py run                  # the first look, 1995-2002 and 2008-2019 (needs PREREG.sha256, refuses a second time)
    python scripts/run_twin_brazil.py last                 # the last look, 2020-01 to 2026-09 added; only if the first one left the word UNDECIDED

Prices are per share, in the money of the day. Gaps and gains are in basis points (bp) of the money in a place; a gain is what the place earns above the most traded share of the same company,
which its holder would own otherwise. What a command prints is kept in experiments/twin_brazil_v1/results/.
"""
from __future__ import annotations

import collections
import contextlib
import copy
import csv
import gzip
import hashlib
import io
import itertools
import json
import ssl
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_shares as R                                    # noqa: E402  the habit of a gap, as in R581

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "b3_twins"
LANE = ROOT / "experiments" / "twin_brazil_v1"
SITE = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{}.ZIP"
FIELDS = ("date", "code", "bdi", "kind", "last", "bid", "ask", "trades", "value", "issue")
SKIP = ("PETR",)                                               # Petrobras was in R581's list
CLASS = {"3": "ON", "4": "PN", "5": "PNA", "6": "PNB", "7": "PNC", "8": "PND"}      # what the last digit of a code stands for
NEW = "1998-03-16"                                             # first day of the codes in use today

ENTER, FAR, PLACES, FEE = 800.0, 500.0, 5, 10.0                # bp under its habit; most a change may cost; places; two orders of 1 euro on 2,000
SMOOTH, FIRST, WINDOWS = R.SMOOTH, R.FIRST, R.WINDOWS          # 5 closes, 112 closes, 125/250/500 closes: R581's
BACKWARD, OFTEN, WORTH, STALE = 125, 63, 100_000.0, 10         # days looked back; days traded among them; reais traded a day; age of a distance
CALM, MOVE, PAST = 300.0, 20, 230                              # a place goes in whole when its gap moves by 300 bp or less in 20 closes (last 230 such moves), and for the part 300 / swing when it moves more
LEARN = (("2003-01-01", "2007-12-31"),)
JUMP = 1500.0                                                  # a move of a gap in one day read apart
FIRST_LOOK = (("1995-01-03", "2002-12-31"), ("2008-01-02", "2019-12-31"))
LAST_LOOK = (("1995-01-03", "2002-12-31"), ("2008-01-02", "2026-09-30"))
MARKS = (2.10, 1.85)                                           # errors above zero at the first look and at the last: 5% of false alarms for the two together (`worlds`)
LEAST = 1.0                                                    # bp a day of a whole place: 0.20 euro a day on 2,000


def parse(line: str) -> tuple | None:
    """One line of the exchange's file (layout of 2017-04-17): shares of the cash market with a five-letter code ending in 3 (votes) or 4 to 8 (preference classes)."""
    if line[0:2] != "01" or line[24:27] != "010":
        return None
    code = line[12:24].strip()
    if len(code) != 5 or code[4] not in "345678":
        return None
    per = float(line[210:217]) or 1.0                                    # quoted for one share or for a thousand
    money = lambda a, b: int(line[a:b]) / 100.0
    price = lambda a, b: repr(round(money(a, b) / per, 8))
    return (f"{line[2:6]}-{line[6:8]}-{line[8:10]}", code, line[10:12].strip(), " ".join(line[39:49].split()), price(108, 121), price(121, 134), price(134, 147),
            int(line[147:152]), money(170, 188), int(line[242:245] or 0))


def site(y: int):
    """The lines of one yearly file, from the exchange's site."""
    ctx = ssl.create_default_context()
    if Path("/root/.ccr/ca-bundle.crt").exists():
        ctx.load_verify_locations("/root/.ccr/ca-bundle.crt")
    req = urllib.request.Request(SITE.format(y), headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-reader"})
    with urllib.request.urlopen(req, timeout=120, context=ctx) as r:
        raw = r.read()
    print(y, f"{len(raw) / 1e6:.1f} MB read", flush=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open(z.namelist()[0]) as fh:
        yield from io.TextIOWrapper(fh, "latin-1")


def fetch(first: int, last: int) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    for y in range(first, last + 1):
        out = DATA / f"{y}.csv.gz"
        if out.exists():
            continue
        kept = [r for r in map(parse, site(y)) if r and r[0] <= LAST_LOOK[-1][1]]             # nothing after September 2026 is written
        with gzip.GzipFile(out, "wb", mtime=0) as gz, io.TextIOWrapper(gz, "utf-8", newline="") as txt:
            w = csv.writer(txt, lineterminator="\n")
            w.writerow(FIELDS)
            w.writerows(kept)
        time.sleep(45)                                                                       # the site refuses a faster reader


def sound(code: str, kind: str) -> bool:
    """Is it the class its digit stands for? Before March 1998 the digits 5 to 8 also named receipts, warrants and rights."""
    return kind.replace("*", " ").split()[:1] == [CLASS[code[4]]]


def link(seen) -> dict[str, str]:
    """From (day, code, kind, ISIN): the four letters used before NEW, and those used since by the shares with the same ISIN."""
    old, new, out = {}, {}, {}
    for d, code, kind, isin in seen:
        if sound(code, kind):
            (old if d < NEW else new)[isin] = code
    for i in old.keys() & new.keys():
        a, b = old[i], new[i]
        if a[4] != b[4] or out.setdefault(a[:4], b[:4]) != b[:4]:
            raise ValueError(f"{a} and {b}: not one to one")
    if len(set(out.values())) != len(out):
        raise ValueError("two old codes for a new one")
    return out


def names() -> None:
    rows98 = ((r[0], r[1], r[3], line[230:242].strip()) for line in site(1998) if (r := parse(line)))
    with open(LANE / "old_codes.csv", "w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(sorted(link(rows98).items()))


def worth(last: float, bid: float, ask: float) -> float:
    """What a share is worth at the close: its last trade, moved to the closest closing quote when it lies outside them (a bid of 0.01 is a filler)."""
    v = max(last, bid) if bid > 0 else last
    return min(v, ask) if ask > 0 and ask >= bid else v


def rows(first: int, last: int):
    """The shares of those years, under the codes in use today."""
    with open(LANE / "old_codes.csv") as fh:
        new = dict(csv.reader(fh))
    for y in range(first, last + 1):
        with gzip.open(DATA / f"{y}.csv.gz", "rt") as fh:
            for r in csv.DictReader(fh):
                if sound(r["code"], r["kind"]):
                    r["code"] = new.get(r["code"][:4], r["code"][:4]) + r["code"][4]
                    yield r


def back(x: np.ndarray) -> np.ndarray:
    """Sum over the last BACKWARD days, today included."""
    s = np.cumsum(x, axis=0)
    return s - np.vstack([np.zeros((min(BACKWARD, len(x)), x.shape[1])), s[:-BACKWARD]])[:len(x)]


class Market:
    """Lines (a company, one class against another) by day: gap of the two worths, cost of a change at the closing quotes, which class is the rare one."""

    def __init__(self, source):
        by: dict[str, dict] = collections.defaultdict(dict)
        for r in source:
            if r["code"][:4] not in SKIP:
                by[r["code"]][r["date"]] = (float(r["last"]), float(r["bid"]), float(r["ask"]), float(r["value"]), int(r["issue"]))
        self.days = sorted({d for q in by.values() for d in q})
        n = collections.Counter(c[:4] for c in by)
        at, T, codes = {d: i for i, d in enumerate(self.days)}, len(self.days), sorted(c for c in by if n[c[:4]] > 1)
        w, sell, buy = (np.full((T, len(codes)), np.nan) for _ in range(3))                  # worth; bp lost when sold at the bid, bought at the ask
        val, tag = np.zeros((T, len(codes))), np.full((T, len(codes)), -1)
        for k, c in enumerate(codes):
            for d, (last, bid, ask, value, issue) in by[c].items():
                i = at[d]
                w[i, k], val[i, k], tag[i, k] = worth(last, bid, ask), value, issue
                if bid > 0 and ask >= bid:
                    sell[i, k], buy[i, k] = 1e4 * np.log(w[i, k] / bid), 1e4 * np.log(ask / w[i, k])
        traded, seen = back(val) / BACKWARD, back((val > 0).astype(float))
        roots = collections.defaultdict(list)
        for k, c in enumerate(codes):
            roots[c[:4]].append(k)
        two = [(a, b) for ks in roots.values() for a, b in itertools.combinations(ks, 2)]
        self.lines, self.firm = [(codes[a], codes[b]) for a, b in two], np.array([codes[a][:4] for a, _ in two])
        n = len(two)
        self.gap, self.to_a, self.to_b = (np.full((T, n), np.nan) for _ in range(3))           # cost of a change to the first class, to the other one
        self.side, self.fit, self.right = np.zeros((T, n), int), np.zeros((T, n), bool), np.zeros((T, n), bool)
        for j, (a, b) in enumerate(two):
            ks = roots[codes[a][:4]]
            top = np.array(ks)[np.argmax(traded[:, ks], axis=1)]                             # the company's most traded class of the last 125 days
            self.gap[:, j] = 1e4 * np.log(w[:, a] / w[:, b])
            self.side[:, j] = np.where(top == b, 1, np.where(top == a, -1, 0))               # +1: the first class is the rare one; 0: neither is the most traded
            self.to_a[:, j], self.to_b[:, j] = buy[:, a] + sell[:, b], sell[:, a] + buy[:, b]
            for side, rare, plain in ((1, a, b), (-1, b, a)):
                m = self.side[:, j] == side
                self.fit[m, j] = ((traded[:, rare] >= WORTH) & (seen[:, rare] >= OFTEN) & (seen[:, plain] >= OFTEN))[m]
            both = np.where(~np.isnan(self.gap[:, j]))[0]
            for k in (a, b):                                                                 # a right goes off one of the two classes: the gap moves on the next day on which both trade
                i = np.where(tag[:, k] >= 0)[0]
                m = np.searchsorted(both, i[1:][np.diff(tag[i, k]) != 0])
                self.right[both[m[m < len(both)]], j] = True
        keep = self.fit.any(axis=0)
        if keep.any():                                                                        # a line that never fits is never looked at again
            self.lines, self.firm, n = [x for x, k in zip(self.lines, keep) if k], self.firm[keep], int(keep.sum())
            for x in ("gap", "to_a", "to_b", "side", "fit", "right"):
                setattr(self, x, getattr(self, x)[:, keep])
        self.learn()
        self.usual_a, self.usual_b = (np.column_stack([usual(x[:, j]) for j in range(n)]) for x in (self.to_a, self.to_b))
        self.year = np.array([d[:4] for d in self.days])

    def learn(self) -> None:
        """What the gaps teach, day by day: distance from the habit and swing."""
        n = self.gap.shape[1]
        self.dist, self.swing = (kept(np.column_stack([f(self.gap[:, j]) for j in range(n)])) for f in (distance, swing))


def kept(X: np.ndarray, stale: int = STALE) -> np.ndarray:
    """The last value known, for `stale` days at most."""
    now = np.arange(len(X))[:, None]
    then = np.maximum.accumulate(np.where(np.isnan(X), 0, now), axis=0)
    return np.where(now - then <= stale, np.take_along_axis(X, then, axis=0), np.nan)


def filled(X: np.ndarray) -> np.ndarray:
    """The last value known, however old."""
    return kept(X, len(X))


def swing(v: np.ndarray, smooth: int = SMOOTH) -> np.ndarray:
    """Usual size (root of the mean square) of a move of MOVE closes of the gap, median of the last closes, over the last PAST such moves; known at each close, not before 40 moves."""
    out, at = np.full(len(v), np.nan), np.where(~np.isnan(v))[0]
    if len(at) < smooth + MOVE + 39:
        return out
    m = np.median(np.lib.stride_tricks.sliding_window_view(v[at], smooth), axis=1)
    c = np.concatenate([[0.0], np.cumsum((m[MOVE:] - m[:-MOVE]) ** 2)])
    j = np.arange(40, len(c))                                                              # moves known
    out[at[j + smooth + MOVE - 2]] = np.sqrt((c[j] - c[np.maximum(0, j - PAST)]) / np.minimum(j, PAST))
    return out


def distance(v: np.ndarray, windows=WINDOWS, smooth: int = SMOOTH, first: int = FIRST) -> np.ndarray:
    """R581's distance with no split known: median of the last closes less the mean of its moving means."""
    out, at = np.full(len(v), np.nan), np.where(~np.isnan(v))[0]
    if len(at) < max(first, smooth):
        return out
    m = np.median(np.lib.stride_tricks.sliding_window_view(v[at], smooth), axis=1)
    c = np.concatenate([[0.0], np.cumsum(m)])
    i = np.arange(max(first, smooth) - 1, len(at))
    j = i - smooth + 2                                                                     # medians known at i
    out[at[i]] = m[j - 1] - np.mean([(c[j] - c[np.maximum(0, j - w)]) / np.minimum(j, w) for w in windows], axis=0)
    return out


def usual(cost: np.ndarray) -> np.ndarray:
    """Middle cost of the last BACKWARD days with two quotes, today's left out, kept from one day to the next."""
    out, at = np.full(len(cost), np.nan), np.where(~np.isnan(cost))[0]
    for k in range(20, len(at)):
        out[at[k]:] = np.median(cost[at[max(0, k - BACKWARD):k]])
    return out


def play(M: Market, start: str, end: str, places: int | None = None, sized: bool = True, enter: float = ENTER, delay: int = 1, mult: float = 1.0, fee: float = FEE,
         dist: np.ndarray | None = None) -> dict:
    """The rule. A place sits in the most traded class. When the rare one stood `enter` bp or more under its habit at the close `delay` days before, and half of that pays the way in at
    today's closing quotes and the usual way back, the part CALM / swing of the place goes there; it comes back when the distance is gone. By day: gain above the class it left, and
    parts out in rare classes, in places, summed over them; off and leap: what the gain owes to days on which a dividend or another right goes off one of the two classes, and to moves above
    JUMP. places=None: every call has its own. The fee is paid in euros: the same for a small part as for a whole place.
    """
    D, F, most = M.dist if dist is None else dist, filled(M.gap), places or len(M.lines)
    a, z = next(i for i, d in enumerate(M.days) if d >= start), sum(d <= end for d in M.days)
    part = lambda t, j: min(1.0, CALM / max(M.swing[t, j], 1.0)) if sized else 1.0
    cost = lambda t, j, s, way, w: fee / w + mult * (way[0] if s > 0 else way[1])[t, j]        # bp of the part; way: (to the first class, to the other) when the first is the one gone to
    into, home, usually = (M.to_a, M.to_b), (M.to_b, M.to_a), (M.usual_b, M.usual_a)
    gain, gross, out, off, leap, held, trades = *(np.zeros(z) for _ in range(5)), {}, []
    X, call = np.full(M.gap.shape, np.nan), np.zeros(M.gap.shape, bool)
    X[delay:] = M.side[:len(D) - delay] * D[:len(D) - delay]
    call[delay:] = M.fit[:len(D) - delay] & (X[delay:] <= -enter)
    some = call.any(axis=1)
    for t in range(max(a, delay), z - 1):
        for j in list(held):
            h = held[j]
            c = cost(t, j, h["side"], home, h["part"])
            h["quiet"] = 0 if not np.isnan(c) else h["quiet"] + 1
            gone = h["quiet"] > 60                                                             # sixty days without two quotes: closed at the last worth, less FAR
            if gone or (h["side"] * D[t - delay, j] >= 0 and c <= FAR):
                c = FAR if gone else c
                gain[t - 1] -= h["part"] * c                                                   # the last day it was out
                trades.append({**h, "line": M.lines[j], "to": M.days[t], "net": h["gross"] - h["paid"] - c, "end": "no quotes" if gone else "back"})
                del held[j]
        can = []
        for j in np.where(call[t])[0] if some[t] else ():
            s, w = int(M.side[t - delay, j]), part(t - delay, j)
            c, u = cost(t, j, s, into, w), cost(t, j, s, usually, w)
            if j not in held and c <= FAR and -X[t, j] / 2 > c + u:                             # false when a quote is missing
                can.append((c + u + X[t, j] / 2, j, c, s, w))
        for _, j, c, s, w in sorted(can):
            if len(held) < most and M.firm[j] not in {M.firm[k] for k in held}:
                held[j] = dict(side=s, since=M.days[t], at=float(X[t, j]), part=w, gross=0.0, paid=c, quiet=0)
                gain[t] -= w * c
        for j, h in held.items():
            g = h["side"] * (F[t + 1, j] - F[t, j])
            h["gross"] += g
            gain[t] += h["part"] * g
            gross[t] += h["part"] * g
            off[t] += h["part"] * g if M.right[t + 1, j] else 0.0
            leap[t] += h["part"] * g if abs(g) > JUMP else 0.0
            out[t] += h["part"]
    for j, h in held.items():
        c = float(np.nan_to_num(cost(z - 1, j, h["side"], usually, h["part"]), nan=FAR))
        gain[z - 2] -= h["part"] * c
        trades.append({**h, "line": M.lines[j], "to": M.days[z - 1], "net": h["gross"] - h["paid"] - c, "end": "still held"})
    on = np.zeros(z, bool)
    on[max(a, delay):z - 1] = True
    return dict(days=M.days[:z], gain=gain, gross=gross, out=out, off=off, leap=leap, on=on, trades=trades)


def average(M: Market) -> np.ndarray:
    """What the rare classes that fit gain in a day over the most traded ones, on average, before costs: the holder who sits in all of them and never moves. Zero on a day without any."""
    step = np.vstack([np.diff(filled(M.gap), axis=0), np.zeros((1, M.gap.shape[1]))])
    n = M.fit.sum(axis=1)
    return np.where(n > 0, np.where(M.fit, M.side * np.nan_to_num(step), 0.0).sum(axis=1) / np.maximum(n, 1), 0.0)


def quarters(books: list[dict], what: str = "gain", places: int = 0) -> np.ndarray:
    """One row a quarter of the year in which a place was out: gain, and whole places out times days. places: the money of that many places counts every day, out or not."""
    q: dict[tuple, list[float]] = collections.OrderedDict()
    for b in books:
        for t in np.where(b["on"])[0]:
            v = q.setdefault((b["days"][t][:4], (int(b["days"][t][5:7]) - 1) // 3), [0.0, 0.0])
            v[0] += b[what][t]
            v[1] += places or b["out"][t]
    return np.array([v for v in q.values() if v[1] > 0]).reshape(-1, 2)


def ratio(a: np.ndarray) -> dict:
    """Net bp a day of a whole place out, and its error with the quarters as independent pieces."""
    n = len(a)
    if n < 3:
        return dict(mean=float("nan"), se=float("nan"), t=float("nan"), quarters=n)
    m = a[:, 0].sum() / a[:, 1].sum()
    se = float(np.sqrt(((a[:, 0] - m * a[:, 1]) ** 2).sum() * n / (n - 1)) / a[:, 1].sum())
    return dict(mean=float(m), se=se, t=float(m / se) if se else float("nan"), quarters=n)


def word(s: dict, mark: float) -> str:
    if s["mean"] - mark * s["se"] > 0:
        return "PAYS"
    return "DOES NOT PAY" if s["mean"] + mark * s["se"] < LEAST else "UNDECIDED"


def less(books: list[dict], what: str) -> list[dict]:
    """The same books without the gain of the days on which a right goes off ("off"), or of the moves above JUMP ("leap")."""
    return [dict(b, gain=b["gain"] - b[what]) for b in books]


def verdict(books: list[dict], mark: float) -> tuple[str, dict, dict]:
    """The word the read has with every day and without the days on which a right goes off; two different words make UNDECIDED."""
    s = [ratio(quarters(b)) for b in (books, less(books, "off"))]
    w = [word(x, mark) for x in s]
    return (w[0] if w[0] == w[1] else "UNDECIDED"), *s


def say(s: dict) -> str:
    return f"{s['mean']:+.2f} (error {s['se']:.2f}, t {s['t']:+.2f})"


def by_year(books: list[dict]) -> dict:
    y = collections.defaultdict(lambda: [0.0, 0.0])
    for b in books:
        for t in np.where(b["on"])[0]:
            y[b["days"][t][:4]][0] += b["gain"][t]
            y[b["days"][t][:4]][1] += b["out"][t]
    return {k: (round(v[0]), round(v[1])) for k, v in y.items()}


def count() -> None:
    M = Market(rows(1994, 2019))
    cheap = M.dist * M.side
    print(f"part of a place that would go, middle of the line-days that fit: {np.nanmedian(np.minimum(1, CALM / M.swing[M.fit])):.2f}")
    into, home, usual_home = (FEE + np.where(M.side > 0, x, y) for x, y in ((M.to_a, M.to_b), (M.to_b, M.to_a), (M.usual_b, M.usual_a)))
    print(f"{len(M.days)} days, {len(M.lines)} lines of two classes")
    print("year | lines that fit on some day | line-days that fit | both classes quoted | round trip, middle by line: 10%, 50%, 90% | line-days 800 bp under the habit | of these, half of it pays the round trip | in lines")
    for y in sorted(set(M.year)):
        m = (M.year == y)[:, None] & M.fit
        q = m & ~np.isnan(into)
        trip = [np.median((into + home)[q[:, j], j]) for j in range(m.shape[1]) if q[:, j].sum() > 20]
        call = m & (cheap <= -ENTER)
        good = call & q & (-cheap / 2 > into + usual_home) & (into <= FAR)
        print(y, "|", int(m.any(axis=0).sum()), "|", int(m.sum()), "|", f"{q.sum() / max(m.sum(), 1):.2f}", "|", np.percentile(trip, [10, 50, 90]).round() if trip else "-", "|", int(call.sum()), "|", int(good.sum()), "|", int(good.any(axis=0).sum()))
    whole, seen = np.array([2, 3, 4, 5, 8, 10, 20, 25, 50, 100, 1000]), []
    for j, x in enumerate(M.lines):
        at = np.where(~np.isnan(M.gap[:, j]))[0]
        move = np.abs(np.diff(M.gap[at, j]))
        for k in np.where((move > JUMP) & (M.fit[at[1:], j] | M.fit[at[:-1], j]))[0]:
            off = move[k] - 1e4 * np.log(whole)
            seen.append((x, M.days[at[k + 1]], round(float(move[k])), bool(M.right[at[k + 1], j]), int(whole[np.argmin(np.abs(off))]) if np.abs(off).min() < 300 else 0))
    print(f"moves of a gap above {JUMP:.0f} bp from one day with both classes to the next, size only, on lines that fit: {len(seen)}, on days a right goes off {sum(q[3] for q in seen)}; by year",
          dict(sorted(collections.Counter(q[1][:4] for q in seen).items())))
    print("of the size of a split or of a change of quotation, give or take 300 bp:", [q for q in seen if q[4]], "| above 5,000 bp:", [q[:3] for q in seen if q[2] > 5000])


def turned(M: Market, rng: np.random.Generator, back: float = 0.0, each: bool = False, block: int = 20) -> Market:
    """The same market with the direction of the gaps drawn at random, twenty days at a time, one draw for all lines (or one a line): dates, quotes, costs and the size of every move are the
    real ones, what follows a distance is lost. back: share of its distance from its own habit a gap then gives back each day (0: nothing comes back)."""
    F = filled(M.gap)
    T, n = F.shape
    step = np.nan_to_num(np.diff(F, axis=0)) * np.repeat(rng.choice([-1.0, 1.0], size=(T // block + 1, n if each else 1)), block, axis=0)[:T - 1]
    G = np.zeros((T, n))
    if back:
        C = np.zeros((T + 1, n))
        for t in range(T - 1):
            C[t + 1] = C[t] + G[t]
            habit = sum((C[t + 1] - C[max(0, t + 1 - w)]) / min(t + 1, w) for w in WINDOWS) / len(WINDOWS)
            G[t + 1] = G[t] + step[t] - back * (G[t] - habit)
    else:
        G[1:] = np.cumsum(step, axis=0)
    W = copy.copy(M)
    W.gap = np.where(np.isnan(M.gap), np.nan, G)
    W.learn()
    return W


HERE: Market | None = None                                      # the market the worlds are drawn from, shared with the child processes


def one_world(a: tuple) -> tuple:
    back, each, seed = a
    W = turned(HERE, np.random.default_rng(10_000 + seed), back, each)
    books = [play(W, *q) for q in FIRST_LOOK]
    return quarters(books), quarters(less(books, "off")), quarters(books, "gross"), sum(len(b["trades"]) for b in books)


def worlds(n: int) -> None:
    """The marks, from worlds where nothing comes back; the power, from worlds where a share of the distance does. A last look is drawn by adding the last 27 quarters of another world of the
    same kind, for 2020 to September 2026."""
    global HERE
    from concurrent.futures import ProcessPoolExecutor
    HERE = Market(rows(1994, 2019))
    plan = [(0.0, False, n), (0.0, True, n), (0.0025, False, n // 3), (0.005, False, n // 3), (0.0075, False, n // 3)]
    with ProcessPoolExecutor(3) as ex:
        every = list(ex.map(one_world, [(b, e, k) for b, e, m in plan for k in range(m)], chunksize=4))
    rng, up, nothing, kinds = np.random.default_rng(1), lambda x: float(np.ceil(x / 0.05 - 1e-9) * 0.05), [], []
    says = lambda a, mark: "PAYS" if (w := [word(ratio(q), mark) for q in a]) == ["PAYS"] * 2 else "DOES NOT PAY" if w == ["DOES NOT PAY"] * 2 else "UNDECIDED"
    for back, each, m in plan:
        got, every = every[:m], every[m:]
        mean = lambda k: np.mean([ratio(g[k])["mean"] for g in got])
        print(f"{'nothing comes back' if not back else f'{back:.2%} of the distance comes back a day'}{', one draw a line' if each else ''}: {m} worlds, {np.mean([g[3] for g in got]):.0f} trades, "
              f"{np.mean([len(g[0]) for g in got]):.0f} quarters; bp a day of a whole place: net {mean(0):+.2f}, spread {np.std([ratio(g[0])['mean'] for g in got], ddof=1):.2f}, error given {np.mean([ratio(g[0])['se'] for g in got]):.2f}, "
              f"before costs {mean(2):+.2f}; first look: " + ", ".join(f"{w} {np.mean([says(g[:2], MARKS[0]) == w for g in got]):.0%}" for w in ("PAYS", "UNDECIDED", "DOES NOT PAY")), flush=True)
        pairs = [(i, k) for i in range(m) for k in rng.integers(0, m, 20)]
        if back:
            kinds.append((back, got, pairs))
        else:                                                                              # moved to a net gain of exactly zero, the hardest case that is not a gain
            zero = [np.column_stack([g[0][:, 0] - mean(0) * g[0][:, 1], g[0][:, 1]]) for g in got]
            t = [ratio(z)["t"] for z in zero]
            nothing.append(np.array([(t[i], ratio(np.vstack([zero[i], zero[k][-27:]]))["t"]) for i, k in pairs]))
    one = up(max(np.percentile(x[:, 0], 97.5) for x in nothing))
    two = up(max(np.quantile(np.where(x[:, 0] > one, 99.0, x[:, 1]), 0.95) for x in nothing))
    print(f"marks found: {one:.2f} at the first look, {two:.2f} at the last; in the code: {MARKS}")
    for x, kind in zip(nothing, ("one draw for all lines", "one draw a line")):
        print(f"   false alarms at a net gain of zero, {kind}: first look {np.mean(x[:, 0] > MARKS[0]):.1%}, the two together {np.mean((x[:, 0] > MARKS[0]) | (x[:, 1] > MARKS[1])):.1%}")
    for back, got, pairs in kinds:
        now = [says(g[:2], MARKS[0]) for g in got]                                          # the last look exists only after UNDECIDED
        end = [now[i] if now[i] != "UNDECIDED" else says([np.vstack([got[i][u], got[k][u][-27:]]) for u in (0, 1)], MARKS[1]) for i, k in pairs]
        print(f"   {back:.2%} a day, the two looks together: " + ", ".join(f"{w} {np.mean([e == w for e in end]):.0%}" for w in ("PAYS", "UNDECIDED", "DOES NOT PAY")))


def reads(M: Market, spans, mark: float, name: str) -> dict:
    """The deciding number first, saved at once, then what is read beside it, without a word."""
    out: dict = {}

    def line(key: str, s: dict, more: str = "") -> None:
        out[key] = s
        print(f"{key:66s} {say(s)}{more}", flush=True)

    books = [play(M, *q) for q in spans]
    first, every, but = verdict(books, mark)
    trades = [q for b in books for q in b["trades"]]
    out["word"], days = first, sum(int(b["on"].sum()) for b in books)
    line("1. EVERY CALL ITS OWN PLACE, net, bp a day of a whole place out", every, f" | {every['quarters']} quarters -> {first}")
    line("   without the days when a right goes off", but, f" -> {word(but, mark)}")
    save(dict(out, list=[]), name)
    print("   by year, gain in bp of a place and whole places times days out:", by_year(books))
    out["by year"] = by_year(books)
    years = {}
    for b in books:
        for y in sorted({d[:4] for d, o in zip(b["days"], b["on"]) if o}):
            years[y] = [dict(b, on=b["on"] & np.array([d[:4] == y for d in b["days"]]))]
    total = {y: b[0]["gain"][b[0]["on"]].sum() for y, b in years.items()}
    best = max(total, key=total.get)
    line(f"   without its best year, {best}", ratio(quarters([b[0] for y, b in years.items() if y != best])))
    wild = np.concatenate([b["leap"][b["leap"] != 0] for b in books])
    line(f"   without the moves above {JUMP:.0f} bp in one day", ratio(quarters(less(books, "leap"))), f" | {len(wild)} days with one, {wild.sum():+.0f} bp of a place in all")
    line("   before costs", ratio(quarters(books, "gross")))
    mean = average(M)
    still = [dict(b, gain=mean[:len(b["days"])], out=np.ones(len(b["days"])), timing=b["gross"] - b["out"] * mean[:len(b["days"])], hold=b["out"]) for b in books]
    line("   the average rare class, always held, before costs", ratio(quarters(still)))
    better = ratio(quarters([dict(b, out=b["hold"]) for b in still], "timing"))
    line("   the rule less that average on the same days, before costs", better)
    g, w = np.array([q["net"] for q in trades]), np.array([q["part"] for q in trades])
    held = np.array([M.days.index(q["to"]) - M.days.index(q["since"]) for q in trades])
    out["trades"] = dict(n=len(g), mean=float(g.mean()), median=float(np.median(g)), winners=float((g > 0).mean()), days=float(held.mean()), part=float(w.mean()), skew=float(((g - g.mean()) ** 3).mean() / g.std() ** 3),
                         companies=len({q["line"][0][:4] for q in trades}), weighted=float((w * g).sum() / w.sum()))
    print("   trades:", {k: round(v, 2) for k, v in out["trades"].items()}, "| ends, with the sum of what they made in bp of a place:",
          {e: (sum(q["end"] == e for q in trades), round(sum(q["part"] * q["net"] for q in trades if q["end"] == e))) for e in ("back", "still held", "no quotes")})
    firm = collections.Counter()
    for q in trades:
        firm[q["line"][0][:4]] += q["part"] * q["net"]
    all_of_it = sum(firm.values())
    top = firm.most_common(1)[0]
    out["best company"] = (top[0], round(float(top[1] / all_of_it), 2) if all_of_it > 0 else None)
    line(f"   without its best company, {top[0]} ({top[1]:+.0f} of {all_of_it:+.0f} bp)", ratio(quarters([play(without(M, top[0]), *q) for q in spans])))
    for q in sorted(trades, key=lambda q: q["part"] * q["net"])[:6] + sorted(trades, key=lambda q: -q["part"] * q["net"])[:6]:
        print(f"      {q['line'][0]}/{q['line'][1]} {'first' if q['side'] > 0 else 'second'} class, {q['since']} to {q['to']}, {q['at']:+.0f} bp from its habit, part {q['part']:.2f}: net {q['net']:+.0f} bp of the part ({q['end']})")
    fixed = np.column_stack([distance(M.gap[:, j], windows=(10 ** 6,)) for j in range(M.gap.shape[1])])
    for lab, kw in (("2. whole places, whatever the swing", dict(sized=False)), ("3. habit = mean of all the past, the rule that does not learn", dict(dist=kept(fixed))),
                    ("in at 600 bp", dict(enter=600.0)), ("in at 1,000 bp", dict(enter=1000.0)), ("two days late", dict(delay=2)), ("five days late", dict(delay=5)), ("costs of the quotes x2", dict(mult=2.0)), ("costs of the quotes x3", dict(mult=3.0))):
        line(lab, ratio(quarters([play(M, *q, **kw) for q in spans])))
    print("What a holder lives: bp a day of all the money in the places, out or not")
    for k in (5, 1):
        for sized in (True, False):
            b = [play(M, *q, places=k, sized=sized) for q in spans]
            x = np.concatenate([q["gain"][q["on"]] for q in b]) / k
            fall = np.cumsum(x) - np.maximum.accumulate(np.cumsum(x))
            lived = ratio(quarters(b, places=k))
            if k == 5 and sized:
                out["paper"] = bool(first == "PAYS" and better["mean"] > 0 and lived["mean"] > 0)
            line(f"4. {k} place{'s' if k > 1 else ''} of 2,000 euros, {'the part 300 / swing' if sized else 'whole places'}", lived,
                 f" | out {np.concatenate([q['out'][q['on']] for q in b]).mean() / k:.0%} | {sum(len(q['trades']) for q in b) / (days / 249):.1f} trades a year | deepest fall against the ordinary shares {fall.min():.0f} bp")
    print(f"To paper on the owner's pairs (PAYS, better than the average rare class before costs, five places above zero): {'yes' if out['paper'] else 'no'}")
    print("5. What the rare class does in the 20 days that follow, one day skipped, before costs, by its distance (its premium over the most traded class, bp a day)")
    P, F, h = np.full(M.gap.shape, np.nan), filled(M.gap), 20
    P[:-1 - h] = M.side[:-1 - h] * (F[1 + h:] - F[1:-h]) / h
    inside = np.array([any(a <= d <= z for a, z in spans) for d in M.days])[:, None] & M.fit & ~np.isnan(M.gap)
    x = M.side * M.dist
    out["curve"] = {}
    for lo, hi in zip((-1e9, -1600, -800, -400, 0, 400, 800, 1600), (-1600, -800, -400, 0, 400, 800, 1600, 1e9)):
        ok = inside & (x >= lo) & (x < hi) & ~np.isnan(P)
        if ok.sum() > 100:
            out["curve"][round(float(x[ok].mean()))] = round(float(P[ok].mean()), 2)
            print(f"      at {x[ok].mean():+6.0f} bp: {P[ok].mean():+6.2f} a day, {int(ok.sum())} line-days, {int(ok.any(axis=0).sum())} lines")
    out["list"] = [(q["since"], q["to"], q["line"][0], q["line"][1], q["side"], round(q["at"]), round(q["part"], 3), round(q["gross"], 1), round(q["net"], 1), q["end"]) for q in sorted(trades, key=lambda q: q["since"])]
    return out


def without(M: Market, firm: str) -> Market:
    W = copy.copy(M)
    W.fit = M.fit & (M.firm != firm)
    return W


def save(out: dict, name: str) -> None:
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    with open(LANE / "results" / f"{name}_trades.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["in", "out", "first", "other", "side", "distance_bp", "part", "gross_bp", "net_bp", "end"])
        w.writerows(out.pop("list"))
    (LANE / "results" / f"{name}.json").write_text(json.dumps(out, indent=1) + "\n")


def sha(f: str) -> str:
    return hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def freeze() -> None:
    if (LANE / "PREREG.sha256").exists():
        sys.exit("already frozen")
    files = [f"data/b3_twins/{y}.csv.gz" for y in range(1994, 2020)]
    (LANE / "inputs.json").write_text(json.dumps({f: sha(f) for f in files}, indent=1) + "\n")
    mine = ("experiments/twin_brazil_v1/PREREG.md", "scripts/run_twin_brazil.py", "tests/test_twin_brazil.py", "scripts/run_twin_shares.py", "experiments/twin_brazil_v1/old_codes.csv",
            "experiments/twin_brazil_v1/inputs.json")
    (LANE / "PREREG.sha256").write_text("".join(f"{sha(f)}  {f}\n" for f in mine))


def frozen() -> None:
    want = {f: h for h, f in (ln.split() for ln in (LANE / "PREREG.sha256").read_text().splitlines())}
    for f, h in (want | json.loads((LANE / "inputs.json").read_text())).items():
        if sha(f) != h:
            sys.exit(f"{f} is not the frozen one")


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


def done(name: str) -> bool:
    return any((LANE / "results" / f"{name}.{x}").exists() for x in ("txt", "json"))


def run() -> None:
    frozen()
    if done("run"):
        sys.exit("already read once")
    told("run", lambda: save(reads(Market(rows(1994, 2019)), FIRST_LOOK, MARKS[0], "run"), "run"))


def last() -> None:
    frozen()
    if json.loads((LANE / "results" / "run.json").read_text())["word"] != "UNDECIDED" or done("last"):
        sys.exit("the first look has given its word, or the last look is done")
    new = [f"data/b3_twins/{y}.csv.gz" for y in range(2020, 2027)]
    (LANE / "results" / "last_inputs.json").write_text(json.dumps({f: sha(f) for f in new}, indent=1) + "\n")      # what this look reads, fetched after the first one
    told("last", lambda: save(reads(Market(r for r in rows(1994, 2026) if r["date"] <= LAST_LOOK[-1][1]), LAST_LOOK, MARKS[1], "last"), "last"))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch":
        fetch(int(sys.argv[2]), int(sys.argv[3]))
    elif what == "worlds":
        told(what, lambda: worlds(int(sys.argv[2])))
    elif what == "count":
        told(what, count)
    elif what == "learn":
        told(what, lambda: save(reads(Market(rows(2003, 2007)), LEARN, MARKS[0], what), what))
    elif what in ("names", "freeze", "run", "last"):
        {"names": names, "freeze": freeze, "run": run, "last": last}[what]()
    else:
        raise SystemExit(__doc__)
