"""R652 b_liqlag_v1: follow a forced-liquidation burst on venue A with a taker order on the same coin on venue B.

The rule (experiments/b_liqlag_v1/PREREG.md):
- the event set is exactly R650 b_liqflow_v1's (scripts/run_b_liqflow.py, imported, not re-derived): on venue A
  (Binance USDT-M, Bybit linear, OKX swaps), coin in BTC, ETH, SOL, XRP, DOGE, the same-side liquidation notional over
  the trailing 10 s reaches K x the median 1-minute traded notional of A; one event per 120 s; actionable at the
  latest local_timestamp of the window's prints; events received more than 60 s after the exchange time not traded;
- on each other venue B, a taker order in the forced direction (sell B after forced sells on A) at the wall-clock
  time T = actionable + d, priced at B's bar mid proxy at T on B's exchange clock, crossed by B's half spread;
- exit as a taker at T + h, at B's mid proxy crossed by the half spread;
- cost at 1x = 2 x B's VIP0 taker fee + entry half spread + exit half spread, scored at 1x, 2x, 3x.

usage: PYTHONPATH=. python scripts/run_b_liqlag.py dev       (dev days only; refuses once results/dev_verdict.json exists)
       PYTHONPATH=. python scripts/run_b_liqlag.py holdout   (once, only after results/dev_verdict.json with gate 0 passed)
"""
import hashlib
import itertools
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import run_b_liqflow as lf  # noqa: E402  (the frozen R650 event code)

LANE = ROOT / "experiments" / "b_liqlag_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"

EXCHANGES = lf.EXCHANGES
COINS = lf.COINS
TAKER = {ex: lf.FEES[ex][1] for ex in EXCHANGES}       # bp, VIP0 taker on B
KS = lf.KS                                             # (0.1, 1.0), frozen by R650
DS = (1, 5)                                            # s after the actionable time
HS = (10, 60)                                          # s after entry
PRIMARY = (1.0, 1, 60)
PAIR_MIN_TRADES = 20                                   # a pair with fewer primary trades does not count as positive
PAIRS_NEEDED = 4
PRE_MS = 10_000                                        # 'B had not yet moved' window [t - 10 s, t]
SPREAD_FALLBACK_MS = 3_600_000
MULTS = (1, 2, 3)
SEED = 652
WORKERS = 4

DEV_DAYS = lf.DEV_DAYS
HOLDOUT_DAYS = lf.HOLDOUT_DAYS
SealedError = lf.SealedError


def guard(stage, day):
    """Raise unless `day` belongs to `stage` (same lists as R650)."""
    lf.guard(stage, day)


def direction(liq_side):
    """Forced sells on A (Tardis side 'sell': longs liquidated) -> sell B (-1); forced buys -> buy B (+1)."""
    return -1 if liq_side == "sell" else 1


def ret_bp(book, a, b):
    """ln(mid(b) / mid(a)) in bp on one book, or NaN."""
    m0, m1 = book.mid(a), book.mid(b)
    if m0 is None or m1 is None or m0 <= 0 or m1 <= 0:
        return float("nan")
    return math.log(m1 / m0) * 1e4


def half_spread(book, T, fallback_T):
    hs = book.half_spread(T)
    if hs is None:
        hs = book.half_spread(fallback_T, span=SPREAD_FALLBACK_MS)
    return hs


def simulate_b(book, dirn, T, fallback_T, hs=HS):
    """One taker round trip on B entered at wall-clock T. Returns {'status', h: (gross_bp, hs_entry, hs_exit)}."""
    j = book.last_before(T)
    if j < 0 or book.end[j] < T - lf.STALE_MS:
        return {"status": "stale"}
    m0 = book.mid(T)
    h0 = half_spread(book, T, fallback_T)
    if m0 is None or h0 is None:
        return {"status": "no_spread"}
    out = {"status": "filled", "entry_mid": m0}
    for h in hs:
        X = T + h * 1000
        if X > book.end[-1]:
            out[h] = None
            continue
        m1 = book.mid(X)
        h1 = half_spread(book, X, fallback_T)
        if m1 is None or h1 is None:
            out[h] = None
            continue
        out[h] = (dirn * math.log(m1 / m0) * 1e4, h0, h1)
    return out


