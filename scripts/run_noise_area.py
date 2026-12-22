"""PROP3: the published same-day trend rule on a US index (Zarattini, Aziz and Barbon 2024, "Beat the Market", final version of the rule,
from the authors' own code), on free one-minute bid quotes (HistData.com; its clock: see `local`).

The rule: sigma(minute) = mean over the last 14 sessions of |price / open - 1| at that minute; upper band = max(open, last close) x (1 + sigma),
lower band = min(open, last close) x (1 - sigma). At 10:00, 10:30, ... 15:30: long above the upper band and the day's average price, short below
the lower band and the average price, flat otherwise. Out at 16:00. Size min(4, 2% / volatility of the last 14 days).
One change: the files hold no volume, so the average price is weighted by time, not by volume.

usage: python scripts/run_noise_area.py DATA_FOLDER            seen years, against the authors' monthly table (M587)
       python scripts/run_noise_area.py DATA_FOLDER --frozen   the frozen read of R572, once
"""
import hashlib
import io
import json
import sys
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiments/noise_area_v1"
LOOK, TARGET, CAP = 14, 0.02, 4.0
# clock of the exchange, minute of the open, minutes of the session, one fill at 1x: half the live spread over the price, ftmo.com/en/symbols, 2026-12-22, 12:20 UTC
MARKET = {"SPXUSD": ("America/New_York", 570, 390, 0.60 / 7321.7 / 2), "NSXUSD": ("America/New_York", 570, 390, 1.75 / 27551.5 / 2),
          "GRXEUR": ("Europe/Berlin", 540, 510, 1.13 / 25948.9 / 2), "UKXGBP": ("Europe/London", 480, 510, 0.65 / 10776.8 / 2),
          "JPXJPY": ("Asia/Tokyo", 540, 360, 10.0 / 60434.5 / 2)}
SEEN_SHARPE = 0.91                                      # both US indices, 2011 to 2024, one minute late, 1x (M587)
SEEN_END, END = "2025-02-01", "2026-10-01"
AUTHORS = """2011 0.8 2.5 4.9 -5.5 -0.4 8.2 0.7 6.7 -0.8 3.0 1.8 1.7|2012 0.5 -4.6 -0.6 7.5 0.3 4.9 3.6 -0.6 4.2 2.9 -1.4 3.3
2013 -1.4 8.4 -5.8 6.4 -6.9 2.9 -5.8 -2.5 1.8 4.9 6.2 2.5|2014 4.6 2.2 1.2 3.0 -0.5 -1.6 4.9 -3.7 2.2 3.1 -1.1 -2.1
2015 -2.2 -1.3 8.5 -5.6 1.2 4.6 5.5 3.4 -0.4 -0.7 3.2 1.7|2016 -1.0 -1.9 1.3 -1.4 0.4 -7.3 -3.1 -5.2 8.4 -5.0 1.4 0.7
2017 -3.3 0.9 1.7 -3.3 -2.4 0.4 -1.8 3.6 -1.1 2.9 -2.2 -2.3|2018 3.5 8.9 7.2 3.5 -4.7 2.0 6.2 -1.7 -3.5 13.4 3.0 12.5
2019 0.9 -0.7 2.9 0.9 -5.1 -0.5 1.4 6.8 -1.4 2.6 -1.7 1.0|2020 5.3 1.9 -0.5 -1.8 -0.2 8.0 0.1 -1.8 14.3 2.8 -1.1 -1.9
2021 7.8 3.1 0.7 6.1 2.6 -1.0 2.8 1.7 2.8 3.3 -3.2 4.1|2022 -5.5 2.8 0.2 9.0 2.1 0.5 0.2 6.3 -1.0 5.8 1.6 0.7
2023 2.9 -1.3 7.8 1.8 2.9 4.1 2.2 6.0 2.9 -1.1 0.5 3.8|2024 8.8 -1.5 -0.4 5.8 -4.3 1.6 8.2 -2.8 4.1 6.7 -2.6 5.7|2025 -1.2""".replace("\n", "|")


