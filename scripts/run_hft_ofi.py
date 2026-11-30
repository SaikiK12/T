"""R534 hft_ofi_v1: does top-of-book order-flow imbalance predict the next second's move by more than a taker pays?

The HFT plan's feasibility read (plan step 6; M081/M084 rescoped to data held). Data: `data/hft/book/*.parquet`,
recorded 2026-10-28..11-05 by `scripts/record_hft.py`: one row per (venue, symbol, 100 ms bucket) with an update,
holding the last best bid/ask and their sizes.

Per (venue, symbol), in time order:
- OFI of each update against the previous one (`lab.tape.ofi`, Cont, Kukanov and Stoikov 2014, eq. 2), summed per
  second; standardized per (venue, symbol, day) by its standard deviation;
- mid at the last update of each second; the next second's mid log return in bp (seconds with no update carry the
  mid forward);
- decided pair: Binance BTCUSDT and ETHUSDT.

usage: python scripts/run_hft_ofi.py check   (rows and seconds only; no return statistic)
       python scripts/run_hft_ofi.py run     (once, after the PREREG is frozen)
"""
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LANE = ROOT / "experiments" / "hft_ofi_v1"
DECIDED = [("binance", "BTCUSDT"), ("binance", "ETHUSDT")]
TAKER_BP = 5.0      # Binance USD-M taker fee per side, bp (assumed; the lab's cost notes use 5 bp)


def ofi_series(df):
    """OFI per update for one (venue, symbol), sorted by t; first row 0."""
    b, bq, a, aq = (df[c].to_numpy(float) for c in ("bid", "bq", "ask", "aq"))
    pb, pbq, pa, paq = (np.r_[x[0], x[:-1]] for x in (b, bq, a, aq))
    e = np.where(b >= pb, bq, 0.0) - np.where(b <= pb, pbq, 0.0) - np.where(a <= pa, aq, 0.0) + np.where(a >= pa, paq, 0.0)
    e[0] = 0.0
    return e


def per_second(df):
    """Seconds table for one (venue, symbol): z-scored OFI, mid, next-second mid return (bp)."""
    df = df.sort_values("t").reset_index(drop=True)
    df["ofi"] = ofi_series(df)
    df["mid"] = (df.bid + df.ask) / 2
    df["sec"] = df.t // 1000
    g = df.groupby("sec").agg(ofi=("ofi", "sum"), mid=("mid", "last"))
    full = pd.RangeIndex(g.index.min(), g.index.max() + 1)
    g = g.reindex(full)
    g["ofi"] = g["ofi"].fillna(0.0)
    g["mid"] = g["mid"].ffill()
    g["ret_next_bp"] = (np.log(g["mid"].shift(-1)) - np.log(g["mid"])) * 1e4
    g["ret_now_bp"] = (np.log(g["mid"]) - np.log(g["mid"].shift(1))) * 1e4
    sd = g["ofi"].std()
    g["z"] = g["ofi"] / sd if sd > 0 else 0.0
    return g.dropna()


def ols(y, x):
    """Slope, HAC (lag 5) t and R2 of y on x with an intercept."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    X = np.column_stack([np.ones(len(x)), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    xc = x - x.mean()
    u = xc * e
    s = (u @ u) + 2 * sum((1 - l / 6) * (u[l:] @ u[:-l]) for l in range(1, 6))
    se = math.sqrt(s) / (xc @ xc)
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return float(b[1]), float(b[1] / se), float(r2)


def load(files):
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


def run(check_only=False):
    files = sorted(glob.glob(str(ROOT / "data" / "hft" / "book" / "*.parquet")))
    if not check_only:
        from lab.prereg import verify
        verify(LANE / "PREREG.md")
        if (LANE / "results" / "report.json").exists():
            raise SystemExit("results exist: this lane is read once")
    book = load(files)
    rep = {"files": [Path(f).name for f in files], "series": {}}
    for (v, s), df in book.groupby(["v", "s"]):
        days = []
        for day, d in df.groupby(pd.to_datetime(df.t, unit="ms").dt.date):
            days.append(per_second(d))
        sec = pd.concat(days)
        if check_only:
            rep["series"][f"{v}:{s}"] = {"updates": int(len(df)), "seconds": int(len(sec))}
            continue
        slope, t, r2 = ols(sec["ret_next_bp"], sec["z"])
        slope0, t0, r20 = ols(sec["ret_now_bp"], sec["z"])
        dec = sec["z"].quantile(0.9), sec["z"].quantile(0.1)
        top = sec.loc[sec["z"] >= dec[0], "ret_next_bp"].mean()
        bot = sec.loc[sec["z"] <= dec[1], "ret_next_bp"].mean()
        rep["series"][f"{v}:{s}"] = {"seconds": int(len(sec)), "next_slope_bp_per_sd": slope, "next_t": t,
                                     "next_r2": r2, "now_slope_bp_per_sd": slope0, "now_t": t0, "now_r2": r20,
                                     "top_decile_next_bp": float(top), "bottom_decile_next_bp": float(bot),
                                     "decile_spread_bp": float(top - bot)}
    if check_only:
        print(json.dumps(rep, indent=1))
        return rep
    dec = [rep["series"][f"{v}:{s}"] for v, s in DECIDED]
    rep["taker_bp"] = TAKER_BP
    rep["verdict"] = ("ABOVE_TAKER_COST" if all(d["top_decile_next_bp"] > TAKER_BP and -d["bottom_decile_next_bp"] > TAKER_BP
                                               for d in dec) else "BELOW_TAKER_COST")
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    (LANE / "results" / "report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    if sys.argv[1:] not in (["run"], ["check"]):
        raise SystemExit("usage: python scripts/run_hft_ofi.py check|run")
    run(check_only=sys.argv[1] == "check")
