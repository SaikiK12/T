"""R932 x_revclimb_v1 gate-0 read (REV3-READ, 2026-12-24), per the frozen PREREG (sha256 f5b61bc1).

`read` verifies the PREREG (lab.prereg.verify), its sha256 table (15 rows) and every data file it opens against its
provenance, refuses if results/.read_started exists, creates it, then runs the stages in this order, each writing
results/<stage>.json once:
  t1_pre    T1 on pre (panel rows with week <= 60 only): the decisive verdict, printed
  t4_model  the T4 policy model, trained on formation climbers' climb hours with rows before 2025-10-01 only (before
            any evaluation row is opened): results/policy_model.json and policy_model.sha256 (never retrained)
  t1_rep    T1 replication labels on formation and evaluation, curves, half-lives, labels L1-L7
  t2        climb anatomy and mentality: attribution, behaviour contrasts, blow-up base rate
  t3        entry-state models, pre-jump positioning event study, the 2025-10-10 candidate event
  t4        the decoded policy as a strategy: evaluation (gate 0), formation (in sample), pre (backward label)
`resume` continues an interrupted read: it needs the marker and runs only the stages without a results file.

usage: cd /projects/sandbox/wt-reverse3 && OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_revclimb.py read
"""
import argparse
import hashlib
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab import rev3data as r3  # noqa: E402
from lab import revclimb as rcl  # noqa: E402
from lab import revclimb_labels as L  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402
import rev3_fwd as fwd  # noqa: E402  (check_pins, weekly_sums: frozen R933 script, used read-only)
import run_x_revtop as rxt  # noqa: E402  (R930's frozen market-map parser and kline reader)

LANE = ROOT / "experiments" / "x_revclimb_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
MARK = RES / ".read_started"
MODEL = RES / "policy_model.json"
D = ROOT / "data" / "rev3_gmx_20261224"
DH = ROOT / "data" / "rev_gmx_20261223"
PX = ROOT / "data" / "rev_px_20261223"
PROV = {D: "docs/provenance/rev3_gmx_20261224.json", DH: "docs/provenance/rev_gmx_20261223.json",
        PX: "docs/provenance/rev_px_20261223.json"}
CUT = 1790812800
H = 3600
SEED = 20261224
STAGES = ("t1_pre", "t4_model", "t1_rep", "t2", "t3", "t4")
FILL_COLS = ["account", "ts", "market", "is_long", "order_type", "size_delta_usd", "size_after_usd", "base_pnl_usd",
             "position_lifecycle_id", "is_funding_settle"]
POS_COLS = ["account", "ts", "block", "type", "market", "collateral_token", "is_long", "size_after_usd",
            "size_delta_usd", "size_after_tokens_raw", "collateral_after_usd"]
TRADE_TYPES = tuple(rc.INCREASE) + tuple(rc.DECREASE) + (rc.LIQUIDATION,)
SYMS = ("BTCUSDT", "ETHUSDT")
GRID = r3.week_grid()
FROM, TO = GRID["from"].values, GRID["to"].values
NW = len(GRID)
LOG = []


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    line = f"{now()} {msg}"
    LOG.append(line)
    print(line, flush=True)


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _js(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, float) and not math.isfinite(o):
        return None
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)


def clean(o):
    """NaN/inf -> None recursively (strict JSON)."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def save(name, obj):
    (RES / f"{name}.json").write_text(json.dumps(clean(obj), indent=1, sort_keys=True, default=_js) + "\n")


# ------------------------------------------------------------------------------------------------ verification
_prov, CHECKED = {}, {}


def opened(folder, rel):
    """Path of a data file after checking its sha256 against the folder's provenance (each file hashed once)."""
    p = folder / rel
    key = str(p)
    if key in CHECKED:
        return p
    if folder not in _prov:
        _prov[folder] = {r["path"]: r["sha256"] for r in json.loads((ROOT / PROV[folder]).read_text())["file_hashes"]}
    want = _prov[folder].get(rel)
    got = sha_file(p)
    if want is None or got != want:
        raise SystemExit(f"REFUSE: {p.relative_to(ROOT)} differs from {PROV[folder]}")
    CHECKED[key] = got
    return p


def verify_inputs():
    sha = prereg.verify(PREREG)
    rows = [ln for ln in PREREG.read_text().splitlines() if re.match(r"^\| \S+.*\| [0-9a-f]{64} \|$", ln.strip())]
    if len(rows) != 15:
        raise SystemExit(f"REFUSE: PREREG sha table has {len(rows)} rows, expected 15")
    bad = fwd.check_pins(PREREG, ROOT)
    if bad:
        raise SystemExit(f"REFUSE: pinned inputs differ from the PREREG table: {bad}")
    return {"prereg_sha256": sha, "prereg_table_rows": len(rows), "all_pins_match": True}


# ------------------------------------------------------------------------------------------------ loaders
def panel_mats(max_week, accounts=None):
    cols = ["account", "week", "mtm_pnl", "volume", "max_capital", "active", "closed"]
    f = [("week", "<=", max_week)]
    if accounts is not None:
        f.append(("account", "in", list(accounts)))
    t = pq.read_table(opened(D, "panel/weekly_accounts.parquet"), columns=cols, filters=f).to_pandas()
    assert t.week.max() <= max_week
    if accounts is None:
        tot = t.groupby("account").volume.sum()
        accounts = np.sort(tot[tot >= rcl.MIN_VOLUME].index.values)
        t = t[t.account.isin(set(accounts))]
    else:
        accounts = np.sort(np.asarray(list(accounts)))
    n = max_week + 1
    act = r3.dense(t.assign(a=t.active.astype(float)), accounts, "a", n) > 0
    return {"accounts": accounts, "mtm": r3.dense(t, accounts, "mtm_pnl", n), "act": act,
            "vol": r3.dense(t, accounts, "volume", n), "cap": r3.dense(t, accounts, "max_capital", n),
            "closed": r3.dense(t.assign(c=t.closed.astype(float)), accounts, "c", n)}


def state(hi_open):
    s = pq.read_table(opened(D, "market/state_hourly.parquet"), filters=[("bar_open", "<", min(hi_open, CUT))]).to_pandas()
    assert s.bar_open.max() < min(hi_open, CUT)
    return s.sort_values(["symbol", "bar_open"]).reset_index(drop=True)


def btc_week_returns(st, weeks):
    b = st[st.symbol == "BTCUSDT"].set_index("bar_close").close
    return np.array([b.get(TO[k], np.nan) / b.get(FROM[k], np.nan) - 1.0 for k in weeks])


def events():
    ev = pd.read_parquet(opened(D, "cohorts/climb_events.parquet"))
    mc = pd.read_parquet(opened(D, "cohorts/matched_controls.parquet"))
    fp = pd.read_csv(opened(D, "fetch_plan.csv"))
    return ev.sort_values("event_id").reset_index(drop=True), mc, fp


