"""R702 c_zerofee_hedge_v1 implementation, called by the frozen runner scripts/c_run_zerofee.py as
run(CONFIG, files, out, prereg_sha=..., live_dir=...).

Written after the PREREG freeze (experiments/c_zerofee_hedge_v1/PREREG.md, sha a45fdf29...68cd2) and after the
recording ended, before any statistic; locked with `python scripts/c_run_zerofee.py lock-impl`. Every rule below is
the PREREG's; where the PREREG leaves a detail open the choice is stated here (search "READING:") and repeated in
FINDINGS.

Clock: integer nanoseconds of local receive time `r` (the recorder's time.time_ns()). A decision or outcome at time x
reads the last message with r <= x. The venue's own time `e` is never used.

Books:
- Binance USD-M bookTicker: best bid/ask per message (the hedge price and the basis reference).
- MEXC depth.full (20 levels): every push is a full top-20 snapshot; the touch is the first level with volume > 0.
- Lighter order_book: rebuilt per market from the `subscribed/order_book` snapshot and the `update/order_book` deltas
  (size 0 deletes a level). A state is undefined when it is crossed or locked (bid >= ask, PREREG pre-mortem 2 and the
  feature table), when one side is empty, or after a nonce-chain break (an update whose begin_nonce is not the
  previous message's nonce) until the next snapshot. A `connected` message (a new session) clears every book.

Fills (PREREG "Rule"): decisions every 10 s of local time; a buy at the best bid and a sell at the best ask,
1,000 USDT, live from tau + 0.25 s, rejected if it would cross then (post-only); cancelled at the first message s
showing the touch moved away, or at s = tau + 0.25 + 30 s; the cancel is effective at s + 0.25 s + the venue's cancel
delay (Lighter 0.3 s, MEXC 0); the first venue trade with r in [live start, cancel effective) strictly through the
limit (below a buy, above a sell, any aggressor) fills the whole order at its limit at t_f = that trade's r.

Outcomes (D = +1 buy, -1 sell; P the limit; bp):
- (a) unhedged, H in {5, 30, 120} s: gross = D * 1e4 * (M_venue(t_f + H) - P) / P;
- (b) hedged, L in {1, 2, 5} s: P_hedge = the Binance touch on the opposite side of the bookTicker state at t_f + L
  (a venue buy is hedged by a Binance sell at the bid; a venue sell by a buy at the ask); basis_ref = median over the
  1 s grid of (venue mid - Binance mid) on [t_f - 60 s, t_f); gross = D * 1e4 * ((P_hedge + basis_ref) - P) / P;
- net at cost multiple k = gross - k * fee - (k - 1) * 0.5 bp, fee = venue maker fee (+ 5.0 Binance taker if hedged).
Lighter maker 0; MEXC maker 6.0 (API, decided) with 0 as the diagnostic fee-0 column.

READING (the PREREG is silent or ambiguous on these; fixed before any statistic):
1. Cancel trigger (as R700 READING 1): "the touch has moved away" means the same-side best price is strictly better
   than the limit (a buy: best bid > P; a sell: best ask < P). The check reads the state at the live start (if it
   already shows the move, s = live start) and every later defined state before live + 30 s; undefined (crossed,
   desync) states are skipped. The order is not live before tau + 0.25 s, so no earlier cancel exists.
2. Rejection: at the live start the book state (last message r <= tau + 0.25 s) must be defined; a buy is rejected
   when that state's best ask <= P, a sell when its best bid >= P. An undefined state at the live start counts as
   "undefined_live" (not placed). Both occupy the cell until the live start.
3. Busy rule: per (venue, cell, symbol, side) a decision is skipped while the previous order is live (until its
   cancel is effective, or the live start when rejected/undefined) or its position is open (filled: until
   t_f + H unhedged, t_f + L hedged, the per-fill offset of the PREREG's realized-spread accounting).
4. Coverage: the needed streams of every cell of a venue are scripts/c_live_manifest.py NEEDED[venue] (Binance
   bookTicker and the venue's stream; the unhedged cells keep Binance so both cell types share one usable time).
   Decisions are on the 10 s grid with [tau - 60 s, tau] inside one connected interval of the needed streams' session
   intersection; a fill is excluded (counted) unless [tau - 60 s, t_f + h + 1 s] is inside that same interval, with h
   = H for an unhedged cell and L for a hedged cell (the PREREG's max(H, L) per cell).
5. Split: the 50% point of the usable seconds (every needed stream of both venues connected, c_live_manifest
   coverage) cuts every interval; a window must lie wholly in the discovery half (before the split) or the holdout
   half (at or after it), so no fill's window reads seconds of both halves. Phase 1 drops every message at or after
   the split before any computation.
6. Outcome states: the venue mid at t_f + H is undefined when the state is older than 10 s or undefined (crossed,
   desync, one side empty), and the fill is excluded (counted); the Binance state at t_f + L likewise (stale > 10 s).
   A basis grid point counts only when both mids are defined at it (the last message within 10 s, venue state
   defined); fewer than 30 of the 60 points (t_f - 60 s ... t_f - 1 s) exclude the fill.
7. Units: MEXC quotes PEPE_USDT per PEPE while Binance 1000PEPEUSDT is per 1000 PEPE, so a Binance price is divided
   by 1000 there (Lighter lists 1000PEPE in Binance's unit). Every other pair is 1:1.
8. Trades: Lighter `update/trade` messages only (the `subscribed/trade` history on subscribe is not live), both the
   `trades` and `liquidation_trades` lists, de-duplicated by trade_id; MEXC push.deal, every deal.
9. Hour clusters: the UTC hour of t_f. CR1: V = G / (G - 1) * sum_g (sum_{i in g} (x_i - m))^2 / n^2.
10. Verdict: INSUFFICIENT when usable hours < 4 or no cell has >= 40 discovery fills (after exclusions); PASS when a
    selected cell has >= 40 holdout fills, CR1 t >= 2.0 at 1x and mean net 2x > 0; BELOW_MAKER_COST when no PASS and
    a selected MEXC cell's holdout fee-0 mean (net 1x with the MEXC maker fee set to 0, the Binance taker fee kept
    in a hedged cell) is > 0 with fee-0 t >= 2.0; NULL otherwise. Phase 2 computes the holdout table for all 12
    cells (one read); only the selected cells decide, the rest are descriptive.
11. Diagnostics (not decided): the fee-0 MEXC column; the taker exit at H (the opposite venue touch at t_f + H,
    fees maker + taker: Lighter 0 + 0, MEXC 6 + 8); per symbol and core/thin group; counts of decisions, rejections,
    fills and exclusions; capacity (touch notional at tau against 1,000 USDT; MEXC contracts x contractSize from
    data/c_manifest/snap/mexc_detail.json, sha checked against docs/provenance/c_r702_universe.json); the markout
    decay of every filled entry (no busy rule) and the hedged leg's parts (instant edge against the basis-adjusted
    Binance mid at t_f, the Binance move over L, the Binance half-spread). The PREREG's secondary lead-lag curve is
    not computed here.

Results go to experiments/c_zerofee_hedge_v1/results/ (written only through the frozen runner). The Lighter book
quality counts run before the lock with `python scripts/c_impl_zerofee.py quality` (no price statistic) and are
repeated inside every run; `plumb` prints decision and fill counts only.
"""
import csv
import gzip
import hashlib
import importlib
import json
import math
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import c_lane_common as common  # noqa: E402
import c_live_manifest as manifest  # noqa: E402

