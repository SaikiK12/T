"""R1427 (M649), `experiments/resting_kraken_v1/PREREG.md`: R1422's waiting orders on Kraken's own share contracts at week-ends, judged on Kraken's real books and raw trades. One read.
Every four hours, one order to buy 200 bp under and one to sell 200 bp above the middle of the Friday book moved by the middle contract; what 1,000 dollars traded through is closed at the book of Monday 04:00 UTC.

usage: python scripts/run_resting_kraken.py control    six windows of open market in September and October 2026: checks the program, no word
       python scripts/run_resting_kraken.py read       the week-ends from 13 February to 6 November 2026, once"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "experiments/xyzwinter_v1/results")]
import kraken_cost as kc                                                         # noqa: E402
import run_late_hours as late                                                    # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402
import run_xyzwinter as xyz                                                      # noqa: E402

LANE, DATA = ROOT / "experiments/resting_kraken_v1", ROOT / "data/kraken_weekend"
OPENED = {**kc.OPENED, "SPCX": "2026-06-06", "SKHY": "2026-09-03"}               # R462's names that Kraken lists: 22
TOKEN = (*kc.TOKEN, "SPCX")
AWAY, THROUGH, SHARE, MOST, LEAST = rest.AWAY, rest.THROUGH, rest.SHARE, rest.MOST, rest.LEAST
SERVED, FEES = 1000., 7.                                                         # dollars that must trade past the order; bp: 2 for an order that waits, 5 to cross on Monday (Kraken Pro)
STEP, H, API = 300, 3600, "https://futures.kraken.com/api"
FRIDAYS = ("2026-02-13", "2026-11-06")
CONTROL = [pd.Timestamp(x) for x in ("2026-09-15", "2026-09-22", "2026-09-29", "2026-10-06", "2026-10-13", "2026-10-20")]   # Tuesdays: 48 hours from Wednesday 00:00


def symbol(c):
    return f"PF_{c}{'X' if c in TOKEN else ''}USD"


def get(url):
    for k in range(7):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60))
        except (OSError, ValueError) as e:
            err = e
            time.sleep(3 * (k + 1))
    raise err


def books(c, a, b):
    """Kraken's pictures of the book, one every five minutes: label in seconds, best prices, and the average price of an order of 1,000 dollars."""
    r = get(f"{API}/charts/v1/analytics/{symbol(c)}/orderbook?interval={STEP}&since={a}&to={b}")["result"]
    d = pd.DataFrame({"t": r["timestamp"], **{f"{s}{n}": pd.to_numeric(pd.Series(r["data"][s][k], dtype=object), errors="coerce").to_numpy() for s in ("bid", "ask") for n, k in (("", "bestPrice"), ("1k", "slippage1k"))}})
    return d[(d.bid > 0) & (d.ask > 0)].set_index("t").sort_index()


def trades(c, a, b):
    """Every trade of [a, b): time, price, dollars, how long the order that waited had been there (seconds), and the side of the one who crossed: 1 bought, -1 sold."""
    out, more = [], ""
    while True:
        r = get(f"{API}/history/v3/market/{symbol(c)}/executions?since={a * 1000}&before={b * 1000}&sort=asc&count=1000{more}")
        for e in r["elements"]:
            x = e["event"]["Execution"]["execution"]
            out.append((x["timestamp"] / 1000, float(x["price"]), float(x["price"]) * float(x["quantity"]), (x["timestamp"] - x["makerOrder"]["timestamp"]) / 1000, 1 if x["takerOrder"]["direction"] == "Buy" else -1))
        if not r.get("continuationToken"):
            return pd.DataFrame(out, columns=["t", "price", "usd", "age", "taker"])
        more = "&continuationToken=" + r["continuationToken"]


def funding(c):
    """What a long pays each hour, a part of the price, by the second at which the hour starts."""
    r = get(f"https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol={symbol(c)}")["rates"]
    return pd.Series({int(pd.Timestamp(x["timestamp"]).timestamp()): float(x["relativeFundingRate"]) for x in r}).sort_index()


def before(d, t, back=12):
    """The last picture taken before t: the one labelled t - 300 is taken in the minute that ends at t; at most an hour old."""
    x = d.loc[t - back * STEP:t - STEP]
    return x.iloc[-1] if len(x) else None


def after(d, t, wait=H):
    """The first picture from t on that holds 1,000 dollars on both sides, at most `wait` seconds later."""
    x = d.loc[t:t + wait]
    x = x[(x.bid1k > 0) & (x.ask1k > 0)]
    return x.iloc[0] if len(x) else None


