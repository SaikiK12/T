"""R884 x_yieldtri_v1: the yield triangle (hedged staking). Modes:
  power  - before the freeze: dispersion of the planned daily series only (no mean is printed or written);
  run    - once, after the freeze: verifies PREREG.sha256, refuses a second read (results/.read_started).

Data rule: funding and bars filtered hour/day < 2026-10-01 inside pyarrow; LST prices and yields come from
data/yield_tri_20261223, cut before writing (scripts/yieldtri_fetch.py).
Usage: OMP_NUM_THREADS=1 python scripts/run_x_yieldtri.py power|run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import yieldtri as yt  # noqa: E402

LANE = ROOT / "experiments" / "x_yieldtri_v1"
CUT_MS = 1_790_812_800_000                  # 2026-10-01 00:00 UTC
DAY_MS = 86_400_000
FUND = ROOT / "data/allvenue_funding/panel_funding_hourly.parquet"
BARS = ROOT / "data/allvenue_funding/panel_bars_daily.parquet"
YTD = ROOT / "data/yield_tri_20261223"
GAS = ROOT / "data/gas_costs/gas.csv"
ASSET = {"ETH": "ETHUSDT", "SOL": "SOLUSDT", "BTC": "BTCUSDT"}
LSTS = {"ETH": ["WSTETH", "WEETH", "RETH", "CBETH"], "SOL": ["JITOSOL", "JUPSOL", "MSOL"]}
PRIMARY = {"ETH": "WSTETH", "SOL": "JITOSOL"}
OWNER = ["hyperliquid", "kraken", "lighter", "dydx"]
# perp cost per leg-side at 1x, bp of notional moved: fee + 1 bp half-spread/impact on ETH/SOL
PERP_SIDE = {"hyperliquid": 5.5, "kraken": 6.0, "lighter": 1.0, "dydx": 6.0}
OTHER_SIDE = 6.0                             # S3 venues outside the owner set (paper)
LST_SIDE = 8.0                               # USDC -> LST on a DEX: pool fee 5 + slippage 2 + LST hop 1
SPOT_SIDE = 7.0                              # USDC -> ETH/SOL on a DEX (unstaked carry, T2)
KRAKEN_SPOT_SIDE = 40.0 + 1.0                # route B sensitivity: Kraken Pro spot taker 0.40% + DEX wrap hop
STAKE_USD = 10_000.0
TRANSFER_USD = 1.0                           # REBALANCE: 1 USD a transfer (docs/reviews/rebalance_20261223.md:9)
MM = {"ETH": 0.02, "SOL": 0.025}             # HL maintenance = 1/(2 x max leverage 25x / 20x), lab/liquidation.py:35
BAND = 0.4                                   # REBALANCE band s 0.6: reset when 40% of the distance is used
LEVERAGES = (1.0, 2.0, 3.0)
MULTS = (1.0, 2.0, 3.0)
L_MAIN, MULT_MAIN = 2.0, 2.0
HAZ = {                                       # (events a year, mean loss given the event)
    "hyperliquid": (0.0533, 0.4875),         # venue_hazard_c3_20261223.md:70 (Jeffreys) and :113 severity mean
    "lighter": (yt.jeffreys_rate(4, 86.81793327122467), 0.4875),   # scripts/allocate.py:62-63 DEX class
    "dydx": (yt.jeffreys_rate(4, 86.81793327122467), 0.4875),
    "kraken": (yt.jeffreys_rate(0, 51.5), 0.25),                    # ALLOCATOR3 C1 0/51.5, severity [0,0,0,1]
}
LST_HAZ_YR = 12 / 72.78 * 0.032 + 0.0069 * 0.4875   # venue_hazard_c3_20261223.md:71 partial losses + failure
TAX = 0.314                                   # lab/eur_base.py:34
LIVRET_BP = 0.017 / 365 * 1e4                 # scripts/eur_base.py:50, tax-free
HURDLE = yt.pretax_hurdle_bp(LIVRET_BP, TAX)  # gross bp/day of capital matching the Livret A after the flat tax
TBILL_BP = 1.13
DECAY_FROM = pd.Timestamp("2025-01-01")
CARRY_KHL = {"is_effect": 6.65, "fwd_mean": 3.457, "source": "research/allocator/population.csv:2"}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------------------- data
def load_funding():
    t = pq.read_table(FUND, columns=["asset", "venue", "symbol", "hour", "rate_per_hour"],
                      filters=[("asset", "in", list(ASSET.values())), ("hour", "<", CUT_MS)]).to_pandas()
    t = t[~t.symbol.str.contains(":")]
    t["day"] = t.hour // DAY_MS * DAY_MS
    d = t.groupby(["asset", "venue", "day"]).rate_per_hour.agg(["mean", "count"]).reset_index()
    d["f"] = np.where(d["count"] >= 20, d["mean"] * 24.0 * 1e4, np.nan)
    return {(a, v): g.set_index("day").f for (a, v), g in d.groupby(["asset", "venue"])}


def load_bars():
    b = pq.read_table(BARS, columns=["asset", "venue", "symbol", "day", "open", "high", "close", "kind"],
                      filters=[("asset", "in", list(ASSET.values())), ("day", "<", CUT_MS)]).to_pandas()
    b = b[((b.kind == "perp") | (b.venue == "binance_spot")) & ~b.symbol.str.contains(":")]
    return {(a, v): g.set_index("day")[["open", "high", "close"]].sort_index() for (a, v), g in
            b.groupby(["asset", "venue"])}


def load_prices():
    p = pd.read_parquet(YTD / "prices.parquet")
    p = p[p.date < pd.Timestamp("2026-10-01")]
    w = p.pivot_table(index="date", columns="symbol", values="price")
    w.index = (w.index.values.astype("datetime64[ms]").astype(np.int64))
    return w


def coin_frame(coin, lst, prices, fund, bars, venues):
    """Daily rows (day T in ms) with the LST leg, spot move and per-venue perp move, high, funding."""
    s = prices[coin]
    r = prices[lst] / s if lst else s * 0 + 1.0
    nxt = lambda z: z.shift(-1)
    idx = prices.index[(prices.index + DAY_MS).isin(prices.index)]
    df = pd.DataFrame(index=idx)
    df["stake"] = (np.log(nxt(r) / r) * 1e4).reindex(idx)
    # spot leg: Binance spot 00:00 UTC open-to-close (same stamps as the perp bars); coingecko points sit near
    # midnight on either side (median 7 bp, p95 49 bp from Binance's open: power.json), so they set only the ratio
    sp = bars[(ASSET[coin], "binance_spot")]
    df["spot"] = (np.log(sp.close / sp.open) * 1e4).reindex(idx)
    for v in venues:
        if v == "binance_spot":
            continue
        b = bars.get((ASSET[coin], v))
        f = fund.get((ASSET[coin], v))
        if b is None or f is None:
            continue
        df[f"perp_{v}"] = (np.log(b.close / b.open) * 1e4).reindex(idx)
        df[f"xc_{v}"] = (b.close / b.open - 1.0).reindex(idx)
        df[f"xh_{v}"] = (b.high / b.open - 1.0).reindex(idx)
        df[f"f_{v}"] = f.reindex(idx)
        tr = f.reindex(pd.RangeIndex(int(f.index.min()), int(f.index.max()) + DAY_MS, DAY_MS))
        roll = tr.rolling(14, min_periods=12).mean().shift(1)
        df[f"f14_{v}"] = roll.reindex(idx)
    return df


def gas_usd_tx():
    g = pd.read_csv(GAS, parse_dates=["date"])
    g = g[g.date < "2026-10-01"]
    return {"arbitrum": float(g[g.chain == "arbitrum"].median_usd.median()),
            "ethereum": float(g[g.chain == "ethereum"].median_usd.median()), "solana": 0.01}


# ---------------------------------------------------------------------------------------------------------- books
def side(v):
    return PERP_SIDE.get(v, OTHER_SIDE)


def simulate(df, coin, venues, L=L_MAIN, mult=MULT_MAIN, fixed=None, path=None, staked=True, hazards=True,
             long_side=None, gas_bp_rt=0.0):
    """S1 replay: one row per day with gross, costs, hazards and net, bp of capital. fixed: a venue; path: a list of
    venues per day (T2 uses S1's path); else the dynamic R275-style rule over `venues`."""
    n = yt.notional_share(L)
    xl = yt.short_liq_move(L, MM[coin])
    lside = (LST_SIDE if staked else SPOT_SIDE) if long_side is None else long_side
    tr_cap = (TRANSFER_USD + 0.0) / STAKE_USD * 1e4
    cur, x, out = None, 0.0, []
    for i, (T, row) in enumerate(df.iterrows()):
        if not np.isfinite(row["stake"]) or not np.isfinite(row["spot"]):
            continue
        avail = {v: row.get(f"f14_{v}", np.nan) for v in venues
                 if np.isfinite(row.get(f"f_{v}", np.nan)) and np.isfinite(row.get(f"perp_{v}", np.nan))}
        if path is not None:
            new = path.get(T)
            if new is None or new not in avail:
                continue
            switched = cur is not None and new != cur
        else:
            cand = {fixed: avail[fixed]} if fixed is not None and fixed in avail else (
                {} if fixed is not None else avail)
            if not cand:
                continue
            if cur is not None and cur not in cand:
                cand_cost = {v: 0.0 for v in cand}
            else:
                cand_cost = {v: ((side(cur) + side(v)) * mult + tr_cap * mult / n) if cur else 0.0 for v in cand}
            if cur is None:
                ok = {v: c for v, c in cand.items() if np.isfinite(c)}
                if not ok:
                    continue
                new = max(sorted(ok), key=lambda v: ok[v])
                switched = False
            else:
                new, switched = yt.choose_venue(cand, cur, cand_cost)
        cost = 0.0
        nt = n * (1.0 + x)
        if switched:
            cost += nt * (side(cur) + side(new)) * mult + tr_cap * mult
        cur = new
        stake = row["stake"] if staked else 0.0
        basis = row["spot"] - row[f"perp_{cur}"]
        fund = row[f"f_{cur}"]
        gross = nt * (stake + basis + fund)
        hi = (1.0 + x) * (1.0 + row[f"xh_{cur}"]) - 1.0
        cl = (1.0 + x) * (1.0 + row[f"xc_{cur}"]) - 1.0
        liq = reb = False
        extra = 0.0
        if hi >= xl:
            liq = True
            extra += n * (cl - xl) * 1e4                       # unhedged LST from the liquidation to the close
            extra -= n * (1.0 + xl) * (MM[coin] * 1e4 + side(cur) * mult)   # maintenance lost + liquidation fill
            cost += (lside * n * (1.0 / L + max(cl, 0.0)) + side(cur) * n) * mult + tr_cap * mult   # re-entry
            x = 0.0
        elif abs(cl) >= BAND * xl:
            reb = True
            cost += (lside + side(cur)) * n * abs(cl) * mult + tr_cap * mult
            x = 0.0
        else:
            x = cl
        amort = (2 * lside + 2 * side(cur)) * n * mult / 365.0 + gas_bp_rt * mult / 365.0
        haz = 0.0
        if hazards:
            rate, sev = HAZ.get(cur, (0.0, 0.0))
            haz = yt.hazard_bp_day(rate, sev, n / L) + (yt.hazard_bp_day(LST_HAZ_YR, 1.0, n) if staked else 0.0)
        net = gross + extra - cost - amort - haz
        out.append((T, cur, stake * nt, basis * nt, fund * nt, gross, extra, cost, amort, haz, net, nt, switched,
                    reb, liq))
    cols = ["day", "venue", "stake", "basis", "funding", "gross", "liq_pnl", "event_cost", "amort", "hazard", "net",
            "n_t", "switched", "rebalanced", "liquidated"]
    r = pd.DataFrame(out, columns=cols)
    r["date"] = pd.to_datetime(r.day, unit="ms")
    r["month"] = r.date.dt.strftime("%Y-%m")
    return r


def simulate_s2(df, coin="ETH", mult=MULT_MAIN, ltv=0.70, venue="lighter", hazards=True, gas_bp_rt=0.0):
    """S2: weETH posted on Lighter at LTV 70%, same-size ETH short, 0 fees; K = N; liquidation at a rally of
    (ltv - mm)/(1 - ltv + mm) from entry (never rebalanced)."""
    xl = yt.collateral_liq_move(ltv, MM[coin])
    x, out = 0.0, []
    for T, row in df.iterrows():
        need = [row.get(k, np.nan) for k in ("stake", "spot", f"perp_{venue}", f"f_{venue}")]
        if not all(np.isfinite(need)):
            continue
        hi = (1.0 + x) * (1.0 + row[f"xh_{venue}"]) - 1.0
        cl = (1.0 + x) * (1.0 + row[f"xc_{venue}"]) - 1.0
        liq = hi >= xl
        gross = row["stake"] + row["spot"] - row[f"perp_{venue}"] + row[f"f_{venue}"]
        extra = -(1.0 + xl) * MM[coin] * 1e4 if liq else 0.0
        x = 0.0 if liq else cl
        amort = (2 * LST_SIDE + 2 * side(venue)) * mult / 365.0 + gas_bp_rt * mult / 365.0
        haz = 0.0
        if hazards:
            rate, sev = HAZ[venue]
            haz = yt.hazard_bp_day(rate, sev, 1.0) + yt.hazard_bp_day(LST_HAZ_YR, 1.0, 1.0)
        out.append((T, row["stake"], row["spot"] - row[f"perp_{venue}"], row[f"f_{venue}"], gross, extra, amort, haz,
                    gross + extra - amort - haz, liq))
    r = pd.DataFrame(out, columns=["day", "stake", "basis", "funding", "gross", "liq_pnl", "amort", "hazard", "net",
                                   "liquidated"])
    r["date"] = pd.to_datetime(r.day, unit="ms")
    r["month"] = r.date.dt.strftime("%Y-%m")
    return r


def book(a, b):
    """50/50 ETH-SOL book on common days."""
    m = a.set_index("day")[["net"]].join(b.set_index("day")[["net"]], how="inner", lsuffix="_e", rsuffix="_s")
    m["net"] = 0.5 * (m.net_e + m.net_s)
    m["date"] = pd.to_datetime(m.index, unit="ms")
    m["month"] = m.date.dt.strftime("%Y-%m")
    return m.reset_index()


def stats(r, col="net", minus=0.0, since=None):
    z = r if since is None else r[r.date >= since]
    s = yt.cluster_stats(z[col].to_numpy() - minus, z.month.to_numpy())
    s["first"] = str(z.date.min().date()) if len(z) else None
    s["last"] = str(z.date.max().date()) if len(z) else None
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}


