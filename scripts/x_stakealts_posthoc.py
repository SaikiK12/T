"""Post hoc checks for x_stakealts_v1 (R872-R874); they decide nothing. Writes results/posthoc.json.
P1 T1 book without its worst coins; P2 T3 leave-one-out (ATOM, DYM, MINA) and a BTC reference; P3 S-B by year and
on the kHYPE window; P4 Hyperliquid's own fundingHistory for HYPE on a bounded sample (endTime < 2026-10-01) against
the panel. Usage: OMP_NUM_THREADS=1 python scripts/x_stakealts_posthoc.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.run_x_stakealts as R  # noqa: E402
from lab import yieldtri as yt  # noqa: E402


def hl_funding_history(coin, start_ms, end_ms):
    assert end_ms < R.CUT_MS
    body = json.dumps({"type": "fundingHistory", "coin": coin, "startTime": start_ms, "endTime": end_ms}).encode()
    req = urllib.request.Request("https://api.hyperliquid.xyz/info", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def main():
    t0 = time.time()
    tab, fund_all, guards, frames, hype = R.build()
    mlev = R.max_leverage()
    out = {"label": "post hoc, decides nothing"}
    # P1
    p1 = {}
    for drop in (["DYMUSDT"], ["DYMUSDT", "MINAUSDT"]):
        bk, _ = R.book_a(frames, tab, R.L_MAIN, R.MULT_MAIN, universe=set(frames) - set(drop), mlev=mlev)
        p1["without_" + "_".join(d[:-4] for d in drop)] = {"net": R.cstats(bk), "net_minus_H": R.cstats(
            bk, minus=R.HURDLE), "net_2026": R.cstats(bk, since=R.Y2026)}
    out["P1_T1_book_L1_2x_without_worst"] = p1
    # P2
    _, cd = R.book_a(frames, tab, R.L_MAIN, R.MULT_MAIN, mlev=mlev)
    d3 = R.t3((fund_all,), tab, guards)
    d3 = d3[d3.asset.isin(set(cd.asset))]
    p2 = {}
    for drop in ([], ["ATOMUSDT"], ["DYMUSDT"], ["MINAUSDT"], ["ATOMUSDT", "DYMUSDT", "MINAUSDT"]):
        z = d3[~d3.asset.isin(drop)]
        b = z.groupby("day").offset.mean().reset_index()
        b["date"] = pd.to_datetime(b.day, unit="ms")
        b["month"] = b.date.dt.strftime("%Y-%m")
        cm = z.groupby(["asset", "month"]).offset.mean().reset_index().merge(
            tab[["asset", "month", "s_best"]], on=["asset", "month"], how="left").dropna()
        X = np.column_stack([np.ones(len(cm)), cm.s_best.to_numpy()])
        Y = cm.offset.to_numpy()
        beta = np.linalg.lstsq(X, Y, rcond=None)[0]
        u = Y - X @ beta
        G = cm.month.to_numpy()
        bread = np.linalg.inv(X.T @ X)
        meat = sum(np.outer(X[G == g].T @ u[G == g], X[G == g].T @ u[G == g]) for g in np.unique(G))
        k = len(np.unique(G))
        se = float(np.sqrt((bread @ meat @ bread)[1, 1] * k / (k - 1)))
        p2["without_" + ("_".join(d[:-4] for d in drop) or "none")] = {
            "book_offset": R.cstats(b, col="offset"), "slope_on_s_best": round(float(beta[1]), 4),
            "slope_t": round(float(beta[1]) / se, 3)}
    # BTC reference (R884's pi convention): coin minus BTC on Hyperliquid, same days
    f = fund_all[fund_all.index >= R.FROM_MS(R.A_START)]
    rows = [(T, a, f.loc[T, a] - f.loc[T, "BTCUSDT"]) for a in sorted(set(cd.asset) - {"BTCUSDT"})
            for T in f.index if np.isfinite(f.loc[T, a]) and np.isfinite(f.loc[T, "BTCUSDT"])]
    zb = pd.DataFrame(rows, columns=["day", "asset", "gap"])
    zb["date"] = pd.to_datetime(zb.day, unit="ms")
    zb["month"] = zb.date.dt.strftime("%Y-%m")
    zb = zb.merge(cd[["day", "asset"]].drop_duplicates(), on=["day", "asset"])
    bb = zb.groupby("day").gap.mean().reset_index()
    bb["date"] = pd.to_datetime(bb.day, unit="ms")
    bb["month"] = bb.date.dt.strftime("%Y-%m")
    p2["book_minus_BTC_on_HL"] = R.cstats(bb, col="gap")
    out["P2_T3_leave_one_out"] = p2
    # P3
    rb = R.sim_b(hype, R.L_MAIN, R.MULT_MAIN)
    p3 = {}
    for y in ("2025", "2026"):
        z = rb[rb.date.dt.strftime("%Y") == y]
        p3[y] = {"net": R.nwstats(z), "funding": round(float(z.funding.mean()), 4)}
    kh = R.khype_daily()
    z = rb[rb.day.isin(list(kh))]
    p3["native_on_khype_days"] = {"net": R.nwstats(z), "days": int(len(z))}
    q = rb.assign(q=rb.date.dt.to_period("Q").astype(str)).groupby("q").net.mean().round(3).to_dict()
    p3["quarterly_net_L1_2x"] = q
    p3["funding_share_of_gross"] = round(float(rb.funding.sum() / rb.gross.sum()), 3)
    out["P3_SB_by_period"] = p3
    # P4
    a, b = R.FROM_MS(pd.Timestamp("2025-06-01")), R.FROM_MS(pd.Timestamp("2025-06-08")) - 1
    try:
        js, sha = hl_funding_history("HYPE", a, b)
        api = pd.DataFrame(js)
        api["hour"] = api.time // 3_600_000 * 3_600_000
        api["rate"] = api.fundingRate.astype(float)
        import pyarrow.parquet as pq
        pan = pq.read_table(R.FUND, columns=["asset", "symbol", "hour", "rate_per_hour"], filters=[
            ("venue", "==", "hyperliquid"), ("asset", "==", "HYPEUSDT"), ("hour", ">=", a), ("hour", "<=", b)]).to_pandas()
        pan = pan[~pan.symbol.str.contains(":")]
        m = api.merge(pan, on="hour")
        out["P4_hl_fundingHistory_HYPE_2025_06_01_07"] = {
            "url": "https://api.hyperliquid.xyz/info fundingHistory HYPE", "sha256": sha,
            "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "api_rows": int(len(api)),
            "matched_hours": int(len(m)), "max_abs_diff": float((m.rate - m.rate_per_hour).abs().max()),
            "median_abs_diff": float((m.rate - m.rate_per_hour).abs().median()),
            "max_abs_diff_api_hour_minus_1h": float((api.assign(hour=api.hour - 3_600_000).merge(pan, on="hour")
                                                     .pipe(lambda q: (q.rate - q.rate_per_hour).abs().max()))),
            "api_mean_bp_day": round(float(api.rate.mean() * 24e4), 4),
            "panel_mean_bp_day": round(float(pan.rate_per_hour.mean() * 24e4), 4)}
    except Exception as e:  # network failure is recorded, not hidden
        out["P4_hl_fundingHistory_HYPE_2025_06_01_07"] = {"error": repr(e)}
    out["seconds"] = round(time.time() - t0, 1)
    (R.RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