def trade_rows(kind, accounts, held, segs, hi):
    """Fills or position changes of `accounts` (fetched ones from data/rev3_gmx_20261224, held ones from
    data/rev_gmx_20261223), ts < hi (and < the cut), from the named segment files only."""
    cols = FILL_COLS if kind == "fills" else POS_COLS
    hi = min(hi, CUT)
    parts = []
    nh = sorted(a for a in accounts if a not in held)
    hh = sorted(a for a in accounts if a in held)
    for seg in segs:
        for folder, accs in ((D, nh), (DH, hh)):
            if accs:
                parts.append(pq.read_table(opened(folder, f"{kind}/{seg}.parquet"), columns=cols,
                                           filters=[("ts", "<", hi), ("account", "in", accs)]).to_pandas())
    df = pd.concat(parts, ignore_index=True)
    assert len(df) == 0 or df.ts.max() < hi
    df["market"] = df.market.str.lower()
    return df.sort_values(["account", "ts"], kind="stable").reset_index(drop=True)


def market_map():
    """GMX market address (lower case) -> (Binance symbol or None, index token decimals), R930's parser."""
    opened(PX, "config/markets.ts")
    opened(PX, "config/tokens.ts")
    markets, tokens = rxt.gmx_config()
    smap = json.loads(opened(PX, "symbol_map.json").read_text())
    out = {}
    for m, idx in markets.items():
        tok = tokens.get(idx)
        if tok is None:
            continue
        sym, dec = tok
        s = smap.get(sym)
        if s is None:
            c = rxt.candidates(sym)
            s = c[0] if c and c[0] in SYMS else None
        out[m] = (s, dec)
    return out


class Prices:
    """Hourly closes on one grid (bar i opens at G + i h): BTC/ETH from market/state_hourly, alts from R930's
    um_1h zips (2024-08..2026-09). r[i] = close[i] / close[i-1] - 1 is the return earned over bar i."""

    def __init__(self, st, alts):
        self.G = int(st.bar_open.min())
        self.n = (CUT - self.G) // H
        self.close = {}
        for s in SYMS:
            x = st[st.symbol == s].set_index("bar_open").close.reindex(self.G + H * np.arange(self.n))
            self.close[s] = x.values
        for s in alts:
            d = PX / "um_1h" / s
            if not d.exists():
                continue
            parts = [rxt.read_um_zip(opened(PX, f"um_1h/{s}/{z.name}")) for z in sorted(d.glob("*.zip"))
                     if z.name[-11:-4] <= "2026-09"]
            if not parts:
                continue
            k = pd.concat(parts).drop_duplicates("t").set_index("t").close
            k = k[k.index < CUT]
            self.close[s] = k.reindex(self.G + H * np.arange(self.n)).values
        self.ret = {s: np.concatenate([[np.nan], c[1:] / c[:-1] - 1.0]) for s, c in self.close.items()}

    def idx(self, t):
        return (np.asarray(t, dtype=np.int64) - self.G) // H


# ------------------------------------------------------------------------------------------------ T1
def t1_segment(seg, M, btc_ret_next=None, labels=False):
    accounts, mtm, act, vol, cap = M["accounts"], M["mtm"], M["act"], M["vol"], M["cap"]
    ws = rcl.selection_weeks(seg, 1)
    sel = {w: rcl.select_week(mtm, act, vol, cap, w, accounts) for w in ws}
    out = {"segment": seg, "eligible_per_week": {"min": int(min(s[3] for s in sel.values())),
                                                 "median": float(np.median([s[3] for s in sel.values()])),
                                                 "max": int(max(s[3] for s in sel.values()))}, "cells": {}}
    series = {}
    for h in rcl.HORIZONS:
        rows = []
        for w in rcl.selection_weeks(seg, h):
            top, ctrl, sd, n_el = sel[w]
            c = rcl.cell(mtm, top, ctrl, sd, w, h)
            c.update({"week": w, "eligible": n_el})
            rows.append(c)
        d = np.array([r["diff"] for r in rows], dtype=float)
        ok = np.isfinite(d)
        lag = rcl.nw_lag(h, int(ok.sum()))
        cellsum = {"n_weeks": len(rows), "n_weeks_with_diff": int(ok.sum()), "nw_lag": lag,
                   "top_slots_matched": int(sum(r["n_matched"] for r in rows)),
                   "top_slots": int(sum(r["n_top"] for r in rows))}
        for k in ("diff", "top", "ctrl", "diff_usd", "top_usd", "ctrl_usd"):
            x = np.array([r[k] for r in rows], dtype=float)
            x = x[np.isfinite(x)]
            m, se, t, p = rcl.one_sided(x, lag, True)
            cellsum[k] = {"mean": m, "se": se, "t": t, "p_upper": p}
        out["cells"][h] = cellsum
        series[h] = {"diff": d[ok], "diff_usd": np.array([r["diff_usd"] for r in rows])[ok],
                     "weeks": [r["week"] for r, k in zip(rows, ok) if k]}
    # persistence curve, half-life (sd units and USD), bootstrap CI
    cw = rcl.curve_weeks(seg)
    ex, raw, exu, rawu = [], [], [], []
    for w in cw:
        top, ctrl, sd, _ = sel[w]
        a, b = rcl.week_curve(mtm, top, ctrl, sd, w)
        c, d_ = L.week_curve_usd(mtm, top, ctrl, w)
        ex.append(a)
        raw.append(b)
        exu.append(c)
        rawu.append(d_)
    curve = {"selection_weeks": [cw[0], cw[-1]], "n": len(cw)}
    for name, mat in (("excess_sd", ex), ("raw_sd", raw), ("excess_usd", exu), ("raw_usd", rawu)):
        mat = np.array(mat)
        a, rho, hl = rcl.fit_decay(mat.mean(axis=0))
        curve[name] = {"curve": mat.mean(axis=0), "a": a, "rho": rho, "half_life_weeks": hl,
                       **rcl.boot_half_life(mat)}
    out["curve"] = curve
    if labels:
        lab = {}
        lab["L6_clip3"] = {}
        lab["L7_top50"] = {}
        for h in rcl.DECISIVE:
            d3 = np.array([L.cell_clip(mtm, sel[w][0], sel[w][1], sel[w][2], w, h, 3.0)["diff"]
                           for w in rcl.selection_weeks(seg, h)])
            d3 = d3[np.isfinite(d3)]
            m, se, t, p = rcl.one_sided(d3, rcl.nw_lag(h, len(d3)), True)
            lab["L6_clip3"][h] = {"mean": m, "se": se, "t": t, "p_upper": p, "n_weeks": len(d3)}
            d50 = []
            for w in rcl.selection_weeks(seg, h):
                top, ctrl, sd, _ = rcl.select_week(mtm, act, vol, cap, w, accounts, top_n=50)
                d50.append(rcl.cell(mtm, top, ctrl, sd, w, h)["diff"])
            d50 = np.array(d50)
            d50 = d50[np.isfinite(d50)]
            m, se, t, p = rcl.one_sided(d50, rcl.nw_lag(h, len(d50)), True)
            lab["L7_top50"][h] = {"mean": m, "se": se, "t": t, "p_upper": p, "n_weeks": len(d50)}
        if btc_ret_next is not None:
            y = series[1]["diff"]
            x = btc_ret_next(series[1]["weeks"])
            ok = np.isfinite(x)
            a, ta, b, tb = rc.ols_nw(y[ok], x[ok], lag=rcl.nw_lag(1, int(ok.sum())))
            lab["L4_btc_beta_h1"] = {"intercept": a, "intercept_nw_t": ta, "beta": b, "beta_nw_t": tb,
                                     "n_weeks": int(ok.sum()), "nw_lag": rcl.nw_lag(1, int(ok.sum()))}
        out["labels"] = lab
    return out, series


