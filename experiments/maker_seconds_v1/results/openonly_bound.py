"""Post-run bound (not frozen): R513 fills whose only through evidence is the first non-empty candle's open,
which on Kraken is the previous non-empty candle's close (a trade before the order). k 1, H 1 and 6 h, lat 0 and 5 min."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/T")
from scripts import run_passive_kraken as R513
coins = R513.coin_table(); coins = coins[coins.thin]
days = list(range(R513.ms(R513.START), R513.ms(R513.END) + R513.DAY, R513.DAY))
out = []
for _, r in coins.iterrows():
    tr = pd.read_parquet(R513.DATA / "trade5m" / f"{r.kraken}.parquet").sort_values("t")
    mk = pd.read_parquet(R513.DATA / "mark1h" / f"{r.kraken}.parquet")
    m = dict(zip(mk.t, mk.open))
    nz = tr[tr.volume > 0]
    tt, lo, hi, op, cl = (nz[c].to_numpy() for c in ("t", "low", "high", "open", "close"))
    taker = r.cost_1000_bp + R513.TAKER_BP
    for t0 in days:
        mid = m.get(t0)
        if mid is None or not mid > 0:
            continue
        for side, sgn in (("buy", 1), ("sell", -1)):
            limit = mid * (1 - sgn * r.hs_bp / 1e4)
            thr = (lo < limit) if sgn == 1 else (hi > limit)
            ext_open = np.isclose(lo if sgn == 1 else hi, op, rtol=1e-12)
            cl_thr = (cl < limit) if sgn == 1 else (cl > limit)
            for h in (1, 6):
                end = t0 + h * R513.H_MS
                mid_h = m.get(end)
                if mid_h is None or not mid_h > 0:
                    continue
                miss = sgn * (mid_h / mid - 1) * 1e4 + taker
                fillv = -r.hs_bp + R513.MAKER_BP
                for lat in (0, 5):
                    sel = np.where((tt + R513.M5_MS <= end) & (tt >= t0 + lat * 60000))[0]
                    th = sel[thr[sel]]
                    filled = len(th) > 0
                    open_only = filled and len(th) == 1 and th[0] == sel[0] and ext_open[th[0]] and not cl_thr[th[0]]
                    out.append((r.key, t0, side, h, lat, filled, open_only, taker - fillv, taker - miss))
d = pd.DataFrame(out, columns=["key", "t", "side", "h", "lat", "filled", "open_only", "sav_fill", "sav_miss"])
for (h, lat), g in d.groupby(["h", "lat"]):
    lvl = np.where(g.filled, g.sav_fill, g.sav_miss).mean()
    corr = np.where(g.filled & ~g.open_only, g.sav_fill, g.sav_miss).mean()
    print(f"H{h} lat{lat}: orders {len(g)}, fill {g.filled.mean():.3f}, open-only fills {int(g.open_only.sum())} "
          f"({g.open_only.mean():.3%}); level {lvl:+.2f} bp; open-only fills as misses {corr:+.2f} bp; "
          f"difference {lvl - corr:.2f}")
d.to_parquet(sys.argv[1]) if len(sys.argv) > 1 else None
