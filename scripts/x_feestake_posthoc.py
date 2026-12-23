"""R867 x_feestake_v1 post hoc (results/posthoc.json). Runner bug fix: the frozen PREREG makes the perp's own move the
decisive spot leg ("Spot leg (decisive): the perp's own move"), but run() built every T1 cell with the Kraken-spot leg
(book(..., leg="")). This script recomputes the T1 grid with leg=":nobasis" through the same code and applies the
PREREG's T1 rule to it. It reads the same seen rows (< 2026-10-01) as the frozen read; no reserved sample exists.
Usage: OMP_NUM_THREADS=1 python scripts/x_feestake_posthoc.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("fs", ROOT / "scripts" / "run_x_feestake.py")
fs = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fs)
sa, yt = fs.sa, fs.yt


def main():
    fs.prereg.verify(fs.LANE / "PREREG.md")
    fund, guards, frames, ytab, ktab = fs.build()
    mlev, gas = sa.max_leverage(), fs.gas_daily()
    out = {"label": "post hoc: PREREG-spec T1 cells (spot leg = the perp's own move); run() used the Kraken-spot "
                    "leg by mistake", "cells": {}}
    for bound in ("low", "up"):
        for uni, cs in (("fee", fs.FEE_COINS), ("all3", fs.ALL_COINS)):
            for L in (1.0, 2.0):
                for mult in (1.0, 2.0, 3.0):
                    bk, cd = fs.book(frames, ytab, cs, L, mult, bound, mlev, gas, leg=":nobasis")
                    out["cells"][f"T1nb_{uni}_{bound}_L{L:g}_{mult:g}x"] = {
                        "net": sa.cstats(bk), "net_minus_H": sa.cstats(bk, minus=sa.HURDLE),
                        "net_2026": sa.cstats(bk, since=fs.Y2026),
                        "net_2026_minus_H": sa.cstats(bk, minus=sa.HURDLE, since=fs.Y2026),
                        "components": {c: round(float(bk[c].mean()), 4) for c in
                                       ("stake", "basis", "funding", "liq_pnl", "event_cost", "transfer", "hazard",
                                        "gas")},
                        "liquidations": int(cd.liquidated.sum()), "resets": int(cd.rebalanced.sum())}
    c = out["cells"]
    lo, up = "T1nb_fee_low_L1_2x", "T1nb_fee_up_L1_2x"
    v = {"i_low_t_vs_H_2x": c[lo]["net_minus_H"]["t"], "ii_low_3x_net": c["T1nb_fee_low_L1_3x"]["net"]["mean"],
         "iii_low_2026_2x_net": c[lo]["net_2026"]["mean"], "iv_up_t_vs_H_2x": c[up]["net_minus_H"]["t"]}
    passed = v["i_low_t_vs_H_2x"] >= 1.96 and v["ii_low_3x_net"] > sa.HURDLE and v["iii_low_2026_2x_net"] > sa.HURDLE
    failed = v["iv_up_t_vs_H_2x"] <= -1.96
    out["T1_prereg_spec"] = dict(v, verdict="PASS" if passed else ("FAIL" if failed else "NULL"),
                                 m1265_falsified=bool(c[lo]["net"]["mean"] <= sa.HURDLE
                                                      or c[lo]["net_minus_H"]["t"] < 1.96))
    bkw, _ = fs.book(frames, ytab, fs.FEE_COINS, 1.0, 2.0, "low", mlev, gas, wait=fs.WAIT_WINDOW_RULE, leg=":nobasis")
    c["T1nb_fee_low_L1_2x_gmx_window_rule"] = {"net": sa.cstats(bkw), "net_minus_H": sa.cstats(bkw, minus=sa.HURDLE)}
    per = []
    for bound in ("low", "up"):
        for a in fs.ALL_COINS:
            b1, _ = fs.book(frames, ytab, (a,), 1.0, 2.0, bound, mlev, gas, leg=":nobasis")
            s1 = sa.cstats(b1)
            per.append({"asset": a, "bound": bound, "net": s1["mean"], "se": s1["se"], "t": s1["t"],
                        "net_2026": sa.cstats(b1, since=fs.Y2026)["mean"],
                        **{k: round(float(b1[k].mean()), 4) for k in ("stake", "funding", "event_cost", "hazard",
                                                                       "liq_pnl")}})
    out["T1nb_per_coin_L1_2x"] = per
    bk, _ = fs.book(frames, ytab, fs.FEE_COINS, 1.0, 2.0, "low", mlev, gas, leg=":nobasis")
    out["profile_nb_fee_low_L1_2x"] = sa.profile(bk)
    out["profile_nb_fee_low_L1_2x_2026"] = sa.profile(bk[bk.date >= fs.Y2026])
    bk.round(4).to_csv(fs.RES / "t1nb_book_daily.csv", index=False)
    out["cells_computed"] = len(c) + len(per) + 2
    (fs.RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out["T1_prereg_spec"], indent=1))
    for k in (lo, up, "T1nb_fee_low_L1_1x", "T1nb_fee_low_L1_3x", "T1nb_fee_low_L2_2x", "T1nb_all3_low_L1_2x",
              "T1nb_all3_up_L1_2x", "T1nb_fee_low_L1_2x_gmx_window_rule"):
        n = c[k]["net"]
        print(k, "net %.3f se %.3f" % (n["mean"], n["se"]), "tH %.2f" % c[k]["net_minus_H"]["t"],
              "2026 %.3f se %.3f" % (c[k]["net_2026"]["mean"], c[k]["net_2026"]["se"]) if "net_2026" in c[k] else "",
              c[k].get("components"))
    for r in per:
        print({k: (round(x, 3) if isinstance(x, float) else x) for k, x in r.items()})
    print(out["profile_nb_fee_low_L1_2x"], out["profile_nb_fee_low_L1_2x_2026"])


if __name__ == "__main__":
    main()
