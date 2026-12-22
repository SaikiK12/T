"""Dead-leg and reused-ticker guard for lab.xfund (v1) books.

`lab/xfund.py` has the flaw of `lab/xfund_v2.py` that `lab/xfund_v3.py` fixes (docs/reviews/identity_guard_20261222.md).
`Book.exits` forces a pair out only when a leg's last traded day in the whole history it was given (`Daily.last_fresh`)
is past, so when a venue reuses a ticker the dead pair stays open across the untraded run. v1 then books each leg's
re-based close-to-close return (`Book.interval`), so the reused ticker's first print is booked in full; v1 has no
blowout exit, and its spread exit is only checked on days both legs trade (tests/test_xfund_v1_guard.py: -26 units
on the NUUSDT fixture). `lab/xfund.py` is a hashed input of frozen lanes (R275's twin, R507, R508, R509...), so it
stays as it is. `lab.xfund.replay` (R507/R508's runners, scripts/xfund_parity.py) uses the whole-file rule;
`lab.carrylane.Lane.tick` (the forward books R509, R520, R524...) passes its own `forced_fn` (3-day stale or not on the
venue's live list, carrylane.py:692-698), so the whole-file rule never decides there.

What this module adds, with v1's accounting otherwise unchanged (on data where no held leg misses a day and no leg's
price steps by a power of ten against the other, every function here equals v1 exactly):

1. `stale_forced(u)`: a `forced_fn` for `Book.exits`: v1's rule, or a leg untraded on `stale_days` consecutive days
   (the rule carrylane.py:695 applies; causal, it needs no knowledge of later days).
2. `identity_break(a, h, p, e)`: the check of the interval ending on day e. After a leg's gap ends on day e, the legs'
   close ratio on day e against its value on the last day both traded (since entry) must be within `gap_tol` (20%,
   v3's bar). Without a gap, a one-day step of the ratio within MULT_TOL of k ln 10 (k != 0) is a redenomination or a
   contract-multiplier change: no real move between two venues of one coin is a power of ten in a day.
3. `interval(u, book, d)`: `Book.interval` where a broken pair's reprinting leg is held flat (no return, no funding),
   the pair's price change is floored at zero, and the pair is marked to exit on day e (`identity`); the change v1
   would have booked is kept in `p.jump_pnl`.
4. `replay(u, book, w0)`: `lab.xfund.replay` with 1-3, for audits of historical v1 books.

A forward reader can call `breaks(u, book, d)` before it books day d -> d + 1 and report or drop what it returns.
Engineering only: no data, no decision.
"""
import math

import numpy as np
import pandas as pd

from lab import xfund as v1

STALE_DAYS = 3
GAP_TOL = 0.20                  # lab.xfund_v3.GAP_TOL (the blowout bar)
MULT_TOL = 0.15                 # lab.identity_guard.MULT_TOL
LN10 = math.log(10)


def stale(x, d, stale_days=STALE_DAYS):
    """True when Daily x did not trade on any of the stale_days days ending at day d."""
    return d >= stale_days - 1 and not bool(np.asarray(x.fresh[d - stale_days + 1: d + 1]).any())


def stale_forced(u, stale_days=STALE_DAYS, extra=None):
    """forced_fn(p, d) for lab.xfund.Book.exits: v1's whole-file rule, a stale leg, an identity break marked by
    `interval`, or `extra(p, d)`."""
    def fn(p, d):
        a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
        return bool(a.last_fresh < d or h.last_fresh < d or stale(a, d, stale_days) or stale(h, d, stale_days)
                    or getattr(p, "gap_break", -1) == d or (extra is not None and extra(p, d)))
    return fn


def pow10(step, tol=MULT_TOL):
    """k when step is within tol of k ln 10 for an integer k != 0, else 0."""
    if not math.isfinite(step):
        return 0
    k = int(round(step / LN10))
    return k if k and abs(step - k * LN10) < tol else 0


def _gap_end(x, e):
    return e >= 1 and bool(x.fresh[e]) and not bool(x.fresh[e - 1])


def _ratio(a, h, d):
    x = a.close[d] / h.close[d]
    return x if math.isfinite(x) and x > 0 else math.nan


