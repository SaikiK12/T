"""R701 c_leadlag_v1 implementation, called by the frozen entry point scripts/c_run_leadlag.py as
run(CONFIG, files, out, prereg_sha=..., limit=None). Written after the PREREG freeze and before any statistic;
locked with `python scripts/c_run_leadlag.py lock-impl`.

What it computes (experiments/c_leadlag_v1/PREREG.md, "Rule (closed list)"):
- Leader at each Binance aggTrade time t: the trade mid m_L(t) (mean of the last buyer- and seller-aggressor prints
  in (t - 5 s, t]) or, as a diagnostic, the bookTicker mid (last row <= t, stale > 60 s undefined) or the Tardis quote
  mid (holdout diagnostic). r_L(t) = 1e4 (m_L(t) / m_L(t - 1 s) - 1).
- Lagger: Bybit mid of the book rebuilt from ob500/ob200 (lab/c_bybit_ob.py, pinned below by sha256) after the last
  message with ts <= t; OKX trade mid (00:00-16:00 UTC only). r_B(t) the same 1 s move.
- Event: |r_L| >= theta and D r_B < theta / 2, D = sign(r_L); refractory per symbol and cell until the cell's trade
  ends; none in the last 120 s of the UTC day (OKX: none at or after 15:58 UTC).
- Form (a) taker, form (b) gated maker (strict trade-through fills on RPI = 0 Bybit trades), OKX taker diagnostic,
  the decay curve (lagger mid-to-mid catch-up after L) and the leader's own continuation.
- Gates: day-clustered CR1 t on net bp at 1x, Newey-West t (5 lags) reported; selection over the 18 decided L = 1 s
  cells; validation with the 60-replica shifted-leader null; holdout for validation passes only; frozen verdict.

Two phases (PREREG "Stop rules"): the first run computes discovery and writes results/selection.json; the second
run, refused while selection.json is absent or uncommitted, reads validation and then the holdout for validation
passes only. A run that finds results/verdict.json refuses to run again.

Long work is resumable: parsed inputs are cached per file and per-symbol-day results per phase under
data/c_cache/r701/ (keys include the source file's provenance sha256 and the code hash), so a run cut by a timeout
continues where it stopped. Nothing in the caches is a selection input until the whole split is done.

Standalone: `python scripts/c_impl_leadlag.py build-cache --split discovery` parses and caches the inputs of a split
(file parsing and row counts only, no statistic).
"""
import argparse
import gzip
import hashlib
import inspect
import json
import os
import subprocess
import sys
import time
import types
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lab import c_bybit_ob  # noqa: E402
import c_lane_common as common  # noqa: E402

LANE = "experiments/c_leadlag_v1"
CACHE = ROOT / "data" / "c_cache" / "r701"
BYBIT_OB = "lab/c_bybit_ob.py"
BYBIT_OB_SHA = "de722fc5a781273ac1137b6d6ad442f55d0a3cac4f6b6f670e54cd484c8f605b"
PROVS = ("docs/provenance/c_binance_um_tick.json", "docs/provenance/c_tardis_fom.json",
         "docs/provenance/c_bybit_okx.json")
WORKERS = 3
DAY_MS = 86_400_000.0
END_GUARD_MS = 120_000.0
OKX_KEEP_MS = 16 * 3_600_000.0                 # OKX file D covers D-1 16:00Z .. D 16:00Z: keep D 00:00-16:00Z
OKX_LAST_EVENT_MS = 15 * 3_600_000.0 + 58 * 60_000.0
STALE_QUOTE_MS = 60_000.0
LEADER_WINDOW_MS = 1000.0
NAN = float("nan")

SIG_TRADE, SIG_BT, SIG_TARDIS = "trade_mid", "bookticker_mid", "tardis_mid"
TAKER, MAKER = "taker_lagger", "maker_gate_lagger"


# ----------------------------------------------------------------------------------------------- cells and fees
def all_cells(cfg):
    """The 270 counted cells: (signal, lagger, form, theta, L, H)."""
    out = []
    th, ls, hs = cfg["theta_bp"], cfg["latency_s"], cfg["hold_s"]
    for sig, lag, forms in ((SIG_TRADE, "bybit", cfg["forms"]), (SIG_TRADE, "okx", [TAKER]),
                            (SIG_BT, "bybit", cfg["forms"])):
        for form in forms:
            for t in th:
                for L in ls:
                    for H in hs:
                        out.append((sig, lag, form, float(t), float(L), float(H)))
    return out


def fee_bp(cfg, lagger, form):
    f = cfg["bybit_fee_bp"] if lagger == "bybit" else cfg["okx_fee_bp"]
    if form == TAKER:
        return 2.0 * f["taker"]
    return f["maker"] + f["taker"]


def year_bucket(cfg, day):
    for k, (a, b) in cfg["year_buckets"].items():
        if a <= day < b:
            return k
    return "other"


def day_ms(day):
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000.0


# ----------------------------------------------------------------------------------------------- loaders + cache
def _open_text_first_line(path):
    path = str(path)
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            with z.open(z.namelist()[0]) as f:
                return f.readline().decode("utf-8", "replace")
    with gzip.open(path, "rt") as f:
        return f.readline()


def _read_csv(path, default_names, usecols, dtype=None):
    first = _open_text_first_line(path).strip()
    has_header = not first[:1].isdigit()
    if has_header:
        return pd.read_csv(path, usecols=usecols, dtype=dtype)
    return pd.read_csv(path, header=None, names=default_names, usecols=usecols, dtype=dtype)


AGG_NAMES = ["agg_trade_id", "price", "quantity", "first_trade_id", "last_trade_id", "transact_time", "is_buyer_maker"]
BT_NAMES = ["update_id", "best_bid_price", "best_bid_qty", "best_ask_price", "best_ask_qty", "transaction_time",
            "event_time"]


def _bool(s):
    if s.dtype == bool:
        return s.to_numpy()
    return s.astype(str).str.strip().str.lower().eq("true").to_numpy()


