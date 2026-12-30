"""How many of the week-end orders that trade.xyz's bars would have filled find enough dollars on OKX Europe in the same four hours? OKX's candles are asked for their dollars alone: prices are dropped as they arrive and never kept or printed (R1429's seal). Prices and gains are trade.xyz's, already read. 19 closures, 3 July to 6 November 2026.
usage: python experiments/resting_okx_fwd/results/quiet.py fetch CACHE.csv | python ... read CACHE.csv"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_okx as K  # noqa: E402

END = K.ms("2026-11-09 08:00")


def fetch(cache):
    rows = []
    for r in K.universe().itertuples():
        for x in K.okx.bars(r.instId, K.ms(r.first)) or []:
            if int(x[1]) < END: rows.append((r.coin, int(x[1]), float(x[-1])))
    pd.DataFrame(rows, columns=["coin", "t", "dollars"]).drop_duplicates().to_csv(cache, index=False); print(len(rows), "bars, dollars only")


def read(cache):
    o = pd.read_csv(cache).pivot_table(index="coin", columns="t", values="dollars", aggfunc="sum"); u = K.universe(); first = {r.coin: K.ms(r.first) for r in u.itertuples()}
    got = pd.concat([K.busy.panel(x)[0] for x in ("learn", "ask")]).drop_duplicates(["coin", "t"]); p = got[[t >= first.get(c, np.inf) for c, t in zip(got.coin, got.t)]]
    days, cost = K.fwd.closures(K.FIRST, "2026-11-06"), K.costs(u); own = K.fwd.dollars; ask = lambda p, start, names, end: o.reindex(index=names, columns=[K.ms(start) + (k - 1) * K.rest.BAR for k in range(end + 1)]).fillna(0).to_numpy()  # noqa: E731
    week = [K.ms(s) + k * K.rest.BAR for s, b in days for k in range(b)]; w, x = o.reindex(columns=week), own(p, days[0][0], sorted(p.coin.unique()), 1) * 0
    print(f"OKX's bars inside the closures: {(w.fillna(0) >= 3000).to_numpy()[w.notna().to_numpy()].mean():.0%} have 3,000 dollars or more; middle bar {np.nanmedian(w.to_numpy()):,.0f} dollars")
    v = p[p.t.isin(week)]; print(f"trade.xyz's, same names: {(v.v * v.c >= 3000).mean():.0%}; middle bar {(v.v * v.c).median():,.0f} dollars")
    for name, f, small in (("filled where trade.xyz has 3,000 dollars in the bar", own, 3000.), ("filled where OKX has 3,000", ask, 3000.), ("filled where OKX has 1,000", ask, 1000.), ("filled where OKX has 300 (an order of 50 dollars)", ask, 300.)):
        K.fwd.dollars, K.fwd.SMALL = f, small; a, q = K.account(p, days, cost); n = q.groupby("friday").size().reindex(a.index, fill_value=0)
        print(f"{len(q):3d} fills, {(n == 0).sum()} closures of {len(a)} with none | " + K.rest.line(name, a)); print("     by month:", (a.groupby(a.index.month).sum()).round().astype(int).to_dict())


if __name__ == "__main__":
    {"fetch": fetch, "read": read}[sys.argv[1]](sys.argv[2])
