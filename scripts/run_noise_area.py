"""PROP3: the published same-day trend rule on a US index (Zarattini, Aziz and Barbon 2024, "Beat the Market", final version of the rule,
from the authors' own code), on free one-minute bid quotes (HistData.com, New York clock).

The rule: sigma(minute) = mean over the last 14 sessions of |price / open - 1| at that minute; upper band = max(open, last close) x (1 + sigma),
lower band = min(open, last close) x (1 - sigma). At 10:00, 10:30, ... 15:30: long above the upper band and the day's average price, short below
the lower band and the average price, flat otherwise. Out at 16:00. Size min(4, 2% / volatility of the last 14 days).
One change: the files hold no volume, so the average price is weighted by time, not by volume.

usage: python scripts/run_noise_area.py DATA_FOLDER            seen years, against the authors' monthly table
"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

LOOK, TARGET, CAP, MARKS = 14, 0.02, 4.0, np.arange(29, 389, 30)
SIDE = {"SPXUSD": 0.41e-4, "NSXUSD": 0.41e-4}          # one fill at 1x: half of 0.6 point on 7,323 (FTMO US500, 2026-12-22); assumed the same on the Nasdaq
SEEN_END = "2025-02-01"
AUTHORS = """2011 0.8 2.5 4.9 -5.5 -0.4 8.2 0.7 6.7 -0.8 3.0 1.8 1.7|2012 0.5 -4.6 -0.6 7.5 0.3 4.9 3.6 -0.6 4.2 2.9 -1.4 3.3
2013 -1.4 8.4 -5.8 6.4 -6.9 2.9 -5.8 -2.5 1.8 4.9 6.2 2.5|2014 4.6 2.2 1.2 3.0 -0.5 -1.6 4.9 -3.7 2.2 3.1 -1.1 -2.1
2015 -2.2 -1.3 8.5 -5.6 1.2 4.6 5.5 3.4 -0.4 -0.7 3.2 1.7|2016 -1.0 -1.9 1.3 -1.4 0.4 -7.3 -3.1 -5.2 8.4 -5.0 1.4 0.7
2017 -3.3 0.9 1.7 -3.3 -2.4 0.4 -1.8 3.6 -1.1 2.9 -2.2 -2.3|2018 3.5 8.9 7.2 3.5 -4.7 2.0 6.2 -1.7 -3.5 13.4 3.0 12.5
2019 0.9 -0.7 2.9 0.9 -5.1 -0.5 1.4 6.8 -1.4 2.6 -1.7 1.0|2020 5.3 1.9 -0.5 -1.8 -0.2 8.0 0.1 -1.8 14.3 2.8 -1.1 -1.9
2021 7.8 3.1 0.7 6.1 2.6 -1.0 2.8 1.7 2.8 3.3 -3.2 4.1|2022 -5.5 2.8 0.2 9.0 2.1 0.5 0.2 6.3 -1.0 5.8 1.6 0.7
2023 2.9 -1.3 7.8 1.8 2.9 4.1 2.2 6.0 2.9 -1.1 0.5 3.8|2024 8.8 -1.5 -0.4 5.8 -4.3 1.6 8.2 -2.8 4.1 6.7 -2.6 5.7|2025 -1.2""".replace("\n", "|")


def bars(folder, pair, start, end):
    """One row a session: 390 closes, the open, and typical prices; minutes without a quote carry the last one. A session with a hole of more than 15
    minutes, or that stops before 15:55, is left out (holidays, half days and holes of the source)."""
    out = {}
    for p in sorted(Path(folder).glob(f"{pair}_*.zip")):
        if not int(start[:4]) <= int(p.stem.split("_")[1][:4]) <= int(end[:4]):
            continue
        z = zipfile.ZipFile(p)
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        d = pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"])
        t = pd.to_datetime(d.t, format="%Y%m%d %H%M%S")
        m = (t.dt.hour * 60 + t.dt.minute - 570).to_numpy()
        k = (m >= 0) & (m < 390) & (t.dt.dayofweek < 5).to_numpy() & (t >= start).to_numpy() & (t < end).to_numpy()
        d, m, day = d[k], m[k], t[k].dt.normalize().to_numpy()
        for x, i in d.groupby(day).indices.items():
            q, mm = d.iloc[i], m[i]
            if mm[0] > 5 or mm[-1] < 385 or np.diff(mm).max() > 15:
                continue
            f = np.full((3, 390), np.nan)
            f[:, mm] = [q.c, (q.h + q.l + q.c) / 3, q.o]
            c = pd.Series(f[0]).ffill().bfill().to_numpy()
            out[pd.Timestamp(x)] = (c, np.where(np.isfinite(f[1]), f[1], c), f[2][mm[0]])
    days = sorted(out)
    return pd.DatetimeIndex(days), np.array([out[x][0] for x in days]), np.array([out[x][1] for x in days]), np.array([out[x][2] for x in days])


def rule(days, c, typ, o):
    """Per session: gross return on capital, fills in units of capital, exposure size. Everything known when it is used."""
    move = np.abs(c / o[:, None] - 1)
    ret = np.r_[np.nan, c[1:, -1] / c[:-1, -1] - 1]
    avg = np.cumsum(typ, 1) / np.arange(1, 391)
    rows = []
    for d in range(LOOK + 1, len(days)):
        sig = move[d - LOOK:d].mean(0)
        up, lo = max(o[d], c[d - 1, -1]) * (1 + sig), min(o[d], c[d - 1, -1]) * (1 - sig)
        x = c[d, MARKS]
        s = np.where((x > up[MARKS]) & (x > avg[d, MARKS]), 1, np.where((x < lo[MARKS]) & (x < avg[d, MARKS]), -1, 0))
        size = min(CAP, TARGET / ret[d - LOOK:d].std(ddof=1))
        px = np.r_[x, c[d, -1]]
        rows.append((size * float(s @ np.diff(px)) / o[d], size * float(np.abs(np.diff(np.r_[0, s, 0])).sum()), size, int(np.abs(np.diff(np.r_[0, s])).astype(bool).sum())))
    return pd.DataFrame(rows, columns=["gross", "fills", "size", "orders"], index=days[LOOK + 1:])


def stats(y):
    m, s = y.mean() * 252, y.std() * np.sqrt(252)
    return f"n {len(y):4d} mean {m:6.1%} vol {s:5.1%} Sharpe {m / s:5.2f} t {m / s * np.sqrt(len(y) / 252):5.2f} skew {y.skew():4.1f} up {np.mean(y > 0):.2f} bp a day {1e4 * y.mean():5.1f}"


def main():
    folder = sys.argv[1]
    a = {f"{r.split()[0]}-{i + 1:02d}": float(v) / 100 for r in AUTHORS.split("|") for i, v in enumerate(r.split()[1:])}
    a = pd.Series(a)
    for pair in ("SPXUSD", "NSXUSD"):
        days, c, typ, o = bars(folder, pair, "2010-11-01", SEEN_END)
        t = rule(days, c, typ, o)
        t = t[t.index >= "2011-01-01"]
        their = t.gross - t.fills * 0.0045 / (np.interp(np.arange(len(t)), [0, len(t) - 1], [127, 600]))
        print(f"== {pair}: {len(t)} sessions, {t.index[0]:%Y-%m-%d} to {t.index[-1]:%Y-%m-%d}; {t.fills.mean():.2f} of capital traded a day, size {t['size'].mean():.2f}")
        for tag, y in (("before costs", t.gross), ("authors' costs", their), ("1x", t.gross - t.fills * SIDE[pair]), ("2x", t.gross - 2 * t.fills * SIDE[pair]), ("3x", t.gross - 3 * t.fills * SIDE[pair])):
            print(f"  {tag:15s} {stats(y)}")
        mon = (1 + their).groupby(their.index.strftime("%Y-%m")).prod() - 1
        n = their.groupby(their.index.strftime("%Y-%m")).size()
        k = a.index.intersection(mon.index[n >= 17])
        print(f"  months against the authors' table (S&P 500): {len(k)} with 17 sessions or more, correlation {np.corrcoef(a[k], mon[k])[0, 1]:.2f}; mean {mon[k].mean():.2%} against {a[k].mean():.2%}")
        y2 = t.gross - 2 * t.fills * SIDE[pair]
        print("  net at 2x by year:", " ".join(f"{q}: {v:+.1%}" for q, v in y2.groupby(y2.index.year).sum().items()))


if __name__ == "__main__":
    main()
