"""R1410 (M635), `experiments/letf_close_v1/PREREG.md`: funds at twice the daily move of Samsung and SK Hynix push them too far at Seoul's close; bet against last night's New York move
from that close to the next one. Contracts of trade.xyz (Hyperliquid), hourly candles and payments, public.

usage: python scripts/run_letf_close.py seen | power | fetch | read"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_two_clocks import NEW_YORK_SHUT, SEOUL_SHUT, ask  # noqa: E402  (frozen: calendars and Hyperliquid's public interface)

ROOT = Path(__file__).resolve().parent.parent
LANE, DATA = ROOT / "experiments/letf_close_v1", ROOT / "data/letf_close"
PAIR, NEWS, OTHER = ("SMSN", "SKHX"), "XYZ100", ("HYUNDAI",)                  # the two shares with funds; the Nasdaq contract; a Korean share without a fund
SHUT = SEOUL_SHUT.union(pd.to_datetime(["2026-10-05", "2026-10-09"]))
SEEN, FRESH = ("2026-06-01", "2026-07-31"), ("2026-08-03", "2026-11-10")      # Seoul days, first and last closes used
FULL, HEDGE, COST = .01, 1.6, 8.                                              # New York move of a full bet; dollars of Nasdaq per dollar of shares; bp of the shares, there and back, all legs
WAIT = pd.Timedelta("3h")                                                     # a price older than this is missing


def seoul(first, last):
    return [d for d in pd.bdate_range(first, last) if d not in SHUT]


def new_york_close(day):
    """The last close of New York before Seoul opens on `day`, in UTC."""
    d = day - pd.Timedelta("1D")
    while d.dayofweek > 4 or d in NEW_YORK_SHUT:
        d -= pd.Timedelta("1D")
    return (d + pd.Timedelta("16h")).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def at(s, t):
    """Last price at `t` (prices are indexed by the end of their hour)."""
    x = s[(s.index <= t) & (s.index > t - WAIT)]
    return x.iloc[-1] if len(x) else np.nan


def table(price, paid, first, last, shares=PAIR):
    """One row per Seoul close t that has one before and one after: New York's move known that morning, the weight against it, the gain to the next close, bp per dollar of shares."""
    days, rows, shut = seoul(first, last), [], pd.Timedelta("7h")            # 16:00 in Seoul, the first hourly mark after the 15:30 close
    for a, d, b in zip(days, days[1:], days[2:]):
        n0, n1, n2 = (at(price[NEWS], new_york_close(x)) for x in (a, d, b))
        t0, t1, t2 = a + shut, d + shut, b + shut
        move, after = n1 / n0 - 1, n2 / n1 - 1
        w = -np.clip(move / FULL, -1, 1)
        got = np.mean([at(price[c], t2) / at(price[c], t1) - 1 for c in shares])
        led = np.mean([at(price[c], t1) / at(price[c], t0) - 1 for c in shares])
        hedge = at(price[NEWS], t2) / at(price[NEWS], t1) - 1
        due = lambda c: paid[c][(paid[c].index > t1) & (paid[c].index <= t2)].sum()   # noqa: E731,B023  buyers pay
        carry = -(np.mean([due(c) for c in shares]) - HEDGE * due(NEWS))
        rows.append({"day": d, "move": move, "after": after, "same": led, "next": got, "w": w, "alone": 1e4 * w * got, "hedge": -1e4 * w * HEDGE * hedge,
                     "paid": 1e4 * w * carry, "cost": -abs(w) * COST})
    o = pd.DataFrame(rows).set_index("day")
    o["gross"] = o.alone + o.hedge + o.paid
    o["net"] = o.gross + o.cost
    return o


def weekly(x):
    """Mean of a day and its t over calendar weeks (sums of days, their mean against their spread)."""
    x = x.dropna()
    w = x.groupby(x.index - pd.to_timedelta(x.index.dayofweek, unit="D")).sum()
    return x.mean(), w.mean() / w.std(ddof=1) * len(w) ** .5, len(w)


