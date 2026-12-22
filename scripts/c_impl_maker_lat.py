"""R700 c_maker_lat_v1 implementation, called by the frozen runner scripts/c_run_maker_lat.py as
run(CONFIG, files, out, prereg_sha=..., limit=...).

Written after the PREREG freeze (experiments/c_maker_lat_v1/PREREG.md, sha 55249c4a...1907) and before any statistic;
locked with `python scripts/c_run_maker_lat.py lock-impl`. Every rule below is the PREREG's; where the PREREG leaves a
detail open, the choice is stated here (search "READING:") and repeated in FINDINGS.

Clock: integer microseconds. Binance archive bookTicker `event_time` and aggTrades `transact_time` (ms x 1000);
Tardis `timestamp` (us); Bybit ob500 `ts` (ms x 1000) and Bybit trades `timestamp` (s, rounded to us).

The simulation per symbol-day:
- decisions every 10 s on the UTC grid, t in [00:00:00, 23:56:40) (no decision in the last 200 s);
- features at t from the last book row with time <= t (stale > 60 s or both sizes 0: no decision) and signed aggTrade
  notional over (t - 5.1 s, t - 0.1 s];
- an entry outcome for every decision, side, L and fill rule (it does not depend on the gate, the exit or the busy
  state, so it is computed once), then per cell a pass in time order that skips decisions while the (side, cell) has a
  live order or an open position.

READING (the PREREG is silent or ambiguous on these; fixed before any statistic):
1. Cancel trigger: the touch-moved-away check uses the book state at t + L (if it already shows the move, s = t + L)
   and every later update before t + L + 30 s. The order is not live before t + L, so no earlier cancel exists.
2. Queue depletion counts only trades at exactly P whose aggressor hits the order's side (seller-aggressor prints for
   a resting buy, buyer-aggressor prints for a resting sell); a print at P from the other side cannot consume a
   queue on this side. Strict trade-through counts every print strictly through P, any aggressor.
3. Exits: the taker close of a long sells at the best bid of the state at t_f + H + L (a short buys at the best ask);
   the passive close of a long is a sell limit at the best ask of the state at t_f + L (a short: a buy limit at the
   best bid), live from t_f + 2L, fillable until t_f + H (the PREREG's "unfilled at t_f + H"). The closing order uses
   the entry's fill rule with its own queue ahead read at t_f + 2L. A stale book (> 60 s) at t_f + L (passive post) or
   at the taker exit time marks the exit missing and the fill is excluded (counted).
4. The busy span: from the decision t to the cancel's effective time (unfilled), to t + L (rejected), or to the
   position's close (filled: the passive exit's fill time or t_f + H + L).
5. Null replicas with no fill have an undefined mean; they are sorted as +inf (counts against SIGNAL). The 57th of
   60 sorted replica means is index 56 of the ascending sort.
6. The flipped-side replica uses the gate of the other side at the real t (a buy when the sell condition holds).
7. Decay curve: besides each cell's markouts, every placed entry's markouts (no busy rule, gate none) by L and rule.
8. Order of work (wave 2 review, before the lock): the queue-calibration diagnostic is "reported, not gated", so it
   runs in a third `run` call after verdict.json is written (phase 3). It reads only the Bybit D3 files and cannot
   change or delay the decision. Phase 2 writes the verdict from validation and the holdout alone.

Results go to experiments/c_maker_lat_v1/results/; per symbol-day caches to data/c_cache/r700/ (untracked), keyed by
this file's sha256 so a changed implementation cannot reuse them. Long runs are resumable: each `run` call stops
starting new symbol-days after R700_BUDGET_S seconds (default 840) and exits 3; rerunning continues from the cache.
No partial statistic is printed: only counts of done and pending symbol-days.
"""
import bisect
import csv
import gzip
import hashlib
import importlib
import io
import json
import math
import os
import sys
import time
import zipfile
from array import array
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import c_lane_common as common  # noqa: E402

US = 1_000_000
STALE_US = 60 * US
DAY_US = 86_400 * US
END_MARGIN_S = 200
CACHE = ROOT / "data" / "c_cache" / "r700"
LOG = ROOT / "data" / "c_logs" / "r700_run.log"
HS_US = None  # set per config

BT_COLS = ["update_id", "best_bid_price", "best_bid_qty", "best_ask_price", "best_ask_qty", "transaction_time",
           "event_time"]
AT_COLS = ["agg_trade_id", "price", "quantity", "first_trade_id", "last_trade_id", "transact_time", "is_buyer_maker"]


