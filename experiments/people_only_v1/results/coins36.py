"""Paradex, 1 to 30 September 2026: what is kept by a resting order that only people can take (trade type RPI) and by an ordinary one (FILL)? kept n = s x (mark n + 1 minute opens later / price - 1), bp before the fee of 0 to 0.5; weights min(dollars, 500).
Shares and metals left out. python experiments/people_only_v1/results/coins36.py"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[3] / "data/paradex_sept"; OUT = {"EWY", "INTC", "MRVL", "MU", "SNDK", "XAG", "PAXG"}; o = []
for f in sorted(D.glob("*.trades.parquet")):
    c = f.name.split("-")[0]
    if c in OUT: continue
    d = pd.read_parquet(f); m = pd.read_parquet(D / f.name.replace("trades", "marks")).set_index("minute").mark; d = d.assign(coin=c, t=d.created_at.astype("int64"), p=d.price.astype(float), q=d["size"].astype(float)); s = np.where(d.side == "SELL", 1.0, -1.0); k = d.t // 60000   # side is the taker's
    d["usd"] = d.p * d.q; d["half"] = 1e4 * s * (k.map(m) / d.p - 1)
    for n in (1, 5, 30): d[f"kept{n}"] = 1e4 * s * ((k + n + 1).map(m) / d.p - 1)
    o.append(d[["coin", "t", "trade_type", "usd", "half", "kept1", "kept5", "kept30"]])
d = pd.concat(o, ignore_index=True).dropna(); d["w"] = d.usd.clip(upper=500); d["day"] = d.t // 86400000; days = d.day.nunique(); d["group"] = np.where(d.coin.isin(["BTC", "ETH"]), d.coin, np.where(d.coin.isin(["SOL", "HYPE", "BNB", "ZEC", "DOGE"]), "SOL HYPE BNB ZEC DOGE", "the 29 others"))
K = ["half", "kept1", "kept5", "kept30"]


def table(d, by):
    g = d.groupby(by); t = pd.DataFrame({k: (d[k] * d.w).groupby([d[b] for b in by]).sum() / g.w.sum() for k in K}); t["$ a day"] = g.usd.sum() / days; t["capped $ a day"] = g.w.sum() / days; t["trades a day"] = g.size() / days
    x = d.assign(v=d.kept5 * d.w).groupby(by + ["day"])[["v", "w"]].sum(); r = x.v / x.w; t["kept5 error by day"] = r.groupby(by).std() / r.groupby(by).size() ** .5; t["5% x (kept5 - 0.5), $ a day"] = .05 * t["capped $ a day"] * (t.kept5 - .5) / 1e4
    return t.round(2)


print(f"{len(d):,} trades, {d.coin.nunique()} coins, {days} days"); print(table(d, ["trade_type"]).to_string()); print(table(d[d.trade_type.isin(["RPI", "FILL"])], ["trade_type", "group"]).to_string())
