"""R561 okx_leads_v1: does an OKX copy-trading lead's style before 2026-10-26 predict what it earns after? See
PREREG.md. Verifies the frozen PREREG and every pinned input, then writes results/leads.csv, tests.txt and run.log.

usage: python experiments/okx_leads_v1/run.py
"""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from lab.prereg import sha256_file, verify  # noqa: E402

PULL = ROOT / "experiments" / "copylead_data" / "okx_leads" / "2026-12-16"
SNAP = ROOT / "experiments" / "copylead_data" / "snapshots" / "okx" / "2026-10-26.csv.gz"
OUT = HERE / "results"
C = 1792972800000                                                     # 2026-10-26 00:00Z
C_ROW = C - 8 * 3600000                                               # OKX day row 10-25 16:00Z, value to 10-26 16:00Z
PULL_DAY = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
assert datetime.fromtimestamp(C / 1000, timezone.utc) == datetime(2026, 10, 26, tzinfo=timezone.utc)
MIN_PRE, MIN_SIDE, BAND = 20, 10, 0.15
FEATURES = ["mscore", "win_rate", "payoff", "avg_down", "tp_index", "hold_med", "lever_med"]
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


def check_inputs():
    prereg = HERE / "PREREG.md"
    say("PREREG sha256", verify(prereg))
    pins = re.findall(r"^\| (experiments/\S+) \| ([0-9a-f]{64}) \|$", prereg.read_text(), flags=re.M)
    assert len(pins) == 7, f"expected 7 pinned files, got {len(pins)}"
    for path, sha in pins:
        got = sha256_file(ROOT / path)
        if got != sha:
            raise SystemExit(f"input changed: {path} {got} != {sha}")
    say("inputs verified:", len(pins))


def num(df, cols):
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


# ------------------------------------------------------------------ per-lead measures

def curve(p):
    """Outcome and pre measures from one lead's accumulated daily pnl rows."""
    p = p.sort_values("beginTs")
    full = p[p.beginTs < PULL_DAY]
    at_c = p[p.beginTs == C_ROW]
    exact = len(at_c) == 1
    before = p[p.beginTs <= C_ROW]
    if not len(before) or not len(full):
        return {"exact_c": exact}
    c, last, first = (at_c.iloc[0] if exact else before.iloc[-1]), full.iloc[-1], p.iloc[0]
    inc = before.pnl.diff().dropna()
    post = full[full.beginTs >= c.beginTs].pnlRatio
    post_mdd = float((post.cummax() - post).max()) if len(post) else np.nan
    return {"exact_c": exact, "dR": last.pnlRatio - c.pnlRatio, "dpnl": last.pnl - c.pnl, "post_mdd": post_mdd,
            "dR_pre": c.pnlRatio - first.pnlRatio, "up_day_share": (inc > 0).mean() if len(inc) else np.nan,
            "first_day": int(first.beginTs), "last_day": int(last.beginTs), "n_days_post": int((full.beginTs > c.beginTs).sum())}


def band_share(x):
    """Share of x within BAND (relative) of its median; NaN under MIN_SIDE values or a zero median."""
    x = x.dropna()
    if len(x) < MIN_SIDE:
        return np.nan
    med = x.median()
    if med == 0:
        return np.nan
    return float((np.abs(x / med - 1) <= BAND).mean())


def averaging_down(o):
    """Share of opens made while an earlier same-instrument same-side sub-position was open, at a worse price.
    Uses only what an observer saw at C: close times are capped at C (a position still open at C, closed later or
    still open on the pull day, counts as open), so no information after the cut enters (critic R561 item 1)."""
    hits, total = 0, 0
    for _, g in o.groupby(["instId", "side"]):
        ot, px = g.openTime.to_numpy(), g.openAvgPx.to_numpy()
        ct = np.minimum(g.closeTime.fillna(np.inf).to_numpy(), C + 1)
        s = g.s.iloc[0]
        earlier_open = (ot[None, :] < ot[:, None]) & (ct[None, :] > ot[:, None])     # [x, y]: y open at x's open
        worse = (px[:, None] < px[None, :]) if s > 0 else (px[:, None] > px[None, :])
        hits += int((earlier_open & worse).any(axis=1).sum())
        total += len(g)
    return hits / total if total else np.nan


