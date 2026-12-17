"""R563 power and false alarm, on synthetic paths, through the engine's own sim_trade, flip_p, week_t and decide.

81 steps in 12 weeks; 6 cards a step, each an hourly random walk (daily vol 3, 4.5 or 6%) with its own drift
+-m a day; the trader calls each card's drift sign right with probability q, takes the first 2 or 3 cards (2.5 on
average) with the fixed order (market entry, stop 2 ATR, trail 3 ATR, 120 h), pays fees and 3 bp slippage a side,
no funding. Stress rows add a weekly market drift shared by every card (sd s_w a day) and a trader who leans one way
within each week with probability 0.8 whatever the market does (dependence one level above the week clustering).
usage: python power_sim.py [reps] > power_sim.txt
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402

H = R.H_MS
STEPS, WEEK = 81, 7
NOF = pd.DataFrame({"t": np.array([], np.int64), "rate": np.array([], float)})
ORDER = {"entry": {"type": "MKT"}, "stop_atr": 2.0, "target_atr": None, "trail_atr": 3.0, "max_h": 120}


def path(rng, D, sd, mu, n=150):
    h = sd / np.sqrt(24)
    r = rng.normal(mu / 24 - h * h / 2, h, n)
    c = 100 * np.exp(np.cumsum(r))
    o = np.r_[100.0, c[:-1]]
    w = np.abs(rng.normal(0, h * 0.6, (2, n)))
    hi = np.maximum(o, c) * np.exp(w[0])
    lo = np.minimum(o, c) * np.exp(-w[1])
    t = D + np.arange(n, dtype=np.int64) * H
    return (t, o, hi, lo, c)


def one(args):
    seed, q, m, s_w, tilt = args
    rng = np.random.default_rng(seed)
    T, C = [], []
    wk_mu = rng.normal(0, s_w, STEPS // WEEK + 1)
    wk_lean = rng.choice([-1, 1], STEPS // WEEK + 1)
    for j in range(STEPS):
        w = j // WEEK
        D = j * 24 * H
        n_take = 2 + (rng.random() < 0.5)
        for i in range(6):
            sd = rng.choice([0.03, 0.045, 0.06])
            sign = rng.choice([-1, 1])
            B = path(rng, D, sd, sign * m + wk_mu[w])
            if tilt:
                d = wk_lean[w] if rng.random() < 0.8 else -wk_lean[w]
            else:
                d = sign if rng.random() < q else -sign
            sp = {"dir": int(d), "D": D, "ref": 100.0, "a": 1.2 * sd, "slip": 0.0003} | ORDER
            mir = dict(sp, dir=-sp["dir"])
            g = R.sim_trade(sp, "S", [], D + 149 * H, gross=True, B=B, F=NOF)["pnl"] / R.risk_frac(sp)
            gm = R.sim_trade(mir, "S", [], D + 149 * H, gross=True, B=B, F=NOF)["pnl"] / R.risk_frac(mir)
            C.append((w, (g - gm) / 2))
            if i < n_take:
                n1 = R.sim_trade(sp, "S", [], D + 149 * H, B=B, F=NOF)
                n2 = R.sim_trade(sp, "S", [], D + 149 * H, k=2.0, B=B, F=NOF)
                T.append({"week": w, "net1": n1["pnl"] / R.risk_frac(sp), "cap2": R.nf_of(sp) * n2["pnl"],
                          "X": (g - gm) / 2})
    T = pd.DataFrame(T)
    C = pd.DataFrame(C, columns=["week", "X"])
    m1, _, _, p1 = R.week_t(T.net1, T.week)
    p2, p2_low = R.flip_p(T.X, T.week)
    p3, p3_low = R.flip_p(C.X, C.week)
    wk = T.groupby("week").X.sum()
    wins = T.net1[T.net1 > 0]
    h = {"p1": p1, "p2": p2, "p3": p3, "p2_low": p2_low, "mean_net": m1, "mean_x": T.X.mean(),
         "net_day_2x": T.cap2.sum(), "x_wo_best_week": T[T.week != wk.idxmax()].X.mean(),
         "best_share": wins.max() / wins.sum() if len(wins) else 1.0}
    cv = R.calls_verdict(R.holm([p1, p2, p3])[2], p3_low)
    return R.decide(h), cv, T.X.mean(), m1


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    rows = [("null", 0.5, 0.01, 0.0, False), ("null + weekly shock 1.5%/day + lean 0.8", 0.5, 0.01, 0.015, True),
            ("q 0.55", 0.55, 0.01, 0.0, False), ("q 0.60", 0.60, 0.01, 0.0, False),
            ("q 0.65", 0.65, 0.01, 0.0, False), ("q 0.70", 0.70, 0.01, 0.0, False)]
    print(f"R563 power, {reps} draws a row; 81 steps, 12 weeks, about 200 trades and 486 calls a draw")
    print("| scenario | mean X (R) | mean net 1x (R) | P(PASS) | P(LEAN or better) | P(HARM) | P(PREDICTS) | P(ANTI) |")
    print("|---|---|---|---|---|---|---|---|")
    with Pool(4) as pool:
        for name, q, m, s_w, tilt in rows:
            out = pool.map(one, [(1000 * k + int(q * 100) + (7 if tilt else 0), q, m, s_w, tilt)
                                 for k in range(reps)])
            v = pd.Series([o[0] for o in out])
            print(f"| {name} | {np.mean([o[2] for o in out]):+.3f} | {np.mean([o[3] for o in out]):+.3f} | "
                  f"{(v == 'PASS').mean():.3f} | {v.isin(['PASS', 'LEAN']).mean():.3f} | {(v == 'HARM').mean():.3f} | "
                  f"{np.mean([o[1] == 'PREDICTS' for o in out]):.3f} | {np.mean([o[1] == 'ANTI' for o in out]):.3f} |",
                  flush=True)


if __name__ == "__main__":
    main()
