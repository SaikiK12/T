"""ONEX1 and BSTP1 (docs/reviews/open_questions.md): a long on an EU-regulated venue whose funding formula has a small
interest term (One Trading, 4% a year) or none (Bitstamp) against a short on Hyperliquid or Binance, whose term is 10.95%.
Does it collect the difference, day by day?

Per coin and UTC day (settlements after 00:00 up to the next 00:00 included): what a short receives on the other venue
minus what a long pays, and the price leg (One Trading's mark at midnight, or Bitstamp's daily close, against the other
venue's daily close). Costs: taker fee plus half-spread on both legs, one round trip per HOLD days.

usage: python scripts/measure_onex_gap.py fetch onetrading|bitstamp      (public history to 2026-09-30, into data/)
       python scripts/measure_onex_gap.py read onetrading|bitstamp hyperliquid|binance [sum of the two half-spreads, bp]"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.events import clustered_t  # noqa: E402

API = "https://api.onetrading.com/fast/v1"
STAMP = "https://www.bitstamp.net/api/v2"
OUT = {"onetrading": ROOT / "data/onetrading/funding", "bitstamp": ROOT / "data/bitstamp_perp"}
END = pd.Timestamp("2026-10-01", tz="UTC")
COINS = {"onetrading": ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LTC", "SUI", "LINK", "TAO"),
         "bitstamp": ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX", "SUI", "HYPE", "TAO", "PAXG", "ASTER",
                      "ZEC", "NEAR", "ENA", "LIT")}
DESIGN = {"onetrading": 1.90, "bitstamp": 3.00}        # bp a day of notional while both premiums sit in the flat zone
NEED = {"onetrading": 6, "bitstamp": 3}                # settlements a full day has
DAY = 86_400_000
RECENT = pd.Timestamp("2026-04-01")
CASH, HOLD, LEV = 1.21, 90, 2.0                  # bp a day; days between round trips; each leg's notional over its account
COST = {"hyperliquid": 2 * (1.5 + 4.5), "binance": 2 * (1.5 + 5.0)}      # fees of a round trip, bp of one leg's notional


def get(path, base=API, **q):
    url = f"{base}/{path}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=40) as r:
        return json.loads(r.read())


def stamp_history(coin, pause=0.35):
    """Bitstamp's settled rates before END, paged backwards, with the daily close of the same contract."""
    sym, out, to = f"{coin.lower()}usd-perp", [], int(END.timestamp()) - 1
    while True:
        d = get(f"funding_rate_history/{sym}/", STAMP, limit=100, until_timestamp=to)["funding_rate_history"]
        rows = [(int(x["timestamp"]) * 1000, float(x["funding_rate"])) for x in d]
        rows = [r for r in rows if r[0] <= to * 1000]
        time.sleep(pause)
        if not rows:
            break
        out += rows
        to = min(rows)[0] // 1000 - 1
    f = pd.DataFrame(out, columns=["t", "rate"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    k = get(f"ohlc/{sym}/", STAMP, step=86400, limit=1000, end=int(END.timestamp()) - 1)["data"]["ohlc"]
    c = pd.DataFrame([(int(x["timestamp"]) * 1000, float(x["close"]), float(x["volume"])) for x in k],
                     columns=["t", "close", "volume"])
    return f, c[c.t < END.timestamp() * 1000]


def history(code, first="2024-01-01", pause=0.35):
    """All settled funding rows of one contract before END: t (ms), rate, mark."""
    out, a = [], pd.Timestamp(first, tz="UTC")
    while a < END:
        b, cur = min(a + pd.Timedelta(days=360), END), None
        while True:
            q = {"instrument_code": code, "from": a.strftime("%Y-%m-%dT%H:%M:%SZ"), "to": b.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "limit": 100, "order": "ASC"} | ({"cursor": cur} if cur else {})
            d = get("funding-rate/history", **q)
            out += [(int(pd.Timestamp(x["timestamp"]).timestamp() * 1000), float(x["funding_rate"]), float(x["mark_price"]))
                    for x in d["funding_rates"]]
            cur = d.get("cursor")
            time.sleep(pause)
            if not cur:
                break
        a = b
    d = pd.DataFrame(out, columns=["t", "rate", "mark"]).drop_duplicates("t").sort_values("t")
    return d[d.t < END.timestamp() * 1000].reset_index(drop=True)


def by_day(t, rate, slack=600_000):
    """(sum of the rates, number of settlements) by UTC day; a settlement at 00:00 (up to `slack` late) closes the day
    before it."""
    d = pd.DataFrame({"day": (np.asarray(t, "int64") - slack - 1) // DAY, "r": np.asarray(rate, float)})
    g = d.groupby("day").r
    x = pd.DataFrame({"rate": g.sum(), "n": g.size()})
    x.index = pd.to_datetime(x.index * DAY, unit="ms")
    return x


def other(venue, coin):
    """(daily funding, settlements a day needed, daily close) of the venue where the short sits."""
    if venue == "hyperliquid":
        f = pd.read_parquet(ROOT / f"data/hyperliquid/funding/{coin}.parquet")
        c = pd.read_parquet(ROOT / f"data/hyperliquid/candles_1d/{coin}.parquet")
        need = 24
    else:
        f = pd.read_parquet(ROOT / f"data/fundingRate/{coin}USDT.parquet")
        c = pd.read_parquet(ROOT / f"data/klines_1h/{coin}USDT.parquet")
        c = c[(c.t // 3_600_000) % 24 == 23]
        need = 24                                                          # hours covered, since the interval changes
    close = pd.Series(c.close.to_numpy(float), index=pd.to_datetime(c.t // DAY * DAY, unit="ms"))
    g = by_day(f.t, f.rate)
    if "interval_h" in f:
        g["n"] = by_day(f.t, f.interval_h).rate
    return g, need, close


def midnight(ot):
    """One Trading's mark at each midnight settlement, dated by the day it closes."""
    d = ot[(ot.t % DAY) < 600_000]
    return pd.Series(d.mark.to_numpy(float), index=pd.to_datetime(d.t // DAY * DAY, unit="ms") - pd.Timedelta(days=1))


def coin_days(long, price, oth, need, close, full=6):
    """Daily table of one coin, bp of one leg's notional: gap (short's receipt minus long's payment), price leg."""
    a = by_day(long.t, long.rate)
    x = pd.DataFrame({"ot": a.rate[a.n >= full] * 1e4, "sh": oth.rate[oth.n >= need] * 1e4}).dropna()
    x["gap"] = x.sh - x.ot
    basis = (np.log(price) - np.log(close)).dropna() * 1e4         # its changes add up, also across a missing midnight
    x["price"] = basis.diff().reindex(x.index)
    x["basis"] = basis.reindex(x.index)
    return x


def table(venue, short, coin):
    f = pd.read_parquet(OUT[venue] / f"{coin}.parquet")
    if venue == "onetrading":
        return coin_days(f, midnight(f), *other(short, coin), NEED[venue])
    k = pd.read_parquet(OUT[venue] / f"{coin}_1d.parquet")
    k = k[k.volume > 0]
    return coin_days(f, pd.Series(k.close.to_numpy(), index=pd.to_datetime(k.t, unit="ms")), *other(short, coin), NEED[venue])


def stat(s):
    g = s.index.year * 12 + s.index.month
    n = len(np.unique(g))
    if n < 3:
        return float(s.mean()), float("nan"), float("nan")
    _, mu, t = clustered_t(s.to_numpy(), np.asarray(g))
    return float(mu), float(t), float(student.ppf(0.975, n - 1))


def read(venue, short, half_spreads=3.0):
    """half_spreads: sum of the two legs' half-spreads in bp, crossed twice in a round trip."""
    T = {}
    for c in COINS[venue]:
        if (OUT[venue] / f"{c}.parquet").exists():
            x = table(venue, short, c)
            if len(x):
                T[c] = x
    gap = pd.concat({c: x.gap for c, x in T.items()}, axis=1)
    price = pd.concat({c: x.price for c, x in T.items()}, axis=1)
    m = gap.mean(axis=1)
    rt = COST[short] + 2 * half_spreads
    mu, t, crit = stat(m)
    rec = m[m.index >= RECENT]
    net = {k: LEV / 2 * (rec.mean() - k * rt / HOLD) for k in (1, 2, 3)}
    whole = (gap + price.fillna(0)).mean(axis=1)
    print(f"{venue} long, {short} short: {len(T)} coins, {len(m)} days {m.index[0].date()}..{m.index[-1].date()}")
    print(f"  gap {mu:+.2f} bp a day of notional, month-clustered t {t:.2f} (needs {crit:.2f}); with the price leg "
          f"{whole.mean():+.2f}; design part {DESIGN[venue]:.2f}")
    print("  net a day of capital at leverage 2, last six months, 1x/2x/3x: " + "/".join(f"{v:.2f}" for v in net.values())
          + f" against {CASH} for the bill")
    print("  counts:", bool(t >= crit and net[2] >= CASH and whole.mean() > 2 * rt / HOLD))
    pays, gets = (pd.concat({c: x[k] for c, x in T.items()}, axis=1).mean(axis=1) for k in ("ot", "sh"))
    for (y, q), v in m.groupby([m.index.year, m.index.quarter]):
        print(f"    {y} Q{q}: gap {v.mean():+.2f}, days {len(v)}, long pays {pays[v.index].mean():+.2f}, short gets "
              f"{gets[v.index].mean():+.2f}, days above 0 {(v > 0).mean():.0%}")
    for c, x in T.items():
        r = x[x.index >= RECENT]
        print(f"    {c:5} from {x.index[0].date()} n {len(x)}: gap {x.gap.mean():+.2f}, last six months {r.gap.mean():+.2f}, "
              f"price leg {x.price.mean():+.2f}, share of days in the flat zone "
              f"{((x.ot - (FLOOR if venue == 'onetrading' else 0)).abs() < 0.02).mean():.0%}")
    return T


FLOOR = ((1.04 ** (1 / 2190)) - 1) * 6 * 1e4      # what a long pays a day in the clamp's flat zone, bp


def main(argv):
    venue = argv[1]
    if argv[0] == "fetch":
        OUT[venue].mkdir(parents=True, exist_ok=True)
        for c in COINS[venue]:
            p = OUT[venue] / f"{c}.parquet"
            if p.exists():
                continue
            if venue == "onetrading":
                d = history(f"{c}_USD_P")
            else:
                d, k = stamp_history(c)
                k.to_parquet(OUT[venue] / f"{c}_1d.parquet", index=False)
            d.to_parquet(p, index=False)
            print(c, len(d), pd.Timestamp(int(d.t.min()), unit="ms") if len(d) else "", flush=True)
    else:
        read(venue, argv[2], float(argv[3]) if len(argv) > 3 else 3.0)


if __name__ == "__main__":
    main(sys.argv[1:])
