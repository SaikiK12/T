"""R575 `trend_age_v1`: does following a move pay less as a market gets older? State currencies since 1971 (FRED H.10), then coins since their first day on Binance futures.

For each market and month: raw = sum over days of z x r / s, where z is R573's signal (the last 1, 2, 4 and 8 weeks, each move over its usual size, cut at 2), s the usual daily move and r the return
of the next day after a delay. y is the same with r - m, m being the market's own drift before the eight weeks: a currency that only slides pays for it in interest, a coin does not.
Then gain = (one constant a month) + b log2(1 + age in years): markets of different ages are compared in the same month, so the calendar cannot answer in the place of age.

usage: python scripts/run_trend_age.py fetch FOLDER           # the currency files, with their sha256
       python scripts/run_trend_age.py run FOLDER             # once
"""
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
EXP = ROOT / "experiments/trend_age_v1"
FLOAT = {"DEXCAUS": "1970-06-01", "DEXUSUK": "1972-06-23", "DEXSZUS": "1973-01-23", "DEXJPUS": "1973-02-12", "DEXDNUS": "1973-03-19", "DEXNOUS": "1973-03-19", "DEXSDUS": "1973-03-19",
         "DEXSIUS": "1973-06-21", "DEXMAUS": "1973-06-21", "DEXTAUS": "1979-02-01", "DEXSFUS": "1979-01-24", "DEXUSAL": "1983-12-12", "DEXUSNZ": "1985-03-04", "DEXINUS": "1993-03-01",
         "DEXMXUS": "1994-12-22", "DEXTHUS": "1997-07-02", "DEXKOUS": "1997-12-17", "DEXBZUS": "1999-01-18", "DEXSLUS": "2001-01-23", "DEXCHUS": "2005-07-21"}
# Left out: the euro (the Danish crown follows the mark, then the euro, since 1971), the Hong Kong dollar (pegged since 1983) and the bolivar (cut three times).
HELD = {"DEXSIUS", "DEXMAUS", "DEXINUS", "DEXSLUS", "DEXTAUS", "DEXCHUS"}      # floating by name, held in a narrow band by their central bank for most of the time: the answer is also given without them
FREE = 0.0010                                                  # and a month counts when the median daily move of the 250 days before it was above 0.10%: a peg, even one that jumps, is under it
END = "2026-10-01"
OLD = {"BTC", "ETH", "BTCDOM", "DEFI", "USDC", "PAXG", "XAUT"}     # markets older than their contract, and baskets; with them, every stock, index, metal or energy contract of the list below
FILE_START = {pd.Timestamp("2020-01-01"), pd.Timestamp("2021-01-01")}     # files that begin with the archive, not with the coin: age unknown, left out
TRADFI = ROOT / "experiments/venue_gap_v1/results/tradfi_symbols.json"
SIZE = {"fx": 0.30, "coins": 0.26}                              # b worth finding, a month and per doubling of age: a Sharpe a year that falls by 0.25 (currencies), by 0.17 (coins)
LATE = 1990                                                     # the first floats (1970 to 1985) and the later ones have a constant each: else "young" is only "emerging"


def signal(p, looks):
    """z and s from log prices, one row a day."""
    s = p.diff().rolling(30, min_periods=20).std()
    return sum(((p - p.shift(k)) / (s * np.sqrt(k))).clip(-2, 2) for k in looks) / len(looks), s


def market(p, ret, looks, free, born, drift=True):
    """Monthly rows of one market. `p`: log price that decides, `ret`: return earned by a decision of that day, `free`: which months count. Age: years since `born`, at the month's start.
    Without `drift`, a day counts as soon as the signal exists, and y is given for the months whose drift is known throughout."""
    z, s = signal(p, looks)
    r = p.diff()
    r = r.clip(-4 * s.shift(1), 4 * s.shift(1)).where(p.index >= born + pd.Timedelta(days=90))      # the drift is learnt after the first ninety days (a launch, a devaluation), without the jumps
    m = r.shift(max(looks)).rolling(250, min_periods=60).mean()                 # and from before the signal's eight weeks: the two share no day
    day = pd.DataFrame({"y": z * ((ret - m) / s).clip(-10, 10), "raw": z * (ret / s).clip(-10, 10), "size": z.abs()})
    day = day.where(day.y.notna() if drift else day.raw.notna())
    g = day.groupby(day.index.to_period("M"))
    out = g.sum(min_count=1)
    out["days"] = g.raw.count()
    out["y"] = out.y.where(g.y.count() == out.days)
    keep = free.reindex(out.index).fillna(False).astype(bool)
    out["age"] = (out.index.to_timestamp() - born).days / 365.25
    return out[keep & (out.days >= 10) & (out.age >= 0)]


