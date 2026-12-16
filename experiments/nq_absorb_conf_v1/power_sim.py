"""R559 gate (day t, day flip, week flip) and validation through the wrapper's own code, with a weekly shock.
net = mu + week shock (omega) + day shock (tau) + trade noise (sigma); 9 weeks x 5 days, 4 validation weeks."""
import importlib.util, sys
import numpy as np, pandas as pd
from pathlib import Path
spec = importlib.util.spec_from_file_location("rnw", Path(__file__).resolve().parents[2] / "scripts" / "run_nq_absorb_weeks.py")
rnw = importlib.util.module_from_spec(spec); spec.loader.exec_module(rnw)
rnw.rna.signflip_p = lambda x, **k: np.nan
sims, per_day, tau, sigma = int(sys.argv[1]), float(sys.argv[2]), 4.0, 14.2
rng = np.random.default_rng(int(sys.argv[3]))
fee = rnw.rna.FEE_PTS["MNQ"]

def sim(mu, omega, weeks):
    nd = weeks * 5
    k = rng.poisson(per_day, nd); day = np.repeat(np.arange(nd), k); week = day // 5
    net = mu + rng.normal(0, omega, weeks)[week] + rng.normal(0, tau, nd)[day] + rng.normal(0, sigma, len(day))
    return pd.DataFrame({"dirn": 1, "ok_15": True, "mid_in": 1e4, "gross_15": net + fee + 0.27, "touch_15": net + fee,
                         "entry_ns": day * 86400 * 10**9, "week": week})

print(f"sims {sims}, {per_day}/day, tau {tau}, sigma {sigma}; cells: P(old gate) / P(new gate) / P(validates, 4 weeks)")
print("| net effect (bp) | weekly shock 0 | weekly shock 2 | weekly shock 4 |")
print("|---|---|---|---|")
for mu in (0.0, 0.9, 1.85, 3.7):
    cells = []
    for omega in (0.0, 2.0, 4.0):
        old = new = val = 0
        for _ in range(sims):
            c = rnw.measure(sim(mu, omega, 9), 15)
            g4 = c["n"] >= 20 and c["net_bp"] >= 0.5 and c["net_t_day"] >= 2.24 and c["day_flip_p"] <= 0.0125
            old += g4
            new += rnw.decide((c["n"], c["net_bp"], c["net_t_day"], c["day_flip_p"], c["week_flip_p"]), 5) in ("PROMISING", "FRAGILE")
            val += rnw.validates(rnw.measure(sim(mu, omega, 4), 15))
        cells.append(f"{old/sims:.3f} / {new/sims:.3f} / {val/sims:.3f}")
    print(f"| {mu} | " + " | ".join(cells) + " |", flush=True)