def stage_t1_pre():
    say("T1 pre: reading panel rows week <= 60 only")
    M = panel_mats(rcl.SEGMENTS["pre"][1])
    st = state(r3.PRE[1])
    bw = lambda weeks: btc_week_returns(st, [w + 1 for w in weeks])
    out, series = t1_segment("pre", M, bw, labels=True)
    lags = {h: rcl.nw_lag(h, len(series[h]["diff"])) for h in rcl.DECISIVE}
    verdict, cells = rcl.t1_verdict({h: series[h]["diff"] for h in rcl.DECISIVE}, lags)
    out["verdict"] = verdict
    out["decisive"] = cells
    out["accounts_in_matrix"] = int(len(M["accounts"]))
    out["weekly_diff_series"] = {h: {"weeks": series[h]["weeks"], "diff": series[h]["diff"]} for h in rcl.HORIZONS}
    save("t1_pre", out)
    say(f"R932 T1 {verdict}: pre h=1 mean D {cells[1]['mean']:+.4f} sd (t {cells[1]['t']:.2f}, Holm p "
        f"{cells[1]['p_upper_holm']:.4f}); h=4 mean D {cells[4]['mean']:+.4f} (t {cells[4]['t']:.2f}, Holm p "
        f"{cells[4]['p_upper_holm']:.4f}); half-life excess {out['curve']['excess_sd']['half_life_weeks']:.2f} w")


def stage_t1_rep():
    say("T1 replications: formation and evaluation (all panel rows week <= 164)")
    M = panel_mats(NW - 1)
    out = {}
    for seg in ("formation", "evaluation"):
        o, _ = t1_segment(seg, M)
        out[seg] = o
    pre = json.loads((RES / "t1_pre.json").read_text())
    # label family: one-sided upper p of every quoted label hypothesis, Holm across them
    fam = {}
    for h in rcl.DECISIVE:
        fam[f"L1_usd_pre_h{h}"] = pre["cells"][str(h)]["diff_usd"]["p_upper"]
    for h in (13, 26):
        fam[f"L2_pre_h{h}"] = pre["cells"][str(h)]["diff"]["p_upper"]
    for seg in ("formation", "evaluation"):
        for h in rcl.HORIZONS:
            fam[f"L3_{seg}_h{h}"] = out[seg]["cells"][h]["diff"]["p_upper"]
    lab = pre["labels"]
    from scipy import stats as _st
    l4 = lab["L4_btc_beta_h1"]
    fam["L4_intercept_pre_h1"] = float(_st.t.sf(l4["intercept_nw_t"], l4["n_weeks"] - 2))
    for h in rcl.DECISIVE:
        fam[f"L6_clip3_pre_h{h}"] = lab["L6_clip3"][str(h)]["p_upper"]
        fam[f"L7_top50_pre_h{h}"] = lab["L7_top50"][str(h)]["p_upper"]
    keys = sorted(fam)
    adj = rcl.holm([fam[k] for k in keys])
    out["label_family_holm"] = {k: {"p_upper": fam[k], "p_holm": float(a)} for k, a in zip(keys, adj)}
    save("t1_rep", out)
    say("T1 replications: " + "; ".join(f"{s} h={h} D {out[s]['cells'][h]['diff']['mean']:+.3f} (t "
                                         f"{out[s]['cells'][h]['diff']['t']:.2f})" for s in ("formation", "evaluation")
                                         for h in rcl.DECISIVE))


# ------------------------------------------------------------------------------------------------ shared T2-T4
def windows(e):
    """Grid-week windows of an event: climb [e-12, e], pre-climb [e-25, e-13], follow-up [e+1, min(e+13, 164)]
    and the span [e-25, min(e+13, 164)] (time bounds [from, to))."""
    lastf = min(e + 13, NW - 1)
    return {"climb": (e - 12, e), "pre": (e - 25, e - 13), "follow": (e + 1, lastf) if e + 1 <= NW - 1 else None,
            "span": (max(e - 25, 0), lastf)}


def tb(wk):
    return int(FROM[wk[0]]), int(TO[wk[1]])


