"""x_sizing_v2 (R928) post hoc labels, run after `scripts/run_x_sizing_v2.py run` (not in the frozen PREREG):

1. Why the price-part data check is low: R871's check (pair price part rebuilt from hourly closes against R508's
   committed daily price part) with R871's trade-candle accounts on their 122 priced days, against this lane's
   mark-based accounts on the same days.
2. Hyperliquid's 1,000-token contracts (kBONK, kFLOKI, kNEIRO): the anchor basis net of the factor 1,000.

    .venv/bin/python scripts/x_sizing_v2_posthoc.py     # -> experiments/x_sizing_v2/results/posthoc.json
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_sizing_v2"
V1 = ROOT / "experiments" / "x_sizing_v1" / "results" / "accounts_daily.csv"
CUT = "2026-10-01"


def stream(path, cols):
    out = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["date"] >= CUT:
                break
            out[r["date"]] = [float(r[c]) for c in cols]
    return out


def main():
    prereg.verify(LANE / "PREREG.md")
    v1 = stream(V1, ("R_kraken", "R_hl"))
    v2 = stream(LANE / "results" / "accounts_daily.csv", ("R_kraken", "R_hl"))
    xf = stream(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv", ("gross", "funding"))
    days = [d for d in v2 if d >= "2026-06-01"]
    pp = np.array([(xf[d][0] - xf[d][1]) / 20 for d in days])
    a1 = np.array([sum(v1[d]) for d in days])
    a2 = np.array([sum(v2[d]) for d in days])
    out = {"window": [days[0], days[-1]], "days": len(days),
           "price_part_corr_r871_trade_closes": float(np.corrcoef(a1, pp)[0, 1]),
           "price_part_corr_v2_mark_closes": float(np.corrcoef(a2, pp)[0, 1]),
           "corr_R_kraken_v1_v2": float(np.corrcoef([v1[d][0] for d in days], [v2[d][0] for d in days])[0, 1]),
           "corr_R_hl_v1_v2": float(np.corrcoef([v1[d][1] for d in days], [v2[d][1] for d in days])[0, 1])}
    s = json.loads((LANE / "results" / "summary.json").read_text())
    k = 1e4 * math.log(1000.0)
    out["hl_1000_token_basis_bp"] = {c: m - k for c, m, _ in s["data_check_hl4h_vs_kraken_mark_bp"]["worst"] if m > 1000}
    (LANE / "results" / "posthoc.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
