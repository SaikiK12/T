"""R1409 (M634), `experiments/kraken_samsung_v1/PREREG.md`: Samsung's contract sold on Kraken, whose buyers pay, and bought on trade.xyz (Hyperliquid). Hourly payments and prices, public.

usage: python scripts/run_kraken_samsung.py seen | power | fetch | read"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_two_clocks import ask  # noqa: E402  (Hyperliquid's public interface, frozen)

ROOT = Path(__file__).resolve().parent.parent
LANE, DATA, HELD = ROOT / "experiments/kraken_samsung_v1", ROOT / "data/kraken_samsung", ROOT / "data/kraken_hist/open"
START, END = pd.Timestamp("2026-10-01"), pd.Timestamp("2026-11-11")          # the days read; nothing after END is kept
HOUR, LOOK = 16, 7                                                            # hour (UTC) of the daily decision; days of payments it looks at
COST = 2 * (5 + 16) + 2 * (.9 + .75)                                          # bp of one leg, there and back: Kraken's fee and book, trade.xyz's fee and book
STAY, CASH, WAIT = 2.42, 1.21, 48                                             # bp a day under which the gap earns less than cash on two legs; cash; hours a fill may wait


def signal(gap, at):
    """Mean gap of the seven days before `at`, bp of one leg a day; positive when Kraken's buyers pay more. Not a number under six days of hours."""
    x = gap[(gap.index >= at - pd.Timedelta(days=LOOK)) & (gap.index < at)]
    return x.sum() / LOOK if len(x) >= 24 * (LOOK - 1) else np.nan


def fill(rho, at):
    """First hour at or after `at` in which both contracts traded: its end, and Kraken's price over trade.xyz's in bp (log)."""
    x = rho[(rho.index >= at) & (rho.index < at + pd.Timedelta(hours=WAIT))]
    return (x.index[0] + pd.Timedelta("1h"), x.iloc[0]) if len(x) else (None, np.nan)


def book(gap, rho, start, end, cost=COST, late=0):
    """Every day at HOUR: in, against the side whose buyers pay more, when seven days of the gap seen pay the round trip; out when the gap in our favour falls under STAY.
    A book still open is closed at the last common trade. Days' gains in bp of the capital (a leg is half of it), the trades, and the share of days held."""
    day = pd.Series(0., pd.date_range(start, end - pd.Timedelta("1D"), freq="D"))
    days, trades, side = {k: day.copy() for k in ("paid", "price", "cost", "held")}, [], 0
    rho = rho[(rho.index >= start) & (rho.index < end)]

    def close(since, base, side, until, last, why):
        h = gap[(gap.index >= since) & (gap.index < until)] * side
        days["paid"] = days["paid"].add(h.groupby(h.index.floor("D")).sum() / 2, fill_value=0)
        days["held"] = days["held"].add(h.groupby(h.index.floor("D")).count() / 24, fill_value=0)
        r = rho[(rho.index >= since) & (rho.index < until - pd.Timedelta("1h"))]
        m = pd.concat([pd.Series([base], [since]), r.groupby(r.index.floor("D")).last(), pd.Series([last], [until - pd.Timedelta("1h")])])
        for (_, a), (d, b) in zip(m.items(), list(m.items())[1:]):
            days["price"][d.floor("D")] -= side * (b - a) / 2
        for d in (since, until - pd.Timedelta("1h")):
            days["cost"][d.floor("D")] -= cost / 4
        trades.append({"in": since, "out": until, "side": side, "paid": h.sum(), "price": -side * (last - base), "cost": cost, "why": why})

    for d in day.index:
        at = d + pd.Timedelta(hours=HOUR)
        g = signal(gap, at - pd.Timedelta(hours=late))
        if side and side * g < STAY:
            until, last = fill(rho, at)
            if until is not None:
                close(since, base, side, until, last, "gap")
                side = 0
        if not side and np.isfinite(g) and abs(g) * LOOK >= cost and (not trades or trades[-1]["out"] <= at):
            since, base = fill(rho, at)
            side = int(np.sign(g)) if since is not None else 0
    if side:
        x = rho[rho.index >= since]
        if len(x):
            close(since, base, side, x.index[-1] + pd.Timedelta("1h"), x.iloc[-1], "end")
    o = pd.DataFrame(days)
    o["net"] = o.paid + o.price + o.cost
    return o, pd.DataFrame(trades)


