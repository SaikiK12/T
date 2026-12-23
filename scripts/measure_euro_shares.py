"""M603: what a world share fund pays a French resident, in euros, after the fund's fee, the tax withheld on dividends and the PEA's tax.

A description: no rule is chosen, nothing passes or fails. Shares: all shares of 23 developed countries, by day (Kenneth French), turned into
euros at the ECB's rate; cash: EONIA, then the euro short-term rate; Livret A: its dated rates. Cut at 2026-09-30.

usage: python scripts/measure_euro_shares.py [--data data/euro_shares_202612]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIRST, LAST = "1999-01-04", "2026-09-30"
WITHHELD = np.log(1.1269 / 1.1214)          # a year: MSCI World in euros over ten years to 2026-11-30, gross 12.69%, net 12.14% (its two factsheets)
FEE = 0.0020                                # a year: Amundi PEA Monde (DCAM)
TAX5, TAX = 0.186, 0.314                    # tax on the gain of a PEA after five years, before five years
TREND_COST = 0.02                           # a year, assumed: 0.75% of fund fee and 1.25% of trades
STAKE = 2000


def load(folder):
    """Daily values, in euros, of one euro in the fund (before its costs), in cash and in the Livret A."""
    rows = [l.split(",") for l in (folder / "Developed_3_Factors_Daily.csv").read_text().splitlines() if l[:8].isdigit()]
    usd = pd.Series([(float(r[1]) + float(r[4])) / 100 for r in rows], pd.to_datetime([r[0].strip() for r in rows]))
    read = lambda f: pd.read_csv(folder / f).pipe(lambda d: pd.Series(d.OBS_VALUE.to_numpy(float), pd.to_datetime(d.TIME_PERIOD))).dropna()
    days = pd.date_range(FIRST, LAST)
    fx = read("eurusd.csv").reindex(days).ffill()                                       # dollars for one euro
    value = (1 + usd[(usd.index > FIRST) & (usd.index <= LAST)]).cumprod().reindex(days).ffill().fillna(1.0)
    eonia, estr = read("eonia.csv"), read("estr.csv")
    rate = pd.concat([eonia[:"2019-09-30"], estr["2019-10-01":]]).reindex(days).ffill()
    grow = lambda r, base: pd.Series(np.r_[1.0, np.cumprod(1 + r.to_numpy()[:-1] / 100 / base)], days)
    table = pd.read_csv(folder / "livret_a.csv", parse_dates=["from"]).set_index("from").rate
    livret = table.reindex(table.index.union(days)).ffill().reindex(days)
    return pd.DataFrame({"shares": value * fx.iloc[0] / fx, "cash": grow(rate, 360), "livret": grow(livret, 365)})


def after_costs(v, cost):
    return v * np.exp(-cost * np.arange(len(v)) / 365.25)


def fall(v):
    """Deepest fall, day of the top, day of the bottom, first day back at the top (None if never)."""
    top = v.cummax()
    low = (v / top).idxmin()
    peak = v[:low].idxmax()
    back = v[low:][v[low:] >= v[peak]]
    return 1 - v[low] / v[peak], peak.date(), low.date(), back.index[0].date() if len(back) else None


def after_tax(growth, tax):
    return 1 + (growth - 1) * np.where(growth > 1, 1 - tax, 1.0)


def windows(v, livret, years, tax):
    """End of every holding of `years` years begun at a month's end, after tax, and the Livret A's end beside it."""
    ends = v.groupby([v.index.year, v.index.month]).tail(1).index
    pairs = [(a, a + pd.DateOffset(years=years)) for a in ends if a + pd.DateOffset(years=years) <= v.index[-1]]
    g = np.array([v[b] / v[a] for a, b in pairs])
    return after_tax(g, tax), np.array([livret[b] / livret[a] for a, b in pairs])


def drawn(x, n, reps=20000, block=12, seed=603):
    """Sums of n months drawn from x by blocks of 12 on average (circular)."""
    rng = np.random.default_rng(seed)
    new = rng.random((reps, n)) < 1 / block
    new[:, 0] = True
    pos = np.arange(n)
    start = np.where(new, rng.integers(0, len(x), (reps, n)), 0)
    last = np.maximum.accumulate(np.where(new, pos, 0), 1)
    return x[(np.take_along_axis(start, last, 1) + pos - last) % len(x)].sum(1)


def sharpe(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(12)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", type=Path, default=ROOT / "data/euro_shares_202612")
    d = load(a.parse_args().data)
    years = (d.index[-1] - d.index[0]).days / 365.25
    fund = after_costs(d.shares, WITHHELD + FEE)
    print(f"1. {FIRST} to {LAST}, {years:.1f} years. Costs a year: withheld {WITHHELD:.2%}, fund {FEE:.2%}")
    net = after_costs(d.shares, WITHHELD)
    y = net.groupby(net.index.year).last()
    print("  my series after the tax withheld, by calendar year:", " ".join(f"{k} {100 * (y[k] / y[k - 1] - 1):+.1f}" for k in range(2012, 2026)))
    m = pd.DataFrame({k: v.groupby([v.index.year, v.index.month]).last().pct_change().dropna() for k, v in (("fund", fund), ("cash", d.cash), ("livret", d.livret))})
    logs = np.log1p(m)
    for name, v in (("fund", fund), ("cash", d.cash), ("Livret A", d.livret)):
        print(f"  {name:8s} {v.iloc[-1] ** (1 / years) - 1:6.2%} a year")
    for base in ("cash", "livret"):
        z = (logs.fund - logs[base]).to_numpy()
        s = drawn(z, len(z)) / len(d) * 1e4
        simple = 1e4 * (m.fund - m[base]).sum() / len(d)
        print(f"  fund over {base}: {1e4 * z.sum() / len(d):.2f} bp a calendar day compounded (error {s.std():.2f}), {simple:.2f} as a mean of months; {1e-4 * STAKE * 1e4 * z.sum() / len(d):.2f} € a day on {STAKE} €")
    f = fall(fund)
    x = (m.fund - m.cash)
    print(f"  deepest fall {f[0]:.0%}, {f[1]} to {f[2]}, back {f[3]}; months up {(m.fund > 0).mean():.0%}, worst {m.fund.min():.1%}, best {m.fund.max():.1%}, skew {m.fund.skew():.2f}; Sharpe {sharpe(x):.2f}")
    print("2. every holding begun at a month's end, after tax, against the Livret A")
    for h, tax in ((1, TAX), (5, TAX5), (10, TAX5), (15, TAX5)):
        g, l = windows(fund, d.livret, h, tax)
        q = STAKE * (np.quantile(g, (.05, .5, .95)) - 1)
        print(f"  {h:2d} years ({len(g)} starts, {years / h:.1f} apart): under the Livret A {np.mean(g < l):.0%}, under the stake {np.mean(g < 1):.0%}; gain on {STAKE} €: 5% worst {q[0]:+.0f}, middle {q[1]:+.0f}, 5% best {q[2]:+.0f}; Livret A middle {STAKE * (np.median(l) - 1):+.0f}; over it a day {np.mean((g - l) * STAKE) / (h * 365.25):+.2f} €")
    print("3. five years from today, drawn from the months above by blocks of a year: cash and Livret A at their rates of the last day")
    z, today = (logs.fund - logs.cash).to_numpy(), float(np.log(d.cash.iloc[-1] / d.cash.iloc[-31]) * 365.25 / 30)
    livret = np.exp(5 * np.log1p(0.017))
    for word, shift in (("past premium", 0.0), ("premium of 3% a year", 0.03 / 12 - z.mean()), ("no premium", -z.mean())):
        g = after_tax(np.exp(drawn(z + shift, 60) + 5 * today), TAX5)
        q = STAKE * (np.quantile(g, (.05, .5, .95)) - 1)
        print(f"  {word:21s}: under the Livret A {np.mean(g < livret):.0%}, under the stake {np.mean(g < 1):.0%}; gain: 5% worst {q[0]:+.0f}, middle {q[1]:+.0f}, 5% best {q[2]:+.0f} €; mean over the Livret A {np.mean(g - livret) * STAKE / (5 * 365.25):+.2f} € a day")
    print("4. a share x of the money in the fund, the rest in cash, reset each month: growth a year, deepest fall by month, bp a day over cash")
    for w in (.2, .35, .5, .75, 1):
        r = w * m.fund + (1 - w) * m.cash
        v = (1 + r).cumprod()
        print(f"  {w:4.0%}: {v.iloc[-1] ** (12 / len(v)) - 1:.2%}, {(1 - v / v.cummax()).max():.0%}, {1e4 * (np.log1p(r) - logs.cash).sum() / len(d):+.2f}")
    print("5. all at once, or in twelve monthly parts with the rest on the Livret A: value after twelve months")
    v, l = (x.groupby([x.index.year, x.index.month]).last().to_numpy() for x in (fund, d.livret))
    once = np.array([v[i + 12] / v[i] for i in range(len(v) - 12)])
    parts = np.array([np.mean([l[i + k] / l[i] * v[i + 12] / v[i + k] for k in range(12)]) for i in range(len(v) - 12)])
    print(f"  all at once ahead {np.mean(once > parts):.0%} of {len(once)} starts, by {STAKE * np.mean(once - parts):+.0f} € on average; 5% worst year {STAKE * (np.quantile(once, .05) - 1):+.0f} € against {STAKE * (np.quantile(parts, .05) - 1):+.0f} €")
    print(f"6. a trend fund beside it (AQR's 12-month trend factor, at 10% of volatility, less {TREND_COST:.0%} a year, assumed)")
    t = pd.read_csv(a.parse_args().data / "tsmom.csv", index_col="month").tsmom
    e = pd.Series(x.to_numpy(), [f"{a:04d}-{b:02d}" for a, b in x.index])
    both = pd.DataFrame({"shares": e, "trend": t}).dropna()
    both.trend = both.trend * 0.10 / np.sqrt(12) / t["1985-01":"1998-12"].std() - TREND_COST / 12
    for word, k in (("all", both), ("from 2013", both["2013-01":])):
        r, s = k.corr().iloc[0, 1], k.apply(sharpe)
        mix = 0.7 * k.shares + 0.3 * k.trend
        cum = lambda z: (1 - (1 + z).cumprod() / (1 + z).cumprod().cummax()).max()
        print(f"  {word} ({k.index[0]} to {k.index[-1]}): Sharpe shares {s.shares:.2f}, trend {s.trend:.2f} (volatility {k.trend.std() * 12 ** .5:.0%}, skew {k.trend.skew():+.2f}), correlation {r:+.2f}; needed to help {r * s.shares:+.2f}; "
              f"70/30: Sharpe {sharpe(mix):.2f}, over cash {mix.mean() * 12:.1%} a year against {k.shares.mean() * 12:.1%}, deepest fall over cash {cum(mix):.0%} against {cum(k.shares):.0%}")


if __name__ == "__main__":
    main()