NS = 1_000_000_000
STALE_NS = 10 * NS
LEAD_NS = 60 * NS
BASIS_POINTS = 60
BASIS_MIN = 30
STREAM = {"binance": "binance/bookTicker", "lighter": "lighter/book_ticker_trade", "mexc": "mexc/depth_deal"}
LOG = ROOT / "data" / "c_logs" / "r702_run.log"
MEXC_DETAIL = "data/c_manifest/snap/mexc_detail.json"
UNIVERSE = "docs/provenance/c_r702_universe.json"
DECAY_H = (0, 1, 2, 5, 10, 30, 60, 120)
FLAG_OK, FLAG_CROSSED, FLAG_DESYNC, FLAG_EMPTY = 0, 1, 2, 3


# ----------------------------------------------------------------------------------------------------------- names
def venue_symbols(symbols):
    """{venue: {venue name: (binance symbol, scale)}}; a Binance price / scale is in the venue's unit (READING 7)."""
    out = {"lighter": {}, "mexc": {}}
    for s in symbols:
        base = s[:-4]
        bare = base[4:] if base.startswith("1000") else base
        out["mexc"][f"{bare}_USDT"] = (s, 1000.0 if base.startswith("1000") else 1.0)
        out["lighter"][base] = (s, 1.0)
        if base != bare:
            out["lighter"][bare] = (s, 1000.0)   # only used if Lighter lists the bare name
    return out


# ----------------------------------------------------------------------------------------------------------- parsing
def _rd(path):
    """(r, message) per line of a recorder file; a cut last line is skipped."""
    with gzip.open(path, "rt") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            yield d["r"], d["m"]


def parse_binance(paths, r_max=None):
    acc = {}
    for p in paths:
        for r, m in _rd(p):
            if r_max is not None and r >= r_max:
                break
            d = m.get("data") if isinstance(m, dict) else None
            if not d or d.get("e") != "bookTicker":
                continue
            a = acc.setdefault(d["s"], ([], [], []))
            a[0].append(r)
            a[1].append(float(d["b"]))
            a[2].append(float(d["a"]))
    return {s: {"r": np.array(a[0], np.int64), "bid": np.array(a[1]), "ask": np.array(a[2])} for s, a in acc.items()}


def parse_mexc(paths, r_max=None):
    book, deal = {}, {}
    for p in paths:
        for r, m in _rd(p):
            if r_max is not None and r >= r_max:
                break
            if not isinstance(m, dict):
                continue
            ch = m.get("channel")
            if ch == "push.depth.full":
                d = m.get("data") or {}
                bb = next((x for x in d.get("bids") or [] if x[1] > 0), None)
                ba = next((x for x in d.get("asks") or [] if x[1] > 0), None)
                a = book.setdefault(m["symbol"], ([], [], [], [], []))
                a[0].append(r)
                a[1].append(float(bb[0]) if bb else math.nan)
                a[2].append(float(ba[0]) if ba else math.nan)
                a[3].append(float(bb[1]) if bb else 0.0)
                a[4].append(float(ba[1]) if ba else 0.0)
            elif ch == "push.deal":
                d = m.get("data")
                for x in (d if isinstance(d, list) else [d] if isinstance(d, dict) else []):
                    a = deal.setdefault(m["symbol"], ([], []))
                    a[0].append(r)
                    a[1].append(float(x["p"]))
    out = {}
    for s, a in book.items():
        bid, ask = np.array(a[1]), np.array(a[2])
        flag = np.where(np.isnan(bid) | np.isnan(ask), FLAG_EMPTY, np.where(bid >= ask, FLAG_CROSSED, FLAG_OK))
        out[s] = {"book": {"r": np.array(a[0], np.int64), "bid": bid, "ask": ask, "bsz": np.array(a[3]),
                           "asz": np.array(a[4]), "flag": flag.astype(np.int8)}}
    for s, a in deal.items():
        out.setdefault(s, {})["trades"] = {"r": np.array(a[0], np.int64), "px": np.array(a[1])}
    return out


class LighterBook:
    """One market's order book from a snapshot and deltas, with the best bid/ask kept incrementally."""

    def __init__(self, ob):
        self.bids = {float(x["price"]): float(x["size"]) for x in ob.get("bids") or [] if float(x["size"]) > 0}
        self.asks = {float(x["price"]): float(x["size"]) for x in ob.get("asks") or [] if float(x["size"]) > 0}
        self.bb = max(self.bids) if self.bids else math.nan
        self.ba = min(self.asks) if self.asks else math.nan
        self.nonce = ob.get("nonce")
        self.synced = True

    def update(self, ob):
        """Apply one update; returns False on a nonce-chain break (the book is then out of sync)."""
        ok = ob.get("begin_nonce") == self.nonce
        if not ok:
            self.synced = False
        self.nonce = ob.get("nonce")
        for x in ob.get("bids") or []:
            p, s = float(x["price"]), float(x["size"])
            if s > 0:
                self.bids[p] = s
                if not (p <= self.bb):
                    self.bb = p
            elif self.bids.pop(p, None) is not None and p == self.bb:
                self.bb = max(self.bids) if self.bids else math.nan
        for x in ob.get("asks") or []:
            p, s = float(x["price"]), float(x["size"])
            if s > 0:
                self.asks[p] = s
                if not (p >= self.ba):
                    self.ba = p
            elif self.asks.pop(p, None) is not None and p == self.ba:
                self.ba = min(self.asks) if self.asks else math.nan
        return ok

    def flag(self):
        if not self.synced:
            return FLAG_DESYNC
        if not (self.bb == self.bb and self.ba == self.ba):
            return FLAG_EMPTY
        return FLAG_CROSSED if self.bb >= self.ba else FLAG_OK


