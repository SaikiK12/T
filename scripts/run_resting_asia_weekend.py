"""R1454: orders left 2% from the last trade on trade.xyz's shares of Seoul, Tokyo, Hong Kong and Shanghai at week-ends, when their exchange and New York are both shut. R1452's program, one read.

usage: python scripts/run_resting_asia_weekend.py fetch     one-minute candles of the week-ends' days into data/xyz_asia_minutes (git-ignored), 21 November 2025 to 9 November 2026; prints nothing
       python scripts/run_resting_asia_weekend.py count     first days, Saturdays, minutes and dollars by contract, no price
       python scripts/run_resting_asia_weekend.py read      once"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import asiaclose_rule as calendar  # noqa: E402
import fetch_xyz_fills as far  # noqa: E402
import run_resting_futures as rule  # noqa: E402

LANE, DATA = ROOT / "experiments/resting_asia_weekend_v1", ROOT / "data/xyz_asia_minutes"
FIRST, LAST = "2025-11-21", "2026-11-09"                                         # a Friday, a Monday: nothing after belongs to this page (R469)
HOME = dict(SKHX="KRX", SMSN="KRX", HYUNDAI="KRX", SOFTBANK="TSE", KIOXIA="TSE", MINIMAX="HKEX", ZHIPU="HKEX", GIGADEV="SSE")           # R1426's eight
BESIDE = dict(CXMT="SSE", UNITREE="SSE", SHEIN="HKEX")                           # newer, printed without a word
COST = dict(SKHX=2.8, SMSN=3.3, HYUNDAI=11.5, SOFTBANK=29.5, KIOXIA=11.7, MINIMAX=10.9, ZHIPU=7.2, GIGADEV=21.9, CXMT=20., UNITREE=20., SHEIN=20.)   # bp in and out: R1426's, from the recorded books; 20 assumed for the three newer ones
AWAY, LINE = 200., .30                                                           # bp from the last trade; share of the capital in a fill
OUT = dict(KRX=1, TSE=1, HKEX=3, SSE=3)                                          # hour of Monday, UTC: about an hour into the home session


def shut(home):
    """From Saturday 00:00 UTC to Sunday 23:00; out by Monday 01:00 (Seoul, Tokyo) or 03:00 (Hong Kong, Shanghai)."""
    return lambda sat: (sat, sat + pd.Timedelta(hours=47), sat + pd.Timedelta(hours=48 + OUT[home]))


def awake(home):
    """The control: Friday from 01:00 to 09:00 UTC, Seoul and Tokyo open; out by 11:00."""
    return lambda sat: tuple(sat - pd.Timedelta(hours=h) for h in (23, 15, 13))


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    names = pa.array([f"xyz:{c}" for c in {**HOME, **BESIDE}])

    def day(d):
        f = DATA / f"{d:%Y-%m-%d}.parquet"
        if not f.exists():
            t = pq.read_table(far.Far(f"candles_1m/candles_1m_{d:%Y-%m-%d}.parquet"), columns=["coin", "minute", "open", "high", "low", "close", "volume"])
            t = t.filter(pc.is_in(pc.cast(t["coin"], "string"), value_set=names)).to_pandas()
            x = pd.DataFrame({c: t[c].astype(float) for c in ("open", "high", "low", "close", "volume")}).assign(coin=t.coin.astype(str).str[4:], t=t.minute.dt.as_unit("s").astype("int64"))
            x.sort_values(["coin", "t"]).to_parquet(f)
    with ThreadPoolExecutor(3) as p:
        list(p.map(day, [d for d in pd.date_range(FIRST, LAST) if d.dayofweek in (4, 5, 6, 0)]))


def load(names):
    x = pd.concat([pd.read_parquet(f) for f in sorted(DATA.glob("*.parquet")) if FIRST <= f.stem <= LAST])
    x["d"] = pd.to_datetime(x.t, unit="s")
    return x[x.coin.isin(names)].sort_values(["coin", "d"], kind="stable")


def play(x, homes, window=shut, **kw):
    """R1452's program by exchange. A week-end whose Monday the home exchange keeps as a holiday is left out."""
    out = []
    for home in sorted(set(homes.values())):
        z = x[x.coin.map(homes) == home]
        if len(z):
            q, _ = rule.play(z, window=window(home), **{"away": AWAY, **kw})
            out.append(q[np.array([calendar.trading_day(home, (s + pd.Timedelta(days=2)).date()) for s in q.s], dtype=bool)])
    return pd.concat(out, ignore_index=True)