def weekend(f, look=books, tape=trades):
    """Fills of the week-end that follows Friday f, the number of contracts, and for each order that anything traded past (what a candle calls a fill) the dollars that could have reached it in that first window.
    `by` mine: only those who cross towards our order count, sellers for a purchase, buyers for a sale; it decides. `by` both: every trade counts."""
    s = int(pd.Timestamp(f).timestamp()) + 24 * H
    names = [c for c, o in OPENED.items() if pd.Timestamp(o) + pd.Timedelta(days=7) <= pd.Timestamp(f)]
    with ThreadPoolExecutor(4) as ex:
        B = dict(zip(names, ex.map(lambda c: look(c, s - H, s + 53 * H), names)))
    mid = {}
    for c in names:
        p = [before(B[c], s + 4 * k * H) for k in range(13)]
        if p[0] is not None:
            m = pd.Series([np.nan if x is None else (x.bid + x.ask) / 2 for x in p]).ffill()
            mid[c] = 1e4 * np.log(m / m[0]).to_numpy(), m[0], p
    if len(mid) < LEAST:
        return [], len(mid), []
    middle = np.median([x[0] for x in mid.values()], 0)

    def orders(c):
        _, zero, p = mid[c]
        T, out, first = tape(c, s, s + 48 * H), [], []
        end = after(B[c], s + 52 * H)
        if end is None:                                                          # no book for an hour on Monday: the first one of the day that follows
            end = after(look(c, s + 53 * H, s + 76 * H), s + 53 * H, 23 * H)
        for side in (1, -1):
            done, seen = set(), False
            for k in range(12):
                if p[k] is None:
                    continue
                at = zero * np.exp((middle[k] - side * AWAY) / 1e4)
                at = min(at, p[k].bid) if side > 0 else max(at, p[k].ask)        # already past: the order joins the best price of its own side
                g = T[(T.t >= s + 4 * k * H) & (T.t < s + 4 * (k + 1) * H) & (side * (at * np.exp(-side * THROUGH / 1e4) - T.price) > 0)]
                mine = g[g.taker == -side]
                if len(g) and not seen:
                    seen = True
                    first.append(mine.usd.sum())
                for by, x in (("mine", mine), ("both", g)):
                    if by not in done and x.usd.sum() >= SERVED:
                        done.add(by)
                        out.append((pd.Timestamp(f), c, side, k + 1, np.nan if end is None else side * 1e4 * np.log((end.bid1k if side > 0 else end.ask1k) / at), x.usd.sum(), x.age.median(), by))
        return out, first
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(orders, mid))
    return [x for g in got for x in g[0]], len(mid), [x for g in got for x in g[1]]


def paid(q, rates):
    """Bp paid (+) or received (-) by each fill, from the end of its window to Monday 04:00 UTC."""
    R, out = {c: rates(c) for c in q.coin.unique()}, []
    for x in q.itertuples():
        s = int(x.friday.timestamp()) + 24 * H
        out.append(1e4 * x.side * R[x.coin].loc[s + 4 * x.bar * H:s + 52 * H - 1].sum())
    return np.array(out)


def report(fills, weeks, size, first, pay=None):
    lost, both = fills[fills.bare.isna()], fills[(fills.by == "both") & fills.bare.notna()]
    q = fills[(fills.by == "mine") & fills.bare.notna()]
    a = rest.account(q, weeks, cost=FEES)
    cut = pd.Timestamp("2026-08-01")
    best = q.groupby("coin").bare.sum().nlargest(3).index
    out = [f"word (decides): {rest.word(a)}", f"{len(weeks)} week-ends of {min(size)} to {max(size)} contracts, {len(q)} fills, {(q.bare > 0).mean():.0%} above zero; middle fill: {q.usd.median():,.0f} dollars traded past the order, the orders they met were {q.age.median():.0f} seconds old",
           f"orders a four-hour candle would call filled: {len(first)}; dollars that could reach them in that window: 1,000 or more for {np.mean(np.array(first) >= SERVED):.0%}, 100 or more for {np.mean(np.array(first) >= 100):.0%}; fills left out because no book came back on Monday: {len(lost[lost.by == 'mine'])}",
           rest.line("account at Kraken's own quotes, after fees, bp of capital", a), rest.line("  fees twice", rest.account(q, weeks, cost=2 * FEES)),
           rest.line("  with the funding paid or received", rest.account(q.assign(bare=q.bare - paid(q, pay or funding)), weeks, cost=FEES)),
           rest.line("  every trade past the order counts, whoever crossed", rest.account(both, weeks, cost=FEES)),
           rest.line("  only where 5,000 dollars went past", rest.account(q[q.usd >= 5000], weeks, cost=FEES)),
           rest.line(f"  without its three best contracts ({', '.join(best)})", rest.account(q[~q.coin.isin(best)], weeks, cost=FEES))]
    for name, x in (("  before August", a[a.index < cut]), ("  since August", a[a.index >= cut])):
        if len(x) > 1:
            out.append(rest.line(name, x))
    return out + [late.line("before fees, bp a fill, mean of the week-end", q.groupby("friday").bare.mean()), "by contract, fills and mean: " + ", ".join(f"{c} {len(g)} {g.bare.mean():+.0f}" for c, g in q.groupby("coin"))], a


def main(what, lane=LANE, data=DATA, days=None, source=weekend, pay=None):
    out = Path(lane) / f"results/{what}.txt"
    if what == "read":
        if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
            sys.exit("the page changed after its freeze")
        if out.exists():
            sys.exit("already read")
    rows, size, weeks, first = [], [], [], []
    for f in days or (CONTROL if what == "control" else xyz.days(*FRIDAYS)):
        got, n, one = source(f)
        if n >= LEAST:
            rows, size, weeks, first = rows + got, size + [n], weeks + [pd.Timestamp(f)], first + one
    q = pd.DataFrame(rows, columns="friday coin side bar bare usd age by".split())
    Path(data).mkdir(parents=True, exist_ok=True)
    q.to_csv(Path(data) / f"{what}.csv", index=False)
    text, a = report(q, weeks, size, first, pay)
    if what == "control":
        text[0] = "open market, no word"
    text += [f"  {f:%Y-%m-%d} {n:2d} contracts, {((q.friday == f) & (q.by == 'mine')).sum():2d} fills, account {x:+5.0f}" for f, n, x in zip(weeks, size, a)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    if sys.argv[1:] not in (["control"], ["read"]):
        sys.exit(__doc__)
    main(sys.argv[1])
