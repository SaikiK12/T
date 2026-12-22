"""CB1: when a coin's perps on two venues part, does buying the cheaper and selling the dearer an hour later pay?
Registered in docs/reviews/open_questions.md (CB1) before any run on data. Hourly closes, 2021-01-01 to 2026-09-30.

- Basis x[t] = log(A[t] / B[t]) minus its median over the 168 hours before t (units, lasting premiums).
- Signal at the close of hour t: |x[t]| >= TH, both venues traded in that hour, A's dollar volume of the hour >= 1 m$,
  B's volume at or above its median over the 168 hours before; the 168-hour median of |x| under TH / 4 (the two prices
  normally agree, so the parting is an event, not a unit error or a dead book).
- Entry at the close of t + 1 whatever x is there (never at the price that made the signal). Exit at the close after the
  first hour whose |x| is at most 20 bp, else after 24 hours. x keeps the median of the signal hour.
- P&L of 1 unit a leg, fixed quantity: short the dearer, long the cheaper. Costs 7 / 14 / 21 bp a leg-side, four of
  them. Funding is left out (at most three settlements; the dearer side is short and mostly receives).
- One position a coin; at most SLOTS at a time, widest first. A leg without a trade in the entry hour is skipped; one
  that stops trading is marked at its last close.
- Statistics: mean per trade with standard errors clustered by UTC day of entry; by year; without the best day.

usage: python scripts/measure_crash_basis.py A B [TH_BP ...]     (A, B in binance, gate, deribit)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.events import clustered_t  # noqa: E402

DIRS = {"binance": ("klines_1h", "volume"), "gate": ("gate_hist/open/candlesticks_1h", "vol_contracts"),
        "deribit": ("deribit_perps/prices_1h", "volume")}
SYMBOLS = ROOT / "experiments/carry_band_v1/symbols.csv"
H, START, END = 3_600_000, 1609459200000, 1790812800000
LOOK, BACK, HOLD, SLOTS, COSTS = 168, 20e-4, 24, 10, (7e-4, 14e-4, 21e-4)


def load(venue, sym):
    """(close, volume, dollar volume or None) on the hourly grid of bar ends, NaN close where nothing traded."""
    folder, vol = DIRS[venue]
    f = ROOT / "data" / folder / f"{sym}.parquet"
    if not sym or not f.exists():
        return None
    d = pd.read_parquet(f)
    d = d[(d.t >= START) & (d.t < END)]
    n = (END - START) // H
    i = ((d.t.to_numpy() - START) // H).astype(int)
    c, v = np.full(n, np.nan), np.zeros(n)
    ok = d[vol].to_numpy(float) > 0
    c[i[ok]], v[i[ok]] = d.close.to_numpy(float)[ok], d[vol].to_numpy(float)[ok]
    usd = None
    if "quote_volume" in d:
        usd = np.zeros(n)
        usd[i] = d.quote_volume.to_numpy(float)
    return c, v, usd


def prior_median(x, look=LOOK, need=LOOK // 2):
    return pd.Series(x).rolling(look, min_periods=need).median().shift(1).to_numpy()


def signals(a, b, th):
    """(hours of a signal, x at each hour, the raw log basis, its prior median)."""
    (ca, va, ua), (cb, vb, ub) = a, b
    raw = np.log(ca) - np.log(cb)
    med = prior_median(raw)
    x = raw - med
    usual = prior_median(np.abs(x))
    usd = ua if ua is not None else ub
    liquid = (usd >= 1e6) if usd is not None else np.ones(len(x), bool)
    other = vb if ua is not None else va
    with np.errstate(invalid="ignore"):
        s = (np.abs(x) >= th) & liquid & (other >= prior_median(other)) & (usual < th / 4)
    return np.flatnonzero(s), x, raw, med


def trade(ca, cb, raw, med, t, sign, n):
    """(exit hour, gross) of the position opened at t + 1 on the signal of hour t, or None when it cannot open."""
    e = t + 1
    if e + 1 >= n or not np.isfinite(ca[e]) or not np.isfinite(cb[e]):
        return None
    q = min(e + HOLD, n - 1)
    for k in range(e, q):
        if np.isfinite(raw[k]) and abs(raw[k] - med[t]) <= BACK:
            q = k + 1
            break
    fa, fb = ca[e:q + 1], cb[e:q + 1]
    pa, pb = fa[np.isfinite(fa)][-1], fb[np.isfinite(fb)][-1]
    return q, sign * (-(pa / ca[e] - 1) + (pb / cb[e] - 1))


def book(series, th):
    """Trades of the slot book over {coin: (a, b)}."""
    sig, data = [], {}
    for c, (a, b) in series.items():
        t, x, raw, med = signals(a, b, th)
        data[c] = (a[0], b[0], raw, med)
        sig += [(int(k), -abs(x[k]), c, float(np.sign(x[k]))) for k in t]
    sig.sort()
    open_until, out = {}, []
    for t, size, c, sign in sig:
        open_until = {k: q for k, q in open_until.items() if q > t + 1}
        if c in open_until or len(open_until) >= SLOTS:
            continue
        ca, cb, raw, med = data[c]
        r = trade(ca, cb, raw, med, t, sign, len(ca))
        if r is None:
            continue
        open_until[c] = r[0]
        out.append({"coin": c, "t": START + (t + 1) * H, "x_bp": -size * 1e4 * sign,
                    "x_entry_bp": (raw[t + 1] - med[t]) * sign * 1e4, "hours": r[0] - t - 1, "gross": r[1]})
    return pd.DataFrame(out, columns=["coin", "t", "x_bp", "x_entry_bp", "hours", "gross"])


def report(tr, th):
    n_days = (END - START) / 86_400_000
    if len(tr) < 3:
        return {"th_bp": th * 1e4, "trades": len(tr)}
    day = pd.to_datetime(tr.t, unit="ms").dt.floor("D")
    out = {"th_bp": round(th * 1e4), "trades": len(tr), "days": int(day.nunique()), "coins": int(tr.coin.nunique()),
           "gap_at_signal_bp": tr.x_bp.abs().median(), "gap_at_entry_bp": tr.x_entry_bp.median(),
           "hours": tr.hours.median(), "gross_bp": tr.gross.mean() * 1e4, "median_gross_bp": tr.gross.median() * 1e4}
    for k, c in zip(("1x", "2x", "3x"), COSTS):
        net = tr.gross - 4 * c
        _, mu, t = clustered_t(net.to_numpy(), day.to_numpy())
        out[f"net_{k}_bp"], out[f"t_{k}"] = mu * 1e4, t
    net = tr.gross - 4 * COSTS[1]
    by_day = net.groupby(day).sum()
    best = by_day.idxmax()
    out |= {"book_bp_day_2x": net.sum() * 1e4 / (2 * SLOTS) / n_days, "best_day": str(best.date()),
            "best_day_share": by_day.max() / by_day.sum(), "net_2x_without_best_day_bp": net[day != best].mean() * 1e4,
            "win_share_2x": (net > 0).mean(), "skew_2x": net.skew(), "worst_trade_bp": net.min() * 1e4,
            "by_year_2x": {int(y): [len(v), round(v.mean() * 1e4, 1)] for y, v in net.groupby(day.dt.year)}}
    return out


def main(argv):
    a, b = argv[:2]
    sym = pd.read_csv(SYMBOLS, dtype=str).fillna("")
    series = {}
    for r in sym.itertuples():
        x, y = load(a, getattr(r, a)), load(b, getattr(r, b))
        if x is not None and y is not None:
            series[r.key] = (x, y)
    print(f"{a}+{b}: {len(series)} coins")
    for th in [float(v) / 1e4 for v in argv[2:]] or (0.01, 0.02, 0.05):
        print(json.dumps(report(book(series, th), th), default=lambda v: round(float(v), 4)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