def se_only(s):
    return {k: v for k, v in s.items() if k not in ("mean", "t")}


# ---------------------------------------------------------------------------------------------------------- profile
def profile(r, col="net", draws=20000, seed=884):
    m = r.groupby("month")[col].sum()
    rng = np.random.default_rng(seed)
    yr = rng.choice(m.to_numpy(), size=(draws, 12), replace=True).sum(axis=1) / 1e4       # fraction of capital
    after = np.where(yr > 0, yr * (1 - TAX), yr)
    return {"months": int(m.size), "month_mean_bp": round(float(m.mean()), 2),
            "month_skew": round(float(pd.Series(m).skew()), 3), "worst_month_bp": round(float(m.min()), 1),
            "worst_month": str(m.idxmin()), "best_month_bp": round(float(m.max()), 1),
            "year_after_tax_p05_pct": round(float(np.percentile(after, 5) * 100), 3),
            "p_beat_livret_a": round(float((after > 0.017).mean()), 4),
            "p_loss_year": round(float((after < 0).mean()), 4)}


def depeg_episodes(prices, lst, coin, thr=0.005):
    r = (prices[lst] / prices[coin]).dropna()
    peak = r.rolling(30, min_periods=1).max()
    dd = r / peak - 1.0
    ep, on = [], None
    for t, v in dd.items():
        if v < -thr and on is None:
            on = [t, t, v]
        elif v < -thr:
            on[1], on[2] = t, min(on[2], v)
        elif on is not None:
            ep.append(on)
            on = None
    if on is not None:
        ep.append(on)
    f = lambda t: str(pd.to_datetime(t, unit="ms").date())
    return [{"start": f(a), "end": f(b), "min_pct": round(c * 100, 2)} for a, b, c in ep]


