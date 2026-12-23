"""R866 x_hometoken_v1 post hoc (decides nothing; after the frozen read). Writes results/posthoc.json:
  1. second source: the venue's own published funding (dYdX indexer historicalFunding, Lighter fundings; requests end
     before 2026-10-01) against the panel's hourly rows for the same hours;
  2. sign check of the panel's Lighter and dYdX conventions: daily BTC funding correlation with Binance;
  3. pooled T1 without BNB (two-way clustered), the obvious question after BNB's negative premium.
Usage: OMP_NUM_THREADS=1 python scripts/x_hometoken_posthoc.py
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
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import hometoken as ht  # noqa: E402
import run_x_hometoken as h  # noqa: E402

RES = h.RES
H = 3_600_000


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "lab/1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read()
    time.sleep(0.6)
    return json.loads(body), hashlib.sha256(body).hexdigest(), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def panel_hours(venue, asset, a_ms, b_ms):
    t = pq.read_table(h.FUND, columns=["venue", "asset", "symbol", "hour", "rate_per_hour"],
                      filters=[("venue", "==", venue), ("asset", "==", asset), ("hour", ">=", a_ms),
                               ("hour", "<", min(b_ms, h.CUT_MS))]).to_pandas()
    t = t[~t.symbol.str.contains(":")]
    return t.set_index("hour").rate_per_hour.sort_index()


def compare(api: pd.Series, panel: pd.Series):
    out = {}
    for shift in (0, -1, 1):
        a = api.copy()
        a.index = a.index + shift * H
        j = pd.concat([a.rename("api"), panel.rename("panel")], axis=1).dropna()
        if j.empty:
            continue
        d = (j.api - j.panel).abs() * 1e4
        out[f"shift_{shift}h"] = {"n": int(len(j)), "max_abs_diff_bp_per_h": round(float(d.max()), 6),
                                  "median_abs_diff_bp_per_h": round(float(d.median()), 6),
                                  "sign_agree": round(float((np.sign(j.api) == np.sign(j.panel)).mean()), 4)}
    return out


def main():
    res = {"label": "post hoc, decides nothing (after the frozen read of 2026-12-23T14:39:34Z)"}
    # 1a. dYdX indexer, DYDX-USD, the 100 hourly settlements before 2025-06-08 00:00 UTC
    end = "2025-06-08T00:00:00.000Z"
    d, sha, ts = get(f"https://indexer.dydx.trade/v4/historicalFunding/DYDX-USD?limit=100&effectiveBeforeOrAt={end}")
    rows = d.get("historicalFunding") or []
    api = pd.Series({int(pd.Timestamp(r["effectiveAt"]).value // 1_000_000): float(r["rate"]) for r in rows})
    api.index = (api.index // H) * H
    pnl = panel_hours("dydx", "DYDXUSDT", int(api.index.min()) - 2 * H, int(api.index.max()) + 2 * H)
    res["dydx_DYDX"] = {"url": f"indexer.dydx.trade/v4/historicalFunding/DYDX-USD?limit=100&effectiveBeforeOrAt={end}",
                        "fetched_utc": ts, "sha256": sha, "rows": len(rows), **compare(api, pnl)}
    # 1b. Lighter fundings, LIT (market 120), 2026-03-01 .. 2026-03-05
    a, b = 1772323200, 1772323200 + 4 * 86400
    d, sha, ts = get("https://mainnet.zklighter.elliot.ai/api/v1/fundings?market_id=120&resolution=1h"
                     f"&start_timestamp={a}&end_timestamp={b}&count_back=0")
    rows = d.get("fundings") or []
    api = pd.Series({int(r["timestamp"]) * 1000: (float(r["rate"]) if r["direction"] == "long" else -float(r["rate"]))
                     / 100 for r in rows})
    pnl = panel_hours("lighter", "LITUSDT", a * 1000 - 2 * H, b * 1000 + 2 * H)
    res["lighter_LIT"] = {"url": "mainnet.zklighter.elliot.ai/api/v1/fundings?market_id=120&resolution=1h"
                                 f"&start_timestamp={a}&end_timestamp={b}", "fetched_utc": ts, "sha256": sha,
                          "rows": len(rows), "directions": sorted({r["direction"] for r in rows}),
                          **compare(api, pnl)}
    # 2. sign check: daily BTC funding vs Binance, 2025-01..2026-09
    fd, _ = h.daily_funding()
    sc = {}
    for v in ("lighter", "dydx", "hyperliquid", "okx"):
        j = pd.concat([fd[v]["BTCUSDT"], fd["binance"]["BTCUSDT"]], axis=1, keys=[v, "binance"]).dropna()
        j = j[j.index >= h.W0_MS]
        sc[v] = {"days": int(len(j)), "corr_with_binance": round(float(j[v].corr(j["binance"])), 4)}
    res["btc_sign_check"] = sc
    # 3. pooled T1 without BNB
    p = pd.read_csv(RES / "t1_daily.csv")
    q = p[p.token != "BNBUSDT"]
    for col in ("y_a", "y_b", "y_did"):
        r = ht.twoway_cluster_t(q[col].to_numpy(), q.token.to_numpy(), q.week.to_numpy())
        res[f"T1_{col}_ex_BNB"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
    (RES / "posthoc.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
