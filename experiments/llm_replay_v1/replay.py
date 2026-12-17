"""R563 llm_replay_v1 (PREREG.md beside this file): I trade masked Binance USDT-M perps from 2026-07-06 to 2026-09-24
as if live, one decision a day at 00:00 UTC, on one clock. The window is after my training data.

Each step shows: the market (BTC) and breadth, six masked coin cards drawn at random from the universe, a card for each
coin I hold, my open positions, and the trades closed since the last step. I answer with a JSON file: a direction call
on every shown card, up to three new trades, and management of open positions. The engine appends it to an
append-only, hash-chained orders file; the next `show` recomputes the whole book from the orders, one bar at a time,
up to the next decision time. Nothing after a decision time is ever printed before that step.

usage:
  python replay.py show                 the current step (refuses after the last one)
  python replay.py submit FILE.json     append the current step's orders (validated), then show the next step
  python replay.py score                after the last step: tests, baselines, yield (writes results/)
  python replay.py --practice show|submit|score   the same on 2026-03-02..2026-03-21 (seen data; not scored)
"""
import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
PRE = HERE / "PREREG.md"
H_MS = 3600 * 1000
DAY_MS = 24 * H_MS

SEED = 563
UNIV_FROM, UNIV_TO = "2026-05-01", "2026-07-01"    # median daily quote volume measured on May-June only
UNIV_QV = 50e6
LISTED_BY = "2026-04-01"                           # first 1 h bar on or before this day (90+ days of history)
EXCLUDE = ("XAUUSDT", "XAGUSDT", "CLUSDT", "BZUSDT", "SNDKUSDT", "MUUSDT", "CRCLUSDT", "INTCUSDT", "PAXGUSDT",
           "EWYUSDT", "MSTRUSDT", "NVDAUSDT")      # metals, oil, single stocks, a country fund: crypto only
MARKET = "BTCUSDT"
WINDOW = ("2026-07-06", "2026-09-24")              # decision days, inclusive; weeks 07-06..09-27 are the clusters
PRACTICE = ("2026-03-02", "2026-03-21")
N_CARDS, MAX_NEW, MAX_OPEN = 6, 3, 10
RISK = 0.01                                        # capital at risk to the initial stop per trade
NF_TRADE, NF_TOTAL = 1.0, 3.0                      # notional caps: per trade and for the book, in capital units
FEE_TAKER, FEE_MAKER = 0.0005, 0.0002              # Binance FAQ 360033544231 (regular user), read 2026-12-17
STOP_SLIP_X = 1.5
DELIST_HAIRCUT = 0.10
ENTRY_TTL_H = 24
FIXED = {"entry": {"type": "MKT"}, "stop_atr": 2.0, "target_atr": None, "trail_atr": 3.0, "max_h": 120}  # call exit


def slip_for(qv):
    """Slippage a side (assumed): by median daily quote volume over the 30 days before the decision."""
    return 0.0002 if qv >= 1e9 else 0.0003 if qv >= 2e8 else 0.0005


