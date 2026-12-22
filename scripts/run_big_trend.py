"""R573: the move of one to eight weeks, followed on Bitcoin and Ether, on the years nobody here has opened (Bitcoin at Bitstamp from September 2011,
Ether at Bitfinex from March 2016, both to December 2019).
The rule is that of M590 (`scripts/measure_weekly_trend.py`), no number changed; funding did not exist then and is charged at a flat rate.

usage: python scripts/run_big_trend.py fetch FOLDER      the hours of twelve coins, public APIs, after the freeze
       python scripts/run_big_trend.py --frozen FOLDER   the read, once
       python scripts/run_big_trend.py seen              the same code on Binance 2020 to September 2026 (already read)
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiments/big_trend_v1"
LOOKS, COST, TARGET, PAY = (7, 14, 28, 56), 7e-4, 0.10, 6e-4       # days; a fill; risk a year of one coin at one usual move; a day of a long, twice the floor of 3 bp
MAIN, REST = ("BTC", "ETH"), ("LTC", "XRP", "EOS", "BCH", "IOT", "NEO", "XMR", "ETC", "ZEC", "DSH")
SEEN = 0.0090                                                  # added to holding, a month, on the years already read (`seen`)
START, END = "2011-09-01", "2020-01-01"


def daily(h):
    """Hourly closes (indexed by the hour's start) to the signal price (last trade before 00:00 UTC, at most a day old) and the fill (close of the hour of 00:00, else of the
    next hour that traded, to 06:00; none: no trade that day). An hour more than 25% away from the median of the five before it is a bad print, dropped: a true jump is
    seen three hours late."""
    h = h.sort_index()
    m = h.rolling(5, min_periods=3).median().shift(1)
    h = h[~((h / m - 1).abs() >= 0.25)]
    d = h.index.normalize()
    days = pd.date_range(d[0] + pd.Timedelta(days=1), d[-1], freq="D")
    close = h.groupby(d).last()
    close.index = close.index + pd.Timedelta(days=1)
    early = h[h.index.hour < 6]
    return early.groupby(early.index.normalize()).first().reindex(days), close.reindex(days)


def book(fill, close, pay=PAY, short=True):
    """Position decided on `close`, taken at `fill` an hour later and held to the next fill. A day without a fill keeps the position; the last fill of a coin closes it. Risk is shared by the
    coins that have a signal that day. `hold`: always long the same coins at the usual risk, charged the same for being long."""
    lc = np.log(close)
    sd = lc.diff().rolling(30, min_periods=20).std()
    z = sum(((lc - lc.shift(k)) / (sd * np.sqrt(k))).clip(-2, 2) for k in LOOKS) / len(LOOKS)
    alive = z.notna().sum(axis=1).clip(lower=1)
    pos = (z * TARGET / np.sqrt(365) / sd).div(np.sqrt(alive), axis=0).where(fill.notna())
    first = pos.notna().cummax()
    pos = pos.ffill().where(first, 0.0).fillna(0.0)
    for k in fill:
        pos.loc[fill[k].last_valid_index():, k] = 0.0
    if not short:                                                  # what a holder of the coins themselves can do: sell, never sell short
        pos = pos.clip(lower=0)
    px = fill.ffill()
    ret = (px.shift(-1) / px - 1).fillna(0.0)
    y = pd.DataFrame({"gross": (pos * ret).sum(axis=1), "funding": -(pos.clip(lower=0) * pay).sum(axis=1), "cost": COST * (pos - pos.shift(1, fill_value=0.0)).abs().sum(axis=1),
                      "size": pos.abs().sum(axis=1), "long": (pos.clip(lower=0) * ret).sum(axis=1), "short": (pos.clip(upper=0) * ret).sum(axis=1)})
    y["hold"] = ((ret - pay).where(first, 0.0) * TARGET / np.sqrt(365) / sd.where(first)).div(np.sqrt(alive), axis=0).fillna(0.0).sum(axis=1)
    return y[first.any(axis=1)].iloc[:-1], pos


def beyond(m, h):
    """What the book earns a month beyond its share of simply holding the coins: intercept, its t (White), and the slope."""
    x = np.c_[np.ones(len(h)), h]
    inv = np.linalg.inv(x.T @ x)
    k = inv @ x.T @ m
    e = m - x @ k
    v = inv @ (x.T * e ** 2) @ x @ inv * len(m) / (len(m) - 2)
    return float(k[0]), float(k[0] / np.sqrt(v[0, 0])), float(k[1])


def describe(y):
    net = y.gross + y.funding - y.cost
    m = net.groupby(net.index.strftime("%Y-%m")).sum()
    a, ta, slope = beyond(m.to_numpy(), y.hold.groupby(y.index.strftime("%Y-%m")).sum().to_numpy())
    ann = np.sqrt(365)
    return {"days": len(y), "months": len(m), "beyond_holding_a_month": a, "t_beyond_holding": ta, "slope_on_holding": slope, "crit": float(student.ppf(0.95, len(m) - 2)),
            "t_month": float(m.mean() / m.std(ddof=1) * np.sqrt(len(m))), "bp_day_1x": 1e4 * float(net.mean()),
            "bp_day_2x": 1e4 * float((net - y.cost).mean()), "bp_day_3x": 1e4 * float((net - 2 * y.cost).mean()), "bp_day_gross": 1e4 * float(y.gross.mean()), "sharpe": float(net.mean() / net.std() * ann),
            "vol": float(net.std() * ann), "skew_month": float(m.skew()), "up_days": float((net > 0).mean()), "up_months": float((m > 0).mean()), "worst_month": float(m.min()), "best_month": float(m.max()),
            "best_month_share": float(m.max() / m.sum()), "bp_day_without_best_month": 1e4 * float((m.sum() - m.max()) / len(net)), "size": float(y["size"].mean()), "bp_day_long": 1e4 * float(y.long.mean()),
            "bp_day_short": 1e4 * float(y.short.mean()), "bp_day_always_long": 1e4 * float(y.hold.mean()), "sharpe_always_long": float(y.hold.mean() / y.hold.std() * ann),
            "by_year": {int(k): float(v) for k, v in net.groupby(net.index.year).sum().items()}}


def word(r):
    """On what the book adds to holding, since the coins rose a lot before 2020. PASS on one side only: nobody would trade the opposite. KILLED needs more than bad luck: at or below
    zero, and too low for the size seen on 2020 to 2026."""
    a, t = r["beyond_holding_a_month"], r["t_beyond_holding"]
    if t >= r["crit"] and r["bp_day_2x"] > 0:
        return "PASS"
    return "KILLED" if a <= 0 and (SEEN - a) >= r["crit"] * a / t else "OPEN"


def ask(url):
    return json.loads(subprocess.run(["curl", "-sS", "-m", "60", url], capture_output=True, text=True).stdout)


def fetch(folder):
    """Bitstamp for Bitcoin (its hours without a trade are dropped), Bitfinex for the others (it lists only hours that traded)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    a, b = (int(pd.Timestamp(x).timestamp()) for x in (START, END))
    for c in MAIN + REST:
        out = folder / f"{c}.csv"
        rows, t = [], a
        while t < b and not out.exists():
            if c == "BTC":
                d = [(int(x["timestamp"]), float(x["close"]), float(x["volume"])) for x in ask(f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=3600&limit=1000&start={t}")["data"]["ohlc"]]
            else:
                d = [(x[0] // 1000, x[2], x[5]) for x in ask(f"https://api-pub.bitfinex.com/v2/candles/trade:1h:t{c}USD/hist?limit=10000&sort=1&start={t * 1000}&end={b * 1000 - 1}")]
            if not d or d[-1][0] < t:
                break
            assert all(x[0] < y[0] for x, y in zip(d, d[1:])), "hours out of order"
            rows += [x for x in d if x[2] > 0 and x[0] < b]
            t = d[-1][0] + 1
            time.sleep(1 if c == "BTC" else 3)
        if rows:
            pd.DataFrame(rows, columns=["t", "close", "volume"]).drop_duplicates("t").to_csv(out, index=False, lineterminator="\n")
        print(c, len(rows), flush=True)


def load(folder, coins):
    f, c = {}, {}
    for k in coins:
        d = pd.read_csv(Path(folder) / f"{k}.csv")
        f[k], c[k] = daily(pd.Series(d.close.to_numpy(float), index=pd.to_datetime(d.t, unit="s")))
    return pd.DataFrame(f), pd.DataFrame(c)


def frozen(folder):
    sys.path.insert(0, str(ROOT))
    from lab.prereg import verify
    verify(EXP / "PREREG.md")
    spec = (EXP / "PREREG.md").read_text()
    for q in (Path(__file__), ROOT / "tests/test_big_trend.py"):
        assert hashlib.sha256(q.read_bytes()).hexdigest() in spec, f"{q} changed since the freeze"
    res = EXP / "results"
    res.mkdir(exist_ok=True)
    (res / ".read_started").touch(exist_ok=False)
    y, _ = book(*load(folder, MAIN))
    a = describe(y)
    out = {"decision": word(a), "BTC and ETH": a, **{k: describe(book(*load(folder, (k,)))[0]) for k in MAIN}, "ten other coins": describe(book(*load(folder, REST))[0]),
           "never short, coins held, 25 bp a fill": describe(book(*load(folder, MAIN), pay=0.0, short=False)[0].assign(cost=lambda d: d.cost * 25 / 7))}
    out["sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).glob("*.csv"))}
    y.to_csv(res / "days.csv", lineterminator="\n")
    (res / "decision.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def seen():
    f, c = {}, {}
    for k in MAIN:
        d = pd.read_parquet(ROOT / "data/klines_1h" / f"{k}USDT.parquet", columns=["t", "close"])
        h = pd.Series(d.close.to_numpy(float), index=pd.to_datetime(d.t, unit="ms"))
        f[k], c[k] = daily(h[h.index < "2026-10-01"])
    y, pos = book(pd.DataFrame(f), pd.DataFrame(c))
    return y, pos


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    elif sys.argv[1] == "--frozen":
        frozen(sys.argv[2])
    else:
        print(json.dumps(describe(seen()[0]), indent=1))
