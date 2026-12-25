"""R1417: does trade.xyz's copper contract give back its week-end move at the Sunday reopening? One read on 13 week-ends never opened.

design: the seen week-ends (17 April to 6 November 2026) on the clock the unread months allow, and the power. read: the unread ones, once."""
import hashlib
import itertools
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

LANE = Path(__file__).resolve().parent.parent / "experiments" / "copper_weekend_v1"
SEEN, UNREAD = ("2026-04-17", "2026-11-06"), ("2026-01-16", "2026-04-10")
GOOD_FRIDAY = "2026-04-03"      # the exchange was shut that Friday: the last price is Thursday's
LEAST, COST, BAR = 20.0, 8.0, 4 * 3600 * 1000


def utc(day, hour):
    return int(pd.Timestamp(f"{day:%Y-%m-%d} {hour:02d}:00", tz="UTC").timestamp() * 1000)


def candles(a, b):
    q = {"type": "candleSnapshot", "req": {"coin": "xyz:COPPER", "interval": "4h", "startTime": a, "endTime": b}}
    for k in range(6):
        try:
            r = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(q).encode(), {"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(r, timeout=30))
            if d:
                return pd.DataFrame([(x["t"], float(x["o"]), float(x["c"]), int(x["n"])) for x in d], columns=["t", "o", "c", "n"]).set_index("t")
        except OSError:
            pass
        time.sleep(3 * (k + 1))
    raise SystemExit("no candles")


def trades(k, first, last):
    """One row a week-end. The signal uses the close of the bar that ends at the hour; the orders fill at the open of the next bar."""
    out = []
    for f in pd.date_range(first, last, freq="W-FRI"):
        ref = f - pd.Timedelta(days=1) if f"{f:%Y-%m-%d}" == GOOD_FRIDAY else f
        sunday, monday = f + pd.Timedelta(days=2), f + pd.Timedelta(days=3)
        try:
            a, b = k.c[utc(ref, 20) - BAR], k.c[utc(sunday, 20) - BAR]
            i, o = k.o[utc(sunday, 20)], k.o[utc(monday, 0)]
        except KeyError:
            continue
        w, bars = 1e4 * np.log(b / a), [int(k.n[x]) for x in (utc(ref, 20) - BAR, utc(sunday, 20) - BAR, utc(sunday, 20), utc(monday, 0))]
        out.append((f"{f:%Y-%m-%d}", w, -np.sign(w) * 1e4 * np.log(o / i), abs(w) >= LEAST and min(bars) > 0, bars[2], bars[3]))
    return pd.DataFrame(out, columns=["friday", "move", "back", "traded", "n_in", "n_out"])


def p_flip(x):
    """One-sided: share of the sign draws whose sum is at least the one seen (all of them up to 16 trades, else 200,000)."""
    x = np.asarray(x, float)
    if len(x) <= 16:
        s = np.array(list(itertools.product((1, -1), repeat=len(x))))
    else:
        s = np.random.default_rng(1417).choice((1, -1), size=(200000, len(x)))
    return float(np.mean(s @ np.abs(x) >= x.sum() - 1e-9))


def word(back, cost=COST):
    x = np.asarray(back, float) - cost
    if len(x) < 6:
        return "UNDECIDED", None
    p = p_flip(x)
    if x.mean() <= 0:
        return "FADED", p
    return ("HOLDS" if p <= .05 and np.sort(x)[:-1].mean() > 0 else "UNDECIDED"), p


def line(t):
    x = t.back[t.traded].to_numpy()
    s = f"{len(t)} week-ends, {len(x)} traded; before costs {x.mean():+.1f} bp a trade (deviation {x.std(ddof=1):.0f}), ahead {np.mean(x > COST):.0%}"
    s += "".join(f"; net at {k}x costs {x.mean() - k * COST:+.1f}" for k in (1, 2, 3))
    return s + f"; worst {x.min():+.0f}, best {x.max():+.0f}; without the best {np.sort(x)[:-1].mean() - COST:+.1f} net"


def design():
    t = trades(candles(utc(pd.Timestamp(SEEN[0]), 0), utc(pd.Timestamp("2026-11-09"), 4)), *SEEN)
    x = t.back[t.traded].to_numpy()
    print("Seen:", line(t))
    for m in (1, 2):
        g = t[t.traded].iloc[:12] if m == 1 else t[t.traded].iloc[12:]
        print(f"  {'first' if m == 1 else 'second'} half: {len(g)} trades, {g.back.mean():+.1f} bp before costs")
    r = np.random.default_rng(7)
    n = r.binomial(13, len(x) / len(t), 3000)
    for wide in (1, 2):
        for part in (1, .5, .25, 0):
            w = [word(part * (x.mean() - COST) + COST + wide * (x - x.mean())[r.integers(0, len(x), k)])[0] for k in n]
            print(f"  deviation x{wide}, {part:.0%} of the net gain: " + ", ".join(f"{v} {w.count(v) / len(w):.0%}" for v in ("HOLDS", "UNDECIDED", "FADED")))


def read():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        raise SystemExit("the page is not the frozen one")
    out = LANE / "results" / "read.txt"
    if out.exists():
        raise SystemExit("already read")
    t = trades(candles(utc(pd.Timestamp(UNREAD[0]), 0) - 86400000, utc(pd.Timestamp("2026-04-13"), 4)), *UNREAD)
    if len(t) != 13:
        raise SystemExit(f"prices for {len(t)} week-ends of 13, only {list(t.friday)}: nothing read")
    w, p = word(t.back[t.traded])
    s = f"word: {w} (p {'none' if p is None else f'{p:.4f}'})\n{line(t)}\n{t.round(1).to_string(index=False)}\n"
    out.write_text(s)
    print(s)


if __name__ == "__main__":
    {"design": design, "read": read}[sys.argv[1]]()
