"""Kraken PF_ funding rebuilt from public order events: resting book, impact mid, minutely premium, hourly rate
(THINBOOK, R927, experiments/x_thinbook_v1). New lane module; R920's lab/krakenhist.py and R925's lab/thinhist.py are
used read-only.

Kraken's linear-perpetual specification (captures in data/kraken_hist_20261223/docs, read-only; instruments
endpoint captures in data/thin_book_20261223/docs):
- each minute of the funding hour a premium is recorded from the Impact Mid against the real-time index (60 values);
- the Impact Mid is the "median of the average entry price market-selling x and market-buying x contracts", x being
  the contract's `impactMidSize` (base units, instruments endpoint; "regularly updated");
- Average Premium = mean of the middle 30 of the 60 values; rate per hour = Average Premium / n, clamped to +-cap,
  with (n, cap) = (24, 0.25%) before 2026-06-02 and (8, 0.5%) after (R920; the instruments captures carry
  fundingRateCoefficient 24 and maxRelativeFundingRate 0.0025 to 2026-05-08, 8 and 0.005 live).

The public order stream (history/v3 market orders) carries OrderPlaced, OrderUpdated (old and new order; reasons
edited_by user, partial_fill, full_fill), OrderCancelled, OrderRejected and OrderEditRejected, each with the order's
side, limit price, remaining quantity, creation and last-update times. A book is rebuilt from the events of a window
after a warm-up: orders placed, updated, cancelled or edit-rejected in the window are known; orders untouched since
before the window are not. Engineering only: no data, no decision.
"""
from __future__ import annotations

import math

import numpy as np

RESTING = ("Post", "Limit")


def parse(el: dict):
    """One orders element -> (ts, kind, uid, side 'B'/'S', price, qty, order type, reason, last_update) or None."""
    ev = el.get("event") or {}
    if len(ev) != 1:
        return None
    (kind, body), = ev.items()
    if kind == "OrderUpdated":
        o = body.get("newOrder") or {}
    elif kind == "OrderEditRejected":
        o = body.get("oldOrder") or {}
    else:
        o = body.get("order") or {}
    uid = o.get("uid") or ""
    if not uid:
        return None
    d = (o.get("direction") or "?")[:1]
    side = "B" if d == "B" else ("S" if d == "S" else "?")
    try:
        px = float(o.get("limitPrice") or "nan")
        q = float(o.get("quantity") or "nan")
    except ValueError:
        return None
    return (int(el["timestamp"]), kind, uid, side, px, q, o.get("orderType") or "", body.get("reason") or "",
            int(o.get("lastUpdateTimestamp") or el["timestamp"]))


class Book:
    """Resting orders known from the event stream: uid -> [side, price, qty, last_update_ms]."""

    def __init__(self):
        self.o: dict[str, list] = {}

    def apply(self, ev) -> None:
        ts, kind, uid, side, px, q, ot, reason, lu = ev
        if kind == "OrderCancelled" or (kind == "OrderUpdated" and reason == "full_fill"):
            self.o.pop(uid, None)
            return
        if kind not in ("OrderPlaced", "OrderUpdated", "OrderEditRejected"):
            return
        ok = ot in RESTING and side in "BS" and q > 0 and px > 0 and math.isfinite(q) and math.isfinite(px)
        if kind == "OrderEditRejected":
            if ok and uid not in self.o:          # the rejected edit reveals an order resting since before
                self.o[uid] = [side, px, q, lu]
            return
        if ok:
            self.o[uid] = [side, px, q, ts]
        else:
            self.o.pop(uid, None)

    def uncross(self) -> int:
        """Drop the staler of the best bid and best ask while they cross (a missed fill or cancel); returns drops."""
        drops = 0
        while True:
            bids = [(v[1], v[3], k) for k, v in self.o.items() if v[0] == "B"]
            asks = [(v[1], v[3], k) for k, v in self.o.items() if v[0] == "S"]
            if not bids or not asks:
                return drops
            bb = max(bids, key=lambda x: (x[0], x[1]))
            ba = min(asks, key=lambda x: (x[0], -x[1]))
            if bb[0] < ba[0]:
                return drops
            self.o.pop(bb[2] if bb[1] <= ba[1] else ba[2])
            drops += 1

    def levels(self):
        """(bids best first, asks best first) as [(price, qty), ...], same-price orders summed."""
        b, a = {}, {}
        for side, px, q, _ in self.o.values():
            (b if side == "B" else a)[px] = (b if side == "B" else a).get(px, 0.0) + q
        return sorted(b.items(), key=lambda x: -x[0]), sorted(a.items(), key=lambda x: x[0])


def avg_fill(levels, size: float, partial: bool = False):
    """Average entry price of a market order of `size` base units walking `levels` (best first). None when the
    side holds less than `size` (or, with partial=True, the average of what it holds; None when empty)."""
    left, cost, got = size, 0.0, 0.0
    for px, q in levels:
        take = min(q, left)
        cost += take * px
        got += take
        left -= take
        if left <= 1e-12 * size:
            return cost / got
    if partial and got > 0:
        return cost / got
    return None


def impact_mid(bids, asks, size: float, partial: bool = False):
    """Kraken's Impact Mid: mean of the average sell price and average buy price of `size` (None if undefined).
    size 0 gives the plain mid."""
    if not bids or not asks:
        return None
    if size <= 0:
        return (bids[0][0] + asks[0][0]) / 2.0
    s, b = avg_fill(bids, size, partial), avg_fill(asks, size, partial)
    if s is None or b is None:
        return None
    return (s + b) / 2.0


def trimmed_mean(values) -> float:
    """Kraken's Average Premium: mean of the middle half of the values (the middle 30 of 60); NaN if none."""
    v = np.sort(np.asarray([x for x in values if x is not None and math.isfinite(x)], float))
    if not len(v):
        return float("nan")
    k = len(v) // 4
    return float(v[k:len(v) - k].mean())


def hourly_rate(premiums, n: float = 24.0, cap: float = 0.0025) -> float:
    """Relative rate per hour: clamp(trimmed mean of the minutely premiums / n, +-cap)."""
    p = trimmed_mean(premiums)
    return float(np.clip(p / n, -cap, cap)) if math.isfinite(p) else float("nan")


def replay(events, query_ms, size: float, partial: bool = False, warm_from_ms: int | None = None):
    """Replay parsed events (sorted by ts) and return, at each query time, (impact mid, best bid, best ask, orders,
    drops). Events before `warm_from_ms` are skipped (to test shorter warm-ups on the same pages)."""
    bk, out, i, n = Book(), [], 0, len(events)
    for t in query_ms:
        while i < n and events[i][0] < t:
            if warm_from_ms is None or events[i][0] >= warm_from_ms:
                bk.apply(events[i])
            i += 1
        drops = bk.uncross()
        bids, asks = bk.levels()
        im = impact_mid(bids, asks, size, partial)
        out.append((im, bids[0][0] if bids else None, asks[0][0] if asks else None, len(bk.o), drops))
    return out


def premium(im, index) -> float:
    """Relative premium of the impact mid over the index (NaN when either is missing)."""
    if im is None or index is None or not (index > 0):
        return float("nan")
    return im / index - 1.0


def bp_day(rate_per_hour):
    """Relative rate per hour -> bp per day (24 settlements)."""
    return np.asarray(rate_per_hour, float) * 24.0 * 1e4
