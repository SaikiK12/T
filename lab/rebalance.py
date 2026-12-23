"""Margin transfers between the two accounts of the Kraken-long / Hyperliquid-short carry (CARRY_KHL): cash management
with a fixed plus proportional cost per transfer and a latency (REBALANCE, docs/reviews/rebalance_20261223.md).
Pure functions: no network, no order, no key.

Two accounts. Kraken holds a long of notional N (USD), Hyperliquid a short of N; each is one cross-margin account. A
price return r moves N r of equity from one account to the other; the total changes only by basis, funding and costs.
An account is liquidated when the adverse excursion x since the last close reaches its distance
    long  (Kraken):       x >= (e_K / N - mm_K) / (1 - mm_K)
    short (Hyperliquid):  x >= (e_H / N - mm_H) / (1 + mm_H)
(maintenance charged on the notional at the liquidation price, lab.liquidation.iso_liq_move). The state is one number,
Kraken's share of the total equity. A transfer moves it back toward the centre, the split that equalises the two
distances (`centre_split`, the point lab.margin.split finds by bisection).

Operations-research viewpoint (open copies read, docs/reviews/rebalance_20261223/facts.json):
- Miller and Orr (1966, QJE 80(3), p. 423, eq. 10-13): a balance that moves as a driftless random walk with variance
  sigma2 per day, a lower bound 0, a fixed cost F per transfer and a holding cost r per unit per day. Under a (0, z, h)
  policy (return to z when the balance hits 0 or h) the cost per day is F / E[T] + r E[balance], with
  E[T] = z (h - z) / sigma2 and E[balance] = (h + z) / 3; the optimum is z* = (3 F sigma2 / (4 r))^(1/3), h* = 3 z*.
- Control bands (d, D, U, u) for fixed plus proportional costs (Constantinides 1976; Harrison, Sellke and Taylor 1983;
  stated in Yamazaki, arXiv 1410.7490v4, p. 1): push up to D below d, down to U above u, do nothing inside (d, u).
- Here the holding cost is not interest: the total equity is fixed and both accounts hold it. A wider band costs
  liquidation risk instead, so the band is chosen numerically under a liquidation-rate constraint (scripts/rebalance_run.py).
"""
import math

from lab.liquidation import iso_liq_move


def baumol(transfer_cost, spend, rate):
    """Baumol (1952) square-root rule: the cash withdrawal size C* = sqrt(2 b T / i) for a known spend T per period,
    a cost b per withdrawal and an interest rate i per period."""
    return math.sqrt(2.0 * transfer_cost * spend / rate)


def exit_time(x, a, b, sigma2):
    """Mean time for a driftless Brownian motion (variance sigma2 per day), started at x, to leave (a, b)."""
    return (x - a) * (b - x) / sigma2


def band_cost(fixed, sigma2, rate, z, h):
    """Cost per day of the Miller-Orr (0, z, h) policy (renewal reward): fixed / E[T] + rate (h + z) / 3."""
    return fixed / exit_time(z, 0.0, h, sigma2) + rate * (h + z) / 3.0


def miller_orr(fixed, sigma2, rate):
    """Miller-Orr optimum: return point z* = (3 F sigma2 / (4 r))^(1/3) above the lower bound, upper bound h* = 3 z*."""
    z = (3.0 * fixed * sigma2 / (4.0 * rate)) ** (1.0 / 3.0)
    h = 3.0 * z
    return {"z": z, "h": h, "interval_days": exit_time(z, 0.0, h, sigma2), "mean_balance": (h + z) / 3.0,
            "cost_per_day": band_cost(fixed, sigma2, rate, z, h)}


def distance(equity, notional, mm, side):
    """Adverse move (fraction of price) that liquidates a one-leg account; side +1 long (Kraken), -1 short (HL)."""
    if notional <= 0:
        return math.inf
    return iso_liq_move(equity / notional, mm, side)


def centre_split(total, notional, mm_long, mm_short):
    """Equities (long account, short account) with equal liquidation distances:
    (e_L/N - mm_L)/(1 - mm_L) = (e_S/N - mm_S)/(1 + mm_S) and e_L + e_S = total (closed form)."""
    a, b = 1.0 - mm_long, 1.0 + mm_short
    x = (a * (total / notional - mm_short) + b * mm_long) / (a + b)
    return x * notional, total - x * notional


def transfer_cost(amount, fixed, prop):
    """Cost of one transfer of `amount` (any sign): fixed + prop * |amount|; nothing when nothing moves."""
    return 0.0 if amount == 0 else fixed + prop * abs(amount)


