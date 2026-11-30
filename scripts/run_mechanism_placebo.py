"""R533 mechanism_placebo_v1: is the funding floor what makes cross-venue carry pay? (plan step 1, L068)

R525 ran R275's carry book on every floorless x floor pair and called the edge "a property of venue design". But
floor x floor books also survive (`experiments/carry_v2_audit_v1/FINDINGS.md:33-39`). This round runs the same book,
engine, costs and loader as R525 on ALL 21 pairs of its 7 venues:
- floorless x floor (12, R525 reproduced),
- floor x floor (6),
- floorless x floorless (3),
and asks whether pairs that mix the two designs earn more than pairs that do not, within each venue.

Decided statistic (common window 2025-12-01..2026-09-30, when every pair is live):
- for each floorless venue X: C_X = mean annual 1x net of X's pairs with floor venues - mean of X's pairs with the
  other floorless venues; C = mean of C_X over the three floorless venues;
- placebo: the same C for every one of the C(7,3) = 35 ways to call 3 of the 7 venues "floorless"; p = share of
  labelings with C >= the true C.

usage: python scripts/run_mechanism_placebo.py check   (pairs and windows only; no return statistic)
       python scripts/run_mechanism_placebo.py run     (once, after the PREREG is frozen)
"""
import itertools
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund as v1  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from scripts import run_carry_v2_audit as loader  # noqa: E402  (frozen R437 loader)
from scripts import run_gap_breadth as g  # noqa: E402  (frozen R525: pair_book, stats, venue sets, book)
from scripts import run_xfund_bfx as base  # noqa: E402  (frozen R507: summarize)

LANE = ROOT / "experiments" / "mechanism_placebo_v1"
VENUES = g.FLOORLESS + g.FLOOR
COMMON = ("2025-12-01", "2026-09-30")


def all_pairs(venues=VENUES):
    return list(itertools.combinations(venues, 2))


def contrast(ann, floorless, venues=VENUES):
    """C = mean over X in `floorless` of [mean ann of X's pairs with non-floorless venues - mean ann of X's pairs with
    the other floorless venues]. `ann`: {frozenset({a, b}): annual %}. None when a term has no pair."""
    terms = []
    for x in floorless:
        mixed = [ann[frozenset((x, y))] for y in venues if y not in floorless and frozenset((x, y)) in ann]
        same = [ann[frozenset((x, y))] for y in floorless if y != x and frozenset((x, y)) in ann]
        if not mixed or not same:
            return None
        terms.append(np.mean(mixed) - np.mean(same))
    return float(np.mean(terms))


def placebo(ann, true_floorless, venues=VENUES):
    """C for every 3-venue labeling; returns (true C, list of all C, p = share >= true)."""
    k = len(true_floorless)
    allc = [contrast(ann, lab, venues) for lab in itertools.combinations(venues, k)]
    allc = [c for c in allc if c is not None]
    c0 = contrast(ann, true_floorless, venues)
    p = sum(c >= c0 - 1e-12 for c in allc) / len(allc)
    return c0, allc, p


def reproduction_gaps(pairs, r525=ROOT / "experiments" / "gap_breadth_v1" / "results" / "report.json"):
    """{pair: (ours, R525's)} where the full-window annual 1x net differs by more than 0.01 point."""
    ref = json.loads(Path(r525).read_text())["pairs"]
    out = {}
    for name, v in ref.items():
        ours = pairs.get(name, {}).get("ann_1x_pct")
        if v.get("ann_1x_pct") is None or ours is None or abs(ours - v["ann_1x_pct"]) > 0.01:
            out[name] = (ours, v.get("ann_1x_pct"))
    return out


def run(lane=LANE, check_only=False):
    sp = tomllib.loads((ROOT / "experiments" / "gap_breadth_v1" / "spec.toml").read_text())
    if not check_only:
        from lab.prereg import verify
        verify(lane / "PREREG.md")
        base.check_inputs(lane / "PREREG.md")
        if (lane / "results" / "report.json").exists():
            raise SystemExit("results exist: this lane is read once")
    u = loader.load(sp, v2, set(VENUES))
    rep, common = {"pairs": {}}, {}
    for a, b in all_pairs():
        rows, tr = g.pair_book(u, a, b)
        name = f"{a}+{b}"
        kind = ("floorless x floorless" if a in g.FLOORLESS and b in g.FLOORLESS else
                "floor x floor" if a in g.FLOOR and b in g.FLOOR else "floorless x floor")
        if not len(rows):
            rep["pairs"][name] = {"kind": kind, "days": 0}
            continue
        dates = pd.to_datetime(u.t0 + rows.day * v1.DAY, unit="ms").dt.normalize()
        if check_only:
            rep["pairs"][name] = {"kind": kind, "days": int(len(rows)), "first": str(dates.iloc[0].date()),
                                  "trades": int(len(tr))}
            continue
        r, _ = base.summarize(rows, tr, g.BOOK[2], g.COSTS[0])
        net = pd.Series(v2.net(rows, g.BOOK[2], g.COSTS[0]).to_numpy(float), index=dates)
        cw = net[(net.index >= COMMON[0]) & (net.index <= COMMON[1])]
        common[frozenset((a, b))] = float(cw.mean() * 36500) if len(cw) >= 200 else None
        rep["pairs"][name] = {"kind": kind, "first_date": str(dates.iloc[0].date()), "trades": int(len(tr)),
                              **{k: r.get(k) for k in ("n", "ann_1x_pct", "ann_2x_pct", "ann_3x_pct", "t_nw_1x")},
                              "common_days": int(len(cw)), "common_ann_1x_pct": common[frozenset((a, b))],
                              "common_stats": g.stats(cw.to_numpy())}
    if check_only:
        print(json.dumps(rep, indent=1))
        return rep
    bad = reproduction_gaps(rep["pairs"])
    if bad:
        raise SystemExit(f"R525 not reproduced (|diff| > 0.01 pt): {bad}; no report written")
    ann = {k: v for k, v in common.items() if v is not None}
    c0, allc, p = placebo(ann, g.FLOORLESS)
    groups = {}
    for kind in ("floorless x floor", "floor x floor", "floorless x floorless"):
        vals = [v["common_ann_1x_pct"] for v in rep["pairs"].values() if v.get("kind") == kind
                and v.get("common_ann_1x_pct") is not None]
        groups[kind] = {"pairs": len(vals), "mean_common_ann_1x_pct": float(np.mean(vals)) if vals else None}
    rep.update({"contrast_C_pct": c0, "placebo_labelings": len(allc), "placebo_p": p,
                "placebo_rank": int(sum(c > c0 + 1e-12 for c in allc)) + 1, "placebo_all_C": sorted(allc, reverse=True),
                "groups_common": groups})
    rep["verdict"] = "PASS" if (c0 is not None and c0 > 0 and p <= 2 / 35 + 1e-9) else "NULL"
    (lane / "results").mkdir(parents=True, exist_ok=True)
    (lane / "results" / "report.json").write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: rep[k] for k in ("verdict", "contrast_C_pct", "placebo_p", "placebo_rank", "groups_common")},
                     indent=1, default=str))
    return rep


if __name__ == "__main__":
    if sys.argv[1:] not in (["run"], ["check"]):
        raise SystemExit("usage: python scripts/run_mechanism_placebo.py check|run")
    run(check_only=sys.argv[1] == "check")