def parse_lighter(paths, r_max=None):
    """Per market symbol: book states (one per order_book message), live trades, ticker BBO (quality check only);
    and the quality counts."""
    names, books, st, tr, tk, seen = {}, {}, {}, {}, {}, set()
    q = {"snapshots": 0, "updates": 0, "nonce_breaks": 0, "states": 0, "crossed_states": 0, "empty_states": 0,
         "desync_states": 0, "trades": 0, "dup_trades": 0, "sessions": 0}
    for p in paths:
        for r, m in _rd(p):
            if r_max is not None and r >= r_max:
                break
            if not isinstance(m, dict):
                continue
            t = m.get("type", "")
            if t == "connected":
                books.clear()
                q["sessions"] += 1
                continue
            ch = m.get("channel", "")
            if ":" not in ch:
                continue
            kind, mid = ch.split(":", 1)
            if kind == "ticker":
                x = m.get("ticker") or {}
                if x.get("s"):
                    names[mid] = x["s"]
                if t == "update/ticker" and x.get("a") and x.get("b"):
                    a = tk.setdefault(mid, ([], [], [], []))
                    a[0].append(r)
                    a[1].append(int(m.get("nonce") or -1))
                    a[2].append(float(x["b"]["price"]))
                    a[3].append(float(x["a"]["price"]))
            elif kind == "order_book":
                ob = m.get("order_book") or {}
                if t == "subscribed/order_book":
                    books[mid] = LighterBook(ob)
                    q["snapshots"] += 1
                elif t == "update/order_book":
                    b = books.get(mid)
                    if b is None:
                        continue
                    q["updates"] += 1
                    if not b.update(ob):
                        q["nonce_breaks"] += 1
                else:
                    continue
                b = books[mid]
                f = b.flag()
                q["states"] += 1
                q["crossed_states"] += f == FLAG_CROSSED
                q["empty_states"] += f == FLAG_EMPTY
                q["desync_states"] += f == FLAG_DESYNC
                a = st.setdefault(mid, ([], [], [], [], [], [], []))
                a[0].append(r)
                a[1].append(b.bb)
                a[2].append(b.ba)
                a[3].append(b.bids.get(b.bb, 0.0))
                a[4].append(b.asks.get(b.ba, 0.0))
                a[5].append(f)
                a[6].append(int(b.nonce or -1))
            elif kind == "trade" and t == "update/trade":
                for x in (m.get("trades") or []) + (m.get("liquidation_trades") or []):
                    tid = x.get("trade_id")
                    if tid in seen:
                        q["dup_trades"] += 1
                        continue
                    seen.add(tid)
                    if x.get("market_symbol"):
                        names.setdefault(mid, x["market_symbol"])
                    a = tr.setdefault(mid, ([], []))
                    a[0].append(r)
                    a[1].append(float(x["price"]))
                    q["trades"] += 1
    out = {}
    for mid, a in st.items():
        out.setdefault(names.get(mid, f"id{mid}"), {})["book"] = {
            "r": np.array(a[0], np.int64), "bid": np.array(a[1]), "ask": np.array(a[2]), "bsz": np.array(a[3]),
            "asz": np.array(a[4]), "flag": np.array(a[5], np.int8), "nonce": np.array(a[6], np.int64)}
    for mid, a in tr.items():
        out.setdefault(names.get(mid, f"id{mid}"), {})["trades"] = {"r": np.array(a[0], np.int64),
                                                                    "px": np.array(a[1])}
    for mid, a in tk.items():
        out.setdefault(names.get(mid, f"id{mid}"), {})["ticker"] = {
            "r": np.array(a[0], np.int64), "nonce": np.array(a[1], np.int64), "bid": np.array(a[2]),
            "ask": np.array(a[3])}
    return out, q


def parse_task(task):
    venue, paths, r_max = task
    if venue == "binance":
        return venue, parse_binance(paths, r_max), None
    if venue == "mexc":
        return venue, parse_mexc(paths, r_max), None
    d, q = parse_lighter(paths, r_max)
    return venue, d, q


def _groups(files, live_dir):
    """Parse tasks: Binance bookTicker one file each; MEXC and Lighter one task per recorder pid (its hourly files in
    time order, so a Lighter book continues across the hour boundary)."""
    live_dir = Path(live_dir)
    by = {}
    for rel in files:
        p = ROOT / rel
        parts = Path(rel).parts
        if len(parts) < 5 or not rel.endswith(".gz"):
            continue
        venue, stream, day = parts[-4], parts[-3], parts[-2]
        hh, pid = parts[-1].split(".")[0].split("-")
        key = f"{venue}/{stream}"
        if key == STREAM["binance"]:
            by.setdefault(("binance", rel), []).append((day, hh, p))
        elif key == STREAM["mexc"]:
            by.setdefault(("mexc", pid), []).append((day, hh, p))
        elif key == STREAM["lighter"]:
            by.setdefault(("lighter", pid), []).append((day, hh, p))
    return [(k[0], [str(x[2]) for x in sorted(v)]) for k, v in sorted(by.items())]


def _cat(parts):
    """Concatenate per-group dicts of equal-length arrays and sort by r (stable)."""
    parts = [x for x in parts if x is not None and len(x["r"])]
    if not parts:
        return None
    out = {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}
    o = np.argsort(out["r"], kind="stable")
    return {k: v[o] for k, v in out.items()}


def load(files, live_dir, r_max=None, workers=6):
    """{binance: {sym: book}, lighter: {name: {book, trades, ticker}}, mexc: {...}}, lighter quality counts."""
    tasks = [(v, paths, r_max) for v, paths in _groups(files, live_dir)]
    me = importlib.import_module("c_impl_zerofee")
    res = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for x in ex.map(me.parse_task, tasks):
            res.append(x)
    data = {"binance": {}, "lighter": {}, "mexc": {}}
    acc = {"binance": {}, "lighter": {}, "mexc": {}}
    quality = {}
    for venue, d, q in res:
        for sym, x in d.items():
            if venue == "binance":
                acc[venue].setdefault(sym, {}).setdefault("book", []).append(x)
            else:
                for k, v in x.items():
                    acc[venue].setdefault(sym, {}).setdefault(k, []).append(v)
        if q:
            for k, v in q.items():
                quality[k] = quality.get(k, 0) + v
    for venue, by in acc.items():
        for sym, kinds in by.items():
            data[venue][sym] = {k: _cat(v) for k, v in kinds.items()}
    return data, quality


