"""CEQ2 (docs/reviews/open_questions.md): which part of a Hyperliquid minus Kraken funding gap persists?

    G = F_H - F_K = clamp(r - P_H, -c, +c)  +  (P_H - F_K)  =  design part D + premium spread S      (exact, per 8 hours)

Hyperliquid pays (P_H + D) / 8 each hour, r = 0.01%, c = 0.05%; Kraken pays its own mean premium, no interest term.
Each coin-day: D and S summed over the hours, in bp a day. Features: their trailing 14-day means, known at the end of the
day; target: the next 14 days' mean G. Model A = the trailing mean of G; model B = the two parts apart. Walk-forward by
month on past targets only, first test month 2026-03. Reported: out-of-sample R2 of both, a 14-day-block interval of the
gain, the two coefficients over the whole window, by month, and without the coin that weighs most.

usage: python scripts/measure_gap_split.py          (only after R565's PREREG is frozen: same gaps, same window)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.measure_capped_funding import C, END, R, fit, pred  # noqa: E402

DAY, H, FIRST, MIN_HOURS = 86_400_000, 14, "2026-03", 20


def day_parts(hl, kr):
    """Daily D and S (bp a day) of one coin from hourly Hyperliquid (t, rate, premium) and Kraken (t, rate) records.
    An hour's payment is stamped at its end, so 00:00 belongs to the day before. A day needs 20 hours on both venues."""
    hl = hl[~((hl.rate == 0) & (hl.premium == 0)) & (hl.t < END)]
    kr = kr[kr.t < END]
    p = hl.premium.to_numpy(float)
    a = pd.DataFrame({"day": (hl.t.to_numpy() - 60_000) // DAY, "D": np.clip(R - p, -C, C) / 8e-4, "P": p / 8e-4})
    a = a.groupby("day").agg(D=("D", "sum"), P=("P", "sum"), n=("P", "size"))
    b = pd.DataFrame({"day": (kr.t.to_numpy() - 60_000) // DAY, "K": kr.rate.to_numpy(float) * 1e4})
    b = b.groupby("day").agg(K=("K", "sum"), m=("K", "size"))
    z = a.join(b, how="inner")
    z = z[(z.n >= MIN_HOURS) & (z.m >= MIN_HOURS)]
    return pd.DataFrame({"D": z.D, "S": z.P - z.K})


def features(z, coin):
    """Trailing and next 14-day means, on a full day grid (at least 12 days of 14)."""
    g = z.reindex(range(int(z.index.min()), int(z.index.max()) + 1))
    m = g.rolling(H, min_periods=12).mean()
    return pd.DataFrame({"coin": coin, "day": g.index, "D": m.D, "S": m.S, "G": m.D + m.S, "y": (m.D + m.S).shift(-H)}).dropna()


def walk(z, first=FIRST):
    z = z.assign(month=pd.to_datetime(z.day, unit="D").dt.to_period("M"))
    out = []
    for mo in sorted(m for m in z.month.unique() if m >= pd.Period(first)):
        tr, te = z[z.day + H < mo.start_time.value // (DAY * 10**6)], z[z.month == mo]
        if len(tr) < 100:
            continue
        a, b = fit(tr[["G"]].to_numpy(), tr.y.to_numpy()), fit(tr[["D", "S"]].to_numpy(), tr.y.to_numpy())
        out.append(te.assign(ea=(te.y - pred(a, te[["G"]].to_numpy())) ** 2,
                             eb=(te.y - pred(b, te[["D", "S"]].to_numpy())) ** 2, e0=(te.y - tr.y.mean()) ** 2))
    return pd.concat(out)


def block_ci(z, stat, n=2000, seed=2):
    """95% interval of stat over resampled 14-day blocks of calendar days."""
    rng, g = np.random.default_rng(seed), [x for _, x in z.groupby(z.day // H)]
    v = [stat(pd.concat([g[i] for i in rng.integers(0, len(g), len(g))])) for _ in range(n)]
    return np.quantile(v, [0.025, 0.975])


def main():
    sym = pd.read_csv(ROOT / "experiments/carry_band_v1/symbols.csv", dtype=str).fillna("")
    rows = []
    for s in sym.itertuples():
        a, b = ROOT / f"data/hyperliquid/funding/{s.hyperliquid}.parquet", ROOT / f"data/kraken_hist/open/funding/{s.kraken}.parquet"
        if s.hyperliquid and s.kraken and a.exists() and b.exists():
            z = day_parts(pd.read_parquet(a), pd.read_parquet(b))
            if len(z) >= 40:
                rows.append(features(z, s.key))
    z = pd.concat(rows, ignore_index=True)
    b = fit(z[["D", "S"]].to_numpy(), z.y.to_numpy())
    print(f"{len(z)} coin-days, {z.coin.nunique()} coins | trailing means: D {z.D.mean():.2f} (sd {z.D.std():.2f}), "
          f"S {z.S.mean():.2f} (sd {z.S.std():.2f}) bp a day")
    diff = lambda q: (lambda k: k[1] - k[2])(fit(q[["D", "S"]].to_numpy(), q.y.to_numpy()))  # noqa: E731
    lo, hi = block_ci(z, diff, 400)
    print(f"whole window: y = {b[0]:.2f} + {b[1]:.2f} D + {b[2]:.2f} S; D minus S {b[1] - b[2]:+.2f} (95% {lo:+.2f} to {hi:+.2f})")
    r = walk(z)
    gain = lambda q: (q.ea.sum() - q.eb.sum()) / q.e0.sum()  # noqa: E731
    lo, hi = block_ci(r[["day", "ea", "eb", "e0"]], gain)
    print(f"out of sample ({len(r)} coin-days, {r.day.nunique()} days): R2 single mean {1 - r.ea.sum() / r.e0.sum():.4f}, "
          f"split {1 - r.eb.sum() / r.e0.sum():.4f}, gain {gain(r):+.4f} (95% {lo:+.4f} to {hi:+.4f})")
    print("by month", {str(m): round(gain(q), 4) for m, q in r.groupby("month")})
    top = (r.ea - r.eb).groupby(r.coin).sum().abs().idxmax()
    print(f"without {top}: gain {gain(r[r.coin != top]):+.4f}")


if __name__ == "__main__":
    main()
