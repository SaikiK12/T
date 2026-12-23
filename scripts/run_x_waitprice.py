#!/usr/bin/env python3
"""WAITPRICE lane x_waitprice_v1 (R885-R889): the price of waiting on redeemable assets, seen data < 2026-10-01.

Modes
- power: queue-only power inputs (no discount statistic), writes experiments/x_waitprice_v1/power.json.
- run:   verifies the frozen PREREG, then T1-T4 and the M1213 description; writes results/.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import waitprice as wp  # noqa: E402
from lab import yieldtri as yt  # noqa: E402

LANE = ROOT / "experiments/x_waitprice_v1"
RES = LANE / "results"
WPD = ROOT / "data/wait_price_20261223"
YTD = ROOT / "data/yield_tri_20261223"
FUND = ROOT / "data/allvenue_funding/panel_funding_hourly.parquet"
GAS = ROOT / "data/gas_costs/gas.csv"
CUT = "2026-10-01"
CUT_MS = 1_790_812_800_000
START = "2023-05-21"

# --- frozen parameters (PREREG section "Rule") ---
NW_LAGS = 30
LIDO_FLOOR, LIDO_LAG, SWEEP_EXTRA = 2.0, 1.0, 5.0
LRT_WAIT = 7.0
SUSDE_WAIT_PRE = 7.0
COOLDOWN_CHANGE = "2026-03-13"
TAX = 0.314                                        # lab/eur_base.py:34
LIVRET_BP = 0.017 / 365 * 1e4                      # Livret A 1.70%/yr, tax-free (lab/eur_base.py:24)
HURDLE = yt.pretax_hurdle_bp(LIVRET_BP, TAX)       # 0.679 bp/day of capital
TBILL_BP = 1.13
L_PERP = 2.0
K_CAP = 1.0 + 1.0 / L_PERP                         # capital per unit of notional: token + perp margin
PERP_SIDE = 5.5                                    # Hyperliquid ETH fee + half-spread per side (run_x_yieldtri.py:40)
DEX_EXTRA = 1.0                                    # slippage beyond the 1-ETH Curve quote for a $10k ticket
GAS_MULT = 10.0                                    # approve+swap, requestWithdrawals, claim vs a median L1 tx
TICKET_USD = 10_000.0
HAZ_HL = (0.0533, 0.4875)                          # venue_hazard_c3_20261223.md:70, :113
LST_HAZ_YR = 12 / 72.78 * 0.032 + 0.0069 * 0.4875  # as run_x_yieldtri.py:58 (Lido/Curve class C3 partial losses)
HAZ_BP_DAY = yt.hazard_bp_day(HAZ_HL[0], HAZ_HL[1], 1.0 / L_PERP) + yt.hazard_bp_day(LST_HAZ_YR, 1.0, 1.0)
FUND_TRAIL = 7
EPISODE_MIN_WAIT, EPISODE_GAP = 5.0, 14
MULTS = (1.0, 2.0, 3.0)
DID_DAYS = 90
SEASON_EVENTS = [("EZETH", "2024-04-24", "Renzo REZ airdrop and ezETH depeg"),
                 ("WEETH", "2024-03-18", "ether.fi ETHFI TGE, end of season 1"),
                 ("WEETH", "2024-06-30", "ether.fi season 2 end")]


def load_queue() -> pd.DataFrame:
    q = pd.read_csv(WPD / "queue.csv", parse_dates=["date"])
    q = q[q.date < CUT].copy()
    q["W"] = [wp.predicted_wait_days(w, LIDO_LAG, LIDO_FLOOR) for w in q.exit_wait.fillna(0.0)]
    return q.set_index("date").asfreq("D").ffill()


def ar1(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    x = x - x.mean()
    return float((x[1:] @ x[:-1]) / (x[:-1] @ x[:-1]))


def episodes(w: pd.Series) -> list:
    hot = w[w >= EPISODE_MIN_WAIT].index
    out = []
    for d in hot:
        if out and (d - out[-1][1]).days <= EPISODE_GAP:
            out[-1][1] = d
        else:
            out.append([d, d])
    return [(a.date().isoformat(), b.date().isoformat(), int((b - a).days) + 1) for a, b in out]


def power():
    q = load_queue()
    q = q[q.index >= START]
    n = len(q)
    sdw = float(q.W.std())
    phx = ar1(q.W.values)
    out = {"label": "power before the freeze: queue (predicted wait) only, no discount statistic computed",
           "n_days": n, "W_mean": float(q.W.mean()), "W_sd": sdw, "W_max": float(q.W.max()),
           "W_ar1": phx, "days_exit_wait_ge5": int((q.exit_wait >= 5).sum()), "episodes": episodes(q.exit_wait),
           "hurdle_bp_day_capital": HURDLE, "hazard_bp_day_notional": HAZ_BP_DAY, "k_capital_per_notional": K_CAP}
    # T1: slope of d (bp) on W (days); assumed residual sd 10 bp and AR(1) 0.9 (public stETH discounts 0-60 bp)
    t1 = {}
    for sig in (10.0, 20.0):
        for phe in (0.9, 0.97):
            deff = wp.ar1_deff(phx, phe)
            t1[f"sigma{int(sig)}_phi{phe}"] = {"deff": deff, "mde80_bp_per_wait_day": wp.mde80_slope(sig, sdw, n, deff)}
    out["T1"] = {"assumptions": "residual sd 10 or 20 bp, residual AR(1) 0.9 or 0.97; expected slope at r_req "
                 "5%/yr = 1.37 bp per day of wait", "grid": t1}
    # T2: episodes are the clusters; between-episode sd of net bp/capital-day assumed 2.0 (CHANGELOG power.json)
    k = len(out["episodes"])
    out["T2"] = {"clusters": k, "sigma_assumed_bp_capital_day": 2.0,
                 "mde80_bp_capital_day": yt.mde80(2.0 / math.sqrt(max(k, 1))),
                 "decision": "descriptive (clusters < 10 and MDE above the plausible 1-3 bp/capital-day)"}
    # T3: pooled panel; Driscoll-Kraay; assumed residual sd 15 bp, AR(1) 0.9; regressor sd from the stated waits
    w_lrt = np.full(n, LRT_WAIT)
    pooled_w = np.concatenate([q.W.values, q.W.values, w_lrt, w_lrt, w_lrt, np.full(n // 3, SUSDE_WAIT_PRE)])
    deff3 = wp.ar1_deff(0.9, 0.9)
    out["T3"] = {"pooled_W_sd": float(pooled_w.std()), "deff": deff3,
                 "mde80_bp_per_wait_day": wp.mde80_slope(15.0, float(pooled_w.std()), n, deff3),
                 "assumptions": "effective n = calendar days (DK), residual sd 15 bp, AR(1) 0.9 for x and e"}
    # T4: DiD 90 days each side; sd 10 bp, AR(1) 0.9 (CHANGELOG power.json M1243)
    deff4 = wp.ar1_deff(1.0, 0.9)
    se4 = 10.0 * math.sqrt(deff4) * math.sqrt(2.0 / DID_DAYS)
    out["T4"] = {"deff": deff4, "se_bp": se4, "mde80_bp": yt.mde80(se4),
                 "expected_bp": "-8 (r 5%/yr x 6-day cut)", "decision": "underpowered: NULL unless |effect| >= MDE"}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


# ---------------- run ----------------
def prices() -> pd.DataFrame:
    """Daily prices, date = UTC date of DefiLlama's stamp (same rule for both files)."""
    a = pq.read_table(YTD / "prices.parquet", columns=["symbol", "ts", "price"],
                      filters=[("ts", "<", CUT_MS // 1000)]).to_pandas()
    b = pd.read_csv(WPD / "prices.csv")
    b = b[b.ts < CUT_MS // 1000][["symbol", "ts", "price"]]
    p = pd.concat([a, b])
    p["date"] = pd.to_datetime(p.ts, unit="s").dt.normalize()
    return p.groupby(["date", "symbol"]).price.last().unstack()


def onchain() -> pd.DataFrame:
    r = pd.read_csv(WPD / "onchain.csv", parse_dates=["date"])
    r = r[r.date < CUT]
    w = r.pivot_table(index="date", columns="name", values="value", aggfunc="last").asfreq("D")
    for c in w.columns:
        if c.endswith("_rate"):
            w[c] = w[c].interpolate(limit_area="inside", limit=4)
    return w


def funding() -> pd.Series:
    t = pq.read_table(FUND, columns=["venue", "symbol", "hour", "rate_per_hour"],
                      filters=[("venue", "=", "hyperliquid"), ("asset", "=", "ETHUSDT"), ("hour", "<", CUT_MS)]
                      ).to_pandas()
    t = t[t.symbol == "ETH"]
    t["date"] = pd.to_datetime(t.hour, unit="ms").dt.normalize()
    return t.groupby("date").rate_per_hour.apply(lambda s: yt.daily_funding_bp(s.values)).asfreq("D")


def gas() -> pd.Series:
    rows = []
    with open(GAS) as f:
        for r in csv.DictReader(f):
            if r["chain"] == "ethereum" and START <= r["date"] < CUT:   # rows at or after the cut never kept
                rows.append((pd.Timestamp(r["date"]), float(r["median_usd"])))
    return pd.Series(dict(rows)).sort_index().asfreq("D").ffill()


def dk_ols(y, X, t, lags=NW_LAGS):
    """Pooled OLS with Driscoll-Kraay errors: scores summed by calendar day, then Newey-West over days."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    g = pd.DataFrame(X * u[:, None]).groupby(np.asarray(t)).sum().sort_index().values
    s = g.T @ g
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1.0)
        gam = g[lag:].T @ g[:-lag]
        s += w * (gam + gam.T)
    xi = np.linalg.inv(X.T @ X)
    v = xi @ s @ xi
    return beta, np.sqrt(np.diag(v)), u


def nw_mean(x, lags=NW_LAGS):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    m = x.mean()
    e = x - m
    s = e @ e / n
    for lag in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - lag / (lags + 1.0)) * (e[lag:] @ e[:-lag]) / n
    se = math.sqrt(max(s, 0.0) / n)
    return {"n": n, "mean": float(m), "se": se, "t": float(m / se) if se > 0 else float("nan")}


def run():
    from lab.prereg import verify
    import hashlib
    prereg_sha = verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: the seen sample was already read once; a rerun is a new lane")
    flag.write_text(dt.datetime.now(dt.timezone.utc).isoformat() + "\n")
    shas = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__).resolve(), ROOT / "lab/waitprice.py", WPD / "manifest.json",
                      YTD / "manifest.json", ROOT / "data/gas_costs/manifest.json")}
    q = load_queue()
    P = prices()
    R = onchain()
    F = funding()
    G = gas()
    idx = pd.date_range(START, "2026-09-30", freq="D")
    df = pd.DataFrame(index=idx)
    df["W"] = q.W.reindex(idx)
    df["exit_wait"] = q.exit_wait.reindex(idx)
    for c in P.columns:
        df["p_" + c] = P[c].reindex(idx)
    for c in R.columns:
        df[c] = R[c].reindex(idx)
    df["fund"] = F.reindex(idx)
    df["gas_usd"] = G.reindex(idx)
    eth = df.p_ETH
    d = pd.DataFrame(index=idx)
    d["STETH"] = 1e4 * (1 - df.p_STETH / eth)
    d["WSTETH"] = 1e4 * (1 - df.p_WSTETH / (df.wsteth_rate * eth))
    d["WEETH"] = 1e4 * (1 - df.p_WEETH / (df.weeth_rate * eth))
    d["RSETH"] = 1e4 * (1 - df.p_RSETH / (df.rseth_rate * eth))
    d["EZETH"] = 1e4 * (1 - df.p_EZETH / (df.ezeth_rate * eth))
    d["SUSDE"] = 1e4 * (1 - df.p_SUSDE / (df.susde_rate * df.p_USDE))
    d["USDE_PEG"] = 1e4 * (1 - df.p_USDE / df.p_USDC)
    d["USDF"] = 1e4 * (1 - df.p_USDF)
    q_buy = df[["curve_old_buy", "curve_ng_buy"]].max(axis=1)
    d["STETH_CURVE_BUY"] = -1e4 * (q_buy - 1.0)       # minus the executable capture: discount net of pool fee
    out = {"prereg_sha256": prereg_sha, "inputs_sha256": shas, "hurdle_bp_day_capital": HURDLE,
           "hazard_bp_day_notional": HAZ_BP_DAY, "k": K_CAP}

    # data checks (second sources)
    chk = {}
    both = d[["STETH", "STETH_CURVE_BUY", "WSTETH"]].dropna()
    chk["steth_cg_vs_curve_buy"] = {"n": len(both), "corr": float(both.STETH.corr(both.STETH_CURVE_BUY)),
                                    "median_abs_diff_bp": float((both.STETH - both.STETH_CURVE_BUY).abs().median()),
                                    "mean_diff_bp": float((both.STETH - both.STETH_CURVE_BUY).mean())}
    chk["steth_cg_vs_wsteth_implied"] = {"corr": float(both.STETH.corr(both.WSTETH)),
                                         "median_abs_diff_bp": float((both.STETH - both.WSTETH).abs().median())}
    y = pq.read_table(YTD / "yields.parquet", columns=["symbol", "apyBase", "date"]).to_pandas()
    for sym, col in (("WSTETH", "wsteth_rate"), ("WEETH", "weeth_rate")):
        ys = y[(y.symbol == sym) & (y.date >= "2024-07-01") & (y.date < "2026-09-30")].set_index("date").apyBase
        ys = ys.reindex(pd.date_range("2024-07-01", "2026-09-29")).ffill()
        integ = float(np.prod(1 + ys.values / 100 / 365))
        r0, r1 = df.loc["2024-07-01", col], df.loc["2026-09-29", col]
        chk[f"{sym}_rate_vs_apyBase"] = {"onchain_growth": float(r1 / r0 - 1), "apyBase_integrated": integ - 1,
                                         "diff_bp": float(1e4 * ((r1 / r0) - integ))}
    out["checks"] = chk

    # T1 stETH price of waiting
    t1 = {}
    for name, col in (("primary_cg_steth", "STETH"), ("curve_buy", "STETH_CURVE_BUY"), ("wsteth_implied", "WSTETH")):
        z = pd.concat([d[col], df.W], axis=1).dropna()
        r = wp.newey_west_ols(z[col].values, z.W.values, NW_LAGS)
        r["annual_pct"] = r["b"] * 365 / 100
        t1[name] = r
    hot = pd.concat([d.STETH, df.W, df.exit_wait], axis=1).dropna()
    t1["mean_d_by_wait_bin"] = {lab: float(hot.STETH[(hot.exit_wait >= lo) & (hot.exit_wait < hi)].mean())
                                for lab, lo, hi in (("0", -1, 0.5), ("0.5-5", 0.5, 5), ("5-20", 5, 20), ("20+", 20, 99))}
    t1["n_by_wait_bin"] = {lab: int(((hot.exit_wait >= lo) & (hot.exit_wait < hi)).sum())
                           for lab, lo, hi in (("0", -1, 0.5), ("0.5-5", 0.5, 5), ("5-20", 5, 20), ("20+", 20, 99))}
    p = t1["primary_cg_steth"]
    t1["verdict"] = "PASS" if p["t_b"] >= 1.96 else ("FAIL" if p["t_b"] <= -1.96 else "NULL")
    out["T1"] = t1

    # T2 money test (descriptive)
    cap = -d.STETH_CURVE_BUY                          # executable capture, bp of notional
    ftr = df.fund.rolling(FUND_TRAIL, min_periods=3).mean().shift(1)
    gas_bp = GAS_MULT * df.gas_usd / TICKET_USD * 1e4
    trades = []
    for t in idx:
        c, W = cap.get(t), df.W.get(t)
        if not (np.isfinite(c) and np.isfinite(W) and np.isfinite(ftr.get(t, np.nan)) and np.isfinite(gas_bp.get(t))):
            continue
        cost1 = 2 * PERP_SIDE + DEX_EXTRA + gas_bp[t]
        sig = wp.entry_signal(c, W, HURDLE, cost1, ftr[t], HAZ_BP_DAY, K_CAP)
        if not sig:
            continue
        for wtag, Wr in (("W", W), ("W+5", W + SWEEP_EXTRA)):
            nd = int(math.ceil(Wr))
            fr = df.fund.loc[t:t + pd.Timedelta(days=nd - 1)]
            fsum = float(fr.fillna(ftr[t]).sum() * Wr / nd)
            row = {"date": t.date().isoformat(), "wait": wtag, "W": Wr, "capture": c, "funding_sum": fsum,
                   "gas_bp": float(gas_bp[t]), "exit_wait": float(df.exit_wait[t])}
            for m in MULTS:
                net = wp.trade_net_bp(c, Wr, fsum / Wr, PERP_SIDE, DEX_EXTRA, gas_bp[t], HAZ_BP_DAY, m)
                row[f"net_{int(m)}x"] = net
                row[f"cd_{int(m)}x"] = wp.per_capital_day(net, Wr, K_CAP)
            trades.append(row)
    tr = pd.DataFrame(trades)
    tr.to_csv(RES / "t2_trades.csv", index=False)
    t2 = {"signal_days": int((tr.wait == "W").sum()) if len(tr) else 0}
    eps = episodes(df.exit_wait.dropna())
    if len(tr):
        tr["date_ts"] = pd.to_datetime(tr.date)
        tr["episode"] = "outside"
        for a, b, _ in eps:
            tr.loc[(tr.date_ts >= pd.Timestamp(a) - pd.Timedelta(days=EPISODE_GAP)) &
                   (tr.date_ts <= pd.Timestamp(b)), "episode"] = a
        for wtag in ("W", "W+5"):
            s = tr[tr.wait == wtag]
            t2[wtag] = {"trades": len(s), "by_episode": {
                e: {"n": len(g), "first": g.date.min(), "last": g.date.max(),
                    **{f"cd_{int(m)}x_mean": float(g[f"cd_{int(m)}x"].mean()) for m in MULTS},
                    "capture_mean": float(g.capture.mean()), "W_mean": float(g.W.mean())}
                for e, g in s.groupby("episode")},
                **{f"cd_{int(m)}x_mean_all": float(s[f"cd_{int(m)}x"].mean()) for m in MULTS}}
    # sequential book: one ticket, capital locked W days per trade, Livret A when idle
    book = {}
    if len(tr):
        for m in MULTS:
            s = tr[tr.wait == "W"].set_index("date_ts")
            t, bp_sum, days_in, n = idx[0], 0.0, 0, 0
            while t <= idx[-1]:
                if t in s.index:
                    r = s.loc[t]
                    nd = int(math.ceil(r.W))
                    bp_sum += r[f"net_{int(m)}x"] / K_CAP
                    days_in += nd
                    n += 1
                    t += pd.Timedelta(days=nd)
                else:
                    t += pd.Timedelta(days=1)
            total = len(idx)
            idle = total - days_in
            gross_bp_day = bp_sum / total
            book[f"{int(m)}x"] = {"trades": n, "days_deployed": days_in, "days_total": total,
                                  "after_tax_bp_day_while_deployed": (bp_sum * (1 - TAX) / days_in) if days_in else None,
                                  "book_after_tax_bp_day": (bp_sum * (1 - TAX) + idle * LIVRET_BP) / total,
                                  "livret_bp_day": LIVRET_BP, "gross_bp_day_capital_total": gross_bp_day}
    t2["book_seq"] = book
    t2["episodes_exit_wait_ge5"] = eps
    out["T2"] = t2

    # T3 pooled term structure (stETH, wstETH, LRTs, sUSDe before the cooldown change)
    rows = []
    for a in ("STETH", "WSTETH", "WEETH", "RSETH", "EZETH", "SUSDE"):
        w = df.W if a in ("STETH", "WSTETH") else pd.Series(LRT_WAIT if a != "SUSDE" else SUSDE_WAIT_PRE, index=idx)
        z = pd.DataFrame({"d": d[a], "W": w})
        if a == "SUSDE":
            z = z[z.index < COOLDOWN_CHANGE]
        z = z.dropna()
        z["asset"] = a
        rows.append(z)
    pan = pd.concat(rows)
    X = np.column_stack([np.ones(len(pan)), pan.W.values])
    beta, se, u = dk_ols(pan.d.values, X, pan.index.values)
    pan["u"] = u
    res_by = {}
    for a, g in pan.groupby("asset"):
        s = nw_mean(g.u.sort_index().values)
        res_by[a] = {"n": int(len(g)), "mean_d": float(g.d.mean()), "W_mean": float(g.W.mean()),
                     "resid_mean": s["mean"], "resid_se": s["se"], "resid_t": s["t"]}
    desc = {}
    for a, Wd in (("USDF", 7.0), ("USDE_PEG", 0.0)):
        x = d[a].dropna()
        desc[a] = {"n": int(len(x)), "mean_d": float(x.mean()) if len(x) else None, "W": Wd}
    out["T3"] = {"n": int(len(pan)), "days": int(pan.index.nunique()), "a": float(beta[0]), "b": float(beta[1]),
                 "se_a": float(se[0]), "se_b": float(se[1]), "t_b": float(beta[1] / se[1]),
                 "verdict": "PASS" if beta[1] / se[1] >= 1.96 else ("FAIL" if beta[1] / se[1] <= -1.96 else "NULL"),
                 "residual_by_asset": res_by, "descriptive": desc}
    pan.reset_index().rename(columns={"index": "date"}).to_csv(RES / "t3_panel.csv", index=False)

    # T4 sUSDe cooldown DiD
    c0 = pd.Timestamp(COOLDOWN_CHANGE)
    z = pd.DataFrame({"T": d.SUSDE, "C": d.USDE_PEG}).dropna()
    pre = z[(z.index >= c0 - pd.Timedelta(days=DID_DAYS)) & (z.index < c0)]
    post = z[(z.index >= c0) & (z.index < c0 + pd.Timedelta(days=DID_DAYS))]
    eff = wp.did(pre["T"], post["T"], pre["C"], post["C"])
    diff = pd.concat([pre["T"] - pre["C"], post["T"] - post["C"]])
    post_dummy = (diff.index >= c0).astype(float)
    r4 = wp.newey_west_ols(diff.values, post_dummy, NW_LAGS)
    out["T4"] = {"n_pre": len(pre), "n_post": len(post), "did_bp": eff, "nw_b": r4["b"], "nw_se": r4["se_b"],
                 "nw_t": r4["t_b"], "T_pre": float(pre["T"].mean()), "T_post": float(post["T"].mean()),
                 "C_pre": float(pre["C"].mean()), "C_post": float(post["C"].mean()),
                 "verdict": "PASS" if r4["t_b"] <= -1.96 else ("REVERSED" if r4["t_b"] >= 1.96 else "NULL")}

    # M1213 description: discount around points-season ends
    ev = []
    for a, day, label in SEASON_EVENTS:
        e = pd.Timestamp(day)
        x = d[a]
        pre_m = x[(x.index >= e - pd.Timedelta(days=14)) & (x.index < e)].mean()
        post_m = x[(x.index >= e) & (x.index <= e + pd.Timedelta(days=14))].mean()
        ev.append({"asset": a, "date": day, "event": label, "pre14_mean_bp": None if pd.isna(pre_m) else float(pre_m),
                   "post0_14_mean_bp": None if pd.isna(post_m) else float(post_m),
                   "post_max_bp": None if x.loc[e:e + pd.Timedelta(days=14)].dropna().empty
                   else float(x.loc[e:e + pd.Timedelta(days=14)].max())})
    out["M1213"] = {"events": ev, "note": "descriptive: 3 events < the 10 the method row needs"}

    # alarm view: latest seen d/W per asset (spec input)
    last = {}
    for a in ("STETH", "WSTETH", "WEETH", "RSETH", "EZETH"):
        x = d[a].dropna()
        if len(x):
            Wl = float(df.W.dropna().iloc[-1]) if a in ("STETH", "WSTETH") else LRT_WAIT
            last[a] = {"date": x.index[-1].date().isoformat(), "d_bp": float(x.iloc[-1]), "W": Wl,
                       "d_over_W": float(x.iloc[-1] / Wl)}
    out["last_seen"] = last
    d.join(df[["W", "exit_wait", "fund", "gas_usd"]]).to_csv(RES / "daily_discounts.csv", index_label="date")
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


def build_onchain():
    """onchain_raw.csv (date,name,block,value) -> onchain.csv with a header; dates before the cut only."""
    rows = [ln.split(",") for ln in (WPD / "onchain_raw.csv").read_text().splitlines() if ln]
    with open(WPD / "onchain.csv", "w") as f:
        f.write("date,name,block,value\n")
        for r in sorted(rows):
            if r[0] < CUT:
                f.write(",".join(r) + "\n")


if __name__ == "__main__":
    {"power": power, "run": run, "build": build_onchain}[sys.argv[1]]()
