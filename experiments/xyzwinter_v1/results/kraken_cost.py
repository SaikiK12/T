"""KRKWK1, 2026-12-25: what crossing Kraken's book cost at the hours of the week-end rule, February to November 2026, and what trade.xyz's own moves (already read) would leave at those costs.
No move of a Kraken price is read: `cost` keeps the width of the book only. Kraken's public book history (futures.kraken.com/api/charts/v1/analytics/<contract>/orderbook)
has one picture every five minutes; the one labelled t is taken in the last minute of [t, t + 5 min), checked against raw trades of 23 September 2026.
usage: python experiments/xyzwinter_v1/results/kraken_cost.py cost|pilot"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from xyzwknd_rule import fridays  # noqa: E402

HERE = Path(__file__).resolve().parent
FIRST, LAST = "2026-02-13", "2026-11-06"                            # Fridays: the first with seven contracts a week old, the last before the sealed ones
OPENED = {"AAPL": "2026-02-06", "CRCL": "2026-02-06", "GOOGL": "2026-02-06", "HOOD": "2026-02-06", "MSTR": "2026-02-06", "NVDA": "2026-02-06", "TSLA": "2026-02-06",
          "AMZN": "2026-08-05", "COIN": "2026-08-05", "META": "2026-08-05", "NBIS": "2026-09-03", "SNDK": "2026-09-03", "SOXL": "2026-09-03", "INTC": "2026-09-23",
          "MU": "2026-09-23", "AMD": "2026-10-15", "EWY": "2026-10-15", "MRVL": "2026-10-15", "EWZ": "2026-10-21", "PLTR": "2026-10-21"}
TOKEN = "AAPL CRCL GOOGL HOOD MSTR NVDA TSLA AMZN COIN META".split()   # their contract's name ends in XUSD
STEP, FEE = 300, 10.0                                               # seconds between two pictures; bp a round trip, Kraken Pro, crossing both times
GIVES, LEAST = .25, 5                                               # part of a relative move the rule counts on; contracts needed
SHARE = .25                                                         # of the capital in each trade
PICTURES = {"friday": -STEP, "decide": -STEP, "enter": 0, "leave": 0}   # label of the picture, seconds from the hour: -300 is the last one before it, 0 the next


def symbol(c):
    return f"PF_{c}{'X' if c in TOKEN else ''}USD"


def plan(first=FIRST, last=LAST):
    """(Friday, contract, name of the picture, label in seconds) for every contract seven days old."""
    out = []
    for w in fridays(date.fromisoformat(first), date.fromisoformat(last)):
        hour = {"friday": w["R"], "decide": w["E"], "enter": w["E"], "leave": w["X1"]}
        for c, o in OPENED.items():
            if date.fromisoformat(o) + timedelta(7) <= date.fromisoformat(w["F"]):
                out += [(w["F"], c, k, hour[k] // 1000 + PICTURES[k]) for k in PICTURES]
    return out


def picture(c, t):
    """Best bid, best ask, and the prices of an order of 1,000 dollars, in the picture labelled t; None when the book was not there."""
    u = f"https://futures.kraken.com/api/charts/v1/analytics/{symbol(c)}/orderbook?interval={STEP}&since={t}&to={t + STEP - 1}"
    for k in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=30))["result"]
            break
        except (OSError, ValueError, KeyError) as e:
            err = e
            time.sleep(2 * (k + 1))
    else:
        raise RuntimeError(f"{c} {t}: {err}")
    if t not in r["timestamp"]:
        return None
    i = r["timestamp"].index(t)
    v = [r["data"][s][f][i] for f in ("bestPrice", "slippage1k") for s in ("bid", "ask")]
    return None if any(x is None or float(x) <= 0 for x in v) else tuple(map(float, v))


def pictures():
    p = plan()
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(lambda x: picture(x[1], x[3]), p))
    rows = [(*x, *(g or (np.nan,) * 4)) for x, g in zip(p, got)]
    return pd.DataFrame(rows, columns=["friday", "coin", "at", "label", "bid", "ask", "bid1k", "ask1k"])


def cost():
    d = pictures()
    d["cross"] = 1e4 * (d.ask1k / d.bid1k - 1)
    d["best"] = 1e4 * (d.ask / d.bid - 1)
    d = d.drop(columns=["bid", "ask", "bid1k", "ask1k"])            # costs only: the prices stop here
    d.round(2).to_csv(HERE / "kraken_cost.csv", index=False)
    print(d.groupby("at").cross.describe(percentiles=[.25, .5, .75, .9]).round(1).to_string())
    print("no book:", d[d.cross.isna()].groupby("at").size().to_dict(), "of", len(d) // 4)
    d["month"] = d.friday.str[:7]
    print(d[d["at"].isin(["enter", "leave"])].pivot_table(index="month", columns="at", values="cross", aggfunc="median").round(1).to_string())
    print(d[d["at"].isin(["enter", "leave"])].groupby("coin").cross.median().round(1).sort_values().to_dict())


def tstat(x):
    return np.mean(x) / np.std(x, ddof=1) * np.sqrt(len(x)) if len(x) > 1 and np.std(x) > 0 else np.nan


def weekly(b, col="net"):
    return b.groupby("friday")[col].sum()


def line(name, b, col="net", weeks=None):
    if not len(b):
        return f"{name:46s} no trade"
    s, n = weekly(b, col).to_numpy(), weeks or 1
    day = 0.2 * SHARE * s.sum() / n * 45 / 365
    return (f"{name:46s} {len(b):3d} trades, {len(s):2d} week-ends: {b[col].mean():+7.1f} bp a trade; {s.mean():+7.1f} a week-end (t {tstat(s):+.2f}, deviation {np.std(s, ddof=1) if len(s) > 1 else np.nan:.0f}, above zero {np.mean(s > 0):.0%}, "
            f"worst {s.min():+.0f}, best {s.max():+.0f})" + (f"; {day:+.2f} euros a day on 2,000 over {n} week-ends" if weeks else ""))


def pilot():
    """trade.xyz's own moves, already read, for the same names and week-ends, at the costs Kraken's book showed."""
    import run_xyzwinter as w
    k = pd.read_csv(HERE / "kraken_cost.csv").pivot_table(index=["friday", "coin"], columns="at", values="cross")
    k.index = k.index.set_names(["day", "coin"])
    k = k.reset_index()
    e = pd.read_csv(ROOT / "experiments/xyzwknd_v1/results/events.csv").dropna(subset=["W", "c_x1"])
    d = pd.DataFrame({"day": e.F, "coin": e.coin, "move": e.W, "after": e.s * e.c_x1})
    v = w.moves(pd.read_parquet(ROOT / "data/xyz_4h/winter.parquet"), w.days(FIRST, "2026-04-24"))
    v["day"] = v.friday.dt.strftime("%Y-%m-%d")
    a = pd.concat([v[["day", "coin", "move", "after"]], d]).merge(k, on=["day", "coin"])
    g = a.groupby("day").move
    a["rel"], a["cost"] = a.move - g.transform("median"), a.decide + FEE
    a["side"], a["friday"] = -np.sign(a.rel), a.day
    a["gross"] = a.side * a.after
    a["net"] = a.gross - (a.enter + a.leave) / 2 - FEE
    return a[g.transform("size") >= LEAST]


def table():
    a = pilot()
    n = len({x[0] for x in plan()})
    big = a[a.rel.abs() >= 50]
    print(f"{n} week-ends; {len(a)} contract-week-ends with a price on trade.xyz and a book on Kraken")
    print(f"part of a relative move of 50 bp or more given back in three hours: {(big.gross * big.rel.abs()).sum() / (big.rel ** 2).sum():.2f}")
    t = a[GIVES * a.rel.abs() > a.cost]
    for lab, x in (("every move of 50 bp or more", big), ("the rule", t), ("  February to July", t[t.friday < "2026-08-01"]), ("  August to November", t[t.friday >= "2026-08-01"])):
        print(line(lab, x))
        print(line("    before costs", x, "gross"))


if __name__ == "__main__":
    {"cost": cost, "pilot": table}[sys.argv[1]]()