def currencies(folder):
    rows = []
    for k in FLOAT:
        d = pd.read_csv(Path(folder) / f"{k}.csv", index_col=0, parse_dates=True).iloc[:, 0]
        p = np.log(pd.to_numeric(d, errors="coerce").dropna())[:END]
        p = p[p.index < END]
        med = np.minimum(p.diff().abs().rolling(250).median(), p.diff().abs().rolling(60).median())       # both: a new peg is seen within three months
        month = med.groupby(med.index.to_period("M")).last().shift(1)          # known when the month opens
        r = p.diff()
        rows.append(market(p, r.shift(-2), (5, 10, 20, 40), month > FREE, pd.Timestamp(FLOAT[k])).assign(who=k, late=float(int(FLOAT[k][:4]) > LATE)))        # decided at noon, traded at the next noon
    return pd.concat(rows)


def coins():
    from run_big_trend import daily
    rows, out = [], set(json.loads(TRADFI.read_text())) | {f"{k}USDT" for k in OLD}
    files = {f.stem: f for d in ("klines_1h_fresh", "klines_1h") for f in sorted((ROOT / "data" / d).glob("*.parquet"))}
    for k, f in files.items():
        if k in out:
            continue
        d = pd.read_parquet(f, columns=["t", "close", "quote_volume"])
        d.index = pd.to_datetime(d.t, unit="ms")
        d = d[d.index < END]
        d = d[d.quote_volume > 0]
        hole = np.flatnonzero(np.diff(d.index.to_numpy()) > np.timedelta64(30, "D"))
        d = d[:hole[0] + 1] if len(hole) else d                                # after a month without a trade the name may be another coin's
        if len(d) < 24 * 150 or d.index[0] in FILE_START:
            continue
        fill, close = daily(d.close)
        p, q = np.log(close.ffill(limit=5)), np.log(fill)
        volume = np.log10(d.quote_volume.groupby(d.index.normalize()).sum().rolling(30, min_periods=20).mean())
        m = volume.groupby(volume.index.to_period("M")).last().shift(1)
        x = market(p, q.shift(-1) - q, (7, 14, 28, 56), pd.Series(True, index=pd.period_range(p.index[0], p.index[-1], freq="M")), d.index[0], drift=False).assign(who=k)
        rows.append(x.assign(volume=m.reindex(x.index)))
    return pd.concat(rows)


def fit(x, y="y", extra=(), own=False):
    """b on log2(1 + age), with one constant a month (and one a market with `own`); errors grouped by month and by market at once. t is read with the smaller number of groups less one."""
    x = x.dropna(subset=[y, "age", *extra])
    cols = np.c_[np.log2(1 + x.age), *[x[e] for e in extra]].astype(float)
    v, when, who = x[y].to_numpy(float), pd.factorize(x.index)[0], pd.factorize(x.who)[0]

    def inside(a):
        for _ in range(500 if own else 1):
            old = a
            if own:
                a = a - pd.DataFrame(a).groupby(who).transform("mean").to_numpy()
            a = a - pd.DataFrame(a).groupby(when).transform("mean").to_numpy()
            if np.abs(a - old).max() < 1e-10:
                break
        return a
    cols, v = inside(cols), inside(v[:, None])[:, 0]
    inv = np.linalg.pinv(cols.T @ cols)
    b = inv @ cols.T @ v
    u = cols * (v - cols @ b)[:, None]

    def meat(g):
        s = pd.DataFrame(u).groupby(g).sum().to_numpy()
        n = len(s)
        return s.T @ s * n / (n - 1)
    one, two = meat(when), meat(who)
    var = inv @ (one + two - u.T @ u) @ inv
    var0 = max(var[0, 0], (inv @ one @ inv)[0, 0], (inv @ two @ inv)[0, 0])     # the two-way sum can come out too small, or below zero, by chance
    n = min(when.max(), who.max())                                             # groups less one
    return {"b": float(b[0]), "se": float(np.sqrt(var0)), "t": float(b[0] / np.sqrt(var0)), "crit": float(student.ppf(0.95, n)), "rows": len(x), "months": int(when.max() + 1), "markets": int(who.max() + 1)}


