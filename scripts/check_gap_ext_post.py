"""R535 post-run checks written before the run (experiments/gap_breadth_ext_v1/DEVIATIONS.md, items 2 and 3).

1. Stricter reproduction: for each of R525's twelve pairs, the run's daily 1x series up to 2026-09-29 must hold the
   same set of days and the same NaN count as R525's saved series.
2. The ten-pair portfolio: the decided statistic without the two seen pairs (kraken+hyperliquid,
   deribit+hyperliquid), same window and statistics as `scripts/run_gap_breadth_ext.py`.

Reads only the two saved CSVs. Run after `scripts/run_gap_breadth_ext.py run`.

usage: python scripts/check_gap_ext_post.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_gap_breadth_ext as r  # noqa: E402

SEEN = ("kraken+hyperliquid", "deribit+hyperliquid")


def day_set_gaps(run, ref, last=r.REPRO_LAST):
    """Per pair: days only in one series, and NaN counts on R525's days, up to `last`."""
    out = {}
    for name in ref.columns:
        a = ref[name][:last].dropna()
        b = run[name][:last] if name in run.columns else pd.Series(dtype=float)
        out[name] = {"only_r525": int(len(a.index.difference(b.dropna().index))),
                     "only_run": int(len(b.dropna().index.difference(a.index))),
                     "nan_on_r525_days": int(b.reindex(a.index).isna().sum())}
    return out


def ten_pair(run, lo=r.OOS[0], hi=r.OOS[1]):
    keep = [c for c in run.columns if c not in SEEN]
    s = r.window_stats(r.portfolio(run[keep])[lo:hi])
    return {**s, "verdict_if_decided": r.verdict(s), "pairs": keep}


def main():
    run = pd.read_csv(r.LANE / "results" / "pair_daily_net_1x.csv", index_col=0, parse_dates=True)
    ref = pd.read_csv(r.R525_DAILY, index_col=0, parse_dates=True)
    gaps = day_set_gaps(run, ref)
    ok = all(v["only_r525"] == 0 and v["only_run"] == 0 and v["nan_on_r525_days"] == 0 for v in gaps.values())
    rep = {"day_sets_match": ok, "day_set_gaps": gaps, "ten_pair_portfolio": ten_pair(run)}
    out = r.LANE / "results" / "post_checks.json"
    out.write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({"day_sets_match": ok, "ten_pair": {k: v for k, v in rep["ten_pair_portfolio"].items()
                                                          if k != "pairs"}}, indent=1, default=str))


if __name__ == "__main__":
    main()
