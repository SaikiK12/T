"""R1426 (M648), `experiments/resting_ns_v1/PREREG.md`: R1422's waiting orders on trade.xyz's 14 index, commodity and FX contracts.
The Sunday fade of these markets was NULL (R464). The waiting order is a different hour.

usage: python scripts/run_resting_ns.py fetch     4-hour candles to 9 November 2026, if absent
       python scripts/run_resting_ns.py read      the 24 week-ends R464 already opened, once
"""
import hashlib
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_weekend as r                                                  # noqa: E402
import run_xyzwinter as x                                                        # noqa: E402

LANE = ROOT / "experiments/resting_ns_v1"
DATA = ROOT / "data/xyz_ns_4h"
FIRST, LAST = "2026-05-01", "2026-11-06"
COST = 7.85


def coins():
    return list(pd.read_csv(ROOT / "experiments/xyzns_wknd_v1/universe.csv").coin)


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / "bars.parquet"
    if path.exists():
        return pd.read_parquet(path)
    ms = lambda s: int(pd.Timestamp(s).value // 10 ** 6)
    rows = []
    for c in coins():
        rows += x.candles(c, ms("2026-04-17"), ms("2026-11-09 04:00") - 1)
        time.sleep(.3)
    p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
    p.to_parquet(path, index=False)
    return p


def days():
    return x.days(FIRST, LAST)


def report(p):
    w = r.panel(p, days())
    weeks, q = sorted(w), r.fills(w)
    a = r.account(q, weeks, cost=COST)
    text = [f"word (decides): {r.word(a)}",
            f"{len(weeks)} week-ends, {min((len(x[0]) for x in w.values()), default=0)} to {max((len(x[0]) for x in w.values()), default=0)} contracts, {len(q)} fills",
            r.line("account, no hedge, after costs, bp of capital", a),
            r.line("  costs twice", r.account(q, weeks, cost=2 * COST)),
            r.line("  filled only when traded 20 bp beyond", r.account(r.fills(w, through=20.), weeks)),
            r.line("  orders at 50 bp", r.account(r.fills(w, away=50.), weeks)),
            r.line("  orders at 100 bp", r.account(r.fills(w, away=100.), weeks))]
    if len(q):
        text.append(f"fills: {(q.bare > 0).mean():.0%} above zero, middle {q.bare.median():+.0f}, worst {q.bare.min():+.0f}, best {q.bare.max():+.0f}")
        by = q.groupby("coin").bare.agg(["mean", "size"]).sort_values("mean")
        text.append("  by contract, fills and mean bp before costs: " + ", ".join(f"{c} {int(n)} {m:+.0f}" for c, (m, n) in by.iterrows()))
        gold = q[q.coin != "GOLD"]
        text.append(r.line("  without GOLD", r.account(gold, weeks, cost=COST)))
    text += [f"  {f:%Y-%m-%d} {len(w[f][0]):2d} contracts, {int((q.friday == f).sum()) if len(q) else 0:2d} fills, account {a[f]:+5.0f}" for f in weeks]
    return text, a


def main(what):
    if what == "fetch":
        p = fetch()
        print(len(p), "candles,", p.coin.nunique(), "contracts, to", pd.Timestamp(p.t.max(), unit="ms"))
        return
    if what != "read":
        sys.exit("fetch or read")
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    out = LANE / "results/read.txt"
    if out.exists():
        sys.exit("already read")
    p = fetch()
    text, _ = report(p)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
