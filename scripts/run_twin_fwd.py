"""R1404 (M631), `experiments/twin_weekend_fwd2/PREREG.md`: the week-end gap between near-twin contracts, at the prices one could really take.
Since November 2026 a robot records trade.xyz's books every hour (branch claude/xyz-books-data). Three moments, New York time: Friday 20:07, Sunday 16:07 (two hours before the markets reopen), Sunday 20:07.

usage: python scripts/run_twin_fwd.py check | power | look 1|2|3"""
import hashlib
import io
import json
import subprocess
import sys
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_xyzwknd_fwd import taker_fee_bp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LANE, BRANCH = ROOT / "experiments/twin_weekend_fwd2", "origin/claude/xyz-books-data"
PAIRS = {                                                                     # contracts, amounts per dollar, sign of the second (-1: quoted the other way round); R1402's
    "S&P / Nasdaq": (("SP500", "XYZ100"), (.63, .37), 1),
    "WTI / Brent": (("CL", "BRENTOIL"), (.48, .52), 1),
    "platinum / palladium": (("PLATINUM", "PALLADIUM"), (.51, .49), 1),
    "euro / yen": (("EUR", "JPY"), (.61, .39), -1),
}
BAR, SIZE, FIRST = 2, 5000, "2026-11-13"
LOOKS = {1: (13, "2027-02-09", .01), 2: (26, "2027-05-11", .02), 3: (39, "2027-08-10", .035)}   # week-ends, day from which it may be read, one-sided level
ENOUGH, CASH = 10, 1.21                                                       # traded week-ends needed for a word; bp of capital a day


