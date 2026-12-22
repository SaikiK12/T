"""PROP4: R573's trend book (Bitcoin and Ether, one to eight weeks) inside a prop firm's rules. All data already read (Binance hours, 2020 to 2026-09-30).

FTMO 2-step, Swing type (positions kept over nights and weekends), read on ftmo.com/en/symbols on 2026-12-22: 0.065% of the volume a fill, 30% a year on what is held, long or short, leverage 1:1,
smallest step 0.01 Bitcoin (assumed). 2 bp of spread a fill added (assumed). Targets 10% then 5%; the account is lost at -10% in all or -5% within a day, open losses included: the hour's low (for a
long) or high (for a short) is taken for both coins at once, the harshest reading. Rewards every 14 days on a closed gain, 80%, the fee back with the first one.

Histories are drawn in blocks of 14 days, 4,000 times; `share` is what is left of the seen gain (its shape kept). usage: python scripts/measure_trend_ticket.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from run_big_trend import MAIN, book, daily  # noqa: E402

FILL, NIGHT = 8.5e-4, 0.30


def days(step=0.0):
    """Each day held: net gain, and the lowest point of the day's open result, as shares of the capital."""
    f, c, H = {}, {}, {}
    for k in MAIN:
        d = pd.read_parquet(ROOT / "data/klines_1h" / f"{k}USDT.parquet", columns=["t", "high", "low", "close"])
        d.index = pd.to_datetime(d.t, unit="ms")
        H[k] = d[d.index < "2026-10-01"].astype(float)
        f[k], c[k] = daily(H[k].close)
    f, c = pd.DataFrame(f), pd.DataFrame(c)
    y, pos = book(f, c, pay=0.0)
    if step:
        pos = (pos / step).round() * step
    px = f.ffill()
    cost = FILL * pos.diff().abs().sum(axis=1) + NIGHT / 365 * pos.abs().sum(axis=1)
    net = (pos * (px.shift(-1) / px - 1)).sum(axis=1) - cost
    low = 0.0
    for k in MAIN:
        h = H[k]
        day = (h.index - pd.Timedelta(hours=1)).normalize()   # the hours held: from the fill at 01:00 to the next one
        lo, hi = h.low.groupby(day).min().reindex(f.index), h.high.groupby(day).max().reindex(f.index)
        low = low + np.minimum(0, np.where(pos[k] > 0, pos[k] * (lo / px[k] - 1), pos[k] * (hi / px[k] - 1)))
    return pd.DataFrame({"net": net, "low": pd.Series(low, index=f.index) - cost, "size": pos.abs().sum(axis=1)}).reindex(y.index).dropna()


def ticket(d, share=1.0, scale=1.0, n=4000, years=6, block=14, seed=0, D=0.10, stop=0.05, targets=(0.10, 0.05), split=0.8, cycle=14, cut=None):
    """`cut`: everything is closed for the day when the open result reaches -cut of the account; it costs a tenth more (slippage, assumed)."""
    g = np.random.default_rng(seed)
    k = 365 * years // block
    i = (g.integers(0, len(d) - block + 1, (n, k))[:, :, None] + np.arange(block)).reshape(n, -1)
    lost = d.net.mean() * (1 - share)
    r, w = scale * (d.net.to_numpy() - lost)[i], scale * (d.low.to_numpy() - lost)[i]
    if cut:
        hit = w <= -cut
        r, w = np.where(hit, -1.1 * cut, r), np.where(hit, -1.1 * cut, w)
    x, ph, paid, count, since, end = np.zeros(n), np.zeros(n, int), np.zeros(n), np.zeros(n, int), np.zeros(n, int), np.full(n, float(years))
    T, first = np.array([*targets, np.inf, np.inf]), np.full(n, np.nan)
    for t in range(r.shape[1]):
        on = ph < 3
        dead = on & ((x + w[:, t] <= -D) | (w[:, t] <= -stop))
        x += np.where(on & ~dead, r[:, t], 0)
        end[dead] = t / 365
        ph[dead] = 3
        up = (ph < 2) & (x >= T[ph])
        ph[up] += 1
        x[up], since[up] = 0, 0
        since += ph == 2
        pay = (ph == 2) & (since >= cycle) & (x >= 0.002)
        first[pay & np.isnan(first)] = t / 365
        paid[pay] += split * x[pay]
        count[pay] += 1
        x[pay], since[pay] = 0, 0
    return {"paid": paid, "any": count > 0, "count": count, "first": first, "end": end, "alive": ph < 3}


if __name__ == "__main__":
    d = days(0.08)
    print(f"seen days with the firm's costs: {1e4 * d.net.mean():.2f} bp a day, 2022 on {1e4 * d.net['2022':].mean():.2f}; average size {d['size'].mean():.2f}, largest {d['size'].max():.2f}; "
          f"worst close {d.net.min():.1%}, worst point within a day {d.low.min():.1%}, days at or under -5%: {(d.low <= -0.05).sum()}")
    print("worst days: " + ", ".join(f"{i.date()} {v:.1%}" for i, v in d.low.nsmallest(7).items()))
    fee, account = 89.0, 10_000.0
    print("a ticket of 89 EUR for 10,000: share of the seen gain, size, day stop | a reward at least once, years to it (median), rewards in % of the account | worth if all is paid, if one reward in two is")
    for lab, z in (("2020 on", d), ("2022 on", d["2022":])):
        for share in (1.0, 0.5, 0.0):
            for scale, cut in ((1.0, None), (0.5, None), (0.35, None), (1.0, 0.03), (0.7, 0.03), (0.5, 0.03)):
                q = ticket(z, share, scale, n=2500, cut=cut)
                w = [ok * (account * q["paid"].mean() + fee * q["any"].mean()) - fee for ok in (1, 0.5)]
                print(f"{lab}  {share:.1f}  x{scale:<4}  {'3%' if cut else 'none'} | {q['any'].mean():4.0%}  {np.nanmedian(q['first']):.1f}  {100 * q['paid'].mean():4.1f}% | {w[0]:+5.0f}  {w[1]:+5.0f}")
