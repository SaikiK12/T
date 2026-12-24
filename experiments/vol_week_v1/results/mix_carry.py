"""One account, three books that do not look alike: the carry of four venues (R439, legs of 50 dollars at 15.8 bp a side), the week-end
purchase of the volatility contracts (R595's weeks, 55 bp a side) and the slow trend on bitcoin and ether (R573). April 2024 to September
2026, all of it already read: a description, not a proof. Shares are of the same capital, no borrowing, idle money at the bill's rate."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_week as W  # noqa: E402

CASH, A, Z = 1.21e-4, "2024-04-06", "2026-09-27"
SAT = pd.date_range(A, "2026-09-26", freq="7D")
days = pd.date_range(A, Z, freq="D")

c = pd.read_csv(ROOT / "experiments/carry5_v1/results/daily.csv", parse_dates=["date"])
c = c[c.tag == "ref4"].set_index("date")
carry = (c.net_1x - (c.net_1x - c.net_2x) / 7 * (15.8 - 7)).reindex(days)

H, legs = pd.Timedelta(hours=1), []
for name in ("BVIV", "EVIV"):
    d = W.load(name)
    f = W.charged(d, "ended")
    legs.append(pd.Series(W.at(d, SAT + 57 * H).mid.to_numpy() / W.at(d, SAT + 9 * H).mid.to_numpy() - 1, SAT) - np.array([f[(f.index > s + 9 * H) & (f.index <= s + 57 * H)].sum() for s in SAT]))
vol = pd.concat(legs, axis=1).mean(axis=1, skipna=False) - 110e-4
vol = vol.reindex(days).fillna(0.0)

import run_big_trend as B  # noqa: E402
import run_vol_sale as M  # noqa: E402

y = B.seen()[0]
trend = (y.gross + y.funding - y.cost).reindex(days)                             # after 7 bp a fill and funding
rows = M.old() + pd.read_csv(ROOT / "experiments/vol_sale_v1/results/weeks.csv").to_dict("records")
s = pd.DataFrame([(pd.Timestamp(r["friday"]) + pd.Timedelta(days=6), (r["gross"] - r["cost"]) / 1e4) for r in rows if r["coin"] in ("BTC", "ETH", "SOL", "XRP")], columns=["day", "net"])
sale = s.groupby("day").net.mean().reindex(days)                                 # one straddle a week on each coin (R593's book), the whole week booked on its Thursday
print("days without a value:", {k: int(v.isna().sum()) for k, v in (("carry", carry), ("trend", trend))}, "| sale weeks", int(sale.notna().sum()), "from", sale.first_valid_index().date())
X = pd.DataFrame({"carry": carry, "vol": vol, "trend": trend, "sale": sale}).fillna(0.0)
week = X.resample("W-FRI").sum()
print("correlation of weeks\n", week.corr().round(2).to_string())
print("in the ten worst weeks of the carry, the others gave (bp):\n", (1e4 * week.nsmallest(10, "carry")).round(0).mean().to_string())


def line(w, X=X, tag=""):
    """w: share of the capital on the carry, the week-end purchase, the trend and the sale; money at rest earns the bill (the week-end share works two days in seven)."""
    idle = max(1 - w[0] - w[2] - w[3] - w[1] * 2 / 7, 0)
    r = X @ np.array(w) + idle * CASH
    m, k, s = r.resample("ME").sum(), r.resample("W-FRI").sum(), r.cumsum()
    y = r.groupby(r.index.year).mean()
    print(f"  {'/'.join(f'{100 * x:.0f}' for x in w) + tag:22s} {1e4 * r.mean():5.2f} bp a day = {2000 * r.mean():4.2f} (t {W.M.nw(k.to_numpy(), 2):3.1f}); worst week {2000 * k.min():5.0f}, month {2000 * m.min():5.0f}, largest fall {2000 * (s.cummax() - s).max():4.0f}, "
          f"months up {(m > 0).mean():.0%}, best month {m.max() / m.sum():.0%} of the total, skew of weeks {k.skew():+.1f}; " + ", ".join(f"{a} {2000 * v:.2f}" for a, v in y.items()))


print("euros on 2,000, shares carry / week-end volatility / trend / sale of options, April 2024 to September 2026")
SETS = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (.5, .5, 0, 0), (.5, 0, .5, 0), (1 / 3, 1 / 3, 1 / 3, 0), (.25, .25, .25, .25), (.7, .3, 0, 0), (.5, .23, .52, .69))
for w in SETS:
    line(w)
print("the same from January 2025 to September 2026, when the four coins' options exist")
for w in SETS:
    line(w, X["2025":])
print("from December 2024, R599's shares")
line(SETS[-1], X["2024-12-07":])
print("without the best month of each book")
Y = X.copy()
for k in Y:
    m = Y[k].groupby(Y.index.to_period("M")).transform("sum")
    Y.loc[m == m.max(), k] = 0.0
for w in SETS:
    line(w, Y)
print("with the carry open to a French resident, Kraken + Hyperliquid (R508), at twice its written cost, 8 December 2025 to 26 September 2026")
k = pd.read_csv(ROOT / "experiments/xfund_eea_v1/results/daily.csv", parse_dates=["date"]).set_index("date").net_2x
K = X["2025-12-08":].copy()
K["carry"] = k.reindex(K.index)
assert K.carry.notna().all()
print(K.resample("W-FRI").sum().corr().round(2).to_string())
for w in SETS:
    line(w, K)
