"""CB2 (docs/reviews/open_questions.md): a cross-venue parting still at 200 bp an hour later, filled at minute prices.

Signal as scripts/measure_crash_basis.py (CB1) at 500 bp. Decision at the close of the next hour: same sign, gap at 200 bp
or more, both venues traded in that hour. Entry and exit at the close of the first minute, DELAY minutes or more after the
decision, in which both venues trade; no such minute within WINDOW minutes: no trade (an exit takes each leg's last print).

usage: python scripts/measure_crash_fill.py kraken-1h                  (hourly Kraken candles, public, to 2026-09-30)
       python scripts/measure_crash_fill.py read binance gate|kraken   (minute files fetched and kept under data/crash_1m)"""
import gzip
import io
import json
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.events import clustered_t  # noqa: E402
from scripts import measure_crash_basis as cb  # noqa: E402

cb.DIRS["kraken"] = ("kraken_hist/open/candles_1h", "volume")
TH, STILL = 500e-4, 200e-4
DELAY, WINDOW, M = 5, 30, 60_000
COSTS = {"1x": 28.0, "2x": 56.0, "3x": 84.0}             # bp a round trip of both legs
DIR = ROOT / "data/crash_1m"


def raw(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * 2 ** k)
        except OSError:
            time.sleep(2 * 2 ** k)
    raise RuntimeError(url)


def bars(venue, sym, day):
    """The minutes with a trade of one UTC day (of its month on Gate): t (ms, start), close, v, high, low."""
    month = venue == "gate"
    p = DIR / venue / f"{sym}-{day:%Y%m}.parquet" if month else DIR / venue / f"{sym}-{day:%Y%m%d}.parquet"
    if not p.exists():
        if venue == "binance":
            b = raw(f"https://data.binance.vision/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{day:%Y-%m-%d}.zip")
            d = pd.DataFrame(columns=range(5))
            if b:
                z = zipfile.ZipFile(io.BytesIO(b))
                d = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
                d = d[pd.to_numeric(d[0], errors="coerce").notna()][[0, 4, 5, 2, 3]].astype(float)
        elif month:
            b = raw(f"https://download.gatedata.org/futures_usdt/candlesticks_1m/{day:%Y%m}/{sym}-{day:%Y%m}.csv.gz")
            d = pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None)[[0, 2, 1, 3, 4]] if b else pd.DataFrame(columns=range(5))
            d = d.astype(float)
            d[0] *= 1000
        else:
            a = int(day.timestamp())
            b = json.loads(raw(f"https://futures.kraken.com/api/charts/v1/trade/{sym}/1m?from={a}&to={a + 86_399}"))
            d = pd.DataFrame([[c[k] for k in ("time", "close", "volume", "high", "low")] for c in b["candles"]], columns=range(5))
        d.columns = ["t", "close", "v", "high", "low"]
        d = d.astype(float)
        p.parent.mkdir(parents=True, exist_ok=True)
        own = p.with_suffix(f".{threading.get_ident()}")          # two events may ask for the same month at once
        d.to_parquet(own, index=False)
        own.rename(p)
    d = pd.read_parquet(p)
    return d[d.v > 0]


def minutes(venue, sym, day):
    """{minute start (ms): close}."""
    d = bars(venue, sym, day)
    return dict(zip(d.t.astype("int64"), d.close))


def minute_map(venue, sym, t0, t1):
    out = {}
    for day in pd.date_range(pd.Timestamp(t0, unit="ms").floor("D"), pd.Timestamp(t1, unit="ms").floor("D")):
        out |= minutes(venue, sym, day.tz_localize("UTC"))
    return out


def fill(a, b, t):
    """(time, price A, price B) at the first minute from t + DELAY to t + WINDOW with a trade on both, else None."""
    for k in range(DELAY, WINDOW + 1):
        u = t + (k - 1) * M                             # the minute that ends at t + k
        if u in a and u in b:
            return u + M, a[u], b[u]
    return None


def last(a, t):
    """Last price printed at or before time t."""
    k = [u for u in a if u + M <= t]
    return a[max(k)] if k else np.nan


def events(series):
    """Signals of CB1 at TH whose gap is still there at the next close: coin, hour index of the decision, side, exit hour."""
    out = []
    for c, (a, b) in series.items():
        t, x, r, med = cb.signals(a, b, TH)
        busy = -1
        for k in t:
            e = k + 1
            if e <= busy or e + 1 >= len(x) or not np.isfinite(r[e]):
                continue
            s = np.sign(x[k])
            if s * (r[e] - med[k]) < STILL:
                continue
            q, hourly = cb.trade(a[0], b[0], r, med, k, float(s), len(x))
            busy = q
            out.append({"coin": c, "e": int(e), "q": int(q), "sign": float(s), "signal_bp": abs(x[k]) * 1e4,
                        "still_bp": s * (r[e] - med[k]) * 1e4, "hourly_bp": hourly * 1e4})
    return pd.DataFrame(out)


