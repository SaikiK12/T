"""R1406 (M632), `experiments/two_clocks_fwd/PREREG.md`: R1405's rule on Korea's fund against Samsung and SK hynix, on nights that had no part in its choice.
Look 1: candles of 1 October to 10 November 2026. Looks 2 and 3 add the nights since 17 November, at the quotes a robot records every hour (branch claude/xyz-books-data).

usage: python scripts/run_two_clocks_fwd.py power | look 1|2|3"""
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_fwd as q  # noqa: E402  (R1404's readers of the recorded books, frozen)
import run_two_clocks as r  # noqa: E402  (R1405's rule, frozen)

ROOT = Path(__file__).resolve().parent.parent
LANE, DATA = ROOT / "experiments/two_clocks_fwd", ROOT / "data/two_clocks_fwd"
COINS = ("EWY", "SMSN", "SKHX")
SEOUL_SHUT = r.SEOUL_SHUT.union(pd.to_datetime(["2026-10-05", "2026-10-09", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-08", "2027-02-09", "2027-03-01"]))
NEW_YORK_SHUT = r.NEW_YORK_SHUT.union(pd.to_datetime(["2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26"]))
LOOKS = {1: ("2026-11-10", "2026-12-25", .01), 2: ("2027-02-05", "2027-02-09", .02), 3: ("2027-04-30", "2027-05-11", .025)}   # last opening, day from which it may be read, one-sided level
CANDLES, QUOTES = ("2026-10-01", "2026-11-10"), "2026-11-17"                  # openings read on candles; first opening read on quotes
WAIT = 120                                                                    # hours an exit may wait for a record with every leg
ENOUGH, CASH = 10, 1.21                                                       # nights needed for a word; bp of capital a day


def fetch(last):
    """Four-hour candles to 08:00 UTC of the last opening's day: prices of look 1, and the fund's shares for every look."""
    DATA.mkdir(parents=True, exist_ok=True)
    stop = int((pd.Timestamp(last) + pd.Timedelta("8h")).timestamp() * 1000)
    for coin in COINS:
        k = r.ask({"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "4h", "startTime": 1_760_000_000_000, "endTime": stop - 1}})
        k = pd.DataFrame([{"t": x["t"], "o": float(x["o"]), "c": float(x["c"]), "v": float(x["v"])} for x in k])
        k[k.t < stop].to_csv(DATA / f"{coin}.csv", index=False, lineterminator="\n")


def candles():
    close, start = {}, {}
    for coin in COINS:
        k = pd.read_csv(DATA / f"{coin}.csv")
        k = k[k.v > 0]
        t = pd.to_datetime(k.t, unit="ms")
        close[coin], start[coin] = pd.Series(k.c.to_numpy(), t + r.BAR), pd.Series(k.o.to_numpy(), t)
    return pd.DataFrame(close), pd.DataFrame(start)


def openings(first, last):
    """R1405's list of openings with the longer calendars: Seoul's trading days with the one before, when New York held a session in between."""
    days = [d for d in pd.bdate_range("2026-09-01", last) if d not in SEOUL_SHUT]
    return [(d, p) for p, d in zip(days, days[1:]) if d >= pd.Timestamp(first) and any(x not in NEW_YORK_SHUT for x in pd.bdate_range(p, d - pd.Timedelta("1D")))]


def on_candles(close, start, first=CANDLES[0], last=CANDLES[1]):
    """R1405's trade, unchanged, without the payments between the contracts (sealed there until January; they were nil on average)."""
    out = []
    for day, before in openings(first, last):
        a, e, x = before + pd.Timedelta("8h"), day - pd.Timedelta("4h"), day + pd.Timedelta("4h")
        w = r.legs("EWY", close, a) if a in close.index else None
        if w is None or e not in close.index or not {e, x} <= set(start.index):
            continue
        k = list(w.index)
        gap = 1e4 * float(w @ np.log(close.loc[e, k] / close.loc[a, k]))
        after = 1e4 * float(w @ (start.loc[x, k] / start.loc[e, k] - 1))
        if np.isfinite([gap, after]).all() and abs(gap) >= r.MOVE:
            cost = float(sum(abs(w[c]) * (sum(r.HALF[c]) + 2 * r.FEE) for c in k))
            out.append({"day": day, "gap": gap, "price": -np.sign(gap) * after, "net": -np.sign(gap) * after - cost})
    return pd.DataFrame(out, columns=["day", "gap", "price", "net"])


def on_quotes(close, last, first=QUOTES):
    """The same trade at recorded quotes: distance between the middles of the 08:00 and 20:00 UTC records, entry at the cost of 5,000 dollars in that record, exit in the 04:00 record or the first later one that has every leg."""
    out = []
    for day, before in openings(first, last):
        a, e, x = before + pd.Timedelta("8h"), day - pd.Timedelta("4h"), day + pd.Timedelta("4h")
        w = r.legs("EWY", close, a)
        if w is None:
            continue
        w = w[w != 0]
        k = list(w.index)
        was, now, fees = q.both(k, a, [()] * len(k)), q.both(k, e, [("buy", "sell")] * len(k)), [q.fee(c, e) for c in k]
        if was is None or now is None or None in fees:
            continue
        gap = float(sum(w[c] * 1e4 * np.log(n["mid"] / p["mid"]) for c, p, n in zip(k, was, now)))
        if abs(gap) < r.MOVE:
            continue
        side = [-np.sign(gap) * np.sign(w[c]) for c in k]
        for late in range(WAIT):
            then = q.both(k, x + pd.Timedelta(hours=late), [("sell",) if d > 0 else ("buy",) for d in side])
            if then is not None:
                break
        else:
            out.append({"day": day, "gap": gap, "price": np.nan, "net": np.nan})
            continue
        hours = pd.date_range(e, x + pd.Timedelta(hours=late - 1), freq="h")
        price = net = 0.
        for c, d, f, i, o in zip(k, side, fees, now, then):
            s = abs(w[c])
            got, back = i["mid"] * (1 + d * i["buy" if d > 0 else "sell"] / 1e4), o["mid"] * (1 - d * o["sell" if d > 0 else "buy"] / 1e4)
            price += s * d * 1e4 * (o["mid"] / i["mid"] - 1)
            net += s * (d * 1e4 * (back / got - 1) - f - q.fee(c, e) - d * q.funding(c, hours))
        out.append({"day": day, "gap": gap, "price": price, "net": net})
    return pd.DataFrame(out, columns=["day", "gap", "price", "net"])


def word(x, look):
    """PAYS: above zero after costs by the look's own bar, weeks as blocks. FADED: from the second look, a mean at or under zero. CONTINUE, or UNDECIDED at the last look, otherwise."""
    if len(x) >= ENOUGH:
        t, n = r.tweek(x)
        if t >= student.ppf(1 - LOOKS[look][2], n - 1):
            return "PAYS"
        if look > 1 and x.mean() <= 0:
            return "FADED"
    return "CONTINUE" if look < 3 else "UNDECIDED"


def power(runs=4000):
    """Odds of each word for a true gain a night, with the noise of R1405's nights from June (its own mean removed, whole weeks drawn at random, so nights of one week stay together)."""
    b = r.trades(*r.load())
    b = b[(b.line == "EWY") & (b.day >= "2026-06-01")]
    noise = (b.net - b.net.mean()).to_numpy()
    blocks = [noise[i] for i in b.groupby(b.day.dt.to_period("W-SUN").to_numpy()).indices.values()]
    count = [len(openings(CANDLES[0], CANDLES[1])), len(openings(QUOTES, LOOKS[2][0])), len(openings("2027-02-08", LOOKS[3][0]))]
    weeks = [len({d.to_period("W-SUN") for d, _ in openings(*z)}) for z in ((CANDLES[0], CANDLES[1]), (QUOTES, LOOKS[2][0]), ("2027-02-08", LOOKS[3][0]))]
    print(f"openings added at each look {count}, weeks {weeks}; noise of a night {noise.std():.0f} bp, {len(noise)} nights in {len(blocks)} weeks")
    rng = np.random.default_rng(1406)
    for true in (22.6, 15, 11.3, 5, 0, -3.7):
        ends = []
        for _ in range(runs):
            x, monday, said = [], pd.Timestamp("2026-10-05"), []
            for k in (1, 2, 3):
                for _ in range(weeks[k - 1]):
                    s = rng.choice([-1, 1]) * blocks[rng.integers(len(blocks))] + true
                    x.append(pd.Series(s, [monday + pd.Timedelta(days=i) for i in range(len(s))]))
                    monday += pd.Timedelta("7D")
                said.append(word(pd.concat(x), k))
                if said[-1] != "CONTINUE":
                    break
            ends.append((said[-1], len(said)))
        e = pd.DataFrame(ends, columns=["word", "look"])
        pays = [((e.word == "PAYS") & (e.look <= k)).mean() for k in (1, 2, 3)]
        print(f"true gain {true:+5.1f} bp a night: PAYS by look 1, 2, 3: " + ", ".join(f"{p:.0%}" for p in pays) + f"; FADED {np.mean(e.word == 'FADED'):.0%}; UNDECIDED {np.mean(e.word == 'UNDECIDED'):.0%}")


def frozen():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def look(n):
    last, since, _ = LOOKS[n]
    if f"{datetime.now(UTC):%Y-%m-%d}" < since:
        sys.exit(f"look {n} opens on {since}")
    frozen()
    path, before = LANE / f"results/look{n}.txt", LANE / f"results/look{n - 1}.txt"
    if path.exists():
        sys.exit("already read")
    if n > 1 and (not before.exists() or before.read_text().splitlines()[0].endswith("FADED")):
        sys.exit(f"look {n - 1} is missing or said FADED")
    if n > 1 and q.day("books", last) is None:
        sys.exit("the last night is not here: git fetch origin claude/xyz-books-data")
    fetch(last)
    close, start = candles()
    b = on_candles(close, start)
    if n > 1:
        b = pd.concat([b, on_quotes(close, last)], ignore_index=True)
    lost = int(b.net.isna().sum())
    b = b.dropna()
    x = b.set_index("day").net
    could = openings(*CANDLES) + (openings(QUOTES, last) if n > 1 else [])
    span = (pd.Timestamp(CANDLES[1]) - pd.Timestamp(CANDLES[0])).days + 1 + ((pd.Timestamp(last) - pd.Timestamp(QUOTES)).days + 1 if n > 1 else 0)
    p = b.set_index("day")
    out = [f"look {n}, openings to {last}: {word(x, n)}", r.line_of("after costs (decides)", x), r.line_of("the prices alone, before costs", p.price),
           f"openings that could trade {len(could)}, traded {len(x)}, entered without an exit {lost}; a calendar day {x.sum() / span:+.1f} bp of the capital at one dollar of legs a dollar, cash {CASH}; share of the distance given back {p.price.sum() / p.gap.abs().sum():+.2f}"]
    if len(x) > 3:
        out.append(r.line_of("without the best night", x.drop(x.idxmax())))
    if n > 1:
        out += [r.line_of("nights on candles", x[x.index <= CANDLES[1]]), r.line_of("nights at recorded quotes", x[x.index >= QUOTES])]
    out += [r.line_of(f"  {m}", y) for m, y in x.groupby(x.index.to_period("M"))]
    out += [f"  {d:%Y-%m-%d} distance {g:+7.1f}, prices {y:+7.1f}, after costs {z:+7.1f}" for d, g, y, z in b.itertuples(index=False)]
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    if sys.argv[1:] == ["power"]:
        power()
    elif len(sys.argv) == 3 and sys.argv[1] == "look" and sys.argv[2] in "123":
        look(int(sys.argv[2]))
    else:
        print(__doc__)
