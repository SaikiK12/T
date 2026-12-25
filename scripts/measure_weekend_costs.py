"""What the week-end book on American shares costs on trade.xyz and on Lighter: a 1,000-dollar order in at Sunday 18:00 and out at 22:00 New York,
from the hourly books of branch claude/xyz-books-data. Reads names, times and cost columns only: no price, no direction (R530 is sealed).

usage: python scripts/measure_weekend_costs.py [FIRST_SUNDAY LAST_SUNDAY]"""
import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BRANCH, FEE = "origin/claude/xyz-books-data", 1.8                               # xyz's fee in and out, bp (experiments/xyzbal_fwd/PREREG.md); Lighter takes none
NY = "America/New_York"


def books(folder, day, cols):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{BRANCH}:{folder}{day:%Y-%m-%d}.csv"], capture_output=True, text=True)
    return pd.read_csv(io.StringIO(r.stdout), usecols=cols) if r.returncode == 0 else None


def side(t, when):
    """The mean of a buy and a sell, by name, from the book nearest to `when`, three quarters of an hour away at most."""
    t = t.assign(far=(pd.to_datetime(t.ts, unit="ms", utc=True) - when).abs())
    t = t[t.far <= pd.Timedelta(minutes=45)].sort_values("far").drop_duplicates("name")
    return t.set_index("name")[["buy", "sell"]].mean(axis=1, skipna=False)


def main():
    a, b = sys.argv[1:3] or ("2026-11-15", "2026-12-20")
    names, out = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin), []
    for d in pd.date_range(a, b, freq="W-SUN"):
        when = [pd.Timestamp(f"{d:%Y-%m-%d} {h}:00", tz=NY).tz_convert("UTC") for h in (18, 22)]
        for venue, folder, cols in (("xyz", "books/", ["coin", "ts", "buy_1000_bp", "sell_1000_bp"]), ("lighter", "lighter/books/", ["symbol", "ts", "buy_1k_bp", "sell_1k_bp"])):
            t = pd.concat([x for x in (books(folder, d, cols), books(folder, d + pd.Timedelta(days=1), cols)) if x is not None])[cols]
            t.columns = ["name", "ts", "buy", "sell"]
            t["name"] = t.name.str.split(":").str[-1]
            c = side(t[t.name.isin(names)], when[0]) + side(t[t.name.isin(names)], when[1]) + (FEE if venue == "xyz" else 0)
            out.append(c.dropna().rename("bp").reset_index().assign(venue=venue, sunday=d))
    t = pd.concat(out).pivot(index=["sunday", "name"], columns="venue", values="bp")
    both = t.dropna()
    line = lambda s: f"{len(s)} round trips, median {s.median():.1f}, mean {s.mean():.1f}, one in four over {s.quantile(.75):.1f}, one in ten over {s.quantile(.9):.1f}"
    print("bp of the amount, in and out, fee included\nxyz, all names:       ", line(t.xyz.dropna()))
    print("xyz, names on both:   ", line(both.xyz), "\nLighter, same names:  ", line(both.lighter), "\nthe cheaper, by name: ", line(t.min(axis=1)))
    print("by Sunday, median on the names both quote:", {f"{k:%m-%d}": (float(round(v.xyz, 1)), float(round(v.lighter, 1))) for k, v in both.groupby(level=0).median().iterrows()})
    m = both.groupby(level=1).median()
    print("cheaper on Lighter by a bp or more:", ", ".join(m.index[m.lighter <= m.xyz - 1]), "\ndearer on Lighter by 5 bp or more:", ", ".join(m.index[m.lighter >= m.xyz + 5]))


if __name__ == "__main__":
    main()
