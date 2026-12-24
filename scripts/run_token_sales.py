"""R588 / M616 / SALE1: what a place in a public token sale gives a person who has cash and no platform token.

FLOOR: launchpads that give the money back after the opening if the buyer has not claimed. PLAIN: open sales without that right.
Terms are in experiments/token_sales_v1/terms.csv (facts fixed before the opening). Prices: DefiLlama's public host, cut at 2026-09-30.
Commands: fetch (counts only), count (counts only), power (made-up prices), run (once, after the freeze)."""
from __future__ import annotations

import csv
import gzip
import json
import math
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LANE = HERE / "experiments" / "token_sales_v1"
DATA = HERE / "data" / "token_sales"
END = datetime(2026, 9, 30, 23, 59, tzinfo=timezone.utc).timestamp()
SPLIT = "2025-04-01"                              # halves of the FLOOR part
LISTS = "2026-01-31"                              # the list of refundable sales stops here
HOUR, DAY, MONTH = 3600.0, 86400.0, 30.4375 * 86400.0
SELL = 0.03                                       # lost on each sale of tokens (thin markets)
PAPERS = 0.005                                    # network fees of paying, claiming or refunding, of the stake
CASH = 1.21e-4                                    # a day, what the stake would earn as cash
CUT = {"Coin Terminal": 0.25}                     # share of the won tokens kept by the platform
CLAIM_FEE = {"ChainGPT Pad": 0.03}                # paid in cash when claiming
NEVER = 60.0                                      # days locked when the token never opened and the money came back
WAIT = {"FLOOR": 12 * HOUR, "PLAIN": 4 * HOUR}    # from the first price to the decision or the first sale
LATE = 60.0                                       # days from a refundable sale to its first price, when no listing date is known
STALE = 7 * DAY                                   # an older price is no price: the tranche is worth nothing
UNIT = 50.0                                       # a first price this many times the sale price, or less than 1/50, is a unit error
PLACE, BAR, ASK = 500.0, 50.0, 2000.0             # euros a place; euros a year above cash worth the effort; euros asked in each open sale


def schedule(text: str) -> tuple[float, list[tuple[float, float]]]:
    """Share sold at the opening, then (months after, share) of each later part; daily parts are paid at the end of each month."""
    t = (text or "").lower().replace("⅓", "1/3")
    t = re.sub(r"(\d+)/(\d+)", lambda m: f"{100 * int(m[1]) / int(m[2]):.6f}%", t)
    late = re.search(r"after (\d+) (month|year)", t)
    if late and not re.search(r"% ?(?:at )?tge", t):
        return 0.0, [(int(late[1]) * (12.0 if late[2] == "year" else 1.0), 1.0)]
    if re.search(r"100(\.0+)?% ?(tge|unlocked|at)|^(fully )?unlocked", t):
        return 1.0, []
    m = re.search(r"([\d.]+)% ?(?:at )?(?:tge|unlocked)", t)
    u = float(m[1]) / 100 if m else 0.0
    rest = 1.0 - u
    c = re.search(r"(\d+) months? cliff", t)
    cliff = float(c[1]) if c else 0.0
    tail = t.replace(c[0], "") if c else t
    v = re.search(r"(\d+) months?(?: (?:daily|linear|monthly))? vesting", tail) or re.search(r"in (\d+) months?", tail)
    each = re.search(r"(?:, |then )([\d.]+)% monthly", tail)
    if late:
        return u, [(int(late[1]) * (12.0 if late[2] == "year" else 1.0), rest)]
    if each and not re.search(r"rest", tail):
        w = float(each[1]) / 100
        n = max(1, round(rest / w)) if w > 0 else 1
        return u, [(cliff + k + 1, rest / n) for k in range(n)]
    if v and re.search(r"starting tge", tail) and u == 0:
        n = int(v[1])
        return 1 / n, [(k, 1 / n) for k in range(1, n)]
    if v:
        n = max(1, int(v[1]))
        return u, [(cliff + k + 1, rest / n) for k in range(n)]
    return u, ([(cliff, rest)] if rest > 1e-9 else [])