def exposure_hours(prow, t0, t1, markets):
    """Signed USD exposure per market at each hour start t0 + k h of [t0, t1) (held over that hour)."""
    times = t0 + H * np.arange((t1 - t0) // H)
    if len(prow) == 0 or not markets:
        return np.zeros((len(markets), len(times))), times
    E, _, _ = rc.exposure(prow, list(markets), times)
    return E, times


def features(st):
    """{symbol: (bar_close array, X rows)} with the 13 T3 features (14 columns) known at each bar close."""
    out = {}
    for s in SYMS:
        x = st[st.symbol == s].sort_values("bar_open")
        hs, hc = L.hour_features(x.bar_close.values)
        X = np.column_stack([x[c].astype(float).values for c in L.FEATURES] + [hs, hc])
        out[s] = (x.bar_close.values.astype(np.int64), X)
    return out


def feat_at(F, sym, t):
    """Feature rows of the last bar closed at times t (bar_close == t)."""
    bc, X = F[sym]
    j = np.searchsorted(bc, np.asarray(t, dtype=np.int64))
    ok = (j < len(bc)) & (bc[np.clip(j, 0, len(bc) - 1)] == np.asarray(t))
    out = np.full((len(t), X.shape[1]), np.nan)
    out[ok] = X[j[ok]]
    return out


def sym_markets(mmap, rows_markets):
    return {s: sorted(m for m in rows_markets if mmap.get(m, (None,))[0] == s) for s in SYMS}


# ------------------------------------------------------------------------------------------------ T4 model
def stage_t4_model():
    if MODEL.exists():
        raise SystemExit(f"REFUSE: {MODEL} exists; the policy model is never retrained")
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    say("T4 model: formation climbers' climb hours, rows before 2025-10-01 only")
    ev, _, fp = events()
    held = set(fp.account[fp.held])
    fe = ev[ev.segment == "formation"]
    accs = sorted(set(fe.account))
    pos = trade_rows("positions", accs, held, ("pre", "formation"), r3.FORMATION[1])
    st = state(r3.FORMATION[1])
    F = features(st)
    mmap = market_map()
    by = dict(tuple(pos.groupby("account")))
    Xs, ys = [], []
    for _, r in fe.iterrows():
        w = windows(int(r.entry_week))
        s0, _ = tb(w["span"])
        c0, c1 = tb(w["climb"])
        p = by.get(r.account, pos.iloc[:0])
        p = p[(p.ts >= s0) & (p.ts < c1)]
        sm = sym_markets(mmap, set(p.market))
        for s in SYMS:
            E, times = exposure_hours(p, c0, c1, sm[s])
            Xs.append(feat_at(F, s, times))
            ys.append(L.exposure_class(E.sum(axis=0)))
    X = np.vstack(Xs)
    y = np.concatenate(ys)
    ok = np.isfinite(X).all(axis=1)
    X, y = X[ok], y[ok]
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000).fit(sc.transform(X), y)
    model = {"lane": "x_revclimb_v1", "rid": "R932", "what": "T4 exposure-sign policy: multinomial logistic "
             "(standardized features, L2, C 1.0, lbfgs, max_iter 1000) of the class of formation climbers' signed "
             "BTC / ETH exposure at each climb-window hour start on the 13 state features at the last closed bar",
             "classes": [int(c) for c in lr.classes_], "features": list(L.COLUMNS), "mean": sc.mean_.tolist(),
             "scale": sc.scale_.tolist(), "coef": lr.coef_.tolist(), "intercept": lr.intercept_.tolist(),
             "n_rows": int(len(y)), "n_rows_dropped_missing": int((~ok).sum()), "n_events": int(len(fe)),
             "n_accounts": len(accs), "class_counts": {int(c): int((y == c).sum()) for c in lr.classes_},
             "n_iter": int(np.max(lr.n_iter_)), "trained_utc": now(), "rows_before": r3.FORMATION[1]}
    P = L.model_proba(model, X[:20000])
    model["check_max_abs_diff_vs_sklearn"] = float(np.abs(P - lr.predict_proba(sc.transform(X[:20000]))).max())
    assert model["check_max_abs_diff_vs_sklearn"] < 1e-9
    MODEL.write_text(json.dumps(model, indent=1, sort_keys=True) + "\n")
    h = sha_file(MODEL)
    (RES / "policy_model.sha256").write_text(f"{h}  policy_model.json\n")
    save("t4_model", {"sha256": h, "n_rows": model["n_rows"], "class_counts": model["class_counts"],
                      "n_iter": model["n_iter"], "check": model["check_max_abs_diff_vs_sklearn"]})
    say(f"T4 model written: results/policy_model.json sha256 {h} ({model['n_rows']} rows)")


# ------------------------------------------------------------------------------------------------ T2
def lifecycles(f):
    """Per closed position lifecycle (fills of one account): open ts, close ts, base price pnl."""
    g = f[f.order_type.isin(TRADE_TYPES) & ~f.is_funding_settle]
    if len(g) == 0:
        return pd.DataFrame(columns=["open", "close", "pnl"])
    a = g.groupby("position_lifecycle_id").agg(open=("ts", "min"), pnl=("base_pnl_usd", "sum"))
    c = g[g.size_after_usd <= 0].groupby("position_lifecycle_id").ts.max().rename("close")
    return a.join(c, how="inner")


def fill_measures(f, p, w0, w1, s0, n_active, mmap, px):
    """Leverage, concentration, pyramiding, martingale, disposition, fills per active week in [w0, w1); rows from the
    span start s0 give the position state at w0."""
    pw = p[(p.ts >= w0) & (p.ts < w1)]
    lev = L.leverage(pw.size_after_usd.values, pw.collateral_after_usd.values)
    ps = p[(p.ts >= s0) & (p.ts < w1)]
    E, _ = exposure_hours(ps, w0, w1, sorted(set(ps.market)))
    conc = L.concentration(E)
    # pyramiding / martingale on increase rows of the window
    pyr = mart = np.nan
    n_add = 0
    inc = []
    for (m, col, lg), g in ps.groupby(["market", "collateral_token", "is_long"], sort=False):
        g = g.sort_values(["ts", "block"], kind="stable")
        sym, dec = mmap.get(m, (None, None))
        size_prev = g.size_after_usd.shift(1).values
        tok_prev = np.array([float(x) if isinstance(x, str) and x else np.nan for x in g.size_after_tokens_raw.shift(1).values])
        for k, row in enumerate(g.itertuples(index=False)):
            if row.type != "increase" or not (w0 <= row.ts < w1):
                continue
            prev = row.size_after_usd - row.size_delta_usd
            entry = np.nan
            if prev > 1e-9 and k > 0 and dec is not None and np.isfinite(tok_prev[k]) and tok_prev[k] > 0:
                entry = size_prev[k] / (tok_prev[k] / 10 ** dec)
            mark = np.nan
            if sym in px.close:
                j = px.idx(row.ts) - 1
                if 0 <= j < px.n:
                    mark = px.close[sym][j]
            inc.append((prev, entry, mark, bool(lg)))
    if inc:
        a = np.array(inc, dtype=object)
        pyr, mart, n_add = L.add_shares(a[:, 0].astype(float), a[:, 1].astype(float), a[:, 2].astype(float),
                                        a[:, 3].astype(bool))
    fs = f[(f.ts >= s0) & (f.ts < w1)]
    lc = lifecycles(fs)
    lc = lc[(lc.close >= w0) & (lc.close < w1)]
    disp = L.disposition(lc.open.values, lc.close.values, lc.pnl.values) if len(lc) else np.nan
    nf = int((fs[(fs.ts >= w0)].order_type.isin(TRADE_TYPES) & ~fs[(fs.ts >= w0)].is_funding_settle).sum())
    freq = nf / n_active if n_active > 0 else np.nan
    return {"leverage": lev, "concentration": conc, "pyramiding": pyr, "martingale": mart, "disposition": disp,
            "fill_freq": freq, "n_increase_classified": n_add, "n_lifecycles_closed": int(len(lc)), "n_fills": nf}


def frame_measures(M, i, wk):
    a, b = wk
    m, v = M["mtm"][i, a:b + 1], M["vol"][i, a:b + 1]
    n_act = int(M["act"][i, a:b + 1].sum())
    return {"house_money": L.house_money(m, v),
            "closed_freq": float(M["closed"][i, a:b + 1].sum() / n_act) if n_act > 0 else np.nan}, n_act


MEASURES = ("leverage", "concentration", "pyramiding", "martingale", "disposition", "house_money", "fill_freq",
            "closed_freq")
FRAME_M = ("house_money", "closed_freq")