# ----------------------------------------------------------------------------------------------------------- kernels
@njit(cache=False)
def _last_le(a, x):
    """Index of the last element <= x in sorted a, -1 if none."""
    lo, hi = 0, a.shape[0]
    while lo < hi:
        mid = (lo + hi) >> 1
        if a[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return lo - 1


@njit(cache=False)
def _first_ge(a, x):
    lo, hi = 0, a.shape[0]
    while lo < hi:
        mid = (lo + hi) >> 1
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


@njit(cache=False)
def _rest_fill(tts, tpx, tqty, tsgn, s, P, start, end, need):
    """First trade time in [start, end) that fills a resting order of side s (+1 bid, -1 ask) at P: a print strictly
    through P, or, when need >= 0, the cumulative volume of prints at exactly P against side s reaching need.
    -1 if none."""
    k = _first_ge(tts, start)
    n = tts.shape[0]
    cum = 0.0
    while k < n and tts[k] < end:
        px = tpx[k]
        if s * (P - px) > 0:
            return tts[k]
        if need >= 0 and px == P and tsgn[k] == -s:
            cum += tqty[k]
            if cum >= need * (1.0 - 1e-12):
                return tts[k]
        k += 1
    return -1


@njit(cache=False)
def _book_ok(bts, bid, bq, ask, aq, j, t, stale):
    if j < 0:
        return False
    if t - bts[j] > stale:
        return False
    if not (bid[j] > 0 and ask[j] > 0):
        return False
    if not (bq[j] + aq[j] > 0):
        return False
    return True


@njit(cache=False)
def _entries(bts, bid, bq, ask, aq, tts, tpx, tqty, tsgn, dts, s, L, rest, notional, stale):
    """Entry outcome for every decision time of side s at latency L.
    status 0 no decision (book missing or stale), 1 rejected (post-only would cross at t+L), 2 placed.
    Returns status, P, own qty, touch notional at t, cancel effective time (rejected: t+L), strict fill time,
    queue-depletion fill time (-1 none), queue-ahead defined flag."""
    n = dts.shape[0]
    nb = bts.shape[0]
    status = np.zeros(n, np.int8)
    P = np.full(n, np.nan)
    own = np.full(n, np.nan)
    tnot = np.full(n, np.nan)
    ce = np.full(n, -1, np.int64)
    tfs = np.full(n, -1, np.int64)
    tfq = np.full(n, -1, np.int64)
    qdef = np.zeros(n, np.bool_)
    for i in range(n):
        t = dts[i]
        j = _last_le(bts, t)
        if not _book_ok(bts, bid, bq, ask, aq, j, t, stale):
            continue
        p = bid[j] if s > 0 else ask[j]
        P[i] = p
        q = notional / p
        own[i] = q
        tnot[i] = (bq[j] if s > 0 else aq[j]) * p
        live = t + L
        j0 = _last_le(bts, live)
        if (s > 0 and p >= ask[j0]) or (s < 0 and p <= bid[j0]):
            status[i] = 1
            ce[i] = live
            continue
        status[i] = 2
        tch = bid[j0] if s > 0 else ask[j0]
        if s * (tch - p) > 0:
            st = live
        else:
            st = live + rest
            jj = j0 + 1
            while jj < nb and bts[jj] < live + rest:
                tc = bid[jj] if s > 0 else ask[jj]
                if s * (tc - p) > 0:
                    st = bts[jj]
                    break
                jj += 1
        c = st + L
        ce[i] = c
        f = _rest_fill(tts, tpx, tqty, tsgn, s, p, live, c, -1.0)
        tfs[i] = f
        if tch == p:
            need = (bq[j0] if s > 0 else aq[j0]) + q
            qdef[i] = True
        elif s * (p - tch) > 0:
            need = q
            qdef[i] = True
        else:
            need = -1.0
        if need >= 0:
            tfq[i] = _rest_fill(tts, tpx, tqty, tsgn, s, p, live, c, need)
        else:
            tfq[i] = f
    return status, P, own, tnot, ce, tfs, tfq, qdef


@njit(cache=False)
def _exits(bts, bid, bq, ask, aq, tts, tpx, tqty, tsgn, s, P, own, tf, L, H, passive, rule, stale):
    """Exit of every filled entry (tf >= 0). Returns valid, gross bp, passive-exit flag, busy end."""
    n = tf.shape[0]
    valid = np.zeros(n, np.bool_)
    gross = np.full(n, np.nan)
    pas = np.zeros(n, np.bool_)
    busy = np.full(n, -1, np.int64)
    for i in range(n):
        f = tf[i]
        if f < 0:
            continue
        p = P[i]
        tk = f + H + L
        busy[i] = tk
        done = False
        if passive and 2 * L < H:
            jp = _last_le(bts, f + L)
            if not _book_ok(bts, bid, bq, ask, aq, jp, f + L, stale):
                continue  # passive post impossible on a stale book: exit missing
            X = ask[jp] if s > 0 else bid[jp]
            j2 = _last_le(bts, f + 2 * L)
            rej = (s > 0 and X <= bid[j2]) or (s < 0 and X >= ask[j2])
            if not rej:
                need = -1.0
                if rule == 1:
                    tch = ask[j2] if s > 0 else bid[j2]
                    if tch == X:
                        need = (aq[j2] if s > 0 else bq[j2]) + own[i]
                    elif (-s) * (X - tch) > 0:
                        need = own[i]
                tx = _rest_fill(tts, tpx, tqty, tsgn, -s, X, f + 2 * L, f + H, need)
                if tx >= 0:
                    valid[i] = True
                    gross[i] = s * 1e4 * (X - p) / p
                    pas[i] = True
                    busy[i] = tx
                    done = True
        if not done:
            jk = _last_le(bts, tk)
            if jk < 0 or tk - bts[jk] > stale:
                continue
            pe = bid[jk] if s > 0 else ask[jk]
            if not (pe > 0):
                continue
            valid[i] = True
            gross[i] = s * 1e4 * (pe - p) / p
    return valid, gross, pas, busy


@njit(cache=False)
def _markouts(bts, bid, ask, s, P, tf, hs, stale):
    n = tf.shape[0]
    out = np.full((n, hs.shape[0]), np.nan)
    for i in range(n):
        if tf[i] < 0:
            continue
        for k in range(hs.shape[0]):
            T = tf[i] + hs[k]
            j = _last_le(bts, T)
            if j < 0 or T - bts[j] > stale:
                continue
            m = 0.5 * (bid[j] + ask[j])
            out[i, k] = s * 1e4 * (m - P[i]) / P[i]
    return out


@njit(cache=False)
def _sequence(dts, gate, status, ce, tf, xvalid, xbusy):
    """One live order or open position per (side, cell): returns the fill indices kept and counts
    [decisions with gate on, skipped busy, orders, rejected, unfilled, filled, excluded (exit missing)]."""
    n = dts.shape[0]
    out = np.empty(n, np.int64)
    cnt = np.zeros(7, np.int64)
    busy = np.int64(-(1 << 62))
    m = 0
    for i in range(n):
        if status[i] == 0 or not gate[i]:
            continue
        cnt[0] += 1
        if dts[i] < busy:
            cnt[1] += 1
            continue
        cnt[2] += 1
        if status[i] == 1:
            cnt[3] += 1
            busy = ce[i]
            continue
        if tf[i] < 0:
            cnt[4] += 1
            busy = ce[i]
            continue
        cnt[5] += 1
        busy = xbusy[i]
        if not xvalid[i]:
            cnt[6] += 1
            continue
        out[m] = i
        m += 1
    return out[:m], cnt


@njit(cache=False)
def _lvl_size(lpx, lsz, j, P, s):
    """(found, displayed size at P) for side s at book row j from its top-K levels (best first)."""
    K = lpx.shape[1]
    for k in range(K):
        if lpx[j, k] == P:
            return True, lsz[j, k]
    b = lpx[j, 0]
    if not (b == b):
        return False, 0.0
    if s * (P - b) > 0:
        return True, 0.0  # better than the touch: the level is empty
    last = b
    for k in range(K):
        if lpx[j, k] == lpx[j, k]:
            last = lpx[j, k]
    if s * (P - last) > 0:
        return True, 0.0  # inside the K displayed levels but not listed: empty
    return False, 0.0


@njit(cache=False)
def _fifo(bts, lpx, lsz, tts, tpx, tqty, tsgn, dts, s, L, status, P, own, ce, tfs):
    """Queue-calibration rule (c): L2 FIFO with pro-rata cancels ahead. Queue ahead starts at the displayed size at P
    when the order is live (t+L); prints at P against side s consume it first, then the order; a size decrease at P
    not explained by those prints since the last book row shrinks the queue ahead by dS x Q_ahead / S (upper bound).
    A strict trade-through fills at once. When the level at P is not in the top K levels the rule falls back to
    strict. Returns the fill time per decision (-1 none)."""
    n = dts.shape[0]
    nb = bts.shape[0]
    nt = tts.shape[0]
    out = np.full(n, -1, np.int64)
    for i in range(n):
        if status[i] != 2:
            continue
        p = P[i]
        live = dts[i] + L
        c = ce[i]
        j0 = _last_le(bts, live)
        found, S = _lvl_size(lpx, lsz, j0, p, s)
        if not found:
            out[i] = tfs[i]
            continue
        Q = S
        filled = 0.0
        vol = 0.0
        k = _first_ge(tts, live)
        j = j0 + 1
        res = -1
        while True:
            tt = tts[k] if k < nt else np.int64(1 << 62)
            tb = bts[j] if j < nb else np.int64(1 << 62)
            tn = tt if tt <= tb else tb
            if tn >= c:
                break
            if tt <= tb:
                px = tpx[k]
                if s * (p - px) > 0:
                    res = tt
                    break
                if px == p and tsgn[k] == -s:
                    q = tqty[k]
                    if Q >= q:
                        Q -= q
                    else:
                        filled += q - Q
                        Q = 0.0
                    vol += q
                    if filled >= own[i] * (1.0 - 1e-12):
                        res = tt
                        break
                k += 1
            else:
                f2, S2 = _lvl_size(lpx, lsz, j, p, s)
                if f2:
                    if S > 0 and Q > 0:
                        U = S - S2 - vol
                        if U > 0:
                            d = U * Q / S
                            Q = Q - d if d < Q else 0.0
                    S = S2
                vol = 0.0
                j += 1
        out[i] = res
    return out


# ----------------------------------------------------------------------------------------------------------- loaders
def _zip_csv(path, names, types, include):
    """Read the single CSV in a Binance archive zip, streaming; files with or without a header row."""
    import pyarrow.csv as pc
    with zipfile.ZipFile(path) as z:
        name = z.namelist()[0]
        with z.open(name) as f:
            first = f.read(64)
        has_header = not first[:1].isdigit()
        ro = pc.ReadOptions(column_names=None if has_header else names, block_size=1 << 24)
        co = pc.ConvertOptions(column_types=dict(types), include_columns=include)
        with z.open(name) as f:
            return pc.read_csv(f, read_options=ro, convert_options=co)


def _col(tb, name, dtype):
    a = tb.column(name).to_numpy(zero_copy_only=False)
    if dtype is not None:
        if np.issubdtype(np.dtype(dtype), np.floating):
            a = np.asarray(a, dtype=float)
        else:
            a = np.asarray(a).astype(dtype)
    return a


def _sorted(ts, *cols):
    o = np.argsort(ts, kind="stable")
    if np.all(o == np.arange(len(o))):
        return (ts,) + cols
    return (ts[o],) + tuple(c[o] for c in cols)


def _book(ts, bid, bq, ask, aq):
    ts, bid, bq, ask, aq = _sorted(np.ascontiguousarray(ts, np.int64), np.asarray(bid, float), np.asarray(bq, float),
                                   np.asarray(ask, float), np.asarray(aq, float))
    return {"ts": ts, "bid": bid, "bq": np.nan_to_num(bq, nan=0.0), "ask": ask, "aq": np.nan_to_num(aq, nan=0.0)}


def _trades(ts, px, qty, sgn):
    ts, px, qty, sgn = _sorted(np.ascontiguousarray(ts, np.int64), np.asarray(px, float), np.asarray(qty, float),
                               np.asarray(sgn, np.int8))
    return {"ts": ts, "px": px, "qty": qty, "sgn": sgn}


def load_binance_book(path):
    import pyarrow as pa
    tb = _zip_csv(path, BT_COLS, {"best_bid_price": pa.float64(), "best_bid_qty": pa.float64(),
                                  "best_ask_price": pa.float64(), "best_ask_qty": pa.float64(),
                                  "event_time": pa.int64()},
                  ["best_bid_price", "best_bid_qty", "best_ask_price", "best_ask_qty", "event_time"])
    return _book(_col(tb, "event_time", np.int64) * 1000, _col(tb, "best_bid_price", float),
                 _col(tb, "best_bid_qty", float), _col(tb, "best_ask_price", float), _col(tb, "best_ask_qty", float))


def load_binance_trades(path):
    import pyarrow as pa
    tb = _zip_csv(path, AT_COLS, {"price": pa.float64(), "quantity": pa.float64(), "transact_time": pa.int64(),
                                  "is_buyer_maker": pa.bool_()},
                  ["price", "quantity", "transact_time", "is_buyer_maker"])
    ibm = np.asarray(tb.column("is_buyer_maker").to_numpy(zero_copy_only=False), dtype=bool)
    sgn = np.where(ibm, -1, 1).astype(np.int8)  # buyer is maker -> seller aggressor
    return _trades(_col(tb, "transact_time", np.int64) * 1000, _col(tb, "price", float), _col(tb, "quantity", float),
                   sgn)


def load_tardis_quotes(path):
    import pyarrow as pa
    import pyarrow.csv as pc
    with gzip.open(path, "rb") as f:
        tb = pc.read_csv(f, convert_options=pc.ConvertOptions(
            column_types={"timestamp": pa.int64(), "ask_amount": pa.float64(), "ask_price": pa.float64(),
                          "bid_price": pa.float64(), "bid_amount": pa.float64()},
            include_columns=["timestamp", "ask_amount", "ask_price", "bid_price", "bid_amount"]))
    return _book(_col(tb, "timestamp", np.int64), _col(tb, "bid_price", float), _col(tb, "bid_amount", float),
                 _col(tb, "ask_price", float), _col(tb, "ask_amount", float))


def load_tardis_trades(path):
    import pyarrow as pa
    import pyarrow.csv as pc
    with gzip.open(path, "rb") as f:
        tb = pc.read_csv(f, convert_options=pc.ConvertOptions(
            column_types={"timestamp": pa.int64(), "side": pa.string(), "price": pa.float64(),
                          "amount": pa.float64()},
            include_columns=["timestamp", "side", "price", "amount"]))
    side = np.asarray(tb.column("side").to_numpy(zero_copy_only=False)).astype(str)
    sgn = np.where(side == "buy", 1, np.where(side == "sell", -1, 0)).astype(np.int8)
    return _trades(_col(tb, "timestamp", np.int64), _col(tb, "price", float), _col(tb, "amount", float), sgn)


def load_bybit_trades(path):
    """Bybit public trades (timestamp s, side Buy/Sell = taker, size, price). Returns (trades, rpi flags or None)."""
    import pyarrow.csv as pc
    with gzip.open(path, "rb") as f:
        tb = pc.read_csv(f)
    names = {c.lower(): c for c in tb.column_names}
    ts = np.round(np.asarray(tb.column(names["timestamp"]).to_numpy(zero_copy_only=False), float) * US)
    side = np.asarray(tb.column(names["side"]).to_numpy(zero_copy_only=False)).astype(str)
    sgn = np.where(side == "Buy", 1, np.where(side == "Sell", -1, 0)).astype(np.int8)
    px = np.asarray(tb.column(names["price"]).to_numpy(zero_copy_only=False), float)
    qty = np.asarray(tb.column(names["size"]).to_numpy(zero_copy_only=False), float)
    rpi = None
    if "rpi" in names:
        rpi = np.asarray(tb.column(names["rpi"]).to_numpy(zero_copy_only=False)).astype(float) == 1
    o = np.argsort(ts.astype(np.int64), kind="stable")
    tr = {"ts": ts.astype(np.int64)[o], "px": px[o], "qty": qty[o], "sgn": sgn[o]}
    return tr, (rpi[o] if rpi is not None else None)


def parse_bybit_ob(lines, K=10):
    """Bybit orderbook.N archive lines (snapshot replaces the book, delta sets levels, size 0 deletes) to per-message
    arrays: ts (us), top-K bid prices/sizes (best first) and top-K ask prices/sizes. Messages before the first
    snapshot are dropped."""
    bids, asks = {}, {}
    bl, al = [], []  # ascending price lists
    ts_a = array("q")
    bp, bs, ap, as_ = array("d"), array("d"), array("d"), array("d")
    nanK = [float("nan")] * K
    started = False

    def upd(d, lst, levels):
        for p, z in levels:
            p = float(p)
            z = float(z)
            if z == 0.0:
                if p in d:
                    del d[p]
                    i = bisect.bisect_left(lst, p)
                    if i < len(lst) and lst[i] == p:
                        del lst[i]
            else:
                if p not in d:
                    bisect.insort(lst, p)
                d[p] = z

    for line in lines:
        if not line.strip():
            continue
        m = json.loads(line)
        data = m.get("data") or {}
        if m.get("type") == "snapshot":
            bids.clear()
            asks.clear()
            bl.clear()
            al.clear()
            started = True
        elif not started:
            continue
        upd(bids, bl, data.get("b", ()))
        upd(asks, al, data.get("a", ()))
        ts_a.append(int(m["ts"]) * 1000)
        tb = bl[-1:-K - 1:-1]
        ta = al[:K]
        bp.extend(tb + nanK[len(tb):])
        bs.extend([bids[p] for p in tb] + nanK[len(tb):])
        ap.extend(ta + nanK[len(ta):])
        as_.extend([asks[p] for p in ta] + nanK[len(ta):])
    n = len(ts_a)
    ts = np.frombuffer(ts_a, dtype=np.int64).copy()
    out = {"ts": ts, "bpx": np.frombuffer(bp, float).reshape(n, K).copy(),
           "bsz": np.frombuffer(bs, float).reshape(n, K).copy(),
           "apx": np.frombuffer(ap, float).reshape(n, K).copy(),
           "asz": np.frombuffer(as_, float).reshape(n, K).copy()}
    o = np.argsort(ts, kind="stable")
    if not np.all(o == np.arange(n)):
        out = {k: v[o] for k, v in out.items()}
    return out


def load_bybit_ob(path, K=10):
    with zipfile.ZipFile(path) as z:
        with z.open(z.namelist()[0]) as f:
            return parse_bybit_ob(f, K)


# ----------------------------------------------------------------------------------------------------------- grid
def cells(cfg):
    """The 240 cells in canonical order: L x gate x exit x H x fill rule."""
    out = []
    for L in cfg["latency_s"]:
        for g, q in cfg["gates"]:
            for ex in cfg["exits"]:
                for H in cfg["hold_s"]:
                    for rule in cfg["fill_rules"]:
                        out.append({"L": L, "gate": g, "q": q, "exit": ex, "H": H, "rule": rule,
                                    "name": cell_name(L, g, q, ex, H, rule),
                                    "decided": L == cfg["decided_latency_s"] and rule == cfg["primary_fill_rule"]})
    return out


def cell_name(L, g, q, ex, H, rule):
    gq = g if q is None else f"{g}{q}"
    return f"L{L}_{gq}_{ex}{H}_{rule}"


def day_start_us(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) * US


def decision_times(day, cfg):
    step = int(cfg["decision_every_s"])
    return day_start_us(day) + np.arange(0, 86_400 - END_MARGIN_S, step, dtype=np.int64) * US


def features(bk, tr, T, cfg):
    """Book validity, QI and signed flow F at times T (us), from rows with time <= T only."""
    bts = bk["ts"]
    idx = np.searchsorted(bts, T, side="right") - 1
    ok = idx >= 0
    ii = np.where(ok, idx, 0)
    if len(bts) == 0:
        z = np.zeros(len(T), bool)
        return z, np.full(len(T), np.nan), np.zeros(len(T))
    bq, aq = bk["bq"][ii], bk["aq"][ii]
    tot = bq + aq
    ok &= (T - bts[ii] <= STALE_US) & (tot > 0) & (bk["bid"][ii] > 0) & (bk["ask"][ii] > 0)
    qi = np.where(ok, bq / np.where(tot > 0, tot, 1.0), np.nan)
    lag = int(round(cfg["flow_lag_s"] * US))
    win = int(round(cfg["flow_window_s"] * US))
    cs = np.concatenate([[0.0], np.cumsum(tr["sgn"] * tr["px"] * tr["qty"])])
    hi = np.searchsorted(tr["ts"], T - lag, side="right")
    lo = np.searchsorted(tr["ts"], T - lag - win, side="right")
    F = cs[hi] - cs[lo]
    return ok, qi, F


def gate_on(kind, q, s, ok, qi, F):
    if kind == "none":
        return ok.copy()
    with np.errstate(invalid="ignore"):
        g = ok & ((qi >= q) if s > 0 else (qi <= 1 - q))
        if kind == "qi_flow":
            g &= (F > 0) if s > 0 else (F < 0)
    return g


def tick_bp(bk):
    b = np.unique(bk["bid"][np.isfinite(bk["bid"]) & (bk["bid"] > 0)])
    if len(b) < 2:
        return float("nan")
    d = np.round(np.diff(b), 12)
    d = d[d > 0]
    if not len(d):
        return float("nan")
    return float(d.min() / np.median(b) * 1e4)


# ----------------------------------------------------------------------------------------------------------- symbol-day
def simulate(bk, tr, day, cfg, cell_list, replicas=None):
    """All cells on one symbol-day. replicas: {"cells": [cell index...], "deltas_us": [...]} for the null.
    Returns a dict of numpy arrays (cache payload)."""
    dts = decision_times(day, cfg)
    ok, qi, F = features(bk, tr, dts, cfg)
    notional = float(cfg["size_usdt"])
    rest = int(cfg["max_rest_s"] * US)
    hs = np.array([int(h * US) for h in cfg["markouts_s"]], np.int64)
    rules = cfg["fill_rules"]
    args_b = (bk["ts"], bk["bid"], bk["bq"], bk["ask"], bk["aq"])
    args_t = (tr["ts"], tr["px"], tr["qty"], tr["sgn"])
    ent, tf, mk, xit = {}, {}, {}, {}
    need = {(c["L"], c["rule"], c["exit"], c["H"]) for c in cell_list}
    need_lr = {(c["L"], c["rule"]) for c in cell_list}
    need_l = {c["L"] for c in cell_list}
    nh = len(hs)
    decay = np.zeros((2, len(cfg["latency_s"]), len(rules), 2 + 2 * nh))
    for si, s in enumerate((1, -1)):
        for li, L in enumerate(cfg["latency_s"]):
            if L not in need_l:
                continue
            Lus = int(round(L * US))
            e = _entries(*args_b, *args_t, dts, s, Lus, rest, notional, STALE_US)
            ent[(s, L)] = e
            status, P, own = e[0], e[1], e[2]
            for ri, rule in enumerate(rules):
                if (L, rule) not in need_lr:
                    continue
                f = e[5] if rule == "strict_through" else e[6]
                tf[(s, L, rule)] = f
                m = _markouts(bk["ts"], bk["bid"], bk["ask"], s, P, f, hs, STALE_US)
                mk[(s, L, rule)] = m
                filled = f >= 0
                decay[si, li, ri, 0] = int((status == 2).sum())
                decay[si, li, ri, 1] = int(filled.sum())
                for k in range(nh):
                    v = m[filled, k]
                    v = v[np.isfinite(v)]
                    decay[si, li, ri, 2 + k] = v.sum()
                    decay[si, li, ri, 2 + nh + k] = len(v)
                for ex in cfg["exits"]:
                    for H in cfg["hold_s"]:
                        if (L, rule, ex, H) not in need:
                            continue
                        xit[(s, L, rule, ex, H)] = _exits(*args_b, *args_t, s, P, own, f, Lus, int(H * US),
                                                         ex == "passive_timeout", 1 if rule == "queue_depletion" else 0,
                                                         STALE_US)
    # per cell
    out_rows = {k: [] for k in ("cell", "side", "tf", "gross", "fee", "cap", "mk")}
    counts = np.zeros((len(cell_list), 2, 7), np.int64)
    fee_m, fee_t = float(cfg["maker_fee_bp"]), float(cfg["taker_fee_bp"])

    def run_cell(c, s, gate):
        e = ent[(s, c["L"])]
        f = tf[(s, c["L"], c["rule"])]
        xv, xg, xp, xb = xit[(s, c["L"], c["rule"], c["exit"], c["H"])]
        idx, cnt = _sequence(dts, gate, e[0], e[4], f, xv, xb)
        return idx, cnt, e, f, xg, xp

    for ci, c in enumerate(cell_list):
        for si, s in enumerate((1, -1)):
            g = gate_on(c["gate"], c["q"], s, ok, qi, F)
            idx, cnt, e, f, xg, xp = run_cell(c, s, g)
            counts[ci, si] = cnt
            out_rows["cell"].append(np.full(len(idx), ci, np.int16))
            out_rows["side"].append(np.full(len(idx), s, np.int8))
            out_rows["tf"].append(f[idx])
            out_rows["gross"].append(xg[idx])
            out_rows["fee"].append(np.where(xp[idx], fee_m + fee_m, fee_m + fee_t))
            out_rows["cap"].append(e[3][idx] < notional)
            out_rows["mk"].append(mk[(s, c["L"], c["rule"])][idx].astype(np.float32))
    pay = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in out_rows.items() if k != "mk"}
    pay["mk"] = np.concatenate(out_rows["mk"]) if out_rows["mk"] else np.zeros((0, nh), np.float32)
    pay["counts"] = counts
    pay["decay"] = decay
    pay["tick_bp"] = np.array([tick_bp(bk)])
    pay["n_book"] = np.array([len(bk["ts"])])
    pay["n_trades"] = np.array([len(tr["ts"])])
    pay["n_dec_ok"] = np.array([int(ok.sum())])
    if replicas and replicas["cells"]:
        rc = replicas["cells"]
        deltas = replicas["deltas_us"]
        rep = np.zeros((len(rc), len(deltas) + 1, 3))  # [n, sum net1x, sum net1x^2]; last = flipped side
        for r, d in enumerate(list(deltas) + [None]):
            if d is not None:
                okr, qir, Fr = features(bk, tr, dts - int(d), cfg)
            for a, ci in enumerate(rc):
                c = cell_list[ci]
                for s in (1, -1):
                    if d is None:
                        g = gate_on(c["gate"], c["q"], -s, ok, qi, F)
                    else:
                        g = gate_on(c["gate"], c["q"], s, okr, qir, Fr)
                    idx, cnt, e, f, xg, xp = run_cell(c, s, g)
                    net = xg[idx] - np.where(xp[idx], fee_m + fee_m, fee_m + fee_t)
                    rep[a, r, 0] += len(net)
                    rep[a, r, 1] += net.sum()
                    rep[a, r, 2] += (net * net).sum()
        pay["rep"] = rep
    return pay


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