def last(series: list[tuple[float, float]], t: float, old: float = STALE) -> float | None:
    """Last price at or before t and not older than `old`."""
    p = None
    for a, b in series:
        if a > t:
            break
        p = (a, b)
    return p[1] if p and t - p[0] <= old else None


def parts(row: dict, series: list[tuple[float, float]], part: str) -> dict | None:
    """Price over sale price at the decision (p) and what the later parts fetched (each: share, ratio); None without a usable opening."""
    if not series:
        return None
    t0, price = series[0][0], float(row["price"])
    when = t0 + WAIT[part]
    p = last(series, when, 2 * DAY)
    if p is None or price <= 0:
        return None
    u, later = schedule(row["schedule"])
    out, marked = [], 0.0
    for months, w in later:
        t = t0 + months * MONTH
        if t > END:
            t, marked = END, marked + w
        q = last(series, t)
        out.append((w, (q or 0.0) / price))
    return dict(p=p / price, u=u, later=out, t0=t0, when=when, marked=marked)


def keep(row: dict) -> float:
    """What is left of each euro of tokens won, once the platform's cut and the cost of selling are paid."""
    return (1 - CUT.get(row["platform"], 0.0)) * (1 - SELL)


def delta(items: list[tuple[dict, dict]]) -> float:
    """Later parts: money got for each euro they were worth at the decision, over sales that were worth claiming if all had been free."""
    num = den = 0.0
    for row, d in items:
        if keep(row) * d["p"] >= 1:
            num += sum(w * q for w, q in d["later"])
            den += sum(w for w, _ in d["later"]) * d["p"]
    return num / den if den else 0.0


def floor_gain(row: dict, d: dict | None, dl: float, refund: bool = True) -> tuple[float, int]:
    """Gain of one euro in a sale with a refund, above cash; and whether the tokens were claimed. refund=False: they always are."""
    if d is None:
        return -PAPERS - CASH * NEVER, 0
    lock = max(0.0, (d["when"] - at(row["sale_end"])) / DAY) + 1
    fee = CLAIM_FEE.get(row["platform"], 0.0)
    if refund and keep(row) * d["p"] * (d["u"] + dl * (1 - d["u"])) - fee < 1:
        return -PAPERS - CASH * lock, 0
    return keep(row) * (d["u"] * d["p"] + sum(w * q for w, q in d["later"])) - fee - 1 - PAPERS - CASH * lock, 1


def plain_gain(row: dict, d: dict | None) -> float | None:
    """Gain of one euro in a sale without a refund, above cash, everything sold as soon as it is free."""
    if d is None:
        return None
    lock = max(0.0, (d["when"] - at(row["sale_end"])) / DAY)
    return keep(row) * (d["u"] * d["p"] + sum(w * q for w, q in d["later"])) - 1 - PAPERS - CASH * lock


def at(day: str) -> float:
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()