def stage_t2():
    say("T2: attribution, behaviour, blow-up base rate (all windows)")
    ev, mc, fp = events()
    held = set(fp.account[fp.held])
    ctrl = mc[mc.control_account.notna() & (mc["rank"] >= 1)]
    r1 = ctrl[ctrl["rank"] == 1].set_index("event_id").control_account.to_dict()
    accs_fill = sorted(set(ev.account) | set(r1.values()))
    fills = trade_rows("fills", accs_fill, held, ("pre", "formation", "evaluation"), CUT)
    pos = trade_rows("positions", accs_fill, held, ("pre", "formation", "evaluation"), CUT)
    fb, pb = dict(tuple(fills.groupby("account"))), dict(tuple(pos.groupby("account")))
    M = panel_mats(NW - 1, accounts=sorted(set(ev.account) | set(ctrl.control_account)))
    ai = {a: k for k, a in enumerate(M["accounts"])}
    st = state(CUT)
    mmap = market_map()
    alts = sorted({s for s, _ in mmap.values() if s and s not in SYMS})
    px = Prices(st, alts)
    empty_f, empty_p = fills.iloc[:0], pos.iloc[:0]
    rows = []
    for _, r in ev.iterrows():
        e = int(r.entry_week)
        w = windows(e)
        s0, s1 = tb(w["span"])
        rec = {"event_id": int(r.event_id), "account": r.account, "entry_week": e, "segment": r.segment,
               "kind": r.kind}
        f, p = fb.get(r.account, empty_f), pb.get(r.account, empty_p)
        f, p = f[(f.ts >= s0) & (f.ts < s1)], p[(p.ts >= s0) & (p.ts < s1)]
        i = ai[r.account]
        for wn in ("climb", "pre", "follow"):
            if w[wn] is None:
                continue
            w0, w1 = tb(w[wn])
            fm, n_act = frame_measures(M, i, w[wn])
            rec.update({f"{wn}_{k}": v for k, v in fm.items()})
            rec[f"{wn}_active_weeks"] = n_act
            for k, v in fill_measures(f, p, w0, w1, s0, n_act, mmap, px).items():
                rec[f"{wn}_{k}"] = v
        # controls on the climb window: rank-1 for fill measures, all 5 for frame measures
        cw = w["climb"]
        w0, w1 = tb(cw)
        cs = ctrl[ctrl.event_id == r.event_id].control_account.tolist()
        fr = [frame_measures(M, ai[c], cw)[0] for c in cs if c in ai]
        for k in FRAME_M:
            vals = np.array([x[k] for x in fr], dtype=float)
            rec[f"ctrl_{k}"] = float(np.nanmean(vals)) if np.isfinite(vals).any() else np.nan
        c1 = r1.get(int(r.event_id))
        if c1 is not None and c1 in ai:
            fc, pc_ = fb.get(c1, empty_f), pb.get(c1, empty_p)
            fc, pc_ = fc[(fc.ts >= s0) & (fc.ts < s1)], pc_[(pc_.ts >= s0) & (pc_.ts < s1)]
            n_act_c = int(M["act"][ai[c1], cw[0]:cw[1] + 1].sum())
            for k, v in fill_measures(fc, pc_, w0, w1, s0, n_act_c, mmap, px).items():
                rec[f"ctrl_{k}"] = v
        # attribution on the climb window (mapped markets with prices over the whole window and >= 168 beta hours)
        pc = p[p.ts < w1]
        mk = sorted(set(pc.market))
        i0, n = px.idx(w0), (w1 - w0) // H
        use, rr, beta = [], [], []
        for m in mk:
            s = mmap.get(m, (None,))[0]
            if s is None or s not in px.ret:
                continue
            rm = px.ret[s][i0:i0 + n]
            if not np.isfinite(rm).all():
                continue
            if s == "BTCUSDT":
                b = 1.0
            else:
                b = L.ols_slope(px.ret[s][max(i0 - 720, 0):i0], px.ret["BTCUSDT"][max(i0 - 720, 0):i0])
                if np.isfinite(px.ret[s][max(i0 - 720, 0):i0]).sum() < 168 or not np.isfinite(b):
                    continue
            use.append(m)
            rr.append(rm)
            beta.append(b)
        E, _ = exposure_hours(pc, w0, w1, use)
        if use:
            att = L.attribution(E, np.array(rr), np.array(beta), px.ret["BTCUSDT"][i0:i0 + n])
        else:
            att = {k: 0.0 for k in ("P", "BETA", "SELECTION", "TIMING_SIGN", "SIZING")}
        climb_mtm = float(M["mtm"][i, cw[0]:cw[1] + 1].sum())
        rec.update({f"att_{k}": v for k, v in att.items()})
        rec.update({"att_markets": len(use), "att_markets_all": len(mk), "climb_mtm": climb_mtm,
                    "att_residual": climb_mtm - att["P"]})
        # blow-up base rate
        if w["follow"] is not None:
            a_, b_ = w["follow"]
            capref = float(M["cap"][i, cw[0]:cw[1] + 1].max())
            rec["dd_hit"] = L.drawdown_hit(M["mtm"][i, a_:b_ + 1], capref)
            f0, f1 = tb(w["follow"])
            rec["liq_hit"] = bool(((f.ts >= f0) & (f.ts < f1) & (f.order_type == rc.LIQUIDATION)).any())
            rec["follow_weeks"] = b_ - a_ + 1
        else:
            rec.update({"dd_hit": False, "liq_hit": False, "follow_weeks": 0})
        rec["climb_fill_count"] = int(((f.ts >= w0) & (f.ts < w1)).sum())
        rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(RES / "t2_events.csv", index=False)
    out = t2_summary(df)
    save("t2", out)
    say(f"T2: {len(df)} events; blow-up base rate {out['base_rate']['all']['all']['rate']:.3f}")


