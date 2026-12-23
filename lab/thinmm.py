"""Thin-book passive quoting on Kraken Futures, hedged on a deep venue (x_thinmm_v1, R865; M1227-M1229).

Minute-level replay of public tapes. Each minute t a bid at W_t(1 - k) and an ask at W_t(1 + k) rest on the Kraken
perp, W_t being the world mid (Binance USD-M 1m open, in USD). Fill evidence: Kraken taker prints strictly beyond the
quote within (t, t + 1m] (taker sells below a bid, taker buys above an ask); the filled size is capped by the size
printed beyond the quote, by the quote size q and by the net-inventory cap |inv| <= q. A quote is void (post-only,
it would have crossed) when an opposite taker print at or through it occurred in [t - 10m, t + 1m]. Each fill is
hedged at the next minute's world open plus a half-spread proxy; inventory nets FIFO against opposite fills and any
lot left after H minutes is unwound on both legs as a taker (Kraken: first print of the unwind's taker side at or
after the deadline; world: the next minute's open).

Money convention: a fill of notional u (USD) on side s (+1 = bid filled, long Kraken / short world; -1 = ask filled)
at price p, hedged at world mid h, books
    u * s * (h - p) / p                                   entry edge (the dislocation captured)
  - u * (maker_k + taker_h + half_h) / 1e4                Kraken maker fee, hedge taker fee, hedge half-spread
and, for each part v of the lot force-unwound at Kraken price pk and world mid w,
  + v * s * (pk - w) / p - v * (taker_k + taker_h + half_h) / 1e4.
Netted parts book nothing more: the opposite fill's own entry edge and fees carry them.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
import math

MIN_MS = 60_000


@dataclass(frozen=True)
class Costs:
    """Per-side costs in bp of notional at 1x."""
    maker_k: float = 2.0      # Kraken Futures maker, tier 1 (0.02%)
    taker_k: float = 5.0      # Kraken Futures taker, tier 1 (0.05%), paid at a forced unwind
    taker_h: float = 4.5      # hedge venue taker: Hyperliquid tier 0 (0.045%); Binance USD-M reference 5.0
    half_h: float = 3.0       # hedge half-spread + impact proxy: R510's measured 7.6 bp per HL leg-side minus 4.5 fee

    def scaled(self, m: float) -> "Costs":
        return Costs(m * self.maker_k, m * self.taker_k, m * self.taker_h, m * self.half_h)


@dataclass
class Fill:
    t: int                  # ms of the first qualifying print
    minute: int             # quote minute index (fill inside (minute, minute + 1])
    side: int               # +1 bid filled (long Kraken), -1 ask filled (short Kraken)
    price: float            # our quote
    usd: float              # filled notional
    hedge_mid: float        # world open of minute + 1
    netted: float = 0.0     # USD later closed by opposite fills
    unwinds: list = field(default_factory=list)   # (usd, kraken_px, world_mid, stale, delay_ms)
    marks: dict = field(default_factory=dict)     # tau minutes after the hedge minute -> world mid at minute + 1 + tau

    def entry_bp(self) -> float:
        return 1e4 * self.side * (self.hedge_mid - self.price) / self.price

    def net_usd(self, c: Costs) -> float:
        v = self.usd * (self.entry_bp() - c.maker_k - c.taker_h - c.half_h) / 1e4
        for u, pk, w, _stale, _d in self.unwinds:
            v += u * self.side * (pk - w) / self.price - u * (c.taker_k + c.taker_h + c.half_h) / 1e4
        return v

    def net_bp(self, c: Costs) -> float:
        return 1e4 * self.net_usd(c) / self.usd

    def markout_bp(self, tau: int):
        w = self.marks.get(tau)
        return None if w is None else 1e4 * self.side * (w - self.price) / self.price


def simulate(t0, world, prints, k_bp, q, h_min, quote_minutes, lookback_min=10, end_ms=None, taus=(1, 5, 30)):
    """Replay one coin-day.

    t0: ms of minute 0. world: list of world mids (USD), world[i] = open of minute i (None if missing), long enough
    to cover the unwinds (minute index may run past quote_minutes). prints: time-sorted list of (ts, price, usd, dir)
    with dir 'B' (taker buy) or 'S' (taker sell). quote_minutes: quotes rest in minutes 0..quote_minutes-1.
    end_ms: end of the tape's coverage (unwind search stops there). Returns the list of Fill.
    """
    k = k_bp / 1e4
    ts = [p[0] for p in prints]
    end_ms = end_ms if end_ms is not None else t0 + len(world) * MIN_MS
    fills, lots, inv = [], [], 0.0          # lots: [fill, remaining usd] FIFO
    nw = len(world)

    def wmid(i):
        return world[i] if 0 <= i < nw else None

    def unwind_due(now_ms):
        nonlocal inv
        keep = []
        for lot in lots:
            f, rem = lot
            due = f.t + h_min * MIN_MS
            if rem <= 1e-9 or due > now_ms:
                keep.append(lot)
                continue
            want = "S" if f.side > 0 else "B"          # closing a long sells into bids: a taker-sell print
            j = bisect_left(ts, due)
            hit = None
            while j < len(prints) and prints[j][0] < end_ms:
                if prints[j][3] == want:
                    hit = prints[j]
                    break
                j += 1
            stale = hit is None
            if stale:                                   # no print of that side before coverage ends: last print
                jj = bisect_right(ts, end_ms - 1) - 1
                hit = prints[jj] if jj >= 0 else (due, f.price, 0.0, want)
            mi = int((max(hit[0], due) - t0) // MIN_MS) + 1
            w = wmid(mi)
            if w is None:
                w = wmid(min(mi, nw - 1)) or f.hedge_mid
                stale = True
            f.unwinds.append((rem, hit[1], w, stale, max(hit[0] - due, 0)))
            inv -= f.side * rem
        lots[:] = keep

    def net_against(side, usd):
        """Close opposite lots FIFO with `usd` of a new fill; returns the usd left to open a new lot."""
        nonlocal inv
        left = usd
        for lot in lots:
            f, rem = lot
            if left <= 1e-9:
                break
            if f.side == side or rem <= 1e-9:
                continue
            x = min(rem, left)
            lot[1] -= x
            f.netted += x
            inv += side * x
            left -= x
        lots[:] = [l for l in lots if l[1] > 1e-9]
        return left

    for m in range(quote_minutes):
        tm = t0 + m * MIN_MS
        unwind_due(tm)
        w = wmid(m)
        hmid = wmid(m + 1)
        if w is None or hmid is None:
            continue
        bid, ask = w * (1 - k), w * (1 + k)
        lo = bisect_left(ts, tm - lookback_min * MIN_MS)
        a = bisect_right(ts, tm)                        # first print strictly after tm
        b = bisect_right(ts, tm + MIN_MS)               # prints in (tm, tm + 1m]
        bid_void = any(prints[j][3] == "B" and prints[j][1] <= bid for j in range(lo, b))
        ask_void = any(prints[j][3] == "S" and prints[j][1] >= ask for j in range(lo, b))
        ev = []
        if not bid_void:
            beyond = [prints[j] for j in range(a, b) if prints[j][3] == "S" and prints[j][1] < bid]
            if beyond:
                ev.append((beyond[0][0], +1, bid, sum(p[2] for p in beyond)))
        if not ask_void:
            beyond = [prints[j] for j in range(a, b) if prints[j][3] == "B" and prints[j][1] > ask]
            if beyond:
                ev.append((beyond[0][0], -1, ask, sum(p[2] for p in beyond)))
        for t_hit, side, px, printed in sorted(ev):
            room = q - side * inv                       # net inventory cap |inv| <= q
            usd = min(q, room, printed)
            if usd <= 1e-9:
                continue
            f = Fill(t=t_hit, minute=m, side=side, price=px, usd=usd, hedge_mid=hmid)
            f.marks = {tau: wmid(m + 1 + tau) for tau in taus if wmid(m + 1 + tau) is not None}
            left = net_against(side, usd)
            if left > 1e-9:
                lots.append([f, left])
                inv += side * left
            fills.append(f)
    unwind_due(10 ** 15)
    return fills


# ------------------------------------------------------------------------------------------------- inference
def clustered_mean(x, w, g):
    """Weighted mean of x with a cluster-robust (CR1) standard error, clusters g. Returns (mean, se, t, n_clusters)."""
    sw = sum(w)
    if sw <= 0:
        return float("nan"), float("nan"), float("nan"), 0
    mu = sum(xi * wi for xi, wi in zip(x, w)) / sw
    s = {}
    for xi, wi, gi in zip(x, w, g):
        s[gi] = s.get(gi, 0.0) + wi * (xi - mu)
    G = len(s)
    if G < 2:
        return mu, float("nan"), float("nan"), G
    var = G / (G - 1) * sum(v * v for v in s.values()) / sw ** 2
    se = math.sqrt(var)
    return mu, se, (mu / se if se > 0 else float("nan")), G


def clustered_diff(x, w, d, g):
    """Weighted OLS x = a + b d (d in {0, 1}) with CR1 day-clustered SE of b. Returns (b, se, t, n_clusters)."""
    import numpy as np
    x, w, d = (np.asarray(v, float) for v in (x, w, d))
    X = np.column_stack([np.ones_like(d), d])
    W = w[:, None]
    A = X.T @ (W * X)
    beta = np.linalg.solve(A, X.T @ (w * x))
    e = x - X @ beta
    Ai = np.linalg.inv(A)
    meat = np.zeros((2, 2))
    gs = {}
    for i, gi in enumerate(g):
        gs.setdefault(gi, []).append(i)
    for idx in gs.values():
        sc = (X[idx] * (w[idx] * e[idx])[:, None]).sum(0)
        meat += np.outer(sc, sc)
    G = len(gs)
    V = Ai @ meat @ Ai * G / max(G - 1, 1)
    se = float(math.sqrt(V[1, 1]))
    return float(beta[1]), se, float(beta[1] / se) if se > 0 else float("nan"), G


def holm(pvals, alpha=0.05):
    """Holm step-down: list of booleans (reject) in the input order."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    rej = [False] * len(pvals)
    m = len(pvals)
    for r, i in enumerate(order):
        if pvals[i] <= alpha / (m - r):
            rej[i] = True
        else:
            break
    return rej


def one_sided_p(t, df):
    from scipy import stats
    if not math.isfinite(t) or df < 1:
        return 1.0
    return float(stats.t.sf(t, df))


def mde(se, df, alpha_one_sided, power=0.8):
    """Minimum detectable mean for a one-sided t test: (t_{1-alpha} + t_{power}) * se."""
    from scipy import stats
    return float((stats.t.ppf(1 - alpha_one_sided, df) + stats.t.ppf(power, df)) * se)
