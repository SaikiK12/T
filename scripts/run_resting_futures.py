"""Orders left waiting 1% away on trade.xyz's index, metal and currency contracts while their own futures market is shut for the week-end (R1452).

usage: python scripts/run_resting_futures.py fetch pilot|winter    minute candles of the week-ends' days into data/ (git-ignored); every other contract is dropped on arrival
       python scripts/run_resting_futures.py pilot                 the 30 week-ends already read, 17 April to 9 November 2026
       python scripts/run_resting_futures.py count                 the winter: contracts, first days, minutes traded (no price)
       python scripts/run_resting_futures.py power                 what the winter can say, from the pilot's fills and the winter's calendar
       python scripts/run_resting_futures.py read                  the winter, once"""
import io
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
URL = "https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir/resolve/main/candles_1m/candles_1m_{}.parquet"
OUT = ROOT / "experiments/resting_futures_v1/results"
KIND = dict(SP500="index", XYZ100="index", JP225="index", GOLD="metal", SILVER="metal", PLATINUM="metal", PALLADIUM="metal", COPPER="metal",
            EUR="currency", GBP="currency", JPY="currency", CL="energy", BRENTOIL="energy", HO="energy", NATGAS="energy")
SETS = dict(pilot=(ROOT / "data/xyz_fut_minutes", "2026-04-17", "2026-11-09"), winter=(ROOT / "data/xyz_fut_minutes_winter", "2025-11-21", "2026-04-13"))
AWAY, BEYOND, NEED, EVERY, SEASON, LINE, LINES = 100., 5., 1000., 240, 7, .5, 8     # bp from the last trade; bp the market must go past the order; dollars traded in the minutes that went past it; minutes between two placings; days before a new contract enters; share of the capital in a fill; most fills
COST = dict(GOLD=15., JP225=10., GBP=10., PALLADIUM=10.)               # bp in and out: 12 of fees for gold, which has no reduced fee; wide books for the three others; 5 for the rest (1.2 of fees)
EUROS = 2000.


def fetch(name):
    folder, first, last = SETS[name]
    folder.mkdir(parents=True, exist_ok=True)
    for d in pd.date_range(first, last):
        f = folder / f"{d:%Y-%m-%d}.parquet"
        if d.dayofweek not in (4, 5, 6, 0) or f.exists():
            continue
        for k in range(8):
            try:
                b = urllib.request.urlopen(urllib.request.Request(URL.format(f"{d:%Y-%m-%d}"), headers={"User-Agent": "research-client"}), timeout=60).read()
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(min(60, 4 * 2 ** k))
        t = pq.read_table(io.BytesIO(b))
        t = t.filter(pc.is_in(t["coin"], value_set=pa.array([f"xyz:{c}" for c in KIND]))).to_pandas()
        x = pd.DataFrame({c: t[c].astype(float) for c in ("open", "high", "low", "close", "volume")}).assign(coin=t.coin.str[4:], t=t.minute.dt.as_unit("s").astype("int64"))
        x.sort_values(["coin", "t"]).to_parquet(f)
        time.sleep(1)


def load(name):
    x = pd.concat([pd.read_parquet(f) for f in sorted(SETS[name][0].glob("*.parquet"))])
    x["d"] = pd.to_datetime(x.t, unit="s")
    return x.sort_values(["coin", "d"], kind="stable")


