"""Description only: each Sunday book on the past weeks of its one frozen read, in euros a day on 2,000, and their sum. Checked by a critic on 2026-12-25; what is not fresh is said at the end.
The amounts of one_account.py, written before both runs; a Friday without a trade counts zero. The currencies' book (R1401), dropped after its read, is put back at 1 times the capital: without it the list would be chosen on its results.
python experiments/weekend_pool_v1/results/fresh_sum.py"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_copper_weekend as c  # noqa: E402
import run_twin_weekend as w  # noqa: E402
import run_weekend_pool as p  # noqa: E402
import run_weekend_size as z  # noqa: E402

winter = z.weekends(z.seen()["last winter"]).acc_equal                      # R1400, 18 Fridays read, filled at the next trade
new = winter[pd.to_datetime(winter.index) < "2026-02-27"]                    # the ten Fridays that R465 had not read on Lighter
k = c.trades(c.candles(c.utc(pd.Timestamp(c.UNREAD[0]), 0) - 86400000, c.utc(pd.Timestamp("2026-04-13"), 4)), *c.UNREAD)
twin = w.weeks(w.trades(w.fresh()), "net")                                  # R1402
fund = p.seen()["funds"] - p.COST["funds"]                                  # R1407, costs of trade.xyz and Lighter in place of MEXC's
fx = [float(v) for v in re.search(r"decides\)\s+(\d+) week-ends:\s+([+-][\d.]+) bp \(t [+-][\d.]+, deviation (\d+)", (ROOT / "experiments/fx_weekend_v1/results/read.txt").read_text()).groups()]
books = {"shares, December to April (R1400)": (winter.to_numpy(), 18), "twins, October to April, October to November (R1402)": (twin.to_numpy(), 26),
         "funds, June to November (R1407)": (fund.to_numpy(), 22), "copper, January to April (R1417), half the capital": (.5 * (k.back - c.COST)[k.traded].to_numpy(), 13)}
tot, var = 0., 0.
print("euros a day on 2,000 after costs, on the past weeks of each book's one frozen read (cash 0.24)")
for name, (x, n) in books.items():
    x = np.r_[x, np.zeros(n - len(x))] * .2 / 7
    m, e = x.mean(), x.std(ddof=1) / n ** .5
    print(f"  {name:55s} {len(x):2d} Fridays: {m:+.2f}, error {e:.2f}; worst week-end {7 * x.min():+.0f}, without the best Friday {np.sort(x)[:-1].mean():+.2f}")
    tot, var = tot + m, var + e * e
print(f"  the four: {tot:+.2f}, error {var ** .5:.2f} if they are not linked")
share = fx[0] / 24
m, e = share * fx[1] * .2 / 7, .2 / 7 * (share * (fx[2] ** 2 + fx[1] ** 2) - (share * fx[1]) ** 2) ** .5 / 24 ** .5
print(f"  currencies (R1401), dropped since                       24 Fridays: {m:+.2f}, error {e:.2f}\n  the five: {tot + m:+.2f}, error {(var + e * e) ** .5:.2f}")
x = np.r_[new.to_numpy(), np.zeros(10 - len(new))] * .2 / 7
m, e = x.mean(), x.std(ddof=1) / 10 ** .5
first, old = books["shares, December to April (R1400)"][0], 18
v = np.r_[first, np.zeros(old - len(first))] * .2 / 7
print(f"  shares, only the 10 Fridays nobody had read on another platform: {m:+.2f}, error {e:.2f}; the four then: {tot - v.mean() + m:+.2f}, error {(var - v.var(ddof=1) / old + e * e) ** .5:.2f}")
print("Not fresh or not in reach: the amounts were set after these weeks had been read; twins and copper were picked out of the 14 contracts of R464, which lost together (-4.4 bp a trade after costs);")
print("the funds are read on MEXC, which refuses French residents (their forward book, R1408, is on trade.xyz and Lighter). Nothing here is proven forward.")
