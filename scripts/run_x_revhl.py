"""R931 x_revhl_v1 runner (REVERSE-2 track, REV2-READ 2026-12-23). The frozen PREREG is experiments/x_revhl_v1/PREREG.md.

    python scripts/run_x_revhl.py dryrun [--plant S]  # formation part on the real formation nodes; the evaluation
                                                       # panel, BTC returns and the T4 end capture are synthetic (top 100
                                                       # planted at Sharpe S); never opens evaluation/ or BTC rows
    python scripts/run_x_revhl.py read                 # the frozen read, once: refuses if results/.read_started exists

T1 (with labels L1-L11) and T4 use lab/revhltop.py as frozen; L6 reuses lab/revtop.bh_count and bsw_shares (R930,
frozen). The optional T2/T3 labels are not run by this script (decided before the read; see FINDINGS).

Every read is bounded at read time: evaluation/evaluation_long.parquet with the pyarrow filter ts in the 12 evaluation
nodes (largest ts asserted 20260914031920 < 20261001000000); BTCUSDT 1h and 1m klines with t < 1790812800000. The
formation part is built exactly as scripts/x_revhl_power.py does, and the read refuses if it differs from power.json.

Choices the PREREG leaves open, fixed here before the read:
- Holm family: every label test statistic below (29). Each p is one-sided in the direction of the statistic's sign
  (the claim quoted): normal for the bootstrap z values, Student t for the drift and GLS t values (L2 and L3's money
  view 10 df, L8 9 df). Holm is also given on the two-sided p. A label is quoted as significant when its
  Holm-adjusted one-sided p <= 0.02275 (the z 2.0 bar).
- L5 and L7 count control addresses once each (distinct), as the DATA_GAP rule does.
- L7 "no evaluation volume": the sum of positive sub-period volume steps is 0.
- L10 drops the 5 top addresses with the largest evaluation Sharpe (ties by address) with their controls.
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
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg, revhl as rh, revhltop as rt, revtop  # noqa: E402

LANE = ROOT / "experiments" / "x_revhl_v1"
PREREG = LANE / "PREREG.md"
POWER = LANE / "power.json"
RES = LANE / "results"
MARK = RES / ".read_started"
DATA = ROOT / "data" / "rev_hl_20261223"
PROV = ROOT / "docs" / "provenance" / "rev_hl_20261223.json"
KL1H = ROOT / "data" / "klines_1h" / "BTCUSDT.parquet"
KL1M = ROOT / "data" / "klines_1m" / "BTCUSDT.parquet"
KL1H_PROV = ROOT / "docs" / "provenance" / "klines_1h.json"
CUT_MS = 1790812800000
CUT_TS = "20261001000000"
END_TS = "20260914031920"
N_TABLE = 13
HOUR_MS = 3_600_000
RETAIL_CAP = 100_000.0                     # L4: capital scale <= 100k USD
P_BAR = float(stats.norm.sf(rt.T_PASS))    # one-sided p of z 2.0 = 0.02275
F_COLS = ["address", "ts", "account_value", "pnl_cum", "vlm_cum", "month_pnl", "month_vlm", "allTime_pnl",
          "perpMonth_vlm"]
E_COLS = ["address", "ts", "account_value", "pnl_cum", "vlm_cum"]
VIEWS = (("L9_formation_usd_pnl", "pnl"), ("L9b_boundary_alltime_pnl", "allTime_pnl"),
         ("L9c_boundary_month_pnl", "month_pnl"))
TRIALS = {"T1": 16, "T4": 36, "T2": 0, "T3": 0}


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ----------------------------------------------------------------------------------------------- small helpers (KATs)
def holm(p):
    """Holm step-down adjusted p values (monotone, capped at 1), in the input order."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(np.argsort(p, kind="stable")):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj


def p_one_sided(z, df=None):
    """One-sided p in the direction of the statistic's sign (the claim quoted): 1 - Phi(|z|), or the Student t
    tail with `df` degrees of freedom for a t statistic."""
    if not np.isfinite(z):
        return float("nan")
    return float(stats.norm.sf(abs(z)) if df is None else stats.t.sf(abs(z), df))


def close_at_nodes(t_open_ms, close, node_ms, bar_ms=HOUR_MS):
    """Close of the last bar closed at or before each node time (bar open + bar_ms <= node); also returns the bar
    opens used. Bars must be sorted by open time."""
    t = np.asarray(t_open_ms, dtype=np.int64)
    idx = np.searchsorted(t + bar_ms, np.asarray(node_ms, dtype=np.int64), side="right") - 1
    if (idx < 0).any():
        raise ValueError("a node precedes the first closed bar")
    return np.asarray(close, dtype=float)[idx], t[idx]