@cache
def day(folder, d):
    r = subprocess.run(["git", "show", f"{BRANCH}:{folder}/{d}.csv"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        return None
    x = pd.read_csv(io.StringIO(r.stdout))
    x = x[x.dex == "xyz"].assign(coin=lambda y: y.coin.str.split(":").str[-1])
    return x.assign(hour=pd.to_datetime(x.ts, unit="ms").dt.floor("h")) if "ts" in x else x


def utc(t):
    return pd.Timestamp(t).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def seen(coin, hour):
    x = day("books", f"{hour:%Y-%m-%d}")
    x = None if x is None else x[(x.coin == coin) & (x.hour == hour)]
    return x.iloc[0] if x is not None and len(x) else None


def quote(coin, hour, need=("buy", "sell")):
    """The contract's book in that UTC hour: middle, cost of a 5,000 dollar purchase and sale in bp of it; None when a cost in `need` is blank."""
    r = seen(coin, hour)
    if r is None:
        return None
    q = {"mid": (r.bid + r.ask) / 2, "buy": r[f"buy_{SIZE}_bp"], "sell": r[f"sell_{SIZE}_bp"]}
    return q if np.isfinite([q[k] for k in ("mid", *need)]).all() else None


def funding(coin, hours):
    """What a purchase pays over those hours, bp; an hour without a record counts for zero."""
    r = [seen(coin, h) for h in hours]
    return 1e4 * sum(x.funding for x in r if x is not None and np.isfinite(x.funding))


def fee(coin, hour):
    """Taker fee of that day, bp a side; without that day's file, the last one of the week before."""
    for back in range(8):
        x = day("markets", f"{hour - pd.Timedelta(days=back):%Y-%m-%d}")
        if x is not None and (x.coin == coin).any():
            r = x[x.coin == coin].iloc[-1]
            return taker_fee_bp(r.growthMode, r.deployerFeeScale)
    return None


def both(coins, hour, needs=(("buy", "sell"),) * 2):
    q = [quote(c, hour, n) for c, n in zip(coins, needs)]
    return None if None in q else q


def trade(name, friday, decide=0, out=0):
    """One pair, one week-end: None without the quotes of Friday and Sunday; the gap, its cost seen at the entry, and the trade when the gap is BAR times that cost.
    `decide`: hours between the gap's reading and the entry; `out`: hours added before the exit. bp of the pair's amount."""
    coins, share, sign = PAIRS[name]
    start, enter, leave = utc(friday + pd.Timedelta(hours=20)), utc(friday + pd.Timedelta(days=2, hours=16)), utc(friday + pd.Timedelta(days=2, hours=20 + out))
    a, s, e = both(coins, start, ((), ())), both(coins, enter - pd.Timedelta(hours=decide), ((), ())), both(coins, enter)
    fees = [fee(c, enter) for c in coins]
    if None in (a, s, e) or None in fees:
        return None
    move = [1e4 * np.log(y["mid"] / x["mid"]) for x, y in zip(a, s)]
    gap = share[0] * move[0] - sign * share[1] * move[1]
    cost = sum(w * (2 * f + q["buy"] + q["sell"]) for w, f, q in zip(share, fees, e))
    row = {"friday": friday, "pair": name, "gap": gap, "cost_seen": cost, "traded": abs(gap) >= BAR * cost}
    if not row["traded"]:
        return row
    side = (-np.sign(gap), np.sign(gap) * sign)
    ends = [("buy", "sell") if d > 0 else ("sell", "buy") for d in side]
    for late in range(6):                                                     # the exit waits, hour by hour, for a price on both legs
        x = both(coins, leave + pd.Timedelta(hours=late), [[back] for _, back in ends])
        if x is not None:
            break
    else:
        return row | {"net": np.nan}
    hours = pd.date_range(enter, leave + pd.Timedelta(hours=late - 1), freq="h")
    price = net = held = 0.
    for c, w, d, f, i, o, (into, back) in zip(coins, share, side, fees, e, x, ends):
        got, paid = i["mid"] * (1 + d * i[into] / 1e4), o["mid"] * (1 - d * o[back] / 1e4)
        rate = funding(c, hours)
        price += w * d * 1e4 * (o["mid"] / i["mid"] - 1)
        held -= w * d * rate
        net += w * (d * 1e4 * (paid / got - 1) - f - fee(c, leave) - d * rate)
    return row | {"price": price, "funding": held, "net": net, "late": late}


def rows(fridays, **how):
    r = [trade(p, f, **how) for f in fridays for p in PAIRS]
    return pd.DataFrame([x for x in r if x is not None])


def weeks(d, col="net"):
    """A week-end's number: the plain mean of its trades."""
    d = d[d.traded & d.net.notna()] if len(d) else d
    return d.groupby("friday")[col].mean() if len(d) else pd.Series(dtype=float)


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


def word(x, look):
    """PAYS: above zero after everything, by the look's own bar. FADED: from the second look, a mean at or under zero. CONTINUE, or UNDECIDED at the last look, otherwise."""
    if len(x) >= ENOUGH and tstat(x) >= student.ppf(1 - LOOKS[look][2], len(x) - 1):
        return "PAYS"
    if look > 1 and len(x) >= ENOUGH and x.mean() <= 0:
        return "FADED"
    return "CONTINUE" if look < 3 else "UNDECIDED"


def line(name, x):
    if len(x) < 3:
        return f"{name:44s} {len(x)} week-ends"
    return f"{name:44s} {len(x):3d} week-ends: {x.mean():+6.1f} bp (t {tstat(x):+.2f}, deviation {x.std(ddof=1):.1f}), above zero {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, without the best {np.sort(x)[:-1].mean():+.1f}, skew {pd.Series(np.asarray(x)).skew():+.1f}"


def frozen():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def look(n, today=None):
    count, since, _ = LOOKS[n]
    if (today or f"{datetime.now(UTC):%Y-%m-%d}") < since:
        sys.exit(f"look {n} opens on {since}")
    frozen()
    path = LANE / f"results/look{n}.txt"
    if path.exists():
        sys.exit("already read")
    before = LANE / f"results/look{n - 1}.txt"
    if n > 1 and (not before.exists() or "CONTINUE" not in before.read_text().splitlines()[0]):
        sys.exit(f"look {n - 1} did not say CONTINUE")
    fridays = pd.date_range(FIRST, periods=count, freq="W-FRI")
    if day("books", f"{fridays[-1] + pd.Timedelta(days=3):%Y-%m-%d}") is None:
        sys.exit(f"the last week-end is not here: git fetch origin {BRANCH.removeprefix('origin/')}")
    d = rows(fridays)
    x = weeks(d)
    per_day = x.sum() / (7 * count)
    out = [f"look {n}, {count} week-ends to {fridays[-1]:%Y-%m-%d}: {word(x, n)}", line("after everything (decides)", x),
           f"a day, week-ends without a trade counted: {per_day:+.2f} bp of the amount; with pairs for 5 times the capital {5 * per_day:+.1f} bp, for 10 times {10 * per_day:+.1f} bp; cash {CASH}",
           line("the move of the middles alone", weeks(d, "price")), line("what funding added", weeks(d, "funding")),
           line("costs twice", 2 * x - weeks(d, "price") - weeks(d, "funding")), line("gap read an hour before the entry", weeks(rows(fridays, decide=1))), line("exit four hours later", weeks(rows(fridays, out=4)))]
    out += [line(f"  {p}", weeks(d[d.pair == p])) for p in PAIRS] + [line(f"  without {p}", weeks(d[d.pair != p])) for p in PAIRS]
    out.append(f"pairs with their quotes {len(d)} of {4 * count}, traded {int(d.traded.sum())}, with no exit {int((d.traded & d.net.isna()).sum())}")
    k = d[d.traded]
    out += [f"  {r.friday:%Y-%m-%d} {r.pair:22s} gap {r.gap:+7.1f}, cost seen {r.cost_seen:5.1f}, net {r.net:+7.1f}" for r in k.itertuples()]
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


def check():
    """Plumbing on the week-ends already recorded: hours present and costs. No price, no gap, no gain."""
    for f in pd.date_range(FIRST, datetime.now(UTC).date(), freq="W-FRI"):
        t = [utc(f + pd.Timedelta(hours=h)) for h in (20, 64, 68)]
        if t[2] > pd.Timestamp(datetime.now(UTC)).tz_localize(None):
            break
        got = {p: [both(PAIRS[p][0], h) is not None for h in t] for p in PAIRS}
        cost = {p: sum(w * (2 * fee(c, t[1]) + quote(c, t[1])["buy"] + quote(c, t[1])["sell"]) for c, w in zip(*PAIRS[p][:2])) for p in PAIRS if got[p][1]}
        print(f"{f:%Y-%m-%d}: hours {' '.join(f'{x:%d/%H}' for x in t)} UTC, full books {sum(map(sum, got.values()))} of 12; cost in and out seen on Sunday: " + ", ".join(f"{p} {c:.1f}" for p, c in cost.items()))


def power(draws=4000):
    """The words' chances when a share of what R1402 left on the four pairs is real: week-ends drawn from the 36 already read, and from the last 18 alone."""
    import run_twin_weekend as R
    spec = {**{p: R.PAIRS[p] for p in PAIRS}}
    k = R.trades(pd.concat([R.pair_rows(p, v, R.COUNTED.get(p, R.FRESH).union(R.SUMMER)) for p, v in spec.items()], ignore_index=True))
    net, rng = R.weeks(k, "net"), np.random.default_rng(1403)
    for name, x in (("the 36 week-ends read", net), ("the 18 from 10 July", net[net.index > "2026-07-06"])):
        print(line(name, x))
        for share in (1, .5, .25, 0):
            v = x.to_numpy() - (1 - share) * x.mean()
            tally = {}
            for _ in range(draws):
                z = pd.Series(rng.choice(v, 39))
                for n, (count, *_) in LOOKS.items():
                    w = word(z[:count], n)
                    if w != "CONTINUE":
                        break
                tally[w, n] = tally.get((w, n), 0) + 1 / draws
            pays = [tally.get(("PAYS", n), 0) for n in LOOKS]
            print(f"  {share:.0%} of it real: PAYS {sum(pays):.0%} (looks {', '.join(f'{p:.0%}' for p in pays)}), FADED {sum(v for (w, _), v in tally.items() if w == 'FADED'):.0%}, UNDECIDED {tally.get(('UNDECIDED', 3), 0):.0%}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["look"] and a[1:] in (["1"], ["2"], ["3"]):
        look(int(a[1]))
    elif a in (["check"], ["power"]):
        globals()[a[0]]()
    else:
        sys.exit(__doc__)