def cluster_t_sums(n_g, s_g):
    """CR1 t from per-cluster counts and sums (clusters with n 0 dropped)."""
    n_g = np.asarray(n_g, float)
    s_g = np.asarray(s_g, float)
    keep = n_g > 0
    n_g, s_g = n_g[keep], s_g[keep]
    n = n_g.sum()
    G = len(n_g)
    if n < 2 or G < 2:
        return float("nan")
    m = s_g.sum() / n
    r = s_g - n_g * m
    V = G / (G - 1) * float(r @ r) / n ** 2
    return float(m / math.sqrt(V)) if V > 0 else float("nan")


def newey_west_t(x, lag):
    """Copy of lab/stats.py newey_west_t (Bartlett weights), applied to the fill series in time order; parity is
    tested in tests/test_c_impl_maker_lat.py. Returns t (NaN if undefined)."""
    x = np.asarray(x, dtype=float)
    ok = ~np.isnan(x)
    n = int(ok.sum())
    if n < 2:
        return float("nan")
    mu = float(x[ok].mean())
    z = np.where(ok, x - mu, 0.0)
    s = float(z @ z)
    for k in range(1, min(lag, len(z) - 1) + 1):
        s += 2.0 * (1.0 - k / (lag + 1.0)) * float(z[k:] @ z[:-k])
    if s <= n * (1e-12 * float(np.abs(x[ok]).max())) ** 2:
        return float("nan")
    return mu / float(np.sqrt(s) / n)