def t2_summary(df):
    from lab.revtop_clone import wilson
    out = {"n_events": int(len(df)), "behaviour": {}, "attribution": {}, "base_rate": {}}
    for seg in ("pre", "formation", "evaluation", "all"):
        g = df if seg == "all" else df[df.segment == seg]
        # behaviour medians and contrasts
        beh = {"n": int(len(g)), "medians": {}, "tests": {}}
        for k in MEASURES:
            beh["medians"][k] = {wn: float(np.nanmedian(g[f"{wn}_{k}"])) if f"{wn}_{k}" in g and np.isfinite(g[f"{wn}_{k}"]).any() else None
                                 for wn in ("pre", "climb", "follow", "ctrl")}
        if seg != "all":
            ps, keys = [], []
            for k in MEASURES:
                seas = g[g.kind == "seasoned"]
                tests = {"climb_vs_preclimb": seas[f"climb_{k}"] - seas[f"pre_{k}"],
                         "climb_vs_followup": g[f"climb_{k}"] - g.get(f"follow_{k}", np.nan),
                         "climb_vs_controls": g[f"climb_{k}"] - g[f"ctrl_{k}"]}
                for tn, dlt in tests.items():
                    dl = np.asarray(dlt, dtype=float)
                    p = L.wilcoxon_p(dl)
                    fin = dl[np.isfinite(dl)]
                    beh["tests"][f"{k}|{tn}"] = {"n": int(len(fin)), "median_diff": float(np.median(fin)) if len(fin) else None,
                                                "p_two_sided": p}
                    ps.append(p)
                    keys.append(f"{k}|{tn}")
            pv = np.array([x if np.isfinite(x) else 1.0 for x in ps])
            adj = rcl.holm(pv)
            for k_, a in zip(keys, adj):
                beh["tests"][k_]["p_holm_segment"] = float(a)
        out["behaviour"][seg] = beh
        # attribution
        P = g["att_P"].values
        comp = {}
        for c in ("BETA", "SELECTION", "TIMING_SIGN", "SIZING"):
            x = g[f"att_{c}"].values
            nz = P != 0
            comp[c] = {"pooled_share_of_P": float(x.sum() / P.sum()) if P.sum() != 0 else None,
                       "median_share_of_P": float(np.median(x[nz] / P[nz])) if nz.any() else None,
                       "sum_usd": float(x.sum()), "median_usd": float(np.median(x)), "wilcoxon_p": L.wilcoxon_p(x)}
        if seg != "all":
            adj = rcl.holm([comp[c]["wilcoxon_p"] if comp[c]["wilcoxon_p"] is not None and np.isfinite(comp[c]["wilcoxon_p"]) else 1.0 for c in comp])
            for c, a in zip(comp, adj):
                comp[c]["p_holm_segment"] = float(a)
        out["attribution"][seg] = {"components": comp, "P_sum_usd": float(P.sum()), "climb_mtm_sum_usd": float(g.climb_mtm.sum()),
                                   "residual_sum_usd": float(g.att_residual.sum()),
                                   "events_with_mapped_markets": int((g.att_markets > 0).sum()),
                                   "beta_sign_share_positive": float((g.att_BETA > 0).mean()) if len(g) else None}
        # base rate
        br = {}
        for kind in ("all", "new", "seasoned"):
            h = g if kind == "all" else g[g.kind == kind]
            hit = (h.dd_hit | h.liq_hit).values
            full = h[h.follow_weeks >= 13]
            fh = (full.dd_hit | full.liq_hit).values
            p_, lo, hi = wilson(int(hit.sum()), int(len(h)))
            pf, lf, hf = wilson(int(fh.sum()), int(len(full)))
            br[kind] = {"n": int(len(h)), "hits": int(hit.sum()), "rate": p_, "wilson95": [lo, hi],
                        "drawdown_hits": int(h.dd_hit.sum()), "liquidation_hits": int(h.liq_hit.sum()),
                        "full_followup": {"n": int(len(full)), "hits": int(fh.sum()), "rate": pf, "wilson95": [lf, hf]}}
        out["base_rate"][seg] = br
    return out


# ------------------------------------------------------------------------------------------------ T3
def t3_rows(evs, fb, pb, F, mmap, empty_f):
    """Entry-state rows: per event, symbol and climb-window hour: features at the bar closed at the hour start,
    label = sign of the hour's summed fill direction x size in that symbol's markets."""
    Xs, ys, gs = [], [], []
    for _, r in evs.iterrows():
        w = windows(int(r.entry_week))
        c0, c1 = tb(w["climb"])
        f = fb.get(r.account, empty_f)
        f = f[(f.ts >= c0) & (f.ts < c1) & f.order_type.isin(TRADE_TYPES) & ~f.is_funding_settle]
        n = (c1 - c0) // H
        times = c0 + H * np.arange(n)
        for s in SYMS:
            fs = f[f.market.map(lambda m: mmap.get(m, (None,))[0]) == s]
            d = rc.fill_direction(fs.order_type.values, fs.is_long.values)
            ys.append(L.hour_labels(fs.ts.values, d, fs.size_delta_usd.values, c0, n))
            Xs.append(feat_at(F, s, times))
            gs.append(np.full(n, r.account, dtype=object))
    X, y, g = np.vstack(Xs), np.concatenate(ys), np.concatenate(gs)
    ok = np.isfinite(X).all(axis=1)
    return X[ok], y[ok], g[ok], int((~ok).sum())


def class_index(y):
    return np.searchsorted(np.array([-1, 0, 1]), y)


def fit_models(X, y):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000)).fit(X, y)
    gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=3, l2_regularization=1.0,
                                        random_state=SEED).fit(X, y)
    return {"logistic": lr, "boosting": gb}


def proba3(model, X):
    P = model.predict_proba(X)
    out = np.zeros((len(X), 3))
    for j, c in enumerate(model.classes_):
        out[:, int(np.searchsorted([-1, 0, 1], c))] = P[:, j]
    return out


def score(y, P, prior):
    yi = class_index(y)
    fill = y != 0
    return {"n": int(len(y)), "logloss": L.logloss(yi, P), "logloss_prior": L.logloss(yi, np.tile(prior, (len(y), 1))),
            "logloss_skill": L.logloss_skill(yi, P, prior),
            "auc_buy_vs_sell": L.auc(P[fill, 2] - P[fill, 0], y[fill] == 1), "n_fill_hours": int(fill.sum()),
            "class_counts": {int(c): int((y == c).sum()) for c in (-1, 0, 1)}}


def perm_groups():
    cols = list(L.COLUMNS)
    g = [(c, [cols.index(c)]) for c in L.FEATURES]
    g.append(("hour_of_day", [cols.index("hour_sin"), cols.index("hour_cos")]))
    return g


def stage_t3():
    from sklearn.model_selection import GroupKFold
    say("T3: entry-state models and pre-jump positioning")
    ev, _, fp = events()
    held = set(fp.account[fp.held])
    accs = sorted(set(ev.account))
    fills = trade_rows("fills", accs, held, ("pre", "formation", "evaluation"), CUT)
    fb = dict(tuple(fills.groupby("account")))
    st = state(CUT)
    F = features(st)
    mmap = market_map()
    empty_f = fills.iloc[:0]
    data = {seg: t3_rows(ev[ev.segment == seg], fb, None, F, mmap, empty_f) for seg in ("formation", "evaluation", "pre")}
    out = {"rows": {seg: {"n": int(len(v[1])), "dropped_missing": v[3]} for seg, v in data.items()}, "cv": {}, "oot": {}}
    X, y, g, _ = data["formation"]
    rng = np.random.default_rng(SEED)
    held_P = {m: np.zeros((len(y), 3)) for m in ("logistic", "boosting")}
    prior_rows = np.zeros((len(y), 3))
    imp = {m: {name: [] for name, _ in perm_groups()} for m in ("logistic", "boosting")}
    for k, (tr, te) in enumerate(GroupKFold(n_splits=5).split(X, y, g)):
        mods = fit_models(X[tr], y[tr])
        pr = np.array([(y[tr] == c).mean() for c in (-1, 0, 1)])
        prior_rows[te] = pr
        for m, mod in mods.items():
            P = proba3(mod, X[te])
            held_P[m][te] = P
            base = L.logloss(class_index(y[te]), P)
            for name, cols in perm_groups():
                Xp = X[te].copy()
                perm = rng.permutation(len(te))
                Xp[:, cols] = Xp[perm][:, cols]
                imp[m][name].append(L.logloss(class_index(y[te]), proba3(mod, Xp)) - base)
        say(f"T3 CV fold {k + 1}/5 done")
    yi = class_index(y)
    for m in held_P:
        fill = y != 0
        out["cv"][m] = {"n": int(len(y)), "logloss": L.logloss(yi, held_P[m]),
                        "logloss_prior": L.logloss(yi, prior_rows),
                        "logloss_skill": 1.0 - L.logloss(yi, held_P[m]) / L.logloss(yi, prior_rows),
                        "auc_buy_vs_sell": L.auc(held_P[m][fill, 2] - held_P[m][fill, 0], y[fill] == 1),
                        "n_fill_hours": int(fill.sum()), "n_accounts": int(len(set(g))),
                        "permutation_importance_logloss": {n: float(np.mean(v)) for n, v in imp[m].items()}}
    mods = fit_models(X, y)
    prior = np.array([(y == c).mean() for c in (-1, 0, 1)])
    lr = mods["logistic"]
    out["logistic_coef_standardized"] = {int(c): dict(zip(L.COLUMNS, lr[-1].coef_[j].tolist()))
                                         for j, c in enumerate(lr[-1].classes_)}
    out["formation_class_prior"] = prior.tolist()
    for seg in ("evaluation", "pre"):
        Xo, yo, _, _ = data[seg]
        out["oot"][seg] = {m: score(yo, proba3(mod, Xo), prior) for m, mod in mods.items()}
    out["prejump"] = prejump_study(ev, fb, st, mmap, empty_f)
    out["candidate_20251010"] = candidate_event(ev, fb, st, mmap, held, fp)
    save("t3", out)
    say("T3: CV skill logistic {:.4f} boosting {:.4f}; pre-jump p {}".format(
        out["cv"]["logistic"]["logloss_skill"], out["cv"]["boosting"]["logloss_skill"],
        {s: round(v["p_pooled"], 3) for s, v in out["prejump"].items() if v.get("p_pooled") is not None}))


