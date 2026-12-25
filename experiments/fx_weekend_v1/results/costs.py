"""Cost of a buy or a sale of the currency contracts around Sunday's reopening (half the round trip's book cost, bp, fee not included), from the recorded books, columns of cost only.
usage: python experiments/fx_weekend_v1/results/costs.py (needs the branch claude/xyz-books-data)"""
import io
import subprocess

import pandas as pd

KEEP = {"xyz": ("books/", ["coin", "ts", "buy_5000_bp", "sell_5000_bp"], ("EUR", "JPY")), "lighter": ("lighter/books/", ["symbol", "ts", "buy_1k_bp", "sell_1k_bp"], ("EURUSD", "USDJPY"))}
rows = []
for day in pd.date_range("2026-11-15", "2026-12-20", freq="W-SUN"):
    for venue, (folder, cols, names) in KEEP.items():
        for d in (day, day + pd.Timedelta(days=1)):
            r = subprocess.run(["git", "show", f"origin/claude/xyz-books-data:{folder}{d:%Y-%m-%d}.csv"], capture_output=True, text=True, check=True)
            t = pd.read_csv(io.StringIO(r.stdout), usecols=cols)[cols].set_axis(["name", "ts", "buy", "sell"], axis=1)
            t["name"] = t.name.str.split(":").str[-1]
            ny = pd.to_datetime(t.ts, unit="ms", utc=True).dt.tz_convert("America/New_York")
            t = t[t.name.isin(names) & (ny.dt.date == day.date()) & ny.dt.hour.isin([14, 15, 16, 18, 19, 20])]
            rows.append(pd.DataFrame({"venue": venue, "name": t.name, "hour_ny": ny[t.index].dt.hour, "bp": (t.buy + t.sell) / 2}))
print(pd.concat(rows).groupby(["venue", "name", "hour_ny"]).bp.agg(["median", "max", "count"]).round(2).to_string())
