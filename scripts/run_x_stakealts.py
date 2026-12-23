"""R872-R874 x_stakealts_v1: hedged staking on higher-yield coins (STAKEALTS). Modes:
  power - before the freeze: dispersion of the planned series only (no mean is printed or written);
  run   - once, after the freeze: verifies PREREG.sha256, refuses a second read (results/.read_started).

S-A (M1210): coin bought on Kraken spot and staked in Kraken Earn (flexible decides, bonded is a variant), short the
same coin's perp on Hyperliquid. S-B (M1209): HYPE bought on Hyperliquid spot and staked natively (7-day unstaking
queue), short the HYPE perp on Hyperliquid. Formulas: lab/yieldtri.py (R884 functions + the STAKEALTS additions).
Data rule: funding and bars filtered hour/day < 2026-10-01 inside pyarrow; Kraken staking rates from
data/stake_hedge_20261223 (Wayback snapshots before 2026-10-01); static facts in experiments/x_stakealts_v1/static.
Usage: OMP_NUM_THREADS=1 python scripts/run_x_stakealts.py power|run
"""
from __future__ import annotations

import argparse
import hashlib
import json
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
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "x_stakealts_v1"
RES = LANE / "results"
CUT_MS = 1_790_812_800_000                  # 2026-10-01 00:00 UTC
DAY_MS = 86_400_000
FUND = ROOT / "data/allvenue_funding/panel_funding_hourly.parquet"
BARS = ROOT / "data/allvenue_funding/panel_bars_daily.parquet"
STK = ROOT / "data/stake_hedge_20261223"
KHYPE = STK / "defillama/chart_9f25a954-db87-4bb2-a8b2-4be0b843a44c.json"
META = LANE / "static/hl_meta.json"
TRANSFERS = ROOT / "research/allocator/transfer_costs.json"
MONTHS = [f"{y}-{m:02d}" for y, m in [(2025, 10), (2025, 11), (2025, 12)] + [(2026, k) for k in range(1, 10)]]
A_START = pd.Timestamp("2025-10-01")
B_START = pd.Timestamp("2025-01-01")
Y2026 = pd.Timestamp("2026-01-01")
FROM_MS = lambda ts: int(ts.value // 1_000_000)  # noqa: E731

# costs at 1x, bp of notional per side (multiplied by 1/2/3; 2x decides)
KRAKEN_SPOT_SIDE = 40.0     # Kraken Pro spot Tier 1 maker 0.40% (Tier 1 taker 0.80% = the 2x row), static_facts.json
KRAKEN_STABLE_SIDE = 20.0   # Kraken Pro stablecoin/FX pair Tier 1 0.20% (EUR -> USDC for the Hyperliquid margin)
HL_PERP_SIDE = 7.6          # measured Hyperliquid cost per leg-side of the carry (R510; UNIT_RULES section 5)
HL_SPOT_SIDE = 4.0          # Hyperliquid spot base-tier maker 0.040% (fees page, static_facts.json)
LST_DEX_SIDE = 8.0          # kHYPE variant: HYPE -> kHYPE on a DEX (R884's LST_SIDE)
STAKE_EUR = 10_000          # transfer-cost row (REBALANCE band rule, transfer_costs.json)
BAND = 0.4                  # REBALANCE band s 0.6: reset when 40% of the distance to liquidation is used
LEVERAGES = (1.0, 2.0)
MULTS = (1.0, 2.0, 3.0)
L_MAIN, MULT_MAIN = 1.0, 2.0               # power.json: L 1 has the smaller MDE80 for T1 and T2
HAZ_HL = (0.0533, 0.4875)                       # C3 Jeffreys rate and severity (venue_hazard_c3_20261223.md:70,:113)
HAZ_KRAKEN = (yt.jeffreys_rate(0, 51.5), 0.25)  # C1 0 events in 51.5 venue-years, severity 0.25 (ALLOCATOR3)
SLASH_YR = 0.001            # slashing allowance on Kraken-staked notional, 0.10%/yr (assumption, no source)
LST_HAZ_YR = 12 / 72.78 * 0.032 + 0.0069 * 0.4875   # kHYPE variant only (R884's LST hazard)
TAX = 0.314
LIVRET_BP = 0.017 / 365 * 1e4
HURDLE = yt.pretax_hurdle_bp(LIVRET_BP, TAX)    # 0.679 bp/day of capital
TBILL_BP = 1.13
HYPE_NATIVE_PCT = 2.37      # docs: ~2.37%/yr at 400M HYPE staked (static_facts.json, hl_staking sha256)
HYPE_UNSTAKE_DAYS = 7.0
NW_LAG = 14
MAJORS = {"BTCUSDT", "ETHUSDT", "SOLUSDT"}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------------------- data
def staking_table():
    """Kraken's posted rate per coin and month 2025-10..2026-09 (STAKEHEDGE's rule, scripts/run_x_stakehedge.py:119:
    mid of low/high, 'staking' type, staking_only/v2_all queries; a coin missing in month m but listed in m-1 and m+1
    carries m-1's rates). Adds the bonded lockup in days."""
    s = pd.read_csv(STK / "staking_snapshots.csv")
    s = s[(s["staking_type"] == "staking") & s["query"].isin(["staking_only", "v2_all"])].copy()
    s["month"] = s["date"].str[:7]
    s["flex"] = (s["flex_low"] + s["flex_high"]) / 2
    s["bond"] = (s["bonded_low"] + s["bonded_high"]) / 2
    s["lock_d"] = s["bonded_lockup_s"] / 86400.0
    s = s.groupby(["shortcode", "month"]).agg(flex=("flex", "max"), bond=("bond", "max"), lock_d=("lock_d", "max"),
                                             country=("country", "first")).reset_index()
    s = s[s["month"].isin(MONTHS)]
    rows = []
    for code, g in s.groupby("shortcode"):
        g = g.set_index("month")
        for i, m in enumerate(MONTHS):
            src, filled = (m, False) if m in g.index else (None, False)
            if src is None and 0 < i < len(MONTHS) - 1 and MONTHS[i - 1] in g.index and MONTHS[i + 1] in g.index:
                src, filled = MONTHS[i - 1], True
            if src is None:
                continue
            r = g.loc[src]
            rows.append({"asset": code + "USDT", "month": m, "flex_pct": r["flex"], "bond_pct": r["bond"],
                         "lock_d": r["lock_d"], "country": r["country"], "filled": filled})
    t = pd.DataFrame(rows)
    t["s_flex"] = t["flex_pct"].map(lambda v: yt.apr_pct_bp_day(v) if np.isfinite(v) else np.nan)
    t["s_bond"] = t["bond_pct"].map(lambda v: yt.apr_pct_bp_day(v) if np.isfinite(v) else np.nan)
    t["s_best"] = t[["s_flex", "s_bond"]].max(axis=1)
    return t


def hl_funding_daily(from_ms, assets=None):
    filt = [("venue", "==", "hyperliquid"), ("hour", ">=", from_ms), ("hour", "<", CUT_MS)]
    if assets is not None:
        filt.append(("asset", "in", sorted(assets)))
    t = pq.read_table(FUND, columns=["asset", "symbol", "hour", "rate_per_hour", "guard"], filters=filt).to_pandas()
    t = t[~t.symbol.str.contains(":")]
    t["day"] = t.hour // DAY_MS * DAY_MS
    d = t.groupby(["asset", "day"]).rate_per_hour.agg(["mean", "count"]).reset_index()
    d["f"] = np.where(d["count"] >= 20, d["mean"] * 24.0 * 1e4, np.nan)
    guards = t.groupby("asset").guard.agg(lambda g: ",".join(sorted(set(g)))).to_dict()
    return d.pivot(index="day", columns="asset", values="f"), guards


def bars(venue, assets, from_ms):
    b = pq.read_table(BARS, columns=["asset", "venue", "symbol", "day", "open", "high", "close", "kind"],
                      filters=[("venue", "==", venue), ("asset", "in", sorted(assets)), ("day", ">=", from_ms),
                               ("day", "<", CUT_MS)]).to_pandas()
    b = b[~b.symbol.str.contains(":")]
    if venue == "hyperliquid":
        b = b[b.kind == "perp"]
    b = b.drop_duplicates(["asset", "day"]).set_index(["asset", "day"]).sort_index()
    return b


def binance_funding_month(assets, start="2022-11-01", end="2022-12-01"):
    """Funding to shorts summed over a calendar month, bp of notional, per asset (Binance perps, symbols without ':')."""
    a, b = FROM_MS(pd.Timestamp(start)), FROM_MS(pd.Timestamp(end))
    t = pq.read_table(FUND, columns=["asset", "symbol", "hour", "rate_per_hour"],
                      filters=[("venue", "==", "binance"), ("asset", "in", sorted(assets)), ("hour", ">=", a),
                               ("hour", "<", b)]).to_pandas()
    t = t[~t.symbol.str.contains(":")]
    t["day"] = t.hour // DAY_MS
    d = t.groupby(["asset", "day"]).rate_per_hour.mean() * 24.0 * 1e4
    return d.groupby("asset").sum().to_dict(), d.groupby("asset").size().to_dict()


def max_leverage():
    m = json.loads(META.read_text())
    return {x["name"] + "USDT": float(x["maxLeverage"]) for x in m["universe"]}


def transfer_bp(L, mult):
    j = json.loads(TRANSFERS.read_text())
    row = [r for r in j["rows"] if r["stake_eur"] == STAKE_EUR and abs(r["leverage"] - L) < 1e-9][0]
    return {1.0: row["bp_day"], 2.0: row["bp_day_fee_2x"], 3.0: row["bp_day_fee_3x"]}[mult]


def coin_days(asset, perp, spot, fund, start):
    """Daily rows for one coin: perp move/high, spot move (Kraken spot; None -> the perp's own move), HL funding."""
    if asset not in perp.index.get_level_values(0) or asset not in fund.columns:
        return None
    p = perp.loc[asset]
    df = pd.DataFrame(index=p.index)
    df["perp"] = np.log(p.close / p.open) * 1e4
    df["xc"] = p.close / p.open - 1.0
    df["xh"] = p.high / p.open - 1.0
    if spot is None:
        df["spot"] = df["perp"]
    else:
        if asset not in spot.index.get_level_values(0):
            return None
        s = spot.loc[asset]
        df["spot"] = (np.log(s.close / s.open) * 1e4).reindex(df.index)
    df["f"] = fund[asset].reindex(df.index)
    df = df[df.index >= FROM_MS(start)]
    df["date"] = pd.to_datetime(df.index, unit="ms")
    df["month"] = df.date.dt.strftime("%Y-%m")
    return df


# ---------------------------------------------------------------------------------------------------------- books
def simulate(df, stake_by_month, L, mult, mm, spot_side, perp_side, haz, transfer_day=0.0, margin_side=0.0,
             exit_wait_days=0.0, reset_wait_days=0.0, months=None):
    """Daily replay of one hedged-staking coin, bp of capital. Active on days whose month is in `months` (and has a
    staking rate); consecutive active months form a spell: entry cost on its first valid day, exit cost (+ the
    unbonding wait at the hurdle) on its last. Band resets and liquidations follow R884's rules."""
    n = yt.notional_share(L)
    xl = yt.short_liq_move(L, mm)
    act = [m for m in (months or sorted(stake_by_month)) if np.isfinite(stake_by_month.get(m, np.nan))]
    ok = df[df.month.isin(act)].dropna(subset=["perp", "spot", "f", "xc", "xh"])
    if ok.empty:
        return pd.DataFrame()
    allm = sorted(set(df.month))
    mi = {m: i for i, m in enumerate(allm)}
    spell = (pd.Series([mi[m] for m in ok.month], index=ok.index).diff().fillna(1) > 1).cumsum()
    out, x = [], 0.0
    for sp, g in ok.groupby(spell.values):
        x = 0.0
        idx = list(g.index)
        for j, T in enumerate(idx):
            row = g.loc[T]
            stake = stake_by_month[row.month]
            nt = n * (1.0 + x)
            gross = yt.cross_day_gross_cap(nt, stake, row.spot, row.perp, row.f)
            cost = 0.0
            if j == 0:
                cost += yt.spell_cost_cap(n, L, spot_side, perp_side, margin_side) * mult
            hi = (1.0 + x) * (1.0 + row.xh) - 1.0
            cl = (1.0 + x) * (1.0 + row.xc) - 1.0
            extra, liq, reb = 0.0, False, False
            if hi >= xl:
                liq = True
                extra += n * (cl - xl) * 1e4
                extra -= n * (1.0 + xl) * (mm * 1e4 + perp_side * mult)
                cost += (spot_side * n * (1.0 / L + max(cl, 0.0)) + perp_side * n) * mult
                x = 0.0
            elif abs(cl) >= BAND * xl:
                reb = True
                cost += yt.cross_reset_cost_cap(abs(cl), n, spot_side, perp_side) * mult
                cost += stake * reset_wait_days * n * abs(cl)          # staking lost while the moved part unstakes
                x = 0.0
            else:
                x = cl
            if j == len(idx) - 1:
                cost += yt.spell_cost_cap(n * (1.0 + x), L, spot_side, perp_side, margin_side) * mult
                cost += yt.unbond_charge_cap(exit_wait_days, HURDLE, n)
            hz = sum(yt.hazard_bp_day(r, s, share_fn(n, L)) for r, s, share_fn in haz)
            net = gross + extra - cost - transfer_day - hz
            out.append((T, row.month, nt * stake, nt * (row.spot - row.perp), nt * row.f, gross, extra, cost,
                        transfer_day, hz, net, liq, reb))
    r = pd.DataFrame(out, columns=["day", "month", "stake", "basis", "funding", "gross", "liq_pnl", "event_cost",
                                   "transfer", "hazard", "net", "liquidated", "rebalanced"])
    r["date"] = pd.to_datetime(r.day, unit="ms")
    return r


HAZ_A = [(HAZ_KRAKEN[0], HAZ_KRAKEN[1], lambda n, L: n), (HAZ_HL[0], HAZ_HL[1], lambda n, L: n / L),
         (SLASH_YR, 1.0, lambda n, L: n)]
HAZ_B = [(HAZ_HL[0], HAZ_HL[1], lambda n, L: 1.0)]
HAZ_K = HAZ_B + [(LST_HAZ_YR, 1.0, lambda n, L: n)]


def book_a(frames, tab, L, mult, rate="s_flex", universe=None, mlev=None):
    """S-A book: per coin replay, then the equal-weight daily mean over the coins active that day."""
    per = []
    for a, df in frames.items():
        if universe is not None and a not in universe:
            continue
        t = tab[tab.asset == a]
        sb = dict(zip(t.month, t[rate]))
        lock = dict(zip(t.month, t.lock_d))
        mm = yt.hl_maintenance(mlev.get(a, 3.0))
        wait = float(np.nanmax(list(lock.values()))) if rate == "s_bond" and len(lock) else 0.0
        if rate == "s_bond" and not np.isfinite(wait):
            wait = 0.0
        r = simulate(df, sb, L, mult, mm, KRAKEN_SPOT_SIDE, HL_PERP_SIDE, HAZ_A, transfer_bp(L, mult),
                     KRAKEN_STABLE_SIDE, exit_wait_days=wait, months=MONTHS)
        if len(r):
            r["asset"] = a
            per.append(r)
    if not per:
        return pd.DataFrame(), pd.DataFrame()
    cd = pd.concat(per, ignore_index=True)
    bk = cd.groupby("day").agg(net=("net", "mean"), coins=("asset", "nunique"), stake=("stake", "mean"),
                               basis=("basis", "mean"), funding=("funding", "mean"), liq_pnl=("liq_pnl", "mean"),
                               event_cost=("event_cost", "mean"), transfer=("transfer", "mean"),
                               hazard=("hazard", "mean")).reset_index()
    bk["date"] = pd.to_datetime(bk.day, unit="ms")
    bk["month"] = bk.date.dt.strftime("%Y-%m")
    return bk, cd


def sim_b(df, L, mult, kh=None):
    """S-B: HYPE spot staked natively (or kHYPE when kh = {month-day ms: bp/day}) against the HYPE perp, one spell."""
    mm = yt.hl_maintenance(max_leverage().get("HYPEUSDT", 3.0))
    if kh is None:
        stake = {m: yt.apr_pct_bp_day(HYPE_NATIVE_PCT) for m in set(df.month)}
        return simulate(df, stake, L, mult, mm, HL_SPOT_SIDE, HL_PERP_SIDE, HAZ_B, exit_wait_days=HYPE_UNSTAKE_DAYS,
                        reset_wait_days=HYPE_UNSTAKE_DAYS, months=sorted(set(df.month)))
    d = df[df.index.isin(list(kh))].copy()
    d["month"] = [str(T) for T in d.index]                   # one 'month' key per day so the rate varies daily
    stake = {str(T): kh[T] for T in d.index}
    r = simulate(d, stake, L, mult, mm, LST_DEX_SIDE, HL_PERP_SIDE, HAZ_K, months=None)
    if len(r):
        r["month"] = r.date.dt.strftime("%Y-%m")
    return r


def khype_daily():
    j = json.loads(KHYPE.read_text())
    d = pd.DataFrame(j["data"])
    d["ts"] = pd.to_datetime(d.timestamp)
    d = d[d.ts < pd.Timestamp("2026-10-01", tz="UTC")]
    d["day"] = (d.ts.dt.tz_localize(None).dt.normalize() + pd.Timedelta(days=1)).astype("int64") // 1_000_000
    return {int(k): yt.apr_pct_bp_day(v) for k, v in zip(d.day, d.apyBase) if np.isfinite(v)}


# ---------------------------------------------------------------------------------------------------------- stats
def cstats(r, col="net", minus=0.0, since=None):
    z = r if since is None else r[r.date >= since]
    s = yt.cluster_stats(z[col].to_numpy() - minus, z.month.to_numpy())
    s["first"] = str(z.date.min().date()) if len(z) else None
    s["last"] = str(z.date.max().date()) if len(z) else None
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}


