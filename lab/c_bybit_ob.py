"""Bybit order-book archive (quote-saver.bycsi.com ob500 / ob200 `.data.zip`) to top of book.

Format (read from data/bybit_okx/bybit_ob500/SOLUSDT/2023-07-13_SOLUSDT_ob500.data.zip, 2026-12-21): one JSON object a
line, {"topic": "orderbook.N.SYM", "type": "snapshot" | "delta", "ts": <ms>, "data": {"s", "b": [[price, size]...],
"a": [[price, size]...], "u", "seq"}}. A snapshot replaces the whole book; a delta sets each listed level to its size,
and size 0 deletes the level (Bybit V5 orderbook docs). This module only rebuilds the best bid / ask and their sizes.

`top_of_book(lines)` returns one row per distinct message ts (the book after the last message with that ts), and
only when the touch (price or size) changed, so an as-of lookup "book after the last message with ts <= t" on the
output equals the same lookup on the full message stream. A crossed or one-sided book is kept with its values; the
caller treats bid >= ask or a NaN side as undefined.
"""
import io
import json
import zipfile

import numpy as np

COLS = ("ts", "bid", "bsz", "ask", "asz")


class _Side:
    __slots__ = ("lv", "best", "is_bid")

    def __init__(self, is_bid):
        self.lv = {}
        self.best = None
        self.is_bid = is_bid

    def reset(self, levels):
        self.lv = {}
        for p, s in levels:
            s = float(s)
            if s > 0:
                self.lv[float(p)] = s
        self._recompute()

    def _recompute(self):
        if not self.lv:
            self.best = None
        else:
            self.best = max(self.lv) if self.is_bid else min(self.lv)

    def apply(self, levels):
        lv = self.lv
        need = False
        best = self.best
        for p, s in levels:
            p = float(p)
            s = float(s)
            if s == 0.0:
                if lv.pop(p, None) is not None and p == best:
                    need = True
            else:
                lv[p] = s
                if best is None or (p > best if self.is_bid else p < best):
                    best = p      # better than every live level, so the touch is known again
                    need = False
        self.best = best
        if need:
            self._recompute()

    def touch(self):
        if self.best is None:
            return np.nan, np.nan
        return self.best, self.lv[self.best]


def top_of_book(lines, stats=None):
    """lines: iterable of str/bytes JSON lines. Returns dict of numpy arrays COLS (ts int64 ms)."""
    bids, asks = _Side(True), _Side(False)
    ts_o, b_o, bs_o, a_o, as_o = [], [], [], [], []
    n = n_snap = n_bad = 0
    started = False
    last = None
    for line in lines:
        if not line or not line.strip():
            continue
        try:
            m = json.loads(line)
        except ValueError:
            n_bad += 1
            continue
        n += 1
        d = m.get("data") or {}
        typ = m.get("type")
        if typ == "snapshot":
            n_snap += 1
            bids.reset(d.get("b", ()))
            asks.reset(d.get("a", ()))
            started = True
        elif typ == "delta":
            if not started:
                continue
            bids.apply(d.get("b", ()))
            asks.apply(d.get("a", ()))
        else:
            continue
        ts = int(m["ts"])
        b, bs = bids.touch()
        a, as_ = asks.touch()
        cur = (b, bs, a, as_)
        if ts_o and ts_o[-1] == ts:
            # same ts: the book after the last message with this ts wins
            b_o[-1], bs_o[-1], a_o[-1], as_o[-1] = cur
            last = cur
            continue
        if last is not None and _same(cur, last):
            continue
        ts_o.append(ts)
        b_o.append(b)
        bs_o.append(bs)
        a_o.append(a)
        as_o.append(as_)
        last = cur
    if stats is not None:
        stats.update(messages=n, snapshots=n_snap, bad_lines=n_bad, rows=len(ts_o))
    return {"ts": np.asarray(ts_o, dtype=np.int64), "bid": np.asarray(b_o, dtype=float),
            "bsz": np.asarray(bs_o, dtype=float), "ask": np.asarray(a_o, dtype=float),
            "asz": np.asarray(as_o, dtype=float)}


def _same(x, y):
    for u, v in zip(x, y):
        if u != v and not (u != u and v != v):  # NaN == NaN here
            return False
    return True


def read_zip(path, stats=None):
    """Top of book of one archive file (.data.zip with one member)."""
    with zipfile.ZipFile(path) as z:
        name = z.namelist()[0]
        with z.open(name) as f:
            return top_of_book(io.BufferedReader(f, 1 << 22), stats=stats)