def load_agg(path):
    df = _read_csv(path, AGG_NAMES, ["price", "transact_time", "is_buyer_maker"])
    t = df["transact_time"].to_numpy(dtype=np.float64)
    o = np.argsort(t, kind="stable")
    return {"t": t[o], "p": df["price"].to_numpy(dtype=np.float64)[o],
            "buy": ~_bool(df["is_buyer_maker"])[o]}          # is_buyer_maker false = buyer aggressor


def load_bt(path):
    df = _read_csv(path, BT_NAMES, ["best_bid_price", "best_ask_price", "event_time"])
    t = df["event_time"].to_numpy(dtype=np.float64)
    b = df["best_bid_price"].to_numpy(dtype=np.float64)
    a = df["best_ask_price"].to_numpy(dtype=np.float64)
    o = np.argsort(t, kind="stable")
    t, b, a = t[o], b[o], a[o]
    mid = np.where((b > 0) & (a > b), (a + b) / 2.0, NAN)
    return {"t": t, "mid": mid}


def load_tardis(path):
    df = pd.read_csv(path, usecols=["timestamp", "bid_price", "ask_price"])
    t = df["timestamp"].to_numpy(dtype=np.float64) / 1000.0
    b = df["bid_price"].to_numpy(dtype=np.float64)
    a = df["ask_price"].to_numpy(dtype=np.float64)
    o = np.argsort(t, kind="stable")
    t, b, a = t[o], b[o], a[o]
    return {"t": t, "mid": np.where((b > 0) & (a > b), (a + b) / 2.0, NAN)}


def load_book(path):
    st = {}
    r = c_bybit_ob.read_zip(path, stats=st)
    return {"ts": r["ts"].astype(np.float64), "bid": r["bid"], "bsz": r["bsz"], "ask": r["ask"], "asz": r["asz"],
            "n_messages": np.full(len(r["ts"]), st.get("messages", 0), dtype=np.int64),
            "n_snapshots": np.full(len(r["ts"]), st.get("snapshots", 0), dtype=np.int64)}


def load_bybit_trades(path):
    first = _open_text_first_line(path)
    cols = ["timestamp", "price", "size"] + (["RPI"] if "RPI" in [x.strip() for x in first.split(",")] else [])
    df = pd.read_csv(path, usecols=cols)
    t = df["timestamp"].to_numpy(dtype=np.float64) * 1000.0
    o = np.argsort(t, kind="stable")
    rpi = df["RPI"].fillna(0).to_numpy(dtype=np.int8) if "RPI" in df.columns else np.zeros(len(t), np.int8)
    return {"t": t[o], "p": df["price"].to_numpy(dtype=np.float64)[o], "rpi": rpi[o]}


def load_okx(path):
    first = _open_text_first_line(path)
    cols = ["side", "price", "created_time"] + (["source"] if "source" in [x.strip() for x in first.split(",")]
                                                 else [])
    df = pd.read_csv(path, usecols=cols)
    t = df["created_time"].to_numpy(dtype=np.float64)
    o = np.argsort(t, kind="stable")
    src = df["source"].fillna(0).to_numpy(dtype=np.int8) if "source" in df.columns else np.zeros(len(t), np.int8)
    return {"t": t[o], "p": df["price"].to_numpy(dtype=np.float64)[o],
            "buy": df["side"].astype(str).str.lower().eq("buy").to_numpy()[o], "source": src[o]}


LOADERS = {"agg": load_agg, "bt": load_bt, "tardis": load_tardis, "book": load_book, "btr": load_bybit_trades,
           "okx": load_okx}
_PROV = {}


def _src_sha(rel):
    if not _PROV:
        for p in PROVS:
            doc = json.loads((ROOT / p).read_text())
            for k, v in doc["files"].items():
                if v.get("status") == "ok":
                    _PROV[k] = v["sha256"]
    return _PROV[rel]


def _code_key(kind):
    src = inspect.getsource(LOADERS[kind]) + inspect.getsource(_read_csv) + inspect.getsource(_bool)
    if kind == "book":
        src += common.sha256(ROOT / BYBIT_OB)
    return hashlib.sha256(src.encode()).hexdigest()[:10]


def cached(kind, rel):
    """Parsed arrays of one input file, cached as parquet keyed on its provenance sha256 and the parser code."""
    p = CACHE / kind / f"{Path(rel).name}.{_src_sha(rel)[:16]}.{_code_key(kind)}.parquet"
    if p.exists():
        df = pd.read_parquet(p)
        return {c: df[c].to_numpy() for c in df.columns}
    d = LOADERS[kind](ROOT / rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".tmp{os.getpid()}")
    pd.DataFrame(d).to_parquet(tmp, index=False)
    os.replace(tmp, p)
    return d


# ----------------------------------------------------------------------------------------------- series
class TradeMid:
    """Last buyer- and seller-aggressor prints; mid defined when both are inside (x - window, x]."""

    def __init__(self, t, p, buy, window_ms=5000.0):
        t = np.asarray(t, dtype=np.float64)
        o = np.argsort(t, kind="stable")
        t, p, buy = t[o], np.asarray(p, dtype=np.float64)[o], np.asarray(buy, dtype=bool)[o]
        n = len(t)
        idx = np.arange(n)
        ib = np.maximum.accumulate(np.where(buy, idx, -1)) if n else idx
        is_ = np.maximum.accumulate(np.where(~buy, idx, -1)) if n else idx
        last = np.r_[t[1:] != t[:-1], True] if n else np.zeros(0, bool)
        self.T = t[last]
        ib, is_ = ib[last], is_[last]
        self.bp = np.where(ib >= 0, p[np.maximum(ib, 0)], NAN) if n else np.zeros(0)
        self.bt = np.where(ib >= 0, t[np.maximum(ib, 0)], NAN) if n else np.zeros(0)
        self.sp = np.where(is_ >= 0, p[np.maximum(is_, 0)], NAN) if n else np.zeros(0)
        self.st = np.where(is_ >= 0, t[np.maximum(is_, 0)], NAN) if n else np.zeros(0)
        self.w = float(window_ms)

    def _i(self, x):
        i = np.searchsorted(self.T, x, side="right") - 1
        return i >= 0, np.maximum(i, 0)

    def side(self, x, buy):
        """Last buyer- (buy True) or seller-aggressor price at or before x, within the window; NaN otherwise."""
        x = np.asarray(x, dtype=np.float64)
        ok, i = self._i(x)
        if len(self.T) == 0:
            return np.full(x.shape, NAN)
        buy = np.broadcast_to(np.asarray(buy, dtype=bool), x.shape)
        pt = np.where(buy, self.bt[i], self.st[i])
        pp = np.where(buy, self.bp[i], self.sp[i])
        ok = ok & (pt > x - self.w)
        return np.where(ok, pp, NAN)

    def mid(self, x):
        x = np.asarray(x, dtype=np.float64)
        if len(self.T) == 0:
            return np.full(x.shape, NAN)
        ok, i = self._i(x)
        ok = ok & (self.bt[i] > x - self.w) & (self.st[i] > x - self.w)
        return np.where(ok, (self.bp[i] + self.sp[i]) / 2.0, NAN)