def _f(x, nd=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return x
    if not math.isfinite(x):
        return None
    return round(x, nd)


def cell_stats(fl, cfg):
    """fl: dict of arrays for one cell's fills (day, sym, side, tf, gross, fee, cap, mk). Returns a summary dict."""
    n = len(fl["gross"])
    out = {"fills": n}
    if n == 0:
        return out
    day = fl["day"]
    gross = fl["gross"]
    out["mean_gross_fee0"] = float(gross.mean())
    out["t_fee0"] = cluster_t(gross, day)
    for k in cfg["cost_multiples"]:
        net = gross - k * fl["fee"]
        out[f"mean_net_{k}x"] = float(net.mean())
        out[f"t_{k}x"] = cluster_t(net, day)
    o = np.argsort(fl["tf"], kind="stable")
    out["nw_t_1x"] = newey_west_t((gross - fl["fee"])[o], cfg["nw_lags"])
    for k, h in enumerate(cfg["markouts_s"]):
        v = fl["mk"][:, k].astype(float)
        v = v[np.isfinite(v)]
        out[f"mk_{h}s"] = float(v.mean()) if len(v) else float("nan")
    out["cap_share"] = float(fl["cap"].mean())
    out["passive_exit_share"] = float((fl["fee"] == 2 * cfg["maker_fee_bp"]).mean())
    out["days"] = int(len(np.unique(day)))
    out["hit"] = float(((gross - fl["fee"]) > 0).mean())
    return out


CSV_COLS = ["name", "L", "gate", "q", "exit", "H", "rule", "decided", "decisions", "skipped_busy", "orders",
            "rejected", "unfilled", "filled", "excluded", "fills", "fill_rate", "days", "mean_gross_fee0", "t_fee0",
            "mean_net_1x", "t_1x", "nw_t_1x", "mean_net_2x", "t_2x", "mean_net_3x", "t_3x", "hit", "mk_1s", "mk_5s",
            "mk_30s", "mk_120s", "cap_share", "passive_exit_share"]


class Store:
    """Concatenated fills of one split across symbol-days; day and symbol kept as small integer codes."""

    KEYS = ("side", "tf", "gross", "fee", "cap", "mk", "day", "sym")

    def __init__(self, cell_list):
        self.cells = cell_list
        self.parts = []
        self.counts = np.zeros((len(cell_list), 2, 7), np.int64)
        self.decay = None
        self.meta = []
        self.rep = []
        self.days, self.syms = [], []
        self._cat = None

    def add(self, pay, day, sym):
        n = len(pay["gross"])
        if day not in self.days:
            self.days.append(day)
        if sym not in self.syms:
            self.syms.append(sym)
        self.parts.append({"cell": pay["cell"].astype(np.int16), "side": pay["side"].astype(np.int8),
                           "tf": pay["tf"].astype(np.int64), "gross": pay["gross"].astype(float),
                           "fee": pay["fee"].astype(np.float32), "cap": pay["cap"].astype(bool),
                           "mk": pay["mk"].astype(np.float32).reshape(n, -1),
                           "day": np.full(n, self.days.index(day), np.int16),
                           "sym": np.full(n, self.syms.index(sym), np.int16)})
        self.counts += pay["counts"]
        self.decay = pay["decay"].copy() if self.decay is None else self.decay + pay["decay"]
        self.meta.append({"day": day, "sym": sym, "tick_bp": _f(pay["tick_bp"][0], 3),
                          "book_rows": int(pay["n_book"][0]), "trades": int(pay["n_trades"][0]),
                          "decisions_ok": int(pay["n_dec_ok"][0])})
        if "rep" in pay:
            self.rep.append((day, sym, pay["rep"]))
        self._cat = None

    def _finalize(self):
        if self._cat is not None:
            return
        if not self.parts:
            self._cat = ({k: np.zeros(0) for k in self.KEYS}, np.zeros(len(self.cells) + 1, int))
            return
        cell = np.concatenate([p["cell"] for p in self.parts])
        o = np.argsort(cell, kind="stable")
        cat = {k: np.concatenate([p[k] for p in self.parts])[o] for k in self.KEYS}
        bounds = np.searchsorted(cell[o], np.arange(len(self.cells) + 1))
        self.parts = []
        self._cat = (cat, bounds)

    def fills(self, ci):
        self._finalize()
        cat, b = self._cat
        if not len(cat["gross"]):
            return {k: (np.zeros((0, 4), np.float32) if k == "mk" else np.zeros(0)) for k in self.KEYS}
        return {k: v[b[ci]:b[ci + 1]] for k, v in cat.items()}


def cell_table(store, cfg, only=None):
    rows = []
    for ci, c in enumerate(store.cells):
        if only is not None and ci not in only:
            continue
        fl = store.fills(ci)
        st = cell_stats(fl, cfg)
        cnt = store.counts[ci].sum(axis=0)
        r = {**{k: c[k] for k in ("name", "L", "gate", "q", "exit", "H", "rule", "decided")},
             "decisions": int(cnt[0]), "skipped_busy": int(cnt[1]), "orders": int(cnt[2]), "rejected": int(cnt[3]),
             "unfilled": int(cnt[4]), "filled": int(cnt[5]), "excluded": int(cnt[6]),
             "fill_rate": (cnt[5] / cnt[2]) if cnt[2] else float("nan"), **st}
        r["ci"] = ci
        rows.append(r)
    return rows


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, CSV_COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (_f(r.get(k)) if isinstance(r.get(k), float) else r.get(k)) for k in CSV_COLS})