def word(o):
    """GONE, read first: nothing before costs. PAYS: net above zero with weeks at 5%, one-sided. Else UNDECIDED."""
    if not o.gross.mean() > 0:
        return "GONE"
    m, t, n = weekly(o.net)
    return "PAYS" if m > 0 and t >= student.ppf(.95, n - 1) else "UNDECIDED"


def slope(o):
    """The paper's line: next day's gain on last night's move, the next night's move held apart. Slope and its t (White)."""
    x = o[["next", "move", "after"]].dropna()
    a = np.column_stack([np.ones(len(x)), x.move, x.after])
    b = np.linalg.lstsq(a, x.next, rcond=None)[0]
    u, i = x.next.to_numpy() - a @ b, np.linalg.inv(a.T @ a)
    return b[1], b[1] / (i @ (a.T * u ** 2) @ a @ i)[1, 1] ** .5


def report(price, paid, span, title):
    o = table(price, paid, *span)
    m, t, n = weekly(o.net)
    print(f"{title}: {word(o)}; {o.net.notna().sum()} days in {n} weeks, {o.net.isna().sum()} without a price; mean bet {o.w.abs().mean():.2f}")
    print(f"  net {m:+.1f} bp of the shares a day (t {t:+.2f}); shares alone {o.alone.mean():+.1f}, hedge {o.hedge.mean():+.1f}, payments {o.paid.mean():+.1f}, costs {o.cost.mean():+.1f}; twice the costs {(o.net + o.cost).mean():+.1f}")
    x = o.net.dropna().sort_values()
    print(f"  won {np.mean(x > 0):.0%}, spread of a day {x.std():.0f}, skew {x.skew():+.1f}, worst {x.iloc[0]:+.0f}, best {x.iloc[-1]:+.0f}; without the three best {x.iloc[:-3].mean():+.1f}, without the three worst {x.iloc[3:].mean():+.1f}")
    # 2,000 euros: 1,000 of shares and 1,600 of Nasdaq on one account, 1.3 dollar of positions a dollar
    e = o.net / 10 * 5 / 7
    print(f"  on 2,000 euros with 1,000 of shares: {e.mean():+.2f} euro a calendar day (cash 0.24), worst day {o.net.min() / 10:+.0f}, worst four weeks {(o.net / 10).rolling(20).sum().min():+.0f} euros")
    b, z = slope(o)
    same = np.polyfit(*o[["move", "same"]].dropna().to_numpy().T, 1)[0]
    print(f"  the paper's line: same day {same:+.2f}, next day {b:+.2f} (t {z:+.1f})")
    for c in PAIR + OTHER:
        y = table(price, paid, *span, shares=(c,))
        print(f"    {c:8s} net {y.net.mean():+7.1f} (t {weekly(y.net)[1]:+.2f}), next day's line {slope(y)[0]:+.2f} (t {slope(y)[1]:+.1f}), spread of its day {1e4 * y.same.std():.0f} bp")
    print("  by month:", ", ".join(f"{k:%b} {v.mean():+.0f} ({len(v)} d)" for k, v in o.net.dropna().groupby(pd.Grouper(freq="MS"))))
    print("  after a fall in New York", f"{o.net[o.move < 0].mean():+.0f}", "after a rise", f"{o.net[o.move > 0].mean():+.0f}", "| moves of 1% or more", f"{o.net[o.move.abs() >= FULL].mean():+.0f} ({(o.move.abs() >= FULL).sum()} d)", "smaller", f"{o.net[o.move.abs() < FULL].mean():+.0f}")
    return o


def load(span):
    a, b = pd.Timestamp(span[0]) - pd.Timedelta("5D"), pd.Timestamp(span[1]) + pd.Timedelta("8h")
    price, paid = {}, {}
    for c in PAIR + (NEWS,) + OTHER:
        k, f = pd.read_csv(DATA / f"{c}.csv"), pd.read_csv(DATA / f"{c}_paid.csv")
        k = k[k.v > 0]
        s = pd.Series(k.c.to_numpy(float), pd.to_datetime(k.t, unit="ms") + pd.Timedelta("1h"))
        p = pd.Series(f.rate.to_numpy(float), pd.to_datetime(f.t, unit="ms").dt.round("h"))
        price[c], paid[c] = s[(s.index >= a) & (s.index <= b)], p[(p.index >= a) & (p.index <= b)]
    return price, paid