# ----------------------------------------------------------------------------------------------------------- coverage
def intervals(live_dir):
    """Usable intervals (ns) per maker venue (its NEEDED streams) and the 50% split of the all-stream usable time."""
    sess = manifest.sessions(live_dir)
    per = {}
    for v, need in manifest.NEEDED.items():
        iv = sess.get(need[0], [])
        for s in need[1:]:
            iv = manifest.intersect(iv, sess.get(s, []))
        per[v] = iv
    usable = sess.get(manifest.ALL_NEEDED[0], [])
    for s in manifest.ALL_NEEDED[1:]:
        usable = manifest.intersect(usable, sess.get(s, []))
    total = manifest.length(usable)
    half, acc, split = total / 2, 0.0, None
    for a, b in usable:
        if acc + (b - a) >= half:
            split = a + (half - acc)
            break
        acc += b - a
    return per, split, total


def half_intervals(iv, split, half):
    """The venue's intervals cut at the split (READING 5), in ns."""
    cut = [(-math.inf, split)] if half == "discovery" else [(split, math.inf)]
    return [(int(round(a * NS)), int(round(b * NS))) for a, b in manifest.intersect(iv, cut)]


def decision_grid(ivs_ns, every_s=10):
    """10 s grid times with [tau - 60 s, tau] inside an interval; returns (times, interval end) in ns."""
    ts, ends = [], []
    step = every_s * NS
    for a, b in ivs_ns:
        t = -(-(a + LEAD_NS) // step) * step
        while t < b:
            ts.append(t)
            ends.append(b)
            t += step
    return np.array(ts, np.int64), np.array(ends, np.int64)


# ----------------------------------------------------------------------------------------------------------- simulation
def state_at(bk, t, stale=STALE_NS):
    """Index of the last state with r <= t, or -1 when none, older than `stale`, or not FLAG_OK (vectorised)."""
    t = np.asarray(t, np.int64)
    j = np.searchsorted(bk["r"], t, side="right") - 1
    ok = j >= 0
    jj = np.where(ok, j, 0)
    ok &= (t - bk["r"][jj]) <= stale
    if "flag" in bk:
        ok &= bk["flag"][jj] == FLAG_OK
    return np.where(ok, j, -1)


def entries(book, trades, dts, side, cfg, venue):
    """Entry outcome for every decision time of one (venue, symbol, side).
    status: 0 no decision (book undefined at tau), 1 rejected at the live start, 2 placed, 3 undefined at the live
    start. Returns dict of arrays: status, P, ce (busy end when unfilled: cancel effective or the live start), tf
    (-1 none), touch quantity at tau."""
    n = len(dts)
    post = int(round(cfg["post_latency_s"] * NS))
    rest = int(round(cfg["max_rest_s"] * NS))
    cdel = int(round((cfg["cancel_latency_s"] + cfg["maker_venues"][venue]["cancel_delay_s"]) * NS))
    status = np.zeros(n, np.int8)
    P = np.full(n, np.nan)
    tq = np.full(n, np.nan)
    ce = np.full(n, -1, np.int64)
    tf = np.full(n, -1, np.int64)
    if book is None or n == 0:
        return {"status": status, "P": P, "ce": ce, "tf": tf, "tq": tq}
    br, flag = book["r"], book["flag"]
    same = book["bid"] if side > 0 else book["ask"]
    other = book["ask"] if side > 0 else book["bid"]
    qty = book["bsz"] if side > 0 else book["asz"]
    j_t = state_at(book, dts)
    j_l = state_at(book, dts + post)
    tr_r = trades["r"] if trades is not None else np.zeros(0, np.int64)
    tr_px = trades["px"] if trades is not None else np.zeros(0)
    for i in range(n):
        j = j_t[i]
        if j < 0:
            continue
        p = same[j]
        P[i] = p
        tq[i] = qty[j]
        live = dts[i] + post
        j0 = j_l[i]
        if j0 < 0:
            status[i] = 3
            ce[i] = live
            continue
        if side * (p - other[j0]) >= 0:   # a buy at P with ask <= P, a sell with bid >= P would cross
            status[i] = 1
            ce[i] = live
            continue
        status[i] = 2
        if side * (same[j0] - p) > 0:
            s = live
        else:
            k1 = j0 + 1
            k2 = np.searchsorted(br, live + rest, side="left")
            hit = np.flatnonzero((flag[k1:k2] == FLAG_OK) & (side * (same[k1:k2] - p) > 0))
            s = br[k1 + hit[0]] if hit.size else live + rest
        c = s + cdel
        ce[i] = c
        a1 = np.searchsorted(tr_r, live, side="left")
        a2 = np.searchsorted(tr_r, c, side="left")
        hit = np.flatnonzero(side * (p - tr_px[a1:a2]) > 0)
        if hit.size:
            tf[i] = tr_r[a1 + hit[0]]
    return {"status": status, "P": P, "ce": ce, "tf": tf, "tq": tq}


def busy_pass(dts, status, ce, tf, h_ns):
    """Indices of the decisions a cell acts on (READING 3), in time order."""
    busy = -1
    acted = []
    for i in range(len(dts)):
        if dts[i] < busy or status[i] == 0:
            continue
        acted.append(i)
        busy = tf[i] + h_ns if (status[i] == 2 and tf[i] >= 0) else ce[i]
    return np.array(acted, np.int64)


def mid_at(bk, t, scale=1.0):
    j = state_at(bk, t)
    jj = np.where(j >= 0, j, 0)
    m = (bk["bid"][jj] + bk["ask"][jj]) / 2.0 / scale
    return np.where(j >= 0, m, np.nan)


def basis_ref(vbook, bbook, tf, scale):
    """Median of (venue mid - Binance mid / scale) over t_f - k s, k = 1..60, both defined; NaN under 30 points."""
    tf = np.asarray(tf, np.int64)
    if tf.size == 0:
        return np.zeros(0)
    g = tf[:, None] - np.arange(1, BASIS_POINTS + 1, dtype=np.int64)[None, :] * NS
    d = mid_at(vbook, g.ravel()) - mid_at(bbook, g.ravel(), scale)
    d = d.reshape(g.shape)
    cnt = np.isfinite(d).sum(axis=1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # all-NaN rows: excluded below
        med = np.nanmedian(d, axis=1)
    return np.where(cnt >= BASIS_MIN, med, np.nan)


def hedge_price(bbook, t, D, scale):
    """Binance touch on the opposite side at t (a venue buy D=+1 sells at the bid), in venue units; NaN if stale."""
    j = state_at(bbook, t)
    jj = np.where(j >= 0, j, 0)
    px = np.where(D > 0, bbook["bid"][jj], bbook["ask"][jj]) / scale
    return np.where(j >= 0, px, np.nan)


def unhedged_gross(D, P, M):
    return D * 1e4 * (M - P) / P


def hedged_gross(D, P, P_hedge, basis):
    return D * 1e4 * ((P_hedge + basis) - P) / P


def cell_fee(venue, kind, cfg, maker_bp=None):
    mk = cfg["maker_venues"][venue]["maker_bp"] if maker_bp is None else maker_bp
    return mk + (cfg["hedge_venue"]["binance"]["taker_bp"] if kind == "hedged" else 0.0)


def net_bp(gross, fee, k, friction):
    return gross - k * fee - (k - 1) * friction


def cells(cfg):
    out = []
    for v in cfg["maker_venues"]:
        for H in cfg["unhedged_hold_s"]:
            out.append({"name": f"{v}_unhedged_H{H}", "venue": v, "kind": "unhedged", "h": H})
        for L in cfg["hedge_latency_s"]:
            out.append({"name": f"{v}_hedged_L{L}", "venue": v, "kind": "hedged", "h": L})
    return out


def simulate(data, ivs, cfg, half, contract):
    """Every cell's fills in one half. Returns {cell name: dict of arrays}, counts, decay rows, capacity rows."""
    cl = cells(cfg)
    vs = venue_symbols(cfg["symbols"])
    post = int(round(cfg["post_latency_s"] * NS))
    fills = {c["name"]: [] for c in cl}
    counts = {c["name"]: {"acted": 0, "rejected": 0, "undefined_live": 0, "unfilled": 0, "filled": 0,
                          "excl_coverage": 0, "excl_outcome": 0, "excl_basis": 0} for c in cl}
    nodec = {}
    decay, cap = [], []
    for venue in cfg["maker_venues"]:
        grid, gend = decision_grid(ivs[venue])
        for vname, x in sorted(data[venue].items()):
            if vname not in vs[venue]:
                continue
            bsym, scale = vs[venue][vname]
            vbook, vtr = x.get("book"), x.get("trades")
            bbook = (data["binance"].get(bsym) or {}).get("book")
            if vbook is None or bbook is None:
                continue
            csz = contract.get(vname, 1.0) if venue == "mexc" else 1.0
            nd = nodec.setdefault(venue, {"decisions": 0, "undefined": 0})
            for side in (1, -1):
                e = entries(vbook, vtr, grid, side, cfg, venue)
                nd["decisions"] += len(grid)
                nd["undefined"] += int((e["status"] == 0).sum())
                pl = np.flatnonzero(e["status"] == 2)
                if pl.size:
                    cap.append({"venue": venue, "sym": bsym, "side": side, "placed": int(pl.size),
                                "touch_ge_size": int((e["tq"][pl] * csz * e["P"][pl] >= cfg["size_usdt"]).sum()),
                                "median_touch_usdt": float(np.median(e["tq"][pl] * csz * e["P"][pl]))})
                # decay: every filled entry, no busy rule (READING 11)
                fi = np.flatnonzero((e["status"] == 2) & (e["tf"] >= 0))
                if fi.size:
                    tfv, Pv = e["tf"][fi], e["P"][fi]
                    row = {"venue": venue, "sym": bsym, "side": side, "n": int(fi.size)}
                    for H in DECAY_H:
                        okc = tfv + (H + 1) * NS <= gend[fi]
                        g = unhedged_gross(side, Pv, mid_at(vbook, tfv + H * NS))
                        row[f"mk{H}"] = np.where(okc, g, np.nan)
                    b = basis_ref(vbook, bbook, tfv, scale)
                    for L in cfg["hedge_latency_s"]:
                        okc = tfv + (L + 1) * NS <= gend[fi]
                        g = hedged_gross(side, Pv, hedge_price(bbook, tfv + L * NS, side, scale), b)
                        row[f"hg{L}"] = np.where(okc, g, np.nan)
                    row["hour"] = tfv // (3600 * NS)
                    decay.append(row)
                for c in (c for c in cl if c["venue"] == venue):
                    h_ns = int(c["h"] * NS)
                    acted = busy_pass(grid, e["status"], e["ce"], e["tf"], h_ns)
                    cn = counts[c["name"]]
                    st = e["status"][acted]
                    cn["acted"] += int(acted.size)
                    cn["rejected"] += int((st == 1).sum())
                    cn["undefined_live"] += int((st == 3).sum())
                    fl = acted[(st == 2) & (e["tf"][acted] >= 0)]
                    cn["unfilled"] += int(((st == 2) & (e["tf"][acted] < 0)).sum())
                    cn["filled"] += int(fl.size)
                    if not fl.size:
                        continue
                    tfv, Pv = e["tf"][fl], e["P"][fl]
                    okc = tfv + h_ns + NS <= gend[fl]
                    cn["excl_coverage"] += int((~okc).sum())
                    fl, tfv, Pv = fl[okc], tfv[okc], Pv[okc]
                    if not fl.size:
                        continue
                    if c["kind"] == "unhedged":
                        M = mid_at(vbook, tfv + h_ns)
                        g = unhedged_gross(side, Pv, M)
                        ok = np.isfinite(g)
                        cn["excl_outcome"] += int((~ok).sum())
                        jx = state_at(vbook, tfv + h_ns)
                        jj = np.where(jx >= 0, jx, 0)
                        xp = np.where(side > 0, vbook["bid"][jj], vbook["ask"][jj])
                        gt = np.where(jx >= 0, side * 1e4 * (xp - Pv) / Pv, np.nan)
                        parts = {"gross_taker": gt}
                    else:
                        Ph = hedge_price(bbook, tfv + h_ns, side, scale)
                        b = basis_ref(vbook, bbook, tfv, scale)
                        okh = np.isfinite(Ph)
                        okb = np.isfinite(b)
                        cn["excl_outcome"] += int((~okh).sum())
                        cn["excl_basis"] += int((okh & ~okb).sum())
                        g = hedged_gross(side, Pv, Ph, b)
                        ok = okh & okb
                        mb0 = mid_at(bbook, tfv, scale)
                        mbL = mid_at(bbook, tfv + h_ns, scale)
                        parts = {"inst": side * 1e4 * (mb0 + b - Pv) / Pv,
                                 "drift": side * 1e4 * (mbL - mb0) / Pv,
                                 "half_spread": 1e4 * (Ph - mbL) * side / Pv}
                    fills[c["name"]].append({
                        "sym": np.array([bsym] * int(ok.sum())), "side": np.full(int(ok.sum()), side, np.int8),
                        "tau": grid[fl][ok], "tf": tfv[ok], "P": Pv[ok], "gross": g[ok],
                        **{k: v[ok] for k, v in parts.items()}})
    out = {}
    for name, lst in fills.items():
        if lst:
            out[name] = {k: np.concatenate([x[k] for x in lst]) for k in lst[0]}
        else:
            out[name] = {"sym": np.zeros(0, "U16"), "side": np.zeros(0, np.int8), "tau": np.zeros(0, np.int64),
                         "tf": np.zeros(0, np.int64), "P": np.zeros(0), "gross": np.zeros(0)}
    return out, counts, nodec, decay, cap


# ----------------------------------------------------------------------------------------------------------- statistics
def cluster_t(x, g):
    """Mean / CR1 standard error clustered by g: V = G/(G-1) * sum_g (sum_{i in g} (x_i - m))^2 / n^2."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    m = x.mean()
    _, inv = np.unique(np.asarray(g), return_inverse=True)
    G = inv.max() + 1
    if G < 2:
        return float("nan")
    S = np.bincount(inv, weights=x - m)
    V = G / (G - 1) * float(S @ S) / n ** 2
    return float(m / math.sqrt(V)) if V > 0 else float("nan")


def _f(x, nd=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return x
    return round(x, nd) if math.isfinite(x) else None


def hours(tf):
    return np.asarray(tf, np.int64) // (3600 * NS)


def cell_stats(c, fl, cfg):
    fr = cfg["friction_bp_per_extra_multiple"]
    n = len(fl["gross"])
    out = {"name": c["name"], "venue": c["venue"], "kind": c["kind"], "h_s": c["h"], "fills": n}
    if n == 0:
        return out
    hr = hours(fl["tf"])
    gross = fl["gross"]
    fee = cell_fee(c["venue"], c["kind"], cfg)
    out["clusters"] = int(len(np.unique(hr)))
    out["mean_gross"] = float(gross.mean())
    out["t_gross"] = cluster_t(gross, hr)
    out["fee_1x"] = fee
    for k in cfg["cost_multiples"]:
        net = net_bp(gross, fee, k, fr)
        out[f"mean_net_{k}x"] = float(net.mean())
        out[f"t_{k}x"] = cluster_t(net, hr)
    if "diagnostic_maker_bp" in cfg["maker_venues"][c["venue"]]:
        f0 = cell_fee(c["venue"], c["kind"], cfg, cfg["maker_venues"][c["venue"]]["diagnostic_maker_bp"])
        n0 = net_bp(gross, f0, 1, fr)
        out["mean_fee0_1x"] = float(n0.mean())
        out["t_fee0_1x"] = cluster_t(n0, hr)
    if "gross_taker" in fl:
        gt = fl["gross_taker"]
        okt = np.isfinite(gt)
        tk = cfg["maker_venues"][c["venue"]]["maker_bp"] + cfg["maker_venues"][c["venue"]]["taker_bp"]
        out["taker_exit_mean_gross"] = float(gt[okt].mean()) if okt.any() else float("nan")
        out["taker_exit_mean_net_1x"] = out["taker_exit_mean_gross"] - tk
    for k in ("inst", "drift", "half_spread"):
        if k in fl:
            v = fl[k][np.isfinite(fl[k])]
            out[f"hedge_{k}"] = float(v.mean()) if v.size else float("nan")
    out["per_hour"] = {str(int(h)): int((hr == h).sum()) for h in np.unique(hr)}
    return out


def breakdown(c, fl, cfg):
    fee = cell_fee(c["venue"], c["kind"], cfg)
    out = {}
    core = set(cfg["symbols"][:8])
    grp = np.array(["core" if s in core else "thin" for s in fl["sym"]])
    for key, lab in (("sym", fl["sym"]), ("group", grp)):
        for v in np.unique(lab):
            m = lab == v
            g = fl["gross"][m]
            out[f"{key}:{v}"] = {"fills": int(m.sum()), "mean_gross": _f(g.mean()),
                                 "mean_net_1x": _f(net_bp(g, fee, 1, cfg["friction_bp_per_extra_multiple"]).mean()),
                                 "t_1x": _f(cluster_t(g - fee, hours(fl["tf"][m])))}
    return out


def decay_table(decay):
    out = {}
    for venue in sorted({r["venue"] for r in decay}):
        rows = [r for r in decay if r["venue"] == venue]
        d = {"entries_filled": int(sum(r["n"] for r in rows))}
        for k in [f"mk{H}" for H in DECAY_H] + ["hg1", "hg2", "hg5"]:
            v = np.concatenate([r[k] for r in rows if k in r])
            h = np.concatenate([r["hour"] for r in rows if k in r])
            ok = np.isfinite(v)
            d[k] = {"n": int(ok.sum()), "mean": _f(v[ok].mean()) if ok.any() else None,
                    "t": _f(cluster_t(v[ok], h[ok])) if ok.sum() > 1 else None}
        out[venue] = d
    return out


def select(rows, cfg):
    """Frozen discovery rule: cells with >= 40 fills and mean net 1x > 0; the top 3 by hour-clustered t."""
    elig = [r for r in rows if r["fills"] >= cfg["disc_min_fills"] and r.get("mean_net_1x", -1) > 0]
    elig.sort(key=lambda r: -(r["t_1x"] if r.get("t_1x") == r.get("t_1x") and r.get("t_1x") is not None
                              else -math.inf))
    return elig[:cfg["max_selected"]], len(elig)


def passes(r, cfg):
    t = r.get("t_1x")
    return (r["fills"] >= cfg["hold_min_fills"] and t is not None and t == t and t >= cfg["hold_min_t"]
            and r.get(f"mean_net_{cfg['decide_at_cost_multiple']}x", -1) > 0)


def verdict_of(sel_rows, hold_rows, usable_h, any40, cfg):
    if usable_h < cfg["min_hours"] or not any40:
        return "INSUFFICIENT"
    by = {r["name"]: r for r in hold_rows}
    chosen = [by[s["name"]] for s in sel_rows if s["name"] in by]
    if any(passes(r, cfg) for r in chosen):
        return "PASS"
    for r in chosen:
        if r["venue"] == "mexc" and r.get("mean_fee0_1x", -1) > 0 and (r.get("t_fee0_1x") or -1) >= 2.0:
            return "BELOW_MAKER_COST"
    return "NULL"


# ----------------------------------------------------------------------------------------------------------- quality
def ticker_agreement(x):
    """Share of Lighter ticker BBOs equal to the rebuilt book: (a) the book state at the same nonce or the last one
    before it, (b) the book state at the ticker's receive time. Ticker messages with no defined state are skipped."""
    bk, tk = x.get("book"), x.get("ticker")
    if bk is None or tk is None:
        return None
    res = {"ticker_msgs": int(len(tk["r"]))}
    j = np.searchsorted(bk["nonce"], tk["nonce"], side="right") - 1
    ok = (j >= 0)
    jj = np.where(ok, j, 0)
    ok &= (bk["flag"][jj] == FLAG_OK) & (np.abs(tk["r"] - bk["r"][jj]) <= STALE_NS)
    eq = (bk["bid"][jj] == tk["bid"]) & (bk["ask"][jj] == tk["ask"])
    res["by_nonce_n"] = int(ok.sum())
    res["by_nonce_equal"] = int((ok & eq).sum())
    j2 = state_at(bk, tk["r"])
    ok2 = j2 >= 0
    jj2 = np.where(ok2, j2, 0)
    eq2 = (bk["bid"][jj2] == tk["bid"]) & (bk["ask"][jj2] == tk["ask"])
    res["by_time_n"] = int(ok2.sum())
    res["by_time_equal"] = int((ok2 & eq2).sum())
    return res


def book_quality(data, q, ivs, cfg):
    """Lighter and MEXC book quality inside the usable time (counts only, no price statistic)."""
    out = {"lighter_parse": q, "per_symbol": {}}
    for venue in ("lighter", "mexc"):
        grid, _ = decision_grid(ivs[venue])
        tot = {"grid_times": 0, "no_state": 0, "stale": 0, "crossed": 0, "desync": 0, "empty": 0, "ok": 0}
        for vname, x in sorted(data[venue].items()):
            bk = x.get("book")
            if bk is None:
                continue
            j = np.searchsorted(bk["r"], grid, side="right") - 1
            has = j >= 0
            jj = np.where(has, j, 0)
            fresh = has & ((grid - bk["r"][jj]) <= STALE_NS)
            f = bk["flag"][jj]
            row = {"grid_times": int(len(grid)), "no_state": int((~has).sum()), "stale": int((has & ~fresh).sum()),
                   "crossed": int((fresh & (f == FLAG_CROSSED)).sum()),
                   "desync": int((fresh & (f == FLAG_DESYNC)).sum()),
                   "empty": int((fresh & (f == FLAG_EMPTY)).sum()), "ok": int((fresh & (f == FLAG_OK)).sum()),
                   "states": int(len(bk["r"])), "crossed_states": int((bk["flag"] == FLAG_CROSSED).sum())}
            if venue == "lighter":
                row["ticker"] = ticker_agreement(x)
            out["per_symbol"][f"{venue}:{vname}"] = row
            for k in tot:
                tot[k] += row[k]
        out[venue] = tot
    return out


def scale_check(data, cfg):
    """Median of venue mid / (Binance mid / scale) at 600 evenly spaced venue states per pair (unit sanity only)."""
    vs = venue_symbols(cfg["symbols"])
    out = {}
    for venue in ("lighter", "mexc"):
        for vname, x in sorted(data[venue].items()):
            if vname not in vs[venue] or x.get("book") is None:
                continue
            bsym, scale = vs[venue][vname]
            bb = (data["binance"].get(bsym) or {}).get("book")
            if bb is None:
                continue
            bk = x["book"]
            idx = np.linspace(0, len(bk["r"]) - 1, 600).astype(int)
            vm = np.where(bk["flag"][idx] == FLAG_OK, (bk["bid"][idx] + bk["ask"][idx]) / 2, np.nan)
            bm = mid_at(bb, bk["r"][idx], scale)
            r = vm / bm
            r = r[np.isfinite(r)]
            out[f"{venue}:{vname}"] = _f(np.median(r), 5) if r.size else None
    return out


# ----------------------------------------------------------------------------------------------------------- orchestration
def _log(msg):
    line = f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def _impl_sha():
    return common.sha256(Path(__file__).resolve())[:12]


def contract_sizes():
    """MEXC contractSize per symbol from the pre-freeze detail snapshot, checked against its recorded sha256."""
    want = json.loads((ROOT / UNIVERSE).read_text())["files"][MEXC_DETAIL]["sha256"]
    p = ROOT / MEXC_DETAIL
    if not p.is_file() or common.sha256(p) != want:
        raise common.LaneError(f"{MEXC_DETAIL} missing or not the snapshot recorded in {UNIVERSE}")
    d = json.loads(p.read_text())
    return {r["symbol"]: float(r["contractSize"]) for r in (d.get("data", d) if isinstance(d, dict) else d)
            if r.get("contractSize")}


def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys and k != "per_hour":
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _f(v) if isinstance(v, float) else v for k, v in r.items() if k != "per_hour"})