def weekly(x):
    """Mean of a day and its t over the means of blocks of seven days from the first; a last block of five or six days counts too."""
    w = x.groupby((x.index - x.index[0]).days // 7).agg(["mean", "count"])
    w = w[w["count"] >= 5]["mean"]
    return x.mean(), w.mean() / w.std(ddof=1) * len(w) ** .5 if len(w) > 2 and w.std() > 0 else np.nan, len(w)


def word(o):
    """PAYS: the net of a day, closing included, is above cash with the weeks at 5%. ABSENT, read first: before costs it is not above cash. Else UNDECIDED."""
    if (o.paid + o.price).mean() <= CASH:
        return "ABSENT"
    m, t, n = weekly(o.net - CASH)
    return "PAYS" if m > 0 and t >= student.ppf(.95, n - 1) else "UNDECIDED"


def report(gap, rho, start, end, title):
    o, t = book(gap, rho, start, end)
    g = gap[(gap.index >= start) & (gap.index < end)]
    days = g.groupby(g.index.floor("D")).sum()
    print(f"{title}: {word(o)}; {len(o)} days, held {o.held.mean():.0%}; {len(t)} trades")
    print(f"  the gap itself, bp of one leg a day: mean {days.mean():+.1f}, middle {days.median():+.1f}, above zero {np.mean(days > 0):.0%}, without its three best days {days.sort_values()[:-3].mean():+.1f}")
    for k in ("paid", "price", "cost", "net"):
        print(f"  {k:6s} {o[k].mean():+6.2f} bp of the capital a day")
    m, z, n = weekly(o.net - CASH)
    print(f"  net above cash {m:+.2f} (t {z:+.2f}, {n} weeks); on 2,000 euros {.2 * o.net.mean():+.2f} euro a day, one leg = 1,000 (cash 0.24); worst day {o.net.min():+.0f} bp, worst week {o.net.rolling(7).sum().min():+.0f}, days above zero {np.mean(o.net > 0):.0%}, skew {o.net.skew():+.1f}")
    for name, x in (("twice the costs", book(gap, rho, start, end, 2 * COST)[0]), ("decided on payments a day old", book(gap, rho, start, end, late=24)[0])):
        print(f"  {name}: net {x.net.mean():+.2f}")
    print("  by week, net:", " ".join(f"{v:+.0f}" for v in o.net.groupby((o.index - o.index[0]).days // 7).sum()))
    for x in t.itertuples(index=False):
        print(f"  {x[0]:%d %b %Hh} to {x[1]:%d %b %Hh}: Kraken {'sold' if x.side > 0 else 'bought'}, payments {x.paid:+.0f}, prices {x.price:+.0f}, costs {-x.cost:.0f} bp of one leg ({x.why})")


def series(kr, xyz, c, x):
    """Hourly gap in bp (Kraken's rate less trade.xyz's; an hour missing on one side is left out) and Kraken's price over trade.xyz's, on hours in which both traded."""
    h = lambda t: pd.to_datetime(t, unit="ms").dt.floor("h")                 # noqa: E731
    one = lambda s: s[~s.index.duplicated()].sort_index()                    # noqa: E731
    gap = 1e4 * (one(pd.Series(kr.rate.to_numpy(float), h(kr.t))) - one(pd.Series(xyz.rate.to_numpy(float), h(xyz.t)))).dropna()
    c, x = c[c.volume.astype(float) > 0], x[x.v.astype(float) > 0]
    return gap, 1e4 * np.log(one(pd.Series(c.close.to_numpy(float), h(c.t))) / one(pd.Series(x.c.to_numpy(float), h(x.t)))).dropna()


def held():
    """September, already opened: the lab's files."""
    return series(pd.read_parquet(HELD / "funding/PF_SAMSUNGUSD.parquet"), pd.read_csv(ROOT / "data/two_clocks/SMSN_paid.csv"),
                  pd.read_parquet(HELD / "candles_1h/PF_SAMSUNGUSD.parquet"), pd.read_csv(ROOT / "data/two_clocks_1h/SMSN.csv"))


def seen():
    report(*held(), pd.Timestamp("2026-09-04"), pd.Timestamp("2026-09-29"), "September, already opened")


def power(runs=2000):
    """Chance of each word on 41 days if the payments are weeks of September drawn in blocks of three days, shrunk, and the price gap wanders as in September."""
    gap, rho = held()
    gap = gap[(gap.index >= "2026-09-04") & (gap.index < "2026-09-29")]
    d, rng, hours = gap.to_numpy().reshape(-1, 24), np.random.default_rng(1409), pd.date_range(START - pd.Timedelta(days=8), END, freq="h", inclusive="left")
    print(f"September: {d.sum(1).mean():+.1f} bp of one leg a day, price gap's spread {rho.std():.0f} bp an hour")
    for share in (1, .5, .25, 0):
        w = []
        for _ in range(runs // 4):
            i = np.concatenate([np.arange(k, k + 3) for k in rng.integers(0, len(d) - 2, 1 + len(hours) // 72)])[:len(hours) // 24]
            x = pd.Series(d[i].ravel(), hours) - (1 - share) * d.sum(1).mean() / 24
            w.append(word(book(x, pd.Series(rho.to_numpy()[rng.integers(len(rho), size=len(hours))], hours), START, END)[0]))
        print(f"share of September's gap {share}: PAYS {w.count('PAYS') / len(w):.0%}, UNDECIDED {w.count('UNDECIDED') / len(w):.0%}, ABSENT {w.count('ABSENT') / len(w):.0%}")


def get(url):
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=30))
        except OSError as e:
            err = e
            time.sleep(2 * (k + 1))
    raise err


def fetch():
    a, b = START - pd.Timedelta(days=9), END
    ms, cut = (lambda t: int(t.timestamp() * 1000)), (lambda x: x[(x.t >= ms(a)) & (x.t < ms(b))])   # noqa: E731
    DATA.mkdir(parents=True, exist_ok=True)
    k = pd.DataFrame(get("https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol=PF_SAMSUNGUSD")["rates"])
    k = pd.DataFrame({"t": pd.to_datetime(k.timestamp).dt.tz_localize(None).astype("datetime64[ms]").astype("int64"), "rate": k.relativeFundingRate})
    c, s = [], int(a.timestamp())
    while s < b.timestamp():
        c += get(f"https://futures.kraken.com/api/charts/v1/trade/PF_SAMSUNGUSD/1h?from={s}&to={min(s + 500 * 3600, int(b.timestamp()) - 1)}")["candles"]
        s += 500 * 3600
    c = pd.DataFrame([{"t": x["time"], "close": x["close"], "volume": x["volume"]} for x in c]).drop_duplicates("t")
    p, s = [], ms(a)
    while s < ms(b):
        x = ask({"type": "fundingHistory", "coin": "xyz:SMSN", "startTime": s, "endTime": ms(b) - 1}) or []
        p += x
        if len(x) < 500:
            break
        s = x[-1]["time"] + 1
    p = pd.DataFrame([{"t": x["time"], "rate": x["fundingRate"]} for x in p])
    x = pd.DataFrame([{"t": x["t"], "c": x["c"], "v": x["v"]} for x in ask({"type": "candleSnapshot", "req": {"coin": "xyz:SMSN", "interval": "1h", "startTime": ms(a), "endTime": ms(b) - 1}})])
    for name, y in (("kraken_paid", k), ("kraken_1h", c), ("xyz_paid", p), ("xyz_1h", x)):
        y = cut(y)
        y.to_csv(DATA / f"{name}.csv", index=False, lineterminator="\n")
        print(name, len(y), "rows, hours expected", int((b - a) / pd.Timedelta("1h")))


def read():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")
    if (LANE / "results/read.txt").exists():
        sys.exit("already read")
    gap, rho = series(*(pd.read_csv(DATA / f"{k}.csv") for k in ("kraken_paid", "xyz_paid", "kraken_1h", "xyz_1h")))
    n = ((gap.index >= START) & (gap.index < END)).sum()
    if n < .95 * (END - START) / pd.Timedelta("1h"):
        sys.exit(f"{n} hours of payments only")
    with open(LANE / "results/read.txt", "w") as f:
        sys.stdout = f
        report(gap, rho, START, END, "1 October to 10 November 2026, never opened")
        sys.stdout = sys.__stdout__
    print((LANE / "results/read.txt").read_text())


if __name__ == "__main__":
    if sys.argv[1:] in (["seen"], ["power"], ["fetch"], ["read"]):
        globals()[sys.argv[1]]()
    else:
        print(__doc__)
