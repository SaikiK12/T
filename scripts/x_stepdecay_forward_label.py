"""x_stepdecay_v1 (R923) T2 label, added after the freeze at the orchestrator's request (2026-12-23); not frozen.

The lab saw part of T2's forward window before the freeze: R510's look 1 (2026-12-19) read R509's journal for
2026-11-20..2026-12-19 (net_book 3.97 bp/day at 1x, 2.91 with measured costs doubled,
experiments/xfund_eea_fast/FINDINGS.md). This label reports the frozen T2 book (the same replay from 2026-10-01 as
scripts/run_x_stepdecay.py forward) on its days from 2026-12-20, unseen at the freeze, against (a) the frozen
threshold 0.74800 x N_post and (b) the midpoint with the decay share of the label window itself.

It runs only after the frozen decisive read has written results/forward.json, and once
(results/.forward_label_started). Paper only.

usage: python scripts/x_stepdecay_forward_label.py --root data/xfund_eea_fwd [--layout carrylane]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg, stepdecay as sd  # noqa: E402
import run_x_stepdecay as r  # noqa: E402  (frozen; imported unchanged)
import run_x_shortsel as ss  # noqa: E402

LABEL_FIRST = "2026-12-20"     # first decision day unseen by the lab at the freeze (R510 look 1 read to 2026-12-19)


def label(root, layout="carrylane", now_ms=None, arch=None, out_dir=None, table=None, n_post=None, k=r.K,
          first=r.FWD_FIRST, label_first=LABEL_FIRST, last_day=r.FWD_LAST_DAY, warm=r.FWD_WARM, cut=r.CUT_MS,
          check_prereg=True, require_decisive=True):
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if check_prereg:
        prereg.verify(r.PREREG)
    end = r.ms(last_day)
    if now_ms < end + r.H:
        raise SystemExit("the label reads after the frozen T2 read time, not before")
    out_dir = Path(out_dir or r.RES)
    if require_decisive and not (out_dir / "forward.json").exists():
        raise SystemExit("run the frozen decisive read first: scripts/run_x_stepdecay.py forward")
    flag = out_dir / ".forward_label_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: the label is read once")
    out_dir.mkdir(parents=True, exist_ok=True)
    flag.write_text(str(now_ms) + "\n")
    if n_post is None:
        n_post = json.loads((r.RES / "summary.json").read_text())["T2_gate0"]["N_post_2x"]
    table = pd.read_csv(r.SYMBOLS) if table is None else table
    syms = {v: table[v].tolist() for v in ss.VENUES}
    pa, fa = ss.read_root(arch or r.POOL, "archive", syms, warm, cut, cut - 1)
    pb, fb = ss.read_root(root, layout, syms, cut, end, end)
    prices, funding = ss.splice(pa, pb), ss.splice(fa, fb)
    u = ss.build_universe(table, prices, funding, warm, (end - warm) // r.DAY + 1)
    rows, _ = ss.run_book(u, k, (r.ms(first) - warm) // r.DAY)
    sel = rows["date"] >= pd.Timestamp(label_first)
    sub = rows[sel]
    post = np.arange(r.ms(r.POST[0]) // r.DAY, r.ms(r.POST[1]) // r.DAY + 1)
    lab_days = np.arange(r.ms(label_first) // r.DAY, end // r.DAY)
    s_sub = sd.decay_share(post, lab_days, r.HALF_LIFE_MONTHS * sd.DAYS_PER_MONTH)
    s_frozen = r.frozen_decay_share()[0]
    res = {"label_first": label_first, "days": int(len(sub)), "N_post_2x": float(n_post),
           "cells": {c: r.nw_mean(ss.net_bp(sub, k, cv).to_numpy()) for c, cv in r.COSTS.items()},
           "s_decay_frozen": s_frozen, "s_decay_label_window": s_sub}
    n2 = res["cells"]["2x"]["mean"]
    res["vs_frozen_threshold"] = sd.t2_decide(n2, n_post, s_frozen)
    res["vs_label_window_midpoint"] = sd.t2_decide(n2, n_post, s_sub)
    res["threshold_frozen_bp_day"] = sd.t2_threshold(s_frozen) * n_post
    res["threshold_label_window_bp_day"] = sd.t2_threshold(s_sub) * n_post
    (out_dir / "forward_label_unseen.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT / "data" / "xfund_eea_fwd"))
    ap.add_argument("--layout", default="carrylane", choices=["carrylane", "archive"])
    a = ap.parse_args(argv)
    print(json.dumps(label(a.root, a.layout), indent=1, default=float))


if __name__ == "__main__":
    main()
