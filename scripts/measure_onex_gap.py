"""ONEX1 and BSTP1 (docs/reviews/open_questions.md): a long on an EU-regulated venue whose funding formula has a small
interest term (One Trading, 4% a year) or none (Bitstamp) against a short on Hyperliquid or Binance, whose term is 10.95%.
Does it collect the difference, day by day?

Per coin and UTC day (settlements after 00:00 up to the next 00:00 included): what a short receives on the other venue
minus what a long pays, and the price leg (One Trading's mark at midnight, or Bitstamp's daily close, against the other
venue's daily close). Costs: taker fee plus half-spread on both legs, one round trip per HOLD days.

usage: python scripts/measure_onex_gap.py fetch onetrading|bitstamp      (public history to 2026-09-30, into data/)
       python scripts/measure_onex_gap.py read onetrading|bitstamp hyperliquid|binance [sum of the two half-spreads, bp]"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.eu_perps import DAY, by_day, coin_days, history, midnight, stamp_history  # noqa: E402
from lab.events import clustered_t  # noqa: E402

OUT = {"onetrading": ROOT / "data/onetrading/funding", "bitstamp": ROOT / "data/bitstamp_perp"}
END = pd.Timestamp("2026-10-01", tz="UTC")
COINS = {"onetrading": ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LTC", "SUI", "LINK", "TAO"),
         "bitstamp": ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX", "SUI", "HYPE", "TAO", "PAXG", "ASTER",
                      "ZEC", "NEAR", "ENA", "LIT")}
DESIGN = {"onetrading": 1.90, "bitstamp": 3.00}        # bp a day of notional while both premiums sit in the flat zone
NEED = {"onetrading": 6, "bitstamp": 3}                # settlements a full day has
RECENT = pd.Timestamp("2026-04-01")
CASH, HOLD, LEV = 1.21, 90, 2.0                  # bp a day; days between round trips; each leg's notional over its account
COST = {"hyperliquid": 2 * (1.5 + 4.5), "binance": 2 * (1.5 + 5.0)}      # fees of a round trip, bp of one leg's notional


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
    whole = (gap + price.astype(float).fillna(0)).mean(axis=1)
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
                d = history(f"{c}_USD_P", END)
            else:
                d, k = stamp_history(c, END)
                k.to_parquet(OUT[venue] / f"{c}_1d.parquet", index=False)
            d.to_parquet(p, index=False)
            step = d.t.diff().max() / 3_600_000 if len(d) else 0
            print(c, len(d), pd.Timestamp(int(d.t.min()), unit="ms") if len(d) else "", f"longest hole {step:.0f} h", flush=True)
    else:
        read(venue, argv[2], float(argv[3]) if len(argv) > 3 else 3.0)


if __name__ == "__main__":
    main(sys.argv[1:])
