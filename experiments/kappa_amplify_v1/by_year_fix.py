"""Post-run correction of a reporting bug in scripts/run_kappa_amplify.py (frozen): by_year() listed only the first
and last calendar years of the window (it took the years of each frame's first and last row), so 2025 was missing from
the by-year table. This script recomputes T1 for every calendar year of the validation window with the frozen
functions, unchanged, and also for the no-blocks variant. It decides nothing; the verdicts come from the frozen run."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import run_kappa_amplify as R  # noqa: E402

frames = {c: R.coin_frame(c, s) for c, s in R.COINS.items()}
rows = []
for yr in (2024, 2025, 2026):
    w = R.window(frames, f"{yr}-01-01", f"{yr + 1}-01-01" if yr < 2026 else R.VALID[1])
    for gcol in ("g", "g_ex"):
        r = R.fit(w, "T1", gcol)
        rows.append({"year": yr, "G": "all" if gcol == "g" else "no_blocks", "coef": round(r["coef"], 1),
                     "t": round(r["t"], 2), "BTC": round(r["BTC"][0], 1), "BTC_t": round(r["BTC"][1], 2),
                     "ETH": round(r["ETH"][0], 1), "ETH_t": round(r["ETH"][1], 2), "n": r["n"]})
t = pd.DataFrame(rows)
print(t.to_string(index=False))
t.to_csv(Path(__file__).parent / "results" / "by_year_T1.csv", index=False)
