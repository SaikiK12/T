"""x_eueu_v1 (R924): pure functions of the EU-EU carry lane (Kraken against Bitstamp, Kraken against One Trading).

A lane module (UNIT_RULES section 3: new helpers go in a new module, never appended to a shared one). Money formulas,
the frozen T3 rule and the T2 tail helpers; tests/test_x_eueu.py holds a hand-computed case for each.

Units
- Funding: bp/day of notional (1e4 x the sum of the day's settlements, lab.xfund.daily_funding).
- Book net: R275's rule (lab.xfund_v3), net = (gross - cost x legs) / (2 K) per unit of capital at 1x, cost per
  leg-side in bp (lab.xfund.net); bp/day of capital.
- Tail: annual returns per unit of the stake from allocator v3's scenario matrix (scripts/allocate.py, called
  read-only by scripts/run_x_eueu.py); losses are positive fractions of the stake.
"""
from __future__ import annotations

import math

import numpy as np

from . import xfund
from .stats import newey_west_t

K_SLOTS = 3                      # PREREG: R275's K20 scaled to the small universes, max(3, round(20 n / 111)) = 3
TAKER_BP = {"kraken": 5.0, "bitstamp": 1.5, "onetrading": 20.0, "hyperliquid": 4.5}
COSTS_BP = {"1x": 7.0, "2x": 14.0, "3x": 21.0}
CASH_BP = 1.13                   # 3-month T-bill, bp/day (docs/reviews/yields_20261203.md:8)
T_PASS = 2.0                     # T3: NW t of (2x net - cash) >= 2
MIN_COVER_DAYS = 150             # T3: fewer covered days than this in the 188-day window -> INCONCLUSIVE


def fee_bp(a, b):
    """Venue taker fees per leg-side of a two-venue book (fees only, no impact): the mean of the two venues' takers."""
    return (TAKER_BP[a] + TAKER_BP[b]) / 2.0


def net_bp(gross, legs, k, cost_bp):
    """Daily net in bp/day of capital at 1x: (gross - cost x legs) / (2 K), gross a fraction of one slot's notional."""
    g, n = np.asarray(gross, float), np.asarray(legs, float)
    return (g - cost_bp / 1e4 * n) / (2.0 * k) * 1e4


def excess_t(x, hurdle=CASH_BP, lag=10):
    """(days, mean, NW t of mean(x) - hurdle) for a daily series x (bp/day); calendar-lag Newey-West (lab.stats)."""
    x = np.asarray(x, float)
    n, mu, t = newey_west_t(x - hurdle, lag)
    return n, mu + hurdle if np.isfinite(mu) else float("nan"), t


def share_kept(pair_mean, khl_mean):
    """Share of CARRY_KHL's net (same coins, same days) a pair keeps; NaN unless CARRY_KHL's net is positive."""
    if not (np.isfinite(pair_mean) and np.isfinite(khl_mean)) or khl_mean <= 0:
        return float("nan")
    return float(pair_mean / khl_mean)


def pick_pair(net2x):
    """T3's pair, frozen: the higher gate-0 2x net (14 bp per leg-side, bp/day of capital); a tie or a NaN goes to
    Kraken-Bitstamp (the lower fees)."""
    kb, kot = net2x.get("kraken_bitstamp", float("nan")), net2x.get("kraken_onetrading", float("nan"))
    if np.isfinite(kot) and (not np.isfinite(kb) or kot > kb):
        return "kraken_onetrading"
    return "kraken_bitstamp"


def decide_t3(mean_2x, t_excess, cover_days, min_cover=MIN_COVER_DAYS):
    """T3's frozen verdict: PASS if the 2x net beats cash (1.13 bp/day) with NW t of the excess >= 2; FAIL otherwise;
    INCONCLUSIVE when fewer than `min_cover` window days have a coin with both legs' full funding day."""
    if cover_days < min_cover:
        return "INCONCLUSIVE"
    if np.isfinite(mean_2x) and np.isfinite(t_excess) and mean_2x > CASH_BP and t_excess >= T_PASS:
        return "PASS"
    return "FAIL"


