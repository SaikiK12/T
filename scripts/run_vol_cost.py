"""R596: on Hyperliquid's perpetual on bitcoin's 30-day volatility (mkts:BVIV), what does one side cost, crossing the book or waiting in it?
Protocol: experiments/vol_cost_v1/PREREG.md. Public, no key, no order. The journal is not looked at before the dates of the protocol; `record` prints counts only.

usage: python scripts/run_vol_cost.py record      one line of the book, and the traded minutes since the last call (the venue keeps three days and a half)
       python scripts/run_vol_cost.py look 1|2    refused before its date"""
import csv
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments/vol_cost_v1"
BOOK, MINUTES = LANE / "journal/book.csv", LANE / "journal/minutes.csv"
API, COIN, USD = "https://api.hyperliquid.xyz/info", "mkts:BVIV", 1000.0
TAKER, MAKER, WAIT, MIN = 9e-4, 3e-4, 720, 60_000                                # fees; minutes an order waits; a minute in ms
LOOKS = {1: ("2027-01-25", 60, 20), 2: ("2027-04-05", 200, 60)}                   # not before; fewest records; fewest days
CHEAP = 35e-4
FIELDS = ["t", "bid", "ask", "sell", "buy"]


def post(**body):
    import requests
    for k in range(4):
        r = requests.post(API, json=body, timeout=30)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (k + 1))
    r.raise_for_status()


def through(levels, usd=USD):
    """Average price of an order for so many dollars; missing if the levels shown do not hold it."""
    left, units, paid = usd, 0., 0.
    for p, z in levels:
        x = min(left, p * z)
        units, paid, left = units + x / p, paid + x, left - x
        if left <= 1e-9:
            return paid / units
    return float("nan")


def append(path, fields, rows):
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(fields)
        w.writerows(rows)


def record():
    b = post(type="l2Book", coin=COIN)
    bids, asks = ([(float(x["px"]), float(x["sz"])) for x in s] for s in b["levels"])
    append(BOOK, FIELDS, [[b["time"], bids[0][0], asks[0][0], round(through(bids), 5), round(through(asks), 5)]])
    held = pd.read_csv(MINUTES).t if MINUTES.exists() else []
    last = int(max(held)) if len(held) else 0
    k = post(type="candleSnapshot", req=dict(coin=COIN, interval="1m", startTime=max(last + 1, b["time"] - 5000 * MIN), endTime=b["time"]))
    new = [[r["t"], r["h"], r["l"], r["v"]] for r in k if float(r["v"]) > 0 and r["t"] > last and r["t"] + MIN <= b["time"]]     # whole minutes only
    append(MINUTES, ["t", "high", "low", "volume"], new)
    print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC: {len(pd.read_csv(BOOK))} lines of the book, {len(pd.read_csv(MINUTES))} traded minutes ({len(new)} new); not looked at before {LOOKS[1][0]}")


def sides(book, minutes, strict=True):
    """One row a record: what a sale and a purchase of 1,000 dollars cost against the middle of the book then, crossing at once, and waiting twelve hours at the best price of one's own side.
    An order that waits is served once the minutes wholly beyond its price (strict; otherwise: that go beyond it) add up to its size; if not, it crosses at the first record after its twelve hours whose book holds the order."""
    t, hi, lo = minutes.t.to_numpy(), minutes.high.to_numpy(float), minutes.low.to_numpy(float)
    usd = minutes.volume.to_numpy(float) * lo
    over, under = (lo, hi) if strict else (hi, lo)
    full = book.dropna(subset=["sell", "buy"])
    out = []
    for i, r in enumerate(book.itertuples()):
        mid, end = (r.bid + r.ask) / 2, r.t + WAIT * MIN
        later = full[full.t >= end]
        if not len(later) or later.t.iloc[0] > end + 12 * 60 * MIN or np.isnan([r.sell, r.buy]).any():
            continue
        q = later.iloc[0]
        k = (t >= r.t) & (t + MIN <= end)
        sold, bought = usd[k & (over > r.ask)].sum() >= USD, usd[k & (under < r.bid)].sum() >= USD
        sale = r.ask * (1 - MAKER) if sold else q.sell * (1 - TAKER)
        purchase = r.bid * (1 + MAKER) if bought else q.buy * (1 + TAKER)
        out.append((r.t, 1 - r.sell * (1 - TAKER) / mid, r.buy * (1 + TAKER) / mid - 1, 1 - sale / mid, purchase / mid - 1, sold, bought))
    d = pd.DataFrame(out, columns=["t", "cross_sale", "cross_purchase", "wait_sale", "wait_purchase", "sold", "bought"])
    return d.assign(cross=(d.cross_sale + d.cross_purchase) / 2, wait=(d.wait_sale + d.wait_purchase) / 2, day=pd.to_datetime(d.t, unit="ms").dt.normalize())