def ms(day):
    return int(pd.Timestamp(day, tz="UTC").value // 10**6)


def days_of(window):
    return [ms(d) for d in pd.date_range(window[0], window[1], freq="D")]


# ------------------------------------------------------------------ data (read only up to the caller's cut)

@lru_cache(maxsize=None)
def kl(sym):
    d = pd.read_parquet(DATA / "klines_1h" / f"{sym}.parquet",
                        columns=["t", "open", "high", "low", "close", "quote_volume", "taker_buy_quote_volume"])
    d = d.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    return d


@lru_cache(maxsize=None)
def bars(sym):
    d = kl(sym)
    return tuple(d[c].to_numpy(float) if c != "t" else d.t.to_numpy(np.int64)
                 for c in ("t", "open", "high", "low", "close"))


@lru_cache(maxsize=None)
def metrics(sym):
    p = DATA / "metrics_r563" / f"{sym}.parquet"      # every archived day (fetch_metrics.py), not metrics_1h
    if not p.exists():
        return None
    return pd.read_parquet(p).sort_values("t").reset_index(drop=True)


@lru_cache(maxsize=None)
def funding(sym):
    p = DATA / "fundingRate" / f"{sym}.parquet"
    if not p.exists():
        return pd.DataFrame({"t": np.array([], np.int64), "interval_h": [], "rate": []})
    f = pd.read_parquet(p).sort_values("t").reset_index(drop=True)
    f["t"] = (f.t // 1000) * 1000            # drop the few-ms stamp noise
    return f


@lru_cache(maxsize=None)
def universe():
    lo, hi, listed = ms(UNIV_FROM), ms(UNIV_TO), ms(LISTED_BY)
    out = []
    for p in sorted((DATA / "klines_1h").glob("*USDT.parquet")):
        s = p.stem
        if s in EXCLUDE:
            continue
        t = pd.read_parquet(p, columns=["t"]).t
        if t.min() > listed or t.max() < hi - H_MS:
            continue
        d = pd.read_parquet(p, columns=["t", "quote_volume"])
        d = d[(d.t >= lo) & (d.t < hi)]
        qv = d.groupby(d.t // DAY_MS).quote_volume.sum()
        if len(qv) >= 50 and qv.median() >= UNIV_QV:
            out.append(s)
    return tuple(out)


@lru_cache(maxsize=None)
def mask():
    u = sorted(universe())
    perm = np.random.default_rng(SEED).permutation(len(u))
    return {u[j]: f"K{i + 1:02d}" for i, j in enumerate(perm)}


def unmask():
    return {v: k for k, v in mask().items()}


def alive(sym, D):
    t = bars(sym)[0]
    return bool(len(t)) and t[0] <= D - 90 * DAY_MS and np.searchsorted(t, D - H_MS) < len(t) \
        and t[np.searchsorted(t, D - H_MS)] == D - H_MS


@lru_cache(maxsize=None)
def schedule(practice):
    out = []
    for D in days_of(PRACTICE if practice else WINDOW):
        al = sorted(s for s in universe() if alive(s, D))
        rng = np.random.default_rng([SEED, D // DAY_MS])
        pick = sorted(rng.choice(len(al), size=min(N_CARDS, len(al)), replace=False))
        out.append((D, tuple(al[i] for i in pick)))
    return tuple(out)


# ------------------------------------------------------------------ features at a decision time D (data < D only)

@lru_cache(maxsize=None)
def daily_all(sym):
    d = kl(sym)
    g = d.groupby(d.t // DAY_MS)
    return pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                         "qv": g.quote_volume.sum(), "tb": g.taker_buy_quote_volume.sum()})


@lru_cache(maxsize=None)
def h4_all(sym):
    d = kl(sym)
    return d.groupby(d.t // (4 * H_MS)).close.last()


def daily(sym, D):
    """Complete UTC days before D (D is a midnight): each day aggregates its own hours only."""
    x = daily_all(sym)
    return x[x.index < D // DAY_MS]


def atr_frac(dd, n=14):
    pc = dd.close.shift()
    tr = pd.concat([dd.high - dd.low, (dd.high - pc).abs(), (dd.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean() / dd.close


@lru_cache(maxsize=None)
def feats(sym, D):
    dd = daily(sym, D)
    c = dd.close.to_numpy()
    a = atr_frac(dd)
    f = {"a": float(a.iloc[-1]), "ref": float(c[-1])}
    f["a_pct"] = float((a.iloc[-90:] <= a.iloc[-1]).mean() * 100)
    for k in (1, 3, 7, 30, 90):
        f[f"r{k}"] = (c[-1] / c[-1 - k] - 1) * 100 if len(c) > k else np.nan
    for k in (20, 55):
        hi, lo = dd.high.iloc[-k:].max(), dd.low.iloc[-k:].min()
        f[f"hi{k}"] = math.log(hi / c[-1]) / f["a"]
        f[f"lo{k}"] = math.log(c[-1] / lo) / f["a"]
    f["d30"] = c[-30:] / c[-1] * 100
    h4 = h4_all(sym)
    h4 = h4[h4.index < D // (4 * H_MS)].to_numpy()
    f["h4"] = h4[-30:] / c[-1] * 100
    qv30 = dd.qv.iloc[-30:]
    f["qv_med"] = float(qv30.median())
    f["vol1"], f["vol3"] = dd.qv.iloc[-1] / qv30.mean(), dd.qv.iloc[-3:].mean() / qv30.mean()
    f["tb1"] = dd.tb.iloc[-1] / dd.qv.iloc[-1] * 100
    f["tb3"] = dd.tb.iloc[-3:].sum() / dd.qv.iloc[-3:].sum() * 100
    f["tb30"] = dd.tb.iloc[-30:].sum() / dd.qv.iloc[-30:].sum() * 100
    m = metrics(sym)
    if m is not None:
        m = m[m.t < D]
        last = m.iloc[-1] if len(m) else None
        def ago(k):
            x = m[m.t <= D - k * DAY_MS]
            return x.iloc[-1] if len(x) else None
        if last is not None:
            for k in (1, 3, 7):
                o = ago(k)
                f[f"oi{k}"] = (last.oi / o.oi - 1) * 100 if o is not None and o.oi > 0 else np.nan
            o7 = ago(7)
            for col in ("top_ls_count", "top_ls_sum", "ls_count", "taker_ls_vol"):
                f[col] = float(last[col])
                f[col + "_d7"] = float(last[col] - o7[col]) if o7 is not None else np.nan
    fu = funding(sym)
    fu = fu[fu.t < D]
    if len(fu):
        r8 = fu.rate * 8 / fu.interval_h                       # per 8 h
        ann = lambda x: x * 3 * 365 * 100
        f["f3"] = ann(r8.iloc[-3:].mean())
        f["f30"] = ann(r8[fu.t >= D - 30 * DAY_MS].mean())
        w = r8[fu.t >= D - 90 * DAY_MS]
        f["f_pct"] = float((w <= r8.iloc[-3:].mean()).mean() * 100)
    return f


def nums(x):
    return " ".join(f"{v:.1f}" for v in x)


def quad(p3, oi3):
    if not (np.isfinite(p3) and np.isfinite(oi3)):
        return "n/a"
    return {(True, True): "price up, OI up (new longs)", (True, False): "price up, OI down (short covering)",
            (False, True): "price down, OI up (new shorts)", (False, False): "price down, OI down (longs leaving)"
            }[(p3 >= 0, oi3 >= 0)]


def tier(qv):
    return "A" if qv >= 1e9 else "B" if qv >= 2e8 else "C"


def card(sym, D, tag=""):
    f = feats(sym, D)
    g = lambda k, fmt="{:+.1f}": (fmt.format(f[k]) if k in f and np.isfinite(f[k]) else "n/a")
    lines = [
        f"{mask()[sym]}{tag} | tier {tier(f['qv_med'])} | ATR14 {f['a'] * 100:.1f}% (pct90 {f['a_pct']:.0f}) | "
        f"ret % 1d {g('r1')} 3d {g('r3')} 7d {g('r7')} 30d {g('r30')} 90d {g('r90')}",
        f"  from 20d high {-f['hi20']:+.1f} ATR, low {f['lo20']:+.1f} | 55d high {-f['hi55']:+.1f}, low {f['lo55']:+.1f}",
        f"  30 daily closes (now=100): {nums(f['d30'])}",
        f"  4h closes, last 5 days:    {nums(f['h4'])}",
        f"  volume 1d {f['vol1']:.1f}x 3d {f['vol3']:.1f}x of 30d mean | taker buy share 1d {f['tb1']:.1f}% "
        f"3d {f['tb3']:.1f}% 30d {f['tb30']:.1f}%",
        f"  OI % 1d {g('oi1')} 3d {g('oi3')} 7d {g('oi7')} -> 3d: {quad(f.get('r3', np.nan), f.get('oi3', np.nan))}",
        f"  funding ann. %: last 3 {g('f3')}, 30d mean {g('f30')}, pct90 {g('f_pct', '{:.0f}')}",
        f"  L/S (one input, not a signal alone): top accts {g('top_ls_count', '{:.2f}')} (7d {g('top_ls_count_d7', '{:+.2f}')}), "
        f"top pos {g('top_ls_sum', '{:.2f}')} ({g('top_ls_sum_d7', '{:+.2f}')}), all accts {g('ls_count', '{:.2f}')} "
        f"({g('ls_count_d7', '{:+.2f}')}), taker vol {g('taker_ls_vol', '{:.2f}')}",
    ]
    return "\n".join(lines), f


def market_block(D, practice):
    f = feats(MARKET, D)
    al = [s for s in universe() if alive(s, D)]
    above = hi30 = lo30 = 0
    r7, fu = [], []
    for s in al:
        dd = daily(s, D)
        c = dd.close
        above += c.iloc[-1] > c.iloc[-20:].mean()
        hi30 += c.iloc[-1] >= c.iloc[-30:].max()
        lo30 += c.iloc[-1] <= c.iloc[-30:].min()
        r7.append((c.iloc[-1] / c.iloc[-8] - 1) * 100)
        x = funding(s)
        x = x[x.t < D]
        if len(x):
            fu.append((x.rate * 8 / x.interval_h).iloc[-3:].mean() * 3 * 365 * 100)
    n = len(al)
    return "\n".join([
        f"MKT (BTC) | ATR14 {f['a'] * 100:.1f}% | ret % 1d {f['r1']:+.1f} 3d {f['r3']:+.1f} 7d {f['r7']:+.1f} "
        f"30d {f['r30']:+.1f} 90d {f['r90']:+.1f} | funding ann. last 3 {f.get('f3', np.nan):+.1f}%",
        f"  30 daily closes (now=100): {nums(f['d30'])}",
        f"  breadth: above 20d mean {above / n * 100:.0f}%, at 30d high {hi30 / n * 100:.0f}%, "
        f"at 30d low {lo30 / n * 100:.0f}%, median 7d {np.median(r7):+.1f}%, median funding ann. {np.median(fu):+.1f}%",
    ])


# ------------------------------------------------------------------ one trade, bar by bar

def levels(sp, raw):
    d, a = sp["dir"], sp["a"]
    stop = raw * math.exp(-d * sp["stop_atr"] * a)
    tgt = raw * math.exp(d * sp["target_atr"] * a) if sp.get("target_atr") else None
    return stop, tgt


def risk_frac(sp):
    x = sp["stop_atr"] * sp["a"]
    return 1 - math.exp(-x) if sp["dir"] == 1 else math.exp(x) - 1


def sim_trade(sp, sym, acts, until, gross=False, k=1.0, B=None, F=None):
    """Simulate one trade from its decision time sp['D'] through the bars with t < until.
    sp: dir (+1/-1), D, ref (last close before D), a (ATR fraction), entry {type, atr}, stop_atr, target_atr,
    trail_atr, max_h, slip (a side). acts: list of (t_ms, kind, z) with kind CLOSE, HALF or STOP (z: the new stop in
    ATR from the entry, signed toward the trade's favour). Levels are prices set from the raw fill; gross=True drops
    every cost (fees, slippage, funding), k multiplies fees and slippage. Returns a dict."""
    t, o, h, l, c = B if B is not None else bars(sym)
    d, a = sp["dir"], sp["a"]
    slip = 0.0 if gross else sp["slip"] * k
    sslip = STOP_SLIP_X * slip
    ft, fm = (0.0, 0.0) if gross else (FEE_TAKER * k, FEE_MAKER * k)
    n = int(np.searchsorted(t, until))
    i = int(np.searchsorted(t, sp["D"]))
    acts = sorted(acts)
    res = {"status": "pending", "fill_t": None, "exit_t": None, "kind": "", "pnl": 0.0, "pos": 1.0}
    et, ea = sp["entry"]["type"], sp["entry"].get("atr", 0.0)
    # ---- entry
    fill_i, at_open = None, False
    if et == "MKT":
        if i < len(t) and t[i] == sp["D"]:
            if i >= n:
                return res
            fill_i, at_open, raw, fee_in = i, True, o[i], ft
            eff = raw * (1 + d * slip)
        else:
            res["status"] = "cancelled"
            return res
    else:
        P = sp["ref"] * math.exp((-d if et == "LIMIT" else d) * ea * a)
        end = sp["D"] + ENTRY_TTL_H * H_MS
        while i < len(t) and t[i] < end:
            if i >= n:
                return res
            if any(sp["D"] < x[0] <= t[i] and x[1] == "CLOSE" for x in acts):
                res["status"] = "cancelled"
                return res
            if et == "LIMIT" and ((d == 1 and l[i] < P) or (d == -1 and h[i] > P)):
                fill_i, raw, fee_in = i, P, fm
                eff = raw
                break
            if et == "STOP" and ((d == 1 and h[i] >= P) or (d == -1 and l[i] <= P)):
                raw = max(P, o[i]) if d == 1 else min(P, o[i])
                at_open = raw == o[i]
                fill_i, fee_in = i, ft
                eff = raw * (1 + d * sslip)
                break
            i += 1
        if fill_i is None:                                  # not filled within the entry's time to live
            res["status"] = "cancelled"
            return res
    fill_t = int(t[fill_i])
    stop, tgt = levels(sp, raw)
    ext = raw
    pos, pnl, half_done = 1.0, -fee_in, False
    fu = F if F is not None else funding(sym)
    fu_t, fu_r = fu.t.to_numpy(np.int64), fu.rate.to_numpy(float)
    res |= {"status": "open", "fill_t": fill_t, "raw_in": raw, "eff_in": eff, "stop0": stop}

    def close(px, frac, fee):
        return d * (px / eff - 1) * frac - fee * frac

    cap_t = fill_t + sp["max_h"] * H_MS
    ai = 0
    for j in range(fill_i, n):
        first = j == fill_i
        if not first:
            # orders at a decision time act at the open of the first bar at or after it
            while ai < len(acts) and acts[ai][0] <= t[j]:
                at, kind, z = acts[ai]
                ai += 1
                if at <= fill_t:
                    continue
                if kind == "CLOSE":
                    pnl += close(o[j] * (1 - d * slip), pos, ft)
                    return res | {"status": "closed", "exit_t": int(t[j]), "kind": "C", "pnl": pnl, "pos": 0.0}
                if kind == "HALF" and not half_done:
                    pnl += close(o[j] * (1 - d * slip), pos / 2, ft)
                    pos, half_done = pos / 2, True
                if kind == "STOP":
                    new = raw * math.exp(d * z * a)
                    if d * (new - stop) > 0:
                        stop = new
            if t[j] >= cap_t:
                pnl += close(o[j] * (1 - d * slip), pos, ft)
                return res | {"status": "closed", "exit_t": int(t[j]), "kind": "H", "pnl": pnl, "pos": 0.0}
            if d * (o[j] - stop) <= 0:
                pnl += close(o[j] * (1 - d * sslip), pos, ft)
                return res | {"status": "closed", "exit_t": int(t[j]), "kind": "S", "pnl": pnl, "pos": 0.0}
            if tgt is not None and d * (o[j] - tgt) >= 0:
                pnl += close(tgt, pos, fm)
                return res | {"status": "closed", "exit_t": int(t[j]), "kind": "T", "pnl": pnl, "pos": 0.0}
        # funding settled in this hour (stamped at its start), paid when the position was open at the stamp:
        # entry <= settlement < exit; an exit at this hour's open above came first
        if not gross and (not first or at_open):
            lo_ = np.searchsorted(fu_t, t[j])
            hi_ = np.searchsorted(fu_t, t[j] + H_MS)
            for q in range(lo_, hi_):
                pnl -= d * fu_r[q] * pos
        if (d == 1 and l[j] <= stop) or (d == -1 and h[j] >= stop):
            pnl += close(stop * (1 - d * sslip), pos, ft)
            return res | {"status": "closed", "exit_t": int(t[j]), "kind": "S", "pnl": pnl, "pos": 0.0}
        if tgt is not None and (not first or at_open) and ((d == 1 and h[j] >= tgt) or (d == -1 and l[j] <= tgt)):
            pnl += close(tgt, pos, fm)
            return res | {"status": "closed", "exit_t": int(t[j]), "kind": "T", "pnl": pnl, "pos": 0.0}
        ext = max(ext, c[j]) if d == 1 else min(ext, c[j])
        if sp.get("trail_atr"):
            tr = ext * math.exp(-d * sp["trail_atr"] * a)
            if d * (tr - stop) > 0:
                stop = tr
        if j == len(t) - 1 and t[j] + H_MS < until:      # the coin's data end before `until`: forced exit
            pnl += close(c[j] * (1 - d * DELIST_HAIRCUT), pos, ft)
            return res | {"status": "closed", "exit_t": int(t[j] + H_MS), "kind": "D", "pnl": pnl, "pos": 0.0}
    mark = c[n - 1] if n > fill_i else raw
    return res | {"pnl": pnl, "pos": pos, "mark": mark, "stop": stop, "tgt": tgt,
                  "unreal": d * (mark / eff - 1) * pos, "held_h": (until - fill_t) / H_MS}


# ------------------------------------------------------------------ the book: rebuilt from the orders every time

def orders_file(practice):
    return HERE / ("practice_orders.jsonl" if practice else "orders.jsonl")


def chain_hash(prev, step, payload):
    return hashlib.sha256((prev + str(step) + json.dumps(payload, sort_keys=True)).encode()).hexdigest()


def read_orders(practice):
    p = orders_file(practice)
    if not p.exists():
        return []
    out, prev = [], "0" * 64
    for n, line in enumerate(p.read_text().splitlines()):
        x = json.loads(line)
        if x["step"] != n or x["prev"] != prev or x["hash"] != chain_hash(prev, n, x["payload"]):
            raise SystemExit(f"orders file broken at line {n}: chain or step mismatch")
        out.append(x)
        prev = x["hash"]
    return out


def spec_for(sym, D, tr, dir_override=None):
    f = feats(sym, D)
    return {"dir": dir_override if dir_override is not None else (1 if tr["dir"] == "L" else -1), "D": D,
            "ref": f["ref"], "a": f["a"], "entry": tr["entry"], "stop_atr": float(tr["stop_atr"]),
            "target_atr": tr.get("target_atr"), "trail_atr": tr.get("trail_atr"), "max_h": int(tr["max_h"]),
            "slip": slip_for(f["qv_med"])}


def rebuild(practice, upto):
    """Trades, calls and management actions from the first `upto` order lines."""
    sched, um = schedule(practice), unmask()
    trades, calls, acts = [], [], {}
    for j, line in enumerate(read_orders(practice)[:upto]):
        D, _ = sched[j]
        pay = line["payload"]
        for cid, (dr, conf) in pay["calls"].items():
            calls.append({"step": j, "D": D, "sym": um[cid], "id": cid, "dir": 1 if dr == "L" else -1, "conf": conf})
        for n, tr in enumerate(pay.get("trades", [])):
            tid = f"T{j:02d}{n}"
            trades.append({"tid": tid, "step": j, "D": D, "sym": um[tr["id"]], "id": tr["id"],
                           "style": tr.get("style", "other"), "order": tr, "spec": spec_for(um[tr["id"]], D, tr)})
            acts[tid] = []
        for m in pay.get("manage", []):
            acts[m["tid"]].append((D, m["action"], m.get("z")))
    return trades, calls, acts


def nf_of(sp):
    return min(RISK / risk_frac(sp), NF_TRADE)


def book_at(practice, k):
    """State of every trade at decision time D_k (k = number of submitted steps)."""
    sched = schedule(practice)
    until = sched[k][0] if k < len(sched) else final_until(practice)
    trades, calls, acts = rebuild(practice, k)
    for tr in trades:
        tr["res"] = sim_trade(tr["spec"], tr["sym"], acts[tr["tid"]], until)
        tr["R"] = tr["res"]["pnl"] / risk_frac(tr["spec"])
    return trades, calls, acts, until


def final_until(practice):
    return days_of(PRACTICE if practice else WINDOW)[-1] + (ENTRY_TTL_H + 120) * H_MS + H_MS


def fmt_h(x):
    return f"{x:.0f}h"


def show(practice):
    sched = schedule(practice)
    k = len(read_orders(practice))
    if k >= len(sched):
        print(f"all {len(sched)} steps submitted: run `score`")
        return
    D, syms = sched[k]
    trades, _, _, until = book_at(practice, k)
    prevD = sched[k - 1][0] if k else None
    closed = [t for t in trades if t["res"]["status"] == "closed"]
    opened = [t for t in trades if t["res"]["status"] == "open"]
    realized = sum(nf_of(t["spec"]) * t["res"]["pnl"] for t in closed)
    unreal = sum(nf_of(t["spec"]) * (t["res"]["pnl"] + t["res"]["unreal"]) for t in opened)
    name = "PRACTICE (seen data, not scored)" if practice else "R563"
    print(f"=== {name} | step {k + 1} of {len(sched)} | decision now (day {k + 1}) ===")
    print(f"EQUITY: realized {realized * 100:+.2f}% of capital, open positions {unreal * 100:+.2f}% "
          f"| closed {len(closed)}, open {len(opened)}, cancelled "
          f"{sum(t['res']['status'] == 'cancelled' for t in trades)}")
    if prevD is not None:
        new_closed = [t for t in closed if t["res"]["exit_t"] >= prevD]
        new_cxl = [t for t in trades if t["res"]["status"] == "cancelled" and t["D"] == prevD]
        print("CLOSED SINCE LAST STEP:" + ("" if new_closed or new_cxl else " none"))
        for t in new_closed:
            r = t["res"]
            print(f"  {t['tid']} {t['id']} {'LONG' if t['spec']['dir'] == 1 else 'SHORT'} {t['style']}: "
                  f"{t['R']:+.2f}R net ({ {'S': 'stop', 'T': 'target', 'H': 'time cap', 'C': 'closed by me', 'D': 'delisted'}[r['kind']] }) "
                  f"after {fmt_h((r['exit_t'] - r['fill_t']) / H_MS)}")
        for t in new_cxl:
            print(f"  {t['tid']} {t['id']} entry order not filled in {ENTRY_TTL_H}h: cancelled")
    print("OPEN POSITIONS:" + ("" if opened else " none"))
    held = []
    for t in opened:
        r, sp = t["res"], t["spec"]
        d, a = sp["dir"], sp["a"]
        zs = d * math.log(r["stop"] / r["raw_in"]) / a
        zt = f"{d * math.log(r['tgt'] / r['raw_in']) / a:+.1f} ATR" if r["tgt"] else "none"
        left = sp["max_h"] - r["held_h"]
        print(f"  {t['tid']} {t['id']} {'LONG' if d == 1 else 'SHORT'} {t['style']} {sp['entry']['type']} | held "
              f"{fmt_h(r['held_h'])}, {fmt_h(left)} left | mark {d * (r['mark'] / r['raw_in'] - 1) * 100:+.1f}% "
              f"({(r['pnl'] + r['unreal']) / risk_frac(sp):+.2f}R) | ATR at entry {a * 100:.1f}% | stop {zs:+.1f} ATR "
              f"from entry"
              f"{' (trail ' + str(sp['trail_atr']) + ')' if sp.get('trail_atr') else ''} | target {zt} | "
              f"half {'done' if r['pos'] < 1 else 'no'}")
        held.append(t["sym"])
    print("\nMARKET:\n" + market_block(D, practice))
    print("\nCARDS (give a call on every card; new trades only on these):")
    for s in syms:
        print(card(s, D)[0])
    extra = [s for s in dict.fromkeys(held) if s not in syms]
    if extra:
        print("\nHELD COINS (updated cards):")
        for s in extra:
            print(card(s, D, " HELD")[0])


def validate(practice, k, pay):
    sched = schedule(practice)
    D, syms = sched[k]
    ids = {mask()[s] for s in syms}
    um = unmask()
    trades, _, _, _ = book_at(practice, k)
    opened = {t["tid"]: t for t in trades if t["res"]["status"] == "open"}
    if set(pay.get("calls", {})) != ids:
        raise SystemExit(f"calls must cover exactly the cards {sorted(ids)}")
    for cid, v in pay["calls"].items():
        if not (isinstance(v, list) and len(v) == 2 and v[0] in ("L", "S") and v[1] in (1, 2, 3)):
            raise SystemExit(f"call {cid}: expected [\"L\"|\"S\", 1|2|3]")
    new = pay.get("trades", [])
    if len(new) > MAX_NEW:
        raise SystemExit(f"at most {MAX_NEW} new trades")
    held_ids = {t["id"] for t in opened.values()}
    nf_open = sum(nf_of(t["spec"]) * t["res"]["pos"] for t in opened.values())
    for tr in new:
        if tr.get("id") not in ids:
            raise SystemExit(f"trade on {tr.get('id')}: not a card of this step")
        if tr["id"] in held_ids:
            raise SystemExit(f"trade on {tr['id']}: already held")
        if tr.get("dir") not in ("L", "S") or tr.get("style") not in ("trend", "revert", "other"):
            raise SystemExit("trade: dir L|S and style trend|revert|other")
        e = tr.get("entry", {})
        if e.get("type") not in ("MKT", "LIMIT", "STOP") or (e["type"] != "MKT" and not 0.1 <= e.get("atr", -1) <= 3):
            raise SystemExit("entry: {type: MKT} or {type: LIMIT|STOP, atr: 0.1..3}")
        if not 0.3 <= tr.get("stop_atr", -1) <= 6:
            raise SystemExit("stop_atr in 0.3..6")
        if tr.get("target_atr") is not None and not 0.3 <= tr["target_atr"] <= 15:
            raise SystemExit("target_atr null or 0.3..15")
        if tr.get("trail_atr") is not None and not 0.5 <= tr["trail_atr"] <= 8:
            raise SystemExit("trail_atr null or 0.5..8")
        if not (isinstance(tr.get("max_h"), int) and 4 <= tr["max_h"] <= 120):
            raise SystemExit("max_h integer 4..120")
        nf_open += nf_of(spec_for(um[tr["id"]], D, tr))
    if len(opened) + len(new) > MAX_OPEN:
        raise SystemExit(f"at most {MAX_OPEN} open positions")
    if nf_open > NF_TOTAL + 1e-9:
        raise SystemExit(f"book notional {nf_open:.2f} above {NF_TOTAL}")
    for m in pay.get("manage", []):
        t = opened.get(m.get("tid"))
        if t is None:
            raise SystemExit(f"manage {m.get('tid')}: not an open position")
        if m.get("action") not in ("CLOSE", "HALF", "STOP"):
            raise SystemExit("manage action CLOSE|HALF|STOP")
        if m["action"] == "STOP":
            r, sp = t["res"], t["spec"]
            d = sp["dir"]
            new_stop = r["raw_in"] * math.exp(d * float(m["z"]) * sp["a"])
            if d * (new_stop - r["stop"]) <= 0 or d * (r["mark"] - new_stop) <= 0:
                raise SystemExit(f"{m['tid']}: a stop moves only toward the trade's favour and stays behind the mark")
    if len(pay.get("note", "")) > 3000:
        raise SystemExit("note: at most 3000 characters")


def submit(practice, path):
    if not practice:
        check_frozen()
    pay = json.loads(Path(path).read_text())
    rows = read_orders(practice)
    k = len(rows)
    if k >= len(schedule(practice)):
        raise SystemExit("all steps submitted")
    validate(practice, k, pay)
    prev = rows[-1]["hash"] if rows else "0" * 64
    line = {"step": k, "submitted_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "payload": pay, "prev": prev, "hash": chain_hash(prev, k, pay)}
    with open(orders_file(practice), "a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    print(f"step {k + 1} accepted ({len(pay.get('trades', []))} new trades, {len(pay.get('manage', []))} actions)\n")
    show(practice)


# ------------------------------------------------------------------ score (after the last step only)

def week_of(D, practice):
    return (D - days_of(PRACTICE if practice else WINDOW)[0]) // (7 * DAY_MS)


def flip_p(x, wk):
    """Exact sign-flip over whole weeks: the share of the 2^W week-sign vectors whose total is at least (upper) or at
    most (lower) the observed total."""
    x, wk = np.asarray(x, float), np.asarray(wk)
    if len(x) == 0:
        return np.nan, np.nan
    S = pd.Series(x).groupby(wk).sum().to_numpy()
    W = len(S)
    signs = 1 - 2 * ((np.arange(2 ** W)[:, None] >> np.arange(W)) & 1)
    tot = signs @ S
    obs = S.sum()
    return float((tot >= obs - 1e-12).mean()), float((tot <= obs + 1e-12).mean())


def week_t(x, wk):
    """Mean, week-clustered SE, t and the one-sided p (Student t, weeks - 1 df)."""
    from scipy import stats as st
    x, wk = np.asarray(x, float), np.asarray(wk)
    n = len(x)
    if n < 2:
        return np.nan, np.nan, np.nan, np.nan
    m = x.mean()
    e = pd.Series(x - m).groupby(wk).sum()
    se = float(np.sqrt((e ** 2).sum()) / n)
    t = m / se if se > 0 else np.nan
    W = len(e)
    return m, se, t, (float(st.t.sf(t, W - 1)) if np.isfinite(t) and W > 1 else np.nan)


def holm(ps):
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    adj, run = np.empty_like(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def decide(h):
    """h: dict of p1..p3 (H1 net, H2 mirror, H3 calls; one-sided upper), p2_low, mean_net, mean_x, net_day_2x,
    x_wo_best_week, best_share. Holm over the three. Returns the trading verdict word."""
    adj = holm([h["p1"], h["p2"], h["p3"]])
    if adj[0] <= 0.05 and adj[1] <= 0.05 and h["net_day_2x"] > 0 and h["x_wo_best_week"] > 0 \
            and h["best_share"] < 0.25:
        return "PASS"
    if h["p2_low"] <= 0.05:
        return "HARM"
    if h["p2"] <= 0.10 and h["mean_net"] > 0:
        return "LEAN"
    if h["p2"] <= 0.10 and h["mean_x"] > 0:
        return "COST-DEAD"
    return "NULL"


def calls_verdict(p_holm3, p3_low):
    """The prediction verdict on every shown card's call (fixed exit, gross): PREDICTS when H3 passes after Holm over
    the three tests, ANTI when its lower tail is at or under 0.05, else none."""
    if p_holm3 <= 0.05:
        return "PREDICTS"
    if p3_low <= 0.05:
        return "ANTI"
    return "none"


def score(practice):
    sched = schedule(practice)
    k = len(read_orders(practice))
    if k < len(sched):
        raise SystemExit(f"{k} of {len(sched)} steps submitted: score refuses before the last step")
    if not practice:
        check_frozen()
    until = final_until(practice)
    trades, calls, acts = rebuild(practice, k)
    G = lambda spec, sym, ac: sim_trade(spec, sym, ac, until, gross=True)["pnl"] / risk_frac(spec)
    rows = []
    for t in trades:
        sp, s, ac = t["spec"], t["sym"], acts[t["tid"]]
        mir = dict(sp, dir=-sp["dir"])
        f = feats(s, t["D"])
        dmom = 1 if f["r7"] >= 0 else -1
        r = {"tid": t["tid"], "step": t["step"], "week": week_of(t["D"], practice), "id": t["id"],
             "dir": sp["dir"], "style": t["style"], "entry": sp["entry"]["type"], "mom_dir": dmom}
        for kk in (1, 2, 3):
            x = sim_trade(sp, s, ac, until, k=kk)
            if x["status"] == "open":
                raise SystemExit(f"{t['tid']} still open at the end")
            r[f"net{kk}"] = x["pnl"] / risk_frac(sp)
            r[f"cap{kk}"] = nf_of(sp) * x["pnl"]
            if kk == 1:
                r |= {"status": x["status"], "kind": x["kind"], "exit_t": x["exit_t"], "fill_t": x["fill_t"]}
        # H2: the order as set at entry (no management), against its reflection; managed X is descriptive
        r["gross"], r["gross_mirror"] = G(sp, s, []), G(mir, s, [])
        r["X"] = (r["gross"] - r["gross_mirror"]) / 2
        r["X_managed"] = (G(sp, s, ac) - G(mir, s, ac)) / 2
        r["X_momrule"] = r["X"] if dmom == sp["dir"] else -r["X"]       # the same order in momentum's direction
        r["gross_long"] = r["gross"] if sp["dir"] == 1 else r["gross_mirror"]
        r["gross_short"] = r["gross"] if sp["dir"] == -1 else r["gross_mirror"]
        others = [G(spec_for(o, t["D"], t["order"]), o, []) for o in sched[t["step"]][1] if o != s]
        r["X_sel"] = r["gross"] - (np.mean(others) if others else np.nan)    # my coin against the day's others
        rows.append(r)
    T = pd.DataFrame(rows)
    crow = []
    for c in calls:
        sp = spec_for(c["sym"], c["D"], dict(FIXED) | {"dir": "L"}, dir_override=c["dir"])
        mir = dict(sp, dir=-sp["dir"])
        a, b = G(sp, c["sym"], []), G(mir, c["sym"], [])
        crow.append({"step": c["step"], "week": week_of(c["D"], practice), "id": c["id"], "dir": c["dir"],
                     "conf": c["conf"], "gross": a, "gross_mirror": b, "X": (a - b) / 2,
                     "Y": c["dir"] * (a - b) / 2})                    # Y: the long-minus-short half difference
    C = pd.DataFrame(crow)
    C["X_mn"] = C.dir * (C.Y - C.groupby("step").Y.transform("mean"))  # market-neutral: the day's mean removed
    out = HERE / ("results_practice" if practice else "results")
    out.mkdir(exist_ok=True)
    T.to_csv(out / "trades.csv", index=False)
    C.to_csv(out / "calls.csv", index=False)
    filled = T[T.status == "closed"]
    m1, se1, t1, p1 = week_t(filled.net1, filled.week)
    p2, p2_low = flip_p(T.X, T.week)
    p3, p3_low = flip_p(C.X, C.week)
    pmn, _ = flip_p(C.X_mn, C.week)
    n_days = (until - days_of(PRACTICE if practice else WINDOW)[0]) / DAY_MS
    day = lambda kk: filled[f"cap{kk}"].sum() / n_days * 1e4
    wk_x = T.groupby("week").X.sum()
    best_wk = wk_x.idxmax() if len(wk_x) else None
    wins = filled.net1[filled.net1 > 0]
    h = {"p1": p1, "p2": p2, "p3": p3, "p2_low": p2_low, "mean_net": m1, "mean_x": T.X.mean(),
         "net_day_2x": day(2), "x_wo_best_week": T[T.week != best_wk].X.mean() if best_wk is not None else np.nan,
         "best_share": (wins.max() / wins.sum()) if len(wins) else 1.0}
    verdict = decide(h)
    adj = holm([p1, p2, p3])
    month = filled.assign(m=pd.to_datetime(filled.exit_t, unit="ms").dt.to_period("M")).groupby("m").cap1.sum()
    eq = filled.sort_values("exit_t").cap1.cumsum()
    lines = [
        f"{'PRACTICE' if practice else 'R563'} score: {len(T)} trade orders ({len(filled)} filled), {len(C)} calls, "
        f"{k} steps, {T.week.nunique()} weeks",
        f"H1 net R per filled trade at 1x: {m1:+.3f} (week SE {se1:.3f}, t {t1:.2f}, p {p1:.4f}, Holm {adj[0]:.4f})",
        f"H2 mirror X per order (exits as set at entry): {T.X.mean():+.3f}R (p up {p2:.4f}, Holm {adj[1]:.4f}; "
        f"p down {p2_low:.4f})",
        f"H3 calls X (fixed exit, gross): {C.X.mean():+.3f}R over {len(C)} (p up {p3:.4f}, Holm {adj[2]:.4f}; "
        f"p down {p3_low:.4f})",
        f"calls market-neutral (the day's mean move removed): {C.X_mn.mean():+.3f}R (p up {pmn:.4f}, descriptive)",
        f"managed mirror X (descriptive): {T.X_managed.mean():+.3f}R; momentum's X on my orders "
        f"{T.X_momrule.mean():+.3f}R; my direction = momentum's {(T.mom_dir == T.dir).mean():.2f}",
        f"net per day of capital: 1x {day(1):+.2f} bp, 2x {day(2):+.2f} bp, 3x {day(3):+.2f} bp "
        f"(EUR {day(1) * 0.2:+.2f}/day on 2,000; cash +1.13 bp, EUR 0.23)",
        f"X without the best week ({best_wk}): {h['x_wo_best_week']:+.3f}R; best trade share of winning R "
        f"{h['best_share']:.2f}",
        f"trade net R: hit {(filled.net1 > 0).mean():.2f}, mean win {wins.mean():+.2f}, mean loss "
        f"{filled.net1[filled.net1 <= 0].mean():+.2f}, skew {filled.net1.skew():+.2f}, best {filled.net1.max():+.2f}, "
        f"worst {filled.net1.min():+.2f}",
        f"months (capital %): {', '.join(f'{q}: {v * 100:+.2f}' for q, v in month.items())}; best month share "
        f"{(month.max() / month.sum()) if month.sum() else float('nan'):.2f}; max drawdown "
        f"{(eq - eq.cummax()).min() * 100:+.2f}%",
        f"always long {T.gross_long.mean():+.3f}R, always short {T.gross_short.mean():+.3f}R (gross); "
        f"my longs {(T.dir == 1).mean():.2f} of orders",
        f"selection (no management, against the step's other cards): {T.X_sel.mean():+.3f}R",
        "by style: " + "; ".join(f"{q} n {len(g)} net {g.net1.mean():+.2f}R X {g.X.mean():+.2f}"
                                 for q, g in T.groupby("style")),
        "calls by confidence: " + "; ".join(f"{q} n {len(g)} X {g.X.mean():+.3f}" for q, g in C.groupby("conf")),
        f"learning (descriptive): slope of X on step "
        f"{np.polyfit(T.step, T.X, 1)[0] if len(T) > 2 else float('nan'):+.4f}R per step",
        f"VERDICT (trading): {verdict}; calls: {calls_verdict(adj[2], p3_low)}",
    ]
    txt = "\n".join(lines)
    (out / "score.txt").write_text(txt + "\n")
    print(txt)


# ------------------------------------------------------------------ freeze checks

def check_frozen():
    side = HERE / "PREREG.sha256"
    if not side.exists():
        raise SystemExit("R563 is not frozen: only --practice runs")
    if hashlib.sha256(PRE.read_bytes()).hexdigest() != side.read_text().split()[0]:
        raise SystemExit("PREREG changed after the freeze")
    pins = re.findall(r"^\| (\S+) \| ([0-9a-f]{64}) \|$", PRE.read_text(), flags=re.M)
    if len(pins) != 2:
        raise SystemExit("expected two pins in the PREREG (replay.py, inputs.sha256)")
    for path, h in pins:
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != h:
            raise SystemExit(f"input changed: {path}")
    if inputs_lines() != (HERE / "inputs.sha256").read_text().splitlines():
        raise SystemExit("a data input or the universe changed since the freeze")


def inputs_lines():
    """sha256 of every data file the replay reads for the universe's coins, and of the universe list itself."""
    u = sorted(universe())
    out = [f"{hashlib.sha256(','.join(u).encode()).hexdigest()}  universe:{len(u)}"]
    man = DATA / "metrics_r563" / "manifest.json"
    if man.exists():
        out.append(f"{hashlib.sha256(man.read_bytes()).hexdigest()}  data/metrics_r563/manifest.json")
    for s in u:
        for sub in ("klines_1h", "metrics_r563", "fundingRate"):
            f = DATA / sub / f"{s}.parquet"
            if f.exists():
                out.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  data/{sub}/{s}.parquet")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--practice", action="store_true")
    ap.add_argument("cmd", choices=["show", "submit", "score", "universe", "pins"])
    ap.add_argument("file", nargs="?")
    a = ap.parse_args()
    if a.cmd == "universe":
        print(len(universe()), "coins:", ", ".join(sorted(mask().values())))
        return
    if a.cmd == "pins":
        if (HERE / "PREREG.sha256").exists():
            raise SystemExit("frozen: pins are written once, before the freeze")
        (HERE / "inputs.sha256").write_text("\n".join(inputs_lines()) + "\n")
        print("inputs.sha256 written")
        return
    if not a.practice and a.cmd != "score":
        check_frozen()
    if a.cmd == "show":
        show(a.practice)
    elif a.cmd == "submit":
        submit(a.practice, a.file)
    else:
        score(a.practice)


if __name__ == "__main__":
    main()
