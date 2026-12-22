"""CAP1 (docs/reviews/open_questions.md): does the leveraged funds' net short share of CME bitcoin futures forecast the
next 28 days of the carry book, given its trailing 28 days? Weekly regressions, Newey-West 8 weeks, out-of-sample R2.
usage: python scripts/measure_arb_capital.py data/cftc_tff     (docs/provenance/cftc_tff.json)"""
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
H, LAG, OOS = 28, 8, "2024-01-01"


def positions(folder):
    """Share by usable day: positions of Tuesday are published on Friday and used from Saturday 00:00 UTC."""
    out = []
    for f in sorted(Path(folder).glob("tff_20[12][0-9].zip")):
        with zipfile.ZipFile(f) as z:
            d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
        out.append(d[d.Market_and_Exchange_Names.str.strip() == "BITCOIN - CHICAGO MERCANTILE EXCHANGE"])
    d = pd.concat(out)
    t = pd.to_datetime(d["Report_Date_as_YYYY-MM-DD"])
    s = (d.Lev_Money_Positions_Short_All - d.Lev_Money_Positions_Long_All) / d.Open_Interest_All
    x = pd.Series(s.to_numpy(float), index=t + pd.to_timedelta((5 - t.dt.dayofweek) % 7, unit="D")).sort_index()
    return x[~x.index.duplicated(keep="last")]


def nw(X, y, lag=LAG):
    """OLS coefficients and Newey-West t statistics (Bartlett weights)."""
    XtX = np.linalg.inv(X.T @ X)
    b = XtX @ X.T @ y
    u = X * (y - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, lag + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (lag + 1)) * (g + g.T)
    return b, b / np.sqrt(np.diag(XtX @ S @ XtX))


def table(daily, share):
    """Weekly rows: next H days' mean, trailing H days' mean (both bp a day) and the share, known at 00:00 of the day."""
    c = daily.cumsum()
    past = (c - c.shift(H)).shift(1) / H * 1e4            # days d-H .. d-1
    nxt = (c.shift(-(H - 1)) - c.shift(1)) / H * 1e4      # days d .. d+H-1
    return pd.DataFrame({"y": nxt, "past": past}).join(share.rename("share"), how="inner").dropna()


def oos_gain(t, start=OOS):
    """Out-of-sample R2 with the share minus without it; each week is fitted on targets already complete."""
    err = {"with": [], "without": [], "mean": []}
    for d in t.index[t.index >= start]:
        tr, r = t[t.index <= d - pd.Timedelta(days=H)], t.loc[d]
        for k, cols in (("with", ["past", "share"]), ("without", ["past"]), ("mean", [])):
            X = np.column_stack([np.ones(len(tr))] + [tr[c] for c in cols])
            b = np.linalg.lstsq(X, tr.y.to_numpy(), rcond=None)[0]
            err[k].append(r.y - b @ np.r_[1.0, [r[c] for c in cols]])
    sse = {k: float(np.square(v).sum()) for k, v in err.items()}
    return 1 - sse["with"] / sse["mean"], 1 - sse["without"] / sse["mean"], len(err["mean"])


def show(name, daily, share):
    t = table(daily, share)
    X = np.column_stack([np.ones(len(t)), t.past, t.share])
    b, ts = nw(X, t.y.to_numpy())
    b1, t1 = nw(X[:, [0, 2]], t.y.to_numpy())
    w, wo, n = oos_gain(t)
    print(f"{name}: {len(t)} weeks {t.index[0].date()}..{t.index[-1].date()} | y mean {t.y.mean():.2f} bp/day, share "
          f"mean {t.share.mean():.2f} sd {t.share.std():.2f}, corr(share, past) {t.share.corr(t.past):+.2f}")
    print(f"  y = {b[0]:.2f} + {b[1]:.2f} past (t {ts[1]:.1f}) + {b[2]:.2f} share (t {ts[2]:.2f}) | share alone "
          f"{b1[1]:.2f} (t {t1[1]:.2f}) | one sd of share = {b[2] * t.share.std():+.2f} bp/day")
    print(f"  out of sample from {OOS}: R2 with {w:.3f}, without {wo:.3f}, gain {w - wo:+.3f} ({n} weeks)")
    for y, g in t.groupby(t.index.year):
        print(f"    {y}: n {len(g)}, y {g.y.mean():.2f}, past {g.past.mean():.2f}, share {g.share.mean():+.2f}")


def main(folder):
    share = positions(folder)
    p = pd.read_csv(ROOT / "experiments/gap_breadth_v1/results/pair_daily_net_1x.csv", index_col="day", parse_dates=True)
    show("carry book (R525, eight pairs without Kraken, 1x costs)", p.drop(columns=[c for c in p if "kraken" in c]).mean(axis=1), share)
    f = pd.read_parquet(ROOT / "data/fundingRate/BTCUSDT.parquet")
    tc, rc = [c for c in f if "ime" in c or c == "t"][0], [c for c in f if "ate" in c or c == "r"][0]
    d = f.groupby(pd.to_datetime(f[tc], unit="ms").dt.floor("D"))[rc].sum()
    show("BTC funding, Binance", d[d.index <= "2026-09-30"], share)


if __name__ == "__main__":
    main(sys.argv[1])