def event_rows(stage, day, A, B, coin, side, K, ev, bookA, bookB):
    """Rows (one per clock x d x h) for one A event traded on B."""
    _, t, act, S, thr = ev
    dirn = direction(side)
    late = act - t > lf.MAX_LAG_MS
    rA = ret_bp(bookA, t - PRE_MS, t) if bookA is not None else float("nan")
    rB = ret_bp(bookB, t - PRE_MS, t)
    not_moved = bool(np.isfinite(rA) and np.isfinite(rB) and abs(rB) < 0.5 * abs(rA))
    rows = []
    for clock, base in (("local", act), ("exch", t)):
        for d in DS:
            T = base + d * 1000
            sim = {"status": "late"} if late else simulate_b(bookB, dirn, T, t)
            pre = dirn * ret_bp(bookB, t, T) if sim["status"] == "filled" else float("nan")
            for h in HS:
                r = {"stage": stage, "day": day, "A": A, "B": B, "pair": f"{A}>{B}", "coin": coin, "side": side,
                     "K": K, "clock": clock, "d": d, "h": h, "t_ms": t, "act_ms": act, "lag_ms": act - t,
                     "entry_ms": T, "burst_usd": S, "thr_usd": thr, "rA_pre_bp": rA, "rB_pre_bp": rB,
                     "not_moved": not_moved, "b_move_to_entry_bp": pre, "status": sim["status"],
                     "gross_bp": np.nan, "hs_in_bp": np.nan, "hs_out_bp": np.nan, "fee_bp": 2 * TAKER[B]}
                if sim["status"] == "filled":
                    if sim[h] is None:
                        r["status"] = "no_exit"
                    else:
                        r["gross_bp"], r["hs_in_bp"], r["hs_out_bp"] = sim[h]
                rows.append(r)
    return rows


def process_day(args):
    """All rows for one (stage, calendar day): every A venue's events traded on both other venues."""
    stage, day, check = args
    guard(stage, day)
    want = lf.provenance_hashes() if check else None
    if want is not None:
        lf.check_file(lf.DATA / "okx_instruments.json", want)
    ctv = lf.ctvals()
    day0 = lf.day_ms(day)
    books, meds = {}, {}
    audit = {"day": day, "missing_bars": [], "events": {}}
    for ex in EXCHANGES:
        for coin in COINS:
            sym = lf.symbol(ex, coin)
            bars = lf.load_bars(stage, ex, sym, day, want)
            if bars is None:
                audit["missing_bars"].append(f"{ex}|{sym}")
                continue
            books[(ex, coin)] = lf.Book(bars, ctv[sym] if ex == "okex-swap" else 1.0)
            meds[(ex, coin)] = lf.median_minute_notional(bars, day0)
    rows = []
    for A in EXCHANGES:
        liqs = lf.load_liqs(stage, A, day, want, ctv)
        for coin in COINS:
            sym = lf.symbol(A, coin)
            if (A, coin) not in books:
                continue
            for side in ("sell", "buy"):
                if (sym, side) not in liqs:
                    continue
                ts, local, usd = liqs[(sym, side)]
                for K in KS:
                    evs = lf.detect(ts, local, usd, meds[(A, coin)], K, day0)
                    audit["events"][f"{A}|{sym}|{side}|{K}"] = len(evs)
                    for ev in evs:
                        for B in EXCHANGES:
                            if B == A or (B, coin) not in books:
                                continue
                            rows.extend(event_rows(stage, day, A, B, coin, side, K, ev, books[(A, coin)],
                                                   books[(B, coin)]))
    return rows, audit


# ---------- statistics ----------

def add_net(df):
    df["cost1x_bp"] = df["fee_bp"] + df["hs_in_bp"] + df["hs_out_bp"]
    for k in MULTS:
        df[f"net{k}x"] = df["gross_bp"] - k * df["cost1x_bp"]
    return df


def _boot_t(x, g, days, W):
    """Centred bootstrap t* draws of the mean (day resampling, clustered se) and the observed t."""
    t = lf.cluster_t(x, g)
    if not math.isfinite(t) or t == 0:
        return -np.inf, np.full(W.shape[0], -np.inf)
    se = x.mean() / t
    idx = {dd: i for i, dd in enumerate(days)}
    gi = np.array([idx[dd] for dd in g])
    s = np.bincount(gi, weights=x, minlength=len(days))
    c = np.bincount(gi, minlength=len(days)).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        mb = (W @ s) / (W @ c)
    mb = np.where(np.isfinite(mb), mb, x.mean())
    return t, (mb - x.mean()) / se


def _brief(f):
    if not len(f):
        return {"n": 0}
    return {"n": int(len(f)), "gross": float(f.gross_bp.mean()), "cost1x": float(f.cost1x_bp.mean()),
            "net1x": float(f.net1x.mean()), "net2x": float(f.net2x.mean()), "net3x": float(f.net3x.mean()),
            "t2x": lf.cluster_t(f.net2x.to_numpy(), f.day.to_numpy()) if len(f) > 1 else float("nan")}


def cell(df, K, d, h, clock="local"):
    return df[(df.clock == clock) & (df.K == K) & (df.d == d) & (df.h == h)]


