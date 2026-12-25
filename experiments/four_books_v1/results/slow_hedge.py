"""After the freeze, on weeks already read: does the sum of the four books live without a venue free of fees, if the sale is hedged less often?
Bitcoin and Ether since January 2021 (R409's rows), hourly prices; the hedge is remade every hour, or only when it is off by a band, at 5 bp a side
(an ordinary venue) or at Lighter's measured cost. Then the sum of the four with each. The level is R409's
own (its funding in): only the difference between a band and the hourly hedge comes from this program, which leaves
the funding out (8 bp a week, found by a critic whose program with funding gives R409's level exactly)."""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import ndtr

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import long_past as L
S, F = L.M.M, L.F                                                               # run_vol_sale, run_four_books
OPT = {"BTC": 9.828 + 6 + 1.502, "ETH": 11.901 + 6 + 1.495}                     # R409's option costs, bp of the coin


def week(px, K, iv, band):
    """One straddle sold on one coin worth 1 at the start; gain before the hedge's cost and coins traded, both as shares of the first price."""
    x, n = px / px[0], len(px) - 1
    k, tau = K / px[0], (n - np.arange(n)) / 8760
    v = iv * tau ** 0.5
    delta = 2 * ndtr(np.log(x[:-1] / k) / v + v / 2) - 1
    premium = 2 * (ndtr(-np.log(k) / v[0] + v[0] / 2) - k * ndtr(-np.log(k) / v[0] - v[0] / 2)) - (1 - k)
    h, cash, q = 0.0, 0.0, 0.0
    for i in range(n):
        new = delta[i] if i == 0 or not band else min(max(h, delta[i] - band), delta[i] + band)
        q, h = q + abs(new - h) * x[i], new
        cash += h * (x[i + 1] - x[i])
    return premium - abs(x[-1] - k) + cash, q + abs(h) * x[-1]


r = L.r[L.r.entry_utc < "2026-09-20"]
P = {c: S.prices(c)[0] for c in OPT}
out = {}
for band in (0, 0.05, 0.1, 0.2):
    rows = []
    for x in r.itertuples():
        t = pd.Timestamp(x.entry_utc)
        a = (int(t.value // 10 ** 6) - S.T0) // S.HOUR
        m = int((t.normalize() + pd.Timedelta(days=7, hours=8) - t) / pd.Timedelta(hours=1))
        px = P[x.coin][a:a + m + 1]
        g, q = week(px, x.K, x.iv_mid / 100, band) if np.isfinite(px).all() else (np.nan, np.nan)
        rows.append((t.normalize() + pd.Timedelta(days=7), x.coin, 1e4 * g, q, 1e4 * x.r_0x))
    d = pd.DataFrame(rows, columns=["day", "coin", "gross", "q", "r409"]).dropna()
    if not band:
        print(f"check: {len(d)} sales, mean before costs {d.gross.mean():+.1f} bp a week here, {d.r409.mean():+.1f} in R409's file (funding in), link {d.gross.corr(d.r409):.3f}")
        hourly = d.gross
    d["gross"] = d.r409 + d.gross - hourly
    for lab, side in (("5 bp a side", {"BTC": 5.0, "ETH": 5.0}), ("Lighter", S.SIDE)):
        net = (d.gross - d.coin.map(OPT) - d.q * d.coin.map(side)).groupby(d.day).mean()
        out[band, lab] = net / 1e4
        print(f"  remade {'every hour' if not band else f'when off by {band:.2f}':18s} {lab:12s} {net.mean():+6.1f} bp of the coins a week (t {S.nw(net.to_numpy()):+.2f}), deviation {net.std():.0f}, worst {net.min():.0f}; coins traded {d.q.mean():.1f}; by year " + " ".join(f"{y} {v.mean():+.0f}" for y, v in net.groupby(net.index.year)))
print("the four together at R599's shares")
b = L.b["2021-04-09":"2026-09-18"]
L.hard("no sale at all: all weeks", b.assign(sale=0.0))
L.hard("no sale at all: week-end since its contracts, carry x2", b.assign(sale=0.0, weekend=L.real.reindex(b.index), carry=L.dear.reindex(b.index)))
for (band, lab), net in out.items():
    s = net.reindex(b.index)
    L.hard(f"{lab}, {band}: all weeks", b.assign(sale=s))
    L.hard(f"{lab}, {band}: week-end since its contracts, carry x2", b.assign(sale=s, weekend=L.real.reindex(b.index), carry=L.dear.reindex(b.index)))