def estimate(x, day):
    """Mean of the days' means and its error, days two apart taken as linked."""
    d = x.groupby(day).mean().to_numpy()
    e = d - d.mean()
    return d.mean(), np.sqrt((e @ e + 2 * sum((1 - j / 3) * (e[j:] @ e[:-j]) for j in (1, 2))) / len(d) / (len(d) - 1))


def word(m, e):
    return "CHEAP" if m + 1.65 * e <= CHEAP else "DEAR" if m - 1.65 * e > CHEAP else "UNDECIDED"


def cut(book, minutes, day, few, days):
    """The records of a look: all that the journal held on its date, or on the first later day with enough of them."""
    for c in pd.date_range(day, pd.to_datetime(book.t.max(), unit="ms").normalize()):
        ms = c.value // 10**6
        b, m = book[book.t < ms], minutes[minutes.t < ms]
        s = sides(b, m)
        if len(s) >= few and s.day.nunique() >= days:
            return s, sides(b, m, strict=False)
    raise AssertionError("not enough records yet")


def look(n):
    day, few, days = LOOKS[n]
    assert f"{datetime.now(timezone.utc):%Y-%m-%d}" >= day, f"sealed until {day}"
    sha = hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest()
    assert sha == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    for f, x in __import__("json").loads((LANE / "inputs.json").read_text()).items():
        assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == x, f
    out = LANE / f"results/look{n}.txt"
    assert not out.exists(), "this look has been read"
    assert n == 1 or "ANSWER: UNDECIDED" in (LANE / "results/look1.txt").read_text(), "the first look has answered"
    s, loose = cut(pd.read_csv(BOOK), pd.read_csv(MINUTES), day, few, days)
    (mw, ew), (mc, ec), (ml, el) = estimate(s.wait, s.day), estimate(s.cross, s.day), estimate(loose.wait, loose.day)
    out.write_text(f"ANSWER: {word(mw, ew)}. {len(s)} records, {s.day.nunique()} days. One side of {USD:.0f} dollars, bp against the middle: waiting {1e4 * mw:+.0f} (error {1e4 * ew:.0f}), crossing {1e4 * mc:+.0f} (error {1e4 * ec:.0f}); waiting, served more easily {1e4 * ml:+.0f} (error {1e4 * el:.0f}, sales {loose.sold.mean():.0%}, purchases {loose.bought.mean():.0%})\n"
        f"  served while waiting: sales {s.sold.mean():.0%}, purchases {s.bought.mean():.0%}; waiting, sale {1e4 * s.wait_sale.mean():+.0f}, purchase {1e4 * s.wait_purchase.mean():+.0f}; "
          f"when served {1e4 * pd.concat([s.wait_sale[s.sold], s.wait_purchase[s.bought]]).mean():+.0f}, when not {1e4 * pd.concat([s.wait_sale[~s.sold], s.wait_purchase[~s.bought]]).mean():+.0f}\n")
    print(out.read_text())


if __name__ == "__main__":
    record() if sys.argv[1] == "record" else look(int(sys.argv[2]))