def replay(bars, notional, total, mm_long, mm_short, policy, fixed=0.0, prop=0.0, latency=0, min_transfer=0.0,
           liq_extra=0.0, neg_rate=0.0, eur_long=0.0, hours_per_bar=24.0):
    """Replay one transfer policy on a path of bars; return counts, money (units of `total`) and the closest calls.

    bars: sequence of (r_long, x_long, r_short, x_short): close-to-close returns of the long and short legs' prices and
      their adverse excursions inside the bar measured from the previous close (x_long = max(0, 1 - low / prev_close),
      x_short = max(0, high / prev_close - 1)).
    policy: {"kind": "calendar", "every": k}: every k bars move to the centre split;
            {"kind": "band", "s": s, "rho": rho, "every": k}: every k bars, if either distance is below s times the
              centre distance, move a fraction rho of the gap to the centre (rho = 1: all the way);
            {"kind": "none"}: never, except the forced re-split after a liquidation.
    A transfer leaves the source at the close of its bar and counts at the destination from bar t + 1 + latency; no
    new transfer starts while one is in flight. The source pays the amount plus the cost (fixed + prop |amount|); with
    rho = 1 the book lands on the centre split of the reduced total. The notional stays N (re-hedged each bar, the
    convention of scripts/tail_evt_run.py). A liquidated account loses everything it holds at the liquidation price
    (the move plus its maintenance) and the leg is re-opened at the close for liq_extra * N, then the book is re-split
    at once (one forced transfer) with the notional re-sized to the initial leverage N / total on what is left;
    loss_liq is the shortfall against the same bar without liquidation. neg_rate is
    Kraken's hourly charge on losses not backed by USD; eur_long is the USD value of the long account's non-USD
    collateral (0: all USDC, no charge)."""
    N = float(notional)
    lev = N / float(total)
    e_l, e_s = centre_split(total, N, mm_long, mm_short)
    flight = []                                   # (arrival bar, +1 to the long / -1 to the short, amount)
    kind, rho = policy["kind"], float(policy.get("rho", 1.0))
    every = int(policy.get("every", 1))
    out = {"transfers": 0, "forced": 0, "moved": 0.0, "cost": 0.0, "liq_long": 0, "liq_short": 0, "liq_bars": [],
           "loss_liq": 0.0, "charge": 0.0, "closest_long": 0.0, "closest_short": 0.0, "bars": 0, "ruined": None}

    def move(t, to_long, forced=False):
        nonlocal e_l, e_s
        amt = abs(to_long)
        if amt <= 0 or (not forced and amt < min_transfer):
            return
        c = transfer_cost(amt, fixed, prop)
        if rho >= 1.0 or forced:
            tl, ts = centre_split(e_l + e_s - c, N, mm_long, mm_short)
        elif to_long > 0:
            tl, ts = e_l + amt, e_s - amt - c
        else:
            tl, ts = e_l - amt - c, e_s + amt
        if latency <= 0 or forced:
            e_l, e_s = tl, ts
        elif tl > e_l:
            flight.append((t + 1 + latency, 1, tl - e_l))
            e_s = ts
        else:
            flight.append((t + 1 + latency, -1, ts - e_s))
            e_l = tl
        out["transfers"] += 1
        out["forced"] += int(forced)
        out["moved"] += amt
        out["cost"] += c

    for t, (rl, xl, rs, xs) in enumerate(bars):
        if flight:
            for arr, side, amt in [f for f in flight if f[0] <= t]:
                if side > 0:
                    e_l += amt
                else:
                    e_s += amt
            flight = [f for f in flight if f[0] > t]
        dl, ds = distance(e_l, N, mm_long, 1), distance(e_s, N, mm_short, -1)
        out["closest_long"] = max(out["closest_long"], xl / dl if dl > 0 else math.inf)
        out["closest_short"] = max(out["closest_short"], xs / ds if ds > 0 else math.inf)
        if neg_rate > 0 and eur_long > 0:
            out["charge"] += neg_rate * hours_per_bar * max(0.0, eur_long - e_l)
        liq_l, liq_s = xl >= dl, xs >= ds
        if liq_l or liq_s:
            counter = e_l + N * rl + e_s - N * rs
            e_l = 0.0 if liq_l else e_l + N * rl
            e_s = 0.0 if liq_s else e_s - N * rs
            reentry = N * liq_extra * (int(liq_l) + int(liq_s))
            out["loss_liq"] += counter - (e_l + e_s - reentry)
            out["liq_long"] += int(liq_l)
            out["liq_short"] += int(liq_s)
            out["liq_bars"].append(t)
            e_l, e_s = e_l + sum(a for a_, s_, a in flight if s_ > 0), e_s + sum(a for a_, s_, a in flight if s_ < 0)
            flight = []
            e_s -= reentry
            if e_l + e_s <= 0:
                out["ruined"] = t
                break
            N = lev * (e_l + e_s)
            tl, _ = centre_split(e_l + e_s, N, mm_long, mm_short)
            move(t, tl - e_l, forced=True)
        else:
            e_l += N * rl
            e_s -= N * rs
        out["bars"] += 1
        if kind == "none" or (t + 1) % every or flight:
            continue
        tl, _ = centre_split(e_l + e_s, N, mm_long, mm_short)
        if kind == "calendar":
            move(t, tl - e_l)
        elif kind == "band":
            dc = distance(tl, N, mm_long, 1)
            if min(distance(e_l, N, mm_long, 1), distance(e_s, N, mm_short, -1)) < policy["s"] * dc:
                move(t, rho * (tl - e_l))
    out["e_long"], out["e_short"] = e_l, e_s
    out["total_end"] = e_l + e_s + sum(a for _, _, a in flight)
    out["liq"] = out["liq_long"] + out["liq_short"]
    return out
