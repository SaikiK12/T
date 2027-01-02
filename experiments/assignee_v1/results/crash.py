"""Stress, descriptive: BTC and ETH in the 80 coin-hours with the most liquidated from 1 October 2025 to 26 August 2026, when every
member still got 75 bp. The queue was another one, so no gain is claimed: only the resale is read. If we had been given 2,000
dollars of every lot (or the whole lot when it is smaller) at 23 bp under the mark, present only while the mark was honest, what would the sale have left?
Written before the run: the gap after, present, is 8 bp or less on average, and no day loses 400 dollars.
First version: every lot counted as 2,000 dollars, 62 of 172 are smaller; a critic found it. Words of the prediction unchanged.
usage: python -W ignore experiments/assignee_v1/results/crash.py fetch|read"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402

a.A, a.B, a.DATA = 1759276800, 1787788800, R / "data/kraken_assign_crash"
a.left = lambda piece, ask: float(piece.usd.sum())                 # every lot counts, whoever took it

if __name__ == "__main__":
    if sys.argv[1] == "fetch": a.fetch(3000)
    if sys.argv[1] == "read":
        q = a.queue(a.rows(), 23.0); q = q[q.left > 0].reset_index(drop=True); Y = [pd.read_parquet(a.around(e)) for e in q.itertuples()]
        q["before"] = [a.gap_before(y, e.t0, e.side) for y, e in zip(Y, q.itertuples())]; q["day"] = pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d")
        for w in (5, 30): q[[f"after{w}", f"end{w}"]] = [a.gap_after(y, e.t1, e.side, e.mark, a.COVER * e.part, w) for y, e in zip(Y, q.itertuples())]
        for name, k in (("present, gap 25 bp or less", q[q.before <= a.GAP]), ("absent", q[~(q.before <= a.GAP)]), ("always present", q)):
            for w in (5, 30):
                x = a.cap_open(k.assign(after=k[f"after{w}"], end=k[f"end{w}"])); m = a.money(x); d = m.groupby(x.day).sum(); g = x.after
                print(f"{name}, sold {w} s after: {len(x)} lots of {len(k)} on {len(d)} days; gap after {g.mean():+.1f} bp, median {g.median():+.1f}, one in ten above {g.quantile(.9):+.1f}, worst {g.max():+.0f}; {m.sum() / x.part.sum() * 1e4:+.1f} bp a dollar; total {m.sum():+.0f} $, worst day {d.min():+.0f} ({d.idxmin()}), worst lot {m.min():+.0f}; without 19 August {m[x.day != '2026-08-19'].sum() / x.part[x.day != '2026-08-19'].sum() * 1e4:+.1f} bp")
        c = q[q.day == "2025-10-10"]; print("10 October 2025:", len(c), "lots,", int((c.before <= a.GAP).sum()), "while present; gap after of those", np.round(c.after5[c.before <= a.GAP].describe()[["mean", "50%", "max"]].tolist(), 1))
