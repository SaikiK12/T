"""ONEX1 (docs/reviews/open_questions.md): One Trading's perpetual-style futures carry a 4% a year interest term, Hyperliquid's
and Binance's 10.95%. Does a long there against a short on Hyperliquid collect the difference, day by day?

Per coin and UTC day (settlements after 00:00 up to the next 00:00 included): what a short receives on the other venue
minus what a long pays on One Trading, and the price leg (One Trading's mark at midnight against the other venue's daily
close). Costs: taker fee plus half-spread on both legs, one round trip per HOLD days.

usage: python scripts/measure_onex_gap.py fetch            (public history to 2026-09-30, into data/onetrading/)
       python scripts/measure_onex_gap.py read hyperliquid|binance"""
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
OUT = ROOT / "data/onetrading/funding"
END = pd.Timestamp("2026-10-01", tz="UTC")
COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LTC", "SUI", "LINK", "TAO")
DAY = 86_400_000
RECENT = pd.Timestamp("2026-04-01")
CASH, HOLD, LEV = 1.21, 90, 2.0                  # bp a day; days between round trips; each leg's notional over its account
COST = {"hyperliquid": 2 * (1.5 + 4.5), "binance": 2 * (1.5 + 5.0)}      # fees of a round trip, bp of one leg's notional


def get(path, **q):
    url = f"{API}/{path}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=40) as r:
        return json.loads(r.read())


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


def coin_days(ot, oth, need, close):
    """Daily table of one coin, bp of one leg's notional: gap (short's receipt minus long's payment), price leg."""
    a = by_day(ot.t, ot.rate)
    mid = ot[(ot.t % DAY) < 600_000]                                       # the settlement of midnight, end of the day before
    m = pd.Series(mid.mark.to_numpy(float), index=pd.to_datetime(mid.t // DAY * DAY, unit="ms") - pd.Timedelta(days=1))
    x = pd.DataFrame({"ot": a.rate[a.n >= 6] * 1e4, "sh": oth.rate[oth.n >= need] * 1e4}).dropna()
    x["gap"] = x.sh - x.ot
    r = pd.DataFrame({"a": np.log(m).diff(), "b": np.log(close).diff()})
    x["price"] = ((r.a - r.b) * 1e4).reindex(x.index)
    return x


def stat(s):
    g = s.index.year * 12 + s.index.month
    n = len(np.unique(g))
    if n < 3:
        return float(s.mean()), float("nan"), float("nan")
    _, mu, t = clustered_t(s.to_numpy(), np.asarray(g))
    return float(mu), float(t), float(student.ppf(0.975, n - 1))


def read(venue, half_spreads=1.0):
    """half_spreads: sum of the two legs' half-spreads in bp, crossed twice in a round trip."""
    T = {}
    for c in COINS:
        p = OUT / f"{c}.parquet"
        if p.exists():
            x = coin_days(pd.read_parquet(p), *other(venue, c))
            if len(x):
                T[c] = x
    gap = pd.concat({c: x.gap for c, x in T.items()}, axis=1)
    price = pd.concat({c: x.price for c, x in T.items()}, axis=1)
    m = gap.mean(axis=1)
    rt = COST[venue] + 2 * half_spreads
    mu, t, crit = stat(m)
    rec = m[m.index >= RECENT]
    net = {k: LEV / 2 * (rec.mean() - k * rt / HOLD) for k in (1, 2, 3)}
    whole = (gap + price.fillna(0)).mean(axis=1)
    print(f"One Trading long, {venue} short: {len(T)} coins, {len(m)} days {m.index[0].date()}..{m.index[-1].date()}")
    print(f"  gap {mu:+.2f} bp a day of notional, month-clustered t {t:.2f} (needs {crit:.2f}); with the price leg "
          f"{whole.mean():+.2f}; design part 1.90")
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
              f"price leg {x.price.mean():+.2f}, share of settlement days at the floor {((x.ot - FLOOR).abs() < 0.02).mean():.0%}")
    return T


FLOOR = ((1.04 ** (1 / 2190)) - 1) * 6 * 1e4      # what a long pays a day in the clamp's flat zone, bp


def main(argv):
    if argv[0] == "fetch":
        OUT.mkdir(parents=True, exist_ok=True)
        for c in COINS:
            p = OUT / f"{c}.parquet"
            if not p.exists():
                d = history(f"{c}_USD_P")
                d.to_parquet(p, index=False)
                print(c, len(d), pd.Timestamp(int(d.t.min()), unit="ms") if len(d) else "", flush=True)
    else:
        read(argv[1], float(argv[2]) if len(argv) > 2 else 1.0)


if __name__ == "__main__":
    main(sys.argv[1:])