class QuoteMid:
    """Last quote mid at or before x; undefined when older than stale_ms."""

    def __init__(self, t, mid, stale_ms=STALE_QUOTE_MS):
        self.T = np.asarray(t, dtype=np.float64)
        self.m = np.asarray(mid, dtype=np.float64)
        self.stale = stale_ms

    def mid(self, x):
        x = np.asarray(x, dtype=np.float64)
        if len(self.T) == 0:
            return np.full(x.shape, NAN)
        i = np.searchsorted(self.T, x, side="right") - 1
        ok = i >= 0
        i = np.maximum(i, 0)
        ok = ok & (x - self.T[i] <= self.stale)
        return np.where(ok, self.m[i], NAN)


class Book:
    """Top of book after the last update with ts <= x. Crossed or one-sided rows are undefined (NaN)."""

    def __init__(self, ts, bid, ask, bsz=None, asz=None):
        self.ts = np.asarray(ts, dtype=np.float64)
        bid = np.asarray(bid, dtype=np.float64)
        ask = np.asarray(ask, dtype=np.float64)
        good = (bid > 0) & (ask > bid)
        self.n_bad = int((~good).sum())
        self.bid = np.where(good, bid, NAN)
        self.ask = np.where(good, ask, NAN)
        self.bsz = np.where(good, bsz, NAN) if bsz is not None else np.full(len(bid), NAN)
        self.asz = np.where(good, asz, NAN) if asz is not None else np.full(len(bid), NAN)

    def _i(self, x):
        i = np.searchsorted(self.ts, x, side="right") - 1
        return i >= 0, np.maximum(i, 0)

    def touch(self, x, ask_side):
        x = np.asarray(x, dtype=np.float64)
        ok, i = self._i(x)
        v = np.where(np.broadcast_to(ask_side, x.shape), self.ask[i], self.bid[i])
        return np.where(ok, v, NAN)

    def touch_size(self, x, ask_side):
        x = np.asarray(x, dtype=np.float64)
        ok, i = self._i(x)
        v = np.where(np.broadcast_to(ask_side, x.shape), self.asz[i], self.bsz[i])
        return np.where(ok, v, NAN)

    def mid(self, x):
        x = np.asarray(x, dtype=np.float64)
        ok, i = self._i(x)
        return np.where(ok, (self.bid[i] + self.ask[i]) / 2.0, NAN)


class Shifted:
    """Leader series moved later by off ms: value at x is the original's at x - off (the null)."""

    def __init__(self, s, off):
        self.s, self.off = s, float(off)

    def mid(self, x):
        return self.s.mid(np.asarray(x, dtype=np.float64) - self.off)


def bp(a, b):
    """1e4 (b / a - 1)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return 1e4 * (b / a - 1.0)


# ----------------------------------------------------------------------------------------------- simulators
@njit
def _asof(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        m = (lo + hi) // 2
        if a[m] <= x:
            lo = m + 1
        else:
            hi = m
    return lo - 1


@njit
def _first_ge(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        m = (lo + hi) // 2
        if a[m] < x:
            lo = m + 1
        else:
            hi = m
    return lo


@njit
def accept_fixed(ct, dur):
    """Refractory: accept candidate i when its time is after the previous accepted trade's end (t + dur)."""
    out = np.empty(len(ct), np.int64)
    k = 0
    end = -1e300
    for i in range(len(ct)):
        if ct[i] > end:
            out[k] = i
            k += 1
            end = ct[i] + dur
    return out[:k]


@njit
def maker_sim(ct, cd, bts, bid, ask, tt, tp, L, H):
    """Form (b). Order at the side-D touch of the book at t, live from t + L (rejected if it would cross then),
    cancelled at s + L when an update at s > t shows the touch moved away, or at t + L + H; filled at its price by the
    first trade strictly through it in [t + L, cancel); closed at the opposite touch of the book at t_f + H + L.
    status: 0 undefined book, 1 rejected, 2 unfilled, 3 filled (scored), 4 filled with undefined exit book."""
    n = len(ct)
    idx = np.empty(n, np.int64)
    status = np.zeros(n, np.int8)
    P = np.full(n, np.nan)
    tf = np.full(n, np.nan)
    gross = np.full(n, np.nan)
    wb = np.full(n, np.nan)
    cc = np.full(n, np.nan)
    k = 0
    end = -1e300
    nb = len(bts)
    for i in range(n):
        t = ct[i]
        if t <= end:
            continue
        d = cd[i]
        idx[k] = i
        i0 = _asof(bts, t)
        if i0 < 0 or not (bid[i0] < ask[i0]):
            status[k] = 0
            end = t
            k += 1
            continue
        p = bid[i0] if d > 0 else ask[i0]
        P[k] = p
        j = _asof(bts, t + L)
        if not (bid[j] < ask[j]):
            status[k] = 0
            end = t + L
            k += 1
            continue
        if (d > 0 and ask[j] <= p) or (d < 0 and bid[j] >= p):
            status[k] = 1
            end = t + L
            k += 1
            continue
        c = t + L + H
        m = i0 + 1
        while m < nb and bts[m] < t + H:
            if d > 0:
                if bid[m] > p:
                    c = bts[m] + L
                    break
            else:
                if ask[m] < p:
                    c = bts[m] + L
                    break
            m += 1
        cc[k] = c
        q = _first_ge(tt, t + L)
        f = -1.0
        while q < len(tt) and tt[q] < c:
            if (d > 0 and tp[q] < p) or (d < 0 and tp[q] > p):
                f = tt[q]
                break
            q += 1
        if f >= 0.0:
            x = _asof(bts, f + H + L)
            tf[k] = f
            if bid[x] < ask[x]:
                ex = bid[x] if d > 0 else ask[x]
                gross[k] = d * 1e4 * (ex - p) / p
                status[k] = 3
            else:
                status[k] = 4
            end = f + H + L
        else:
            x = _asof(bts, c + H + L)
            if bid[x] < ask[x]:
                ex = bid[x] if d > 0 else ask[x]
                wb[k] = d * 1e4 * (ex - p) / p
            status[k] = 2
            end = c
        k += 1
    return idx[:k], status[:k], P[:k], tf[:k], gross[:k], wb[:k], cc[:k]


