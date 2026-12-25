"""How much money the week-end bet on shares can hold (trade.xyz): the gains already read on 40 week-ends, charged contract by contract with the recorded cost of a larger order.
Earnings of one contract in dollars = q·(m − fee − c(q))/10,000: q dollars in it, m its return before costs in bp, c(q) the recorded cost in and out of an order of q dollars.
Opens names, times and cost columns of the books only, Sundays 15 November to 20 December 2026 (their prices are sealed). python experiments/xyzwinter_v1/results/capacity.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_weekend_size as r                                                     # noqa: E402
import run_xyzwinter as x                                                        # noqa: E402
from measure_weekend_costs import NY, books, side                                # noqa: E402

SIZES, FEE, WHOLE, ONE = (1000, 5000, 10000, 25000), 1.8, 2.9, .15
KEY = .30                                                                        # what a trader expects back, as a share of the relative move (seen: 0.3 to 0.5)


def curves():
    """bp in and out by contract (rows) and size of the order (columns): the median Sunday; blank when the book was too thin for it on half the Sundays or more."""
    out = []
    for d in pd.date_range("2026-11-15", "2026-12-20", freq="W-SUN"):
        when = [pd.Timestamp(f"{d:%Y-%m-%d} {h}:00", tz=NY).tz_convert("UTC") for h in (19, 22)]
        one = {}
        for q in SIZES:
            t = pd.concat([b for b in (books("books/", d + pd.Timedelta(days=k), ["coin", "ts", f"buy_{q}_bp", f"sell_{q}_bp"]) for k in (0, 1)) if b is not None])
            t.columns = ["name", "ts", "buy", "sell"]
            t["name"] = t.name.str.split(":").str[-1]
            one[q] = side(t, when[0]) + side(t, when[1])
        out.append(pd.DataFrame(one).assign(sunday=d))
    a = pd.concat(out)
    n = a.sunday.nunique()
    return a[a[1000].notna()].groupby(level=0)[list(SIZES)].agg(lambda v: v.fillna(np.inf).median()).replace(np.inf, np.nan), n


def cost(c, q):
    """bp in and out of q dollars: straight lines between the recorded sizes, the smallest one below it; infinite past the last size the book could take."""
    k = c.dropna()
    return np.inf if q > k.index[-1] else float(np.interp(q, k.index, k.to_numpy()))


def limit(c, rel):
    """The largest order whose last dollar still earns: KEY·|rel| − fee above the marginal cost d(q·c(q))/dq."""
    grid = np.arange(250, 25001, 250.)
    total = np.array([q * cost(c, q) for q in grid])
    last = np.diff(total, prepend=0.) / 250
    bad = np.flatnonzero(~(last < KEY * abs(rel) - FEE))
    return 0. if len(bad) and bad[0] == 0 else grid[(bad[0] if len(bad) else len(grid)) - 1]


def main():
    c, n = curves()
    e = pd.read_csv(ROOT / "experiments/xyzwknd_v1/results/events.csv").dropna(subset=["W", "c_x1"])
    seen = [r.trades(pd.DataFrame({"friday": e.F, "coin": e.coin, "move": e.W, "after": e.s * e.g_x1})[(e["sample"] == k).to_numpy()]) for k in "AB"]
    w = x.moves(pd.read_parquet(x.DATA / "winter.parquet"), x.days(x.FIRST, x.LAST))
    t = pd.concat(seen + [r.trades(w.rename(columns={"after": "last", "after_next": "after"}))])
    t["coin"] = t.coin.str.split(":").str[-1]
    lost = t[~t.coin.isin(c.index)]
    t = t[t.coin.isin(c.index)].assign(m=t.net + r.COST)
    print(f"{n} Sundays of books, {len(c)} contracts; {len(t)} seen trades on {t.friday.nunique()} week-ends, {len(lost)} left out (contract no longer quoted: {sorted(lost.coin.unique())})")
    used = c.loc[sorted(t.coin.unique())]
    print("cost in and out by size of the order, contracts of the bet, bp without fee: " + "; ".join(f"{q:,} dollars {used[q].quantile(.25):.1f} / {used[q].median():.1f} / {used[q].quantile(.75):.1f} (quartiles), too thin on {used[q].isna().sum()} of {len(used)}" for q in SIZES))
    t["cap"] = [limit(c.loc[k], v) for k, v in zip(t.coin, t.rel_bp)]
    print(f"largest order worth sending (last dollar earns, {KEY:.0%} of the move expected back): quartiles {t.cap.quantile([.25, .5, .75]).round(0).tolist()} dollars, none on {np.mean(t.cap == 0):.0%} of the trades, the full 25,000 on {np.mean(t.cap == 25000):.0%}")
    for K in (2000, 5000, 10000, 20000, 50000, 100000, 200000):
        gain, used_money = [], []
        for _, g in t.groupby("friday"):
            legs = [g[g.side == s] for s in (1, -1)]
            if not all(len(v) for v in legs):
                continue
            half = min(WHOLE / 2, ONE * min(map(len, legs))) * K
            money = [np.minimum(half / len(v), v.cap.to_numpy()) for v in legs]
            short = min(map(np.sum, money))                                      # both sides hold the same dollars
            tot = use = 0
            for v, a in zip(legs, money):
                a = a * short / a.sum() if a.sum() else a
                tot += sum(q * (m - FEE - cost(c.loc[k], q)) / 1e4 for q, m, k in zip(a, v.m, v.coin) if q > 0)
                use += a.sum()
            gain.append(tot)
            used_money.append(use / K)
        g = np.array(gain)
        print(f"capital {K:>7,}: {g.mean() * 45 / 365:7.2f} a day ({g.mean() * 45 / 365 / K * 1e4:4.1f} bp of capital), worst week-end {g.min():8.0f}, week-ends won {np.mean(g > 0):.0%}, in use {np.mean(used_money):.2f} times the capital, {len(g)} week-ends")


if __name__ == "__main__":
    main()
