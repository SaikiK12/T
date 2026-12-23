"""x_shortsel_v1 (R877) post hoc, labelled (not in the PREREG): where does the all-coins book's money come from?

Attributes R275's all-coins book (106 coins, K 19, seen 2025-12-31..2026-09-29, 14 bp per leg) to coins by replaying
its trades: a pair entered on day e and exited on day x is booked for intervals e..x-1 (open pairs to the last day),
2 legs at entry and 2 at exit. Checks that the attribution sums to the book's own net, then reports the share of the
net that comes from coins that were `only_k` in January 2026, by quarter, and the share of held pair-days.
Seen rows only (< 2026-10-01, filtered at read time by run_x_shortsel's loaders). Writes results/posthoc.json.

usage: python scripts/x_shortsel_posthoc.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_shortsel as s  # noqa: E402
from lab import prereg, xfund  # noqa: E402


def attribute(u, rows, trades, k, cost):
    """Per (coin, interval day) net contribution in bp of book capital; trades as lab.xfund.replay returns them."""
    names = {n: i for i, n in enumerate(u.names)}
    key = {c: i for i, c in enumerate(u.keys)}
    last = int(rows["day"].iloc[-1])
    out = []
    for t in trades:
        c, lo, hi = key[t["coin"]], names[t["long"]], names[t["short"]]
        a, h = u.series[c][lo], u.series[c][hi]
        e = int(t["entry_day"])
        x = int(t["exit_day"]) if t["exit_day"] is not None else last + 1
        for d in range(e, x):
            g = a.ret(d) - h.ret(d) + h.fund_on(d + 1) - a.fund_on(d + 1)
            legs = (2.0 if d == e else 0.0) + (2.0 if (t["exit_day"] is None and d == last) else 0.0)
            out.append((t["coin"], d, g - cost * legs))
        if t["exit_day"] is not None:
            out.append((t["coin"], x, -cost * 2.0))
    df = pd.DataFrame(out, columns=["coin", "day", "net"])
    df["net_bp"] = df["net"] / (2.0 * k) * 1e4
    return df


def main():
    prereg.verify(s.PREREG)
    u, table, treat, _, _ = s.load_seen()
    w0 = xfund.window_start(u, [0, 1], s.L)
    k = s.k_slots(len(table))
    rows, trades = s.run_book(u, k, w0)
    cost = s.COSTS["2x"]
    att = attribute(u, rows, trades, k, cost)
    book = s.net_bp(rows, k, cost)
    on, _ = s.sets_from_treatment(table, treat, "2026-01")
    onk = {table["key"][i] for i in on}
    att["only_k"] = att["coin"].isin(onk)
    att["date"] = pd.to_datetime(u.t0 + att["day"] * s.DAY, unit="ms")
    res = {"label": "post hoc, not in the PREREG", "k": k, "trades": len(trades),
           "check_sum_attribution_minus_book_bp": float(att["net_bp"].sum() - book.sum()),
           "only_k_coins_share_of_universe": len(onk) / len(table), "by_window": {}}
    held = att[att["net"].abs() > 0].groupby(["day", "coin"]).size().reset_index()
    held["only_k"] = held["coin"].isin(onk)
    for w, (lo, hi) in {"whole": ("2025-12-31", "2026-10-01"), **s.QUARTERS}.items():
        a = att[(att["date"] >= pd.Timestamp(lo)) & (att["date"] < pd.Timestamp(hi))]
        hd = held[(pd.to_datetime(u.t0 + held["day"] * s.DAY, unit="ms") >= pd.Timestamp(lo))
                  & (pd.to_datetime(u.t0 + held["day"] * s.DAY, unit="ms") < pd.Timestamp(hi))]
        tot = float(a["net_bp"].sum())
        res["by_window"][w] = {"net_bp_total": tot, "only_k_net_bp": float(a[a["only_k"]]["net_bp"].sum()),
                               "only_k_share_of_net": float(a[a["only_k"]]["net_bp"].sum() / tot) if tot else None,
                               "only_k_share_of_pair_days": float(hd["only_k"].mean()) if len(hd) else None}
    top = att.groupby("coin")["net_bp"].sum().sort_values(ascending=False)
    res["top10_coins_net_bp"] = {c: [float(v), c in onk] for c, v in top.head(10).items()}
    (s.RES / "posthoc.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