def word(r, size):
    """AGE: older pays less, b below zero beyond luck. NOT AGE: a fall of `size` per doubling is ruled out. Else OPEN."""
    if r["t"] <= -r["crit"]:
        return "AGE"
    return "NOT AGE" if r["b"] - r["crit"] * r["se"] > -size else "OPEN"


def tables(x, name):
    """What is read beside the answer."""
    main, other, extra = ("y", "raw", ["late"]) if name == "fx" else ("raw", "y", ["volume"])
    edges = (0, 5, 10, 20, 30, 60) if name == "fx" else (0, 1, 2, 3, 7)
    sharpe = lambda g: {"rows": len(g), "sharpe": float(g[main].mean() / g[main].std() * np.sqrt(12)), "other_drift": float(g[other].mean() / g[other].std() * np.sqrt(12))}  # noqa: E731
    x = x.assign(bin=pd.cut(x.age, edges, include_lowest=True).astype(str), era=(x.index.year // edges[1] * edges[1]).astype(str))
    out = {"by_age": {k: sharpe(g) for k, g in x.groupby("bin")}, "by_calendar": {k: sharpe(g) for k, g in x.groupby("era")},
           "by_age_and_calendar": {f"{a} | {b}": sharpe(g) for (a, b), g in x.groupby(["bin", "era"]) if len(g) >= 24}, "other_drift": fit(x, other, extra), "no_group": fit(x, main),
           "one_constant_a_market": fit(x, main, () if name == "fx" else extra, own=True)}
    if name == "fx":
        out["without"] = {k: fit(x[x.who != k], main, extra)["b"] for k in sorted(x.who.unique())}
        out["without_the_held"] = fit(x[~x.who.isin(HELD)], main, extra)
    return main, extra, out


def fetch(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    def one(k):
        raw = urllib.request.urlopen(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={k}&coed=2026-09-30", timeout=60).read()
        (folder / f"{k}.csv").write_bytes(raw)
        return k, hashlib.sha256(raw).hexdigest()
    with ThreadPoolExecutor(4) as pool:
        out = dict(pool.map(one, FLOAT))
    (EXP / "inputs.json").write_text(json.dumps(out, indent=1) + "\n")


def main():
    what, folder = sys.argv[1:3]
    if what == "fetch":
        fetch(folder)
        return
    if what != "run":
        raise SystemExit(__doc__)
    done = EXP / "results/decision.json"
    if done.exists():
        raise SystemExit("already read")
    want = json.loads((EXP / "inputs.json").read_text())
    for k in FLOAT:
        if hashlib.sha256((Path(folder) / f"{k}.csv").read_bytes()).hexdigest() != want[k]:
            raise SystemExit(f"{k} is not the frozen file")
    out = {}
    for name, x in (("fx", currencies(folder)), ("coins", coins())):
        main, extra, beside = tables(x, name)
        r = fit(x, main, extra)
        out[name] = {**r, "word": word(r, SIZE[name]), **beside}
        done.parent.mkdir(exist_ok=True)
        x.assign(month=x.index.astype(str)).to_csv(done.parent / f"{name}.csv", index=False, float_format="%.6g", lineterminator="\n")
    done.write_text(json.dumps(out, indent=1) + "\n")
    print({k: {q: v[q] for q in ("word", "b", "se", "t", "crit")} for k, v in out.items()})


if __name__ == "__main__":
    main()