def select(rows, cfg):
    """Frozen discovery rule: decided cells with >= n fills, mean net 1x > 0, clustered t >= t_min; top 3 by t."""
    nmin, tmin = cfg["gates_disc"]
    elig = [r for r in rows if r["decided"] and r.get("fills", 0) >= nmin and r.get("mean_net_1x", -1) > 0
            and np.isfinite(r.get("t_1x", float("nan"))) and r["t_1x"] >= tmin]
    elig.sort(key=lambda r: (-r["t_1x"], r["ci"]))
    return elig[:cfg["max_selected"]], len(elig)


def passes(r, gates, cfg):
    nmin, tmin = gates
    k = cfg["decide_at_cost_multiple"]
    t = r.get("t_1x", float("nan"))
    return bool(r.get("fills", 0) >= nmin and np.isfinite(t) and t >= tmin and r.get(f"mean_net_{k}x", -1) > 0)


def null_signal(real_mean, rep_means, cfg):
    v = np.array([m if (m is not None and np.isfinite(m)) else np.inf for m in rep_means], float)
    v.sort()
    k = int(round(0.95 * cfg["null_replicas"])) - 1  # the 57th of 60 (index 56)
    return bool(np.isfinite(real_mean) and real_mean > v[k]), float(v[k])


def replica_summary(store, rc, cfg):
    """Per selected gated cell: replica pooled means (1x), the flipped-side replica's n, mean and clustered t."""
    out = {}
    R = cfg["null_replicas"]
    for a, ci in enumerate(rc):
        tot = np.zeros((R + 1, 3))
        by_day = {}
        for day, sym, rep in store.rep:
            tot += rep[a]
            by_day.setdefault(day, np.zeros(2))
            by_day[day] += rep[a, R, :2]
        means = [float(tot[r, 1] / tot[r, 0]) if tot[r, 0] else float("nan") for r in range(R)]
        days = sorted(by_day)
        flip_t = cluster_t_sums([by_day[d][0] for d in days], [by_day[d][1] for d in days])
        out[store.cells[ci]["name"]] = {
            "replica_means_1x": [_f(m) for m in means], "replica_fills": [int(tot[r, 0]) for r in range(R)],
            "flipped": {"fills": int(tot[R, 0]), "mean_net_1x": _f(tot[R, 1] / tot[R, 0]) if tot[R, 0] else None,
                        "t_1x": _f(flip_t)}}
    return out