def book(q, sats, times=1.):
    """One number a week-end, bp of the capital: the first eight fills, 30% each, after costs."""
    q = q.sort_values(["s", "t", "coin", "side"])
    q = q[q.groupby("s").cumcount() < rule.LINES]
    net = q.gross - times * q.coin.map(COST)
    return (LINE * net).groupby(q.s).sum().reindex(sats, fill_value=0.), net


def line(name, q, sats, times=1.):
    e, net = book(q, sats, times)
    h = len(e) // 2
    return f"{name:44s} fills {len(q) / len(e):4.2f}  a fill {net.mean():+7.1f} (middle {net.median():+7.1f}, {100 * (net > 0).mean():3.0f}% won)  a week-end {e.mean():+7.1f} bp  t {rule.word(e)[1]:+5.2f}  halves {e.iloc[:h].mean():+6.1f} {e.iloc[h:].mean():+6.1f}  worst {e.min():+6.0f}  {e.mean() / 1e4 * rule.EUROS / 7:+5.2f} euros a day"


def report():
    x = load(HOME)
    first = x.d.min() + pd.Timedelta(days=rule.SEASON)
    sats = [s for s in rule.saturdays(x.d) if s >= first]
    q = play(x, HOME)
    e, net = book(q, sats)
    say = [f"{len(e)} week-ends, Saturdays {sats[0]:%Y-%m-%d} to {sats[-1]:%Y-%m-%d}; {len(q)} orders reached on {q.coin.nunique()} contracts; bp of the capital, {LINE:.0%} a fill",
           line("THE RULE", q, sats), "  word: " + rule.word(e)[0], "", line("costs twice", q, sats, 2.), line("costs three times", q, sats, 3.)]
    for label, kw in {"passed by 20 bp": dict(beyond=20.), "passed by 50 bp": dict(beyond=50.), "10,000 dollars in the minutes": dict(need=1e4), "out at the worst price of the last minute": dict(hard=True), "100 bp away": dict(away=100.), "300 bp away": dict(away=300.), "distance from Friday's last price": dict(ref="friday")}.items():
        say.append(line(label, play(x, HOME, **kw), sats))
    near = {c: h for c, h in HOME.items() if h in ("KRX", "TSE")}
    say.append(line("CONTROL, Friday, Seoul and Tokyo open", play(x, near, awake), sats))
    say.append(line("  Seoul and Tokyo alone, week-end", play(x, near), sats))
    top = net.groupby(q.coin).sum().nlargest(2).index
    say += [line("without the two best contracts", q[~q.coin.isin(top)], sats), f"without the three best week-ends {e.sort_values().iloc[:-3].mean():+.1f}; above zero {(e > 0).mean():.0%}, at zero {(e == 0).mean():.0%}; skew {e.skew():+.1f}"]
    y = load(BESIDE)
    say.append(line("the three newer contracts, beside", play(y, BESIDE), sats))
    say.append("  by contract, fills and mean a fill: " + ", ".join(f"{c} {len(g)} {g.mean():+.0f}" for c, g in net.groupby(q.coin)))
    say.append("  by month: " + " ".join(f"{m} {v:+.0f}" for m, v in e.groupby(e.index.strftime("%y-%m")).sum().items()))
    return "\n".join(say)


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    elif sys.argv[1] == "count":
        z = load({**HOME, **BESIDE})
        z = z[z.d.dt.dayofweek == 5]
        print(z.assign(usd=z.close * z.volume, day=z.d.dt.date).groupby("coin").agg(first=("day", "min"), saturdays=("day", "nunique"), minutes=("t", "size"), dollars=("usd", "sum")).round(0).sort_values("first").to_string())
    elif sys.argv[1] == "read":
        f = LANE / "results/read.txt"
        assert not f.exists(), "read once already"
        s = report()
        f.write_text(s + "\n")
        print(s)
