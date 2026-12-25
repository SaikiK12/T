"""R1412 unlock_large_v1: sell a coin at the close of D-7 against bitcoin, buy it back at the close of the day D of a large insider unlock.

An event counts when the tokens freed are worth at least 0.82 day of the contract's mean daily volume (30 days ending at D-8, R181's threshold). The list
of events is the calendar as it stood at D-8: experiments/unlock_large_v1/events.csv first, then the daily copies unlock/<day>.csv of the branch
claude/xyz-books-data. Prices, volumes and payments are Binance's public files (data.binance.vision).

usage: python scripts/run_unlock_large.py count [until]   volume ratios and the number of large events so far; no price move
       python scripts/run_unlock_large.py look 1|2        the read, once each: the first 20, then the first 45 large events
"""
import io
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "unlock_large_v1"
DATA = ROOT / "data" / "unlock_large"
BASE = "https://data.binance.vision/data/futures/um"
VMIN, HOLD, COST = 0.82, 7, 0.0040          # days of volume; days held; two legs, 20 bp each there and back
FIRST = "2026-11-03"
LOOKS = {1: (20, 0.008), 2: (45, 0.028)}    # large events needed; nominal level (weeks are few: 1.5% and 3.5% in fact, see power.txt)
LAST, FEWEST = "2028-12-31", 30              # look 2 is read on what there is after LAST, if there are 30 at least
BRANCH = "origin/claude/xyz-books-data"
DAY = pd.Timedelta(days=1)


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lab/1"}), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"no answer: {url}")


def table(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str)
    return d[pd.to_numeric(d[0], errors="coerce").notna()]


