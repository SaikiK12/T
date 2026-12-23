"""R581 `twin_shares_v1` (TWIN1, M609): two share classes of one company, one of them cheap against its usual gap. Does holding the cheap one pay?

    python scripts/run_twin_shares.py fetch      # daily middle quotes of Lang & Schwarz, cut at 2026-09-30, into data/twin_shares/
    python scripts/run_twin_shares.py spread     # one snapshot of the half spreads (relative, no price kept)
    python scripts/run_twin_shares.py count      # dates and counts only
    python scripts/run_twin_shares.py newyork    # the gap from these quotes against New York's closing prices, to 2019-12-31
    python scripts/run_twin_shares.py worlds     # false alarms and power of the rule on made-up gaps
    python scripts/run_twin_shares.py learn      # the rule on the learning years, to 2019-12-31
    python scripts/run_twin_shares.py freeze     # fingerprints of the protocol, the code and the data
    python scripts/run_twin_shares.py run        # the one read, 2020-01-01 to 2026-09-30 (needs PREREG.sha256, refuses a second time)

The value of the site's history is the middle of the bid and the ask (checked on three wide names, 2026-12-23), so no trade bounces between the two.
All gaps and gains are in basis points (bp) of the money in a place; a gain is what the held class earns above half of each class of its company.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import ssl
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "twin_shares"
LANE = ROOT / "experiments" / "twin_shares_v1"
CUT = "2026-09-30"
LEARN_END = "2019-12-31"
SITE = "https://www.ls-tc.de"
PLAIN = ("NL", "DK", "FI", "NO", "SE")   # two classes of ordinary shares, company in the European Economic Area: no doubt in a French share plan (PEA)
REST = ("DE", "ES", "CH", "US", "BR")    # preference shares (a PEA refuses French ones; nothing read on foreign ones) and companies outside the Area
PLACES = 5
WINDOWS = (125, 250, 500)      # the usual gap is the mean of three moving means
SMOOTH = 5                     # the gap of the day is the median of five closes: a quote that is wrong for a day or two moves nothing
FIRST = 112                    # closes needed before a pair can be chosen
BACK = 0.20                    # share of the distance expected to come back while a place is held; half of it goes to the cheap class
FEE = 10.0                     # two orders of 1 euro on 2,000 euros, bp
SPLITS = (2, 3, 4, 5, 10, 20, 25, 50, 100)   # a gap that moves in a day by 10^4 ln(one of these), give or take NEAR, is a split of one line written before the other:
NEAR = 300.0                   # not counted, and the pair starts its history again. Every other move counts, however large (Volkswagen, October 2008)
BIG = 1500.0                   # bp: a word must also stand without the days on which a gap held moves by more (a split the list does not know), and each is listed
DEFAULT_SPREAD = 10.0          # half spread of a line whose page cannot be read (one: Draegerwerk Vz)
# name: (country, class with the votes or the older line, its id, other class, its id, shares of the other class for one of the first)
PAIRS = {
    "Draegerwerk": ("DE", "St", 48374, "Vz", 41852, 1), "Fuchs": ("DE", "St", 1515144, "Vz", 1515147, 1), "Henkel": ("DE", "St", 47735, "Vz", 34334, 1),
    "KSB": ("DE", "St", 48758, "Vz", 879874, 1), "Sartorius": ("DE", "St", 53501, "Vz", 41654, 1), "Sixt": ("DE", "St", 41861, "Vz", 42884, 1),
    "Volkswagen": ("DE", "St", 41528, "Vz", 34304, 1), "Heineken": ("NL", "NV", 50690, "Holding", 155880, 1), "Grifols": ("ES", "A", 200287, "B", 3974357, 1),
    "Carlsberg": ("DK", "A", 560614, "B", 55244, 1), "Maersk": ("DK", "A", 554997, "B", 93909, 1), "Kesko": ("FI", "A", 3528042, "B", 52736, 1),
    "Orion": ("FI", "A", 4582700, "B", 54521, 1), "Stora Enso": ("FI", "A", 3528034, "R", 51926, 1), "Odfjell": ("NO", "A", 276039, "B", 4227631, 1),
    "Wilhelmsen": ("NO", "A", 1034161, "B", 1036201, 1), "Atlas Copco": ("SE", "A", 1789854, "B", 1789857, 1), "Epiroc": ("SE", "A", 1445490, "B", 1445493, 1),
    "Ericsson": ("SE", "A", 959592, "B", 42362, 1), "Essity": ("SE", "A", 509496, "B", 509493, 1), "Handelsbanken": ("SE", "A", 80166, "B", 1036363, 1),
    "Holmen": ("SE", "A", 3528786, "B", 612213, 1), "Husqvarna": ("SE", "A", 1036300, "B", 46358, 1), "Industrivarden": ("SE", "A", 253644, "C", 959589, 1),
    "Investor": ("SE", "A", 1445496, "B", 1445499, 1), "Kinnevik": ("SE", "A", 3529106, "B", 3235668, 1), "Ratos": ("SE", "A", 3528558, "B", 1036243, 1),
    "Sagax": ("SE", "A", 4347736, "B", 3528658, 1), "SCA": ("SE", "A", 1036258, "B", 46550, 1), "SEB": ("SE", "A", 45635, "C", 1036249, 1),
    "SKF": ("SE", "A", 276021, "B", 45734, 1), "SSAB": ("SE", "A", 53201, "B", 959601, 1), "Volvo": ("SE", "A", 55709, "B", 244419, 1),
    "Lindt": ("CH", "N", 246411, "PS", 48536, 10), "Schindler": ("CH", "N", 253698, "PS", 49430, 1), "Swatch": ("CH", "I", 54230, "N", 174903, 5),
    "Roche": ("CH", "I", 246408, "PS", 4522780, 1),
    "Alphabet": ("US", "A", 162465, "C", 162462, 1), "Bel Fuse": ("US", "A", 3122667, "B", 2859836, 1), "Berkshire": ("US", "A", 57899, "B", 41807, 1500),
    "Brown-Forman": ("US", "A", 883080, "B", 44459, 1), "Crawford": ("US", "B", 2859935, "A", 2859938, 1), "Fox": ("US", "B", 842247, "A", 842244, 1),
    "Gray": ("US", "A", 3122730, "common", 176727, 1), "Heico": ("US", "common", 625922, "A", 3975265, 1), "Kelly": ("US", "B", 3122751, "A", 1025226, 1),
    "Lennar": ("US", "B", 2860175, "A", 63167, 1), "Liberty Global": ("US", "A", 3107576, "C", 3974137, 1), "Liberty F1": ("US", "A", 3024975, "C", 3012014, 1),
    "Molson Coors": ("US", "A", 3122781, "B", 63503, 1), "Moog": ("US", "B", 2860229, "A", 752904, 1), "News Corp": ("US", "B", 337749, "A", 63254, 1),
    "Rush": ("US", "B", 2860373, "A", 883833, 1), "Under Armour": ("US", "A", 41900, "C", 233898, 1), "Zillow": ("US", "A", 60377, "C", 753624, 1),
    "Petrobras": ("BR", "ON", 93555, "PN", 97509, 1),
}
IDS = sorted({p[k] for p in PAIRS.values() for k in (2, 4)})
NEW_YORK = {p[k] for p in PAIRS.values() if p[0] in ("US", "BR") for k in (2, 4)}


def get(url: str) -> str:
    """One polite read of a public page (the site's robots file allows it; its terms allow copies for private, non-commercial use)."""
    ctx = ssl.create_default_context()
    ca = Path("/root/.ccr/ca-bundle.crt")
    if ca.exists():
        ctx.load_verify_locations(str(ca))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-reader"})
    with urllib.request.urlopen(req, timeout=40, context=ctx) as r:
        return r.read().decode("utf-8", "replace")


def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    for i in IDS:
        out = DATA / f"{i}.csv"
        if out.exists():
            continue
        d = json.loads(get(f"{SITE}/_rpc/json/instrument/chart/dataForInstrument?instrumentId={i}"))
        rows, late = [], 0
        for ms, v in d["series"]["history"]["data"]:
            day = datetime.fromtimestamp(ms / 1000, timezone.utc).date()
            if day.isoformat() > CUT:                 # later days are other lanes' unread windows: dropped before anything looks at them
                late += 1
            elif v and day.weekday() < 5:
                rows.append((day.isoformat(), repr(float(v))))
        with open(out, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["date", "mid"])
            w.writerows(rows)
        print(i, d["info"].get("isin"), len(rows), rows[0][0] if rows else "-", rows[-1][0] if rows else "-", "dropped after the cut:", late, flush=True)
        time.sleep(1.5)


def load(i: int) -> dict[str, float]:
    with open(DATA / f"{i}.csv", newline="") as fh:
        return {r["date"]: float(r["mid"]) for r in csv.DictReader(fh) if r["date"] <= CUT}


def half_spread(bid: float, ask: float) -> float:
    """bp of the middle price"""
    return 5e3 * (ask - bid) / ((bid + ask) / 2)


def spread() -> None:
    """Half spread in bp and the money quoted on each side; the price itself is not kept."""
    links = json.loads((DATA / "links.json").read_text())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    num = lambda s: float(s.replace(".", "").replace(",", "."))
    new = not (LANE / "spreads.csv").exists()
    with open(LANE / "spreads.csv", "a", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(["time", "id", "half_spread_bp", "eur_bid", "eur_ask"])
        for i in IDS:
            try:
                page = get(SITE + links[str(i)])
            except Exception as e:  # a page that loops or is gone: said, not hidden
                print(i, "no page:", str(e)[:60], flush=True)
                continue
            q = {}
            for f in ("bid", "ask", "bidSize", "askSize"):
                m = re.search(rf'item="{i}@1" field="{f}"[^>]*>([\d.,]+)<', page)
                q[f] = num(m.group(1)) if m else 0.0
            if not (q["bid"] and q["ask"]):
                print(i, "no quote", flush=True)
                continue
            w.writerow([now, i, round(half_spread(q["bid"], q["ask"]), 2), round(q["bid"] * q["bidSize"]), round(q["ask"] * q["askSize"])])
            time.sleep(0.8)


def count() -> None:
    for n, (land, a, ia, b, ib, r) in PAIRS.items():
        try:
            x, y = load(ia), load(ib)
        except FileNotFoundError:
            print(f"{n:15s} missing file")
            continue
        both = sorted(set(x) & set(y))
        by = {}
        for d in both:
            by[d[:4]] = by.get(d[:4], 0) + 1
        print(f"{n:15s} {land} {a}/{b}: {len(both):5d} days together, {both[0] if both else '-'} to {both[-1] if both else '-'} |", " ".join(f"{k[2:]}:{v}" for k, v in by.items()))


def newyork() -> None:
    """Learning years only: the gap from the German maker's quotes against the gap from New York's closing prices (four files on zenodo.org, CC0)."""
    for name, files in (("Alphabet", ((12557495, "GOOGL"), (12557493, "GOOG"))), ("News Corp", ((12560862, "NWS"), (12560864, "NWSA")))):
        q = []
        for rec, sym in files:
            f = DATA / "zenodo" / f"{sym}.csv"
            if not f.exists():
                f.parent.mkdir(exist_ok=True)
                f.write_text(get(f"https://zenodo.org/api/records/{rec}/files/{sym}_stock_data.csv/content"))
            with open(f, newline="") as fh:
                q.append({r["Date"][:10]: float(r["Close"]) for r in csv.DictReader(fh) if r["Date"][:10] <= LEARN_END})
        q += [load(PAIRS[name][k]) for k in (2, 4)]
        days = sorted(t for t in set(q[0]) & set(q[1]) & set(q[2]) & set(q[3]) if t <= LEARN_END)
        us, de = (np.array([1e4 * math.log(q[k][t] / q[k + 1][t]) for t in days]) for k in (0, 2))
        e, a, b = de - us, np.diff(us), np.diff(de)
        lag = [np.corrcoef(a[max(0, -h):len(a) - max(0, h)], b[max(0, h):len(b) - max(0, -h)])[0, 1] for h in (-1, 0, 1)]
        print(f"{name}: {len(days)} days to {days[-1]}; same-day gaps: correlation {np.corrcoef(us, de)[0, 1]:.2f}; daily changes, Germany a day before / same day / a day after: " + " / ".join(f"{x:+.2f}" for x in lag))
        for y in sorted({t[:4] for t in days}):
            w = e[np.array([t[:4] == y for t in days])]
            print(f"   {y}: difference, sd {w.std():.0f} bp; of which noise of one day {np.diff(w).std() / 2 ** 0.5:.0f}")


# ---------------------------------------------------------------- the rule (pure functions, tested in tests/test_twin_shares.py)
def panel(names: list[str], start: str, end: str) -> tuple[list[str], np.ndarray]:
    """Gap of each pair, bp: 10^4 ln(first class / (shares x other class)); one row a day, NaN when one of the two lines has no quote."""
    gaps = {}
    for n in names:
        _, _, ia, _, ib, r = PAIRS[n]
        x, y = load(ia), load(ib)
        gaps[n] = {t: 1e4 * math.log(x[t] / (r * y[t])) for t in set(x) & set(y) if start <= t <= end}
    days = sorted({t for g in gaps.values() for t in g})
    return days, np.array([[gaps[n].get(t, np.nan) for n in names] for t in days])


def segments(v: np.ndarray) -> np.ndarray:
    """Number of the stretch each quote belongs to: a one-day move that looks like a split (SPLITS, NEAR) starts a new one."""
    at = np.where(~np.isnan(v))[0]
    out = np.zeros(len(v), int)
    move = np.abs(np.diff(v[at]))[:, None]
    out[at[1:]] = (np.abs(move - 1e4 * np.log(SPLITS)) < NEAR).any(axis=1)
    return np.cumsum(out)


def distance(v: np.ndarray, windows=WINDOWS, smooth: int = SMOOTH, first: int = FIRST) -> np.ndarray:
    """Gap of the day (median of the last `smooth` quotes) less its usual level (mean of the moving means), known at the close of the day; NaN before `first` quotes."""
    out, seg = np.full(len(v), np.nan), segments(v)
    for k in range(seg[-1] + 1):
        at = np.where((seg == k) & ~np.isnan(v))[0]
        if len(at) < max(first, smooth):
            continue
        x = v[at]
        m = np.full(len(x), np.nan)
        m[smooth - 1:] = np.median(np.lib.stride_tricks.sliding_window_view(x, smooth), axis=1)
        c = np.concatenate([[0.0], np.cumsum(m[smooth - 1:])])                      # sums of the medians
        i = np.arange(max(first, smooth) - 1, len(x))
        j = i - (smooth - 1) + 1                                                       # medians known at i
        out[at[i]] = m[i] - np.mean([(c[j] - c[np.maximum(0, j - w)]) / np.minimum(j, w) for w in windows], axis=0)
    return out


def book(V: np.ndarray, D: np.ndarray, half: np.ndarray, places: int = PLACES, back: float = BACK, fee: float = FEE, delay: int = 1, begin: int = 0) -> dict:
    """The holdings. V: gaps, days x pairs; D: distances; half: half spreads, pairs x 2 (first class, other class).

    A place holds one class of one pair. What it expects is back x |distance| / 2, counted against it when it holds the dear class. Chosen at the close `delay`
    days before, filled at the middle quote of the day, charged the fee and both half spreads. The move that brings the most after its own cost is made first, then
    the next one, until none brings anything. The first purchases and the last sales are charged too (half the fee, one half spread each).
    """
    T, M = V.shape
    F = V.copy()                                              # the last quote known
    seg = np.column_stack([segments(V[:, j]) for j in range(M)])
    L, age = D.copy(), np.zeros(M, int)                       # the last distance known, ten days old at most and of the same unit
    for t in range(1, T):
        F[t] = np.where(np.isnan(F[t]), F[t - 1], F[t])
        miss = np.isnan(L[t])
        age = np.where(miss, age + 1, 0)
        L[t] = np.where(miss & (age <= 10) & (seg[t] == seg[t - 1]), L[t - 1], L[t])
    part, raw, cost, on, moves = np.zeros((T, places)), np.zeros((T, places)), np.zeros(T), np.zeros(T, bool), []
    who = np.full((T, places), -1)
    side = np.zeros((T, places), int)
    buy = lambda j, s: fee / 2 + half[j, 0 if s > 0 else 1]     # the same for a sale
    held: list[tuple[int, int]] = []
    for t in range(max(begin, delay), T - 1):
        d = L[t - delay]
        known = [j for j in range(M) if not np.isnan(d[j]) and seg[t, j] == seg[t - delay, j]]
        ok = [j for j in known if not np.isnan(V[t, j])]        # a class is bought or sold only on a day when both are quoted
        cheap = {j: 1 if d[j] < 0 else -1 for j in known}
        e = {j: back * abs(d[j]) / 2 for j in known}
        worth = lambda h: e.get(h[0], 0.0) * (1 if cheap.get(h[0], h[1]) == h[1] else -1)
        if not held:
            if len(ok) < 2 * places:                         # a choice needs twice as many pairs as places
                continue
            held = [(j, cheap[j]) for j in sorted(ok, key=lambda j: (buy(j, cheap[j]) - e[j], j))[:places]]
            cost[t] += sum(buy(*h) for h in held) / places
        else:
            while True:
                best, pairs = (1e-9,), [h[0] for h in held]
                least = min(worth(h) for h in held) + fee
                for j in ok:
                    new = (j, cheap[j])
                    if e[j] <= least or new in held:                 # cannot beat even the poorest place by the fee alone
                        continue
                    for k in [pairs.index(j)] if j in pairs else range(places):
                        old = held[k]
                        if np.isnan(V[t, old[0]]):
                            continue
                        c = buy(*old) + buy(*new)
                        if e[j] - worth(old) - c > best[0]:
                            best = (e[j] - worth(old) - c, k, new, c)
                if len(best) == 1:
                    break
                _, k, new, c = best
                moves.append((t, held[k], new, c))
                held[k] = new
                cost[t] += c / places
        for k, (j, s) in enumerate(held):
            who[t, k], side[t, k] = j, s
            raw[t, k] = s * (F[t + 1, j] - F[t, j])
            if seg[t + 1, j] == seg[t, j]:
                part[t, k] = raw[t, k] / 2 / places
        on[t] = True
    if held:
        cost[T - 2] += sum(buy(*h) for h in held) / places
    return dict(gain=part.sum(axis=1), part=part, raw=raw, cost=cost, on=on, moves=moves, who=who, side=side)


def score(days: list[str], x: np.ndarray, on: np.ndarray) -> dict:
    """Mean a day and its error, quarters of the year as the independent pieces (ratio of sums).

    A wrong quote of one day is a gain and then the same loss: months cut many of these in two and give an error a fifth too large, quarters do not
    (made-up gaps that never come back: 2 to 3.5% of false alarms at the 5% mark).
    """
    q: dict[tuple, list[float]] = {}
    for t in np.where(on)[0]:
        q.setdefault((days[t][:4], (int(days[t][5:7]) - 1) // 3), []).append(x[t])
    a = np.array([sum(v) for v in q.values()])
    n = np.array([len(v) for v in q.values()])
    if len(a) < 2:
        return dict(mean=float("nan"), se=float("nan"), t=float("nan"), quarters=len(a), days=int(n.sum()))
    m = a.sum() / n.sum()
    se = math.sqrt(((a - m * n) ** 2).sum() * len(a) / (len(a) - 1)) / n.sum()
    return dict(mean=float(m), se=float(se), t=float(m / se) if se else float("nan"), quarters=len(a), days=int(n.sum()))


def mark(quarters: int) -> float:
    """How many errors a mean must stand from a value to exclude it, one side, 5%: Student with quarters - 1 degrees of freedom."""
    z, d = 1.6449, quarters - 1
    return z + (z ** 3 + z) / (4 * d) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * d * d)


def word(s: dict) -> str:
    """The frozen reading: 5% on one side, and the smallest gain worth an order."""
    if not s["quarters"] > 2:
        return "UNDECIDED"
    far = mark(s["quarters"]) * s["se"]
    if s["mean"] - far > 0:
        return "PAYS"
    return "DOES NOT PAY" if s["mean"] + far < SMALL else "UNDECIDED"


SMALL = 0.5                    # bp a day; on 2,000 euros, 0.10 euro a day


def verdict(days: list[str], b: dict) -> tuple[str, dict]:
    """The word a book has both with all its days and without the moves above BIG; two different words make UNDECIDED. Also the number without them."""
    calm = np.where(np.abs(b["raw"]) > BIG, 0.0, b["part"]).sum(axis=1)
    less = score(days, calm - b["cost"], b["on"])
    w = word(score(days, b["gain"] - b["cost"], b["on"]))
    return w if w == word(less) else "UNDECIDED", less


def second(first: str, w: str) -> str:
    """The second number has a word only if the first PAYS: false alarms stay at 5% for the two together."""
    return w if first == "PAYS" else "no word"


# the formula of one pair (docs/methods/twin_prices.md)
def integral(z: float, n: int = 400) -> float:
    u = np.linspace(0.0, z, n + 1)
    return float(np.trapezoid(np.exp(u * u / 2), u))


def best_threshold(c_over_sd: float) -> float:
    """z* solves c/S = z - exp(-z^2/2) I(z); about (3 c/S)^(1/3) when the cost is small."""
    lo, hi = 1e-6, 6.0
    for _ in range(60):
        z = (lo + hi) / 2
        lo, hi = (z, hi) if z - math.exp(-z * z / 2) * integral(z) < c_over_sd else (lo, z)
    return (lo + hi) / 2


def formula_yield(sd: float, half_life: float, c: float) -> float:
    """bp a day of the best always-invested switch on one gap: k S / sqrt(2 pi) x exp(-z*^2/2), k = ln 2 / half-life."""
    z = best_threshold(c / sd)
    return math.log(2) / half_life * sd / math.sqrt(2 * math.pi) * math.exp(-z * z / 2)


def switch_one(v: np.ndarray, th: float, c: float) -> tuple[float, int]:
    """Always in one of the two classes, change at +-th around zero: gain a day and number of changes (used to check the formula on made-up gaps)."""
    h, g, n = 1, 0.0, 0
    for a, b in zip(v[:-1], v[1:]):
        if (h > 0 and a > th) or (h < 0 and a < -th):
            h, g, n = -h, g - c, n + 1
        g += h * (b - a) / 2
    return g / (len(v) - 1), n


# ---------------------------------------------------------------- reads
def spreads(names: list[str], shut: bool = False) -> np.ndarray:
    """Middle half spread of each line, bp, over the readings made while its home market was open (in December: Europe to 16:30 UTC, New York from 14:30), or closed
    if `shut`; a line read at the other kind of hour only keeps that reading, one never read gets DEFAULT_SPREAD."""
    q: dict[bool, dict[int, list[float]]] = {True: {}, False: {}}
    with open(LANE / "spreads.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            closed = r["time"][11:16] < "14:30" if int(r["id"]) in NEW_YORK else r["time"][11:16] >= "16:30"
            q[closed].setdefault(int(r["id"]), []).append(float(r["half_spread_bp"]))
    f = lambda i: float(np.median(q[shut].get(i) or q[not shut].get(i) or [DEFAULT_SPREAD]))
    return np.array([[f(PAIRS[n][2]), f(PAIRS[n][4])] for n in names])


def show(label: str, s: dict, extra: str = "") -> None:
    print(f"{label:58s} {s['mean']:+6.2f} bp/day  error {s['se']:.2f}  t {s['t']:+5.2f}  days {s['days']}{extra}", flush=True)


def read(names: list[str], start: str, end: str, places: int = PLACES, windows=WINDOWS, smooth: int = SMOOTH, mult: float = 1.0, shut: bool = False, **kw) -> dict:
    """One book on real quotes between two dates; the quotes before `start` only serve to know the usual gaps."""
    days, V = panel(names, "2000-01-01", end)
    D = np.column_stack([distance(V[:, j], windows, smooth) for j in range(V.shape[1])])
    begin = next(i for i, t in enumerate(days) if t >= start)
    b = book(V, D, spreads(names, shut) * mult, places, begin=begin, **kw)
    b.update(days=days, V=V, D=D, names=names, net=b["gain"] - b["cost"], s=score(days, b["gain"] - b["cost"], b["on"]))
    b["per_year"] = len(b["moves"]) / max(b["on"].sum() / 252, 1e-9) / places
    return b


def years(b: dict) -> dict[str, float]:
    y: dict[str, list[float]] = {}
    for t in np.where(b["on"])[0]:
        y.setdefault(b["days"][t][:4], []).append(b["net"][t])
    return {k: round(float(np.mean(v)), 2) for k, v in y.items()}


def in_land(lands) -> list[str]:
    return [n for n, p in PAIRS.items() if p[0] in lands]


def outright(b: dict) -> dict:
    """What the holder really lives: the price of the held classes, costs paid, beside all the pairs held half and half (prices in euros, no dividend)."""
    days, names, on = b["days"], b["names"], np.where(b["on"])[0]
    P = np.full((len(days), len(names), 2), np.nan)
    for j, n in enumerate(names):
        for u, k in enumerate((2, 4)):
            q = load(PAIRS[n][k])
            P[:, j, u] = [q.get(t, np.nan) for t in days]
    cut = np.stack([np.column_stack([segments(1e4 * np.log(P[:, j, u])) for j in range(len(names))]) for u in (0, 1)], axis=2)
    for t in range(1, len(days)):
        P[t] = np.where(np.isnan(P[t]), P[t - 1], P[t])
    r = np.where(cut[1:] == cut[:-1], np.log(P[1:] / P[:-1]), 0.0)                      # a split of a line is not a gain; a crash is a loss
    held = np.array([np.mean([r[t, j, 0 if s > 0 else 1] for j, s in zip(b["who"][t], b["side"][t])]) for t in on]) - b["cost"][on] / 1e4
    every = np.array([np.nanmean(r[t]) for t in on])
    fall = lambda x: float((np.cumsum(x) - np.maximum.accumulate(np.cumsum(x))).min())
    return {k: dict(year=float(x.mean() * 252), swing=float(x.std() * 252 ** 0.5), deepest_fall=math.exp(fall(x)) - 1) for k, x in (("held", held), ("every pair, half and half", every))}


def reads(start: str, end: str) -> dict:
    """The deciding book first, then what is read beside it. The same code for the learning years and for the one read."""
    every, plain, rest, out = list(PAIRS), in_land(PLAIN), in_land(REST), {}

    def line(key: str, b: dict, more: str = "") -> None:
        out[key] = b["s"] | dict(years=years(b), moves=b["per_year"])
        show(key, b["s"], f"  {b['per_year']:.1f} moves{more}")

    base, b = read(every, start, end), read(plain, start, end)
    first, less = verdict(base["days"], base)
    out["words"] = [first, second(first, verdict(b["days"], b)[0])]
    line("1. ALL PAIRS, 5 places, a day late, net", base, " a place a year -> " + first)
    print("   by year", years(base))
    line("2. ORDINARY SHARES OF THE AREA (a word if 1 PAYS)", b, " -> " + out["words"][1])
    print("   by year", years(b))
    out["without the moves to check"] = less
    show(f"1 without the moves above {BIG:,.0f} bp (the word needs both)", less)
    out["moves to check"] = [(base["days"][t + 1], base["names"][base["who"][t, k]], round(float(base["raw"][t, k])), "counted" if base["part"][t, k] else "left out as a split")
                             for t, k in np.argwhere(np.abs(base["raw"]) > BIG)]
    for m in out["moves to check"]:
        print("   to check:", *m)
    out["place-days without a quote"] = int(sum(np.isnan(base["V"][t, j]) for t in np.where(base["on"])[0] for j in base["who"][t]))
    line("the other pairs", read(rest, start, end))
    on, net, names, days = base["on"], base["net"], base["names"], base["days"]
    out["before costs"] = score(days, base["gain"], on)
    show("before costs", out["before costs"])

    static = read(every, start, end, windows=(100000,))                                  # the policy that learns against the one that does not
    line("usual gap = mean of all the past", static)
    both = on & static["on"]
    out["learning less not learning"] = score(days, net - static["net"], both)
    show("   the moving usual gap less this one, same days", out["learning less not learning"])

    share: dict[str, float] = {}
    for t in np.where(on)[0]:
        for k in range(PLACES):
            j = names[base["who"][t, k]]
            share[j] = share.get(j, 0.0) + base["part"][t, k] / on.sum()
    top = sorted(share.items(), key=lambda z: -z[1])
    out["by pair, before costs"] = {k: round(float(v), 3) for k, v in top}
    print("   by pair, before costs, bp a day:", {k: v for k, v in out["by pair, before costs"].items() if abs(v) >= 0.02})
    for gone in (1, 2):
        cut = [k for k, _ in top[:gone]]
        line(f"without {', '.join(cut)}", read([n for n in names if n not in cut], start, end))
    by = years(base)
    best = max(by, key=by.get)
    out["without the best year"] = score(days, net, on & np.array([t[:4] != best for t in days])) | dict(year=best)
    show(f"without the best year ({best})", out["without the best year"])
    q = np.sort(net[on])
    out["days"] = dict(best=float(q[-1]), worst=float(q[0]), mean_without_best_day=float(q[:-1].mean()), positive=float((q > 0).mean()), skew=float(((q - q.mean()) ** 3).mean() / q.std() ** 3))
    print("   days:", {k: round(v, 2) for k, v in out["days"].items()})
    for lab, kw in (("filled at the close that decides", dict(delay=0)), ("two days late", dict(delay=2)), ("five days late", dict(delay=5)), ("spreads x2", dict(mult=2.0)), ("spreads x3", dict(mult=3.0)),
                    ("spreads of the hours when the home market is closed", dict(shut=True)),
                    ("usual gap over 125 days", dict(windows=(125,))), ("usual gap over 500 days", dict(windows=(500,))), ("back 0.10", dict(back=0.10)), ("back 0.40", dict(back=0.40)),
                    ("3 places", dict(places=3)), ("10 places", dict(places=10))):
        line(lab, read(every, start, end, **kw))
    for lab, group in (("all pairs", every), ("ordinary shares of the Area", plain)):    # what 2,000 euros can do
        for k, fee in ((1, 10.0), (3, 30.0)):
            b = read(group, start, end, places=k, fee=fee)
            if not b["on"].any():
                continue
            key = f"{lab}: {k} place{'s' if k > 1 else ''} of {2000 // k} euros"
            real = outright(b)
            line(key, b, "".join(f" | {n}: {v['year']:+.1%} a year, swing {v['swing']:.0%}, deepest fall {v['deepest_fall']:.0%}" for n, v in real.items()))
            out[key]["outright"] = real
    for lab, group in (("all pairs", every), ("ordinary shares of the Area", plain)):    # does the gap come back? one day skipped, no cost, no choice
        dd, V = panel(group, "2000-01-01", end)
        D, rows = np.column_stack([distance(V[:, j]) for j in range(V.shape[1])]), {}
        seg = np.column_stack([segments(V[:, j]) for j in range(V.shape[1])])
        i = np.arange(len(dd) - 1)
        late = np.array([dd[k] >= start for k in i])
        for h in (1, 5, 20, 60, 120):
            sl, gain = [], []
            for j in range(V.shape[1]):
                k = i[late & (i + 1 + h < len(dd))]
                y, x = V[k + 1 + h, j] - V[k + 1, j], D[k, j]
                ok = ~np.isnan(x) & ~np.isnan(y) & (seg[k, j] == seg[k + 1 + h, j])
                if ok.sum() >= 120:
                    sl.append(-float(np.dot(x[ok], y[ok]) / np.dot(x[ok], x[ok])))
                    gain.append(float(np.mean(-np.sign(x[ok]) * y[ok] / 2 / h)))
            rows[h] = dict(comes_back=float(np.median(sl)), above_zero=float(np.mean(np.array(sl) > 0)), pairs=len(sl), cheap_class_bp_a_day=float(np.mean(gain)), over_pairs_t=float(np.mean(gain) / np.std(gain, ddof=1) * len(gain) ** 0.5))
        out[f"comes back, {lab}"] = rows
        print(f"   {lab}: share of the distance that comes back, what the cheap class earns a day before costs:", {h: f"{r['comes_back']:.0%} ({r['above_zero']:.0%} of {r['pairs']}), {r['cheap_class_bp_a_day']:+.2f} bp" for h, r in rows.items()})
    extra = 0.0                                                                          # the class at a discount pays more dividend per euro; the quotes do not hold it
    for t in np.where(on)[0]:
        for k in range(PLACES):
            j, sd = base["who"][t, k], base["side"][t, k]
            v = base["V"][t, j]
            if not np.isnan(v):
                extra += 300 / 252 * (math.exp(abs(v) / 1e4) - 1) / 2 * (1 if (v < 0) == (sd > 0) else -1) / PLACES / on.sum()
    out["dividends left out, assumed 3% a year"] = extra
    print(f"   left out: the higher dividend per euro of the class at a discount, about {extra:+.2f} bp a day if every company pays 3% a year (assumed)")
    out["book"] = [(days[t], round(float(base["gain"][t]), 3), round(float(base["cost"][t]), 3), " ".join(f"{names[j]}:{PAIRS[names[j]][1 if sd > 0 else 3]}" for j, sd in zip(base["who"][t], base["side"][t])))
                   for t in np.where(on)[0]]
    return out


def save(out: dict, name: str) -> None:
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    rows = out.pop("book")
    with open(LANE / "results" / f"{name}_book.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "gain_bp", "cost_bp", "held_to_the_next_close"])
        w.writerows(rows)
    clean = lambda x: {str(k): clean(v) for k, v in x.items()} if isinstance(x, dict) else [clean(v) for v in x] if isinstance(x, list) else None if isinstance(x, float) and math.isnan(x) else x
    (LANE / "results" / f"{name}.json").write_text(json.dumps(clean(out), indent=1) + "\n")


def learn() -> None:
    start, end, every, out = "2012-01-01", LEARN_END, list(PAIRS), {}
    out = reads(start, end)
    print("around the settings, learning years only")
    for lab, names, kw in [(f"   back {q:.2f}", every, dict(back=q)) for q in (0.12, 0.15, 0.24, 0.30)] + [("   usual gap over 250 days", every, dict(windows=(250,))), ("   8 places", every, dict(places=8)),
                           ("   13 pairs of the European Economic Area", in_land(("DE", "ES", *PLAIN)), {})]:
        b = read(names, start, end, **kw)
        out[lab.strip()] = b["s"]
        show(lab, b["s"])
    b = read(every, start, end)
    far = [abs(b["D"][t - 1, j]) for t in np.where(b["on"])[0] for j in b["who"][t]]
    out["distance held"] = float(np.nanmean(far))
    print(f"   distance held, mean: {np.nanmean(far):.0f} bp; first day {b['days'][np.where(b['on'])[0][0]]}")
    save(out, "learn")


def run() -> None:
    for name in ("PREREG.sha256", "inputs.json"):
        text = (LANE / name).read_text()
        want = json.loads(text) if name.endswith("json") else {f: h for h, f in (ln.split() for ln in text.splitlines())}
        for f, h in want.items():
            if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
                sys.exit(f"{f} is not the frozen one")
    if (LANE / "results" / "run.json").exists():
        sys.exit("already read once")
    save(reads("2020-01-01", CUT), "run")


def freeze() -> None:
    """inputs.json: the fingerprint of every quote file and of the spreads; PREREG.sha256: the protocol, this file, its tests and inputs.json."""
    if (LANE / "PREREG.sha256").exists():
        sys.exit("already frozen")
    sha = lambda f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
    files = [f"data/twin_shares/{i}.csv" for i in IDS] + ["experiments/twin_shares_v1/spreads.csv"]
    (LANE / "inputs.json").write_text(json.dumps({f: sha(f) for f in files}, indent=1) + "\n")
    (LANE / "PREREG.sha256").write_text("".join(f"{sha(f)}  {f}\n" for f in ("experiments/twin_shares_v1/PREREG.md", "scripts/run_twin_shares.py", "tests/test_twin_shares.py", "experiments/twin_shares_v1/inputs.json")))


def made_up(rng: np.random.Generator, pairs: int, days: int, half_life: float | None, wide=(80.0, 700.0), noise=(40.0, 150.0)) -> np.ndarray:
    """Gaps with a level of standard deviation `wide` (from the calmest pair to the wildest) and the noise of a day's quotes. half_life None: the level never comes back."""
    sd, k = np.exp(np.linspace(math.log(wide[0]), math.log(wide[1]), pairs)), math.log(2) / (half_life or 90.0)
    a, e = (math.exp(-k) if half_life else 1.0), rng.standard_normal((days, pairs)) * sd * math.sqrt(1 - math.exp(-2 * k))
    x = np.zeros((days, pairs))
    x[0] = rng.standard_normal(pairs) * sd
    for t in range(1, days):
        x[t] = a * x[t - 1] + e[t]
    return x + rng.standard_normal((days, pairs)) * np.linspace(noise[0], noise[1], pairs)


def one_world(a: tuple) -> tuple[dict, dict]:
    hl, shock, seed = a
    names = list(PAIRS)[:40]                                 # as many as have a history in the middle of the real window
    days = [f"{2000 + i // 252}-{i % 252 // 21 + 1:02d}-{i % 21 + 1:02d}" for i in range(2210)]
    rng = np.random.default_rng(1000 * (hl or 0) + seed)
    V = made_up(rng, len(names), len(days), hl)
    if shock:                                                # a wandering common to all pairs, with fat tails
        V = V + np.cumsum(rng.standard_t(3, (len(days), 1)) * 6, axis=0) * np.linspace(0.5, 1.5, len(names))
    b = book(V, np.column_stack([distance(V[:, j]) for j in range(V.shape[1])]), spreads(names), begin=510)
    free = b | dict(cost=0 * b["cost"])
    return tuple(score(days, x["gain"] - x["cost"], x["on"]) | dict(word=verdict(days, x)[0]) for x in (b, free))


def worlds(n: int = 60, m: int = 200) -> None:
    """How often the rule's own reading says PAYS, on made-up gaps of the size of the real ones; before costs, gaps that never come back have a truth of exactly zero."""
    from concurrent.futures import ProcessPoolExecutor
    plan = [(None, False, m), (None, True, m), (250, False, n), (120, False, n), (90, False, n), (60, False, n)]
    with ProcessPoolExecutor(3) as ex:
        every = list(ex.map(one_world, [(hl, shock, seed) for hl, shock, k in plan for seed in range(k)], chunksize=5))
    for hl, shock, k in plan:
        got, every = every[:k], every[k:]
        for lab, u in (("net", 0), ("before costs", 1)) if hl is None else (("net", 0),):
            g = [x[u] for x in got]
            w = [x["word"] for x in g]
            print(f"half-life {'never' if hl is None else hl}{', common shocks' if shock else ''}, {lab}: {np.mean([x['mean'] for x in g]):+.2f} bp/day, spread of the reads {np.std([x['mean'] for x in g], ddof=1):.2f}, error given "
                  f"{np.mean([x['se'] for x in g]):.2f} | " + ", ".join(f"{q} {w.count(q) / k:.1%}" for q in ("PAYS", "UNDECIDED", "DOES NOT PAY")), flush=True)


if __name__ == "__main__":
    {"fetch": fetch, "spread": spread, "count": count, "newyork": newyork, "worlds": worlds, "learn": learn, "freeze": freeze, "run": run}[sys.argv[1]]()