def nwstats(r, col="net", minus=0.0, since=None):
    z = r if since is None else r[r.date >= since]
    if z.empty:
        return {"n": 0}
    full = pd.Series(z[col].to_numpy() - minus, index=z.day.to_numpy())
    rng = pd.RangeIndex(int(full.index.min()), int(full.index.max()) + DAY_MS, DAY_MS)
    n, mu, t = newey_west_t(full.reindex(rng).to_numpy(), NW_LAG)
    se = mu / t if t == t and t != 0 else float("nan")
    return {"mean": round(mu, 4), "se": round(se, 4), "t": round(t, 4), "n": n, "lag": NW_LAG,
            "first": str(z.date.min().date()), "last": str(z.date.max().date())}


def se_only(s):
    return {k: v for k, v in s.items() if k not in ("mean", "t")}


def profile(r, col="net", draws=20000, seed=872):
    m = r.groupby("month")[col].sum()
    rng = np.random.default_rng(seed)
    yr = rng.choice(m.to_numpy(), size=(draws, 12), replace=True).sum(axis=1) / 1e4
    after = np.where(yr > 0, yr * (1 - TAX), yr)
    return {"months": int(m.size), "month_mean_bp": round(float(m.mean()), 2),
            "month_skew": round(float(pd.Series(m).skew()), 3), "worst_month_bp": round(float(m.min()), 1),
            "worst_month": str(m.idxmin()), "best_month_bp": round(float(m.max()), 1),
            "year_after_tax_p05_pct": round(float(np.percentile(after, 5) * 100), 3),
            "p_beat_livret_a": round(float((after > 0.017).mean()), 4),
            "p_loss_year": round(float((after < 0).mean()), 4)}