def month(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m")


def mean_se(v: list[float], g: list[str]) -> tuple[float, float]:
    """Mean and its error, sales of the same month moving together."""
    n = len(v)
    m = sum(v) / n
    c = defaultdict(float)
    for x, k in zip(v, g):
        c[k] += x - m
    G = len(c)
    return m, math.sqrt(sum(x * x for x in c.values()) * G / max(1, G - 1)) / n


def get(url: str) -> dict:
    err = None
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - tried again, then raised
            err = e
            time.sleep(2 + 3 * k)
    raise RuntimeError(f"{url[:120]}: {err}")


def history(key: str) -> list[tuple[float, float]]:
    """First price onward: by the hour for ten days, then by the day to the end date."""
    q = urllib.parse.quote(key, safe=":")
    f = get(f"https://coins.llama.fi/prices/first/{q}")["coins"].get(key)
    if not f or f["timestamp"] > END - DAY:
        return []
    t0, S = f["timestamp"], {}
    for a, period, width, step, n in ((0, "1h", "1800", HOUR, 240), (0, "1d", "43200", DAY, 480), (480, "1d", "43200", DAY, 480)):
        n = min(n, int((END - t0) / step) - a)
        if n < 1:
            continue
        d = get(f"https://coins.llama.fi/chart/{q}?start={int(t0 + a * step)}&span={n}&period={period}&searchWidth={width}")
        for x in d["coins"].get(key, {}).get("prices", []):
            if t0 <= x["timestamp"] <= END and x["price"] > 0:
                S[float(x["timestamp"])] = float(x["price"])
    return sorted(S.items())


def terms() -> list[dict]:
    return list(csv.DictReader(open(LANE / "terms.csv", newline="")))


def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    keys = sorted({r["key"] for r in terms() if r["key"]})
    with ThreadPoolExecutor(3) as ex:
        S = dict(zip(keys, ex.map(history, keys)))
    with gzip.open(DATA / "prices.json.gz", "wt") as f:
        json.dump(S, f)
    print("keys", len(keys), "with a history", sum(1 for v in S.values() if v), "points", sum(len(v) for v in S.values()))


def reason(row: dict, d: dict | None) -> str:
    """Why this sale has no usable opening; empty when it has one."""
    if d is None:
        return "no price"
    wait = (d["t0"] - at(row["sale_end"])) / DAY
    if d["t0"] > at(row["listed"]) + 3 * DAY if row["listed"] else row["part"] == "FLOOR" and wait > LATE:
        return "history starts late"
    if wait < -15:
        return "traded before the sale"
    return "" if 1 / UNIT <= d["p"] <= UNIT else "unit"


def load() -> tuple[list[dict], dict]:
    """Rows with their opening; the reason for having none is kept in `why`."""
    with gzip.open(DATA / "prices.json.gz", "rt") as f:
        S = json.load(f)
    R, D = terms(), {}
    for k, r in enumerate(R):
        s = [(a, b) for a, b in S.get(r["key"], [])] if r["key"] else []
        d = parts(r, s, r["part"])
        r["why"] = reason(r, d)
        d = None if r["why"] else d
        r["open"] = month(d["t0"]) if d else r["sale_end"][:7]
        D[k] = d
    return R, D


def count() -> None:
    R, D = load()
    for part in ("FLOOR", "PLAIN"):
        for pf in ["all"] + sorted({r["platform"] for r in R if r["part"] == part}):
            I = [k for k, r in enumerate(R) if r["part"] == part and pf in ("all", r["platform"])]
            why = defaultdict(int)
            for k in I:
                why[R[k]["why"] or "opening"] += 1
            us = sorted(D[k]["u"] for k in I if D[k])
            late = sum(1 for k in I if R[k]["open"] >= SPLIT[:7])
            print(f"{part} {pf:<18} sales {len(I):4d} from {SPLIT} {late:4d} {dict(why)} free at the opening, middle {us[len(us) // 2] if us else None}")
    lock = sorted((D[k]["when"] - at(R[k]["sale_end"])) / DAY for k in D if D[k])
    print("days locked, tenths", [round(lock[int(len(lock) * q / 10)], 1) for q in range(1, 10)])


def line(name: str, v: list[float], g: list[str]) -> str:
    if len(v) < 2:
        return f"{name:<34} n {len(v)}"
    m, se = mean_se(v, g)
    s = sorted(v, reverse=True)
    m1, m3 = (sum(s[k:]) / max(1, len(s) - k) for k in (1, 3))
    return (f"{name:<34} n {len(v):4d} mean {100 * m:+7.2f}% error {100 * se:6.2f} t {m / se if se else 0:+5.2f} middle {100 * s[len(s) // 2]:+7.2f}% "
            f"above zero {100 * sum(x > 0 for x in v) / len(v):4.0f}% without the best {100 * m1:+7.2f}% without the three best {100 * m3:+7.2f}%")


def word_floor(m: float, se: float) -> str:
    return "PAYS" if m > 0 and m >= 2 * se else "NO" if m + 2 * se < 0.01 else "UNDECIDED"


def word_plain(m: float, se: float) -> str:
    return "PAYS" if m > 0 and m >= 2 * se else "LOSES" if m < 0 and m <= -2 * se else "UNDECIDED"


def money(low: tuple[float, float], high: tuple[float, float], n: int) -> tuple[float, float, float, float, str]:
    """Euros a year of n full places, each figure with its error, and the word.
    low: unopened sales count as refunds, spread over the whole period; high: they gain what the opened ones did, over the months the list covers."""
    a, b = PLACE * n * 365.25 * DAY / (END - at(SPLIT)), PLACE * n * 365.25 * DAY / (at(LISTS) + DAY - at(SPLIT))
    e, ee, h, he = a * low[0], a * low[1], b * high[0], b * high[1]
    return e, ee, h, he, "CEILING ABOVE" if e >= BAR and e >= 2 * ee else "CEILING BELOW" if h + 2 * he < BAR else "UNDECIDED"


def decide(R: list[dict], D: dict) -> dict:
    """Everything a word rests on; used by `run` and by `power`."""
    F = [k for k, r in enumerate(R) if r["part"] == "FLOOR"]
    half = {k: R[k]["open"] >= SPLIT[:7] for k in F}
    dl = {h: delta([(R[k], D[k]) for k in F if D[k] and half[k] != h]) for h in (False, True)}  # learnt on the other half
    X = {k: floor_gain(R[k], D[k], dl[half[k]]) for k in F}
    M = [k for k in F if R[k]["platform"] == "Coin Terminal" and half[k]]
    P = [k for k, r in enumerate(R) if r["part"] == "PLAIN" and D[k]]
    Y = {k: plain_gain(R[k], D[k]) for k in P}
    ms = lambda I, V: mean_se([V[k] for k in I], [R[k]["open"] for k in I])
    G, O = {k: x for k, (x, _) in X.items()}, [k for k in M if D[k]]
    out = dict(F=F, half=half, dl=dl, G=G, C={k: c for k, (_, c) in X.items()}, M=M, P=P, Y=Y, floor=ms(F, G), low=ms(M, G), high=ms(O, G) if O else (0.0, 0.0))
    out["money"] = money(out["low"], out["high"], len(M))
    out["words"] = [word_floor(*out["floor"]), out["money"][4]] + ([word_plain(*ms(P, Y))] if P else [])
    return out


def power(n: int = 400) -> None:
    """How often each word comes out in made-up markets, on the real list: only which sales opened, and in which month, is taken from the data."""
    R, D = load()
    F = [k for k, r in enumerate(R) if r["part"] == "FLOOR"]
    for name, med, sd, fall in (("cold", .6, .5, .3), ("flat", .8, .7, .25), ("mixed", 1.0, .8, .25), ("warm", 1.2, .9, .2), ("hot", 1.6, .9, .15)):
        rng, c, gains, euros = random.Random(588), defaultdict(int), [], []
        for _ in range(n):
            mood, W = defaultdict(lambda: rng.gauss(0, .35)), {}
            for k in F:
                if D[k]:
                    u, later = schedule(R[k]["schedule"])
                    x = p = math.exp(math.log(med) + mood[R[k]["open"]] + rng.gauss(0, sd))
                    done, out = 0.0, []
                    for m, w in later:
                        h = (m - done) / 12
                        x *= math.exp(-fall * (m - done) - 1.3 ** 2 * h / 2 + 1.3 * math.sqrt(h) * rng.gauss(0, 1))
                        done = m
                        out.append((w, x))
                    W[k] = dict(D[k], p=p, u=u, later=out)
                else:
                    W[k] = None
            z = decide([R[k] for k in F], {i: W[k] for i, k in enumerate(F)})
            gains.append(z["floor"][0])
            euros.append(z["money"][0])
            for w in z["words"]:
                c[w] += 1 if w != "UNDECIDED" else 0
        print(f"{name:<6} opening {med} of the price, spread {sd}, fall a month {fall}: mean gain {100 * sum(gains) / n:+6.2f}%, euros a year {sum(euros) / n:+6.0f} |", {w: f"{100 * v / n:.0f}%" for w, v in sorted(c.items())})


def run() -> None:
    R, D = load()
    z = decide(R, D)
    F, half, X, C, M, P, Y = (z[k] for k in "F half G C M P Y".split())
    g = lambda I: [R[k]["open"] for k in I]
    print(f"later parts keep: used before {SPLIT} {z['dl'][False]:.3f}, used after {z['dl'][True]:.3f}")
    print(line("MECHANISM all default refund", [X[k] for k in F], g(F)))
    CT = [k for k in F if R[k]["platform"] == "Coin Terminal"]
    for n, I in (("  before " + SPLIT, [k for k in F if not half[k]]), ("  after " + SPLIT, [k for k in F if half[k]]), ("  with an opening", [k for k in F if D[k]]),
                 ("CoinTerminal", CT), ("  before", [k for k in CT if not half[k]]), ("  MONEY after", M), ("  MONEY after, with an opening", [k for k in M if D[k]])):
        print(line(n, [X[k] for k in I], g(I)))
    e, ee, h, he, _ = z["money"]
    print(f"MONEY: full places of {PLACE:.0f} euros, {len(M)} sales, euros a year above cash: unopened refunded, over the whole period {e:+.0f} (error {ee:.0f}); "
          f"unopened like the others, over the months of the list {h:+.0f} (error {he:.0f}); claimed {sum(C[k] for k in M)} of {sum(D[k] is not None for k in M)} opened")
    print(line("claimed if the free part alone pays", [floor_gain(R[k], D[k], 0.0)[0] for k in F], g(F)))
    I = [k for k in F if D[k]]
    print(line("opened, without the refund right", [floor_gain(R[k], D[k], 0.0, False)[0] for k in I], g(I)))
    print(line("PLAIN all", [Y[k] for k in P], g(P)))
    for y in ("2024", "2025", "2026"):
        I = [k for k in P if R[k]["open"][:4] == y]
        print(line("  " + y, [Y[k] for k in I], g(I)))
    A = [k for k in P if R[k]["asked"] and R[k]["raised"]]
    if A:
        a = {k: min(1.0, float(R[k]["raised"]) / float(R[k]["asked"])) for k in A}
        w = sum(a.values())
        print(line("  known share, a place each", [Y[k] for k in A], g(A)))
        print(f"  known share, by the euro really received: {100 * sum(a[k] * Y[k] for k in A) / w:+.2f}% ; average share received {w / len(A):.3f}")
        print(line("  of each euro asked", [a[k] * Y[k] for k in A], g(A)))
        span = (END - min(at(R[k]["sale_end"]) for k in A)) / (365.25 * DAY)
        print(f"  asking {ASK:.0f} euros in each of them: {ASK * sum(a[k] * Y[k] for k in A) / span:+.0f} euros a year above cash, the largest one {ASK * max(a[k] * Y[k] for k in A) / span:+.0f}")
    lost = [k for k, r in enumerate(R) if r["part"] == "PLAIN" and not D[k]]
    print(line("  if the unopened lost everything", [Y[k] for k in P] + [-1.0] * len(lost), g(P) + g(lost)))
    print("WORDS mechanism: {} | money: {} | plain: {}".format(*z["words"]))
    with open(LANE / "results" / "sales.csv", "w", newline="") as f:
        o = csv.writer(f, lineterminator="\n")
        o.writerow("part platform ticker open free_share claimed gain_pct marked_share why".split())
        for k, r in enumerate(R):
            x = X.get(k, Y.get(k))
            o.writerow([r["part"], r["platform"], r["ticker"], r["open"], f"{D[k]['u']:.3f}" if D[k] else "", C.get(k, ""), f"{100 * x:.2f}" if x is not None else "",
                        f"{D[k]['marked']:.2f}" if D[k] else "", r["why"]])


if __name__ == "__main__":
    {"fetch": fetch, "count": count, "power": power, "run": run}[sys.argv[1]]()