def style(sp, cur):
    sp = sp.copy()
    cur = cur.assign(closeTime=np.inf, closeAvgPx=np.nan, pnl=np.nan, pnlRatio=np.nan)
    sp["s"] = np.where(sp.posSide == "long", 1.0, np.where(sp.posSide == "short", -1.0, np.sign(sp.subPos)))
    sp["side"] = sp.s
    sp["m"] = (sp.closeAvgPx / sp.openAvgPx - 1) * sp.s
    pre = sp[sp.closeTime < C]
    out = {"n_pre": len(pre), "realized_post": sp[sp.closeTime > C].pnl.sum(), "n_post": int((sp.closeTime > C).sum())}
    if len(pre) < MIN_PRE:
        return out
    w, l_ = pre[pre.pnl > 0], pre[pre.pnl < 0]
    out["win_rate"] = (pre.pnl > 0).mean()
    out["payoff"] = w.pnl.mean() / abs(l_.pnl.mean()) if len(w) and len(l_) else np.nan
    out["hold_med"] = ((pre.closeTime - pre.openTime) / 3.6e6).median()
    out["lever_med"] = pre.lever.median()
    out["tp_index"] = np.nanmax([band_share(w.m), band_share(w.pnlRatio)]) if len(w) >= MIN_SIDE else np.nan
    out["sl_index"] = np.nanmax([band_share(l_.m), band_share(l_.pnlRatio)]) if len(l_) >= MIN_SIDE else np.nan
    cur = cur.assign(s=np.where(cur.posSide == "long", 1.0, np.where(cur.posSide == "short", -1.0, np.sign(cur.subPos))))
    cur["side"] = cur.s
    opened = pd.concat([sp[sp.openTime < C], cur[cur.openTime < C]], ignore_index=True)
    out["avg_down"] = averaging_down(opened)
    return out


# ------------------------------------------------------------------ tests

def spear(x, y):
    ok = x.notna() & y.notna()
    n = int(ok.sum())
    if n < 4:
        return np.nan, n, np.nan
    r = stats.spearmanr(x[ok], y[ok]).statistic
    t = r * np.sqrt((n - 2) / max(1 - r * r, 1e-12))
    return r, n, 2 * stats.t.sf(abs(t), n - 2)


def holm(p):
    """Holm-adjusted p over the non-NaN entries; NaN stays NaN."""
    p = np.asarray(p, dtype=float)
    adj = np.full_like(p, np.nan)
    idx = np.where(~np.isnan(p))[0]
    order = idx[np.argsort(p[idx])]
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(idx) - k) * p[i]))
        adj[i] = run
    return adj


def two_prop(a, b):
    n1, n2, x1, x2 = len(a), len(b), a.sum(), b.sum()
    if not n1 or not n2:
        return np.nan, np.nan, np.nan
    p1, p2, pp = x1 / n1, x2 / n2, (x1 + x2) / (n1 + n2)
    se = np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)) if 0 < pp < 1 else np.nan
    return p1, p2, (p1 - p2) / se if se else np.nan


def self_check(L, pnl, sub):
    """One alive lead with features, recomputed by plain loops."""
    code = L[L.win_rate.notna()].uniqueCode.iloc[0]
    rows = sorted((r.beginTs, r.pnlRatio) for r in pnl[pnl.uniqueCode == code].itertuples())
    at_c = [v for t, v in rows if t == C_ROW] or [v for t, v in rows if t <= C_ROW][-1:]
    last = [v for t, v in rows if t < PULL_DAY][-1]
    dR = last - at_c[0]
    pre = [r.pnl for r in sub[sub.uniqueCode == code].itertuples() if r.closeTime < C]
    wr = sum(1 for v in pre if v > 0) / len(pre)
    row = L.set_index("uniqueCode").loc[code]
    for name, x, y in (("dR", dR, row.dR), ("win_rate", wr, row.win_rate)):
        if not np.isclose(x, y, rtol=1e-9, atol=1e-12):
            raise SystemExit(f"self-check failed {code} {name}: {x} != {y}")
    say(f"self-check ok on {code[:6]}: dR {dR:.4f}, win_rate {wr:.4f}")