def local(stamps, year, tz, shift=None):
    """The files' clock, turned into the exchange's. To 2018 it is New York's. From 2019 it is a broker's server less seven hours, and the server keeps
    European summer time: it differs from New York's by an hour in March and at the end of October (measured on the 9:30, 9:00 and 8:00 opening bursts)."""
    if shift if shift is not None else year >= 2019:
        t = (stamps + pd.Timedelta(hours=7)).dt.tz_localize("Europe/Helsinki", ambiguous="NaT", nonexistent="NaT")
    else:
        t = stamps.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    return t.dt.tz_convert(tz).dt.tz_localize(None)


def clock_burst(folder, pair, year):
    """In the weeks when the two clocks differ: mean range of the opening minute over that of the 17 minutes before it, as `bars` reads the clock and by the
    other clock. No return is computed. `inf` when the source has no quote before the open."""
    tz, first, _, _ = MARKET[pair]
    d = pd.concat([read(p) for p in sorted(Path(folder).glob(f"{pair}_{year}*.zip"))])
    t0 = pd.to_datetime(d.t, format="%Y%m%d %H%M%S")
    a, b = local(t0, year, tz), local(t0, year, tz, shift=year < 2019)
    k = (a != b).to_numpy() & a.notna().to_numpy() & b.notna().to_numpy() & (t0.dt.dayofweek < 5).to_numpy()
    out = []
    for t in (a[k], b[k]):
        g = np.log(d.h.to_numpy()[k] / d.l.to_numpy()[k])
        g = pd.Series(g).groupby((t.dt.hour * 60 + t.dt.minute).to_numpy() - first).mean()
        out.append(float(g.get(0, np.nan) / g.reindex(range(-20, -3)).mean()) if g.reindex(range(-20, -3)).notna().any() else np.inf)
    return out


def read(path):
    z = zipfile.ZipFile(path)
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    return pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"])


@lru_cache(None)
def bars(folder, pair, start, end):
    """One row a session: closes by minute, the open, and typical prices; minutes without a quote carry the last one. A session with a hole of more
    than 15 minutes (65 over Tokyo's lunch), or whose first quote is after minute 5 or last quote before the fifth from the end, is left out (holidays, half days, holes of the source)."""
    tz, first, size, _ = MARKET[pair]
    out = {}
    for p in sorted(Path(folder).glob(f"{pair}_*.zip")):
        if not int(start[:4]) <= int(p.stem.split("_")[1][:4]) <= int(end[:4]):
            continue
        d = read(p)
        t = local(pd.to_datetime(d.t, format="%Y%m%d %H%M%S"), int(p.stem.split("_")[1][:4]), tz)
        m = (t.dt.hour * 60 + t.dt.minute - first).fillna(-1).astype(int).to_numpy()
        k = (m >= 0) & (m < size) & (t.dt.dayofweek < 5).to_numpy() & (t >= start).to_numpy() & (t < end).to_numpy()
        d, m, day = d[k], m[k], t[k].dt.normalize().to_numpy()
        for x, i in d.groupby(day).indices.items():
            q, mm = d.iloc[i], m[i]
            gap = np.diff(mm)
            if tz == "Asia/Tokyo":
                gap = np.where((mm[:-1] >= 145) & (mm[1:] <= 215), gap - 50, gap)
            if mm[0] > 5 or mm[-1] < size - 5 or len(mm) < size // 4 or gap.max() > 15 or pd.Timestamp(x) in out:
                continue
            f = np.full((3, size), np.nan)
            f[:, mm] = [q.c, (q.h + q.l + q.c) / 3, q.o]
            c = pd.Series(f[0]).ffill().bfill().to_numpy()
            out[pd.Timestamp(x)] = (c, np.where(np.isfinite(f[1]), f[1], c), f[2][mm[0]])
    days = sorted(out)
    return pd.DatetimeIndex(days), np.array([out[x][0] for x in days]), np.array([out[x][1] for x in days]), np.array([out[x][2] for x in days])


