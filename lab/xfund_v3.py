"""Venue-neutral carry books, v3: lab.xfund_v2 with the reused-ticker fix of the Track A review.

`lab/xfund_v2.py` closes a pair when a leg stops trading only on the day after that leg's last traded day in the whole
file (`Daily.last_fresh`). When a venue reuses a ticker, that day moves years forward and the dead pair stays open
(docs/reviews/track_a_carry_campaign_20261221.md section 3): R600's L7 cells held NUUSDT long Binance, short Gate from
2022-02-14 across about 1,700 untraded days, and booked a 27-unit loss when Gate's reused `NU_USDT` (a Nu Holdings
stock perp) printed $14.67 against a $0.52 entry. `lab/xfund.py` and `lab/xfund_v2.py` are hashed inputs of frozen
lanes, so they stay as they are and the fix lives here.

v3 changes two things. On data where no held leg ever misses a day, v3 equals v2 exactly (tests/test_xfund_v3.py).

1. **Stale exit.** A pair exits (`stale`) on the day either leg completes `stale_days` consecutive untraded days
   (default 3). The rule is causal: it does not need to know that a contract will never trade again. v2's `dead`
   rule is kept, so v3 never holds a pair longer than v2 does.
2. **Identity after every gap.** On the first day a held leg trades again after one or more untraded days, the pair's
   identity is rechecked before that day's price change is booked. The legs' price ratio must be within `gap_tol`
   (default 20%, the blowout bar) of its value on the last day both legs traded, and the optional lane guard
   `identity_fn(position, day)` (for example the lane's return-correlation and price-ratio guard) must pass. On a
   failure the reprinting leg is held at its pre-gap value for that interval, with no funding: its print belongs to
   another contract, and a venue settles a delisted contract near its last price. The loss-only rule of an
   unobserved interval applies, and the pair exits that day (`identity`). The price change v2 would have booked is
   kept in `Position.jump_pnl`, so a reader can see what was not booked. Identity exits are reported apart, as
   blowouts are.

Runners that keep their own exit loop (scripts/run_a_wfcarry.py style) can call `exit_reason` and `interval_one`.
Engineering only: no data, no decision.
"""
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from lab import xfund_v2 as v2

DAY, H = v2.DAY, v2.H
BLOWOUT = v2.BLOWOUT
STALE_DAYS = 3
GAP_TOL = BLOWOUT

Daily = v2.Daily
load_daily = v2.load_daily
daily_prices = v2.daily_prices
daily_marks = v2.daily_marks
ratio_move = v2.ratio_move


def untraded_runs(fresh):
    """run[d] = the number of consecutive untraded days ending at day d (0 when the leg traded on day d)."""
    fresh = np.asarray(fresh, bool)
    idx = np.arange(len(fresh))
    last = np.maximum.accumulate(np.where(fresh, idx, -1))
    return idx - last


def untraded_run(x, d):
    """Consecutive untraded days of Daily x ending at day d (cached on x)."""
    run = getattr(x, "_v3_run", None)
    if run is None or len(run) != len(x.fresh):
        run = untraded_runs(x.fresh)
        x._v3_run = run
    return int(run[d])


def gap_end(x, e):
    """True when Daily x trades on day e after not trading on day e - 1."""
    return e >= 1 and bool(x.fresh[e]) and not bool(x.fresh[e - 1])


def last_joint(a, h, e, floor):
    """The last day in [floor, e) on which both legs traded, or None."""
    for j in range(e - 1, floor - 1, -1):
        if a.fresh[j] and h.fresh[j]:
            return j
    return None


@dataclass
class Position(v2.Position):
    gap_break: int = -1              # the day the identity check failed (the pair exits that day)
    jump_pnl: float = 0.0            # the price change v2 would have booked on the failed interval (not booked here)


def identity_ok(a, h, p, e, gap_tol=GAP_TOL, identity_fn=None):
    """Identity recheck on day e, when a leg's gap ends there: the legs' price ratio on day e against the ratio on the
    last day both traded (the entry ratio if none), then the optional lane guard."""
    j = last_joint(a, h, e, p.entry_day)
    ra = (a.val[j] / h.val[j]) if j is not None else (p.pl_e / p.ph_e)
    rb = a.val[e] / h.val[e]
    x = rb / ra if math.isfinite(ra) and ra > 0 else math.nan
    if not (math.isfinite(x) and x > 0) or abs(math.log(x)) > math.log1p(gap_tol):
        return False
    return identity_fn(p, e) if identity_fn is not None else True


def exit_reason(a, h, p, d, stale_days=STALE_DAYS, blowout=BLOWOUT, forced=None):
    """The daily exit checks on day d, in order: identity (set by interval_one on day d), dead (v2's rule, or
    `forced` when given), stale, blowout. Returns the reason or None; the spread exit is the caller's."""
    if getattr(p, "gap_break", -1) == d:
        return "identity"
    if forced if forced is not None else (a.last_fresh < d or h.last_fresh < d):
        return "dead"
    if untraded_run(a, d) >= stale_days or untraded_run(h, d) >= stale_days:
        return "stale"
    if ratio_move(a, h, p, d) > math.log1p(blowout):
        return "blowout"
    return None