def t3(frames_f, tab, guards):
    """Pass-through: book coin-month HL funding minus the same-day median over HL coins Kraken did not stake."""
    f, = frames_f
    f = f[f.index >= FROM_MS(A_START)]
    month = pd.to_datetime(f.index, unit="ms").strftime("%Y-%m")
    staked = {m: set(tab[tab.month == m].asset) for m in MONTHS}
    rows = []
    for i, T in enumerate(f.index):
        m = month[i]
        if m not in staked:
            continue
        ref_cols = [c for c in f.columns if c not in staked[m]]
        ref = np.nanmedian(f.loc[T, ref_cols].to_numpy(float))
        for a in staked[m]:
            if a in f.columns and np.isfinite(f.loc[T, a]):
                rows.append((T, m, a, f.loc[T, a] - ref))
    d = pd.DataFrame(rows, columns=["day", "month", "asset", "offset"])
    d["date"] = pd.to_datetime(d.day, unit="ms")
    return d


# ---------------------------------------------------------------------------------------------------------- modes
def build():
    tab = staking_table()
    staked_assets = set(tab.asset)
    fund_all, guards = hl_funding_daily(FROM_MS(B_START))
    hl_assets = set(fund_all.columns)
    univ = sorted(staked_assets & hl_assets)
    perp = bars("hyperliquid", univ, FROM_MS(B_START))
    spot = bars("kraken_spot", univ, FROM_MS(A_START))
    frames = {}
    for a in univ:
        df = coin_days(a, perp, spot, fund_all, A_START)
        if df is not None:
            frames[a] = df
    hype = coin_days("HYPEUSDT", perp, None, fund_all, B_START)
    return tab, fund_all, guards, frames, hype


