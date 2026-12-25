"""Cost of a buy or a sale around Sunday's reopening (half of the round trip's book cost, bp, fee not included), median of six Sundays, from the recorded books, columns of cost only.
usage: python experiments/twin_weekend_v1/results/costs.py (needs the branch claude/xyz-books-data)"""
import io
import subprocess

import pandas as pd

KEEP = {"trade.xyz, 5,000 dollars": ("books/", ["coin", "ts", "buy_5000_bp", "sell_5000_bp"], "SP500 XYZ100 CL BRENTOIL GOLD SILVER PLATINUM PALLADIUM EUR JPY"),
        "Lighter, 1,000 dollars": ("lighter/books/", ["symbol", "ts", "buy_1k_bp", "sell_1k_bp"], "XAU XAG WTI BRENTOIL XPT XPD"),
        "Lighter, 10,000 dollars": ("lighter/books/", ["symbol", "ts", "buy_10k_bp", "sell_10k_bp"], "XAU XAG WTI BRENTOIL XPT XPD")}
rows = []
for day in pd.date_range("2026-11-15", "2026-12-20", freq="W-SUN"):
    for venue, (folder, cols, names) in KEEP.items():
        for d in (day, day + pd.Timedelta(days=1)):
            r = subprocess.run(["git", "show", f"origin/claude/xyz-books-data:{folder}{d:%Y-%m-%d}.csv"], capture_output=True, text=True, check=True)
            t = pd.read_csv(io.StringIO(r.stdout), usecols=cols)[cols].set_axis(["name", "ts", "buy", "sell"], axis=1)
            t["name"] = t.name.str.split(":").str[-1]
            u = pd.to_datetime(t.ts, unit="ms")
            at = {day + pd.Timedelta(hours=20): "in, Sunday 20h UTC", day + pd.Timedelta(hours=24): "out, Monday 00h UTC"}
            t = t[t.name.isin(names.split()) & u.dt.floor("h").isin(list(at))]
            rows.append(pd.DataFrame({"venue": venue, "name": t.name, "when": u[t.index].dt.floor("h").map(at), "bp": (t.buy + t.sell) / 2}))
print(pd.concat(rows).groupby(["venue", "name", "when"]).bp.agg(["median", "max"]).unstack().round(2).to_string())