def jump_table(st):
    j = st[st.jump_4sd_unscheduled & st.symbol.isin(SYMS)]
    return {s: (j[j.symbol == s].bar_open.values.astype(np.int64), j[j.symbol == s].r_1h.values.astype(float)) for s in SYMS}


def prejump_study(ev, fb, st, mmap, empty_f, n_draws=1000):
    jumps = jump_table(st)
    rng = np.random.default_rng(SEED)
    out = {}
    for seg in ("pre", "formation", "evaluation"):
        g = ev[ev.segment == seg]
        T, S, Dd, Z, W0, W1, denom = [], [], [], [], [], [], 0.0
        per_event = []
        M = panel_mats(NW - 1, accounts=sorted(set(g.account))) if len(g) else None
        ai = {a: k for k, a in enumerate(M["accounts"])} if M else {}
        for _, r in g.iterrows():
            w = windows(int(r.entry_week))
            c0, c1 = tb(w["climb"])
            f = fb.get(r.account, empty_f)
            f = f[(f.ts >= c0) & (f.ts < c1) & f.order_type.isin(rc.INCREASE) & ~f.is_funding_settle]
            sym = f.market.map(lambda m: mmap.get(m, (None,))[0]).values
            keep = np.isin(sym, SYMS)
            f, sym = f[keep], sym[keep]
            cm = float(M["mtm"][ai[r.account], w["climb"][0]:w["climb"][1] + 1].sum())
            denom += abs(cm)
            d = np.where(f.is_long.values, 1.0, -1.0)
            T.append(f.ts.values.astype(np.int64))
            S.append(sym)
            Dd.append(d)
            Z.append(f.size_delta_usd.values.astype(float))
            W0.append(np.full(len(f), c0, dtype=np.int64))
            W1.append(np.full(len(f), c1, dtype=np.int64))
            per_event.append(len(f))
        if not T or sum(per_event) == 0:
            out[seg] = {"n_events": int(len(g)), "n_fills": 0, "p_pooled": None}
            continue
        ts, sy, dd, sz = np.concatenate(T), np.concatenate(S), np.concatenate(Dd), np.concatenate(Z)
        w0, w1 = np.concatenate(W0), np.concatenate(W1)
        ev_idx = np.repeat(np.arange(len(per_event)), per_event)
        num, good = L.prejump(ts, sy, dd, sz, jumps)
        obs, obs_good = float(num.sum()), float(good.sum())
        ge = ge_good = 0
        L_ev = np.array([(int(W1[k][0]) - int(W0[k][0])) if per_event[k] else 1 for k in range(len(per_event))])
        for _ in range(n_draws):
            off = rng.integers(0, L_ev)
            shifted = L.circular_shift(ts, w0, w1, off[ev_idx])
            n2, g2 = L.prejump(shifted, sy, dd, sz, jumps)
            ge += int(n2.sum() >= obs)
            ge_good += int(g2.sum() >= obs_good)
        out[seg] = {"n_events": int(len(g)), "n_events_with_fills": int(sum(1 for x in per_event if x)),
                    "n_fills": int(len(ts)), "n_fills_before_jumps": int((num != 0).sum()),
                    "numerator_usd": obs, "sum_abs_climb_mtm_usd": denom, "pooled_Q": obs / denom if denom > 0 else None,
                    "p_pooled": (ge) / n_draws, "correct_sign_pairs": obs_good, "p_correct_sign": ge_good / n_draws,
                    "n_draws": n_draws, "n_jump_hours": {s: int(len(jumps[s][0])) for s in SYMS}}
    return out


def candidate_event(ev, fb, st, mmap, held, fp):
    d0, d1 = 1760054400, 1760140800                         # 2025-10-10 00:00Z .. 2025-10-11 00:00Z
    j = st[(st.symbol == "BTCUSDT") & st.jump_4sd_unscheduled & (st.bar_open >= d0) & (st.bar_open < d1)]
    if len(j) == 0:
        return {"jump_found": False}
    tj = int(j.bar_open.iloc[0])
    rj = float(j.r_1h.iloc[0])
    accs = []
    for _, r in ev.iterrows():
        w = windows(int(r.entry_week))
        s0, s1 = tb(w["span"])
        if s0 <= tj - 6 * H and tj < s1:
            accs.append(r.account)
    accs = sorted(set(accs))
    pos = trade_rows("positions", accs, held, ("pre", "formation", "evaluation"), tj) if accs else None
    net_before, net_6h, n_inc, inc_usd = 0.0, 0.0, {"long": 0, "short": 0}, {"long": 0.0, "short": 0.0}
    with_exp = 0
    for a in accs:
        p = pos[pos.account == a]
        e = ev[ev.account == a]
        s0 = min(tb(windows(int(x))["span"])[0] for x in e.entry_week)
        p = p[p.ts >= s0]
        mk = [m for m in set(p.market) if mmap.get(m, (None,))[0] in SYMS]
        if not mk:
            continue
        E, _, _ = rc.exposure(p, mk, np.array([tj - 6 * H, tj]))
        net_6h += float(E[:, 0].sum())
        net_before += float(E[:, 1].sum())
        with_exp += int(np.abs(E[:, 1]).sum() > 0)
        f = fb.get(a)
        if f is not None:
            f = f[(f.ts >= tj - 6 * H) & (f.ts <= tj - H) & f.order_type.isin(rc.INCREASE) & ~f.is_funding_settle
                  & f.market.map(lambda m: mmap.get(m, (None,))[0]).isin(SYMS)]
            for side, gg in (("long", f[f.is_long]), ("short", f[~f.is_long])):
                n_inc[side] += int(len(gg))
                inc_usd[side] += float(gg.size_delta_usd.sum())
    return {"jump_found": True, "jump_bar_open_utc": datetime.fromtimestamp(tj, tz=timezone.utc).isoformat(),
            "jump_r_1h": rj, "climber_accounts_in_span": len(accs), "accounts_with_btc_eth_exposure_at_jump": with_exp,
            "net_btc_eth_exposure_usd_6h_before": net_6h, "net_btc_eth_exposure_usd_at_jump_open": net_before,
            "increase_fills_1_6h_before": n_inc, "increase_usd_1_6h_before": inc_usd}