# ----------------------------------------------------------------------------------------------- one symbol-day
COLS = ["signal", "lagger", "form", "theta", "L", "H", "t", "d", "status", "gross", "wb", "catch", "pre", "lcont",
        "lmove", "cover"]


SIGNALS, LAGGERS, FORMS = [SIG_TRADE, SIG_BT, SIG_TARDIS], ["bybit", "okx"], [TAKER, MAKER]


def _cat(v, cats, n):
    return pd.Categorical.from_codes(np.full(n, cats.index(v), dtype=np.int8), categories=cats)


def leader_series(D, signal):
    memo = D.setdefault("_leaders", {})
    if signal not in memo:
        memo[signal] = _leader_series(D, signal)
    return memo[signal]


def _leader_series(D, signal):
    if signal == SIG_TRADE:
        a = D["agg"]
        return TradeMid(a["t"], a["p"], a["buy"], D.get("trade_mid_window_ms", 5000.0))
    q = D.get("bt") if signal == SIG_BT else D.get("tardis")
    if q is None:
        return None
    return QuoteMid(q["t"], q["mid"])


def eval_day(D, cells, cfg, shift_ms=0.0):
    """Event-level outcomes of one symbol-day for the given cells. D: arrays from load_day (or synthetic).
    shift_ms moves the leader (series and event times) later by shift_ms against the real lagger (the null)."""
    day0 = D["day_start"]
    size = cfg.get("size_usdt", 1000.0)
    groups = {}
    for c in cells:
        groups.setdefault((c[0], c[1]), []).append(c)
    frames = []
    if "_ev_times" not in D:                                                 # unique Binance aggTrade times
        D["_ev_times"] = np.unique(np.asarray(D["agg"]["t"], dtype=np.float64))
    ev_times = D["_ev_times"]
    for (sig, lag), cs in groups.items():
        base = leader_series(D, sig)
        if base is None:
            continue
        lead = Shifted(base, shift_ms)
        te = ev_times + shift_ms
        if lag == "bybit":
            book = D["book_obj"]
            lagmid = book.mid
            te = te[(te >= day0) & (te < day0 + DAY_MS - END_GUARD_MS)]
        else:
            if D.get("okx_obj") is None:
                continue
            okx = D["okx_obj"]
            lagmid = okx.mid
            te = te[(te >= day0) & (te < day0 + OKX_LAST_EVENT_MS)]
        rL = bp(lead.mid(te - LEADER_WINDOW_MS), lead.mid(te))
        rB = bp(lagmid(te - LEADER_WINDOW_MS), lagmid(te))
        dirn = np.sign(rL)
        ok = np.isfinite(rL) & np.isfinite(rB)
        for theta in sorted({c[3] for c in cs}):
            with np.errstate(invalid="ignore"):
                cand = ok & (np.abs(rL) >= theta) & (dirn * rB < theta / 2.0)
            ct, cd = te[cand], dirn[cand]
            crl = np.abs(rL[cand])
            for c in cs:
                if c[3] != theta:
                    continue
                form, L, H = c[2], c[4] * 1000.0, c[5] * 1000.0
                if form == TAKER:
                    k = accept_fixed(ct, L + H)
                    t, d = ct[k], cd[k]
                    up = d > 0
                    if lag == "bybit":
                        entry = book.touch(t + L, up)
                        exit_ = book.touch(t + L + H, ~up)
                        cover = book.touch_size(t + L, up) * entry >= size
                    else:
                        entry = okx.side(t + L, up)
                        exit_ = okx.side(t + L + H, ~up)
                        cover = np.full(len(t), np.nan)
                    gross = d * bp(entry, exit_)
                    status = np.where(np.isfinite(gross), 3, 0).astype(np.int8)
                    m1, m2 = lagmid(t + L), lagmid(t + L + H)
                    catch = d * bp(m1, m2)
                    pre = d * bp(lagmid(t), m1)
                    lcont = d * bp(lead.mid(t + L), lead.mid(t + L + H))
                    wb = np.full(len(t), np.nan)
                    lmove = crl[k]
                else:
                    btr = D["btr_fill"]
                    k, status, P, tf, gross, wb, cc = maker_sim(np.ascontiguousarray(ct), np.ascontiguousarray(cd),
                                                                book.ts, book.bid, book.ask, btr["t"], btr["p"],
                                                                L, H)
                    t, d = ct[k], cd[k]
                    nan = np.full(len(t), np.nan)
                    catch, pre, lcont, cover = nan, nan, nan, nan
                    lmove = crl[k]
                n = len(t)
                frames.append(pd.DataFrame({
                    "signal": _cat(sig, SIGNALS, n), "lagger": _cat(lag, LAGGERS, n), "form": _cat(form, FORMS, n),
                    "theta": np.full(n, theta),
                    "L": np.full(n, c[4]), "H": np.full(n, c[5]), "t": t, "d": d.astype(np.int8),
                    "status": status.astype(np.int8), "gross": gross, "wb": wb, "catch": catch, "pre": pre,
                    "lcont": lcont, "lmove": lmove, "cover": np.asarray(cover, dtype=float)}))
    if not frames:
        return pd.DataFrame({c: [] for c in COLS})
    return pd.concat(frames, ignore_index=True)


