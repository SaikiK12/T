"""False alarms and power of R565's frozen decision, on simulated paired differences run through decide().
usage: python experiments/carry_band_v1/power_sim.py RUNS SHARE   (SHARE: part of the daily variance common to a month,
the same part again common to a quarter). T1: 20 bp a day, 5 months; T2: 5 bp a day, 51 months; t(5) daily noise.
One series stands for the equal-weight mean of each set of pairs, so its noise is that of the mean, not of one pair."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import run_carry_band as r  # noqa: E402

N, SHARE = int(sys.argv[1]), float(sys.argv[2])
SETS = [("+".join(r.KRAKEN[0]), pd.date_range("2026-05-01", "2026-09-30"), 20.0),
        ("+".join(r.GENERAL[0]), pd.date_range("2022-07-01", "2026-09-30"), 5.0)]
rng = np.random.default_rng(int(1000 * SHARE) + 565)


def common(key):
    u, i = np.unique(key, return_inverse=True)
    return rng.normal(0, 1, len(u))[i]


def sim(effects):
    out = {}
    for (name, d, sd), e in zip(SETS, effects):
        mon = (d.year * 12 + d.month - 1).to_numpy()
        z = (np.sqrt(SHARE) * (common(mon) + common(mon // 3))
             + np.sqrt(1 - 2 * SHARE) * rng.standard_t(5, len(d)) / np.sqrt(5 / 3))
        out[name] = pd.DataFrame({"date": d, "fixed_net_2x": 0.0, "band_net_2x": (e + sd * z) / 1e4})
    return r.decide(out)


print(f"share {SHARE}, {N} runs a case")
for e in ((0, 0), (0, 0.5), (1.6, 0.25), (1.6, 0.5), (3.2, 0.5), (3.2, 1.0), (3.2, 0)):
    v = [sim(e) for _ in range(N)]
    w = [x["verdict"] for x in v]
    print(f"T1 {e[0]} T2 {e[1]}: PASS {w.count('PASS') / N:.3f} HARM {w.count('HARM') / N:.3f} | T1 mean > 0 "
          f"{np.mean([x['T1_kraken']['bp_day'] > 0 for x in v]):.2f}", flush=True)