# ------------------------------------------------------------------------------------------------ T4 strategy
def stage_t4():
    model = json.loads(MODEL.read_text())
    want = (RES / "policy_model.sha256").read_text().split()[0]
    if sha_file(MODEL) != want:
        raise SystemExit("REFUSE: policy_model.json differs from policy_model.sha256")
    say("T4: the decoded policy as a strategy (evaluation gate 0, formation in sample, pre backward)")
    st = state(CUT)
    weeks = list(zip(FROM.tolist(), TO.tolist()))
    F = features(st)
    costs = {"1x": rc.COST_BP, "2x": 2 * rc.COST_BP, "3x": 3 * rc.COST_BP, "gmx6": 6.0}
    wk = {c: np.zeros(NW) for c in costs}
    gross = np.zeros(NW)
    turnover = np.zeros(NW)
    for s in SYMS:
        x = st[st.symbol == s].sort_values("bar_open")
        bc, X = F[s]
        sig = L.policy_signal(model, X)
        close = x.close.values
        ret = close / np.concatenate([[np.nan], close[:-1]]) - 1.0
        rate = x.funding_rate_per_hour.values
        opens = x.bar_open.values
        for c, bp in costs.items():
            n_, g_, k_, _ = rc.clone_leg(sig, ret, rate, bp, delay=1)
            wk[c] += fwd.weekly_sums(n_, opens, weeks) / len(SYMS)
            if c == "1x":
                gross += fwd.weekly_sums(g_, opens, weeks) / len(SYMS)
                turnover += fwd.weekly_sums(k_ / (bp * 1e-4), opens, weeks) / len(SYMS)
    btc = btc_week_returns(st, range(NW))
    days = (TO - FROM) / 86400.0
    out = {"model_sha256": want, "windows": {}}
    for seg, (a, b) in rcl.SEGMENTS.items():
        sl = slice(a, b + 1)
        res = {"weeks": [a, b], "n_weeks": b - a + 1, "turnover_per_year": float(turnover[sl].mean() * 52)}
        for c in costs:
            x = wk[c][sl]
            m, lrsd, t = rc.nw_t(x)
            cash = rc.CASH_BP_DAY * 1e-4 * days[sl]
            stake = rc.STAKE_BP_DAY * 1e-4 * days[sl]
            ann = float(x.mean() * 52)
            a_, ta, b_, tb_ = rc.ols_nw(x, btc[sl])
            res[c] = {"mean_week": m, "annual_simple": ann, "after_tax": rc.after_tax(ann), "nw_t": t,
                      "sharpe": float(x.mean() / x.std(ddof=1) * math.sqrt(52)) if x.std(ddof=1) > 0 else 0.0,
                      "minus_cash_nw_t": rc.nw_t(x - cash)[2], "minus_cash_annual": float((x - cash).mean() * 52),
                      "minus_stake_annual": float((x - stake).mean() * 52), "btc_beta": b_, "btc_beta_t": tb_,
                      "alpha_week": a_, "alpha_t": ta}
        res["gross_1x_annual"] = float(gross[sl].mean() * 52)
        res["verdict"] = rc.t3_verdict(res["1x"]["annual_simple"], res["2x"]["annual_simple"], res["1x"]["nw_t"] >= rc.T_PASS)
        out["windows"][seg] = res
    out["verdict_evaluation"] = out["windows"]["evaluation"]["verdict"]
    out["labels"] = {"formation": "in sample (the policy was trained on formation climbers' exposure classes)",
                     "pre": "backward out-of-time label (market data before the training window)"}
    pd.DataFrame({"week": GRID.week, "segment": GRID.segment, "net_1x": wk["1x"], "net_2x": wk["2x"],
                  "net_3x": wk["3x"], "net_gmx6": wk["gmx6"], "gross_1x": gross}).to_csv(RES / "t4_weekly.csv", index=False)
    save("t4", out)
    e = out["windows"]["evaluation"]
    say(f"T4 {out['verdict_evaluation']}: evaluation 1x {e['1x']['annual_simple']:+.4f}/yr (NW t {e['1x']['nw_t']:.2f}), "
        f"2x {e['2x']['annual_simple']:+.4f}/yr, after tax {e['1x']['after_tax']:+.4f}")


# ------------------------------------------------------------------------------------------------ main
RUN = {"t1_pre": stage_t1_pre, "t4_model": stage_t4_model, "t1_rep": stage_t1_rep, "t2": stage_t2,
       "t3": stage_t3, "t4": stage_t4}


def run_stages():
    for s in STAGES:
        if (RES / f"{s}.json").exists():
            say(f"stage {s}: results/{s}.json exists, not recomputed")
            continue
        t0 = time.time()
        RUN[s]()
        say(f"stage {s} done in {time.time() - t0:.0f} s")
        with open(RES / "read_log.txt", "a") as fh:
            fh.write("\n".join(LOG) + "\n")
        LOG.clear()
    inputs = json.loads((RES / "inputs.json").read_text())
    inputs["data_files_checked"] = sorted(set(inputs.get("data_files_checked", [])) |
                                          {str(Path(k).relative_to(ROOT)) for k in CHECKED})
    (RES / "inputs.json").write_text(json.dumps(inputs, indent=1, sort_keys=True) + "\n")


def cmd_read():
    inputs = verify_inputs()
    if MARK.exists():
        raise SystemExit(f"REFUSE: {MARK.relative_to(ROOT)} exists; the read runs once (use resume after a crash)")
    RES.mkdir(parents=True, exist_ok=True)
    MARK.write_text(json.dumps({"started_utc": now(), "prereg_sha256": inputs["prereg_sha256"]}) + "\n")
    (RES / "inputs.json").write_text(json.dumps(inputs, indent=1, sort_keys=True) + "\n")
    run_stages()


def cmd_resume():
    verify_inputs()
    if not MARK.exists():
        raise SystemExit("REFUSE: no read started; use read")
    say("resume: continuing the one read")
    run_stages()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("read", "resume"))
    a = ap.parse_args()
    {"read": cmd_read, "resume": cmd_resume}[a.cmd]()


if __name__ == "__main__":
    main()