def power():
    t0 = time.time()
    tab, fund_all, guards, frames, hype = build()
    mlev = max_leverage()
    out = {"label": "power before the freeze: dispersion only, no mean computed for output",
           "hurdle_bp": HURDLE, "tbill_bp": TBILL_BP}
    bk, cd = book_a(frames, tab, L_MAIN, MULT_MAIN, mlev=mlev)
    out["T1_book_flex_L1_2x"] = dict(se_only(cstats(bk)), mde80_bp_day=round(yt.mde80(cstats(bk)["se"]), 4))
    s26 = cstats(bk, since=Y2026)
    out["T1_book_flex_L1_2x_2026"] = dict(se_only(s26), mde80_bp_day=round(yt.mde80(s26["se"]), 4))
    bk2, _ = book_a(frames, tab, 2.0, MULT_MAIN, mlev=mlev)
    s2 = cstats(bk2)
    out["T1_book_flex_L2_2x"] = dict(se_only(s2), mde80_bp_day=round(yt.mde80(s2["se"]), 4))
    sl = yt.cluster_stats(bk2.liq_pnl.to_numpy() - bk2.liq_pnl.mean(), bk2.month.to_numpy())
    out["T1_L2_liquidation_leg_se"] = round(sl["se"], 4)
    out["T1_coins_per_month"] = cd.groupby("month").asset.nunique().to_dict()
    out["T1_coin_months"] = int(cd.groupby(["asset", "month"]).ngroups)
    out["T1_coins"] = sorted(cd.asset.unique())
    out["T1_guards"] = {a: guards.get(a) for a in sorted(cd.asset.unique())}
    out["T1_max_leverage"] = {a: mlev.get(a) for a in sorted(cd.asset.unique())}
    rb = sim_b(hype, L_MAIN, MULT_MAIN)
    nb = nwstats(rb)
    out["T2_hype_L1_2x"] = dict(se_only(nb), mde80_bp_day=round(yt.mde80(nb["se"]), 4))
    nb2 = nwstats(sim_b(hype, 2.0, MULT_MAIN))
    out["T2_hype_L2_2x"] = dict(se_only(nb2), mde80_bp_day=round(yt.mde80(nb2["se"]), 4))
    nb26 = nwstats(rb, since=Y2026)
    out["T2_hype_L1_2x_2026"] = dict(se_only(nb26), mde80_bp_day=round(yt.mde80(nb26["se"]), 4))
    d3 = t3((fund_all,), tab, guards)
    d3 = d3[d3.asset.isin(set(cd.asset))]
    b3 = d3.groupby("day").offset.mean().reset_index()
    b3["date"] = pd.to_datetime(b3.day, unit="ms")
    b3["month"] = b3.date.dt.strftime("%Y-%m")
    s3 = cstats(b3, col="offset")
    out["T3_book_offset"] = dict(se_only(s3), mde80_bp_day=round(yt.mde80(s3["se"]), 4))
    # second sources and inputs (no outcome): Kraken spot vs Binance spot closes; kHYPE apyBase vs the docs anchor
    bs = bars("binance_spot", list(frames), FROM_MS(A_START))
    ks = bars("kraken_spot", list(frames), FROM_MS(A_START))
    j = ks[["close"]].join(bs[["close"]], how="inner", lsuffix="_k", rsuffix="_b")
    dif = (np.log(j.close_k / j.close_b) * 1e4).abs()
    out["check_kraken_vs_binance_spot_close"] = {"coin_days": int(dif.size), "median_abs_bp": round(float(
        dif.median()), 2), "p95_abs_bp": round(float(dif.quantile(0.95)), 2), "max_abs_bp": round(float(dif.max()), 1)}
    kh = khype_daily()
    vals = np.array(list(kh.values())) * 365 / 100
    out["check_khype_apybase_vs_docs"] = {"days": len(vals), "median_pct": round(float(np.median(vals)), 3),
                                          "p10_pct": round(float(np.percentile(vals, 10)), 3),
                                          "p90_pct": round(float(np.percentile(vals, 90)), 3),
                                          "docs_anchor_pct": HYPE_NATIVE_PCT}
    out["seconds"] = round(time.time() - t0, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))