def _clean(rows):
    return [{k: (_f(v) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]


def analyse(cfg, files, live_dir, half):
    ivs_all, split, total = intervals(live_dir)
    ivs = {v: half_intervals(iv, split, half) for v, iv in ivs_all.items()}
    r_max = int(math.floor(split * NS)) if half == "discovery" else None
    data, q = load(files, live_dir, r_max=r_max)
    contract = contract_sizes()
    fills, counts, nodec, decay, cap = simulate(data, ivs, cfg, half, contract)
    cl = cells(cfg)
    rows = [cell_stats(c, fills[c["name"]], cfg) for c in cl]
    for r in rows:
        r.update(counts[r["name"]])
    meta = {"half": half, "split_utc": datetime.fromtimestamp(split, timezone.utc).isoformat(),
            "split_epoch_s": split, "usable_hours_all": round(total / 3600, 4),
            "half_hours": {v: round(sum(b - a for a, b in iv) / NS / 3600, 4) for v, iv in ivs.items()},
            "no_decision": nodec, "book_quality": book_quality(data, q, ivs, cfg), "scale_check": scale_check(data, cfg),
            "capacity": cap}
    detail = {"breakdown": {c["name"]: breakdown(c, fills[c["name"]], cfg) for c in cl},
              "decay_every_filled_entry": decay_table(decay)}
    return rows, meta, detail, total


def run(CONFIG, files, out, prereg_sha=None, live_dir=None):
    cfg = CONFIG
    out = Path(out)
    live_dir = Path(live_dir) if live_dir else ROOT / "data" / "c_live"
    me = importlib.import_module("c_impl_zerofee")
    if Path(me.__file__).resolve() != Path(__file__).resolve():
        raise common.LaneError("c_impl_zerofee import resolves to another file")
    _log(f"R702 run start: lab.prereg.verify OK sha {prereg_sha}; impl {_impl_sha()}; files {len(files)}")
    sel_path = out / "selection.json"
    rel_sel = str(sel_path.relative_to(ROOT))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not sel_path.exists():
        # ---------------- phase 1: discovery only (messages at or after the split are never parsed)
        rows, meta, detail, total = analyse(cfg, files, live_dir, "discovery")
        write_csv(out / "discovery_cells.csv", rows)
        chosen, n_elig = select(rows, cfg)
        any40 = any(r["fills"] >= cfg["disc_min_fills"] for r in rows)
        (out / "discovery_detail.json").write_text(json.dumps(
            {"prereg_sha256": prereg_sha, "impl": _impl_sha(), "meta": meta, "cells": _clean(rows), **detail},
            indent=1, default=str))
        sel = {"rid": cfg["rid"], "prereg_sha256": prereg_sha, "impl": _impl_sha(),
               "rule": "cells with >= 40 discovery fills and mean net 1x > 0; top 3 by hour-clustered (CR1) t at 1x",
               "usable_hours": round(total / 3600, 4), "any_cell_40_fills": any40, "eligible": n_elig,
               "selected": [{k: (_f(r[k]) if isinstance(r[k], float) else r[k])
                             for k in ("name", "venue", "kind", "h_s", "fills", "mean_net_1x", "t_1x", "mean_net_2x")}
                            for r in chosen],
               "split_utc": meta["split_utc"], "written_utc": now}
        sel_path.write_text(json.dumps(sel, indent=1))
        _log(f"phase 1 done: {n_elig} eligible, {len(chosen)} selected; commit {rel_sel} before the second run")
        return 0
    # ---------------- phase 2: the holdout, read once
    if not common.committed(rel_sel):
        raise common.LaneError(f"{rel_sel} is not committed: commit the selection before the holdout is read")
    if (out / "verdict.json").exists():
        raise common.LaneError("verdict.json exists: the holdout has been read")
    sel = json.loads(sel_path.read_text())
    if sel.get("impl") != _impl_sha() or sel.get("prereg_sha256") != prereg_sha:
        raise common.LaneError("selection.json was written by another implementation or PREREG")
    rows, meta, detail, total = analyse(cfg, files, live_dir, "holdout")
    write_csv(out / "holdout_cells.csv", rows)
    (out / "holdout_detail.json").write_text(json.dumps(
        {"prereg_sha256": prereg_sha, "impl": _impl_sha(), "meta": meta, "cells": _clean(rows), **detail},
        indent=1, default=str))
    verdict = verdict_of(sel["selected"], rows, total / 3600, sel["any_cell_40_fills"], cfg)
    by = {r["name"]: r for r in rows}
    doc = {"rid": cfg["rid"], "verdict": verdict, "prereg_sha256": prereg_sha, "impl": _impl_sha(),
           "selection_sha256_12": common.sha256(sel_path)[:12], "selected": [s["name"] for s in sel["selected"]],
           "holdout_selected": {s["name"]: {"pass": passes(by[s["name"]], cfg),
                                            **{k: _f(by[s["name"]].get(k)) for k in
                                               ("fills", "clusters", "mean_gross", "mean_net_1x", "t_1x",
                                                "mean_net_2x", "mean_net_3x", "mean_fee0_1x", "t_fee0_1x")}}
                                for s in sel["selected"] if s["name"] in by},
           "usable_hours": round(total / 3600, 4), "written_utc": now}
    (out / "verdict.json").write_text(json.dumps(doc, indent=1))
    _log(f"phase 2 done: verdict {verdict}")
    return 0


def _cli(argv):
    """quality: Lighter/MEXC book quality counts over the whole recording (no price statistic), written to
    experiments/c_zerofee_hedge_v1/book_quality.json; plumb: decision/fill counts on discovery, printed only."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import c_run_zerofee as runner
    from lab import prereg
    prereg.verify(runner.PREREG)
    files = runner.live_files()
    common.verify_files(runner.PROV_LIVE, files, check_sha=False)
    live = ROOT / runner.LIVE
    cfg = runner.CONFIG
    ivs_all, split, total = intervals(live)
    if argv[0] == "quality":
        data, q = load(files, live)
        ivs = {v: [(int(round(a * NS)), int(round(b * NS))) for a, b in iv] for v, iv in ivs_all.items()}
        doc = {"impl_draft_sha12": _impl_sha(), "usable_hours": round(total / 3600, 4),
               "quality": book_quality(data, q, ivs, cfg), "scale_check": scale_check(data, cfg),
               "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        p = ROOT / runner.LANE / "book_quality.json"
        p.write_text(json.dumps(doc, indent=1, default=str))
        print(json.dumps({k: doc["quality"][k] for k in ("lighter_parse", "lighter", "mexc")}, indent=1))
        return 0
    if argv[0] == "plumb":
        ivs = {v: half_intervals(iv, split, "discovery") for v, iv in ivs_all.items()}
        data, q = load(files, live, r_max=int(math.floor(split * NS)))
        fills, counts, nodec, decay, cap = simulate(data, ivs, cfg, "discovery", contract_sizes())
        print(json.dumps({"no_decision": nodec, "counts": counts,
                          "fills": {k: int(len(v["gross"])) for k, v in fills.items()}}, indent=1))
        return 0
    raise SystemExit("usage: python scripts/c_impl_zerofee.py quality|plumb")


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
