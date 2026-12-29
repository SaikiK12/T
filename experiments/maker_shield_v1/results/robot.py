"""What a simple robot would have made on the pilot days. One order of 500 dollars each side, k bp away from the mark known L seconds before (0 = the mark of the very trade, which nobody can know),
served at its price when a trade prints strictly beyond it, then sold back at once into the real trades of the same side, 5 or 60 seconds after, three times its size, 15 minutes at most (then the worst of them), fees 2 + 5 bp.
Deepest 30 contracts, and the first wave after the switch. python experiments/maker_shield_v1/results/robot.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_maker_shield as m  # noqa: E402

LOT, KS, LS, WAIT = 500.0, (20, 40, 80, 120), (0, 1), (5, 60)


def one(job):
    c, day = job; d = pd.read_parquet(m.DATA / f"{c}_{day}.parquet").sort_values("t", kind="stable"); T, M, o = d.t.to_numpy(), d.mark.to_numpy(), []
    for side, s in (("Buy", 1.0), ("Sell", -1.0)):
        x = d[(d.side == side) & (d.usd > 0)]; t, p, u, mk = (x[k].to_numpy() for k in ("t", "price", "usd", "mark"))
        if len(t) < 5: continue
        cu, cp = np.r_[0, u.cumsum()], np.r_[0, (u * p).cumsum()]
        for lag in LS:
            j = np.searchsorted(T, t - lag * 1000, "right") - 1; ref = np.where(j >= 0, M[np.maximum(j, 0)], np.nan) if lag else mk
            for k in KS:
                q = ref * (1 - s * k / 1e4); free = -1
                for i in np.where(s * (q - p) > 0)[0]:
                    if t[i] <= free: continue
                    same = np.arange(i, np.searchsorted(t, t[i] + 1000, "right")); size = min(LOT, u[same[s * (q[i] - p[same]) > 0]].sum()); r = []
                    for w in WAIT:
                        a0, hi = np.searchsorted(t, t[i] + w * 1000), np.searchsorted(t, t[i] + 900_000); e = np.searchsorted(cu, cu[a0] + 3 * size - 1e-9); end = t[i] + 900_000
                        if a0 < e <= hi: px = (cp[e] - cp[a0]) / (cu[e] - cu[a0]); end = t[e - 1]
                        elif hi > a0: px = p[a0:hi].min() if s > 0 else p[a0:hi].max()
                        else: px = q[i] * (1 - s * .05)
                        r.append(1e4 * s * (px / q[i] - 1) - 7)
                        if w == WAIT[0]: free = end
                    o.append((c, day, lag, k, size, *r))
    return o


def show(name, coins, days):
    with ProcessPoolExecutor(3) as p: o = [y for z in p.map(one, [(c, d) for c in coins for d in days], chunksize=6) for y in z]
    q = pd.DataFrame(o, columns=["coin", "day", "lag", "k", "size", "net5", "net60"]); print(f"{name}: {len(coins)} contracts, {len(days)} days"); g = q.groupby(["lag", "k"]); t = pd.DataFrame({"served a day": g.size() / len(days)})
    for w in ("net5", "net60"):
        v = q["size"] * q[w] / 1e4; t[f"{w} bp"] = v.groupby([q.lag, q.k]).sum() / g["size"].sum() * 1e4; t[f"{w} $ a day"] = v.groupby([q.lag, q.k]).sum() / len(days)
        y = v.groupby([q.lag, q.k, q.day]).sum().unstack(fill_value=0); t[f"{w} t"] = y.mean(axis=1) / y.std(axis=1) * len(days) ** .5
    print(t.round(1).to_string(), flush=True)


if __name__ == "__main__":
    w = m.waves(); d = m.load(m.PILOT[:3], list(w.coin)); deep = list(d.groupby("coin").usd.sum().sort_values(ascending=False).index[:30])
    show("the 30 deepest, before the switch", deep, [x for x in m.PILOT if x < "2026-09-24"]); show("the first wave after its switch", list(w.coin[w["from"] == "2026-09-24"]), [x for x in m.PILOT if x > "2026-09-24"])