def run():
    prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the frozen read already ran once")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    t0 = time.time()
    tab, fund_all, guards, frames, hype = build()
    mlev = max_leverage()
    S = {"hurdle_bp": round(HURDLE, 4), "tbill_bp": TBILL_BP, "trials": 0, "cells": {}}
    trials = 0
    # T1 grid
    alts = set(frames) - MAJORS
    keep = {}
    for rate in ("s_flex", "s_bond"):
        for uni, uset in (("all", None), ("alts", alts)):
            for L in LEVERAGES:
                for mult in MULTS:
                    bk, cd = book_a(frames, tab, L, mult, rate=rate, universe=uset, mlev=mlev)
                    if bk.empty:
                        continue
                    key = f"T1_{rate}_{uni}_L{L:g}_{mult:g}x"
                    S["cells"][key] = {"net": cstats(bk), "net_minus_H": cstats(bk, minus=HURDLE),
                                       "net_minus_cash": cstats(bk, minus=TBILL_BP),
                                       "net_2026": cstats(bk, since=Y2026),
                                       "net_2026_minus_H": cstats(bk, minus=HURDLE, since=Y2026),
                                       "components": {c: round(float(bk[c].mean()), 4) for c in
                                                      ("stake", "basis", "funding", "liq_pnl", "event_cost",
                                                       "transfer", "hazard")},
                                       "liquidations": int(cd.liquidated.sum()),
                                       "resets": int(cd.rebalanced.sum()),
                                       "coin_months": int(cd.groupby(["asset", "month"]).ngroups)}
                    trials += 2
                    keep[key] = (bk, cd)
    main = f"T1_s_flex_all_L{L_MAIN:g}_2x"
    bk, cd = keep[main]
    c = S["cells"]
    v = {"i_t_vs_H_2x": c[main]["net_minus_H"]["t"], "ii_3x_net": c[f"T1_s_flex_all_L{L_MAIN:g}_3x"]["net"]["mean"],
         "iii_2026_2x_net": c[main]["net_2026"]["mean"]}
    passed = v["i_t_vs_H_2x"] >= 1.96 and v["ii_3x_net"] > HURDLE and v["iii_2026_2x_net"] > HURDLE
    failed = v["i_t_vs_H_2x"] <= -1.96
    S["T1"] = dict(v, verdict="PASS" if passed else ("FAIL" if failed else "NULL"),
                   m1210_falsified=bool(c[main]["net"]["mean"] <= TBILL_BP or c[main]["net_minus_cash"]["t"] < 2))
    cm = cd.groupby(["asset", "month"]).agg(net=("net", "mean"), stake=("stake", "mean"), funding=("funding", "mean"),
                                           basis=("basis", "mean"), event_cost=("event_cost", "mean"),
                                           hazard=("hazard", "mean"), days=("day", "size"),
                                           liq=("liquidated", "sum"), resets=("rebalanced", "sum")).reset_index()
    cm = cm.merge(tab[["asset", "month", "flex_pct", "bond_pct", "lock_d", "filled"]], on=["asset", "month"],
                  how="left")
    cm.round(4).to_csv(RES / "coin_month.csv", index=False)
    bk.round(4).to_csv(RES / "t1_book_daily.csv", index=False)
    per_coin = cm.groupby("asset").agg(months=("month", "size"), net=("net", "mean"), stake=("stake", "mean"),
                                       funding=("funding", "mean"), flex_pct=("flex_pct", "mean")).round(4)
    S["T1_per_coin_main"] = per_coin.reset_index().to_dict("records")
    # T2 grid
    for L in LEVERAGES:
        for mult in MULTS:
            rb = sim_b(hype, L, mult)
            key = f"T2_native_L{L:g}_{mult:g}x"
            S["cells"][key] = {"net": nwstats(rb), "net_minus_H": nwstats(rb, minus=HURDLE),
                               "net_minus_cash": nwstats(rb, minus=TBILL_BP), "net_2026": nwstats(rb, since=Y2026),
                               "net_month_clustered": cstats(rb.assign(month=rb.date.dt.strftime("%Y-%m"))),
                               "components": {k: round(float(rb[k].mean()), 4) for k in
                                              ("stake", "basis", "funding", "liq_pnl", "event_cost", "hazard")},
                               "liquidations": int(rb.liquidated.sum()), "resets": int(rb.rebalanced.sum())}
            trials += 2
            keep[key] = rb
    kh = khype_daily()
    for mult in MULTS:
        rk = sim_b(hype, L_MAIN, mult, kh=kh)
        S["cells"][f"T2_khype_L{L_MAIN:g}_{mult:g}x"] = {"net": nwstats(rk), "net_minus_H": nwstats(rk, minus=HURDLE),
                                               "liquidations": int(rk.liquidated.sum())}
        trials += 1
    m2 = f"T2_native_L{L_MAIN:g}_2x"
    rb = keep[m2]
    vb = {"i_t_vs_H_2x": c[m2]["net_minus_H"]["t"],
          "ii_3x_net": c[f"T2_native_L{L_MAIN:g}_3x"]["net"]["mean"], "iii_2026_2x_net": c[m2]["net_2026"]["mean"]}
    pb = vb["i_t_vs_H_2x"] >= 1.96 and vb["ii_3x_net"] > HURDLE and vb["iii_2026_2x_net"] > HURDLE
    S["T2"] = dict(vb, verdict="PASS" if pb else ("FAIL" if vb["i_t_vs_H_2x"] <= -1.96 else "NULL"),
                   m1209_falsified=bool(c[m2]["net"]["mean"] <= TBILL_BP or c[m2]["net_minus_cash"]["t"] < 2))
    rb.round(4).to_csv(RES / "t2_hype_daily.csv", index=False)
    # T3
    d3 = t3((fund_all,), tab, guards)
    d3 = d3[d3.asset.isin(set(cd.asset))]
    b3 = d3.groupby("day").offset.mean().reset_index()
    b3["date"] = pd.to_datetime(b3.day, unit="ms")
    b3["month"] = b3.date.dt.strftime("%Y-%m")
    n2 = yt.notional_share(L_MAIN)
    n_l2 = yt.notional_share(2.0)
    s3 = cstats(b3, col="offset")
    cmo = d3.groupby(["asset", "month"]).offset.mean().reset_index().merge(
        tab[["asset", "month", "s_flex", "s_best"]], on=["asset", "month"], how="left")
    pc = cmo.groupby("asset").agg(months=("month", "size"), offset=("offset", "mean"), s_flex=("s_flex", "mean"),
                                  s_best=("s_best", "mean")).reset_index()
    pc["pi_flex"] = [yt.pass_through(o, s) for o, s in zip(pc.offset, pc.s_flex)]
    pc["pi_best"] = [yt.pass_through(o, s) for o, s in zip(pc.offset, pc.s_best)]
    pc.round(4).to_csv(RES / "t3_coin.csv", index=False)
    X = cmo.s_best.to_numpy(float)
    Y = cmo.offset.to_numpy(float)
    okk = np.isfinite(X) & np.isfinite(Y)
    X, Y, G = X[okk], Y[okk], cmo.month.to_numpy()[okk]
    Xc = np.column_stack([np.ones_like(X), X])
    beta = np.linalg.lstsq(Xc, Y, rcond=None)[0]
    u = Y - Xc @ beta
    bread = np.linalg.inv(Xc.T @ Xc)
    keys = np.unique(G)
    meat = sum(np.outer(Xc[G == g].T @ u[G == g], Xc[G == g].T @ u[G == g]) for g in keys)
    k = len(keys)
    V = bread @ meat @ bread * k / (k - 1)
    S["T3"] = {"book_offset": s3, "eaten_bp_day_capital_L1": round(-n2 * s3["mean"], 4),
               "eaten_bp_day_capital_L2": round(-n_l2 * s3["mean"], 4),
               "share_of_flex_yield_eaten": round(float(-cmo.offset.mean() / cmo.s_flex.mean()), 4),
               "share_of_best_yield_eaten": round(float(-cmo.offset.mean() / cmo.s_best.mean()), 4),
               "slope_offset_on_s_best": round(float(beta[1]), 4), "slope_se": round(float(np.sqrt(V[1, 1])), 4),
               "slope_t": round(float(beta[1] / np.sqrt(V[1, 1])), 3), "coin_months": int(okk.sum()),
               "clusters": int(k), "reading": "HL hedgers eat the yield" if s3["t"] <= -1.96 else "no measurable offset"}
    trials += len(pc) + 3
    # profile
    S["profile"] = {"S-A_flex_L1_2x": profile(bk), "S-A_flex_L1_2x_2026": profile(bk[bk.date >= Y2026]),
                    "S-B_native_L1_2x": profile(rb), "S-B_native_L1_2x_2026": profile(rb[rb.date >= Y2026]),
                    "S-A_flex_L2_2x": profile(keep["T1_s_flex_all_L2_2x"][0]),
                    "S-B_native_L2_2x": profile(keep["T2_native_L2_2x"])}
    first = sorted(cd[cd.month == MONTHS[0]].asset.unique())
    fsum, fdays = binance_funding_month(first)
    s0 = tab[(tab.month == MONTHS[0]) & tab.asset.isin(first)].set_index("asset").s_flex
    crash = [n2 * (fsum[a] + 30 * s0.get(a, 0.0)) for a in first if a in fsum and fdays.get(a, 0) >= 25]
    S["profile"]["S-A_2022_11_replay"] = {"coins": [a for a in first if a in fsum and fdays.get(a, 0) >= 25],
                                         "book_month_bp_capital_L1": round(float(np.mean(crash)), 1) if crash else None,
                                         "funding_month_bp_notional": {a: round(fsum[a], 1) for a in fsum},
                                         "note": "Binance 2022-11 funding to shorts + 30 days of 2025-10 flexible "
                                                 "staking, n at L 1; no costs, no hazards, no price legs"}
    hlpre = fund_all[(fund_all.index < FROM_MS(A_START))][[a for a in first if a in fund_all.columns]]
    mon = pd.to_datetime(hlpre.index, unit="ms").strftime("%Y-%m")
    msum = hlpre.groupby(mon).sum(min_count=20).mean(axis=1)
    S["profile"]["S-A_worst_HL_funding_month_2025_01_09"] = {"month": str(msum.idxmin()),
                                                              "bp_notional": round(float(msum.min()), 1)}
    trials += 8
    S["trials"] = trials
    # allocator proposals (not applied)
    a1 = c[f"T1_s_flex_all_L{L_MAIN:g}_1x"]["net"]
    b1 = c[f"T2_native_L{L_MAIN:g}_1x"]["net"]
    prop = pd.DataFrame([
        {"id": "HEDGED_STAKE_KRAKEN_HL", "mechanism": "Kraken Earn flexible staking of the coin bought on Kraken spot,"
         " hedged by a Hyperliquid perp short of the same coin (x_stakealts_v1 R872)", "unit":
         "bp/day of total capital (Kraken spot + HL margin) at 1x costs", "capital_per_notional": "1+1/L",
         "is_effect": a1["mean"], "is_se": a1["se"], "is_source": "experiments/x_stakealts_v1/results/summary.json "
         "cells.T1_s_flex_all_L1_1x (2025-10..2026-09)", "family": "carry", "venue_tags": "kraken;hyperliquid",
         "usd_share": 1.0},
        {"id": "HEDGED_STAKE_HYPE", "mechanism": "HYPE bought on Hyperliquid spot and staked natively (7-day queue), "
         "hedged by the HYPE perp short on Hyperliquid (x_stakealts_v1 R873)", "unit":
         "bp/day of total capital at 1x costs", "capital_per_notional": "1+1/L", "is_effect": b1["mean"],
         "is_se": b1["se"], "is_source": "experiments/x_stakealts_v1/results/summary.json cells.T2_native_L1_1x "
         "(2025-01..2026-09, NW se)", "family": "carry", "venue_tags": "hyperliquid", "usd_share": 1.0}])
    prop.to_csv(RES / "population_row_proposal.csv", index=False)
    S["inputs"] = {"PREREG.md": sha_file(LANE / "PREREG.md"), "script": sha_file(Path(__file__)),
                   "lab/yieldtri.py": sha_file(ROOT / "lab/yieldtri.py"),
                   "staking_snapshots.csv": sha_file(STK / "staking_snapshots.csv"),
                   "hl_meta.json": sha_file(META), "transfer_costs.json": sha_file(TRANSFERS)}
    S["seconds"] = round(time.time() - t0, 1)
    (RES / "summary.json").write_text(json.dumps(S, indent=1, default=str) + "\n")
    print(json.dumps({k: S[k] for k in ("T1", "T2", "T3", "trials")}, indent=1, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "run"])
    a = ap.parse_args(argv)
    power() if a.mode == "power" else run()


if __name__ == "__main__":
    main()
