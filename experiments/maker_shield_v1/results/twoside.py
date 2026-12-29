"""A two-sided robot on Kraken's contracts, all cash counted. It quotes a buy and a sale k bp away from the last mark it knew one second before (the mark of the last print, or the minute's open, whichever is newer), holds HELD dollars at most on
either side, is served at its own price for what prints strictly beyond it, pays 2 bp; what it still holds at midnight is closed at the last mark, 5 bp of fee and half the contract's median distance worse. The distance is chosen for each contract on the
seven days before (the best past gain, nothing if none is above zero). python experiments/maker_shield_v1/results/twoside.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_maker_shield as m  # noqa: E402

KS, HELD, BACK = (5, 10, 15, 20, 30, 40, 60, 80, 120), 500.0, 7


def one(c):
    mk = pd.read_parquet(R / f"data/kraken_makers_marks/{c}.parquet"); mt, mv = mk.minute.to_numpy() * 60000, mk.mark.to_numpy(); o = []
    for day in m.PILOT:
        d = pd.read_parquet(m.DATA / f"{c}_{day}.parquet").sort_values("t", kind="stable"); d = d[d.usd > 0]
        if len(d) < 5: continue
        t, p, M, u = (d[k].to_numpy() for k in ("t", "price", "mark", "usd")); s = np.where(d.side == "Buy", 1.0, -1.0); a = np.searchsorted(t, t - 1000, "right") - 1; b = np.searchsorted(mt, t - 1000, "right") - 1
        ta, tb = np.where(a >= 0, t[np.maximum(a, 0)], -1), np.where(b >= 0, mt[np.maximum(b, 0)], -1); ref = np.where(ta >= tb, M[np.maximum(a, 0)], mv[np.maximum(b, 0)]); half = max(np.median(d.half), 1.0)
        for k in KS:
            q = ref * (1 - s * k / 1e4); pos = cash = turn = 0.0; n = 0
            for i in np.where(s * (q - p) > 0)[0]:
                room = HELD - s[i] * pos * M[i]; x = min(room, u[i])
                if x <= 1: continue
                pos += s[i] * x / q[i]; cash -= s[i] * x + x * 2e-4; turn += x; n += 1
            end = pos * M[-1]; o.append((c, day, k, cash + end - abs(end) * (5 + half) / 1e4, turn, n, abs(end)))
    return o


if __name__ == "__main__":
    coins = list(m.waves().coin)
    with ProcessPoolExecutor(3) as p: q = pd.DataFrame([y for z in p.map(one, coins, chunksize=2) for y in z], columns=["coin", "day", "k", "gain", "turn", "n", "end"])
    q.to_parquet(R / "data/kraken_makers_marks/_twoside.parquet"); g = q.groupby("k"); print("every contract, every day, by distance"); print(pd.DataFrame({"$ a day": g.gain.sum() / len(m.PILOT), "bp a dollar": g.gain.sum() / g.turn.sum() * 1e4, "k$ a day": g.turn.sum() / 1e3 / len(m.PILOT), "contracts above 0": q.groupby(["k", "coin"]).gain.sum().gt(0).groupby("k").sum()}).round(1).to_string())
    G = q.pivot_table(index="day", columns=["coin", "k"], values="gain", fill_value=0.0).reindex(m.PILOT, fill_value=0.0); T = q.pivot_table(index="day", columns=["coin", "k"], values="turn", fill_value=0.0).reindex(m.PILOT, fill_value=0.0); o = []
    for i in range(BACK, len(m.PILOT)):
        past = G.iloc[i - BACK:i].sum(); best = past.groupby(level=0).idxmax(); best = [b for b in best if past[b] > 0]; x = G.iloc[i][best]; o.append((m.PILOT[i], len(best), x.sum(), T.iloc[i][best].sum(), x.max(), x.min()))
    z = pd.DataFrame(o, columns=["day", "contracts", "gain", "turn", "best contract", "worst contract"]); print("distance chosen on the seven days before"); print(z.round(1).to_string(index=False)); v = z.gain
    print(f"{v.mean():+.2f} $ a day, t {v.mean() / v.std() * len(v) ** .5:+.2f}, {v.sum() / z.turn.sum() * 1e4:+.1f} bp a dollar, worst day {v.min():+.0f}")
