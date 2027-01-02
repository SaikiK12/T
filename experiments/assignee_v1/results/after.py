"""Descriptive, on spent data only (27 August to 27 December 2026): where R1434's gain comes from. No word, no new rule.
usage: python -W ignore experiments/assignee_v1/results/after.py"""
import pathlib
import sys

import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402

W = {"September": (1787814000, 1790812800, R / "data/kraken_assign_sept"), "autumn": (a.A, a.B, a.DATA)}


def line(name, q, cap=a.CAP, wait=a.WAIT):
    x = a.cap_open(q.assign(after=q[f"after{wait}"], end=q[f"end{wait}"]), limit=2 * cap); m = a.money(x)
    d, mean, t = a.score(x.day, m, pd.Timestamp(a.A, unit="s").normalize(), pd.Timestamp(a.B - 1, unit="s").normalize())
    return f"{name}: {len(x)} lots, {x.part.sum():,.0f} $, {m.sum() / x.part.sum() * 1e4:+.1f} bp a dollar, {mean:+.2f} $ a day (t {t:+.2f}), worst day {d.min():+.0f}, by month {[round(v, 1) for v in d.groupby(d.index.str[:7]).sum()]}"


for name, (a.A, a.B, a.DATA) in W.items():
    rows = a.rows(); Y = {}
    for cap in (2000.0, 5000.0, 10000.0):
        for ask in ((None, 20.0, 23.0, 30.0, 40.0, 50.0, 60.0) if cap == 2000 else (None,)):
            q = a.queue(rows, ask, cap); q = q[q.left > 0].reset_index(drop=True)
            for e in q.itertuples():
                k = (e.coin, e.side, e.t0)
                if k not in Y: Y[k] = pd.read_parquet(a.around(e))
            y = [Y[(e.coin, e.side, e.t0)] for e in q.itertuples()]; q["before"] = [a.gap_before(v, e.t0, e.side) for v, e in zip(y, q.itertuples())]
            q["day"] = pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d"); keep = q.before <= a.GAP; y = [v for v, k in zip(y, keep) if k]; q = q[keep].reset_index(drop=True)
            q[["after5", "end5"]] = [a.gap_after(v, e.t1, e.side, e.mark, a.COVER * e.part, a.WAIT) for v, e in zip(y, q.itertuples())]
            for deep, c in ((True, "BTC, ETH"), (False, "others")):
                print(line(f"{name}, cap {cap:,.0f}, ask {'as frozen' if ask is None else int(ask)}, {c}", q[q.coin.isin(a.DEEP) == deep], cap), flush=True)