def identity_break(a, h, p, e, gap_tol=GAP_TOL):
    """None, or (reason, log step of the legs' close ratio) for the interval ending on day e of position p."""
    if _gap_end(a, e) or _gap_end(h, e):
        j = next((k for k in range(e - 1, p.entry_day - 1, -1) if a.fresh[k] and h.fresh[k]), p.entry_day)
        r0, r1 = _ratio(a, h, j), _ratio(a, h, e)
        step = math.log(r1 / r0) if math.isfinite(r0) and math.isfinite(r1) else math.inf
        return ("gap", step) if abs(step) > math.log1p(gap_tol) else None
    r0, r1 = _ratio(a, h, e - 1), _ratio(a, h, e)
    step = math.log(r1 / r0) if math.isfinite(r0) and math.isfinite(r1) else 0.0
    return ("pow10", step) if pow10(step) else None


def breaks(u, book, d, gap_tol=GAP_TOL):
    """[(position, reason, step)] for the open pairs of `book` whose interval d -> d + 1 fails the identity check."""
    out = []
    for p in book.open:
        r = identity_break(u.series[p.coin][p.lo], u.series[p.coin][p.hi], p, d + 1, gap_tol)
        if r is not None:
            out.append((p, *r))
    return out


def interval(u, book, d, gap_tol=GAP_TOL):
    """(gross, funding, broken pairs) of book's open pairs over day d -> d + 1, per unit of one leg's notional."""
    gross = fund = 0.0
    broken = 0
    e = d + 1
    for p in book.open:
        a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
        ra, rh = a.ret(d), h.ret(d)
        fa, fh = a.fund_on(e), h.fund_on(e)
        brk = identity_break(a, h, p, e, gap_tol)
        if brk is not None:
            p.jump_pnl = getattr(p, "jump_pnl", 0.0) + (ra - rh)
            p.gap_break = e
            broken += 1
            if brk[0] == "gap":                 # the reprint belongs to another contract: no return, no funding
                if _gap_end(a, e):
                    ra, fa = 0.0, 0.0
                if _gap_end(h, e):
                    rh, fh = 0.0, 0.0
            elif abs(math.log1p(ra)) >= abs(math.log1p(rh)):    # the leg that stepped by the power of ten
                ra = 0.0                        # same contract in new units: its funding stays
            else:
                rh = 0.0
        price = ra - rh
        if brk is not None:
            price = min(price, 0.0)
        f = fh - fa
        gross += price + f
        fund += f
    return gross, fund, broken


def replay(u, book, w0, stale_days=STALE_DAYS, gap_tol=GAP_TOL):
    """lab.xfund.replay with the stale exit and the identity check: per day (gross, funding, legs, held, broken) and
    one row per trade with its exit reason ("dead", "stale", "identity", "spread" or None while open)."""
    rows, trades, idx = [], [], {}
    forced = stale_forced(u, stale_days)

    def reason(p, d, was_forced):
        if not was_forced:
            return "spread"
        if getattr(p, "gap_break", -1) == d:
            return "identity"
        a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
        return "dead" if a.last_fresh < d or h.last_fresh < d else "stale"

    for d in range(w0, u.nd - 1):
        legs = 0.0
        for p, was_forced in book.exits(u, d, forced):
            legs += 2.0
            trades[idx.pop(id(p))].update(exit_day=d, forced=was_forced, reason=reason(p, d, was_forced),
                                          jump_pnl=getattr(p, "jump_pnl", 0.0))
        for p in book.entries(u, d):
            legs += 2.0
            idx[id(p)] = len(trades)
            trades.append({"coin": u.keys[p.coin], "long": u.names[p.lo], "short": u.names[p.hi], "entry_day": d,
                           "exit_day": None, "spread_in": p.spread_in, "forced": False, "reason": None,
                           "jump_pnl": 0.0})
        g, f, n = interval(u, book, d, gap_tol)
        rows.append({"day": d, "gross": g, "funding": f, "legs": legs, "held": len(book.open), "broken": n})
    if rows:
        rows[-1]["legs"] += 2.0 * len(book.open)
    return pd.DataFrame(rows), trades
