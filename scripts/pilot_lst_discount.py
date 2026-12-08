"""GE1 pilot (unregistered, seen data to 2026-11-18): the LST discount on Binance (WBETH/ETH, BNSOL/SOL).

count: episodes on hourly closes, by year, for the Gemini agent's F4_T1/T2 rules and deeper variants.
fill:  the same episodes re-priced at taker fills from Binance's daily aggTrades (first buyer-initiated trade after the
       signal hour's close for the entry, first seller-initiated trade after the exit hour's close for the exit);
       downloads the aggTrades files of the episode days into AGG_DIR (outside the repo) and writes
       AGG_DIR/episodes_taker.csv.
Page: docs/reviews/lst_discount_count_20261208.md. Data: data/lst_1h/raw (docs/provenance/lst_1h.json).

usage: python scripts/pilot_lst_discount.py count
       python scripts/pilot_lst_discount.py fill AGG_DIR
"""
import glob, math, os, sys, time, urllib.request, zipfile
import numpy as np, pandas as pd
ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
RAW = str(ROOT / "data" / "lst_1h" / "raw")
def load(sym):
    rows = []
    for f in sorted(glob.glob(f"{RAW}/{sym}-1h-*.zip")):
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():
                df = pd.read_csv(z.open(n), header=None)
                rows.append(df.iloc[:, [0, 4]])
    d = pd.concat(rows); d.columns = ["t", "close"]
    d["t"] = np.where(d["t"] > 1e14, d["t"] // 1000, d["t"])  # 2025+ files are in microseconds
    d["ts"] = pd.to_datetime(d["t"], unit="ms", utc=True)
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    return d[d["ts"] < "2026-11-19"]
def disc_series(p, lookback=168):
    out = np.zeros(len(p))
    for i in range(len(p)):
        if i < 24: continue
        win = np.sort(p[max(0, i - lookback):i])
        fair = win[min(len(win) - 1, int(0.90 * len(win)))]
        out[i] = math.log(p[i] / fair) * 1e4
    return out


def count():
    for sym, (ent, ex) in {"WBETHETH": (-15, -3), "BNSOLSOL": (-25, -5)}.items():
        d = load(sym); p = d["close"].to_numpy(float); ds = disc_series(p)
        gaps = (d["ts"].diff().dt.total_seconds() / 3600).fillna(1)
        print(f"\n{sym}: {len(d)} hours {d.ts.iloc[0]:%Y-%m-%d}..{d.ts.iloc[-1]:%Y-%m-%d}; hours missing {int((gaps-1).clip(lower=0).sum())}")
        for E, X in [(ent, ex), (-30, -5), (-50, -10)]:
            eps = []; inpos = False
            for i in range(len(ds)):
                if not inpos and ds[i] <= E: inpos, s, mn = True, i, ds[i]
                elif inpos:
                    mn = min(mn, ds[i])
                    if ds[i] >= X: eps.append((d.ts[s], i - s, mn)); inpos = False
            if inpos: eps.append((d.ts[s], len(ds) - s, mn))
            e = pd.DataFrame(eps, columns=["start", "hours", "min_bp"])
            by = e.groupby(e.start.dt.year).agg(n=("hours", "size"), med_hours=("hours", "median"), med_depth=("min_bp", "median"), worst=("min_bp", "min")) if len(e) else "none"
            print(f"  entry <= {E} bp, exit >= {X} bp: {len(e)} episodes")
            print(by if isinstance(by, str) else by.round(1).to_string())
        print("  share of hours with discount <= -15 / -30 / -50 bp:",
              [round(float((ds <= t).mean()) * 100, 2) for t in (-15, -30, -50)], "%")


AGG_URL = "https://data.binance.vision/data/spot/daily/aggTrades/{s}/{s}-aggTrades-{d}.zip"
_cache = {}
OUT_DIR = None
def day_trades(sym, day):
    key = (sym, day)
    if key in _cache: return _cache[key]
    f = os.path.join(OUT_DIR, f"{sym}-{day}.zip")
    if not os.path.exists(f):
        for k in range(4):
            try:
                with urllib.request.urlopen(AGG_URL.format(s=sym, d=day), timeout=60) as r, open(f + ".part", "wb") as w: w.write(r.read())
                os.replace(f + ".part", f); break
            except Exception as ex:
                if k == 3: raise
                time.sleep(2 ** k)
    with zipfile.ZipFile(f) as z:
        t = pd.read_csv(z.open(z.namelist()[0]), header=None)
    t = t.iloc[:, [1, 5, 6]]; t.columns = ["price", "ts", "buyer_maker"]
    t["ts"] = np.where(t["ts"] > 1e14, t["ts"] // 1000, t["ts"])
    t["buyer_maker"] = t["buyer_maker"].astype(str).str.lower().eq("true")
    _cache[key] = t; return t
def first_trade(sym, after_ms, buyer_taker):
    """First trade after after_ms whose taker side is buy (buyer_taker) or sell; looks up to 2 days ahead."""
    for k in range(3):
        day = pd.Timestamp(after_ms, unit="ms", tz="UTC").normalize() + pd.Timedelta(days=k)
        if day >= pd.Timestamp("2026-11-19", tz="UTC"): return None
        t = day_trades(sym, day.strftime("%Y-%m-%d"))
        m = t[(t.ts >= after_ms) & (t.buyer_maker == (not buyer_taker))]
        if len(m): return float(m.price.iloc[0]), int(m.ts.iloc[0])
    return None

def fill(OUT):
    global OUT_DIR
    OUT_DIR = OUT
    _cache.clear()
    rows = []
    for sym, rules in {"WBETHETH": [(-15, -3), (-30, -5)], "BNSOLSOL": [(-25, -5), (-30, -5)]}.items():
        d = load(sym); p = d["close"].to_numpy(float); ds = disc_series(p); t0 = d["t"].to_numpy()
        for E, X in rules:
            for delay in (0, 1):
                inpos = False
                for i in range(len(ds)):
                    if not inpos and ds[i] <= E: inpos, s = True, i
                    elif inpos and ds[i] >= X:
                        inpos = False
                        close_s = int(t0[s]) + 3600_000 + delay * 3600_000   # kline open time + 1h = close
                        close_e = int(t0[i]) + 3600_000
                        if close_e <= close_s: continue
                        a = first_trade(sym, close_s, True); b = first_trade(sym, close_e, False)
                        if a is None or b is None: continue
                        rows.append((sym, E, X, delay, d.ts[s], ds[s], math.log(p[i] / p[s]) * 1e4,
                                     math.log(b[0] / a[0]) * 1e4, (a[1] - close_s) / 1000))
    e = pd.DataFrame(rows, columns=["sym", "E", "X", "delay_h", "start", "entry_disc", "gross_close_bp", "gross_taker_bp", "wait_s"])
    e.to_csv(os.path.join(OUT, "episodes_taker.csv"), index=False)
    e["year"] = e.start.dt.year
    for c in (0, 15, 20): e[f"net{c}"] = e.gross_taker_bp - c
    g = e.groupby(["sym", "E", "X", "delay_h", "year"]).agg(n=("start", "size"), close_sum=("gross_close_bp", "sum"),
         taker_sum=("gross_taker_bp", "sum"), taker_med=("gross_taker_bp", "median"), net15=("net15", "sum"), net20=("net20", "sum"),
         wins20=("net20", lambda x: int((x > 0).sum())), wait_med_s=("wait_s", "median"))
    print(g.round(1).to_string())
    for k, x in e.groupby(["sym", "E", "X", "delay_h"]):
        y = x[(x.start < "2025-10-09") | (x.start > "2025-10-16")]
        print(k, "all n", len(x), "taker sum", round(x.gross_taker_bp.sum(), 1), "| without 10-10 week: n", len(y),
              "taker sum", round(y.gross_taker_bp.sum(), 1), "net15", round((y.gross_taker_bp - 15).sum(), 1), "net20", round((y.gross_taker_bp - 20).sum(), 1))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "count":
        count()
    elif len(sys.argv) >= 3 and sys.argv[1] == "fill":
        os.makedirs(sys.argv[2], exist_ok=True)
        fill(sys.argv[2])
    else:
        sys.exit(__doc__)
