"""M590: does following a move of one to several weeks pay on the largest perps, dead coins included, funding and costs counted? Seen data only (Binance, 2020-01 to 2026-09).

Each day at 00:00 UTC: the ten coins with the largest traded value of the last 30 days (known then, whatever became of them). Position of a coin = (its move over L days / that horizon's
usual move), cut at 2 either way, times (a tenth of the book's risk target / the coin's volatility of the last 30 days). Filled one hour later at the close of that hour; 7 bp a fill;
funding paid or received as charged. No fitted number; L is shown on a grid because the answer must not depend on it.

usage: python scripts/measure_weekly_trend.py [N coins, default 10]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COST, TARGET = 7e-4, 0.10
FOUR = (7, 14, 28, 56)                                         # one position, the mean of the four horizons: no horizon is chosen
NOT_COINS = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "USDPUSDT", "FDUSDUSDT", "XAUUSDT", "XAGUSDT", "PAXGUSDT", "BTCDOMUSDT", "DEFIUSDT", "BTCSTUSDT"}


def load():
    px, val, fund = {}, {}, {}
    for k, f in (("klines_1h", "fundingRate"), ("klines_1h_fresh", "fresh_funding/fundingRate")):
        for p in sorted((ROOT / "data" / k).glob("*USDT.parquet")):
            if p.stem in NOT_COINS or p.stem in px:
                continue
            d = pd.read_parquet(p, columns=["t", "close", "quote_volume"])
            t = pd.to_datetime(d.t, unit="ms")
            ok = (t < "2026-10-01").to_numpy()
            d, t = d[ok], t[ok]
            h = t.dt.hour.to_numpy() == 0                       # the bar of 00:00 closes at 01:00: the fill, an hour after the signal
            last = t.dt.hour.to_numpy() == 23                    # the bar of 23:00 closes at 00:00: the signal
            day = t.dt.normalize()
            q = d.quote_volume.groupby(day.to_numpy()).sum()
            px[p.stem] = pd.DataFrame({"fill": pd.Series(d.close.to_numpy()[h], index=day[h]), "close": pd.Series(d.close.to_numpy()[last], index=day[last] + pd.Timedelta(days=1))})
            val[p.stem] = pd.Series(q.to_numpy(), index=pd.DatetimeIndex(q.index) + pd.Timedelta(days=1))
            g = ROOT / "data" / f / p.name
            if g.exists():
                r = pd.read_parquet(g)
                u = pd.to_datetime(r.t, unit="ms").dt.round("h") - pd.Timedelta(hours=2)       # charged between the fill of day D (01:00) and the next one
                fund[p.stem] = r.rate.groupby(u.dt.normalize().to_numpy()).sum()
    f = lambda c: pd.DataFrame({s: x[c] for s, x in px.items()}).sort_index()
    return f("fill"), f("close"), pd.DataFrame(val).sort_index(), pd.DataFrame(fund).sort_index()


def book(fill, close, val, fund, days, n, only=None):
    close = close.reindex(fill.index)
    v = val.reindex(fill.index).rolling(30, min_periods=20).mean()
    if only:
        v = v[only]
    r = np.log(close).diff()
    sd = r.rolling(30, min_periods=20).std()
    z = sum((np.log(close / close.shift(k)) / (sd * np.sqrt(k))).clip(-2, 2) for k in np.atleast_1d(days)) / np.size(days)
    ok = v.notna() & z.notna() & fill.notna()
    top = v.where(ok).rank(axis=1, ascending=False) <= n
    pos = (z * TARGET / np.sqrt(365) / np.sqrt(n) / sd).where(top & ok, 0.0).reindex(columns=fill.columns, fill_value=0.0)
    ret = (fill.shift(-1) / fill - 1).where(pos != 0).fillna(0.0)      # a coin whose prints stop exits at its last one
    gross = (pos * ret).sum(axis=1)
    pay = -(pos * fund.reindex(index=fill.index, columns=fill.columns).fillna(0.0)).sum(axis=1)
    cost = COST * pos.diff().abs().sum(axis=1)
    missing = float((pos.abs() * fund.reindex(index=fill.index, columns=fill.columns).isna()).sum().sum() / pos.abs().sum().sum())
    y = pd.DataFrame({"gross": gross, "funding": pay, "cost": cost, "size": pos.abs().sum(axis=1), "net_long": pos.sum(axis=1)})
    y["long"], y["short"] = (pos.clip(lower=0) * ret).sum(axis=1), (pos.clip(upper=0) * ret).sum(axis=1)
    return y["2020-03":"2026-09-29"], missing


def show(tag, y, miss=None):
    net = y.gross + y.funding - y.cost
    m = net.groupby(net.index.strftime("%Y-%m")).sum()
    t = m.mean() / m.std() * np.sqrt(len(m))
    a = 1e4 * y.mean()
    print(f"{tag:12s} bp a day: gross {a.gross:5.2f} funding {a.funding:5.2f} cost {a.cost:4.2f} net {1e4 * net.mean():5.2f} (2x {1e4 * (net - y.cost).mean():5.2f}) | Sharpe {net.mean() / net.std() * 365 ** .5:4.2f} t months {t:4.1f} "
          f"vol {net.std() * 365 ** .5:.0%} skew month {m.skew():4.1f} worst {m.min():.1%} best {m.max():.1%} ({m.max() / m.sum():.0%}) up days {np.mean(net > 0):.0%} | size {a['size'] / 1e4:.2f} net long {a.net_long / 1e4:.2f} long {a.long:.1f} short {a.short:.1f}"
          + (f" | no funding {miss:.0%}" if miss is not None else ""))
    print("             % a year:", " ".join(f"{k}: {100 * v:+.1f}" for k, v in net.groupby(net.index.year).sum().items()))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    data = load()
    print(f"{data[0].shape[1]} coins; the {n} largest by traded value each day")
    for days in (3, 7, 14, 28, 56, 90):
        show(f"{days} days", *book(*data, days, n))
    show("mean of four", *book(*data, FOUR, n))
    print("BTC and ETH only")
    for days in (3, 7, 14, 28, 56, 90):
        show(f"{days} days", *book(*data, days, 2, only=["BTCUSDT", "ETHUSDT"]))
    show("mean of four", *book(*data, FOUR, 2, only=["BTCUSDT", "ETHUSDT"]))


if __name__ == "__main__":
    main()
