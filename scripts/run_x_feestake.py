"""R867 x_feestake_v1: fee-yield staking hedged on Hyperliquid (T1, M1265/M1269/M1270) and fee-versus-issuance
pass-through into HL funding (T2, M1264/M1271). Modes:
  power - before the freeze: dispersion of the planned series only (no mean, no slope is printed or written);
  run   - once, after the freeze: verifies PREREG.sha256, refuses a second read (results/.read_started).

Book: coin bought on Kraken spot, withdrawn and staked on-chain (DYDX on the dYdX chain, GMX on Arbitrum, AAVE in the
Safety Module), hedged by the same coin's perp short on Hyperliquid. Daily replay, band resets and liquidations reuse
STAKEALTS' simulate() (scripts/run_x_stakealts.py, R872) and lab/yieldtri.py; FEESTAKE's yield and gas formulas are
in lab/feeyield.py (first added to lab/yieldtri.py, moved there on 2026-12-23). Data rule: HL funding and bars
filtered hour/day < 2026-10-01 inside pyarrow;
DefiLlama charts were cut before writing (scripts/feestake_fetch.py); stkAAVE read at blocks before 2026-10-01.
Usage: OMP_NUM_THREADS=1 python scripts/run_x_feestake.py power|run
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import yieldtri as yt  # noqa: E402
from lab import feeyield as fy  # noqa: E402

_spec = importlib.util.spec_from_file_location("sa", ROOT / "scripts" / "run_x_stakealts.py")
sa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sa)

LANE = ROOT / "experiments" / "x_feestake_v1"
RES = LANE / "results"
DATA = ROOT / "data" / "fee_stake_20261223"
GAS = ROOT / "data" / "gas_costs" / "gas.csv"
START = pd.Timestamp("2025-01-01")
Y2026 = pd.Timestamp("2026-01-01")
MONTHS = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-09"]
FEE_COINS = ("DYDXUSDT", "GMXUSDT")             # staker yield paid out of protocol fees (docs, DefiLlama)
ALL_COINS = FEE_COINS + ("AAVEUSDT",)           # + the brief's AAVE (Safety Module: emission-funded)
CHAIN = {"DYDXUSDT": "arbitrum", "GMXUSDT": "arbitrum", "AAVEUSDT": "ethereum"}   # dYdX chain: Arbitrum proxy
WAIT = {"DYDXUSDT": 21.0, "GMXUSDT": 180.0, "AAVEUSDT": 20.0}   # days (dYdX unbonding_time, GMX docs, Aave docs)
WAIT_WINDOW_RULE = {"DYDXUSDT": 21.0, "GMXUSDT": 0.0, "AAVEUSDT": 20.0}   # GMX before its 2026-10-28 rule
DYDX_BONDED = 319_375_868.710789            # dYdX chain bonded DYDX, live 2026-12-23 (dydx_chain_live.json)
DYDX_STAKER_SHARE_LOW = 150_000 / 900_000   # stakers 15% of net fees vs buyback 75% (live revshare config)
STAKE_USD = 10_000 * 1.17                   # REBALANCE's 10,000 EUR row at an assumed 1.17 USD/EUR
TX_SPELL_SIDE = 2                           # approve + stake on entry; unstake + withdraw on exit
TX_CLAIM_PER_MONTH = 1
HYPE_ISS = yt.apr_pct_bp_day(2.37)          # HL docs: rewards from the future emissions reserve (issuance)
HAZ = [(sa.HAZ_HL[0], sa.HAZ_HL[1], lambda n, L: n / L), (sa.LST_HAZ_YR, 1.0, lambda n, L: n)]
L_MAIN, MULT_MAIN = 1.0, 2.0


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------------------- yields
def _monthly(series: pd.Series) -> pd.Series:
    s = series.copy()
    s.index = pd.to_datetime(s.index).strftime("%Y-%m")
    return s.groupby(level=0).mean()


def yields(perp_close: dict) -> pd.DataFrame:
    """Coin-month fee and issuance yields (bp/day of the staked value), lower and upper bounds where the staker's
    share is not pinned by a dated source. perp_close: asset -> daily HL close series (index = date)."""
    f = pd.read_csv(DATA / "defillama_fees.csv")
    f = f[f.ts < sa.CUT_MS // 1000]
    hr = f[f.data_type == "dailyHoldersRevenue"].pivot_table(index="day_utc", columns="slug", values="value_usd")
    tv = pd.read_csv(DATA / "defillama_staking_tvl.csv")
    tv = tv[tv.ts < sa.CUT_MS // 1000]
    gmx_st = tv[tv.slug == "gmx"].groupby("day_utc").tvl_usd.sum()
    rows = []
    # DYDX: holders revenue (staking rewards + buyback) / (bonded DYDX x HL close)
    px = _monthly(perp_close["DYDXUSDT"])
    rev = _monthly(hr["dydx-v4"].fillna(0.0))
    for m in MONTHS:
        up = fy.fee_yield_bp_day(rev.get(m, np.nan), DYDX_BONDED * px.get(m, np.nan))
        rows.append(("DYDXUSDT", m, up * DYDX_STAKER_SHARE_LOW, up, 0.0))
    # GMX: V1 30% of fees to stakers (lower) + V2 27% buyback GMX (upper) / DefiLlama staked GMX (USD)
    v1 = _monthly(hr["gmx-v1-perps"].fillna(0.0))
    v2 = _monthly(hr["gmx-v2-perps"].fillna(0.0))
    st = _monthly(gmx_st)
    for m in MONTHS:
        s = st.get(m, np.nan)
        rows.append(("GMXUSDT", m, fy.fee_yield_bp_day(v1.get(m, 0.0), s),
                     fy.fee_yield_bp_day(v1.get(m, 0.0) + v2.get(m, 0.0), s), 0.0))
    # AAVE: fee 0 (DefiLlama: no revenue shared to holders; buybacks to the treasury); issuance = stkAAVE emission
    a = pd.read_csv(DATA / "stkaave_onchain.csv")
    a["month"] = pd.to_datetime(a.block_ts, unit="s").dt.strftime("%Y-%m")
    a["iss"] = [fy.emission_yield_bp_day(float(e) / 1e18, float(s) / 1e18)
                for e, s in zip(a.emission_per_second, a.total_supply)]
    ia = a.groupby("month").iss.mean()
    last = np.nan
    for m in MONTHS:
        last = ia.get(m, last)
        rows.append(("AAVEUSDT", m, 0.0, 0.0, last))
    for m in MONTHS:
        rows.append(("HYPEUSDT", m, 0.0, 0.0, HYPE_ISS))
    y = pd.DataFrame(rows, columns=["asset", "month", "fee_low", "fee_up", "iss"])
    y["stake_low"] = y.fee_low + y.iss
    y["stake_up"] = y.fee_up + y.iss
    return y


# ---------------------------------------------------------------------------------------------------------- book
def gas_daily():
    g = pd.read_csv(GAS)
    g = g[g.date < "2026-10-01"]
    g["day"] = pd.to_datetime(g.date).astype("int64") // 1_000_000
    return {c: dict(zip(d.day, d.median_usd)) for c, d in g.groupby("chain")}


def coin_book(df, ytab, asset, L, mult, bound, mlev, gas, k, wait):
    t = ytab[ytab.asset == asset]
    stake = dict(zip(t.month, t[f"stake_{bound}"]))
    mm = yt.hl_maintenance(mlev.get(asset, 3.0))
    r = sa.simulate(df, stake, L, mult, mm, sa.KRAKEN_SPOT_SIDE, sa.HL_PERP_SIDE, HAZ, sa.transfer_bp(L, mult),
                    sa.KRAKEN_STABLE_SIDE, exit_wait_days=wait[asset], reset_wait_days=wait[asset], months=MONTHS)
    if r.empty:
        return r
    cap_coin = STAKE_USD / k
    gd = gas[CHAIN[asset]]
    usd = np.array([gd.get(int(d), np.nan) for d in r.day])
    usd = np.where(np.isfinite(usd), usd, np.nanmedian(usd) if np.isfinite(usd).any() else 0.0)
    first = np.zeros(len(r), bool)
    last = np.zeros(len(r), bool)
    first[0] = True
    last[-1] = True
    ntx = TX_SPELL_SIDE * (first.astype(float) + last.astype(float)) + TX_CLAIM_PER_MONTH / 30.4
    r["gas"] = [fy.gas_bp(u * n_ * mult, cap_coin) for u, n_ in zip(usd, ntx)]
    r["net"] = r["net"] - r["gas"]
    r["asset"] = asset
    return r


def book(frames, ytab, coins, L, mult, bound, mlev, gas, wait=WAIT, leg=""):
    """leg '' = Kraken spot bars for the spot leg; ':nobasis' = the perp's own move (basis telescoped out)."""
    per = [coin_book(frames[a + leg], ytab, a, L, mult, bound, mlev, gas, len(coins), wait) for a in coins
           if a + leg in frames]
    per = [p for p in per if len(p)]
    cd = pd.concat(per, ignore_index=True)
    bk = cd.groupby("day").agg(net=("net", "mean"), coins=("asset", "nunique"), stake=("stake", "mean"),
                               basis=("basis", "mean"), funding=("funding", "mean"), liq_pnl=("liq_pnl", "mean"),
                               event_cost=("event_cost", "mean"), transfer=("transfer", "mean"),
                               hazard=("hazard", "mean"), gas=("gas", "mean")).reset_index()
    bk["date"] = pd.to_datetime(bk.day, unit="ms")
    bk["month"] = bk.date.dt.strftime("%Y-%m")
    return bk, cd


