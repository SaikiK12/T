"""PROP4: R573's trend book (Bitcoin and Ether, one to eight weeks) inside a prop firm's rules. All data already read (Binance hours, 2020 to 2026-09-30).

FTMO 2-step, Swing type (positions kept over nights and weekends), read on ftmo.com/en/symbols on 2026-12-22: 0.065% of the volume a fill, 30% a year on what is held, long or short, leverage 1:1,
contracts of 1 Bitcoin and 10 Ether; smallest step 0.01 contract and 2 bp of spread a fill (assumed). Targets 10% then 5%; the account is lost at -10% in all, or at -5% from the start of a day
(00:00 in Prague, taken as 23:00 UTC), open losses included: each hour's low (for a long) or high (for a short), both coins at once, the harshest reading. Rewards every 14 days on a gain of at least
0.2%, 80%, the fee back with the first one.

Histories are drawn in blocks of 14 days; `share` is what is left of the seen gain (its shape kept). usage: python scripts/measure_trend_ticket.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from run_big_trend import MAIN, book, daily  # noqa: E402

FILL, NIGHT, LOT = 8.5e-4, 0.30, {"BTC": 0.01, "ETH": 0.1}      # smallest step, in coins


def days(scale=1.0, account=10_000.0):
    """The firm's days: net gain and lowest point from the day's start, as shares of the account. Positions: the book's, times `scale`, then rounded to the firm's step."""
    f, c, H = {}, {}, {}
    for k in MAIN:
        d = pd.read_parquet(ROOT / "data/klines_1h" / f"{k}USDT.parquet", columns=["t", "high", "low", "close"])
        d.index = pd.to_datetime(d.t, unit="ms")
        H[k] = d[d.index < "2026-10-01"].astype(float)
        f[k], c[k] = daily(H[k].close)
    f, c = pd.DataFrame(f), pd.DataFrame(c)
    y, pos = book(f, c, pay=0.0)
    px = f.ffill()
    for k in MAIN:
        step = LOT[k] * px[k] / account
        pos[k] = ((scale * pos[k]) / step).round() * step
    cost = (FILL * pos.diff().abs().sum(axis=1) + NIGHT / 365 * pos.abs().sum(axis=1)).fillna(0)
    past = (pos * (px.shift(-1) / px - 1)).sum(axis=1).cumsum().shift(1).fillna(0) - cost.cumsum()        # what the days before made, and all costs to date
    hour = H["BTC"].index
    day = (hour - pd.Timedelta(hours=1)).normalize()               # the fill is at 01:00: hours 01 to 00 belong to that day's positions
    end = low = pd.Series(past.reindex(day).to_numpy(), index=hour)
    for k in MAIN:
        h, p, b = H[k].reindex(hour).ffill(), pos[k].reindex(day).to_numpy(), px[k].reindex(day).to_numpy()
        end = end + p * (h.close / b - 1)
        low = low + p * (np.where(p > 0, h.low, h.high) / b - 1)
    g = (hour + pd.Timedelta(hours=1)).normalize()                 # Prague's day (winter clock)
    close = end.groupby(g).last()
    start = close.shift(1)
    out = pd.DataFrame({"net": close - start, "low": low.groupby(g).min() - start, "size": pos.abs().sum(axis=1).reindex(close.index)})
    return out.loc[y.index[1]:].dropna()


def ticket(d, share=1.0, n=3000, years=6, block=14, seed=0, D=0.10, stop=0.05, targets=(0.10, 0.05), split=0.8, cycle=14):
    g = np.random.default_rng(seed)
    k = 365 * years // block
    i = (g.integers(0, len(d) - block + 1, (n, k))[:, :, None] + np.arange(block)).reshape(n, -1)
    lost = d.net.mean() * (1 - share)
    r, w = (d.net.to_numpy() - lost)[i], (d.low.to_numpy() - lost)[i]
    x, ph, count, since, how = np.zeros(n), np.zeros(n, int), np.zeros(n, int), np.zeros(n, int), np.zeros(n, int)
    paid, closed = np.zeros(n), np.zeros(n)
    T, first = np.array([*targets, np.inf, np.inf]), np.full(n, np.nan)
    for t in range(r.shape[1]):
        on = ph < 3
        day, floor = on & (w[:, t] <= -stop), on & (x + w[:, t] <= -D)
        how[day], how[floor & ~day] = 1, 2
        dead = day | floor
        x += np.where(on & ~dead, r[:, t], 0)
        ph[dead] = 3
        up = (ph < 2) & (x >= T[ph])
        ph[up] += 1
        x[up], since[up] = 0, 0
        since += ph == 2
        pay = (ph == 2) & (since >= cycle) & (x >= 0.002)
        first[pay & np.isnan(first)] = t / 365
        count[pay] += 1
        paid[pay] += split * x[pay]
        closed[pay] += split * x[pay] * 0.5 ** count[pay]          # one reward in two is refused, and a refusal ends the account
        x[pay], since[pay] = 0, 0
    return {"paid": paid, "closed": closed, "count": count, "first": first, "how": how}


if __name__ == "__main__":
    fee, account = 89.0, 10_000.0
    print("a ticket of 89 EUR for 10,000 | a reward at least once, years to it for those (median), rewards in % of the account | lost by the day limit, by the floor | "
          "worth: all paid; one in two refused, account goes on; one in two refused, account closed | best tenth's share")
    for scale in (1.0, 0.5):
        d = days(scale)
        z = d["2022":]
        print(f"size x{scale}: {1e4 * d.net.mean():.2f} bp a day, 2022 on {1e4 * z.net.mean():.2f}; average size {d['size'].mean():.2f}; worst day {d.net.min():.1%}, worst point {d.low.min():.1%}, days at or under -5%: {(d.low <= -0.05).sum()}")
        for lab, q in (("2020 on", d), ("2022 on", z)):
            for share in (1.0, 0.5, 0.0):
                o = ticket(q, share)
                any_ = (o["count"] > 0).mean()
                a = account * o["paid"].mean() + fee * any_ - fee
                b = 0.5 * account * o["paid"].mean() + fee * (1 - 0.5 ** o["count"]).mean() - fee
                e = account * o["closed"].mean() + fee * 0.5 * any_ - fee
                top = np.sort(o["paid"])[-len(o["paid"]) // 10:].sum() / o["paid"].sum()
                print(f"  {lab}  share {share:.1f} | {any_:4.0%}  {np.nanmedian(o['first']):.1f}  {100 * o['paid'].mean():4.1f}% | {(o['how'] == 1).mean():3.0%} {(o['how'] == 2).mean():4.0%} | {a:+5.0f}  {b:+5.0f}  {e:+5.0f} | {top:.0%}")