# ---------------------------------------------------------------------------------------------------------- modes
def build(prices, fund, bars, all_venues):
    frames = {}
    for coin in ("ETH", "SOL"):
        for lst in LSTS[coin]:
            frames[(coin, lst)] = coin_frame(coin, lst, prices, fund, bars, all_venues)
    return frames


def power():
    t0 = time.time()
    prices, fund, bars = load_prices(), load_funding(), load_bars()
    allv = sorted({v for (a, v) in fund if a in (ASSET["ETH"], ASSET["SOL"])} - {"binance_spot"})
    frames = build(prices, fund, bars, allv)
    g = gas_usd_tx()
    out = {"label": "power before the freeze: dispersion only, no mean computed for output", "hurdle_bp": HURDLE}
    res = {}
    for coin in ("ETH", "SOL"):
        df = frames[(coin, PRIMARY[coin])]
        res[coin] = simulate(df, coin, OWNER, L=L_MAIN, mult=1.0, fixed="hyperliquid", hazards=False)
    b = book(res["ETH"], res["SOL"])
    out["T1_book_hl_fixed_1x"] = se_only(stats(b))
    out["T1_book_decay_2025_01"] = se_only(stats(b, since=DECAY_FROM))
    for coin in ("ETH", "SOL"):
        out[f"T1_{coin}"] = se_only(stats(res[coin]))
        out[f"T2_{coin}_stake_leg"] = se_only(stats(res[coin], col="stake"))
    dyn = {c: simulate(frames[(c, PRIMARY[c])], c, OWNER, mult=2.0, hazards=False) for c in ("ETH", "SOL")}
    for c in ("ETH", "SOL"):
        hl = simulate(frames[(c, PRIMARY[c])], c, OWNER, mult=2.0, fixed="hyperliquid", hazards=False)
        d = dyn[c].set_index("day")[["net"]].join(hl.set_index("day")[["net"]], rsuffix="_hl", how="inner")
        d["diff"] = d.net - d.net_hl
        d["month"] = pd.to_datetime(d.index, unit="ms").strftime("%Y-%m")
        d["date"] = pd.to_datetime(d.index, unit="ms")
        out[f"T3_{c}_dyn_minus_hl"] = se_only(stats(d.reset_index(), col="diff"))
    s2 = simulate_s2(frames[("ETH", "WEETH")], mult=1.0, hazards=False)
    out["T4_S2_lighter_weeth"] = se_only(stats(s2))
    for k, v in list(out.items()):
        if isinstance(v, dict) and "se" in v:
            v["mde80_bp_day"] = round(yt.mde80(v["se"]), 4)
    # second source on prices (data check): coingecko vs Binance spot daily open, same UTC midnight
    bs = pq.read_table(BARS, columns=["asset", "venue", "day", "open"],
                       filters=[("venue", "=", "binance_spot"), ("asset", "in", ["ETHUSDT", "SOLUSDT"]),
                                ("day", "<", CUT_MS)]).to_pandas()
    chk = {}
    for coin in ("ETH", "SOL"):
        o = bs[bs.asset == ASSET[coin]].set_index("day").open
        j = pd.concat([prices[coin], o], axis=1, join="inner").dropna()
        d = np.abs(np.log(j.iloc[:, 0] / j.iloc[:, 1])) * 1e4
        chk[coin] = {"days": int(len(d)), "median_abs_bp": round(float(d.median()), 2),
                     "p95_abs_bp": round(float(d.quantile(0.95)), 2), "max_abs_bp": round(float(d.max()), 1)}
    out["second_source_prices_vs_binance_spot_open"] = chk
    out["gas_usd_per_tx_median"] = g
    out["sample_days"] = {c: {"first": str(res[c].date.min().date()), "last": str(res[c].date.max().date()),
                              "days": int(len(res[c]))} for c in res}
    out["venue_days_owner"] = {c: {v: int(frames[(c, PRIMARY[c])][f"f_{v}"].notna().sum()) for v in OWNER
                                   if f"f_{v}" in frames[(c, PRIMARY[c])]} for c in ("ETH", "SOL")}
    out["seconds"] = round(time.time() - t0, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def run():
    pre = LANE / "PREREG.md"
    digest = prereg.verify(pre)
    res_dir = LANE / "results"
    res_dir.mkdir(exist_ok=True)
    flag = res_dir / ".read_started"
    if flag.exists():
        raise SystemExit("read already started: refusing a second read")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    t0 = time.time()
    prices, fund, bars = load_prices(), load_funding(), load_bars()
    allv = sorted({v for (a, v) in fund if a in (ASSET["ETH"], ASSET["SOL"])} - {"binance_spot"})
    frames = build(prices, fund, bars, allv)
    g = gas_usd_tx()
    gas_eth = 4 * g["arbitrum"] / STAKE_USD * 1e4      # 2 tx a side, round trip, bp of capital
    gas_sol = 4 * g["solana"] / STAKE_USD * 1e4
    gas = {"ETH": gas_eth, "SOL": gas_sol}
    rep = {"prereg_sha256": digest, "runner_sha256": sha_file(Path(__file__)),
           "lab_yieldtri_sha256": sha_file(ROOT / "lab/yieldtri.py"),
           "data_manifest_sha256": sha_file(YTD / "manifest.json"), "hurdle_pretax_bp": round(HURDLE, 4),
           "livret_a_bp": round(LIVRET_BP, 4), "tbill_bp": TBILL_BP, "carry_khl": CARRY_KHL}
    trials = 0
    cells = []
    S1 = {}
    for coin in ("ETH", "SOL"):
        for lst in LSTS[coin]:
            for L in LEVERAGES:
                for mult in MULTS:
                    r = simulate(frames[(coin, lst)], coin, OWNER, L=L, mult=mult, gas_bp_rt=gas[coin])
                    S1[(coin, lst, L, mult)] = r
                    trials += 1
                    s = stats(r)
                    cells.append({"structure": "S1_dynamic_owner", "coin": coin, "lst": lst, "L": L, "mult": mult,
                                  **s, "switches": int(r.switched.sum()), "rebalances": int(r.rebalanced.sum()),
                                  "liquidations": int(r.liquidated.sum()),
                                  "venue_share": r.venue.value_counts(normalize=True).round(3).to_dict()})
    # T1
    T1 = {}
    for mult in MULTS:
        b = book(S1[("ETH", "WSTETH", L_MAIN, mult)], S1[("SOL", "JITOSOL", L_MAIN, mult)])
        T1[f"book_{int(mult)}x"] = {"full": stats(b), "vs_hurdle": stats(b, minus=HURDLE),
                                    "decay_2025_01": stats(b, since=DECAY_FROM),
                                    "decay_vs_hurdle": stats(b, minus=HURDLE, since=DECAY_FROM),
                                    "vs_tbill": stats(b, minus=TBILL_BP)}
        if mult == MULT_MAIN:
            b.to_csv(res_dir / "t1_book_daily.csv", index=False)
            book_main = b
    for coin in ("ETH", "SOL"):
        r = S1[(coin, PRIMARY[coin], L_MAIN, MULT_MAIN)]
        T1[coin] = {"full": stats(r), "decay_2025_01": stats(r, since=DECAY_FROM),
                    "components_bp_cap_day": {c: round(float(r[c].mean()), 4) for c in
                                              ("stake", "basis", "funding", "gross", "liq_pnl", "event_cost",
                                               "amort", "hazard", "net")},
                    "by_year": {str(y): round(float(z.net.mean()), 3) for y, z in r.groupby(r.date.dt.year)}}
        r.to_csv(res_dir / f"s1_{coin.lower()}_daily.csv", index=False)
    m = T1[f"book_{int(MULT_MAIN)}x"]
    c1 = m["vs_hurdle"]["t"] >= 1.96
    c2 = all(T1[c]["full"]["mean"] > HURDLE for c in ("ETH", "SOL"))
    c3 = m["decay_2025_01"]["mean"] > HURDLE
    c4 = T1["book_3x"]["full"]["mean"] > HURDLE
    fail = m["vs_hurdle"]["t"] <= -1.96
    T1["conditions"] = {"i_t_ge_1.96": bool(c1), "ii_each_coin_above": bool(c2), "iii_decay_above": bool(c3),
                        "iv_3x_above": bool(c4)}
    T1["verdict"] = "PASS" if (c1 and c2 and c3 and c4) else ("PARTIAL" if c1 else ("FAIL" if fail else "NULL"))
    T1["after_tax_bp_day_2x"] = round(m["full"]["mean"] * (1 - TAX), 4) if m["full"]["mean"] > 0 else \
        round(m["full"]["mean"], 4)
    rep["T1"] = T1
    # T2: staking increment on S1's path, and pass-through vs BTC funding
    T2 = {}
    for coin in ("ETH", "SOL"):
        r = S1[(coin, PRIMARY[coin], L_MAIN, MULT_MAIN)]
        path = dict(zip(r.day, r.venue))
        u = simulate(frames[(coin, PRIMARY[coin])], coin, OWNER, path=path, staked=False, gas_bp_rt=gas[coin])
        trials += 1
        d = r.set_index("day")[["net"]].join(u.set_index("day")[["net"]], rsuffix="_u", how="inner")
        d["inc"] = d.net - d.net_u
        d["date"] = pd.to_datetime(d.index, unit="ms")
        d["month"] = d.date.dt.strftime("%Y-%m")
        T2[coin] = {"increment": stats(d.reset_index(), col="inc"), "unstaked": stats(u)}
        # pass-through: f_c - f_BTC on HL, same days, vs the realised staking leg (per notional)
        fb = fund.get((ASSET["BTC"], "hyperliquid"))
        df = frames[(coin, PRIMARY[coin])]
        z = pd.DataFrame({"fc": df["f_hyperliquid"], "fb": fb.reindex(df.index), "y": df["stake"]}).dropna()
        z = z[z.index >= r.day.min()]
        z["gap"] = z.fc - z.fb
        z["month"] = pd.to_datetime(z.index, unit="ms").strftime("%Y-%m")
        gs = yt.cluster_stats(z.gap.to_numpy(), z.month.to_numpy())
        T2[coin]["hl_gap_vs_btc"] = {k: round(v, 4) if isinstance(v, float) else v for k, v in gs.items()}
        T2[coin]["stake_leg_mean_bp_notional"] = round(float(z.y.mean()), 4)
        T2[coin]["pass_through"] = round(1.0 + gs["mean"] / float(z.y.mean()), 3)
        T2[coin]["_daily"] = d.reset_index()[["day", "inc"]].rename(columns={"inc": "net"})
    t2b = book(T2["ETH"].pop("_daily"), T2["SOL"].pop("_daily"))
    T2["book_increment"] = stats(t2b)
    rep["T2"] = T2
    # T3: dynamic vs fixed Hyperliquid
    T3 = {}
    for coin in ("ETH", "SOL"):
        r = S1[(coin, PRIMARY[coin], L_MAIN, MULT_MAIN)]
        hl = simulate(frames[(coin, PRIMARY[coin])], coin, OWNER, fixed="hyperliquid", gas_bp_rt=gas[coin])
        trials += 1
        d = r.set_index("day")[["net"]].join(hl.set_index("day")[["net"]], rsuffix="_hl", how="inner")
        d["diff"] = d.net - d.net_hl
        d["date"] = pd.to_datetime(d.index, unit="ms")
        d["month"] = d.date.dt.strftime("%Y-%m")
        T3.setdefault("_daily", {})[coin] = d.reset_index()[["day", "diff"]].rename(columns={"diff": "net"})
        T3[coin] = {"dyn_minus_hl": stats(d.reset_index(), col="diff"), "hl_fixed": stats(hl),
                    "switches": int(r.switched.sum()), "venue_share": r.venue.value_counts(normalize=True)
                    .round(3).to_dict()}
        if coin == "ETH":
            hl_eth = hl
        else:
            hl_sol = hl
    bt = book(hl_eth, hl_sol)
    T3["book_hl_fixed"] = stats(bt)
    dd = T3.pop("_daily")
    T3["book_dyn_minus_hl"] = stats(book(dd["ETH"], dd["SOL"]))
    rep["T3"] = T3
    # Holm over T2 and T3 (one-sided): the larger t needs 2.2414 (p 1.25%), then the other 1.96
    ts = {"T2": T2["book_increment"]["t"], "T3": T3["book_dyn_minus_hl"]["t"]}
    hi_k = max(ts, key=lambda k: ts[k])
    lo_k = "T3" if hi_k == "T2" else "T2"
    first = ts[hi_k] >= 2.2414
    verdict = {hi_k: "PASS" if first else ("FAIL" if ts[hi_k] <= -1.96 else "NULL"),
               lo_k: "PASS" if (first and ts[lo_k] >= 1.96) else ("FAIL" if ts[lo_k] <= -1.96 else "NULL")}
    T2["verdict"], T3["verdict"] = verdict["T2"], verdict["T3"]
    # T4: S2 weETH on Lighter
    T4 = {}
    for mult in MULTS:
        s2 = simulate_s2(frames[("ETH", "WEETH")], mult=mult, gas_bp_rt=4 * g["ethereum"] / STAKE_USD * 1e4)
        trials += 1
        T4[f"{int(mult)}x"] = {"full": stats(s2), "vs_hurdle": stats(s2, minus=HURDLE),
                               "liquidations": int(s2.liquidated.sum()),
                               "components": {c: round(float(s2[c].mean()), 4) for c in
                                              ("stake", "basis", "funding", "gross", "amort", "hazard", "net")}}
        if mult == MULT_MAIN:
            s2.to_csv(res_dir / "s2_lighter_weeth_daily.csv", index=False)
            s2_main = s2
    T4["x_liq"] = round(yt.collateral_liq_move(0.70, MM["ETH"]), 4)
    rep["T4"] = T4
    # S3: every venue in the panel, paper only (fixed venue, primary LST, L 2, 2x costs, no hazards)
    S3 = {}
    for coin in ("ETH", "SOL"):
        df = frames[(coin, PRIMARY[coin])]
        vs = [v for v in allv if f"f_{v}" in df]
        S3[coin] = {}
        for v in vs:
            r = simulate(df, coin, vs, fixed=v, hazards=False, gas_bp_rt=gas[coin])
            trials += 1
            if len(r) > 30:
                S3[coin][v] = stats(r)
        r = simulate(df, coin, vs, hazards=False, gas_bp_rt=gas[coin])
        trials += 1
        S3[coin]["dynamic_all"] = stats(r)
        S3[coin]["dynamic_all_venue_share"] = r.venue.value_counts(normalize=True).round(3).to_dict()
        if coin == "ETH":
            s3_eth = r
        else:
            s3_sol = r
    rep["S3"] = S3
    # route B: Kraken Pro spot for the long leg (sensitivity)
    rb = {c: stats(simulate(frames[(c, PRIMARY[c])], c, OWNER, long_side=KRAKEN_SPOT_SIDE, gas_bp_rt=gas[c]))
          for c in ("ETH", "SOL")}
    trials += 2
    rep["route_b_kraken_spot"] = rb
    # profiles
    s3b = book(s3_eth, s3_sol)
    rep["profile"] = {"S1_T1_book_2x": profile(book_main), "S1_hl_fixed_book_2x": profile(bt),
                      "S2_lighter_weeth_2x": profile(s2_main), "S3_dynamic_all_book_2x": profile(s3b)}
    rep["depeg_episodes"] = {lst: depeg_episodes(prices, lst, c) for c in ("ETH", "SOL") for lst in LSTS[c]}
    rep["depeg_episodes"]["STETH"] = depeg_episodes(prices, "STETH", "ETH")
    # second source: realised staking leg vs DefiLlama apyBase over the same days
    y = pd.read_parquet(YTD / "yields.parquet")
    yc = {}
    for c in ("ETH", "SOL"):
        for lst in LSTS[c]:
            r = S1[(c, lst, L_MAIN, MULT_MAIN)]
            dd = pd.to_datetime(r.day, unit="ms")
            yy = y[y.symbol == lst].set_index("date").apyBase.reindex(dd).dropna()
            stake_notional = (r.stake / r.n_t).mean()
            yc[lst] = {"ratio_drift_pct_yr": round(float(stake_notional) * 365 / 100, 3),
                       "defillama_apybase_pct_yr": round(float(yy.mean()), 3) if len(yy) else None,
                       "days": int(len(r)), "apy_days": int(len(yy))}
    rep["second_source_yield"] = yc
    rep["cells"] = cells
    rep["trials"] = trials
    rep["seconds"] = round(time.time() - t0, 1)
    rep["run_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (res_dir / "summary.json").write_text(json.dumps(rep, indent=1, default=str))
    pd.DataFrame(cells).to_csv(res_dir / "cells.csv", index=False)
    print(json.dumps({k: rep[k] for k in ("T1", "T2", "T3", "T4", "trials")}, indent=1, default=str)[:20000])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "run"])
    a = ap.parse_args(argv)
    power() if a.mode == "power" else run()


if __name__ == "__main__":
    main()