def interval_one(a, h, p, d, gap_tol=GAP_TOL, identity_fn=None):
    """(gross, funding, unobserved) of one position over day d -> d + 1, per unit of one leg's entry notional:
    lab.xfund_v2.Book.interval plus the identity recheck on day d + 1 when a leg's gap ends there."""
    e = d + 1
    ql, qh = 1.0 / p.pl_e, 1.0 / p.ph_e
    va1, vh1 = a.val[e], h.val[e]
    fa, fh = a.fund_on(e), h.fund_on(e)
    broke = False
    if (gap_end(a, e) or gap_end(h, e)) and not identity_ok(a, h, p, e, gap_tol, identity_fn):
        broke = True
        jump = ql * (va1 - a.val[d]) - qh * (vh1 - h.val[d])
        p.jump_pnl = getattr(p, "jump_pnl", 0.0) + (jump if math.isfinite(jump) else 0.0)
        p.gap_break = e                          # a lab.xfund_v2.Position takes the two attributes too
        if gap_end(a, e):
            va1, fa = a.val[d], 0.0
        if gap_end(h, e):
            vh1, fh = h.val[d], 0.0
    price = ql * (va1 - a.val[d]) - qh * (vh1 - h.val[d])
    if not math.isfinite(price):
        price = 0.0
    unobserved = 0
    if broke or not (a.fresh[e] and h.fresh[e]):
        price = min(price, 0.0)
        p.unobserved += 1
        unobserved = 1
    f = qh * h.val[d] * fh - ql * a.val[d] * fa
    f = f if math.isfinite(f) else 0.0
    p.price_pnl += price
    p.funding_pnl += f
    return price + f, f, unobserved


@dataclass
class Book(v2.Book):
    stale_days: int = STALE_DAYS
    gap_tol: float = GAP_TOL
    identity_fn: object = None

    def exits(self, u, d, forced_fn=None):
        """Exit decisions on day d: [(position, reason)], reason in {"identity", "dead", "stale", "blowout",
        "spread"}."""
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            reason = exit_reason(a, h, p, d, self.stale_days, self.blowout,
                                 forced=forced_fn(p, d) if forced_fn else None)
            if reason is None and a.fresh[d] and h.fresh[d]:
                fa, fh = a.window(d, self.lookback), h.window(d, self.lookback)
                w = (fh - fa) * 365.0 / self.lookback if fa is not None and fh is not None else None
                if w is None or w < self.threshold / 2.0:
                    reason = "spread"
            (out.append((p, reason)) if reason else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        new = super().entries(u, d)
        out = [Position(p.coin, p.lo, p.hi, p.entry_day, p.spread_in, pl_e=p.pl_e, ph_e=p.ph_e) for p in new]
        self.open = self.open[: len(self.open) - len(new)] + out
        return out

    def interval(self, u, d):
        """(gross, funding, unobserved pairs) over day d -> d + 1, per unit of one leg's entry notional."""
        gross = fund = 0.0
        unobserved = 0
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            g, f, n = interval_one(a, h, p, d, self.gap_tol, self.identity_fn)
            gross += g
            fund += f
            unobserved += n
        return gross, fund, unobserved


def replay(u, book, w0):
    """Run a book over days [w0, nd - 1): per day (gross, funding, legs, held, unobserved) and one row per trade, as
    lab.xfund_v2.replay, with each trade's jump_pnl."""
    rows, trades, idx = [], [], {}

    def close(p, d, reason):
        trades[idx.pop(id(p))].update(exit_day=d, reason=reason, price_pnl=p.price_pnl, funding_pnl=p.funding_pnl,
                                      unobserved=p.unobserved, jump_pnl=p.jump_pnl)

    for d in range(w0, u.nd - 1):
        legs = 0.0
        for p, reason in book.exits(u, d):
            legs += 2.0
            close(p, d, reason)
        for p in book.entries(u, d):
            legs += 2.0
            idx[id(p)] = len(trades)
            trades.append({"coin": u.keys[p.coin], "long": u.names[p.lo], "short": u.names[p.hi], "entry_day": d,
                           "exit_day": None, "spread_in": p.spread_in, "reason": None})
        g, f, n_unobs = book.interval(u, d)
        rows.append({"day": d, "gross": g, "funding": f, "legs": legs, "held": len(book.open),
                     "unobserved": n_unobs})
    if rows:
        rows[-1]["legs"] += 2.0 * len(book.open)
        for p in list(book.open):
            close(p, u.nd - 1, "end")
    return pd.DataFrame(rows), trades


def window_start(u, vset, l):
    return v2.window_start(u, vset, l)


def net(rows, slots, cost):
    return v2.net(rows, slots, cost)