def breakdown(store, ci, cfg):
    fl = store.fills(ci)
    out = {"by_symbol": {}, "by_side": {}}
    fee = fl["fee"]
    for key, arr in (("by_symbol", fl["sym"]), ("by_side", fl["side"])):
        for v in sorted(set(arr.tolist())):
            m = arr == v
            g = fl["gross"][m].astype(float)
            fm = fee[m].astype(float)
            label = store.syms[int(v)] if key == "by_symbol" else ("buy" if v > 0 else "sell")
            out[key][label] = {"fills": int(m.sum()), "mean_gross_fee0": _f(g.mean()),
                               "mean_net_1x": _f((g - fm).mean()), "mean_net_2x": _f((g - 2 * fm).mean()),
                               "t_1x": _f(cluster_t(g - fm, fl["day"][m]))}
    per_sd = {}
    for d, s in zip(fl["day"].tolist(), fl["sym"].tolist()):
        k = f"{store.days[int(d)]} {store.syms[int(s)]}"
        per_sd[k] = per_sd.get(k, 0) + 1
    out["fills_per_symbol_day"] = per_sd
    return out


def decay_table(store, cfg):
    """Entry-level markouts by side-pooled L and rule (every placed entry, no gate or busy rule)."""
    if store.decay is None:
        return {}
    d = store.decay.sum(axis=0)
    nh = len(cfg["markouts_s"])
    out = {}
    for li, L in enumerate(cfg["latency_s"]):
        for ri, rule in enumerate(cfg["fill_rules"]):
            v = d[li, ri]
            out[f"L{L}_{rule}"] = {"placed": int(v[0]), "filled": int(v[1]),
                                   "fill_rate": _f(v[1] / v[0]) if v[0] else None,
                                   **{f"mk_{h}s": _f(v[2 + k] / v[2 + nh + k]) if v[2 + nh + k] else None
                                      for k, h in enumerate(cfg["markouts_s"])}}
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


def _save(path, pay):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}.npz")
    np.savez_compressed(tmp, **pay)
    os.replace(tmp, path)


def _load(path):
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _sd_binance(files):
    """{(day, sym): (book zip, trades zip)} from the runner's D1 file list."""
    out = {}
    for p in files:
        name = Path(p).name
        sym, kind = name.split("-")[0], name.split("-")[1]
        day = name[len(sym) + len(kind) + 2:-4]
        out.setdefault((day, sym), {})[kind] = p
    return {k: (v["bookTicker"], v["aggTrades"]) for k, v in sorted(out.items())}


def work_binance(task):
    cfg, day, sym, bpath, tpath, cell_idx, replicas, dest = task
    t0 = time.time()
    bk = load_binance_book(ROOT / bpath)
    tr = load_binance_trades(ROOT / tpath)
    cl = [cells(cfg)[i] for i in cell_idx]
    pay = simulate(bk, tr, day, cfg, cl, replicas)
    pay["cell"] = np.asarray(cell_idx, np.int16)[pay["cell"].astype(int)] if len(pay["cell"]) else pay["cell"]
    pay["cells_idx"] = np.asarray(cell_idx, np.int16)
    _save(Path(dest), pay)
    return f"{day} {sym} {time.time() - t0:.0f}s"


def work_tardis(task):
    cfg, day, sym, qpath, tpath, cell_idx, replicas, dest = task
    t0 = time.time()
    bk = load_tardis_quotes(ROOT / qpath)
    tr = load_tardis_trades(ROOT / tpath)
    cl = [cells(cfg)[i] for i in cell_idx]
    pay = simulate(bk, tr, day, cfg, cl, replicas)
    pay["cell"] = np.asarray(cell_idx, np.int16)[pay["cell"].astype(int)] if len(pay["cell"]) else pay["cell"]
    pay["cells_idx"] = np.asarray(cell_idx, np.int16)
    _save(Path(dest), pay)
    return f"{day} {sym} {time.time() - t0:.0f}s"


def queue_cal_day(ob, tr, rpi, day, cfg):
    """Decided family (L = decided, gate none, taker 30) on a Bybit book: fills and 30 s markout under (a) strict,
    (b) queue depletion, (c) L2 FIFO with pro-rata cancels. With RPI trades excluded from fill evidence; when the file
    has RPI flags, the same with them included is reported."""
    dts = decision_times(day, cfg)
    L = int(round(cfg["decided_latency_s"] * US))
    rest = int(cfg["max_rest_s"] * US)
    H = 30 * US
    hs = np.array([30 * US], np.int64)
    bk = {"ts": ob["ts"], "bid": ob["bpx"][:, 0].copy(), "bq": np.nan_to_num(ob["bsz"][:, 0]),
          "ask": ob["apx"][:, 0].copy(), "aq": np.nan_to_num(ob["asz"][:, 0])}
    out = {}
    variants = [("excl_rpi", None if rpi is None else ~rpi)]
    if rpi is not None:
        variants.append(("incl_rpi", None))
    for vname, keep in variants:
        t = tr if keep is None else {k: v[keep] for k, v in tr.items()}
        ok = features(bk, t, dts, cfg)[0]
        res = {}
        for s in (1, -1):
            lpx = ob["bpx"] if s > 0 else ob["apx"]
            lsz = ob["bsz"] if s > 0 else ob["asz"]
            e = _entries(bk["ts"], bk["bid"], bk["bq"], bk["ask"], bk["aq"], t["ts"], t["px"], t["qty"], t["sgn"],
                         dts, s, L, rest, float(cfg["size_usdt"]), STALE_US)
            tfc = _fifo(bk["ts"], lpx, lsz, t["ts"], t["px"], t["qty"], t["sgn"], dts, s, L, e[0], e[1], e[2], e[4],
                        e[5])
            for rname, f in (("a_strict", e[5]), ("b_queue", e[6]), ("c_fifo", tfc)):
                rule = 1 if rname != "a_strict" else 0
                xv, xg, xp, xb = _exits(bk["ts"], bk["bid"], bk["bq"], bk["ask"], bk["aq"], t["ts"], t["px"],
                                        t["qty"], t["sgn"], s, e[1], e[2], f, L, H, False, rule, STALE_US)
                idx, cnt = _sequence(dts, ok, e[0], e[4], f, xv, xb)
                m = _markouts(bk["ts"], bk["bid"], bk["ask"], s, e[1], f, hs, STALE_US)[idx, 0]
                r = res.setdefault(rname, {"orders": 0, "fills": 0, "mk30_sum": 0.0, "mk30_n": 0, "gross_sum": 0.0})
                r["orders"] += int(cnt[2])
                r["fills"] += int(len(idx))
                r["mk30_sum"] += float(np.nansum(m))
                r["mk30_n"] += int(np.isfinite(m).sum())
                r["gross_sum"] += float(xg[idx].sum())
        out[vname] = res
    out["rpi_trades"] = None if rpi is None else int(rpi.sum())
    out["trades"] = int(len(tr["ts"]))
    out["book_msgs"] = int(len(ob["ts"]))
    return out