def seen():
    report(*load(SEEN), SEEN, "June and July 2026, the paper's own months")


def power(runs=2000):
    """Chance of each word on the fresh days: blocks of five days of June and July drawn with their bets, in a ring, the mean gain shrunk, the spread of a day as it was or halved."""
    o, rng, n = table(*load(SEEN), *SEEN).dropna(), np.random.default_rng(1410), len(table_days(FRESH))
    g, w = o.gross.to_numpy(), o.w.abs().to_numpy()
    days = pd.DatetimeIndex(table_days(FRESH))
    for size in (1, .5):
        for share in (1, .5, .25, 0):
            got = []
            for _ in range(runs):
                i = (np.arange(5) + rng.integers(0, len(g), (1 + n // 5, 1))).ravel()[:n] % len(g)
                x = share * g.mean() + size * (g[i] - g.mean())
                got.append(word(pd.DataFrame({"gross": x, "net": x - COST * w[i]}, index=days)))
            print(f"spread x {size}, share of the gain {share}: " + ", ".join(f"{k} {got.count(k) / runs:.0%}" for k in ("PAYS", "UNDECIDED", "GONE")))


def table_days(span):
    return seoul(*span)[1:-1]


def fetch(span=None):
    first, last = span or (SEEN if sys.argv[-1] == "seen" else FRESH)
    ms = lambda t: int(pd.Timestamp(t).timestamp() * 1000)                   # noqa: E731
    a, b = max(ms(pd.Timestamp(first) - pd.Timedelta("5D")), ms("2026-05-30")), ms(pd.Timestamp(last) + pd.Timedelta("7h"))   # the last hour kept ends at the last close used
    DATA.mkdir(parents=True, exist_ok=True)
    for c in PAIR + (NEWS,) + OTHER:
        for k in range(6):
            x = ask({"type": "candleSnapshot", "req": {"coin": f"xyz:{c}", "interval": "1h", "startTime": a, "endTime": b - 1}})
            if x:
                break
            time.sleep(3)
        x = pd.DataFrame([{"t": y["t"], "c": y["c"], "v": y["v"]} for y in x])
        rows, s = [], a
        while s < b:
            y = ask({"type": "fundingHistory", "coin": f"xyz:{c}", "startTime": s, "endTime": b - 1}) or []
            rows += [(z["time"], z["fundingRate"]) for z in y]
            if len(y) < 500:
                break
            s = y[-1]["time"] + 1
        f = pd.DataFrame(rows, columns=["t", "rate"])
        for name, y in ((c, x), (f"{c}_paid", f)):
            old = [pd.read_csv(DATA / f"{name}.csv")] if (DATA / f"{name}.csv").exists() else []
            pd.concat(old + [y[(y.t >= a) & (y.t < b)]]).drop_duplicates("t").sort_values("t").to_csv(DATA / f"{name}.csv", index=False, lineterminator="\n")
        print(c, len(x), "hours,", len(f), "payments, expected", (b - a) // 3_600_000)


def read():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")
    if (LANE / "results/read.txt").exists():
        sys.exit("already read")
    price, paid = load(FRESH)
    short = [c for c in PAIR + (NEWS,) if len(price[c]) < .9 * (pd.Timestamp(FRESH[1]) - pd.Timestamp(FRESH[0])) / pd.Timedelta("1h")]
    if short:
        sys.exit(f"hours missing: {short}")
    with open(LANE / "results/read.txt", "w") as f:
        sys.stdout = f
        report(price, paid, FRESH, "3 August to 10 November 2026, after the paper's last day")
        sys.stdout = sys.__stdout__
    print((LANE / "results/read.txt").read_text())


if __name__ == "__main__":
    if sys.argv[1:] in (["seen"], ["power"], ["fetch"], ["fetch", "seen"], ["read"]):
        globals()[sys.argv[1]]()
    else:
        print(__doc__)
