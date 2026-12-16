"""R561 post-hoc checks, written AFTER the run (not pre-registered): is T1's anti-persistence the market's direction?
Reads results/leads.csv, the pinned sub-positions, and OKX BTC-USDT-SWAP daily closes (inputs/okx_btc_1d.json,
GET /api/v5/market/history-candles bar=1Dutc, pulled 2026-12-16). Writes results/post_hoc.txt.

usage: python experiments/okx_leads_v1/post_hoc.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
PULL = HERE.parents[0] / "copylead_data" / "okx_leads" / "2026-12-16"
C = 1792972800000
OUT = []


def say(s):
    OUT.append(s)
    print(s)


def net_long(d):
    n = d.margin * d.lever
    return float((n * np.where(d.posSide == "long", 1, -1)).sum() / n.sum()) if n.sum() > 0 else np.nan


btc = {datetime.fromtimestamp(int(x[0]) / 1000, timezone.utc).strftime("%Y-%m-%d"): float(x[4])
       for x in json.loads((HERE / "inputs" / "okx_btc_1d.json").read_text())["data"]}
for a, b in (("2026-09-17", "2026-10-26"), ("2026-10-26", "2026-12-14"), ("2026-10-26", "2026-11-15")):
    say(f"BTC-USDT-SWAP close {a} {btc[a]:,.1f} -> {b} {btc[b]:,.1f}: {btc[b] / btc[a] - 1:+.1%}")

L = pd.read_csv(HERE / "results" / "leads.csv", dtype={"uniqueCode": str})
s = pd.read_csv(PULL / "subpos.csv.gz", dtype={"uniqueCode": str})
for c in ("openTime", "closeTime", "margin", "lever"):
    s[c] = pd.to_numeric(s[c], errors="coerce")
pre = s[s.openTime < C]
L["net_long_pre"] = L.uniqueCode.map({k: net_long(g) for k, g in pre.groupby("uniqueCode")})
a = L[(L.status == "alive") & L.dR.notna()]
ok = a.net_long_pre.notna()
say(f"alive with an outcome {len(a)}; with sub-positions opened before the cut {int(ok.sum())}; n_pre = 0: "
    f"{int((a.n_pre == 0).sum())}; n_pre < 20: {int((a.n_pre < 20).sum())}")
say(f"net long share before the cut (margin x lever, opened before C): median {a.net_long_pre.median():.3f}; "
    f"> 0 for {int((a.net_long_pre > 0).sum())} of {int(ok.sum())}")
r = stats.spearmanr(a[ok].net_long_pre, a[ok].dR)
say(f"Spearman(net_long_pre, dR) {r.statistic:.3f} (p {r.pvalue:.4f}); Spearman(R_pre, net_long_pre) "
    f"{stats.spearmanr(a[ok].R_pre, a[ok].net_long_pre).statistic:.3f}")
groups = (("long-biased (> 0.2)", a.net_long_pre > 0.2), ("mixed (|x| <= 0.2)", a.net_long_pre.abs() <= 0.2),
          ("short-biased (< -0.2)", a.net_long_pre < -0.2), ("no sub-position opened before the cut", a.net_long_pre.isna()))
for name, m in groups:
    g = a[m]
    r = stats.spearmanr(g.R_pre, g.dR)
    say(f"{name}: n {len(g)}; Spearman(R_pre, dR) {r.statistic:.3f} (p {r.pvalue:.4f}); share win {g.win.mean():.3f}; "
        f"median dR {g.dR.median():.3f}")
b = a[ok]
X = np.column_stack([np.ones(len(b)), b.R_pre.rank(), b.net_long_pre.rank()])
y = b.dR.rank().to_numpy()
coef = np.linalg.lstsq(X, y, rcond=None)[0]
res = y - X @ coef
se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * res.var(ddof=3))
say(f"rank regression dR ~ R_pre + net_long_pre (n {len(b)}): t {coef[1] / se[1]:.2f}, {coef[2] / se[2]:.2f}")
say(f"Spearman(R_pre, |dR|) {stats.spearmanr(a.R_pre, a.dR.abs()).statistic:.3f}; Spearman(R_pre, post_mdd) "
    f"{stats.spearmanr(a.R_pre, a.post_mdd, nan_policy='omit').statistic:.3f}")
q = a.assign(q=pd.qcut(a.R_pre, 5, labels=False)).groupby("q").agg(
    n=("dR", "size"), R_pre=("R_pre", "median"), dR=("dR", "median"), win=("win", "mean"), post_mdd=("post_mdd", "median"))
say("R_pre quintiles (medians; win is the share with dpnl > 0):\n" + q.round(3).to_string())
top = a.nlargest(45, "R_pre")
say(f"top quintile without its largest |dR| lead: median dR {top.drop(top.dR.abs().idxmax()).dR.median():.3f}")
(HERE / "results" / "post_hoc.txt").write_text("\n".join(OUT) + "\n")