def work_queue_cal(task):
    cfg, day, sym, obpath, trpath, dest = task
    t0 = time.time()
    ob = load_bybit_ob(ROOT / obpath)
    tr, rpi = load_bybit_trades(ROOT / trpath)
    res = queue_cal_day(ob, tr, rpi, day, cfg)
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(dest) + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(res))
    os.replace(tmp, dest)
    return f"qc {day} {sym} {time.time() - t0:.0f}s"


def _warmup():
    """Compile the kernels in the parent before forking workers."""
    cfg = {"decision_every_s": 10, "flow_lag_s": 0.1, "flow_window_s": 5.0}
    bts = np.array([0, 1], np.int64)
    a = np.array([1.0, 1.0])
    tt = np.array([0], np.int64)
    tp = np.array([1.0])
    tg = np.array([1], np.int8)
    d = np.array([0], np.int64)
    e = _entries(bts, a, a, a + 1, a, tt, tp, tp, tg, d, 1, 1, 1, 1.0, STALE_US)
    _exits(bts, a, a, a + 1, a, tt, tp, tp, tg, 1, e[1], e[2], e[5], 1, 1, True, 1, STALE_US)
    _markouts(bts, a, a + 1, 1, e[1], e[5], d, STALE_US)
    _sequence(d, np.ones(1, np.bool_), e[0], e[4], e[5], np.ones(1, np.bool_), d)
    lp = np.ones((2, 2))
    _fifo(bts, lp, lp, tt, tp, tp, tg, d, 1, 1, e[0], e[1], e[2], e[4], e[5])
    _ = cfg


def _pool(fn, tasks, deadline, workers):
    """Run tasks with at most `workers` processes; stop submitting after deadline. Returns number done."""
    if not tasks:
        return 0
    import multiprocessing as mp
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
    done = 0
    it = iter(tasks)
    with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("fork")) as ex:
        live = set()
        for _ in range(workers):
            if time.time() >= deadline:
                break
            t = next(it, None)
            if t is None:
                break
            live.add(ex.submit(fn, t))
        while live:
            fin, live = wait(live, return_when=FIRST_COMPLETED)
            for fu in fin:
                _log("done " + fu.result())
                done += 1
                if time.time() < deadline:
                    t = next(it, None)
                    if t is not None:
                        live.add(ex.submit(fn, t))
    return done


def _store(cfg, cell_list, items, cache_dir):
    st = Store(cell_list)
    for day, sym in items:
        st.add(_load(cache_dir / f"{sym}_{day}.npz"), day, sym)
    return st