def clock(day, hour):
    """An hour of New York as UTC without a zone."""
    return (pd.Timestamp(day) + pd.Timedelta(hours=hour)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def shut(sat):
    """From Friday 17:00 to Sunday 18:00, New York; out by Sunday 20:00."""
    fri, sun = sat - pd.Timedelta(days=1), sat + pd.Timedelta(days=1)
    return clock(fri, 17), clock(sun, 18), clock(sun, 20)


def open_market(sat):
    """The control, futures open: from Thursday 20:00 to Friday 14:00, New York; out by Friday 17:00."""
    fri = sat - pd.Timedelta(days=1)
    return clock(fri, 0) - pd.Timedelta(hours=4), clock(fri, 14), clock(fri, 17)


def saturdays(d):
    return [s for s in pd.DatetimeIndex(d.dt.normalize().unique()).sort_values() if s.dayofweek == 5]


def play(x, window=shut, away=AWAY, beyond=BEYOND, need=NEED, hard=False, late=0, ref="last"):
    """One line a fill: week-end, contract, side, gain in bp before costs, minute of the fill."""
    sats, out = saturdays(x.d), []
    for c, z in x.groupby("coin"):
        d, close, high, low, usd = z.d.to_numpy(), z.close.to_numpy(), z.high.to_numpy(), z.low.to_numpy(), (z.close * z.volume).to_numpy()
        for s in sats:
            a, b, end = window(s)
            if s < z.d.iloc[0] + pd.Timedelta(days=SEASON) or np.searchsorted(d, np.datetime64(a)) == np.searchsorted(d, np.datetime64(a - pd.Timedelta(hours=6))):
                continue
            for side in (1, -1):
                t = a
                while t < b:
                    e = min(t + pd.Timedelta(minutes=EVERY), b)
                    last = close[np.searchsorted(d, np.datetime64(t)) - 1]
                    base = last if ref == "last" else close[np.searchsorted(d, np.datetime64(a)) - 1]
                    p = base * (1 - side * away / 1e4)
                    p = min(p, last) if side > 0 else max(p, last)
                    i, j = np.searchsorted(d, np.datetime64(t + pd.Timedelta(minutes=1))), np.searchsorted(d, np.datetime64(e))
                    hit = np.flatnonzero(low[i:j] < p * (1 - beyond / 1e4) if side > 0 else high[i:j] > p * (1 + beyond / 1e4))
                    hit = hit[np.cumsum(usd[i:j][hit]) >= need]
                    if len(hit):
                        q = np.searchsorted(d, np.datetime64(end + pd.Timedelta(minutes=late))) - 1
                        way = (low if side > 0 else high)[q] if hard else close[q]
                        out.append((s, c, side, side * (way / p - 1) * 1e4, d[i + hit[0]]))
                        break
                    t = e
    return pd.DataFrame(out, columns="s coin side gross t".split()), sats


def book(q, sats, times=1., first=None):
    """One number a week-end, bp of the capital: the first LINES fills, LINE of the capital each, after costs."""
    q = q.sort_values(["s", "t", "coin", "side"])
    q = q[q.groupby("s").cumcount() < LINES]
    net = q.gross - times * q.coin.map(COST).fillna(5.)
    return (LINE * net).groupby(q.s).sum().reindex([s for s in sats if first is None or s >= first], fill_value=0.), net


def word(e):
    t = e.mean() / e.std(ddof=1) * len(e) ** .5
    return ("PAYS" if t >= stats.t.ppf(.95, len(e) - 1) else "LOSES" if e.mean() <= 0 else "UNDECIDED"), t


def line(name, q, sats, first, times=1.):
    e, net = book(q, sats, times, first)
    h = len(e) // 2
    return f"{name:46s} fills {len(q) / len(e):4.2f}  a fill {net.mean():+7.1f} (middle {net.median():+7.1f}, {100 * (net > 0).mean():3.0f}% won)  a week-end {e.mean():+7.1f} bp  t {word(e)[1]:+5.2f}  halves {e.iloc[:h].mean():+6.1f} {e.iloc[h:].mean():+6.1f}  worst {e.min():+6.0f}  {e.mean() / 1e4 * EUROS / 7:+5.2f} euros a day"


def power(times=2000):
    """What the winter can say: each of its week-ends draws one of the pilot's and keeps the fills of the contracts that lived then."""
    x, w = load("pilot"), load("winter")[["coin", "d"]]
    q, sats = play(x[x.coin.map(KIND) != "energy"])
    net, born = q.gross - q.coin.map(COST).fillna(5.), w.groupby("coin").d.min() + pd.Timedelta(days=SEASON)
    seen, unread = ([s for s in days if s >= z.d.min() + pd.Timedelta(days=SEASON)] for days, z in ((sats, x), (saturdays(w.d), w)))
    by, rng, out = {s: [(c, v) for c, v in zip(q.coin[q.s == s], net[q.s == s])] for s in seen}, np.random.default_rng(1452), []
    for share in (1., .5, 0.):
        cut, n, words = (1 - share) * net.mean(), [], []
        for _ in range(times):
            draw = [[v - cut for c, v in by[seen[k]] if c in born.index and born[c] <= s] for s, k in zip(unread, rng.integers(0, len(seen), len(unread)))]
            e = pd.Series([LINE * sum(g[:LINES]) for g in draw])
            n.append(sum(map(len, draw)))
            words.append(word(e)[0] if e.std() > 0 else "UNDECIDED")
        out.append(f"gain real at {share:4.0%}: {len(unread)} week-ends, {np.mean(n):.0f} fills; " + ", ".join(f"{k} {np.mean([v == k for v in words]):.0%}" for k in ("PAYS", "UNDECIDED", "LOSES")))
    return "\n".join(out)


def report(name):
    x = load(name)
    calm = x[x.coin.map(KIND) != "energy"]
    q, sats = play(calm)
    first = min(s for s in sats if s >= x.d.min() + pd.Timedelta(days=SEASON))
    e, net = book(q, sats, 1., first)
    say = [f"{name}: {len(e)} week-ends, Saturdays {e.index[0]:%Y-%m-%d} to {e.index[-1]:%Y-%m-%d}; {len(q)} fills on {q.coin.nunique()} contracts; bp of the capital, {LINE:.0%} a fill",
           line("THE RULE", q, sats, first), "  word: " + word(e)[0] + (" (already read: no word counts)" if name == "pilot" else ""), "",
           line("costs twice", q, sats, first, 2.), line("costs three times", q, sats, first, 3.)]
    for label, kw in {"served by any trade that goes past": dict(need=0.), "passed by 20 bp": dict(beyond=20.), "passed by 50 bp": dict(beyond=50.), "out at the worst price of the last minute": dict(hard=True), "out fifteen minutes later": dict(late=15),
                      "75 bp away": dict(away=75.), "150 bp away": dict(away=150.), "200 bp away": dict(away=200.), "distance from Friday's close": dict(ref="friday"),
                      "CONTROL, Friday, futures open": dict(window=open_market)}.items():
        say.append(line(label, *play(calm, **kw), first))
    say.append(line("with oil and gas", *play(x), first))
    top = net.groupby(q.coin).sum().nlargest(2).index
    say += [line("without the two best contracts", q[~q.coin.isin(top)], sats, first), f"without the three best week-ends: {e.sort_values().iloc[:-3].mean():+.1f} bp a week-end; share of week-ends above zero {(e > 0).mean():.0%}, at zero {(e == 0).mean():.0%}"]
    say += [line(f"  {k}", q[q.coin.map(KIND) == k], sats, first) for k in ("index", "metal", "currency") if (q.coin.map(KIND) == k).any()]
    say.append("  by contract, fills and mean a fill: " + ", ".join(f"{c} {len(g)} {g.mean():+.0f}" for c, g in net.groupby(q.coin)))
    say.append("  by week-end: " + " ".join(f"{s:%m-%d} {v:+.0f}" for s, v in e.items()))
    return "\n".join(say)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "fetch":
        fetch(sys.argv[2])
    elif what == "count":
        x = load("winter")
        z = x[x.d.dt.dayofweek == 5]
        print(z.groupby("coin").d.agg(first=lambda s: s.min().date(), saturdays=lambda s: s.dt.date.nunique(), minutes="size").sort_values("first").to_string())
    elif what == "power":
        print(power())
    elif what in ("pilot", "read"):
        f = OUT / f"{what}.txt"
        assert what == "pilot" or not f.exists(), "read once already"
        f.parent.mkdir(parents=True, exist_ok=True)
        s = report("winter" if what == "read" else what)
        f.write_text(s + "\n")
        print(s)