def price(ev, names, va, vb):
    """Add the minute fills. Side +1: A was dear, so A is sold and B bought."""
    rows = []
    for x in ev.itertuples():
        ta, tb = cb.START + (x.e + 1) * cb.H, cb.START + (x.q + 1) * cb.H      # closes of the decision and exit hours
        sa, sb = names[x.coin]
        a, b = (minute_map(v, s, ta, tb + WINDOW * M) for v, s in ((va, sa), (vb, sb)))
        i = fill(a, b, ta)
        if i is None:
            rows.append((np.nan, np.nan, np.nan))
            continue
        o = fill(a, b, tb) or (tb + WINDOW * M, last(a, tb + WINDOW * M), last(b, tb + WINDOW * M))
        rows.append((x.sign * (np.log(i[1] / i[2])) * 1e4, (i[0] - ta) / M,
                     x.sign * (-(o[1] / i[1] - 1) + (o[2] / i[2] - 1)) * 1e4))
    return ev.assign(**dict(zip(("entry_raw_bp", "entry_min", "gross"), np.array(rows).T.reshape(3, -1))))


def report(d):
    d = d.assign(when=pd.to_datetime(cb.START + (d.e + 1) * cb.H, unit="ms"))
    f = d[d.gross.notna()]
    day = f.when.dt.floor("D")
    print(f"events {len(d)}, filled {len(f)}, on {day.nunique()} days; median delay {f.entry_min.median():.0f} min; the same "
          f"trades at hourly closes {f.hourly_bp.mean():+.0f} bp gross, at minute fills {f.gross.mean():+.0f}")
    for k, c in COSTS.items():
        n = f.gross - c
        _, mu, t = clustered_t(n.to_numpy(), day.to_numpy())
        s = n.groupby(day).sum()
        print(f"  {k}: net {mu:+.0f} bp a trade, day-clustered t {t:.2f}; without the best day "
              f"{n[day != s.idxmax()].mean():+.0f} ({s.idxmax().date()}); above 0 {(n > 0).mean():.0%}; worst {n.min():+.0f}, "
              f"best {n.max():+.0f}, skew {n.skew():.2f}")
    n = f.gross - COSTS["3x"]
    print("  by year at 3x:", {int(y): (len(v), round(v.mean())) for y, v in n.groupby(f.when.dt.year)})
    return f


def kraken_hourly():
    sym = pd.read_csv(cb.SYMBOLS, dtype=str).fillna("").kraken
    out = ROOT / "data/kraken_hist/open/candles_1h"
    out.mkdir(parents=True, exist_ok=True)

    def one(s):
        p = out / f"{s}.parquet"
        if p.exists():
            return
        rows, a = [], int(pd.Timestamp("2022-03-01", tz="UTC").timestamp())
        while a < cb.END // 1000:
            b = min(a + 1900 * 3600, cb.END // 1000 - 1)
            d = json.loads(raw(f"https://futures.kraken.com/api/charts/v1/trade/{s}/1h?from={a}&to={b}") or b'{"candles": []}')
            rows += [(c["time"], float(c["close"]), float(c["volume"])) for c in d["candles"]]
            a = b + 1
            time.sleep(0.1)
        d = pd.DataFrame(rows, columns=["t", "close", "volume"]).drop_duplicates("t").sort_values("t")
        d[d.t < cb.END].to_parquet(p, index=False)

    todo = sorted(set(sym) - {""})
    with ThreadPoolExecutor(4) as pool:
        for i, _ in enumerate(pool.map(one, todo), 1):
            if i % 20 == 0:
                print(i, len(todo), flush=True)


def read(va, vb):
    sym = pd.read_csv(cb.SYMBOLS, dtype=str).fillna("")
    S, names = {}, {}
    for r in sym.itertuples():
        a, b = (getattr(r, v) for v in (va, vb))
        x, y = cb.load(va, a), cb.load(vb, b)
        if x is not None and y is not None:
            S[r.key], names[r.key] = (x, y), (a, b)
    ev = events(S)
    print(f"{va}+{vb}: {len(S)} coins, {len(ev)} events")
    with ThreadPoolExecutor(6) as pool:                       # fill the minute cache first
        jobs = set()
        for x in ev.itertuples():
            t0, t1 = (pd.Timestamp(cb.START + k * cb.H, unit="ms") for k in (x.e + 1, x.q + 2))
            for d in pd.date_range(t0.floor("D"), t1.floor("D")):
                jobs |= {(v, names[x.coin][i], d.replace(day=1) if v == "gate" else d) for i, v in enumerate((va, vb))}
        list(pool.map(lambda j: minutes(j[0], j[1], j[2].tz_localize("UTC")), sorted(jobs)))
    f = report(price(ev, names, va, vb))
    f.to_csv(DIR / f"trades_{va}_{vb}.csv", index=False)


if __name__ == "__main__":
    kraken_hourly() if sys.argv[1] == "kraken-1h" else read(*sys.argv[2:4])
