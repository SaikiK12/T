"""How much Kraken hands to volunteers, month by month, on BTC and ETH, October 2025 to December 2026. Sizes only, no price after a lot.
Expected dollars = up to 2,000 a lot x the share that reached a 23 bp ask in the autumn: 0.22 from 100,000 dollars, 0.89 from 200,000;
lots of 100,000 dollars or more. A dollar a day needs 30 dollars a month.
usage: python -W ignore experiments/assignee_v1/results/supply.py    (needs the private folders data/kraken_assign*)"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402

STEPS, SHARE, NET = (1e5, 2e5), (0.0, 0.22, 0.89), 7.24e-4                    # NET: 126 dollars left for 173,740 expected in the autumn, absent moments included
PARTS = [("kraken_assign_year", 1759276800, 1787788800, 1e5), ("kraken_assign_sept", 1787814000, 1790812800, 2e4), ("kraken_assign", 1790812800, 1798416000, 2e4)]


def count(rows):
    """One line a lot of 100,000 dollars or more: month, dollars, expected dollars."""
    z = a.lots(rows).groupby("lot").agg(t=("t", "min"), usd=("usd", "sum")); z = z[z.usd >= STEPS[0]]
    z["got"] = np.minimum(z.usd, a.CAP) * np.array(SHARE)[np.searchsorted(STEPS, z.usd, side="right")]
    z["month"] = pd.to_datetime(z.t, unit="ms").dt.strftime("%Y-%m"); return z


if __name__ == "__main__":
    o, h = [], []
    for name, a.A, a.B, a.HOURMIN in PARTS:
        a.DATA = R / "data" / name; r = a.rows(); o.append(count(r[r.coin.isin(a.DEEP)])); v = pd.read_parquet(a.DATA / "hours.parquet"); h.append(v[v.coin.isin(a.DEEP) & (v.t >= a.A) & (v.t < a.B)])
    z, h = pd.concat(o), pd.concat(h); h["month"] = pd.to_datetime(h.t, unit="s").dt.strftime("%Y-%m"); g = z.groupby("month"); days = pd.Series(pd.date_range("2025-10-01", "2026-12-27").strftime("%Y-%m")).value_counts()
    t = pd.DataFrame({"days": days, "lots": g.size(), "liquidated, M$": h.groupby("month").usd.sum() / 1e6, "handed over, M$": g.usd.sum() / 1e6, "expected $": g.got.sum()}).fillna(0)
    t["$ a day at the autumn's net"] = t["expected $"] * NET / t.days; print(t.round(2).to_string())
    k = t[t.index < "2026-08"]; print(f"\nOctober 2025 to July 2026: {k.lots.sum():.0f} lots, {k['expected $'].sum() * NET / k.days.sum():.2f} dollars a day at the autumn's net; since: {t.lots.sum() - k.lots.sum():.0f} lots, {(t['expected $'].sum() - k['expected $'].sum()) * NET / (t.days.sum() - k.days.sum()):.2f}; months at one dollar a day or more: {(t.iloc[:, -1] >= 1).sum()} of {len(t)}")