def prepare(D):
    """Objects shared by every cell of a symbol-day (book, fill-evidence trades, OKX series)."""
    b = D["book"]
    D["book_obj"] = Book(b["ts"], b["bid"], b["ask"], b.get("bsz"), b.get("asz"))
    tr = D["btr"]
    keep = tr["rpi"] == 0                         # RPI = 1 trades are not fill evidence
    D["btr_fill"] = {"t": np.ascontiguousarray(tr["t"][keep]), "p": np.ascontiguousarray(tr["p"][keep])}
    o = D.get("okx")
    if o is not None:
        w = (o["t"] >= D["day_start"]) & (o["t"] < D["day_start"] + OKX_KEEP_MS)
        D["okx_obj"] = TradeMid(o["t"][w], o["p"][w], o["buy"][w], D.get("trade_mid_window_ms", 5000.0))
    else:
        D["okx_obj"] = None
    return D


def load_day(r, want_bt=True, want_tardis=False):
    D = {"day": r["day"], "sym": r["sym"], "day_start": day_ms(r["day"])}
    D["agg"] = cached("agg", r["leader_trades"])
    D["book"] = cached("book", r["bybit_book"])
    D["btr"] = cached("btr", r["bybit_trades"])
    D["okx"] = cached("okx", r["okx_trades"]) if r.get("okx_trades") else None
    D["bt"] = cached("bt", r["leader_book"]) if (want_bt and r.get("leader_book")) else None
    D["tardis"] = cached("tardis", r["tardis_quotes"]) if (want_tardis and r.get("tardis_quotes")) else None
    return prepare(D)


def day_meta(D):
    tr, o = D["btr"], D.get("okx")
    m = {"day": D["day"], "sym": D["sym"], "binance_aggtrades": int(len(D["agg"]["t"])),
         "bybit_book_rows": int(len(D["book"]["ts"])),
         "bybit_book_messages": int(D["book"]["n_messages"][0]) if len(D["book"].get("n_messages", [])) else None,
         "bybit_book_snapshots": int(D["book"]["n_snapshots"][0]) if len(D["book"].get("n_snapshots", [])) else None,
         "bybit_book_undefined_rows": int(D["book_obj"].n_bad), "bybit_trades": int(len(tr["t"])),
         "bybit_rpi_trades": int((tr["rpi"] != 0).sum()),
         "okx_trades_kept": int(len(D["okx_obj"].T)) if D.get("okx_obj") is not None else 0,
         "okx_source_nonzero": int((o["source"] != 0).sum()) if o is not None else 0,
         "bookticker_rows": int(len(D["bt"]["t"])) if D.get("bt") is not None else 0,
         "tardis_rows": int(len(D["tardis"]["t"])) if D.get("tardis") is not None else 0}
    return m


# ----------------------------------------------------------------------------------------------- statistics
def cr1_t(x, g):
    """mean / CR1 cluster-robust standard error (clusters g)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return NAN
    m = x.mean()
    _, inv = np.unique(np.asarray(g), return_inverse=True)
    G = inv.max() + 1
    if G < 2:
        return NAN
    s = np.bincount(inv, weights=x - m, minlength=G)
    var = G / (G - 1.0) * float((s ** 2).sum()) / n ** 2
    return m / np.sqrt(var) if var > 0 else NAN


def nw_t(x, lags=5):
    """mean / Newey-West (Bartlett) standard error."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return NAN
    e = x - x.mean()
    v = float(e @ e) / n
    for k in range(1, min(lags, n - 1) + 1):
        v += 2.0 * (1.0 - k / (lags + 1.0)) * float(e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else NAN


def cell_stats(df, fee, cfg):
    """df: event rows of one cell (all symbol-days of a split). Observation = status 3 (scored trade/fill)."""
    obs = df[(df["status"] == 3) & np.isfinite(df["gross"])].sort_values(["day", "t"])
    x = obs["gross"].to_numpy()
    n = len(x)
    out = {"events": int(len(df)), "n": int(n), "days": int(obs["day"].nunique()) if n else 0}
    out["mean_gross"] = float(x.mean()) if n else NAN
    for k in cfg["cost_multiples"]:
        out[f"mean_net_{k}x"] = float(x.mean() - k * fee) if n else NAN
    net1 = x - fee
    out["t_cr1"] = float(cr1_t(net1, obs["day"].to_numpy())) if n else NAN
    out["t_nw"] = float(nw_t(net1, cfg["nw_lags"])) if n else NAN
    out["hit_net_1x"] = float((net1 > 0).mean()) if n else NAN
    out["worst_net_1x"] = float(net1.min()) if n else NAN
    if len(df) and df["form"].iloc[0] == MAKER:
        st = df["status"].to_numpy()
        out.update({"orders": int(len(df)), "undefined": int((st == 0).sum()), "rejected": int((st == 1).sum()),
                    "unfilled": int((st == 2).sum()), "filled": int(((st == 3) | (st == 4)).sum()),
                    "fill_rate": float(((st == 3) | (st == 4)).sum() / max(1, ((st >= 2)).sum())),
                    "unfilled_wouldbe_gross": float(np.nanmean(df.loc[st == 2, "wb"])) if (st == 2).any() and
                    np.isfinite(df.loc[st == 2, "wb"]).any() else NAN})
    else:
        cv = df["cover"].to_numpy(dtype=float)
        out["touch_covers_size"] = float(np.nanmean(cv)) if np.isfinite(cv).any() else NAN
    return out


def cells_table(ev, cfg, split):
    rows = []
    for key, g in ev.groupby(["signal", "lagger", "form", "theta", "L", "H"], sort=True, observed=True):
        s = cell_stats(g, fee_bp(cfg, key[1], key[2]), cfg)
        rows.append({"split": split, "signal": key[0], "lagger": key[1], "form": key[2], "theta": key[3],
                     "L": key[4], "H": key[5], "fee_1x_bp": fee_bp(cfg, key[1], key[2]), **s})
    return pd.DataFrame(rows)


def decay_table(ev, cfg, split):
    tk = ev[(ev["form"] == TAKER) & np.isfinite(ev["catch"])]
    rows = []
    for keys in (["signal", "lagger", "theta", "L", "H", "year_bucket"],
                 ["signal", "lagger", "theta", "L", "H", "year_bucket", "sym"]):
        for key, g in tk.groupby(keys, sort=True, observed=True):
            g = g.sort_values(["day", "t"])
            x = g["catch"].to_numpy()
            rec = dict(zip(keys, key))
            rec.setdefault("sym", "ALL")
            rec.update({"split": split, "n": int(len(x)), "days": int(g["day"].nunique()),
                        "mean_catchup_bp": float(x.mean()), "median_catchup_bp": float(np.median(x)),
                        "t_cr1": float(cr1_t(x, g["day"].to_numpy())), "t_nw": float(nw_t(x, cfg["nw_lags"])),
                        "mean_pre_bp": float(np.nanmean(g["pre"])) if np.isfinite(g["pre"]).any() else NAN,
                        "mean_leader_move_bp": float(np.nanmean(g["lmove"])),
                        "mean_leader_cont_bp": float(np.nanmean(g["lcont"])) if np.isfinite(g["lcont"]).any()
                        else NAN})
            rows.append(rec)
    cols = ["split", "year_bucket", "signal", "lagger", "sym", "theta", "L", "H", "n", "days", "mean_catchup_bp",
            "median_catchup_bp", "t_cr1", "t_nw", "mean_pre_bp", "mean_leader_move_bp", "mean_leader_cont_bp"]
    return pd.DataFrame(rows, columns=cols)


# ----------------------------------------------------------------------------------------------- workers
def _impl_key():
    h = hashlib.sha256()
    h.update(Path(__file__).read_bytes())
    h.update((ROOT / BYBIT_OB).read_bytes())
    return h.hexdigest()[:12]


def _cell_tag(cells):
    return hashlib.sha256(json.dumps(sorted(cells)).encode()).hexdigest()[:10]


def _day_job(args):
    """Evaluate cells on one symbol-day; cached as parquet (resumable)."""
    r, cells, cfg, phase, want_bt, want_tardis = args
    p = CACHE / "days" / phase / f"{r['sym']}_{r['day']}.{_impl_key()}.{_cell_tag(cells)}.parquet"
    pm = p.with_suffix(".meta.json")
    if p.exists() and pm.exists():
        return str(p)
    D = load_day(r, want_bt=want_bt, want_tardis=want_tardis)
    D["trade_mid_window_ms"] = cfg["trade_mid_window_s"] * 1000.0
    ev = eval_day(D, cells, cfg)
    ev["day"] = r["day"]
    ev["sym"] = r["sym"]
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".tmp{os.getpid()}")
    ev.to_parquet(tmp, index=False)
    os.replace(tmp, p)
    pm.write_text(json.dumps(day_meta(D)))
    return str(p)


