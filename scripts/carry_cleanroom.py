"""Clean-room funding cash for one carry pair-leg, rebuilt from raw settlements and daily prices (CARRYAUDIT, 2026-12-22).

Independent of lab/xfund*.py and lab/carrylane.py by design: nothing here imports them. tests/test_carry_cleanroom.py
checks the rules on hand-computed legs and, separately, compares the engines with this code.

Venue payment rules (lab/funding_math.py docstrings and docs/reviews/funding_math_20261222.md, table of section 1):
- **Stamp venues** (Hyperliquid hourly on oracle notional; Binance, Gate, OKX, Bybit, Bitget, KuCoin, MEXC, Lighter
  per their interval): a settlement stamped s is paid to the positions open at s. A position opened at the stamp does
  not collect it; one closed at the stamp does: `entry < s <= exit`. Stamps are floored to the hour first
  (Hyperliquid's carry a few ms after the hour). The rate is the fraction of notional paid at that settlement, so an
  interval change needs no scaling: a 1 h contract pays 24 small rates a day, an 8 h contract 3 larger ones.
- **Kraken PF_** (`kraken_payout`: contracts x absolute rate x time held, absolute = relative x index at calculation):
  the rate stamped s (computed over the hour before s) accrues continuously over [s, s + 1 h). A leg collects the share
  of that hour it was open.
- Sign: a positive rate is paid by longs. cash = -side x quantity x price(s) x rate x share held.

Quantity rules (the question the 2026-12-22 critic raised):
- `fixed_qty`: q = notional / price(entry), held to the exit. This is what a venue position is; its funding is paid on
  q x price at each settlement, i.e. on current notional.
- `fixed_notional`: re-based to `notional` at every 00:00 UTC (q = notional / price at that instant). This is the
  daily-rebalanced book that lab/xfund.py (R275's rule, R509/R510) books.

Prices at a settlement come from daily bars (t = day open): within day D, linear from the day's open to its close
(`interp`); at exactly 00:00 the price is the close of the bar that ends there. `start` uses the price at the 00:00 that
opens the engine interval holding the settlement, as lab/xfund_v2.py does; it exists only for parity checks.

Dead contracts: a leg collects nothing after `dead_ms` (the venue settles a delisted contract near its last price), and
its price P&L stops at the last price at or before `dead_ms`. `dead_after_gap` finds the first settlement gap of at least
`gap_h` hours inside a hold, the causal stand-in used by the audit.

Engineering and audit only: no decision. usage (smoke run on invented inputs): python scripts/carry_cleanroom.py
"""
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

DAY = 86_400_000
HOUR = 3_600_000
CONTINUOUS = {"kraken"}


@dataclass(frozen=True)
class Leg:
    venue: str
    side: int                      # +1 long, -1 short
    entry_ms: int
    exit_ms: int
    notional: float = 1.0
    qty_rule: str = "fixed_qty"    # or "fixed_notional"
    dead_ms: int | None = None


def _bars(bars):
    b = pd.DataFrame(bars)[["t", "open", "close"]].astype({"t": "int64"})
    b = b[np.isfinite(b.open) & np.isfinite(b.close) & (b.open > 0) & (b.close > 0)]
    return b.sort_values("t").drop_duplicates("t", keep="last").set_index("t")


def price_at(bars, t_ms, rule="interp"):
    """The leg's price at instant t_ms from daily bars (indexed by day open, ms), or NaN without a bar."""
    if rule == "start":
        t_ms = (t_ms - 1) // DAY * DAY            # the 00:00 that opens the interval (d, d + 1] holding t_ms
    day = t_ms // DAY * DAY
    if t_ms == day:                               # a day boundary: the close of the bar that ends there
        prev = day - DAY
        if prev in bars.index:
            return float(bars.at[prev, "close"])
        return float(bars.at[day, "open"]) if day in bars.index else math.nan
    if day not in bars.index:
        return math.nan
    o, c = float(bars.at[day, "open"]), float(bars.at[day, "close"])
    return o + (t_ms - day) / DAY * (c - o)


def held_share(venue, s, entry_ms, exit_ms):
    """Share of settlement s a leg open over (entry, exit] collects under its venue's rule."""
    if venue in CONTINUOUS:
        lo, hi = max(s, entry_ms), min(s + HOUR, exit_ms)
        return max(0, hi - lo) / HOUR
    return 1.0 if entry_ms < s <= exit_ms else 0.0


