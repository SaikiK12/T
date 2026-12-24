"""R932 x_revclimb_v1, POST HOC (REV3-FIX, 2026-12-24; review finding 2): concentration of the formation pre-jump
numerator. Labelled post hoc, not pre-registered; counted as 1 trial in the R932 row (the "pre-jump concentration
check" FINDINGS already quoted, whose code was not committed).

It recomputes, per formation climb event, the T3 pre-jump numerator (sum over the event's BTC/ETH increase fills
opened 1-6 h before an unscheduled 4-sigma jump of d x size x r_J) with the frozen runner's own loaders and
lab.revclimb_labels.prejump, exactly as scripts/run_x_revclimb.py prejump_study does, and divides it by the event's
13-week climb mtm pnl. No shuffle is drawn and no p-value is computed.

Bounds (read time): fills ts < 2025-10-01 (every formation climb window ends at or before 2025-10-01T00:00Z, the end
of grid week 112); panel weeks <= 112; hourly state bar_open < 2025-10-01T06:00Z (a fill in the last hours of a
window can precede a jump up to 6 h later, as in the read). Every data file is checked against its provenance.
Writes experiments/x_revclimb_v1/posthoc/prejump_concentration.json only; never touches results/ or the read marker.

usage: cd /projects/sandbox/wt-reverse3 && OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python \
  experiments/x_revclimb_v1/posthoc/prejump_concentration.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_revclimb as R  # noqa: E402  (frozen R932 runner, imported read-only: loaders and constants)
from lab import revclimb as rcl  # noqa: E402
from lab import revclimb_labels as L  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
SEG = "formation"
LAST_WEEK = rcl.SEGMENTS[SEG][1]                     # 112
HI = int(R.TO[LAST_WEEK])                            # 2025-10-01T00:00Z
assert HI == 1759276800


def main():
    ev, _, fp = R.events()
    g = ev[ev.segment == SEG]
    held = set(fp.account[fp.held])
    accs = sorted(set(g.account))
    fills = R.trade_rows("fills", accs, held, ("pre", "formation", "evaluation"), HI)
    fb = dict(tuple(fills.groupby("account")))
    st = R.state(HI + 6 * R.H)
    jumps = R.jump_table(st)
    mmap = R.market_map()
    M = R.panel_mats(LAST_WEEK, accounts=accs)
    ai = {a: k for k, a in enumerate(M["accounts"])}
    empty_f = fills.iloc[:0]
    rows, denom = [], 0.0
    for _, r in g.iterrows():
        w = R.windows(int(r.entry_week))
        assert w["climb"][1] <= LAST_WEEK
        c0, c1 = R.tb(w["climb"])
        f = fb.get(r.account, empty_f)
        f = f[(f.ts >= c0) & (f.ts < c1) & f.order_type.isin(rc.INCREASE) & ~f.is_funding_settle]
        sym = f.market.map(lambda m: mmap.get(m, (None,))[0]).values
        keep = np.isin(sym, R.SYMS)
        f, sym = f[keep], sym[keep]
        cm = float(M["mtm"][ai[r.account], w["climb"][0]:w["climb"][1] + 1].sum())
        denom += abs(cm)
        d = np.where(f.is_long.values, 1.0, -1.0)
        num, good = L.prejump(f.ts.values.astype(np.int64), sym, d, f.size_delta_usd.values.astype(float), jumps)
        rows.append({"event_id": int(r.event_id), "account": r.account, "entry_week": int(r.entry_week),
                     "n_fills": int(len(f)), "n_fills_before_jumps": int((num != 0).sum()),
                     "numerator_usd": float(num.sum()), "correct_sign_pairs": float(good.sum()), "climb_mtm_usd": cm})
    total = sum(x["numerator_usd"] for x in rows)
    for x in rows:
        x["share_of_numerator"] = x["numerator_usd"] / total
        x["numerator_over_climb_mtm"] = x["numerator_usd"] / x["climb_mtm_usd"] if x["climb_mtm_usd"] else None
    top = sorted(rows, key=lambda x: -x["numerator_usd"])
    top5 = top[:5]
    rest = total - sum(x["numerator_usd"] for x in top5)
    out = {
        "what": "R932 T3 formation pre-jump numerator by event (POST HOC, REV3-FIX, review finding 2; no shuffle, "
                "no p-value)",
        "bounds": {"fills_ts_lt": HI, "panel_week_le": LAST_WEEK, "state_bar_open_lt": HI + 6 * R.H},
        "check_against_results_t3": {"numerator_usd": total, "sum_abs_climb_mtm_usd": denom,
                                     "pooled_Q": total / denom,
                                     "correct_sign_pairs": float(sum(x["correct_sign_pairs"] for x in rows))},
        "n_events": len(rows),
        "n_events_with_fills": sum(1 for x in rows if x["n_fills"]),
        "n_events_numerator_positive": sum(1 for x in rows if x["numerator_usd"] > 0),
        "n_events_numerator_negative": sum(1 for x in rows if x["numerator_usd"] < 0),
        "top5_share_of_numerator": 1.0 - rest / total,
        "top1_share_of_numerator": top[0]["numerator_usd"] / total,
        "top5_distinct_accounts": len({x["account"] for x in top5}),
        "numerator_without_top5_usd": rest,
        "pooled_Q_without_top5": rest / denom,
        "top5": [{k: x[k] for k in ("event_id", "entry_week", "n_fills_before_jumps", "numerator_usd",
                                    "climb_mtm_usd", "numerator_over_climb_mtm", "share_of_numerator")}
                 for x in top5],
        "events_nonzero": [{k: x[k] for k in ("event_id", "entry_week", "n_fills_before_jumps", "numerator_usd",
                                              "climb_mtm_usd", "numerator_over_climb_mtm")}
                           for x in top if x["numerator_usd"] != 0],
        "note": "accounts are not listed: the object is the strategy and the information, not the trader",
    }
    OUT.write_text(json.dumps(R.clean(out), indent=1, sort_keys=True) + "\n")
    c = out["check_against_results_t3"]
    print(f"numerator {c['numerator_usd']:,.2f} USD, Q {c['pooled_Q']:.4f}, top 5 {out['top5_share_of_numerator']:.3f}"
          f", top 1 {out['top1_share_of_numerator']:.3f}, +{out['n_events_numerator_positive']}"
          f" / -{out['n_events_numerator_negative']}; ratios "
          f"{[round(x['numerator_over_climb_mtm'], 2) for x in out['top5']]}")


if __name__ == "__main__":
    main()