def null_offsets_ms(cfg):
    rng = np.random.default_rng(cfg["seed"])
    lo, hi = cfg["null_shift_s"]
    return rng.uniform(lo, hi, cfg["null_replicas"]) * 1000.0


def _null_job(args):
    """Per replica and cell: sum and count of scored gross bp on one symbol-day with the leader shifted."""
    r, cells, cfg, phase, signal_override = args
    p = CACHE / "null" / phase / f"{r['sym']}_{r['day']}.{_impl_key()}.{_cell_tag(cells)}.json"
    if p.exists():
        return json.loads(p.read_text())
    D = load_day(r, want_bt=False, want_tardis=signal_override == SIG_TARDIS)
    D["trade_mid_window_ms"] = cfg["trade_mid_window_s"] * 1000.0
    out = {"sum": [], "n": []}
    for off in null_offsets_ms(cfg):
        ev = eval_day(D, cells, cfg, shift_ms=off)
        s_row, n_row = [], []
        for c in cells:
            g = ev[(ev["signal"] == c[0]) & (ev["lagger"] == c[1]) & (ev["form"] == c[2]) & (ev["theta"] == c[3])
                   & (ev["L"] == c[4]) & (ev["H"] == c[5]) & (ev["status"] == 3)]
            x = g["gross"].to_numpy()
            x = x[np.isfinite(x)]
            s_row.append(float(x.sum()))
            n_row.append(int(len(x)))
        out["sum"].append(s_row)
        out["n"].append(n_row)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out))
    return out


def _register_module():
    """The frozen runner loads this file with spec_from_file_location without adding it to sys.modules, so worker
    processes could not unpickle its functions by name. Register a module object that holds this file's globals."""
    m = sys.modules.get(__name__)
    if m is None or getattr(m, "_day_job", None) is not _day_job:
        mod = types.ModuleType(__name__)
        mod.__dict__.update(globals())
        sys.modules[__name__] = mod


def _pool_map(fn, jobs):
    if len(jobs) <= 1:
        return [fn(j) for j in jobs]
    _register_module()
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        return list(ex.map(fn, jobs))


def eval_split(rows, cells, cfg, phase, want_bt, want_tardis=False):
    jobs = [(r, cells, cfg, phase, want_bt, want_tardis) for r in rows]
    paths = _pool_map(_day_job, jobs)
    ev = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    ev["year_bucket"] = [year_bucket(cfg, d) for d in ev["day"]]
    meta = [json.loads(Path(p).with_suffix(".meta.json").read_text()) for p in paths]
    return ev, meta