def cover_days(full, w0, nd):
    """Days d in [w0 + 1, nd - 1] (the scored intervals' end days) on which at least one coin has both legs' full
    funding day; `full` is a coins x days boolean array."""
    f = np.asarray(full, bool)
    if f.size == 0:
        return 0
    any_day = f.any(axis=0)
    return int(any_day[w0 + 1:nd].sum())


# ---------------------------------------------------------------- T2, the tail (allocator v3 read-only)
def loss_at(R0, w, stake, ladder, eb):
    """Annual loss fractions of a stake with weight w on the sleeve column R0 (allocator v3's EUR after-tax returns)
    and the rest in the French cash ladder, exactly as scripts/allocate.py summarize_v2 computes them."""
    left = (1.0 - w) * stake
    r_left = eb.cash_ladder(left, ladder)[0] if left > 0 else 0.0
    return -(np.asarray(R0, float) * w + (1.0 - w) * r_left)


def quantile_loss(R0, w, stake, ladder, eb, q):
    return float(np.quantile(loss_at(R0, w, stake, ladder, eb), q))


def weight_at_limit(R0, stake, ladder, eb, limit, q=0.99, w_max=1.0, tol=1e-4):
    """The largest weight in [0, w_max] whose q-quantile loss stays at or under `limit` (bisection; the quantile
    loss rises with w on these sleeves). w_max when even w_max stays under the limit."""
    if quantile_loss(R0, w_max, stake, ladder, eb, q) <= limit:
        return float(w_max)
    lo, hi = 0.0, float(w_max)
    if quantile_loss(R0, lo, stake, ladder, eb, q) > limit:
        return 0.0
    while hi - lo > tol:
        mid = (lo + hi) / 2.0
        if quantile_loss(R0, mid, stake, ladder, eb, q) <= limit:
            lo = mid
        else:
            hi = mid
    return float(lo)


def eu_shocks(shocks, Shock, carry_id, second_leg, dummy=False):
    """Allocator v3's shock list with CARRY_KHL's Hyperliquid leg moved to a second regulated venue.

    second_leg = ((events, venue_years), severities): the class input of the venue replacing Hyperliquid. The
    Hyperliquid failure keeps hitting every other book (VAULT_HLP); its hit on the carry is removed; a new shock
    'eu_leg_failure' hits the carry's half on the second venue (capital share 0.5, as Hyperliquid's did). The new
    shock is appended last, so the draws of every earlier shock stay the same. dummy=True appends the same shock with
    no hit (the baseline with the same random stream)."""
    (ev, yrs), sev = second_leg
    out = []
    for sh in shocks:
        if sh.name == "hyperliquid_failure" and not dummy:
            hits = {k: v for k, v in sh.hits.items() if k != carry_id}
            sh = Shock(sh.name, sh.events, sh.exposure_years, list(sh.severities), hits, sh.rate)
        out.append(sh)
    out.append(Shock("eu_leg_failure", ev, yrs, list(sev), {} if dummy else {carry_id: 0.5}, None))
    return out


def jeffreys_rate(events, venue_years):
    """Mean of the allocator's Gamma(events + 0.5, venue-years) hazard posterior, per year."""
    return (events + 0.5) / venue_years


def p_loss_event(events, venue_years, severities, horizon_years=1.0):
    """Probability that a venue failure with a loss > 0 lands in one year at the posterior-mean rate (a check on the
    simulated tail): 1 - exp(-rate x horizon x share of severities > 0)."""
    s = np.asarray(severities, float)
    return 1.0 - math.exp(-jeffreys_rate(events, venue_years) * horizon_years * float((s > 0).mean()))


def daily_axis(t0, end):
    """Day axis [t0, end] in ms (end = the last day instant, included): (nd, days as datetime64)."""
    nd = (end - t0) // xfund.DAY + 1
    return nd, (np.asarray(t0 + np.arange(nd) * xfund.DAY, "int64")).astype("datetime64[ms]")
