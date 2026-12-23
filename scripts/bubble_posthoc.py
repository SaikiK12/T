"""Post hoc (after R890's frozen run, no verdict): why the frozen LPPLS filter almost never qualifies a fit, and one
looser filter. Dumps every window's best fit for the daily assets, tabulates the pass rate of each filter condition
(no outcomes), then reports the AUC of a CI+ built with a looser filter next to the frozen baselines.
Run: OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/bubble_posthoc.py fits BTC ETH ...
     OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/bubble_posthoc.py report
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import lppls  # noqa: E402
from scripts import bubble_run as br  # noqa: E402

PH = br.OUT / "posthoc"
LOOSE = {"m": (0.01, 0.99), "omega": (2.0, 15.0), "tc_frac": 0.1, "osc_min": 2.5, "damp_min": 0.5}


def fits(asset):
    PH.mkdir(parents=True, exist_ok=True)
    out = PH / f"fits_1d_{asset}.csv.gz"
    if out.exists():
        return
    s = br.series(asset, "1d")
    lp, idx, wins = np.log(s.to_numpy()), s.index, br.WIN["1d"]
    nmax, rows = max(wins), []
    for d in br.dates():
        pos = int(idx.searchsorted(d + pd.Timedelta(days=1), side="left")) - 1
        if pos + 1 < nmax:
            continue
        y = lp[pos - nmax + 1:pos + 1][::-1]
        if not np.isfinite(y).all():
            continue
        f = lppls.window_fits(y, wins)
        rows.append(pd.DataFrame({"date": d, **{k: f[k] for k in ("n", "d", "m", "omega", "B", "C1", "C2", "sse")}}))
    pd.concat(rows).to_csv(out, index=False)
    print(asset, "done", flush=True)


def conditions(f, filt):
    n, d, m, w, B = f.n, f.d, f.m, f.omega, f.B
    C = np.hypot(f.C1, f.C2)
    osc = w / (2 * np.pi) * np.log((d + n - 1) / d)
    damp = np.where(C > 0, m * np.abs(B) / (w * C), np.inf)
    return pd.DataFrame({"m": (m >= filt["m"][0]) & (m <= filt["m"][1]),
                         "omega": (w >= filt["omega"][0]) & (w <= filt["omega"][1]),
                         "tc": (d > 0) & (d <= filt["tc_frac"] * n), "osc": osc >= filt["osc_min"],
                         "damp": damp >= filt["damp_min"], "B_neg": B < 0})


def report():
    allf = pd.concat([pd.read_csv(PH / f"fits_1d_{a}.csv.gz", parse_dates=["date"]).assign(asset=a)
                      for a in br.DAILY], ignore_index=True)
    out = {"windows": int(len(allf))}
    for name, filt in (("frozen", lppls.FILTER), ("loose", LOOSE)):
        c = conditions(allf, filt)
        allc = c[["m", "omega", "tc", "osc", "damp"]].all(axis=1)
        out[name] = {"pass_share": {k: float(v.mean()) for k, v in c.items()},
                     "all_filters": float(allc.mean()), "qualified_pos": float((allc & c.B_neg).mean()),
                     "fail_only_one": {k: float((~c[k] & c[[x for x in ("m", "omega", "tc", "osc", "damp")
                                                           if x != k]].all(axis=1)).mean())
                                       for k in ("m", "omega", "tc", "osc", "damp")}}
        allf[f"q_{name}"] = (allc & c.B_neg).astype(float)
    # grid-edge diagnostics of the best fit (where the optimum sits)
    out["edge"] = {"d_at_max_search": float((allf.d >= 0.2 * allf.n * 0.999).mean()),
                   "d_le_0.1n": float((allf.d <= 0.1 * allf.n).mean()),
                   "m_le_0.1": float((allf.m <= 0.1).mean()), "m_ge_0.9": float((allf.m >= 0.9).mean()),
                   "omega_le_3": float((allf.omega <= 3).mean()), "omega_ge_15": float((allf.omega >= 15).mean())}
    ci = allf.groupby(["asset", "date"])[["q_frozen", "q_loose"]].mean().reset_index()
    p = br.panel("1d").merge(ci, on=["asset", "date"], how="left")
    p["trend_neg"] = 1 - p.trend
    ok = np.isfinite(p[["crash", "vol", "runup", "trend_neg", "q_loose"]].to_numpy(float)).all(axis=1)
    q = p[ok]
    y = q.crash.to_numpy()
    out["parity_frozen_ci"] = float(np.nanmax(np.abs(q.q_frozen - q.ci_pos)))
    out["auc_crash"] = {k: br.auc(q[k].to_numpy(float), y) for k in ("ci_pos", "q_loose", "vol", "runup", "trend_neg")}
    out["share_loose_gt0"] = float((q.q_loose > 0).mean())
    rng = np.random.default_rng(br.SEED)
    draws = br.boot_rows(q.reset_index(drop=True), rng)
    qq = q.reset_index(drop=True)
    yy = qq.crash.to_numpy()
    bs = np.array([br.auc(qq.q_loose.to_numpy()[r], yy[r]) - br.auc(qq.vol.to_numpy()[r], yy[r]) for r in draws[:1000]])
    out["d_auc_loose_vs_vol"] = {"est": out["auc_crash"]["q_loose"] - out["auc_crash"]["vol"],
                                 "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
    for c in (0.05, 0.10, 0.20):
        w = (qq.q_loose >= c - 1e-12)
        out[f"loose_warn_{c}"] = {"share": float(w.mean()), "precision": float(yy[w].mean()) if w.any() else None,
                                  "recall": float(w[yy == 1].mean()), "base_rate": float(yy.mean())}
    (PH / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1] == "fits":
        for a in sys.argv[2:]:
            fits(a)
    else:
        report()