def dead_after_gap(settlements, entry_ms, exit_ms, gap_h=72):
    """The last settlement before the first gap of >= gap_h hours inside (entry, exit], else None."""
    t = np.sort(np.asarray(pd.DataFrame(settlements).t, np.int64) // HOUR * HOUR)
    t = t[(t > entry_ms - gap_h * HOUR) & (t <= exit_ms)]
    if len(t) == 0:
        return entry_ms
    gaps = np.flatnonzero(np.diff(t) >= gap_h * HOUR)
    if len(gaps):
        return int(t[gaps[0]])
    return int(t[-1]) if exit_ms - t[-1] >= gap_h * HOUR else None


def leg_cash(leg, settlements, bars, price_rule="interp"):
    """One row per settlement the leg touches: t (hour-floored stamp), rate, share, qty, price, cash."""
    b = _bars(bars)
    s = pd.DataFrame(settlements)[["t", "rate"]].copy()
    s["t"] = s.t.astype("int64") // HOUR * HOUR
    s = s[np.isfinite(s.rate)].sort_values("t").drop_duplicates("t", keep="last")
    s = s[(s.t > leg.entry_ms - HOUR) & (s.t <= leg.exit_ms)]
    if leg.dead_ms is not None:
        s = s[s.t <= leg.dead_ms]
    rows = []
    q_fixed = leg.notional / price_at(b, leg.entry_ms) if leg.qty_rule == "fixed_qty" else None
    for t, r in zip(s.t.to_numpy(), s.rate.to_numpy()):
        w = held_share(leg.venue, int(t), leg.entry_ms, leg.exit_ms)
        if w <= 0:
            continue
        p = price_at(b, int(t), price_rule)
        if leg.qty_rule == "fixed_qty":
            q = q_fixed
        elif leg.qty_rule == "fixed_notional":
            q = leg.notional / price_at(b, (int(t) - 1) // DAY * DAY)
        else:
            raise ValueError(leg.qty_rule)
        cash = -leg.side * q * p * r * w
        rows.append((int(t), float(r), w, q, p, cash if math.isfinite(cash) else 0.0))
    return pd.DataFrame(rows, columns=["t", "rate", "share", "qty", "price", "cash"])


def leg_price_pnl(leg, bars):
    """Price P&L of the leg over (entry, exit] (to dead_ms for a dead contract), per the quantity rule."""
    b = _bars(bars)
    end = min(leg.exit_ms, leg.dead_ms) if leg.dead_ms is not None else leg.exit_ms
    if leg.qty_rule == "fixed_qty":
        p0, p1 = price_at(b, leg.entry_ms), price_at(b, end)
        out = leg.side * leg.notional / p0 * (p1 - p0)
        return out if math.isfinite(out) else 0.0
    out, a = 0.0, leg.entry_ms
    while a < end:                                # re-based to `notional` at every 00:00
        z = min((a // DAY + 1) * DAY, end)
        p0, p1 = price_at(b, a), price_at(b, z)
        if math.isfinite(p0) and math.isfinite(p1) and p0 > 0:
            out += leg.side * leg.notional * (p1 / p0 - 1)
        a = z
    return out


def daily(rows, t0):
    """Cash per engine day: a settlement at s belongs to day ceil((s - t0) / DAY), the interval (d - 1, d]."""
    if len(rows) == 0:
        return pd.Series(dtype=float)
    d = (rows.t.to_numpy(np.int64) - t0 + DAY - 1) // DAY
    return pd.Series(rows.cash.to_numpy(), index=d).groupby(level=0).sum()


def _demo():
    t0 = 0
    bars = pd.DataFrame({"t": [0, DAY, 2 * DAY], "open": [100.0, 100.0, 200.0], "close": [100.0, 200.0, 200.0]})
    st = pd.DataFrame({"t": [DAY + k * HOUR for k in range(1, 49)], "rate": [1e-5] * 48})
    for rule in ("fixed_qty", "fixed_notional"):
        rows = leg_cash(Leg("hyperliquid", -1, DAY, 3 * DAY, qty_rule=rule), st, bars)
        print(rule, round(rows.cash.sum(), 10), daily(rows, t0).round(10).to_dict())


if __name__ == "__main__":
    _demo()