# ---------------------------------------------------------------------------------------------------------- T2
def offsets(fund, kraken_tab):
    """Coin-day HL funding minus the same-day median over HL main-dex coins that are neither a lane instance, HYPE,
    nor Kraken-staked (that month from 2025-10; any snapshot month before)."""
    ever = set(kraken_tab.asset)
    inst = set(ALL_COINS) | {"HYPEUSDT"}
    f = fund[(fund.index >= sa.FROM_MS(START))]
    month = pd.to_datetime(f.index, unit="ms").strftime("%Y-%m")
    staked = {m: set(kraken_tab[kraken_tab.month == m].asset) for m in MONTHS}
    alts = sorted((ever - sa.MAJORS) - inst)
    rows = []
    for i, T in enumerate(f.index):
        m = month[i]
        if m not in MONTHS:
            continue
        excl = inst | (staked[m] if m >= "2025-10" else ever)
        ref = np.nanmedian(f.loc[T, [c for c in f.columns if c not in excl]].to_numpy(float))
        cands = list(inst) + ([a for a in alts if a in staked[m]] if m >= "2025-10" else [])
        for a in cands:
            if a in f.columns and np.isfinite(f.loc[T, a]):
                rows.append((T, m, a, f.loc[T, a] - ref))
    d = pd.DataFrame(rows, columns=["day", "month", "asset", "offset"])
    return d.groupby(["asset", "month"]).offset.mean().reset_index()