def rule(days, c, typ, o, late=0):
    """Per session: gross return on capital, fills in units of capital, exposure size. Everything known when it is used. `late`: minutes between
    the price that gives the order and the price of the fill; the exit at the end of the session is an order known in advance."""
    n = c.shape[1]
    marks = np.arange(29, n - 1, 30)
    move = np.abs(c / o[:, None] - 1)
    ret = np.r_[np.nan, c[1:, -1] / c[:-1, -1] - 1]
    avg = np.cumsum(typ, 1) / np.arange(1, n + 1)
    rows = []
    for d in range(LOOK + 1, len(days)):
        sig = move[d - LOOK:d].mean(0)
        up, lo = max(o[d], c[d - 1, -1]) * (1 + sig), min(o[d], c[d - 1, -1]) * (1 - sig)
        x = c[d, marks]
        s = np.where((x > up[marks]) & (x > avg[d, marks]), 1, np.where((x < lo[marks]) & (x < avg[d, marks]), -1, 0))
        size = min(CAP, TARGET / ret[d - LOOK:d].std(ddof=1))
        px = np.r_[c[d, marks + late], c[d, -1]]
        rows.append((size * float(s @ np.diff(px)) / o[d], size * float(np.abs(np.diff(np.r_[0, s, 0])).sum()), size, int(np.abs(np.diff(np.r_[0, s])).astype(bool).sum())))
    return pd.DataFrame(rows, columns=["gross", "fills", "size", "orders"], index=days[LOOK + 1:])


def stats(y):
    m, s = y.mean() * 252, y.std() * np.sqrt(252)
    return f"n {len(y):4d} mean {m:6.1%} vol {s:5.1%} Sharpe {m / s:5.2f} t {m / s * np.sqrt(len(y) / 252):5.2f} skew {y.skew():4.1f} up {np.mean(y > 0):.2f} bp a day {1e4 * y.mean():5.1f}"


def book(folder, pairs, start, end, late, mults=(1, 2, 3)):
    """Net a session of each market, then the plain mean of the markets open that day (local dates). Warm-up sessions come before `start`."""
    warm = (pd.Timestamp(start) - pd.Timedelta(days=45)).strftime("%Y-%m-%d")
    one = {}
    for p in pairs:
        t = rule(*bars(folder, p, warm, end), late=late)
        one[p] = t[t.index >= start]
    nets = {m: pd.DataFrame({p: t.gross - m * MARKET[p][3] * t.fills for p, t in one.items()}).sort_index() for m in mults}
    return one, nets


def by_month(y):
    m = y.groupby(y.index.strftime("%Y-%m")).sum()
    return float(m.mean() / m.std(ddof=1) * np.sqrt(len(m))), float(student.ppf(0.975, len(m) - 1)), m


def word_markets(t, crit, mean2):
    """PASS: the mean is above zero by months, and still above zero at twice the spread. REVERSED: below zero by as much. Otherwise NULL."""
    return "PASS" if t >= crit and mean2 > 0 else "REVERSED" if t <= -crit else "NULL"


def word_time(t, years, sharpe=None):
    """How much likelier the months after the paper are if the seen Sharpe (or `sharpe`) is true than if it is zero."""
    d = (SEEN_SHARPE if sharpe is None else sharpe) * np.sqrt(years)
    lr = float(np.exp(d * t - d * d / 2))
    return lr, "SUPPORTS" if lr >= 3 else "AGAINST" if lr <= 1 / 3 else "SILENT"


def describe(one, nets):
    y = nets[1].mean(axis=1)
    t, crit, m = by_month(y)
    r = {"sessions": len(y), "months": len(m), "fewest_sessions_in_a_month": int(y.groupby(y.index.strftime("%Y-%m")).size().min()), "t_month": t, "crit": crit, "sharpe": float(y.mean() / y.std() * np.sqrt(252)), "bp_day_1x": 1e4 * float(y.mean()),
         "bp_day_2x": 1e4 * float(nets[2].mean(axis=1).mean()), "bp_day_3x": 1e4 * float(nets[3].mean(axis=1).mean()), "skew_day": float(y.skew()), "skew_month": float(m.skew()),
         "up_days": float((y > 0).mean()), "up_months": float((m > 0).mean()), "worst_day": float(y.min()), "worst_month": float(m.min()), "best_month": float(m.max()),
         "best_month_share": float(m.max() / m.sum()), "by_year": {int(k): float(v) for k, v in y.groupby(y.index.year).sum().items()}}
    r["markets"] = {p: {"sessions": len(o), "bp_day_gross": 1e4 * float(o.gross.mean()), "bp_day_1x": 1e4 * float(nets[1][p].mean()), "bp_day_2x": 1e4 * float(nets[2][p].mean()),
                        "sharpe_1x": float(nets[1][p].mean() / nets[1][p].std() * np.sqrt(252)), "fills": float(o.fills.mean()), "size": float(o["size"].mean()),
                        "breakeven_bp_a_fill": 1e4 * float(o.gross.sum() / o.fills.sum())} for p, o in one.items()}
    return r