def rate(k, n):
    lo, hi = rt.wilson(k, n)
    return {"k": int(k), "n": int(n), "p": k / n if n else float("nan"), "wilson95": [lo, hi]}


# ----------------------------------------------------------------------------------------------- input verification
def prereg_table():
    rows = {}
    for line in PREREG.read_text().splitlines():
        m = re.match(r"^\| (\S+) .*\| ([0-9a-f]{64}) \|$", line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def verify_inputs():
    out = {"prereg_sha256": prereg.verify(PREREG)}
    table = prereg_table()
    if len(table) != N_TABLE:
        raise SystemExit(f"REFUSE: PREREG sha table has {len(table)} rows, expected {N_TABLE}")
    for path, want in table.items():
        got = sha_file(ROOT / path)
        if got != want:
            raise SystemExit(f"REFUSE: {path} sha256 {got} != frozen {want}")
    out["prereg_table"] = {"rows": len(table), "all_match": True}
    prov = json.loads(PROV.read_text())
    listed = {r["path"]: r["sha256"] for r in prov["file_hashes"]}
    on_disk = {str(p.relative_to(DATA)) for p in DATA.rglob("*") if p.is_file()}
    if on_disk != set(listed):
        raise SystemExit(f"REFUSE: data/rev_hl_20261223 files differ from the provenance list "
                         f"(extra {sorted(on_disk - set(listed))[:5]}, missing {sorted(set(listed) - on_disk)[:5]})")
    for rel, want in listed.items():
        if sha_file(DATA / rel) != want:
            raise SystemExit(f"REFUSE: data/rev_hl_20261223/{rel} differs from its provenance")
    out["rev_hl_files_checked"] = len(listed)
    out["rev_hl_combined_sha256"] = prov["combined_sha256"]
    kp = json.loads(KL1H_PROV.read_text())
    rec = next(r for r in kp["file_hashes"] if r["path"] == "BTCUSDT.parquet")
    got = sha_file(KL1H)
    out["btc_1h_file"] = {"path": "data/klines_1h/BTCUSDT.parquet", "sha256": got, "bytes": KL1H.stat().st_size,
                          "provenance_sha256": rec["sha256"], "provenance_bytes": rec["bytes"],
                          "matches_provenance": got == rec["sha256"],
                          "use": "L8 label only; rows t < 1790812800000; node closes cross-checked on klines_1m"}
    out["btc_1m_file"] = {"path": "data/klines_1m/BTCUSDT.parquet", "sha256": sha_file(KL1M)}
    return out


# ----------------------------------------------------------------------------------------------- formation (frozen build)
def formation(win):
    """Exactly scripts/x_revhl_power.py's build: universe, ranking, pool and controls from formation nodes only."""
    f_nodes = win["formation"]["nodes"]
    pre_start = win["pre"]["start"]
    boundary = win["formation"]["end"]
    assert boundary == f_nodes[-1] == win["evaluation"]["nodes"][0]
    long = pd.read_parquet(DATA / "panel" / "formation_long.parquet", columns=F_COLS,
                           filters=[("ts", "in", sorted(set(f_nodes) | {pre_start}))])
    assert long.ts.max() <= boundary
    days = rt.node_days(f_nodes)
    P = rt.node_matrix(long, f_nodes, "pnl_cum")
    full = P.dropna().index
    V = rt.node_matrix(long, f_nodes, "vlm_cum").loc[full]
    A = rt.node_matrix(long, f_nodes, "account_value").loc[full]
    P = P.loc[full]
    feat = rt.formation_features(P.values, V.values, A.values, days, full)
    el = rt.eligible(feat)
    order = rt.ranked(el)
    top = order[:rt.TOP_N]
    pool = sorted(set(el.index) - set(order[:rt.CONTROL_EXCLUDE]))
    ctrl = rt.match_controls(feat, top, pool)
    bnd = long[long.ts == boundary].set_index("address")
    pre = long[long.ts == pre_start].reset_index(drop=True)
    names = list(el.index)
    return {"f_nodes": f_nodes, "days": days, "feat": feat, "el": el, "order": order, "top": top, "pool": pool,
            "ctrl": ctrl, "bnd": bnd, "pre": pre, "names": names,
            "P_bnd": P.loc[names].values[:, -1], "V_bnd": V.loc[names].values[:, -1],
            "A_bnd": A.loc[names].values[:, -1], "n_full": int(len(full))}


def views(F):
    el_b = F["el"].join(F["bnd"][["allTime_pnl", "month_pnl"]])
    return {name: rt.ranked(el_b, col) for name, col in VIEWS}


def retail(F):
    el4 = F["el"][F["el"].cap_scale <= RETAIL_CAP]
    o4 = rt.ranked(el4)
    t4 = o4[:rt.TOP_N]
    p4 = sorted(set(el4.index) - set(o4[:rt.CONTROL_EXCLUDE]))
    return el4, t4, p4, rt.match_controls(F["feat"], t4, p4)


def check_formation(F):
    """Refuse unless the build reproduces power.json (the frozen power script's universe and design checks)."""
    pw = json.loads(POWER.read_text())
    u = pw["universe"]
    got = {"present_all_formation_nodes": F["n_full"], "eligible": len(F["el"]), "control_pool": len(F["pool"])}
    for k, v in got.items():
        if u[k] != v:
            raise SystemExit(f"REFUSE: formation build {k} = {v} != power.json {u[k]}")
    smd = rt.smd(F["feat"], F["top"], F["ctrl"])
    if any(abs(float(smd[k]) - float(pw["matching_balance_smd_top100"][k])) > 1e-9 for k in smd):
        raise SystemExit(f"REFUSE: matching balance {smd} != power.json {pw['matching_balance_smd_top100']}")
    vw = views(F)
    top = set(F["top"])
    for name, key in zip(vw, ("l9_overlap_with_top100", "l9b_overlap_with_top100", "l9c_overlap_with_top100")):
        if len(set(vw[name][:rt.TOP_N]) & top) != pw["labels"][key]:
            raise SystemExit(f"REFUSE: {name} overlap differs from power.json")
    el4, t4, _, _ = retail(F)
    if (len(el4), len(set(t4) & top)) != (2760, 27):
        raise SystemExit(f"REFUSE: L4 retail subset {len(el4)} / overlap {len(set(t4) & top)} != PREREG 2,760 / 27")
    pre = F["pre"]
    t4c = {"pre_rows": len(pre), "small_start_le_1000usd": int((pre.account_value <= rt.SMALL_AV).sum()),
           "replication_small_le_1000usd": int((F["bnd"].account_value <= rt.SMALL_AV).sum())}
    for k, v in t4c.items():
        if pw["t4"][k] != v:
            raise SystemExit(f"REFUSE: T4 {k} = {v} != power.json {pw['t4'][k]}")
    return {"matches_power_json": True, **got, "smd": smd, "retail_subset": len(el4),
            "retail_top_overlap_with_top100": len(set(t4) & top), **t4c}


# ----------------------------------------------------------------------------------------------- evaluation panel
def read_evaluation(win):
    e_nodes = win["evaluation"]["nodes"]
    ev = pd.read_parquet(DATA / "evaluation" / "evaluation_long.parquet", columns=E_COLS,
                         filters=[("ts", "in", e_nodes)])
    assert ev.ts.max() == END_TS and ev.ts.max() < CUT_TS, ev.ts.max()
    assert set(ev.ts.unique()) == set(e_nodes)
    return ev


def eval_panel(F, win, ev):
    """Node matrices of the eligible addresses, filled by the frozen rule, and the worst-case variant."""
    e_nodes = win["evaluation"]["nodes"]
    names = F["names"]
    M = {c: rt.node_matrix(ev, e_nodes, c, addresses=names).values for c in ("pnl_cum", "vlm_cum", "account_value")}
    miss = np.isnan(M["pnl_cum"])
    assert (np.isnan(M["vlm_cum"]) == miss).all() and (np.isnan(M["account_value"]) == miss).all()
    if miss[:, 0].any():
        raise SystemExit("REFUSE: an eligible address is absent from the boundary capture")
    for c, ref in (("pnl_cum", F["P_bnd"]), ("vlm_cum", F["V_bnd"]), ("account_value", F["A_bnd"])):
        if not np.array_equal(M[c][:, 0], ref, equal_nan=True):
            raise SystemExit(f"REFUSE: evaluation boundary {c} differs from the formation boundary")
    Pf, n_int, absent_end = rt.fill_nodes(M["pnl_cum"], e_nodes)
    Vf, _, _ = rt.fill_nodes(M["vlm_cum"], e_nodes)
    Af, _, _ = rt.fill_nodes(M["account_value"], e_nodes)
    last = np.array([int(np.nonzero(~row)[0].max()) for row in miss])
    worst_loss = M["account_value"][np.arange(len(names)), last]
    Pw, _, _ = rt.fill_nodes(M["pnl_cum"], e_nodes, worst_loss=worst_loss)
    return {"e_nodes": e_nodes, "e_days": rt.node_days(e_nodes), "names": names,
            "X": rt.subperiod_pnl(Pf), "Xw": rt.subperiod_pnl(Pw), "VOL": rt.subperiod_pnl(Vf), "A_start": Af[:, :-1],
            "n_int": n_int, "absent_end": absent_end, "worst_loss": worst_loss,
            "present_by_node": (~miss).sum(axis=0).tolist()}


def btc_returns(e_nodes):
    """BTC sub-period returns from the close of the last 1h bar closed at or before each node (t < cut), with the
    same closes read from 1m bars as a second source."""
    node_ms = [rh.ts_epoch(t) * 1000 for t in e_nodes]
    k = pd.read_parquet(KL1H, columns=["t", "close"],
                        filters=[("t", ">=", min(node_ms) - 6 * HOUR_MS),
                                 ("t", "<", min(CUT_MS, max(node_ms) + 1))])
    k = k.sort_values("t").drop_duplicates("t")
    closes, bar_t = close_at_nodes(k.t.values, k.close.values, node_ms)
    lag = np.asarray(node_ms) - (bar_t + HOUR_MS)
    assert ((lag >= 0) & (lag < HOUR_MS)).all(), lag
    last_min = [int(x + HOUR_MS - 60_000) for x in bar_t]
    m = pd.read_parquet(KL1M, columns=["t", "close"], filters=[("t", "in", last_min), ("t", "<", CUT_MS)])
    m = m.drop_duplicates("t").set_index("t").close.reindex(last_min).values
    rel = np.abs(m / closes - 1.0)
    return closes[1:] / closes[:-1] - 1.0, {
        "closes": closes.tolist(), "bar_open_ms": bar_t.tolist(), "node_minus_bar_close_s": (lag / 1000).tolist(),
        "close_1m_second_source": m.tolist(), "max_rel_diff_1m": float(np.nanmax(rel)) if np.isfinite(rel).any()
        else float("nan"), "missing_1m": int(np.isnan(m).sum())}


# ----------------------------------------------------------------------------------------------- analysis
def analysis(F, E, btc_ret, end_rows, out_dir, extra=None):
    feat, el, order, top, pool, ctrl = (F[k] for k in ("feat", "el", "order", "top", "pool", "ctrl"))
    names, X, Xw, VOL, A_start, d = (E[k] for k in ("names", "X", "Xw", "VOL", "A_start", "e_days"))
    pos = {a: i for i, a in enumerate(names)}
    K = X.shape[1]

    def boot(Xm, tg, cg):
        need = rt.needed(tg, cg)
        return rt.boot_t1(Xm[[pos[a] for a in need]], d, need, tg, cg)

    # ---- T1 primary, worst case, decision
    res = boot(X, top, ctrl)
    worst = boot(Xw, top, ctrl)
    ctrl_distinct = sorted({c for a in top for c in ctrl[a]})
    absent = E["absent_end"]
    absent_top = int(sum(absent[pos[a]] for a in top))
    absent_ctrl_share = float(np.mean([absent[pos[c]] for c in ctrl_distinct]))
    verdict, gap = rt.t1_decide(res, worst, absent_top, absent_ctrl_share)
    lab = {}
    # ---- L1 sizes
    for n in (50, 250):
        tn = order[:n]
        lab[f"L1_top{n}"] = boot(X, tn, rt.match_controls(feat, tn, pool))
    # ---- L2 money view
    R = rt.returns_on_value(X, A_start)

    def money(Rm):
        out = {}
        for k, s in zip(("top", "ctrl", "diff"), rt.group_series(Rm, names, top, ctrl)):
            ann, t = rt.series_t(s, d)
            out[k] = {"annual_simple": ann, "drift_t": t, "p_one_sided_t10": float(stats.t.sf(abs(t), K - 1)),
                      "series": s.tolist()}
        return out
    lab["L2"] = money(R)
    # ---- L3 costs
    for mult in (2, 3):
        Xc = rt.with_costs(X, VOL, mult)
        m = money(rt.returns_on_value(Xc, A_start))
        lab[f"L3_cost{mult}x"] = boot(Xc, top, ctrl) | {"L2_top_annual": m["top"]["annual_simple"],
                                                       "L2_top_t": m["top"]["drift_t"],
                                                       "L2_diff_annual": m["diff"]["annual_simple"],
                                                       "L2_diff_t": m["diff"]["drift_t"]}
    # ---- L4 retail size
    el4, t4, p4, c4 = retail(F)
    lab["L4_retail"] = boot(X, t4, c4) | {"subset": len(el4), "pool": len(p4),
                                          "overlap_with_top100": len(set(t4) & set(top))}
    # ---- L5 USD totals (1x, 2x, 3x)
    lab["L5_usd"] = {}
    for mult in (1, 2, 3):
        tot = (X if mult == 1 else rt.with_costs(X, VOL, mult)).sum(axis=1)
        tt = np.array([tot[pos[a]] for a in top])
        lab["L5_usd"][f"{mult}x"] = {"top_total": float(tt.sum()),
                                     "ctrl_total_mean5": float(sum(np.mean([tot[pos[c]] for c in ctrl[a]])
                                                                   for a in top)),
                                     "top_median_address": float(np.median(tt)), "top_positive": int((tt > 0).sum())}
    # ---- L6 individual skill
    tdr = rt.drift_t(X, d)
    p1 = np.array([stats.t.sf(tdr[pos[a]], K - 1) for a in top])
    p2 = 2.0 * stats.t.sf(np.abs(tdr), K - 1)
    lab["L6"] = {"bh_q010_top100": revtop.bh_count(p1, 0.10), "min_p_top100": float(p1.min()),
                 "top_t_positive": int(sum(tdr[pos[a]] > 0 for a in top)),
                 "bsw_eligible": revtop.bsw_shares(tdr, p2), "n_eligible": len(names), "df": K - 1}
    # ---- L7 attrition and gaps
    novol = np.clip(VOL, 0.0, None).sum(axis=1) <= 0

    def share(accs, flag):
        return float(np.mean([bool(flag[pos[a]]) for a in accs]))
    lab["L7"] = {"top_no_eval_volume": share(top, novol), "ctrl_no_eval_volume": share(ctrl_distinct, novol),
                 "top_absent_end": share(top, absent), "ctrl_absent_end": share(ctrl_distinct, absent),
                 "top_interpolated": share(top, E["n_int"] > 0), "ctrl_interpolated": share(ctrl_distinct,
                                                                                            E["n_int"] > 0),
                 "absent_top": absent_top, "absent_ctrl_share": absent_ctrl_share,
                 "n_ctrl_distinct": len(ctrl_distinct), "data_gap": bool(gap),
                 "eligible_absent_end": int(absent.sum()), "eligible_interpolated": int((E["n_int"] > 0).sum()),
                 "eligible_present_by_node": E["present_by_node"],
                 "worst_case": worst, "worst_case_verdict": rt.t1_verdict(worst["top"], worst["z_top"],
                                                                         worst["diff"], worst["z_diff"]),
                 "worst_loss_negative_value": int(sum(absent[i] and E["worst_loss"][i] < 0
                                                      for i in range(len(names))))}
    # ---- L8 BTC beta of L2's difference
    b = rt.beta_uneven(np.asarray(lab["L2"]["diff"]["series"]), btc_ret, d)
    lab["L8"] = b | {"p_one_sided_alpha_t9": float(stats.t.sf(abs(b["t_alpha"]), K - 2)),
                     "p_one_sided_beta_t9": float(stats.t.sf(abs(b["t_beta"]), K - 2)),
                     "btc_subperiod_returns": list(map(float, btc_ret))}
    # ---- L9 leaderboard views
    for name, vo in views(F).items():
        tv = vo[:rt.TOP_N]
        pv = sorted(set(el.index) - set(vo[:rt.CONTROL_EXCLUDE]))
        r = boot(X, tv, rt.match_controls(feat, tv, pv))
        lab[name] = r | {"overlap_with_top100": len(set(tv) & set(top)),
                         "rule_as_t1": rt.t1_verdict(r["top"], r["z_top"], r["diff"], r["z_diff"])}
    # ---- L10 fragility
    sr_e = rt.sharpe(X, d)
    best5 = sorted(top, key=lambda a: (-sr_e[pos[a]], a))[:5]
    t10 = [a for a in top if a not in set(best5)]
    lab["L10_drop5"] = boot(X, t10, {a: ctrl[a] for a in t10}) | {"dropped": best5}
    # ---- L11 rank persistence
    lab["L11"] = rt.boot_rank_corr(X, d, el.sr.loc[names].values)
    # ---- Holm over the label family
    fam = []
    for k in ("L1_top50", "L1_top250", "L4_retail", "L9_formation_usd_pnl", "L9b_boundary_alltime_pnl",
              "L9c_boundary_month_pnl", "L10_drop5"):
        fam += [(f"{k}.z_top", lab[k]["z_top"], None), (f"{k}.z_diff", lab[k]["z_diff"], None)]
    fam += [("L2.top_t", lab["L2"]["top"]["drift_t"], K - 1), ("L2.diff_t", lab["L2"]["diff"]["drift_t"], K - 1)]
    for mult in (2, 3):
        k = f"L3_cost{mult}x"
        fam += [(f"{k}.z_top", lab[k]["z_top"], None), (f"{k}.z_diff", lab[k]["z_diff"], None),
                (f"{k}.L2_top_t", lab[k]["L2_top_t"], K - 1), (f"{k}.L2_diff_t", lab[k]["L2_diff_t"], K - 1)]
    fam += [("L7.worst.z_top", worst["z_top"], None), ("L7.worst.z_diff", worst["z_diff"], None),
            ("L8.t_alpha", lab["L8"]["t_alpha"], K - 2), ("L8.t_beta", lab["L8"]["t_beta"], K - 2),
            ("L11.z", lab["L11"]["z"], None)]
    p_one = np.array([p_one_sided(z, df) for _, z, df in fam])
    ok = np.isfinite(p_one)
    adj1 = np.full(len(fam), np.nan)
    adj2 = np.full(len(fam), np.nan)
    adj1[ok] = holm(p_one[ok])
    adj2[ok] = holm(np.minimum(1.0, 2.0 * p_one[ok]))
    lab["holm"] = {"family_size": int(ok.sum()), "bar_one_sided": P_BAR,
                   "tests": [{"test": n, "stat": float(z), "df": df, "sign": "+" if z > 0 else "-",
                              "p_one_sided": float(p), "holm_one_sided": float(a1), "holm_two_sided": float(a2),
                              "significant": bool(a1 <= P_BAR)}
                             for (n, z, df), p, a1, a2 in zip(fam, p_one, adj1, adj2)]}
    t1 = {"primary": res, "verdict": verdict, "data_gap": bool(gap), "absent_top": absent_top,
          "absent_ctrl_share": absent_ctrl_share, "n_top": len(top), "n_eligible": len(names), "n_pool": len(pool),
          "subperiods": K, "subperiod_days": [round(float(x), 4) for x in d], "labels": lab}
    # ---- per-address table of the top 100
    rows = []
    for rank, a in enumerate(top, start=1):
        i = pos[a]
        rows.append({"rank": rank, "address": a, "formation_sr": float(feat.loc[a, "sr"]),
                     "formation_pnl": float(feat.loc[a, "pnl"]), "formation_volume": float(feat.loc[a, "volume"]),
                     "cap_scale": float(feat.loc[a, "cap_scale"]), "active_sub": int(feat.loc[a, "active_sub"]),
                     "eval_sharpe": float(sr_e[i]), "eval_drift_t": float(tdr[i]), "eval_pnl": float(X[i].sum()),
                     "eval_volume": float(np.clip(VOL[i], 0.0, None).sum()), "absent_end": bool(absent[i]),
                     "interpolated_nodes": int(E["n_int"][i]), "eval_return_on_value_annual":
                     float(R[i].sum() / d.sum() * rt.YEAR_DAYS), "controls": ";".join(ctrl[a])})
    tab = pd.DataFrame(rows)
    t4 = run_t4(F, end_rows)
    summary = {"lane": "x_revhl_v1", "round": "R931", "t1_verdict": verdict, "t1": {k: res[k] for k in res},
               "data_gap": bool(gap), "L9": {k: {kk: lab[k][kk] for kk in ("top", "ctrl", "diff", "z_top", "z_diff")}
                                            for k, _ in VIEWS},
               "t4_primary": {k: t4["primary"]["summary"][k] for k in ("n_small", "n_small_present_end", "top",
                                                                       "p_top", "large", "p_large")},
               "t4_replication": {k: t4["replication"]["summary"][k] for k in ("n_small", "n_small_present_end",
                                                                               "top", "p_top", "large", "p_large")},
               "trials_ran": TRIALS, "trials_ran_total": sum(TRIALS.values()), "t2_t3": "not run"}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        save(out_dir, "t1.json", t1)
        save(out_dir, "t4.json", t4)
        save(out_dir, "summary.json", summary | (extra or {}))
        tab.to_csv(out_dir / "t1_top100.csv", index=False)
    return t1, t4, summary


def run_t4(F, end_rows):
    end = end_rows[["address", "account_value", "pnl_cum"]]
    out = {}
    for name, start, mcol in (("primary", F["pre"], "perpMonth_vlm"),
                              ("replication", F["bnd"].reset_index(), "month_vlm")):
        st = start[["address", "account_value", "pnl_cum", "vlm_cum", mcol]].set_index("address")
        o, n_top = rt.t4_outcomes(st.reset_index()[["address", "account_value", "pnl_cum"]], end)
        small = (o.av_start <= rt.SMALL_AV).values
        s = rt.t4_summary(o, small)
        bands = rt.start_band(o.av_start.values)
        by_band = {str(b): {"n": int((bands == b).sum()),
                            "top": rate(int(o.top[bands == b].sum()), int((bands == b).sum())),
                            "large": rate(int(o.large[bands == b].sum()), int((bands == b).sum())),
                            "present_end": int(o.present_end[bands == b].sum())} for b in range(5)}
        os_ = o[small]
        strata, med = rt.activity_strata(st.loc[os_.index, mcol].values)
        by_stratum = {str(k): {"n": int((strata == k).sum()),
                               "top": rate(int(os_.top.values[strata == k].sum()), int((strata == k).sum())),
                               "large": rate(int(os_.large.values[strata == k].sum()), int((strata == k).sum())),
                               "present_end": int(os_.present_end.values[strata == k].sum())} for k in (0, 1, 2)}
        cols = {"account_value": "start_value", "vlm_cum": "cum_volume", mcol: "month_volume", "pnl_cum": "cum_pnl"}
        win_ix = os_.index[os_.top.values]
        med_top = {v: (float(st.loc[win_ix, c].median()) if len(win_ix) else None) for c, v in cols.items()}
        med_all = {v: float(st.loc[os_.index, c].median()) for c, v in cols.items()}
        lw = os_.index[os_.large.values]
        med_large = {v: (float(st.loc[lw, c].median()) if len(lw) else None) for c, v in cols.items()}
        out[name] = {"start_capture": F["f_nodes"][-1] if name == "replication" else "20250126034319",
                     "end_capture": END_TS, "start_addresses": int(len(o)),
                     "start_present_end": int(o.present_end.sum()), "top_slots": int(n_top),
                     "summary": s, "by_start_band": by_band, "by_activity_stratum": by_stratum,
                     "activity_median_positive": med, "activity_column": mcol,
                     "median_small_top": med_top, "median_small_large": med_large, "median_small_all": med_all,
                     "small_gain_quantiles": {str(q): float(os_.gain.quantile(q)) for q in (0.5, 0.9, 0.99)}
                     if os_.gain.notna().any() else {}}
    return out


def save(out_dir, name, obj):
    (out_dir / name).write_text(json.dumps(obj, indent=1, default=_js) + "\n")


def _js(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


# ----------------------------------------------------------------------------------------------- dry run (synthetic)
def synthetic(F, win, plant, seed=7):
    """A synthetic evaluation long table for the eligible addresses (zero drift, top 100 planted at annualized Sharpe
    `plant`; 3% of rows absent at one interior node, 2% absent from a random node to the end), synthetic BTC returns
    and a synthetic end capture for T4. No evaluation-window row is read."""
    rng = np.random.default_rng(seed)
    e_nodes = win["evaluation"]["nodes"]
    d = rt.node_days(e_nodes)
    names = F["names"]
    n, k = len(names), len(d)
    scale = np.maximum(np.abs(F["feat"].loc[names].cap_scale.values), 1e3) * 0.02
    mu = np.zeros(n)
    top_ix = [names.index(a) for a in F["top"]]
    mu[top_ix] = plant * scale[top_ix] * math.sqrt(2.0) / math.sqrt(rt.YEAR_DAYS)   # t(4) noise has variance 2
    steps = rng.standard_t(4, (n, k)) * np.sqrt(d)[None, :] * scale[:, None] + mu[:, None] * d[None, :]
    P = np.column_stack([F["P_bnd"], F["P_bnd"][:, None] + np.cumsum(steps, axis=1)])
    V = np.column_stack([F["V_bnd"], F["V_bnd"][:, None] + np.cumsum(rng.uniform(0, 1e6, (n, k)), axis=1)])
    A = np.column_stack([F["A_bnd"], np.abs(F["A_bnd"][:, None] + np.cumsum(steps, axis=1))])
    present = np.ones((n, k + 1), dtype=bool)
    gap = rng.random(n) < 0.03
    present[gap, rng.integers(1, k, gap.sum())] = False
    leave = rng.random(n) < 0.02
    for i in np.nonzero(leave)[0]:
        present[i, rng.integers(2, k + 1):] = False
    ii, jj = np.nonzero(present)
    ev = pd.DataFrame({"address": np.array(names, dtype=object)[ii], "ts": np.array(e_nodes)[jj],
                       "account_value": A[ii, jj], "pnl_cum": P[ii, jj], "vlm_cum": V[ii, jj]})
    starts = pd.concat([F["pre"][["address"]], F["bnd"].reset_index()[["address"]]]).drop_duplicates()
    keep = starts[rng.random(len(starts)) < 0.6].address.values
    end = pd.DataFrame({"address": keep, "account_value": rng.lognormal(8, 3, len(keep)),
                        "pnl_cum": rng.normal(0, 1e5, len(keep))})
    end = end[~end.address.isin(set(ev[ev.ts == END_TS].address))]
    end = pd.concat([end, ev[ev.ts == END_TS][["address", "account_value", "pnl_cum"]]], ignore_index=True)
    return ev, rng.normal(0.0, 0.05, k), end


def cmd_dryrun(a):
    verify_inputs()
    win = json.loads((DATA / "windows.json").read_text())
    F = formation(win)
    chk = check_formation(F)
    print("formation build matches power.json:", json.dumps(chk, default=_js))
    _, binfo = btc_returns(win["formation"]["nodes"])
    print("BTC node closes on formation nodes (code path check): 1m second source max rel diff",
          binfo["max_rel_diff_1m"], "missing", binfo["missing_1m"], "node - bar close (s)",
          binfo["node_minus_bar_close_s"])
    ev, btc, end = synthetic(F, win, a.plant)
    E = eval_panel(F, win, ev)
    out = Path(f"/tmp/rev2read_dry_{a.plant:g}")
    t1, t4, s = analysis(F, E, btc, end, out)
    print(f"SYNTHETIC plant={a.plant}: T1 {t1['verdict']} TOP {t1['primary']['top']:.3f} (z {t1['primary']['z_top']:.2f})"
          f" DIFF {t1['primary']['diff']:.3f} (z {t1['primary']['z_diff']:.2f}); absent_top {t1['absent_top']}, "
          f"ctrl share {t1['absent_ctrl_share']:.3f}, data_gap {t1['data_gap']}; holm family "
          f"{t1['labels']['holm']['family_size']}; T4 primary small {t4['primary']['summary']['n_small']}, "
          f"replication small {t4['replication']['summary']['n_small']}; files in {out}")


def cmd_read(_a):
    inputs = verify_inputs()
    if MARK.exists():
        raise SystemExit(f"REFUSE: {MARK} exists; the read runs once")
    RES.mkdir(parents=True, exist_ok=True)
    MARK.write_text(json.dumps({"started_utc": utc_now(), "prereg_sha256": inputs["prereg_sha256"],
                                "command": "scripts/run_x_revhl.py read"}) + "\n")
    t0 = time.time()
    win = json.loads((DATA / "windows.json").read_text())
    F = formation(win)
    inputs["formation_check"] = check_formation(F)
    ev = read_evaluation(win)
    caps = pd.read_csv(DATA / "captures.csv", dtype={"ts": str}).set_index("ts")
    counts = ev.groupby("ts").size()
    inputs["evaluation_rows_by_node"] = {t: int(counts[t]) for t in win["evaluation"]["nodes"]}
    inputs["evaluation_rows_match_captures_csv"] = bool(all(int(caps.loc[t, "rows"]) == int(counts[t])
                                                            for t in win["evaluation"]["nodes"]))
    inputs["evaluation_max_ts"] = str(ev.ts.max())
    E = eval_panel(F, win, ev)
    btc, btc_info = btc_returns(win["evaluation"]["nodes"])
    inputs["btc"] = btc_info
    end = ev[ev.ts == END_TS][["address", "account_value", "pnl_cum"]]
    save(RES, "inputs.json", inputs)
    t1, t4, s = analysis(F, E, btc, end, RES, extra={"read_seconds": round(time.time() - t0, 1)})
    p = t1["primary"]
    print(f"R931 T1 {t1['verdict']}: TOP {p['top']:.3f} (z {p['z_top']:.2f}), CTRL {p['ctrl']:.3f}, "
          f"DIFF {p['diff']:.3f} (z {p['z_diff']:.2f}); data_gap {t1['data_gap']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dryrun", "read"])
    ap.add_argument("--plant", type=float, default=0.0)
    a = ap.parse_args()
    {"dryrun": cmd_dryrun, "read": cmd_read}[a.cmd](a)


if __name__ == "__main__":
    main()