def null_means(rows, cells, cfg, phase):
    """Mean net bp at 1x per replica and cell, pooled over the split's symbol-days."""
    res = _pool_map(_null_job, [(r, cells, cfg, phase, None) for r in rows])
    S = np.sum([np.asarray(x["sum"]) for x in res], axis=0)
    N = np.sum([np.asarray(x["n"]) for x in res], axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        M = S / N
    fees = np.array([fee_bp(cfg, c[1], c[2]) for c in cells])
    return M - fees[None, :], N


def null_signal(real_mean_net, replica_means):
    """SIGNAL when the real mean net at 1x exceeds the 57th of the 60 sorted replica means (p <= 0.05)."""
    rep = np.sort(np.where(np.isfinite(replica_means), replica_means, -np.inf))
    k = int(np.ceil(0.95 * len(rep))) - 1          # 60 replicas -> index 56, the 57th
    return bool(real_mean_net > rep[k]), float(rep[k])


# ----------------------------------------------------------------------------------------------- decisions
def select(disc_cells, cfg):
    n_min, t_min = cfg["gates_disc"]
    d = disc_cells[(disc_cells["signal"] == SIG_TRADE) & (disc_cells["lagger"] == "bybit")
                   & (disc_cells["L"] == cfg["decided_latency_s"])].copy()
    d["eligible"] = (d["n"] >= n_min) & (d["mean_net_1x"] > 0) & (d["t_cr1"] >= t_min)
    sel = d[d["eligible"]].sort_values("t_cr1", ascending=False).head(cfg["max_selected"])
    return d, sel


def below_cost_stat(disc_decay, cfg):
    d = disc_decay[(disc_decay["signal"] == SIG_TRADE) & (disc_decay["lagger"] == "bybit")
                   & (disc_decay["L"] == cfg["decided_latency_s"]) & (disc_decay["sym"] == "ALL")]
    if d.empty:
        return {"theta": None, "H": None, "mean_catchup_bp": NAN, "t_cr1": NAN, "holds": False}
    b = d.sort_values("mean_catchup_bp", ascending=False).iloc[0]
    return {"theta": float(b["theta"]), "H": float(b["H"]), "mean_catchup_bp": float(b["mean_catchup_bp"]),
            "t_cr1": float(b["t_cr1"]), "n": int(b["n"]),
            "holds": bool(b["mean_catchup_bp"] > 0 and b["t_cr1"] >= 2.0)}


def gate(stats, n_min, t_min, k_decide):
    return bool(stats["n"] >= n_min and np.isfinite(stats["t_cr1"]) and stats["t_cr1"] >= t_min
                and stats[f"mean_net_{k_decide}x"] > 0)


def verdict(passes_val, passes_hold, below_cost):
    if any(passes_val[c] and passes_hold.get(c, False) for c in passes_val):
        return "PASS"
    if any(passes_val.values()):
        return "WEAK"
    if below_cost["holds"]:
        return "BELOW_COST"
    return "NULL"


# ----------------------------------------------------------------------------------------------- run
def _git_head():
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip()


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def _write_json(p, obj):
    Path(p).write_text(json.dumps(_jsonable(obj), indent=1) + "\n")


def _key(c):
    return f"{c[0]}|{c[1]}|{c[2]}|theta={c[3]:g}|L={c[4]:g}|H={c[5]:g}"


def check_pin(require_git=True):
    if common.sha256(ROOT / BYBIT_OB) != BYBIT_OB_SHA:
        raise common.LaneError(f"{BYBIT_OB} does not match the sha256 pinned in the implementation")
    if require_git and not common.committed(BYBIT_OB, ROOT):
        raise common.LaneError(f"{BYBIT_OB} is not committed")


def run(CONFIG, files, out, prereg_sha=None, limit=None):
    cfg = CONFIG
    out = Path(out)
    if limit is not None:
        raise common.LaneError("--limit is not used by R701: plumbing is covered by tests/test_c_impl_leadlag.py")
    check_pin()
    if (out / "verdict.json").exists():
        raise common.LaneError("results/verdict.json exists: R701 has run its frozen sequence once")
    sel_path = out / "selection.json"
    usable = {k: [r for r in v if r["usable"]] for k, v in files.items()}
    meta = {"rid": cfg["rid"], "prereg_sha256": prereg_sha, "git_head": _git_head(),
            "impl_lock": ((ROOT / LANE / "IMPL.sha256").read_text().split("\n")
                          if (ROOT / LANE / "IMPL.sha256").exists() else None),
            "bybit_ob_sha256": BYBIT_OB_SHA, "started_utc": datetime.now(timezone.utc).isoformat()}
    cells = all_cells(cfg)
    assert len(cells) == 270
    if not sel_path.exists():
        return _phase1(cfg, usable, out, meta, cells)
    return _phase2(cfg, usable, out, meta, cells, _phase2_selection(out))


def _phase2_selection(out):
    """The committed selection, or LaneError: validation is never read before selection.json is committed."""
    sel_path = Path(out) / "selection.json"
    rel = str(sel_path.relative_to(ROOT)) if sel_path.is_relative_to(ROOT) else str(sel_path)
    if not sel_path.exists() or not common.committed(rel, ROOT):
        raise common.LaneError("results/selection.json is absent or not committed: commit it before validation")
    return json.loads(sel_path.read_text())


def _phase1(cfg, usable, out, meta, cells):
    t0 = time.time()
    ev, dm = eval_split(usable["discovery"], cells, cfg, "discovery", want_bt=True)
    ct = cells_table(ev, cfg, "discovery")
    dc = decay_table(ev, cfg, "discovery")
    elig, sel = select(ct, cfg)
    bc = below_cost_stat(dc, cfg)
    ct.to_csv(out / "discovery_cells.csv", index=False, float_format="%.6g")
    dc.to_csv(out / "decay_discovery.csv", index=False, float_format="%.6g")
    elig.to_csv(out / "discovery_eligibility_L1.csv", index=False, float_format="%.6g")
    selected = [[r["signal"], r["lagger"], r["form"], float(r["theta"]), float(r["L"]), float(r["H"])]
                for _, r in sel.iterrows()]
    _write_json(out / "discovery_meta.json", {**meta, "seconds": time.time() - t0, "symbol_days": dm})
    _write_json(out / "selection.json", {
        **meta, "phase": "discovery done; commit this file before the second run reads validation",
        "rule": "18 decided L=1 s cells (trade_mid leader, Bybit lagger); eligible n >= %d, mean net 1x > 0, "
                "CR1 t >= %.1f; top %d by t" % (cfg["gates_disc"][0], cfg["gates_disc"][1], cfg["max_selected"]),
        "selected": selected, "selected_keys": [_key(c) for c in selected],
        "eligibility": elig.to_dict(orient="records"), "below_cost_stat": bc,
        "discovery_rows": int(len(ev))})
    print(json.dumps({"phase": 1, "selected": [_key(c) for c in selected], "below_cost_stat": _jsonable(bc),
                      "seconds": round(time.time() - t0)}, indent=1))
    return 0


def _phase2(cfg, usable, out, meta, cells, sel):
    t0 = time.time()
    selected = [tuple([c[0], c[1], c[2], float(c[3]), float(c[4]), float(c[5])]) for c in sel["selected"]]
    # validation: every cell described (2024 decay curve); gates for the selected cells only
    ev, dm = eval_split(usable["validation"], cells, cfg, "validation", want_bt=True)
    vt = cells_table(ev, cfg, "validation")
    vd = decay_table(ev, cfg, "validation")
    vt.to_csv(out / "validation_cells.csv", index=False, float_format="%.6g")
    vd.to_csv(out / "decay_validation.csv", index=False, float_format="%.6g")
    n_v, t_v = cfg["gates_val"]
    k_dec = cfg["decide_at_cost_multiple"]
    val, passes_val = {}, {}
    if selected:
        M, N = null_means(usable["validation"], list(selected), cfg, "validation")
    for j, c in enumerate(selected):
        g = ev[(ev["signal"] == c[0]) & (ev["lagger"] == c[1]) & (ev["form"] == c[2]) & (ev["theta"] == c[3])
               & (ev["L"] == c[4]) & (ev["H"] == c[5])]
        s = cell_stats(g, fee_bp(cfg, c[1], c[2]), cfg) if len(g) else {"n": 0, "t_cr1": NAN,
                                                                         f"mean_net_{k_dec}x": NAN,
                                                                         "mean_net_1x": NAN}
        sig, q57 = null_signal(s["mean_net_1x"], M[:, j])
        ok = gate(s, n_v, t_v, k_dec) and sig
        val[_key(c)] = {**s, "null_signal": sig, "null_57th_of_60": q57,
                        "null_replica_mean_net_1x": M[:, j].tolist(), "null_replica_n": N[:, j].tolist(),
                        "passes": ok}
        passes_val[c] = ok
    _write_json(out / "validation_gates.json", {**meta, "selected": [_key(c) for c in selected], "cells": val,
                                                "null_offsets_s": (null_offsets_ms(cfg) / 1000).tolist()})
    # holdout: validation passes only, read once
    hold, passes_hold, hd = {}, {}, None
    passed = [c for c in selected if passes_val[c]]
    if passed:
        n_h, t_h = cfg["gates_hold"]
        hev, hm = eval_split(usable["holdout"], passed, cfg, "holdout", want_bt=False)
        ht = cells_table(hev, cfg, "holdout")
        hd = decay_table(hev, cfg, "holdout")
        ht.to_csv(out / "holdout_cells.csv", index=False, float_format="%.6g")
        hd.to_csv(out / "decay_holdout.csv", index=False, float_format="%.6g")
        HM, HN = null_means(usable["holdout"], passed, cfg, "holdout")
        for j, c in enumerate(passed):
            g = hev[(hev["form"] == c[2]) & (hev["theta"] == c[3]) & (hev["L"] == c[4]) & (hev["H"] == c[5])]
            s = cell_stats(g, fee_bp(cfg, c[1], c[2]), cfg) if len(g) else {"n": 0, "t_cr1": NAN,
                                                                             f"mean_net_{k_dec}x": NAN,
                                                                             "mean_net_1x": NAN}
            sig, q57 = null_signal(s["mean_net_1x"], HM[:, j])
            ok = gate(s, n_h, t_h, k_dec)
            hold[_key(c)] = {**s, "passes": ok, "null_signal_reported": sig, "null_57th_of_60": q57}
            passes_hold[c] = ok
        # Tardis-quote leader diagnostic on the holdout days that have quotes
        tq = [r for r in usable["holdout"] if r.get("tardis_quotes")]
        tcells = [(SIG_TARDIS,) + tuple(c[1:]) for c in passed]
        if tq:
            tev, _ = eval_split(tq, tcells, cfg, "holdout_tardis", want_bt=False, want_tardis=True)
            if len(tev):
                cells_table(tev, cfg, "holdout_tardis_diag").to_csv(out / "holdout_tardis_cells.csv", index=False,
                                                                     float_format="%.6g")
        _write_json(out / "holdout_gates.json", {**meta, "cells": hold, "symbol_days": hm})
    bc = sel["below_cost_stat"]
    v = verdict(passes_val, passes_hold, bc)
    parts = [pd.read_csv(out / "decay_discovery.csv"), vd] + ([hd] if hd is not None else [])
    pd.concat(parts, ignore_index=True).to_csv(out / "decay_curve.csv", index=False, float_format="%.6g")
    _write_json(out / "validation_meta.json", {**meta, "symbol_days": dm})
    _write_json(out / "verdict.json", {**meta, "verdict": v, "selected": [_key(c) for c in selected],
                                       "validation_passes": [_key(c) for c in selected if passes_val[c]],
                                       "holdout_passes": [_key(c) for c in passed if passes_hold.get(c)],
                                       "holdout_read": bool(passed), "below_cost_stat": bc,
                                       "seconds": time.time() - t0})
    print(json.dumps({"phase": 2, "verdict": v, "validation": {k: x["passes"] for k, x in val.items()},
                      "holdout": {k: x["passes"] for k, x in hold.items()}}, indent=1))
    return 0


# ----------------------------------------------------------------------------------------------- build-cache CLI
def _cache_job(r):
    t0 = time.time()
    out = {"day": r["day"], "sym": r["sym"]}
    for kind, key in (("agg", "leader_trades"), ("book", "bybit_book"), ("btr", "bybit_trades"), ("okx", "okx_trades"),
                      ("bt", "leader_book")):
        if r.get(key):
            d = cached(kind, r[key])
            out[kind] = int(len(next(iter(d.values()))))
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build-cache",))
    ap.add_argument("--split", required=True, choices=("discovery", "validation", "holdout"))
    a = ap.parse_args(argv)
    import c_run_leadlag as runner
    rows = [r for r in runner.files()[a.split] if r["usable"]]
    runner.verify({a.split: rows})
    for res in _pool_map(_cache_job, rows):
        print(json.dumps(res), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