def main():
    OUT.mkdir(exist_ok=True)
    check_inputs()
    snap = pd.read_csv(SNAP, dtype={"uniqueCode": str})
    leads = pd.read_csv(PULL / "leads.csv.gz", dtype={"uniqueCode": str})
    pnl = num(pd.read_csv(PULL / "pnl.csv.gz", dtype={"uniqueCode": str}), ["beginTs", "pnl", "pnlRatio"])
    sub = num(pd.read_csv(PULL / "subpos.csv.gz", dtype={"uniqueCode": str}),
              ["openAvgPx", "closeAvgPx", "openTime", "closeTime", "subPos", "lever", "margin", "pnl", "pnlRatio"])
    cop = num(pd.read_csv(PULL / "copiers.csv.gz", dtype={"uniqueCode": str}), ["beginCopyTime", "pnl"])
    cur = num(pd.read_csv(PULL / "current.csv.gz", dtype={"uniqueCode": str}), ["openAvgPx", "openTime", "subPos", "lever"])
    snap = num(snap, ["pnl", "pnlRatio", "aum", "winRatio", "leadDays", "copyTraderNum"])
    leads["code"] = leads["code"].astype(str).str.replace(r"\.0$", "", regex=True)
    leads["status"] = np.select([leads.code == "0", leads.code.isin(["59269", "59243"])], ["alive", "gone"], "error")
    say(f"status codes: {leads.code.value_counts().to_dict()}")

    L = snap[["uniqueCode", "pnl", "pnlRatio", "aum", "winRatio", "leadDays", "copyTraderNum"]].rename(
        columns={"pnl": "pnl_1026", "pnlRatio": "R_pre", "winRatio": "winRatio_1026"})
    L["rank_1026"] = L.pnl_1026.rank(ascending=False, method="first")
    L = L.merge(leads[["uniqueCode", "status", "truncated", "pages"]], on="uniqueCode", how="left")
    assert L.status.notna().all(), "a 10-26 lead is missing from the pull"
    rows = []
    for code in L.uniqueCode:
        r = {"uniqueCode": code}
        if (L.loc[L.uniqueCode == code, "status"] == "alive").iloc[0]:
            r |= curve(pnl[pnl.uniqueCode == code]) | style(sub[sub.uniqueCode == code], cur[cur.uniqueCode == code])
        rows.append(r)
    L = L.merge(pd.DataFrame(rows), on="uniqueCode", how="left")
    ok = L.win_rate.notna() & L.payoff.notna() & L.avg_down.notna()
    L.loc[ok, "mscore"] = (L.loc[ok, "win_rate"].rank(pct=True) + (1 / L.loc[ok, "payoff"]).rank(pct=True)
                           + L.loc[ok, "avg_down"].rank(pct=True)) / 3
    L["win"] = L.dpnl > 0
    alive = L[L.status == "alive"]
    say(f"\nleads 247: alive {len(alive)}, gone {int((L.status == 'gone').sum())}, error (excluded) "
        f"{int((L.status == 'error').sum())}; alive with an outcome "
        f"{int(alive.dR.notna().sum())}; day C exact {int(alive.exact_c.fillna(False).astype(bool).sum())}; with style "
        f"features {int(alive.win_rate.notna().sum())}; with mscore {int(L.mscore.notna().sum())}; truncated "
        f"{int(L.truncated.fillna(False).astype(bool).sum())}")
    if alive.last_day.notna().any():
        say(f"post window days: median {alive.n_days_post.median():.0f}; last day "
            f"{datetime.fromtimestamp(alive.last_day.max() / 1000, timezone.utc):%Y-%m-%d}; first pre day (median) "
            f"{datetime.fromtimestamp(alive.first_day.median() / 1000, timezone.utc):%Y-%m-%d}")
    self_check(L, pnl, sub)
    T = []

    a = alive[alive.dR.notna()]
    r, n, p = spear(a.R_pre, a.dR)
    r2, n2, p2 = spear(a.dR_pre, a.dR)
    pw, pl = (a[a.R_pre > 0].win).mean(), (a[a.R_pre <= 0].win).mean()
    T.append(f"T1 persistence: Spearman(R_pre, dR) {r:.3f} (n {n}, p {p:.4f}); P(win|R_pre>0) {pw:.3f} "
             f"(n {int((a.R_pre > 0).sum())}), P(win|R_pre<=0) {pl:.3f} (n {int((a.R_pre <= 0).sum())}), gap {pw - pl:.3f}; "
             f"Spearman(dR_pre, dR) {r2:.3f} (n {n2}, p {p2:.4f}); dR vs dpnl sign agreement "
             f"{(np.sign(a.dR) == np.sign(a.dpnl)).mean():.3f}; realized_post sign agreement with dpnl "
             f"{(np.sign(a.realized_post) == np.sign(a.dpnl)).mean():.3f}")

    res = [spear(a[f], a.dR) for f in FEATURES]
    adj = holm([x[2] for x in res])
    T.append("T2 style -> dR (Spearman, n, p, Holm p): " + "; ".join(
        f"{f} {x[0]:.3f} ({x[1]}, {x[2]:.4f}, {h:.4f})" for f, x, h in zip(FEATURES, res, adj)))
    nt = a[~a.truncated.fillna(False).astype(bool)]
    r3, n3, p3 = spear(nt.R_pre, nt.dR)
    res_nt = [spear(nt[f], nt.dR) for f in FEATURES]
    adj_nt = holm([x[2] for x in res_nt])
    T.append(f"T1/T2 without the {int(a.truncated.fillna(False).astype(bool).sum())} truncated leads: Spearman(R_pre, dR) "
             f"{r3:.3f} (n {n3}, p {p3:.4f}); " + "; ".join(
                 f"{f} {x[0]:.3f} ({x[1]}, {x[2]:.4f}, {h:.4f})" for f, x, h in zip(FEATURES, res_nt, adj_nt)))
    T.append(f"post-window drawdown (max fall of the accumulated pnlRatio after the cut), alive with an outcome: median "
             f"{a.post_mdd.median():.4f}, 90th pct {a.post_mdd.quantile(0.9):.4f}; share with a drawdown > 0.5: "
             f"{(a.post_mdd > 0.5).mean():.3f}")

    LL = L[L.status != "error"]
    g = (LL.status == "gone")
    lines = []
    for name, sel in (("winRatio_1026 >= 0.8", LL.winRatio_1026 >= 0.8), ("R_pre > median", LL.R_pre > LL.R_pre.median()),
                      ("leadDays >= 90", LL.leadDays >= 90)):
        known = (LL.winRatio_1026 if name.startswith("win") else LL.R_pre if name.startswith("R_") else LL.leadDays).notna()
        sel, gg = sel[known], g[known]
        p1, p2, z = two_prop(gg[sel], gg[~sel])
        lines.append(f"{name}: P(gone) {p1:.3f} (n {int(sel.sum())}) vs {p2:.3f} (n {int((~sel).sum())}), "
                     f"diff {p1 - p2:.3f}, z {z:.2f}")
    T.append("T3 who is gone: " + "; ".join(lines))

    def set_line(name, s):
        al = s[(s.status == "alive") & s.dR.notna()]
        b0 = pd.concat([al.dR, pd.Series([0.0] * int((s.status == "gone").sum()))])
        b1 = pd.concat([al.dR, pd.Series([-1.0] * int((s.status == "gone").sum()))])
        return (f"{name}: n {len(s)}, gone {int((s.status == 'gone').sum())}, alive dR mean {al.dR.mean():.4f} median "
                f"{al.dR.median():.4f}; gone at 0: mean {b0.mean():.4f} median {b0.median():.4f}; gone at -1: mean "
                f"{b1.mean():.4f} median {b1.median():.4f}; alive dR mean without its largest |dR| lead "
                f"{al.dR.drop(al.dR.abs().idxmax()).mean() if len(al) > 1 else float('nan'):.4f}; share alive win {al.win.mean():.3f}; alive post drawdown median "
                f"{al.post_mdd.median():.4f}; excluded (no outcome or error) {len(s) - len(al) - int((s.status == 'gone').sum())}")
    top_pnl = L.nsmallest(20, "rank_1026")
    top_r = L.nlargest(20, "R_pre")
    T.append("T4 sets: " + " | ".join([set_line("set 1, all 247", L), set_line("set 2, top 20 by 10-26 pnl", top_pnl),
                                       set_line("set 3, top 20 by R_pre", top_r)]))
    cp = cop.dropna(subset=["beginCopyTime"])
    listed = cp.groupby("uniqueCode").size()
    new = cp[(cp.beginCopyTime >= C) & cp.uniqueCode.isin(L.uniqueCode)]
    complete = new.uniqueCode.map(listed) < 100
    T.append(f"T4 copiers who began at or after the cut: n {len(new)} from {new.uniqueCode.nunique()} leads; share pnl > 0 "
             f"{(new.pnl > 0).mean():.3f}; median pnl {new.pnl.median():.2f} USDT; sum {new.pnl.sum():.0f}; on leads listing "
             f"< 100 copiers (complete lists): n {int(complete.sum())}, share pnl > 0 {(new[complete].pnl > 0).mean():.3f}, "
             f"median {new[complete].pnl.median():.2f}")

    f = alive[alive.win_rate.notna() & alive.dR.notna()]
    top_ids = set(top_r.uniqueCode)
    groups = {"fixed take-profit (tp_index >= 0.5)": f.tp_index >= 0.5, "fixed stop (sl_index >= 0.5)": f.sl_index >= 0.5,
              "averages down (avg_down >= 0.2)": f.avg_down >= 0.2,
              "small wins, big losses (win >= 0.8, payoff < 0.5)": (f.win_rate >= 0.8) & (f.payoff < 0.5),
              "trend-like (win < 0.45, payoff >= 2)": (f.win_rate < 0.45) & (f.payoff >= 2),
              "scalper (hold_med < 1 h)": f.hold_med < 1}
    defined = {"fixed take-profit (tp_index >= 0.5)": f.tp_index.notna(), "fixed stop (sl_index >= 0.5)": f.sl_index.notna(),
               "averages down (avg_down >= 0.2)": f.avg_down.notna(),
               "small wins, big losses (win >= 0.8, payoff < 0.5)": f.payoff.notna(),
               "trend-like (win < 0.45, payoff >= 2)": f.payoff.notna(), "scalper (hold_med < 1 h)": f.hold_med.notna()}
    T.append(f"D methods, among {len(f)} alive leads with style features and an outcome "
             f"({int(f.uniqueCode.isin(top_ids).sum())} of them in the top 20 by R_pre); each share is over the leads "
             f"where the feature is defined: " + "; ".join(
                 f"{k}: share {sel[defined[k]].mean():.3f} (n {int(defined[k].sum())}), median dR {f[sel].dR.median():.4f} "
                 f"vs rest {f[~sel & defined[k]].dR.median():.4f}, median post drawdown {f[sel].post_mdd.median():.4f} vs "
                 f"{f[~sel & defined[k]].post_mdd.median():.4f}, in top 20 {int((sel & f.uniqueCode.isin(top_ids)).sum())}"
                 for k, sel in groups.items()))
    T.append("D medians (alive with features): " + ", ".join(
        f"{c} {f[c].median():.3g}" for c in ["win_rate", "payoff", "hold_med", "lever_med", "tp_index", "sl_index",
                                              "avg_down", "up_day_share"]))
    for t in T:
        say("\n" + t)
    L.to_csv(OUT / "leads.csv", index=False, lineterminator="\n")
    (OUT / "tests.txt").write_text("\n\n".join(T) + "\n")
    (OUT / "run.log").write_text("\n".join(LINES) + "\nEXIT 0\n")


if __name__ == "__main__":
    main()
