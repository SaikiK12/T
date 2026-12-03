"""Post-hoc diagnostic for R545 critic row 1: was a false open-only fill's order marketable at arrival?
A trade at price p after arrival with p strictly on the far side of the limit (buy: p > limit) means the best ask
was above the limit at that instant (a seller hit a bid above it, or a buyer lifted an ask above it)."""
import json, sys
import numpy as np, pandas as pd
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))
from scripts import run_maker_exec as X
from scripts import run_maker_seconds as R544
d = X.all_orders()
o = pd.read_parquet(str(X.LANE / "results" / "orders.parquet"))
assert len(d) == len(o)
for c in ("key", "t", "side", "h", "lat", "filled", "open_only"):
    assert (d[c].to_numpy() == o[c].to_numpy()).all(), c
d["confirmed"] = o["confirmed"].to_numpy()
d["saving_x"] = o["saving_x"].to_numpy()
rows = []
for (h, lat), g in d.groupby(["h", "lat"]):
    f = g[g.open_only & (g.confirmed == False)]  # noqa: E712
    for i, r in f.iterrows():
        w = json.loads((X.DATA / f"{r.kraken}_{int(r.first_tt)}.json").read_text())
        px = sorted(R544.prints(w["elements"]))
        lo_t = max(int(r.first_tt), int(r.arrive))
        after = [(ts, p) for ts, p, _ in px if ts >= lo_t]
        if not after:
            rows.append({"h": h, "lat": lat, "dt_s": np.nan, "far": None}); continue
        ts, p = after[0]
        far = (p > r.limit) if r.side == "buy" else (p < r.limit)
        rows.append({"h": h, "lat": lat, "dt_s": (ts - r.arrive) / 1000, "far": bool(far),
                     "at": bool(np.isclose(p, r.limit, rtol=1e-12))})
x = pd.DataFrame(rows)
for (h, lat), g in x.groupby(["h", "lat"]):
    n = len(g)
    print(f"H{h} lat{lat}: false flags {n}; first execution after arrival within 60 s: {(g.dt_s <= 60).sum()}, "
          f"of them beyond the limit (not marketable then) {((g.dt_s <= 60) & (g.far == True)).sum()}; "
          f"within 300 s: {(g.dt_s <= 300).sum()} (beyond {((g.dt_s <= 300) & (g.far == True)).sum()}); "
          f"at the limit exactly {int(g['at'].fillna(False).sum())}; "
          f"median dt {g.dt_s.median():.0f} s; p90 {g.dt_s.quantile(.9):.0f} s; no execution {g.dt_s.isna().sum()}")
# bounds for the decided cell: false flags read as taker (0) when not shown non-marketable within 60 s
dd = d[(d.h == 6) & (d.lat == 0)].copy()
ff = dd.open_only & (dd.confirmed == False)  # noqa: E712
xx = x[(x.h == 6) & (x.lat == 0)].reset_index(drop=True)
idx = dd.index[ff]
shown = pd.Series((xx.dt_s <= 60).to_numpy() & (xx.far == True).to_numpy(), index=idx)  # noqa: E712
from scripts import run_passive_kraken as R513
for name, col in (("all false as miss (frozen)", dd.saving_x),
                  ("all false as taker (critic bound)", dd.saving_x.where(~ff, 0.0)),
                  ("taker unless shown non-marketable within 60 s", dd.saving_x.where(~(ff & ~shown.reindex(dd.index, fill_value=False)), 0.0))):
    t = R513.daily_test(dd.assign(s=col), "s")
    print(f"decided cell, {name}: mean {t['mean_bp']:+.2f} bp, NW t {t['nw_t']:.2f}, days {t['days']}")
for (h, lat) in ((1, 0), (1, 5), (6, 5)):
    dd = d[(d.h == h) & (d.lat == lat)]
    ff = dd.open_only & (dd.confirmed == False)  # noqa: E712
    for name, col in (("miss", dd.saving_x), ("taker", dd.saving_x.where(~ff, 0.0))):
        t = R513.daily_test(dd.assign(s=col), "s")
        print(f"H{h} lat{lat} false as {name}: {t['mean_bp']:+.2f} (t {t['nw_t']:.2f})")
# true fills vs misses, decided cell
dd = d[(d.h == 6) & (d.lat == 0)]
fx = o.loc[dd.index, "fill_x"]
print("decided: fills", int(fx.sum()), "mean", round(dd.saving_x[fx].mean(), 2), "| misses", int((~fx).sum()), "mean", round(dd.saving_x[~fx].mean(), 2))
