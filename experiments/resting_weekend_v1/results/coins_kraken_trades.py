"""Pilot, 28 December 2026, never frozen: orders left 5% from Kraken's mark on 145 small coins, moved every minute, judged on Kraken's real trades,
1-14 July 2026 (the two weeks on which coins_kraken.py had picked the 5% among seven distances).

usage: python coins_kraken_trades.py check     (names in coins_kraken.csv, one a line, no reserved contract)"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

LANE, API = Path(__file__).resolve().parent, "https://futures.kraken.com/api"
AWAY, THROUGH, Q, CAPITAL = .05, 5e-4, 35., 2000.                                # the order's distance, how far past it real trades must go, dollars an order, dollars of the account
HOLD, WAIT, MOST = 60, 6 * 60, 3                                                 # minutes before we cross, minutes to find a buyer then, positions at which every other order is withdrawn
MAKER, TAKER, LOST = 2., 5., 500.                                                # bp; bp under the mark when nobody trades for six hours
SPANS = {"check": (("2026-07-01", "2026-07-15"),)}
BAR = 1.74                                                                       # one-sided 5% of Student's law on 18 weeks


def get(url):
    for k in range(7):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60))
        except (OSError, ValueError) as e:
            err = e
            time.sleep(2 * (k + 1))
    raise err


def minutes(c, a, b):
    """Each minute of [a, b), by the second at which it starts: Kraken's mark at its end, and the highest and lowest trade."""
    out = []
    for f in range(a, b, 1900 * 60):
        m, t = ({x["time"] // 1000: x for x in get(f"{API}/charts/v1/{k}/{c}/1m?from={f}&to={min(b, f + 1900 * 60) - 1}")["candles"]} for k in ("mark", "trade"))
        out += [(i, float(x["close"]), *((float(t[i]["high"]), float(t[i]["low"])) if i in t and float(t[i]["volume"]) > 0 else (np.nan, np.nan))) for i, x in m.items()]
    return pd.DataFrame(out, columns=["t", "mark", "high", "low"]).drop_duplicates("t").set_index("t").sort_index()


def trades(c, a, b):
    """Every trade of [a, b): second, price, dollars, and the side of the one who crossed (1 bought, -1 sold). Asked hour by hour, and each hour once."""
    x = pd.concat([hour(c, h) for h in range(a // 3600 * 3600, b, 3600)], ignore_index=True)
    return x[(x.t >= a) & (x.t < b)].reset_index(drop=True)


@lru_cache(maxsize=4000)
def hour(c, a):
    b = a + 3600
    out, more = [], ""
    while True:
        r = get(f"{API}/history/v3/market/{c}/executions?since={a * 1000}&before={b * 1000}&sort=asc&count=1000{more}")
        for e in r["elements"]:
            x = e["event"]["Execution"]["execution"]
            out.append((x["timestamp"] / 1000, float(x["price"]), float(x["price"]) * float(x["quantity"]), 1 if x["takerOrder"]["direction"] == "Buy" else -1))
        if not r.get("continuationToken"):
            return pd.DataFrame(out, columns=["t", "price", "usd", "taker"], dtype=float)
        more = "&continuationToken=" + r["continuationToken"]


def reached(x, price, side):
    """Would our order to buy (side 1) or sell (-1) at `price` have been met: Q dollars crossing towards it more than 5 bp past it."""
    return x.usd[(x.taker == -side) & (side * (x.price / price - 1) < -THROUGH)].sum() >= Q


def leave(c, side, t, m, tape):
    """The way out of a fill of minute t: an order at the mark of the minute before, moved every minute for an hour; then the first Q dollars that cross our way. Price, minute, fee."""
    x = tape(c, t + 60, t + 60 * (HOLD + 1))
    x = x.assign(m=(x.t // 60 * 60).astype(int)) if len(x) else x
    for k in range(1, HOLD + 1):
        if t + 60 * (k - 1) not in m.index:
            continue
        p = m[t + 60 * (k - 1)]
        if len(x) and reached(x[x.m == t + 60 * k], p, -side):
            return p, t + 60 * k, MAKER
    end = t + 60 * (HOLD + 1)
    for wait in range(60, WAIT + 1, 60):
        y = tape(c, end, end + 60 * wait)
        y = y[y.taker == -side]                                                  # we sell where others sell to the book, and buy where others buy from it
        if y.usd.sum() >= Q:
            break
    if y.usd.sum() >= Q:
        n = int(np.searchsorted(y.usd.cumsum().to_numpy(), Q)) + 1
        z = y.iloc[:n]
        return float((z.price * z.usd).sum() / z.usd.sum()), int(z.t.iloc[-1] // 60 * 60), TAKER
    return float(m.iloc[-1]) * (1 - side * LOST / 1e4), end + 60 * WAIT, TAKER


def look(c, hours, bars=minutes, tape=trades):
    """Every minute of these hours in which an order of this coin would have been met, with its way out, whatever the rest of the account was doing."""
    out, runs = [], []
    for h in hours:
        if runs and h - runs[-1][1] <= 3 * 3600:
            runs[-1][1] = h
        else:
            runs.append([h, h])
    for a, z in runs:
        d = bars(c, a - 60, z + 3600 + 60 * (HOLD + 1))
        m, past = d.mark, d.mark.shift().where(np.diff(d.index, prepend=-1) == 60)
        for side in (1, -1):
            p = past * (1 - side * AWAY)
            hit = side * ((d.low if side == 1 else d.high) / p - 1) < -THROUGH
            for t in d.index[hit & (d.index >= a) & (d.index < z + 3600)]:
                g = tape(c, t, t + 60)
                if reached(g, p[t], side):
                    q, end, fee = leave(c, side, t, m.loc[t:t + 60 * (HOLD + 1)], tape)
                    out.append((c, side, int(t), end, (side * (q / p[t] - 1)) * 1e4 - MAKER - fee, g.usd[(g.taker == -side) & (side * (g.price / p[t] - 1) < -THROUGH)].sum(), fee == TAKER))
    return pd.DataFrame(out, columns=["coin", "side", "t", "end", "bp", "usd", "late"])


def account(e, most=MOST):
    """The fills that one account would have had: a coin rests an hour after a fill; from the minute after the third open position every order is withdrawn until all are closed."""
    keep, last, book, shut = [], {}, [], False
    for t, g in e.sort_values(["t", "coin", "side"]).groupby("t"):
        book = [x for x in book if x >= t]
        shut = shut and bool(book)
        if shut:
            continue
        for r in g.itertuples():
            if t - last.get(r.coin, -10**9) >= 3600 and r.end > t:
                keep.append(r.Index)
                last[r.coin] = t
                book.append(r.end)
        shut = len(book) >= most
    return e.loc[keep]


def candidates(spans, names):
    """Coin-hours in which a trade went at least 5% from some mark of that hour or of the hour before: no other hour can hold a fill."""
    def one(c):
        out = []
        for a, z in spans:
            f, end = int(pd.Timestamp(a, tz="UTC").timestamp()), int(pd.Timestamp(z, tz="UTC").timestamp())
            t, m = {}, {}
            for s in range(f - 3600, end, 1990 * 3600):
                for k, d in (("trade", t), ("mark", m)):
                    d.update({x["time"] // 1000: x for x in get(f"{API}/charts/v1/{k}/{c}/1h?from={s}&to={min(end, s + 1990 * 3600) - 1}")["candles"]})
            for h in sorted(t):
                k = [m[i] for i in (h - 3600, h) if i in m]
                if h >= f and k and float(t[h]["volume"]) > 0 and (float(t[h]["low"]) < (1 - AWAY) * max(float(x["high"]) for x in k) or float(t[h]["high"]) > (1 + AWAY) * min(float(x["low"]) for x in k)):
                    out.append(h)
        return c, out
    with ThreadPoolExecutor(4) as p:
        return dict(p.map(one, names))


def weeks(f, spans):
    """bp of capital a week (from Monday), every week of the spans, weeks without a fill at zero; and the number of days."""
    d = pd.DatetimeIndex(np.concatenate([pd.date_range(a, b, inclusive="left") for a, b in spans]))
    g = (f.bp * Q / CAPITAL).groupby(pd.to_datetime(f.t, unit="s").dt.floor("D")).sum().reindex(d, fill_value=0.)
    return g.groupby(g.index.to_period("W")).sum(), g


def word(f, spans):
    w, g = weeks(f, spans)
    t = w.mean() / (w.std(ddof=1) / len(w) ** .5) if w.std(ddof=1) > 0 else 0.
    best = f.bp.groupby(f.coin).sum().nlargest(5).index
    day, rest = g.mean(), weeks(f[~f.coin.isin(best)], spans)[1].mean()
    return ("LOSES" if day <= 0 else "UNDECIDED" if t < BAR or rest <= 0 else "PAYS" if day >= 5 else "TOO SMALL"), day, t, rest


def report(e, spans):
    f = account(e)
    w, day, t, rest = word(f, spans)
    k, g = weeks(f, spans)
    print(f"{w}: {day:+.2f} bp a day of {CAPITAL:,.0f} dollars ({day / 1e4 * CAPITAL:+.2f} dollars a day), t {t:.2f} on {len(k)} weeks; without its five best coins {rest:+.2f}")
    print(f"  {len(f)} fills on {f.coin.nunique()} coins, {len(f) / len(g):.1f} a day; {f.bp.mean():+.0f} bp a fill (middle {f.bp.median():+.0f}, {(f.bp > 0).mean():.0%} above zero, worst {f.bp.min():+.0f}); {f.late.mean():.0%} closed by crossing")
    print(f"  days above zero {(g > 0).mean():.0%}, under {(g < 0).mean():.0%}; worst day {g.min() / 1e4 * CAPITAL:+.1f} dollars, best {g.max() / 1e4 * CAPITAL:+.1f}; worst week {k.min() / 1e4 * CAPITAL:+.1f}, best {k.max() / 1e4 * CAPITAL:+.1f}")
    print("  by month, dollars a day:", {str(m): round(float(x), 2) for m, x in (g.groupby(g.index.to_period('M')).mean() / 1e4 * CAPITAL).items()})
    print(f"  fees twice {word(f.assign(bp=f.bp - MAKER - np.where(f.late, TAKER, MAKER)), spans)[1]:+.2f}; purchases {f.bp[f.side == 1].mean():+.0f} bp ({(f.side == 1).sum()}), sales {f.bp[f.side == -1].mean():+.0f} ({(f.side == -1).sum()}); dollars past the order, middle {f.usd.median():,.0f}")
    print(f"  without the withdrawal at three positions: {word(account(e, 10**9), spans)[1]:+.2f} bp a day, worst day {weeks(account(e, 10**9), spans)[1].min() / 1e4 * CAPITAL:+.1f} dollars, most positions opened in one minute {account(e, 10**9).groupby('t').size().max() if len(e) else 0}")


def main(what):
    if what not in SPANS:
        sys.exit(__doc__)
    names = pd.read_csv(LANE / "coins_kraken.csv").symbol.tolist()
    c = candidates(SPANS[what], names)
    print(f"{len(names)} coins, {sum(map(len, c.values()))} hours to look at", flush=True)
    with ThreadPoolExecutor(4) as p:
        e = pd.concat([x for x in p.map(lambda k: look(k, c[k]), names) if len(x)], ignore_index=True)
    e.to_csv(Path(__file__).resolve().parents[3] / "data/kraken_coins_jul/real_fills.csv", index=False)
    report(e, SPANS[what])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
