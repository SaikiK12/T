"""R930 x_revtop_v1 post hoc label (after the read; not in the PREREG): the T3 MIRROR clone split by T2 type.

The frozen T3 runs MIRROR once over all top 100 traders. FINDINGS' catalog needs a copy-trading number per strategy
type, so this script reruns the same MIRROR legs (scripts/run_x_revtop.py functions, same costs, latency and window)
grouped by each trader's frozen formation type. Rows are bounded as in the read (ts < 1790812800, klines and funding
before 2026-10-01). Writes experiments/x_revtop_v1/results/posthoc_mirror_by_type.json.

    python scripts/x_revtop_posthoc.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_revtop as R  # noqa: E402
from lab import prereg  # noqa: E402


def main():
    prereg.verify(R.PREREG)
    assert R.MARK.exists(), "post hoc labels run after the read only"
    form = R.load_formation()
    top = form["top"]
    legs, _, _ = R.t2_markets(top, R.gmx_config())
    px = R.Prices(json.loads((R.PX / "symbol_map.json").read_text()))
    pos = pd.concat([R.positions(s, top) for s in ("pre", "formation", "evaluation")])
    pos["market"] = pos.market.str.lower()
    tr = pd.read_csv(R.RES / "t2_traders.csv")
    out = {"label": "post hoc (after the read): MIRROR by frozen T2 type, evaluation 2025-10-01..2026-09-30, "
                    "1 h latency, 4.5 bp/side x 1/2/3, Binance funding, equal capital per (trader, market) leg"}
    groups = {ty: list(g.account) for ty, g in tr.groupby("type")}
    groups["BETA (long + short)"] = list(tr.account[tr.type.isin(["BETA_LONG", "BETA_SHORT"])])
    groups["RULE (all rule types)"] = list(tr.account[tr.type.isin(set(R.rc.FAMILY.values()))])
    for ty, accs in sorted(groups.items()):
        L = []
        for a in accs:
            pa = pos[pos.account == a]
            for lg in legs[a]:
                bs = px.map.get(lg["symbol"]) if lg["symbol"] else None
                if bs and not pa.empty:
                    L.append((R.mirror_signal(pa, lg["market"], R.EVAL[0]), bs))
        if not L:
            out[ty] = {"traders": len(accs), "legs": 0}
            continue
        ev = R.family_run(L, px, R.EVAL[0], R.SCORED_WEEKS)
        ev.pop("weekly_1x")
        out[ty] = {"traders": len(accs)} | ev
        print(ty, len(accs), ev["legs"], round(ev["annual_1x"], 4), round(ev["annual_2x"], 4), round(ev["annual_3x"], 4),
              round(ev["nw_t_1x"], 2), flush=True)
    (R.RES / "posthoc_mirror_by_type.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