def stamp(s):
    s = s.astype(np.int64)
    return pd.to_datetime(s.where(s < 10**14, s // 1000), unit="ms")


def days_of(sym, a, b):
    """Daily bars of the days a..b: whole past months from the monthly files, the rest day by day. Columns day, close, quote volume."""
    out, m = [], a.replace(day=1)
    while m <= b:
        e = m + pd.offsets.MonthEnd(0)
        raw = get(f"{BASE}/monthly/klines/{sym}/1d/{sym}-1d-{m:%Y-%m}.zip") if e < pd.Timestamp.now("UTC").tz_localize(None).normalize() - 3 * DAY else None
        parts = [raw] if raw else [get(f"{BASE}/daily/klines/{sym}/1d/{sym}-1d-{d:%Y-%m-%d}.zip") for d in pd.date_range(max(a, m), min(b, e))]
        for r in parts:
            if r:
                t = table(r)
                out.append(pd.DataFrame({"day": stamp(t[0]).dt.normalize(), "close": t[4].astype(float), "qv": t[7].astype(float)}))
        m = e + DAY
    d = pd.concat(out) if out else pd.DataFrame({"day": pd.to_datetime([]), "close": [], "qv": []})
    return d[(d.day >= a) & (d.day <= b)].drop_duplicates("day").sort_values("day")


def payments(sym, a, b):
    """Settled payments (what a buyer pays) of the months a..b; a month without a file stays missing."""
    out, have = [], []
    for m in pd.period_range(a, b, freq="M"):
        raw = get(f"{BASE}/monthly/fundingRate/{sym}/{sym}-fundingRate-{m}.zip")
        if raw:
            t = table(raw)
            have.append(str(m))
            out.append(pd.DataFrame({"t": stamp(t[0]), "rate": t[2].astype(float)}))
    return (pd.concat(out) if out else pd.DataFrame({"t": pd.to_datetime([]), "rate": []})), have


def copies():
    """The dated calendars: {day of the copy: rows}. The frozen file holds two (20 October and 25 December 2026)."""
    subprocess.run(["git", "fetch", "-q", "origin", BRANCH.removeprefix("origin/")], cwd=ROOT, check=True)
    f = pd.read_csv(LANE / "events.csv", parse_dates=["day"])
    out = {pd.Timestamp(k): g.drop(columns="list") for k, g in f.groupby("list")}
    names = subprocess.run(["git", "ls-tree", "--name-only", BRANCH, "unlock/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    for n in names:
        day = pd.Timestamp(Path(n).stem)
        if day not in out:
            txt = subprocess.run(["git", "show", f"{BRANCH}:{n}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
            out[day] = pd.read_csv(io.StringIO(txt), parse_dates=["day"])
    return out


def holes(dates, until):
    """Days D from 3 January 2027 to `until` without a calendar copy dated D-15 to D-8: a stopped recorder is not read as an empty calendar."""
    return [d for d in pd.date_range("2027-01-03", until) if not any(d - 15 * DAY <= x <= d - 8 * DAY for x in dates)]


def listed(until, cal=None):
    """Every event up to a day, each taken from the last calendar dated D-8 or before, 14 days apart on one contract."""
    cal = copies() if cal is None else cal
    dates, rows = sorted(cal), []
    if gone := holes(dates, until):
        raise SystemExit(f"no calendar copy eight to fifteen days before {len(gone)} days, the first {gone[0]:%Y-%m-%d}: the recorder stopped")
    for i, d in enumerate(dates):
        g = cal[d]
        lo, hi = d + 8 * DAY, (dates[i + 1] + 8 * DAY if i + 1 < len(dates) else pd.Timestamp.max)
        rows.append(g[(g.day >= lo) & (g.day < hi)])
    e = pd.concat(rows, ignore_index=True)
    e = e[(e.day >= FIRST) & (e.day <= until)].sort_values(["day", "perp"], kind="stable")
    keep, last = [], {}
    for i, r in zip(e.index, e.itertuples()):
        if r.perp not in last or r.day - last[r.perp] >= 14 * DAY:
            keep.append(i)
            last[r.perp] = r.day
    return e.loc[keep].reset_index(drop=True)


def fetch(e, tag):
    """Bars and payments of every contract of the list, kept under data/unlock_large/<tag>/."""
    out = DATA / tag
    out.mkdir(parents=True, exist_ok=True)
    span = {s: (g.day.min() - 37 * DAY, g.day.max()) for s, g in e.groupby("perp")}
    span["BTCUSDT"] = (e.day.min() - 8 * DAY, e.day.max())

    def one(s):
        a, b = span[s]
        d = days_of(s, a, b)
        if not len(d):
            raise SystemExit(f"{s}: no bar at all from {a:%Y-%m-%d} to {b:%Y-%m-%d}; nothing is read until this is understood")
        d.to_csv(out / f"{s}_bars.csv", index=False)
        p, have = payments(s, a, b)
        p.to_csv(out / f"{s}_pay.csv", index=False)
        return s, len(d), have

    with ThreadPoolExecutor(8) as ex:
        info = {s: {"days": n, "payment_months": h} for s, n, h in ex.map(one, span)}
    (out / "fetch.json").write_text(json.dumps(info, indent=1))


def load(tag, syms):
    bars, pay, d = {}, {}, DATA / tag
    have = json.loads((d / "fetch.json").read_text())
    for s in syms:
        bars[s] = pd.read_csv(d / f"{s}_bars.csv", parse_dates=["day"]).set_index("day")
        pay[s] = (pd.read_csv(d / f"{s}_pay.csv", parse_dates=["t"]), set(have[s]["payment_months"]))
    return bars, pay


def ratio(ev, bars):
    """Tokens freed, in days of the contract's own volume: price at D-8, mean of the days with trades from D-37 to D-8 (20 at least)."""
    b = bars[ev.perp]
    w = b[(b.index >= ev.day - 37 * DAY) & (b.index <= ev.day - 8 * DAY) & (b.qv > 0)]
    if len(w) < 20 or ev.day - 8 * DAY not in w.index:
        return np.nan
    if ev.price == ev.price and not 1 / 3 <= w.close[ev.day - 8 * DAY] / (ev.price * ev.mult) <= 3:
        return np.nan                                      # another coin under the same ticker
    return ev.tokens * w.close[ev.day - 8 * DAY] / ev.mult / w.qv.mean()


def why(ev, bars, v):
    """In words, what became of an event of the list."""
    if v == v:
        return "large" if v >= VMIN else "small"
    b = bars[ev.perp]
    n = int(((b.index >= ev.day - 37 * DAY) & (b.index <= ev.day - 8 * DAY) & (b.qv > 0)).sum())
    return f"{n} days of trades" if n < 20 else ("no trade at D-8" if ev.day - 8 * DAY not in b.index or not b.qv[ev.day - 8 * DAY] > 0 else "another coin under this ticker")


def paid(sym, a, b, pay):
    """Sum of the payments settled after the sale and before the purchase (closes of days a and b, 00:00 UTC); None when a month is missing."""
    p, have = pay[sym]
    lo, hi = a + DAY, b + DAY
    if not {str(m) for m in pd.period_range(lo, b, freq="M")} <= have:
        return None
    x = p[(p.t > lo + pd.Timedelta(minutes=5)) & (p.t < hi - pd.Timedelta(minutes=5))]
    return float(x.rate.sum())


def outcome(ev, bars, pay):
    """Gain of one leg's size: short the coin, long bitcoin, close of D-7 to close of D; costs off. Then the same with payments."""
    c, b, a = bars[ev.perp], bars["BTCUSDT"], ev.day - HOLD * DAY
    held = c[(c.index <= ev.day) & (c.qv > 0)]             # a contract that stops is closed at its last traded close
    coin, btc = held.close.iloc[-1] / c.close[a] - 1, b.close[ev.day] / b.close[a] - 1
    f, g = paid(ev.perp, a, ev.day, pay), paid("BTCUSDT", a, ev.day, pay)
    net = -coin + btc - COST
    return {"net": net, "pay": None if f is None or g is None else f - g, "stopped": bool(held.index[-1] < ev.day)}


def tstat(x, weeks):
    """Mean over its error, weeks taken as blocks; and the number of weeks."""
    x, w = np.asarray(x, float), np.asarray(weeks)
    m, k = x.mean(), len(set(w))
    if k < 2:
        return float("nan"), k
    r = pd.Series(x - m).groupby(w).sum()
    return float(m / (np.sqrt((r**2).sum() * k / (k - 1)) / len(x))), k


def word(x, weeks, coins, france, alpha):
    """The word of a look, from the net of each event."""
    x, coins, france = np.asarray(x, float), np.asarray(coins), np.asarray(france, bool)
    t, k = tstat(x, weeks)
    if x.mean() <= 0:
        return "FADED"
    z = NormalDist().inv_cdf(1 - alpha)
    bar = z + (z**3 + z) / (4 * max(k - 1, 1))             # Student's quantile, first correction
    per = pd.Series(x).groupby(coins)
    rest = x[coins != per.sum().idxmax()]
    sound = per.mean().mean() > 0 and len(rest) and rest.mean() > 0 and france.any() and x[france].mean() > 0
    return "PAYS" if t >= bar and sound else ("CONTINUE" if alpha == LOOKS[1][1] else "UNDECIDED")


def ratios(until, tag):
    e = listed(until)
    fetch(e, tag)
    bars, pay = load(tag, sorted(set(e.perp)) + ["BTCUSDT"])
    e["V"] = [ratio(r, bars) for r in e.itertuples()]
    sold = [r.day - HOLD * DAY in bars[r.perp].index and bars[r.perp].qv[r.day - HOLD * DAY] > 0 for r in e.itertuples()]
    e["why"] = [why(r, bars, v) for r, v in zip(e.itertuples(), e.V)]
    e.loc[~np.array(sold, bool), "why"] = "no trade on the day of the sale"
    e["large"] = (e.V >= VMIN) & np.array(sold, bool)                  # no trade on the day we would sell: no position
    return e, bars, pay


def line(name, x):
    t, k = tstat(x.used, x.week)
    return (f"{name}: n {len(x)}, weeks {k}, coins {x.perp.nunique()}, mean {100 * x.used.mean():+.2f}%, deviation {100 * x.used.std():.1f}, t {t:.2f}, "
            f"above zero {int((x.used > 0).sum())}, worst {100 * x.used.min():+.1f}, best {100 * x.used.max():+.1f}, "
            f"at twice the cost {100 * (x.used.mean() - COST):+.2f}, three times {100 * (x.used.mean() - 2 * COST):+.2f}")


def due(n, large, today):
    """The day of the last event a look reads, or None when it is not due."""
    need = LOOKS[n][0]
    if len(large) >= need:
        return large.day.iloc[need - 1]
    return large.day.iloc[-1] if n == 2 and today > pd.Timestamp(LAST) + 5 * DAY and len(large) >= FEWEST else None


def look(n, today=None):
    out = LANE / "results" / f"look{n}.csv"
    first = LANE / "results" / "look1.txt"
    if out.exists() or (n == 2 and not (first.exists() and "word: CONTINUE" in first.read_text())):
        raise SystemExit(f"look {n}: already read, or look 1 has not said CONTINUE")
    today = today or pd.Timestamp.now("UTC").tz_localize(None).normalize()
    until = min((today.replace(day=1) - DAY) if today.day > 5 else (today.replace(day=1) - DAY).replace(day=1) - DAY, pd.Timestamp(LAST))
    e, bars, pay = ratios(until, f"look{n}_{pd.Timestamp.now('UTC'):%Y%m%d_%H%M%S}")  # whole past months only: the payments are published by month
    end = due(n, e[e.large], today)
    if end is None:
        raise SystemExit(f"look {n}: {int(e.large.sum())} large events of the {LOOKS[n][0]} it needs")
    g = e[e.large].head(LOOKS[n][0]).copy()
    o = [outcome(r, bars, pay) for r in g.itertuples()]
    if any(x["pay"] is None for x in o):
        raise SystemExit("payments missing for " + ", ".join(r.perp for r, x in zip(g.itertuples(), o) if x["pay"] is None))
    g = g.assign(**{k: [x[k] for x in o] for k in ("net", "pay", "stopped")})
    g["week"], g["used"] = g.day.dt.strftime("%G%V"), g.net + g.pay
    small = [outcome(r, bars, pay)["net"] for r in e[(e.V < VMIN) & (e.day <= end)].itertuples() if r.day - HOLD * DAY in bars[r.perp].index]
    txt = "\n".join([line("all large", g)] + ([line("open from France", g[g.france])] if g.france.any() else [])
                    + [f"payments: {100 * g.pay.mean():+.2f}% an event; one vote per coin: {100 * g.groupby('perp').used.mean().mean():+.2f}%",
                       f"small ones, for comparison, payments left out: n {len(small)}, mean {100 * np.mean(small) if small else 0:+.2f}%",
                       "word: " + word(g.used, g.week, g.perp, g.france, LOOKS[n][1])])
    out.parent.mkdir(exist_ok=True)
    g.to_csv(out, index=False, lineterminator="\n")
    e[["day", "perp", "V", "why"]].to_csv(out.with_name(f"look{n}_list.csv"), index=False, lineterminator="\n")
    (LANE / "results" / f"look{n}.txt").write_text(txt + "\n")
    print(txt)


def count(until=None):
    until = pd.Timestamp(until) if until else pd.Timestamp.now("UTC").tz_localize(None).normalize() - 2 * DAY
    e, _, _ = ratios(until, f"count_{pd.Timestamp.now('UTC'):%Y%m%d_%H%M%S}")
    print(len(e), "events;", int(e.V.notna().sum()), "with a volume ratio;", int(e.large.sum()), "large, of which", int(e.france[e.large].sum()), "open from France")
    print(e.why.value_counts().to_dict())
    print(e[e.large][["day", "perp", "frac", "V", "france"]].round(3).to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "count":
        count(*sys.argv[2:3])
    else:
        look(int(sys.argv[2]))