US, OTHERS = ("SPXUSD", "NSXUSD"), ("GRXEUR", "UKXGBP")


def frozen(folder):
    sys.path.insert(0, str(ROOT))
    from lab.prereg import verify
    verify(EXP / "PREREG.md")
    spec = (EXP / "PREREG.md").read_text()
    for q in (Path(__file__), ROOT / "tests/test_noise_area.py"):
        assert hashlib.sha256(q.read_bytes()).hexdigest() in spec, f"{q} changed since the freeze"
    for p in US + OTHERS:
        for y in (2025, 2026):
            right, wrong = clock_burst(folder, p, y)
            assert right > 1.5 * wrong, f"{p} {y}: the clock is not the one written ({right:.1f} against {wrong:.1f})"
    res = EXP / "results"
    res.mkdir(exist_ok=True)
    (res / ".read_started").touch(exist_ok=False)
    out = {}
    for tag, pairs, start in (("after the paper, US", US, SEEN_END), ("other markets", OTHERS, "2011-01-01"),
                              ("other markets since October 2024", OTHERS, "2024-10-01"), ("Nikkei, outside the decision", ("JPXJPY",), "2011-01-01")):
        for late in (1, 0, 5):
            one, nets = book(folder, pairs, start, END, late)
            out[f"{tag}, {late} min late"] = describe(one, nets)
            if late == 1:
                nets[1].to_csv(res / f"net_1x_{tag.split(',')[0].replace(' ', '_')}.csv")
    a, b = out["after the paper, US, 1 min late"], out["other markets, 1 min late"]
    lr, w = word_time(a["t_month"], a["sessions"] / 252)
    out = {"markets": word_markets(b["t_month"], b["crit"], b["bp_day_2x"]), "time": w, "time_likelihood_ratio": lr,
           "same_at_half_the_seen_sharpe": word_time(a["t_month"], a["sessions"] / 252, SEEN_SHARPE / 2), **out}
    out["paper_lane"] = out["markets"] == "PASS" and w != "AGAINST" and a["bp_day_1x"] > 0
    (res / "decision.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def main():
    folder = sys.argv[1]
    if "--frozen" in sys.argv:
        return frozen(folder)
    a = {f"{r.split()[0]}-{i + 1:02d}": float(v) / 100 for r in AUTHORS.split("|") for i, v in enumerate(r.split()[1:])}
    a = pd.Series(a)
    for pair in ("SPXUSD", "NSXUSD"):
        days, c, typ, o = bars(folder, pair, "2010-11-01", SEEN_END)
        t = rule(days, c, typ, o)
        t = t[t.index >= "2011-01-01"]
        their = t.gross - t.fills * 0.0045 / (np.interp(np.arange(len(t)), [0, len(t) - 1], [127, 600]))
        print(f"== {pair}: {len(t)} sessions, {t.index[0]:%Y-%m-%d} to {t.index[-1]:%Y-%m-%d}; {t.fills.mean():.2f} of capital traded a day, size {t['size'].mean():.2f}")
        for tag, y in (("before costs", t.gross), ("authors' costs", their), ("1x", t.gross - t.fills * MARKET[pair][3]), ("2x", t.gross - 2 * t.fills * MARKET[pair][3]), ("3x", t.gross - 3 * t.fills * MARKET[pair][3])):
            print(f"  {tag:15s} {stats(y)}")
        mon = (1 + their).groupby(their.index.strftime("%Y-%m")).prod() - 1
        n = their.groupby(their.index.strftime("%Y-%m")).size()
        k = a.index.intersection(mon.index[n >= 17])
        print(f"  months against the authors' table (S&P 500): {len(k)} with 17 sessions or more, correlation {np.corrcoef(a[k], mon[k])[0, 1]:.2f}; mean {mon[k].mean():.2%} against {a[k].mean():.2%}")
        y2 = t.gross - 2 * t.fills * MARKET[pair][3]
        print("  net at 2x by year:", " ".join(f"{q}: {v:+.1%}" for q, v in y2.groupby(y2.index.year).sum().items()))


if __name__ == "__main__":
    main()