def t2_panel(off, ytab, kraken_tab, fee_col="fee_low", with_alts=True):
    p = off.merge(ytab[["asset", "month", "fee_low", "fee_up", "iss"]], on=["asset", "month"], how="left")
    kt = kraken_tab[["asset", "month", "s_best"]]
    p = p.merge(kt, on=["asset", "month"], how="left")
    alt = ~p.asset.isin(set(ALL_COINS) | {"HYPEUSDT"})
    p.loc[alt, "fee_low"] = 0.0
    p.loc[alt, "fee_up"] = 0.0
    p.loc[alt, "iss"] = p.loc[alt, "s_best"]
    if not with_alts:
        p = p[~alt]
    p = p.dropna(subset=["offset", fee_col, "iss"])
    p["fee"] = p[fee_col]
    return p


def t2_fit(p, null_resid=False, cluster="month"):
    X = np.column_stack([np.ones(len(p)), p.fee.to_numpy(float), p.iss.to_numpy(float)])
    y = p.offset.to_numpy(float)
    if null_resid:                       # power: residuals under no relation (y - mean), no slope estimated
        y0 = y - y.mean()
        bread = np.linalg.pinv(X.T @ X)
        g = p[cluster].to_numpy()
        meat = sum(np.outer(X[g == k].T @ y0[g == k], X[g == k].T @ y0[g == k]) for k in np.unique(g))
        G = np.unique(g).size
        V = bread @ meat @ bread * G / (G - 1)
        se = float(np.sqrt(V[1, 1] + V[2, 2] - 2 * V[1, 2]))
        return {"n": int(len(y)), "clusters": int(G), "se_gap": round(se, 4), "mde80_gap": round(yt.mde80(se), 4),
                "se_fee": round(float(np.sqrt(V[1, 1])), 4), "se_iss": round(float(np.sqrt(V[2, 2])), 4)}
    beta, V, n, G = fy.ols_cluster(X, y, p[cluster].to_numpy())
    d, se, t = fy.slope_gap(beta, V, 1, 2)
    return {"n": n, "clusters": G, "b_fee": round(float(beta[1]), 4), "se_fee": round(float(np.sqrt(V[1, 1])), 4),
            "b_iss": round(float(beta[2]), 4), "se_iss": round(float(np.sqrt(V[2, 2])), 4),
            "gap_fee_minus_iss": round(d, 4), "se_gap": round(se, 4), "t_gap": round(t, 3),
            "intercept": round(float(beta[0]), 4)}