def score(df, stage):
    days = DEV_DAYS if stage == "dev" else HOLDOUT_DAYS
    W = lf.day_weights(days, seed=SEED)
    out = {"cells": [], "diagnostics": {}}
    stats, boots = [], []
    for K, d, h in itertools.product(KS, DS, HS):
        c = cell(df, K, d, h)
        f = c[c.status == "filled"]
        row = {"K": K, "d": d, "h": h, "orders": int(len(c)), "filled": int(len(f)),
               "late": int((c.status == "late").sum()), "stale": int((c.status == "stale").sum()),
               "no_spread": int((c.status == "no_spread").sum()), "no_exit": int((c.status == "no_exit").sum()),
               "gross": float(f.gross_bp.mean()) if len(f) else float("nan"),
               "gross_sd": float(f.gross_bp.std()) if len(f) > 1 else float("nan"),
               "cost1x": float(f.cost1x_bp.mean()) if len(f) else float("nan"),
               "days_with_trades": int(f.day.nunique())}
        for k in MULTS:
            s = lf.summarize(f[f"net{k}x"].to_numpy(), f.day.to_numpy()) if len(f) else lf.summarize([], [])
            row[f"net{k}x"] = s["mean"]
            row[f"t{k}x"] = s["t_day"]
            if k == 2:
                row["trimmed2x"], row["l2o2x"] = s["trimmed5"], s["l2o_min"]
                row["boot_p2x"] = lf.boot_p(f.net2x.to_numpy(), f.day.to_numpy(), days, W)[0] if len(f) else float("nan")
        out["cells"].append(row)
        if len(f) >= 2:
            t, b = _boot_t(f.net2x.to_numpy(), f.day.to_numpy(), days, W)
        else:
            t, b = -np.inf, np.full(W.shape[0], -np.inf)
        stats.append(t)
        boots.append(b)
    from lab.formulas import romano_wolf
    B = np.column_stack(boots)
    rw = romano_wolf(np.array(stats), B)
    mx = B.max(axis=1)
    for row, p, t in zip(out["cells"], rw, stats):
        row["rw_p2x"] = float(p)
        row["maxt_p2x"] = float(np.mean(mx >= t)) if math.isfinite(t) else 1.0
    K, d, h = PRIMARY
    pf = cell(df, K, d, h)
    pf = pf[pf.status == "filled"]
    prim = {}
    for k in MULTS:
        prim[f"{k}x"] = lf.summarize(pf[f"net{k}x"].to_numpy(), pf.day.to_numpy()) if len(pf) else lf.summarize([], [])
    prim["gross"] = float(pf.gross_bp.mean()) if len(pf) else float("nan")
    prim["cost1x"] = float(pf.cost1x_bp.mean()) if len(pf) else float("nan")
    prim["boot_p2x"] = lf.boot_p(pf.net2x.to_numpy(), pf.day.to_numpy(), days, W)[0] if len(pf) else float("nan")
    prim["exchange_day_t2x"] = lf.cluster_t(pf.net2x.to_numpy(), (pf.B + "|" + pf.day).to_numpy()) if len(pf) else float("nan")
    pairs = {}
    for A, Bv in itertools.permutations(EXCHANGES, 2):
        pairs[f"{A}>{Bv}"] = _brief(pf[(pf.A == A) & (pf.B == Bv)])
    prim["pairs"] = pairs
    prim["pairs_positive_2x"] = int(sum(1 for v in pairs.values()
                                        if v["n"] >= PAIR_MIN_TRADES and v["net2x"] > 0))
    out["primary"] = prim
    diag = out["diagnostics"]
    diag["side"] = {s: _brief(pf[pf.side == s]) for s in ("sell", "buy")}
    diag["coin"] = {c: _brief(pf[pf.coin == c]) for c in COINS}
    diag["year"] = {y: _brief(pf[pf.day.str[:4] == y]) for y in sorted(pf.day.str[:4].unique())}
    diag["A_venue"] = {ex: _brief(pf[pf.A == ex]) for ex in EXCHANGES}
    diag["B_venue"] = {ex: _brief(pf[pf.B == ex]) for ex in EXCHANGES}
    diag["not_moved"] = {str(v): _brief(pf[pf.not_moved == v]) for v in (True, False)}
    ex_clock = cell(df, K, d, h, clock="exch")
    diag["exchange_clock_primary"] = _brief(ex_clock[ex_clock.status == "filled"])
    diag["exchange_clock_by_pair"] = {p: _brief(ex_clock[(ex_clock.status == "filled") & (ex_clock.pair == p)])
                                      for p in pairs}
    mv = pf.b_move_to_entry_bp.to_numpy()
    diag["b_move_to_entry_bp"] = {"mean": float(np.nanmean(mv)) if len(mv) else float("nan"),
                                  "median": float(np.nanmedian(mv)) if len(mv) else float("nan"),
                                  "by_A": {ex: float(pf[pf.A == ex].b_move_to_entry_bp.mean()) for ex in EXCHANGES}}
    diag["side_cells"] = []
    for (K2, d2, h2), s in itertools.product(itertools.product(KS, DS, HS), ("sell", "buy")):
        c = cell(df, K2, d2, h2)
        diag["side_cells"].append({"K": K2, "d": d2, "h": h2, "side": s,
                                   **_brief(c[(c.status == "filled") & (c.side == s)])})
    return out


