"""R532 closeclock_v2: does the 16:00 New York reset of leveraged ETFs leave a footprint in bitcoin's close hour?

Mechanism (docs/reviews/reflection_20261126_closeclock.md): a fund promising L times the daily return must trade
L(L-1) x AUM x r at the 16:00 New York NAV, in the direction of the day's move r, for leveraged and inverse funds alike
(Barbon et al. 2021, sec. 2.3). US-listed bitcoin funds hold about $28-34M of demand per 1% move in 2026
(`docs/reviews/room_20261126c/letf_aum.md`). Bitcoin keeps trading after 16:00, so the push can relax overnight.

Data (held; nothing downloaded): Binance USD-M perp hourly bars `data/klines_1h/{BTC,ETH}USDT.parquet` (bar open
prices; t = bar open, ms UTC) and Databento ES.v.0 ohlcv-1h `data/databento/es_1h/` for the US calendar: a day is a
full-close day when ES has a bar opening at 15:00 New York (none on half days or holidays).

For consecutive full-close days (prev, d), with P(d, h) the coin's open at h:00 New York on d:
- r_day   = ln P(d,15) / P(prev,16)    the move the funds must follow
- r_close = ln P(d,16) / P(d,15)       the close hour
- x_pre   = ln P(d,14) / P(prev,16),  r_pre = ln P(d,15) / P(d,14)    placebo hour
- r_after = ln P(d+1 day, 9) / P(d,16)   overnight, until 09:00 New York the next calendar day
- es_close = ln close / open of ES's 15:00 bar (reported control)

usage: python scripts/run_closeclock.py check   (sample counts only, no return statistic)
       python scripts/run_closeclock.py run     (once, after the PREREG is frozen)
"""
import argparse
import glob
import json
import math
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

EXP = ROOT / "experiments" / "closeclock_v2"
NY = "America/New_York"
PRE = ("2021-01-04", "2023-12-29")
POST = ("2024-01-11", "2026-09-30")
COST_1X_BP = 11.0   # Hyperliquid taker 4.5 bp a side plus about 1 bp of spread a side (assumed), round trip
THRESH = 0.02


def es_days():
    """{date: ES close-hour log return} for days with an ES bar opening at 15:00 New York."""
    import pyarrow as pa
    import pyarrow.csv as pc
    out = {}
    for f in sorted(glob.glob(str(ROOT / "data" / "databento" / "es_1h" / "*.csv.zst"))):
        t = pc.read_csv(pa.input_stream(f, compression="zstd")).to_pandas()
        ts = pd.to_datetime(t.ts_event, utc=True).dt.tz_convert(NY)
        m = ts.dt.hour == 15
        for day, o, c in zip(ts[m].dt.date, t.open[m], t.close[m]):
            if o > 0 and c > 0:
                out[day] = math.log(c / o)
    return out


def coin_opens(coin):
    d = pd.read_parquet(ROOT / "data" / "klines_1h" / f"{coin}USDT.parquet", columns=["t", "open"])
    ny = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert(NY)
    s = pd.Series(d.open.values, index=pd.MultiIndex.from_arrays([ny.dt.date, ny.dt.hour]))
    return s[~s.index.duplicated(keep="first")].to_dict()


def build(opens, days):
    """Rows for consecutive full-close days present in `days` ({date: es_close}). `opens`: {(date, hour): price}."""
    rows = []
    ds = sorted(days)
    for prev, d in zip(ds[:-1], ds[1:]):
        keys = [(prev, 16), (d, 14), (d, 15), (d, 16), (d + timedelta(days=1), 9)]
        if not all(k in opens and opens[k] > 0 for k in keys):
            continue
        p16p, p14, p15, p16, pn9 = (opens[k] for k in keys)
        rows.append({"day": d, "r_day": math.log(p15 / p16p), "r_close": math.log(p16 / p15),
                     "x_pre": math.log(p14 / p16p), "r_pre": math.log(p15 / p14), "r_after": math.log(pn9 / p16),
                     "es_close": days[d]})
    return pd.DataFrame(rows)


def ols_hc1(y, X):
    """OLS with an intercept; returns (coefficients, HC1 standard errors). X: 2-D array without the constant."""
    y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    n, k = X.shape
    xtx = np.linalg.inv(X.T @ X)
    b = xtx @ X.T @ y
    e = y - X @ b
    v = xtx @ (X.T * e ** 2) @ X @ xtx * n / (n - k)
    return b, np.sqrt(np.diag(v))


def slope(df, y, x):
    if len(df) < 30:
        return {"n": len(df), "b": None, "t": None}
    b, se = ols_hc1(df[y], df[[x]].values)
    return {"n": len(df), "b": float(b[1]), "t": float(b[1] / se[1])}


def money(df, mult):
    """One trade per day with |r_day| >= THRESH: sign(r_day) held 15:00 -> 16:00, net bp."""
    t = df[df.r_day.abs() >= THRESH]
    pnl = np.sign(t.r_day) * t.r_close * 1e4 - mult * COST_1X_BP
    n = len(pnl)
    mean = float(pnl.mean()) if n else None
    tstat = float(mean / (pnl.std(ddof=1) / math.sqrt(n))) if n > 2 and pnl.std(ddof=1) > 0 else None
    by_year = {int(y): round(float(g.mean()), 2) for y, g in pnl.groupby(pd.to_datetime(t.day).dt.year)} if n else {}
    return {"n": n, "mean_bp": mean, "t": tstat, "by_year": by_year}


def period(df, span):
    d = pd.to_datetime(df.day)
    return df[(d >= span[0]) & (d <= span[1])]


def analyse(df):
    out = {}
    for name, span in (("pre", PRE), ("post", POST)):
        p = period(df, span)
        r = {"close": slope(p, "r_close", "r_day"), "placebo": slope(p, "r_pre", "x_pre"),
             "after": slope(p, "r_after", "r_day")}
        if len(p) >= 30:
            b, se = ols_hc1(p.r_close, p[["r_day", "es_close"]].values)
            r["close_with_es"] = {"b": float(b[1]), "t": float(b[1] / se[1])}
        r["money"] = {f"{m}x": money(p, m) for m in (1, 2, 3)}
        out[name] = r
    return out


def decide(res):
    btc, eth = res["BTC"]["post"], res["ETH"]["post"]
    c = btc["close"]
    ok = (c["t"] is not None and c["t"] >= 2.5 and c["b"] > 0
          and btc["placebo"]["b"] is not None and c["b"] > btc["placebo"]["b"]
          and eth["close"]["b"] is not None and eth["close"]["b"] > 0)
    return "PASS" if ok else "NULL"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "run"])
    a = ap.parse_args()
    days = es_days()
    frames = {c: build(coin_opens(c), days) for c in ("BTC", "ETH")}
    if a.mode == "check":
        for c, df in frames.items():
            print(c, {n: len(period(df, s)) for n, s in (("pre", PRE), ("post", POST))},
                  "big days post", int((period(df, POST).r_day.abs() >= THRESH).sum()))
        return
    from lab import prereg
    prereg.verify(EXP / "PREREG.md")
    res_dir = EXP / "results"
    if (res_dir / "report.json").exists():
        sys.exit("results exist: the read runs once")
    res = {c: analyse(df) for c, df in frames.items()}
    res["verdict"] = decide(res)
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "report.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