# ---------------------------------------------------------------------------------------------------------- build
def build():
    fund, guards = sa.hl_funding_daily(sa.FROM_MS(START))
    coins = list(ALL_COINS) + ["HYPEUSDT"]
    perp = sa.bars("hyperliquid", coins, sa.FROM_MS(START))
    spot = sa.bars("kraken_spot", list(ALL_COINS), sa.FROM_MS(START))
    frames = {a: sa.coin_days(a, perp, spot, fund, START) for a in ALL_COINS}
    frames = {a: v for a, v in frames.items() if v is not None}
    nob = {a: sa.coin_days(a, perp, None, fund, START) for a in ALL_COINS}      # spot leg = the perp's own move
    frames.update({a + ":nobasis": v for a, v in nob.items() if v is not None})
    close = {a: pd.Series(perp.loc[a].close.to_numpy(), index=pd.to_datetime(perp.loc[a].index, unit="ms"))
             for a in coins if a in perp.index.get_level_values(0)}
    ytab = yields(close)
    ktab = sa.staking_table()
    return fund, guards, frames, ytab, ktab


def power():
    t0 = time.time()
    fund, guards, frames, ytab, ktab = build()
    mlev, gas = sa.max_leverage(), gas_daily()
    out = {"label": "power before the freeze: dispersion only, no mean or slope computed for output",
           "hurdle_bp": sa.HURDLE, "inputs_only": {}}
    for bound in ("low", "up"):
        for uni, cs in (("fee", FEE_COINS), ("all3", ALL_COINS)):
            bk, cd = book(frames, ytab, cs, L_MAIN, MULT_MAIN, bound, mlev, gas)
            s = sa.cstats(bk)
            out[f"T1_{uni}_{bound}_L1_2x"] = dict(sa.se_only(s), mde80_bp_day=round(yt.mde80(s["se"]), 4))
            s26 = sa.cstats(bk, since=Y2026)
            out[f"T1_{uni}_{bound}_L1_2x_2026"] = dict(sa.se_only(s26), mde80_bp_day=round(yt.mde80(s26["se"]), 4))
    for bound in ("low", "up"):
        for uni, cs in (("fee", FEE_COINS), ("all3", ALL_COINS)):
            bk, cd = book(frames, ytab, cs, L_MAIN, MULT_MAIN, bound, mlev, gas, leg=":nobasis")
            s = sa.cstats(bk)
            out[f"T1nb_{uni}_{bound}_L1_2x"] = dict(sa.se_only(s), mde80_bp_day=round(yt.mde80(s["se"]), 4))
            s26 = sa.cstats(bk, since=Y2026)
            out[f"T1nb_{uni}_{bound}_L1_2x_2026"] = dict(sa.se_only(s26), mde80_bp_day=round(yt.mde80(s26["se"]),
                                                                                             4))
    for leg in ("", ":nobasis"):
        bk, _ = book(frames, ytab, FEE_COINS, L_MAIN, MULT_MAIN, "low", mlev, gas, leg=leg)
        out[f"T1_component_se_fee_low_L1_2x{leg}"] = {
            k: round(yt.cluster_stats(bk[k].to_numpy() - bk[k].mean(), bk.month.to_numpy())["se"], 4)
            for k in ("stake", "basis", "funding", "liq_pnl", "event_cost", "hazard", "gas")}
    bk2, cd2 = book(frames, ytab, FEE_COINS, 2.0, MULT_MAIN, "low", mlev, gas)
    s2 = sa.cstats(bk2)
    out["T1_fee_low_L2_2x"] = dict(sa.se_only(s2), mde80_bp_day=round(yt.mde80(s2["se"]), 4))
    out["T1_coin_months"] = int(cd.groupby(["asset", "month"]).ngroups)
    out["T1_guards"] = {a: guards.get(a) for a in ALL_COINS}
    out["T1_max_leverage"] = {a: mlev.get(a) for a in ALL_COINS}
    off = offsets(fund, ktab)
    for fee_col in ("fee_low", "fee_up"):
        for alts in (True, False):
            p = t2_panel(off, ytab, ktab, fee_col, alts)
            out[f"T2_{fee_col}_{'with_alts' if alts else 'instances_only'}"] = t2_fit(p, null_resid=True)
    # yield inputs (N side, not outcomes): coin means of the bounds, for the PREREG's description
    out["inputs_only"]["yield_bp_day_mean"] = ytab.groupby("asset")[["fee_low", "fee_up", "iss"]].mean().round(4)\
        .to_dict("index")
    out["inputs_only"]["yield_months"] = ytab.dropna(subset=["stake_low"]).groupby("asset").size().to_dict()
    out["inputs_only"]["kraken_alt_coin_months_2025_10_on"] = int(len(t2_panel(off, ytab, ktab)) - len(
        t2_panel(off, ytab, ktab, with_alts=False)))
    # second source (no outcome): HL DYDX/GMX/AAVE perp closes vs Kraken spot closes on the book days
    j = []
    for a, df in frames.items():
        if a.endswith(":nobasis"):
            continue
        j.append(((df["perp"] - df["spot"]).abs()).dropna())
    dif = pd.concat(j)
    out["check_hl_perp_vs_kraken_spot_daily_move_abs_bp"] = {"coin_days": int(dif.size),
                                                            "median": round(float(dif.median()), 2),
                                                            "p95": round(float(dif.quantile(0.95)), 2)}
    out["seconds"] = round(time.time() - t0, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    ytab.round(5).to_csv(LANE / "yields_coin_month.csv", index=False)
    print(json.dumps(out, indent=1, default=str))


def run():
    prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the frozen read already ran once")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    t0 = time.time()
    fund, guards, frames, ytab, ktab = build()
    mlev, gas = sa.max_leverage(), gas_daily()
    S = {"hurdle_bp": round(sa.HURDLE, 4), "tbill_bp": sa.TBILL_BP, "cells": {}}
    trials, keep = 0, {}
    for bound in ("low", "up"):
        for uni, cs in (("fee", FEE_COINS), ("all3", ALL_COINS)):
            for L in (1.0, 2.0):
                for mult in (1.0, 2.0, 3.0):
                    bk, cd = book(frames, ytab, cs, L, mult, bound, mlev, gas)
                    key = f"T1_{uni}_{bound}_L{L:g}_{mult:g}x"
                    S["cells"][key] = {"net": sa.cstats(bk), "net_minus_H": sa.cstats(bk, minus=sa.HURDLE),
                                       "net_2026": sa.cstats(bk, since=Y2026),
                                       "net_2026_minus_H": sa.cstats(bk, minus=sa.HURDLE, since=Y2026),
                                       "components": {c: round(float(bk[c].mean()), 4) for c in
                                                      ("stake", "basis", "funding", "liq_pnl", "event_cost",
                                                       "transfer", "hazard", "gas")},
                                       "liquidations": int(cd.liquidated.sum()), "resets": int(cd.rebalanced.sum())}
                    trials += 2
                    keep[key] = (bk, cd)
    c = S["cells"]
    lo, up = "T1_fee_low_L1_2x", "T1_fee_up_L1_2x"
    v = {"i_low_t_vs_H_2x": c[lo]["net_minus_H"]["t"], "ii_low_3x_net": c["T1_fee_low_L1_3x"]["net"]["mean"],
         "iii_low_2026_2x_net": c[lo]["net_2026"]["mean"], "iv_up_t_vs_H_2x": c[up]["net_minus_H"]["t"]}
    passed = v["i_low_t_vs_H_2x"] >= 1.96 and v["ii_low_3x_net"] > sa.HURDLE and v["iii_low_2026_2x_net"] > sa.HURDLE
    failed = v["iv_up_t_vs_H_2x"] <= -1.96
    S["T1"] = dict(v, verdict="PASS" if passed else ("FAIL" if failed else "NULL"),
                   m1265_falsified=bool(c[lo]["net"]["mean"] <= sa.HURDLE or c[lo]["net_minus_H"]["t"] < 1.96))
    # GMX window-rule variant (no 180-day wait before 2026-10-28) and per-coin rows
    bkw, _ = book(frames, ytab, FEE_COINS, L_MAIN, MULT_MAIN, "low", mlev, gas, wait=WAIT_WINDOW_RULE)
    S["cells"]["T1_fee_low_L1_2x_gmx_window_rule"] = {"net": sa.cstats(bkw), "net_minus_H": sa.cstats(bkw,
                                                                                                    minus=sa.HURDLE)}
    trials += 1
    per = []
    for bound in ("low", "up"):
        for a in ALL_COINS:
            bk1, _ = book(frames, ytab, (a,), L_MAIN, MULT_MAIN, bound, mlev, gas)
            s1 = sa.cstats(bk1)
            per.append({"asset": a, "bound": bound, "net": s1["mean"], "se": s1["se"], "t": s1["t"],
                        "net_2026": sa.cstats(bk1, since=Y2026)["mean"],
                        **{k: round(float(bk1[k].mean()), 4) for k in ("stake", "funding", "basis", "event_cost",
                                                                       "hazard", "gas", "liq_pnl")}})
            trials += 1
    S["T1_per_coin_L1_2x"] = per
    bk, cd = keep[lo]
    bk.round(4).to_csv(RES / "t1_book_daily.csv", index=False)
    cm = cd.groupby(["asset", "month"]).agg(net=("net", "mean"), stake=("stake", "mean"), funding=("funding", "mean"),
                                           basis=("basis", "mean"), days=("day", "size")).reset_index()
    cm.round(4).to_csv(RES / "t1_coin_month.csv", index=False)
    S["profile"] = {"fee_low_L1_2x": sa.profile(bk), "fee_low_L1_2x_2026": sa.profile(bk[bk.date >= Y2026])}
    trials += 2
    # T2
    off = offsets(fund, ktab)
    off.round(4).to_csv(RES / "t2_offsets_coin_month.csv", index=False)
    T2 = {}
    for fee_col in ("fee_low", "fee_up"):
        for alts in (True, False):
            p = t2_panel(off, ytab, ktab, fee_col, alts)
            T2[f"{fee_col}_{'with_alts' if alts else 'instances_only'}"] = t2_fit(p)
            trials += 1
    p = t2_panel(off, ytab, ktab, "fee_low", True)
    T2["fee_low_with_alts_coin_clustered"] = t2_fit(p, cluster="asset")
    T2["coin_mean_offset"] = p.groupby("asset").agg(months=("month", "size"), offset=("offset", "mean"),
                                                    fee=("fee", "mean"), iss=("iss", "mean")).round(4)\
        .reset_index().to_dict("records")
    trials += 1 + len(T2["coin_mean_offset"])
    m = T2["fee_low_with_alts"]
    T2["verdict"] = "SUPPORTED" if (m["b_iss"] < 0 and m["t_gap"] >= 2) else "NULL"
    T2["m1264_falsified_line"] = bool(m["t_gap"] < 2)
    S["T2"] = T2
    S["trials"] = trials
    S["inputs"] = {"PREREG.md": sha_file(LANE / "PREREG.md"), "script": sha_file(Path(__file__)),
                   "lab/yieldtri.py": sha_file(ROOT / "lab/yieldtri.py"),
                   "run_x_stakealts.py": sha_file(ROOT / "scripts/run_x_stakealts.py"),
                   **{f.name: sha_file(f) for f in sorted(DATA.glob("*.csv"))}}
    S["seconds"] = round(time.time() - t0, 1)
    (RES / "summary.json").write_text(json.dumps(S, indent=1, default=str) + "\n")
    print(json.dumps({k: S[k] for k in ("T1", "trials")}, indent=1, default=str))
    print(json.dumps({k: v for k, v in S["T2"].items() if k != "coin_mean_offset"}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "run"])
    a = ap.parse_args(argv)
    power() if a.mode == "power" else run()


if __name__ == "__main__":
    main()