def gate0(prim):
    p = prim["2x"]
    checks = {"n_ge_200": p["n"] >= 200, "mean_gt_0": p["mean"] > 0, "t_ge_2": p["t_day"] >= 2.0,
              "trimmed_gt_0": p["trimmed5"] > 0, "l2o_gt_0": p["l2o_min"] > 0,
              "pairs_ge_4": prim["pairs_positive_2x"] >= PAIRS_NEEDED}
    checks = {k: bool(v) for k, v in checks.items()}
    return checks, all(checks.values())


def gate1(hold):
    return {"mean_gt_0": bool(hold["mean"] > 0), "t_ge_1_65": bool(hold["t_day"] >= 1.65)}


verdict = lf.verdict


# ---------- stages ----------

def run_stage(stage, check=True, workers=WORKERS):
    import pandas as pd
    days = DEV_DAYS if stage == "dev" else HOLDOUT_DAYS
    rows, audits = [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for r, a in pool.map(process_day, [(stage, day, check) for day in days]):
            rows.extend(r)
            audits.append(a)
            print(f"{stage} {a['day']}: {len(r)} rows", flush=True)
    return add_net(pd.DataFrame(rows)), audits


def _json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, default=float, allow_nan=True) + "\n")


def _exclusive(path):
    import os
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit(f"{Path(path).name} exists: this stage runs once")


def write_trades(df, stage):
    p = RES / f"{stage}_trades.parquet"
    df.to_parquet(p, index=False)
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_hashes(prereg=PREREG):
    return lf.check_hashes(prereg)


def main(argv=None):
    import pandas as pd
    import lab.prereg
    lab.prereg.verify(PREREG)
    from lab import registry
    argv = sys.argv[1:] if argv is None else argv
    if argv not in (["dev"], ["holdout"]):
        raise SystemExit(__doc__)
    stage = argv[0]
    check_hashes()
    RES.mkdir(parents=True, exist_ok=True)
    trials = registry.program_trials(str(ROOT / "registry" / "rounds.csv"))
    if stage == "dev":
        if (RES / "dev_verdict.json").exists():
            raise SystemExit("results/dev_verdict.json exists: the dev stage is decided")
        df, audits = run_stage("dev")
        sc = score(df, "dev")
        pd.DataFrame(sc["cells"]).to_csv(RES / "dev_cells.csv", index=False)
        sha = write_trades(df, "dev")
        checks, ok = gate0(sc["primary"])
        v = verdict(checks, ok)
        _json({"stage": "dev", "audit": audits, "trades_parquet_sha256": sha, "rows": int(len(df)),
               "program_trials_before": trials, **sc}, RES / "dev_summary.json")
        _json({"gate0_checks": checks, "gate0_pass": ok, "verdict_after_dev": v, "holdout_allowed": ok,
               "primary_2x": sc["primary"]["2x"], "pairs_positive_2x": sc["primary"]["pairs_positive_2x"],
               "program_trials_before": trials,
               "written_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, RES / "dev_verdict.json")
        print(json.dumps({"gate0": checks, "verdict": v, "primary": sc["primary"]["2x"]}, default=float))
    else:
        vpath = RES / "dev_verdict.json"
        if not vpath.exists():
            raise SystemExit("results/dev_verdict.json missing: the holdout stays sealed until the dev verdict")
        dv = json.loads(vpath.read_text())
        if not dv.get("gate0_pass"):
            raise SystemExit("gate 0 failed on dev: by the frozen rule the holdout stays sealed")
        _exclusive(RES / ".holdout_read_started")
        df, audits = run_stage("holdout")
        sc = score(df, "holdout")
        pd.DataFrame(sc["cells"]).to_csv(RES / "holdout_cells.csv", index=False)
        sha = write_trades(df, "holdout")
        g1 = gate1(sc["primary"]["2x"])
        v = verdict(dv["gate0_checks"], dv["gate0_pass"], g1)
        _json({"stage": "holdout", "audit": audits, "trades_parquet_sha256": sha, "rows": int(len(df)),
               "program_trials_before": trials, **sc}, RES / "holdout_summary.json")
        _json({"gate1_checks": g1, "verdict": v, "primary_2x": sc["primary"]["2x"]}, RES / "holdout_verdict.json")
        print(json.dumps({"gate1": g1, "verdict": v}, default=float))


if __name__ == "__main__":
    main()