def _sha_text(s):
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def run(CONFIG, files, out, prereg_sha=None, limit=None):
    cfg = CONFIG
    out = Path(out)
    me = importlib.import_module("c_impl_maker_lat")  # picklable worker functions for the process pool
    if Path(me.__file__).resolve() != Path(__file__).resolve():
        raise common.LaneError("c_impl_maker_lat import resolves to another file")
    _log(f"R700 run start: lab.prereg.verify OK sha {prereg_sha}; impl {_impl_sha()}; limit {limit}")
    budget = float(os.environ.get("R700_BUDGET_S", "840"))
    workers = int(os.environ.get("R700_WORKERS", "3"))
    deadline = time.time() + budget
    cell_list = cells(cfg)
    all_idx = list(range(len(cell_list)))
    base = CACHE / _impl_sha()
    disc = _sd_binance(files["discovery"])
    val = _sd_binance(files["validation"])
    # The runner loads this file under spec_from_file_location (not in sys.modules), which numba's disk cache cannot
    # rebuild ("No module named '<dynamic>'"), so the kernels are compiled in memory (cache=False) on the imported
    # module whose functions the forked workers run; they inherit the compiled code.
    me._warmup()

    if limit is not None:  # plumbing: fill counts only, nothing written to results/
        items = list(disc.items())[:limit]
        cd = base / "plumb"
        tasks = [(cfg, d, s, b, t, all_idx, None, str(cd / f"{s}_{d}.npz")) for (d, s), (b, t) in items
                 if not (cd / f"{s}_{d}.npz").exists()]
        _pool(me.work_binance, tasks, deadline, workers)
        for (d, s), _ in items:
            p = cd / f"{s}_{d}.npz"
            if p.exists():
                pay = _load(p)
                _log(f"plumb {d} {s}: book rows {int(pay['n_book'][0])}, trades {int(pay['n_trades'][0])}, "
                     f"fills over 240 cells {len(pay['gross'])}")
        return 0

    sel_path = out / "selection.json"
    rel_sel = str(sel_path.relative_to(ROOT))
    if not sel_path.exists():
        # ---------------- phase 1: discovery only
        cd = base / "discovery"
        tasks = [(cfg, d, s, b, t, all_idx, None, str(cd / f"{s}_{d}.npz")) for (d, s), (b, t) in disc.items()
                 if not (cd / f"{s}_{d}.npz").exists()]
        _log(f"phase 1 discovery: {len(disc)} symbol-days, {len(tasks)} pending")
        _pool(me.work_binance, tasks, deadline, workers)
        left = [k for k in disc if not (cd / f"{k[1]}_{k[0]}.npz").exists()]
        if left:
            _log(f"phase 1 incomplete: {len(left)} symbol-days pending; rerun `run`")
            return 3
        st = _store(cfg, cell_list, list(disc), cd)
        rows = cell_table(st, cfg)
        write_csv(out / "discovery_cells.csv", rows)
        chosen, n_elig = select(rows, cfg)
        decided = [r for r in rows if r["decided"]]
        best0 = max(decided, key=lambda r: (r.get("mean_gross_fee0", -np.inf), -r["ci"]))
        detail = {"prereg_sha256": prereg_sha, "impl": _impl_sha(), "symbol_days": st.meta,
                  "decay_entries": decay_table(st, cfg),
                  "decided_breakdown": {r["name"]: breakdown(st, r["ci"], cfg) for r in decided},
                  "best_fee0_decided": {"name": best0["name"], "mean_gross_fee0": _f(best0.get("mean_gross_fee0")),
                                        "t_fee0": _f(best0.get("t_fee0")), "fills": best0.get("fills")}}
        (out / "discovery_detail.json").write_text(json.dumps(detail, indent=1, default=str))
        sel = {"rid": cfg["rid"], "prereg_sha256": prereg_sha, "impl": _impl_sha(),
               "rule": "decided cells (L=2 s, strict_through): fills >= 120, mean net 1x > 0, day-clustered t >= 3.5; "
                       "top 3 by t",
               "eligible": n_elig,
               "selected": [{"name": r["name"], "ci": r["ci"], "fills": r["fills"], "mean_net_1x": _f(r["mean_net_1x"]),
                             "t_1x": _f(r["t_1x"]), "mean_net_2x": _f(r["mean_net_2x"])} for r in chosen],
               "best_fee0_decided": detail["best_fee0_decided"],
               "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        sel_path.write_text(json.dumps(sel, indent=1))
        _log(f"phase 1 done: {n_elig} eligible, {len(chosen)} selected; commit {rel_sel} before the second run")
        return 0

    # ---------------- phase 2: validation, then holdout for validation passes
    if not common.committed(rel_sel):
        raise common.LaneError(f"{rel_sel} is not committed: commit the selection before validation is read")
    if (out / "verdict.json").exists():
        return _phase3_queue_cal(cfg, files, out, base, deadline, workers, me)
    sel = json.loads(sel_path.read_text())
    chosen = [s["ci"] for s in sel["selected"]]
    gated = [ci for ci in chosen if cell_list[ci]["gate"] != "none"]
    rng = np.random.default_rng(cfg["seed"])
    lo, hi = cfg["null_shift_s"]
    deltas = [int(round(x * US)) for x in rng.uniform(lo, hi, cfg["null_replicas"])]
    rep = {"cells": gated, "deltas_us": deltas}
    sel_sha = common.sha256(sel_path)[:12]
    cdv = base / f"validation_{sel_sha}"
    tasks_v = [(cfg, d, s, b, t, all_idx, rep, str(cdv / f"{s}_{d}.npz")) for (d, s), (b, t) in val.items()
               if not (cdv / f"{s}_{d}.npz").exists()]
    _log(f"phase 2: validation {len(val)} symbol-days ({len(tasks_v)} pending); selected {len(chosen)}, "
         f"gated {len(gated)}")
    _pool(me.work_binance, tasks_v, deadline, workers)
    left_v = [k for k in val if not (cdv / f"{k[1]}_{k[0]}.npz").exists()]
    if left_v:
        _log(f"phase 2 incomplete: validation {len(left_v)} pending; rerun `run`")
        return 3
    stv = _store(cfg, cell_list, list(val), cdv)
    vrows = cell_table(stv, cfg)
    vnull = replica_summary(stv, gated, cfg) if gated else {}
    vres = {}
    for ci in chosen:
        r = vrows[ci]
        ok = passes(r, cfg["gates_val"], cfg)
        sig = None
        if ci in gated:
            sig, q57 = null_signal(r.get("mean_net_1x", float("nan")),
                                   [m if m is not None else float("nan")
                                    for m in vnull[r["name"]]["replica_means_1x"]], cfg)
            vnull[r["name"]]["q57_1x"] = _f(q57)
            vnull[r["name"]]["signal"] = sig
            ok = ok and sig
        vres[r["name"]] = {"pass": bool(ok), "signal": sig}
    passed = [ci for ci in chosen if vres[cell_list[ci]["name"]]["pass"]]
    hold = [(d, s, q, t) for d, s, q, t in files["holdout"]]
    cdh = base / f"holdout_{_sha_text(json.dumps(sorted(passed)) + sel_sha)}"
    hgated = [ci for ci in passed if cell_list[ci]["gate"] != "none"]
    tasks_h = [(cfg, d, s, q, t, passed, {"cells": [passed.index(ci) for ci in hgated], "deltas_us": deltas},
                str(cdh / f"{s}_{d}.npz")) for d, s, q, t in hold if passed and not (cdh / f"{s}_{d}.npz").exists()]
    _pool(me.work_tardis, tasks_h, deadline, workers)
    left_h = [x for x in hold if passed and not (cdh / f"{x[1]}_{x[0]}.npz").exists()]
    if left_h:
        _log(f"phase 2 incomplete: holdout {len(left_h)} pending; rerun `run`")
        return 3
    # ---------------- write phase 2 results
    write_csv(out / "validation_cells.csv", vrows)
    hres, hrows_out, hnull = {}, [], {}
    if passed:
        sth = Store([cell_list[ci] for ci in passed])
        for d, s, q, t in hold:
            pay = _load(cdh / f"{s}_{d}.npz")
            pay["cell"] = np.array([passed.index(int(c)) for c in pay["cell"]], int)
            sth.add(pay, d, s)
        hrows = cell_table(sth, cfg)
        hrows_out = hrows
        write_csv(out / "holdout_cells.csv", hrows)
        hnull = replica_summary(sth, [passed.index(ci) for ci in hgated], cfg) if hgated else {}
        for r in hrows:
            ok = passes(r, cfg["gates_hold"], cfg)
            if r["name"] in hnull:
                sig, q57 = null_signal(r.get("mean_net_1x", float("nan")),
                                       [m if m is not None else float("nan")
                                        for m in hnull[r["name"]]["replica_means_1x"]], cfg)
                hnull[r["name"]]["q57_1x"] = _f(q57)
                hnull[r["name"]]["signal"] = sig
            hres[r["name"]] = {"pass": bool(ok)}
    disc_best = sel.get("best_fee0_decided", {})
    if any(v["pass"] for v in hres.values()):
        verdict = "PASS"
    elif passed:
        verdict = "WEAK"
    elif (disc_best.get("mean_gross_fee0") or -1) > 0 and (disc_best.get("t_fee0") or -1) >= 2.0:
        verdict = "BELOW_MAKER_COST"
    else:
        verdict = "NULL"
    vdetail = {"symbol_days": stv.meta, "decay_entries": decay_table(stv, cfg),
               "selected_breakdown": {cell_list[ci]["name"]: breakdown(stv, ci, cfg) for ci in chosen}}
    (out / "validation_detail.json").write_text(json.dumps(vdetail, indent=1, default=str))
    (out / "null.json").write_text(json.dumps({"deltas_s": [d / US for d in deltas], "validation": vnull,
                                               "holdout": hnull}, indent=1))
    verdict_doc = {"rid": cfg["rid"], "verdict": verdict, "prereg_sha256": prereg_sha, "impl": _impl_sha(),
                   "selection_sha256_12": sel_sha, "selected": [cell_list[ci]["name"] for ci in chosen],
                   "validation": {cell_list[ci]["name"]: {**vres[cell_list[ci]["name"]],
                                                          **{k: _f(vrows[ci].get(k)) for k in
                                                             ("fills", "mean_net_1x", "t_1x", "mean_net_2x",
                                                              "mean_net_3x", "mean_gross_fee0")}}
                                  for ci in chosen},
                   "holdout": {r["name"]: {**hres[r["name"]], **{k: _f(r.get(k)) for k in
                                                                ("fills", "mean_net_1x", "t_1x", "mean_net_2x",
                                                                 "mean_net_3x", "mean_gross_fee0")}}
                               for r in hrows_out},
                   "best_fee0_decided_discovery": disc_best,
                   "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    (out / "verdict.json").write_text(json.dumps(verdict_doc, indent=1))
    _log(f"phase 2 done: verdict {verdict}; the queue-calibration diagnostic runs on the next `run` (phase 3)")
    return 0


def _phase3_queue_cal(cfg, files, out, base, deadline, workers, me):
    """Phase 3 (READING 8): the Bybit queue-calibration diagnostic, after the verdict. Resumable; writes
    results/queue_cal.json once every pair is done."""
    if (out / "queue_cal.json").exists():
        raise common.LaneError("verdict.json and queue_cal.json exist: the lane has run")
    cdq = base / "queue_cal"
    tasks_q = [(cfg, d, s, ob, tr, str(cdq / f"{s}_{d}.json")) for d, s, ob, tr in files["queue_cal"]
               if not (cdq / f"{s}_{d}.json").exists()]
    _log(f"phase 3 queue_cal: {len(files['queue_cal'])} pairs ({len(tasks_q)} pending)")
    _pool(me.work_queue_cal, tasks_q, deadline, workers)
    left_q = [x for x in files["queue_cal"] if not (cdq / f"{x[1]}_{x[0]}.json").exists()]
    if left_q:
        _log(f"phase 3 incomplete: queue_cal {len(left_q)} pending; rerun `run`")
        return 3
    qc = {}
    tot = {}
    for d, s, ob, tr in files["queue_cal"]:
        res = json.loads((cdq / f"{s}_{d}.json").read_text())
        qc[f"{d} {s}"] = res
        for v in ("excl_rpi", "incl_rpi"):
            for rname, x in res.get(v, {}).items():
                a = tot.setdefault(v, {}).setdefault(rname, {"orders": 0, "fills": 0, "mk30_sum": 0.0, "mk30_n": 0,
                                                             "gross_sum": 0.0})
                for k in a:
                    a[k] += x[k]
    qsum = {}
    for v, rr in tot.items():
        c = rr.get("c_fifo", {}).get("fills", 0)
        qsum[v] = {rn: {"orders": x["orders"], "fills": x["fills"],
                        "mk30_mean": _f(x["mk30_sum"] / x["mk30_n"]) if x["mk30_n"] else None,
                        "gross_taker30_mean": _f(x["gross_sum"] / x["fills"]) if x["fills"] else None,
                        "fills_ratio_to_fifo": _f(x["fills"] / c) if c else None} for rn, x in rr.items()}
    (out / "queue_cal.json").write_text(json.dumps({"summary": qsum, "per_pair": qc}, indent=1))
    _log("phase 3 done: queue_cal.json written")
    return 0
