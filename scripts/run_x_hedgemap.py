"""R868 x_hedgemap_v1 (HEDGEMAP unit, 2026-12-23): out-of-time hedge-venue map and a fixed-direction carry on
Kraken-staked coins.

Question (MENDELEEV2 K26, M1262): in 2026 Hyperliquid funding on Kraken-staked coins sat 2.26 bp/day below unstaked
coins (R872 T3) and Kraken sat +2.65 bp/day above HL on the same coins (R893). Read: stakers hedge on HL. Tested here
out of time, 2023-06..2025-11, which neither unit read; 2026-01..09 is shown apart as the in-sample period.

Specification: experiments/x_hedgemap_v1/PREREG.md (frozen with lab.prereg.freeze before `run`).
- T1 (map, decisive): per venue v and UTC day d, O_vd = mean over Kraken-staked coins listed on v of f_vid minus the
  median f_vjd over v's unstaked coins (>= 3 staked, >= 10 unstaked that day); mean over days, month-clustered t.
  Labels T1b (coin's cross-venue median removed first), T1c (on-chain PoS proxy instead of Kraken's list), T1d (slope
  of staked coin-month offsets on Kraken's posted flexible rate).
- T2 (money): on Kraken-staked coins listed on venue X and HL, FIX = long HL / short X whenever eligible, against
  R275's trailing-mean book (14 d, 5%/yr in, 2.5% out, K 20) on the same coins and days; lab.xfund_v3 accounting with
  R630's runner pieces (scripts/run_x_dynscreen.py), costs 7/14/21 bp per leg side; month-clustered FIX - R275.
  X = Binance decides (Kraken funding before 2025-12-17 is not held); OKX and Gate are labels; Kraken is shown on
  2026 only.
- T3 (descriptive): T1's offsets by half-year; the hedge venue is the most negative one.

Data (rows before 2026-10-01 only, filtered at read time with pyarrow filters):
- data/allvenue_funding/panel_funding_hourly.parquet: hour in the window, guard in {pass, ref} (Binance is the guard's
  reference venue, STAKEHEDGE's lesson), Hyperliquid main dex (symbol without ':'), one symbol per asset (most rows);
  f = 1e4 * sum of a day's hourly rate_per_hour (bp/day paid by longs), days with >= 20 rows.
- data/allvenue_funding/<venue>/bars|funding/<symbol>.parquet for T2 (t < 2026-10-01 in the filter).
- data/hedge_map_20261223/staking_snapshots_2023_2025.csv (scripts/hedge_map_fetch.py) and STAKEHEDGE's
  data/stake_hedge_20261223/staking_snapshots.csv and staking_table.csv.

usage: python scripts/run_x_hedgemap.py treat | power | dry | run   (dry: 2026 rows only, writes /projects/sandbox/tmp_hedgemap_dry)
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import power as lpower  # noqa: E402
from lab import prereg  # noqa: E402
from lab import xfund  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402
from lab.events import clustered_t  # noqa: E402
import run_x_dynscreen as dyn  # noqa: E402  R630's runner: COSTS, contract_map, prices_ok, bill

LANE = ROOT / "experiments" / "x_hedgemap_v1"
PREREG = LANE / "PREREG.md"
POOL = ROOT / "data" / "allvenue_funding"
FUND = POOL / "panel_funding_hourly.parquet"
OLD = ROOT / "data" / "hedge_map_20261223" / "staking_snapshots_2023_2025.csv"
NEW = ROOT / "data" / "stake_hedge_20261223" / "staking_snapshots.csv"
TAB26 = ROOT / "data" / "stake_hedge_20261223" / "staking_table.csv"
DAY = 86_400_000
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)
CUT = ms("2026-10-01")
OOS = (ms("2023-06-01"), ms("2025-12-01"))
INS = (ms("2026-01-01"), CUT)
MONTHS = [str(m) for m in pd.period_range("2023-06", "2026-09", freq="M")]
MIN_ROWS, MIN_STAKED, MIN_UNSTAKED = 20, 3, 10
T_MIN = 2.0
K = dyn.K
COSTS = dyn.COSTS
ALIAS = {"ETH2": "ETH", "XBT": "BTC"}
# On-chain proxy (independent of Kraken's product): native proof-of-stake chains whose holders delegate or validate
# for protocol rewards; "from" = first month the coin counts (staking launch inside the window).
POS = ["ETH", "SOL", "ADA", "DOT", "ATOM", "AVAX", "NEAR", "TRX", "XTZ", "ALGO", "MATIC", "POL", "KSM", "MINA", "FLOW",
       "KAVA", "SCRT", "INJ", "TIA", "SEI", "DYM", "SUI", "APT", "EGLD", "OSMO", "CELO", "ONE", "ROSE", "BNB", "TON",
       "HBAR", "ICP", "FTM", "S", "ZETA", "STRK", "TAO", "HYPE", "LUNA", "AXL", "AKT", "CRO", "FLR", "OM", "XDC", "IOTX",
       "ZIL", "THETA", "GLMR", "ASTR", "CFX", "BABY", "KAIA"]
POS_FROM = {"STRK": "2024-12", "HYPE": "2025-01", "BABY": "2025-05", "S": "2025-01", "POL": "2024-10"}


# ---------------------------------------------------------------- treatment
def assets_of(code):
    code = ALIAS.get(str(code).upper(), str(code).upper())
    return [f"{code}USDT"] + (["POLUSDT"] if code == "MATIC" else [])


def mid(lo, hi):
    v = [x for x in (lo, hi) if x is not None and np.isfinite(x)]
    return float(np.mean(v)) if v else math.nan


def captures():
    """[(date, {asset: flexible mid %/yr})], oldest first: the 2023-2025 CMS records (On-chain) and STAKEHEDGE's
    2025-10.. captures (staking_type == staking)."""
    out = []
    o = pd.read_csv(OLD)
    o = o[(o.source == "next_data") & (o.staking_type == "On-chain")]
    n = pd.read_csv(NEW)
    n = n[n.staking_type == "staking"]
    for d, g in list(o.groupby("date")) + list(n.groupby("date")):
        rates = {}
        for r in g.itertuples():
            for a in assets_of(r.shortcode):
                rates.setdefault(a, mid(r.flex_low, r.flex_high))
        out.append((d, rates))
    return sorted(out, key=lambda z: z[0])


def treatment():
    """Rows (month, asset, kraken_staked, flex_pct, s_bp, pos): 2023-06..2025-12 from the latest capture dated before
    the month's first day; 2026-01..09 from STAKEHEDGE's staking_table.csv (the table R872 T3 used)."""
    caps = captures()
    rows = []
    for m in MONTHS:
        if m >= "2026-01":
            continue
        prior = [c for c in caps if c[0] < f"{m}-01"]
        if not prior:
            continue
        d, rates = prior[-1]
        for a, r in rates.items():
            rows.append({"month": m, "asset": a, "source": f"capture {d}", "flex_pct": r})
    t26 = pd.read_csv(TAB26)
    for r in t26.itertuples():
        rows.append({"month": r.month, "asset": r.asset, "source": "stake_hedge staking_table", "flex_pct": r.flex_pct})
    t = pd.DataFrame(rows)
    t["s_bp"] = t.flex_pct * 100.0 / 365.0
    return t


def pos_set(month):
    out = set()
    for c in POS:
        if POS_FROM.get(c, "0000") <= month:
            out.update(assets_of(c))
    return out


def treat():
    t = treatment()
    LANE.mkdir(parents=True, exist_ok=True)
    t.to_csv(LANE / "treatment.csv", index=False, lineterminator="\n", float_format="%.6g")
    # cross-check at the format seam: 2025-09-01 (CMS) against STAKEHEDGE's 2025-10-05 capture
    caps = dict(captures())
    a, b = set(caps["2025-09-01"]), set(caps["2025-10-05"])
    chk = {"cms_2025_09_01": sorted(a), "earn_2025_10_05": sorted(b), "both": len(a & b),
           "only_cms": sorted(a - b), "only_earn": sorted(b - a)}
    (LANE / "treatment_seam_check.json").write_text(json.dumps(chk, indent=1) + "\n")
    print(t.groupby("month").asset.size().to_string())
    print(json.dumps(chk))


# ---------------------------------------------------------------- funding panel
def venues():
    t = pq.read_table(FUND, columns=["venue"], filters=[("hour", "<", CUT)])
    return sorted(set(t.column("venue").unique().to_pylist()))


def daily(venue, start, end, rates=True):
    """(asset, day, f_bp, n) per UTC day for one venue; hour in [start, end) with end <= 2026-10-01 at read time.
    rates=False reads no rate column (availability only, for power)."""
    assert end <= CUT
    cols = ["asset", "symbol", "hour"] + (["rate_per_hour"] if rates else [])
    t = pq.read_table(FUND, columns=cols, filters=[("hour", ">=", start), ("hour", "<", end), ("venue", "=", venue),
                                                   ("guard", "in", ["pass", "ref"])]).to_pandas()
    if t.empty:
        return pd.DataFrame(columns=["asset", "day", "f_bp", "n"])
    assert int(t["hour"].max()) < end
    if venue == "hyperliquid":
        t = t[~t["symbol"].str.contains(":")]
    t["day"] = t["hour"] // DAY
    agg = {"n": ("hour", "size")}
    if rates:
        agg["s"] = ("rate_per_hour", "sum")
    g = t.groupby(["asset", "symbol", "day"]).agg(**agg).reset_index()
    keep = g.groupby(["asset", "symbol"])["n"].sum().reset_index().sort_values("n", ascending=False)
    g = g.merge(keep.drop_duplicates("asset")[["asset", "symbol"]], on=["asset", "symbol"])
    g = g[g["n"] >= MIN_ROWS]
    g["f_bp"] = 1e4 * g["s"] if rates else np.nan
    return g[["asset", "day", "f_bp", "n"]].reset_index(drop=True)


def month_of(day):
    return pd.to_datetime(np.asarray(day, np.int64) * DAY, unit="ms").strftime("%Y-%m")


def offsets(fd, staked_by_month, min_staked=MIN_STAKED, min_unstaked=MIN_UNSTAKED):
    """Per day: staked mean minus unstaked median (bp/day) and the counts; fd has asset, day, f_bp (one venue).
    Days with fewer than min_staked staked or min_unstaked unstaked coins are dropped."""
    fd = fd.assign(month=month_of(fd["day"]))
    fd = fd[fd["month"].isin(staked_by_month)]
    st = np.array([a in staked_by_month[m] for a, m in zip(fd["asset"], fd["month"])], bool)
    s = fd[st].groupby("day")["f_bp"].agg(["mean", "size"])
    u = fd[~st].groupby("day")["f_bp"].agg(["median", "size"])
    d = s.join(u, how="inner", lsuffix="_s", rsuffix="_u")
    d = d[(d["size_s"] >= min_staked) & (d["size_u"] >= min_unstaked)]
    out = pd.DataFrame({"day": d.index.to_numpy(np.int64), "offset": (d["mean"] - d["median"]).to_numpy(float),
                        "n_staked": d["size_s"].to_numpy(int), "n_unstaked": d["size_u"].to_numpy(int)})
    out["month"] = month_of(out["day"])
    return out


def coin_offsets(fd, staked_by_month):
    """Per staked coin-day: f minus the same-day unstaked median (for the slope label T1d)."""
    fd = fd.assign(month=month_of(fd["day"]))
    fd = fd[fd["month"].isin(staked_by_month)]
    st = np.array([a in staked_by_month[m] for a, m in zip(fd["asset"], fd["month"])], bool)
    med = fd[~st].groupby("day")["f_bp"].median().rename("ref")
    x = fd[st].join(med, on="day")
    x["off"] = x["f_bp"] - x["ref"]
    return x.dropna(subset=["off"])


def relative(all_fd):
    """Per venue, asset, day: f minus the coin's same-day cross-venue median (coins on >= 3 venues that day)."""
    x = pd.concat(all_fd, ignore_index=True)
    g = x.groupby(["asset", "day"])["f_bp"]
    x["nv"] = g.transform("size")
    x["f_bp"] = x["f_bp"] - g.transform("median")
    return x[x["nv"] >= 3]


def read(x, months):
    """Mean and month-clustered t of a daily series x (values) with month labels."""
    x, months = np.asarray(x, float), np.asarray(months)
    n, mu, t = clustered_t(x, months)
    return {"days": int(n), "months": int(len(np.unique(months))), "mean_bp_day": float(mu), "t": float(t)}


def window(df, w, col="day"):
    lo, hi = w[0] // DAY, w[1] // DAY
    return df[(df[col] >= lo) & (df[col] < hi)]


# ---------------------------------------------------------------- T2 books on lab.xfund_v3
class StakedR275(v3.Book):
    """R275's book (14 d, 5%/yr, K 20) whose entries are limited to the coins staked in the day's month; a held coin
    leaves on the day it is no longer staked (reason `unstaked`)."""

    def __init__(self, vset, allowed):
        super().__init__(vset, 14, 0.05, K)
        self.allowed = allowed                       # days x coins bool

    def exits(self, u, d, forced_fn=None):
        out = super().exits(u, d, forced_fn)
        keep = []
        for p in self.open:
            (out.append((p, "unstaked")) if not self.allowed[d, p.coin] else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c in range(len(u.keys)):
            if c in held or not self.allowed[d, c]:
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is None or x.spread < self.threshold or not dyn.prices_ok(u, c, x.lo, x.hi, d):
                continue
            cs.append((c, x))
        cs.sort(key=lambda z: (-z[1].spread, z[0]))
        new = []
        for c, x in cs[: self.slots - len(self.open)]:
            a, h = u.series[c][x.lo], u.series[c][x.hi]
            new.append(v3.Position(c, x.lo, x.hi, d, x.spread, pl_e=float(a.val[d]), ph_e=float(h.val[d])))
        self.open.extend(new)
        return new


class FixedBook(v3.Book):
    """The structural rule: long venue `lo` / short venue `hi` on every allowed coin whenever the pair is eligible
    (u.candidate: both legs fresh with 14-day funding windows and the identity guard), up to K pairs in table order;
    exits are v3's forced exits (identity, dead, stale, blowout) and `unstaked`; no spread exit, no signal."""

    def __init__(self, vset, allowed, lo, hi):
        super().__init__(vset, 14, 0.0, K)
        self.allowed, self.lo, self.hi = allowed, lo, hi

    def exits(self, u, d, forced_fn=None):
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            why = v3.exit_reason(a, h, p, d, self.stale_days, self.blowout)
            if why is None and not self.allowed[d, p.coin]:
                why = "unstaked"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held, new = {p.coin for p in self.open}, []
        for c in range(len(u.keys)):
            if len(self.open) + len(new) >= self.slots:
                break
            if c in held or not self.allowed[d, c] or u.candidate(c, self.vset, d, 14) is None:
                continue
            if not dyn.prices_ok(u, c, self.lo, self.hi, d):
                continue
            a, h = u.series[c][self.lo], u.series[c][self.hi]
            new.append(v3.Position(c, self.lo, self.hi, d, 0.0, pl_e=float(a.val[d]), ph_e=float(h.val[d])))
        self.open.extend(new)
        return new


def read_rows(path, cols, t0):
    """Rows with t in [t0 - 7 days, 2026-10-01) at read time (the margin gives day 0 its last close)."""
    return pd.read_parquet(path, columns=cols, filters=[("t", ">=", t0 - 7 * DAY), ("t", "<", CUT)])


def load_universe(keys, vnames, t0, last, manifest=None):
    """xfund.Universe for `keys` on venues `vnames` (rows before 2026-10-01 at read time)."""
    nd = (last - t0) // DAY + 1
    maps = {v: dyn.contract_map(v, set(keys)) for v in vnames}
    f64 = lambda s: s.to_numpy(np.float64)
    series = []
    for k in keys:
        row = []
        for v in vnames:
            sym, daily_ = maps[v].get(k), None
            if sym is not None:
                bp, fp = POOL / v / "bars" / f"{sym}.parquet", POOL / v / "funding" / f"{sym}.parquet"
                if bp.exists() and fp.exists():
                    b, f = read_rows(bp, ["t", "close", "volume"], t0), read_rows(fp, ["t", "rate"], t0)
                    assert (not len(b) or b.t.max() < CUT) and (not len(f) or f.t.max() < CUT)
                    if manifest is not None:
                        for kind, p, x in (("bars", bp, b), ("funding", fp, f)):
                            manifest.append({"venue": v, "symbol": sym, "kind": kind, "rows_used": len(x),
                                             "last_t_used": int(x.t.max()) if len(x) else None,
                                             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
                    if len(b) and len(f):
                        close, fresh = v2.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * xfund.H, t0, nd)
                        fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), t0, nd)
                        daily_ = v2.Daily.build(close, fresh, fs, n)
            row.append(daily_)
        series.append(row)
    return xfund.Universe(keys, list(vnames), series, t0, nd, 30, 0.9, 20)


def allowed_array(u, staked_by_month):
    days = pd.to_datetime(u.t0 + np.arange(u.nd) * DAY, unit="ms").strftime("%Y-%m")
    out = np.zeros((u.nd, len(u.keys)), bool)
    for d, m in enumerate(days):
        s = staked_by_month.get(m, set())
        out[d] = [k in s for k in u.keys]
    return out


def run_books(u, allowed, d0):
    """Daily table (date, <book>_<col>) of FIX (long hyperliquid, short the universe's other venue) and R275 on the
    same two venues, and the trades."""
    hl = u.names.index("hyperliquid")
    ot = 1 - hl
    bk = {"FIX": FixedBook([ot, hl], allowed, lo=hl, hi=ot), "R275": StakedR275([ot, hl], allowed)}
    parts, trades = [], []
    for name, book in bk.items():
        rows, tr = v3.replay(u, book, d0)
        for kc, c in COSTS.items():
            rows[f"net_{kc}"] = v3.net(rows, K, c)
            dep = np.maximum(rows.held.to_numpy(float), 1.0)
            rows[f"dep_{kc}"] = np.where(rows.held > 0, (rows.gross - c * rows.legs) / (2.0 * dep), np.nan)
        parts.append(rows.set_index("day").add_prefix(f"{name}_"))
        trades += [{"book": name, **t} for t in tr]
    t = pd.concat(parts, axis=1)
    t.insert(0, "date", pd.to_datetime(u.t0 + t.index.to_numpy() * DAY, unit="ms"))
    return t.reset_index(), pd.DataFrame(trades)


def t2_read(tab, w):
    z = tab[(tab.date >= pd.Timestamp(w[0], unit="ms")) & (tab.date < pd.Timestamp(w[1], unit="ms"))]
    mon = z.date.dt.strftime("%Y-%m").to_numpy()
    out = {}
    for k in COSTS:
        d = (z[f"FIX_net_{k}"] - z[f"R275_net_{k}"]).to_numpy(float) * 1e4
        out[f"FIX_minus_R275_{k}"] = read(d, mon)
        out[f"FIX_own_{k}"] = read(z[f"FIX_net_{k}"].to_numpy(float) * 1e4, mon)
        out[f"R275_own_{k}"] = read(z[f"R275_net_{k}"].to_numpy(float) * 1e4, mon)
        dep = z[f"FIX_dep_{k}"].to_numpy(float) * 1e4
        ok = np.isfinite(dep)
        out[f"FIX_deployed_{k}"] = read(dep[ok], mon[ok])
    out["FIX_funding_deployed"] = read((z.FIX_funding / (2.0 * np.maximum(z.FIX_held, 1))).to_numpy(float)[z.FIX_held > 0]
                                       * 1e4, mon[(z.FIX_held > 0).to_numpy()])
    out["FIX_held_mean"] = float(z.FIX_held.mean())
    out["R275_held_mean"] = float(z.R275_held.mean())
    out["FIX_legs_per_day"] = float(z.FIX_legs.mean())
    out["R275_legs_per_day"] = float(z.R275_legs.mean())
    b = dyn.bill(pd.DatetimeIndex(z.date))
    out["bill_bp_day"] = float(np.nanmean(b))
    return out


T2_PRIMARY = "binance"                 # Kraken funding before 2025-12-17 is not held (BLOCK on the board)
T2_LABELS = ["okx", "gate"]
T2_INSAMPLE_ONLY = ["kraken"]


def t2_universe(tr, short, t0, last, manifest=None):
    """Universe of the treatment's coins listed on `short` and on Hyperliquid's main dex, venues [short, hl]."""
    keys = sorted(set(tr.asset))
    sv = dyn.contract_map(short, set(keys))
    hl = dyn.contract_map("hyperliquid", set(keys))
    keys = [k for k in keys if k in sv and k in hl]
    return load_universe(keys, [short, "hyperliquid"], t0, last, manifest)


# ---------------------------------------------------------------- power (before the freeze; no OOS rate read)
def power():
    tr = treatment()
    sbm = {m: set(g.asset) for m, g in tr.groupby("month")}
    vs = venues()
    out = {"label": "power before the freeze: OOS availability without rates; dispersion from 2026-01..09 (in-sample, "
                    "read by R872/R893)", "venues": vs, "T1": {}, "T2": {}}
    for v in vs:
        av = window(daily(v, OOS[0], OOS[1], rates=False), OOS)
        av = av.assign(month=month_of(av["day"]))
        st = np.array([a in sbm.get(m, set()) for a, m in zip(av.asset, av.month)], bool)
        cnt = av.assign(st=st).groupby("day").st.agg(["sum", "size"])
        ok = cnt[(cnt["sum"] >= MIN_STAKED) & (cnt["size"] - cnt["sum"] >= MIN_UNSTAKED)]
        n_months = int(len(np.unique(month_of(ok.index.to_numpy())))) if len(ok) else 0
        f26 = daily(v, INS[0], INS[1])
        o26 = offsets(f26, sbm)
        row = {"oos_days_eligible": int(len(ok)), "oos_months_eligible": n_months,
               "oos_staked_coins_median": float(ok["sum"].median()) if len(ok) else 0.0}
        if len(o26) >= 30:
            mm = o26.groupby("month").offset.mean()
            sd_m = float(mm.std(ddof=1))
            row.update({"is_days": int(len(o26)), "is_months": int(len(mm)), "sd_month_mean_bp": sd_m,
                        "sd_daily_bp": float(o26.offset.std(ddof=1)),
                        "mde80_oos_bp_day": float(lpower.mde(sd_m, max(n_months, 1))) if n_months else math.inf})
        out["T1"][v] = row
        print(v, row, flush=True)
    # T2: dispersion of FIX - R275 on 2026 (warm-up 2025-12; no OOS row in these universes)
    t0, last = ms("2025-12-01"), ms("2026-09-30")
    for sv in [T2_PRIMARY] + T2_LABELS + T2_INSAMPLE_ONLY:
        u = t2_universe(tr, sv, t0, last)
        al = allowed_array(u, sbm)
        d0 = (ms("2026-01-01") - t0) // DAY
        tab, _ = run_books(u, al, d0)
        mon = tab.date.dt.strftime("%Y-%m")
        row = {"coins": list(u.keys)}
        for k in COSTS:
            d = (tab[f"FIX_net_{k}"] - tab[f"R275_net_{k}"]) * 1e4
            sd_m = float(d.groupby(mon).mean().std(ddof=1))
            row[k] = {"sd_month_mean_bp": sd_m, "mde80_30_months_bp_day": float(lpower.mde(sd_m, 30))}
        out["T2"][sv] = row
        print(sv, row["2x"], len(row["coins"]), flush=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out["T2"], indent=1))


# ---------------------------------------------------------------- run (once, after the freeze)
def run(dry=False):
    """The one read. dry=True runs every code path on 2026 rows only (2026-01..04 as 'oos', 05..09 as 'in-sample'),
    checks nothing against the PREREG and writes nothing: a crash test before the freeze."""
    global OOS, INS
    if dry:
        OOS, INS = (ms("2026-01-01"), ms("2026-05-01")), (ms("2026-05-01"), CUT)
        t0_books = ms("2025-12-08")
        res_dir = Path("/projects/sandbox/tmp_hedgemap_dry")
        sha = "dry"
    else:
        t0_books = ms("2023-04-01")
        sha = prereg.verify(PREREG)
        res_dir = LANE / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    if not dry:
        try:
            (res_dir / ".read_started").touch(exist_ok=False)
        except FileExistsError:
            sys.exit("already started once: this lane is read one time")
    tr = treatment()
    sbm = {m: set(g.asset) for m, g in tr.groupby("month")}
    pbm = {m: pos_set(m) for m in MONTHS}
    rate = {(r.month, r.asset): r.s_bp for r in tr.itertuples()}
    vs = venues()
    res = {"prereg_sha256": sha, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "T1": {}, "T1b": {}, "T1c": {}, "T1d": {}, "T3": {}}
    fds, daily_rows = {}, []
    for v in vs:
        f = daily(v, OOS[0], CUT)
        f = f[(f.day < OOS[1] // DAY) | (f.day >= INS[0] // DAY)]          # 2025-12 is neither window
        fds[v] = f.assign(venue=v)
        o = offsets(f, sbm)
        oc = offsets(f, pbm)
        daily_rows.append(o.assign(venue=v, label="T1"))
        daily_rows.append(oc.assign(venue=v, label="T1c"))
        for lab, x in (("T1", o), ("T1c", oc)):
            res[lab][v] = {w: (read(window(x, ww).offset, window(x, ww).month) if len(window(x, ww)) >= 3 else None)
                           for w, ww in (("oos", OOS), ("in_sample_2026", INS))}
        co = coin_offsets(f, sbm)
        co = window(co, OOS)
        if len(co):
            cm = co.groupby(["asset", "month"]).off.mean().reset_index()
            cm["s"] = [rate.get((m, a), math.nan) for a, m in zip(cm.asset, cm.month)]
            cm = cm.dropna()
            if len(cm) >= 10 and cm.s.std() > 0:
                X = np.column_stack([np.ones(len(cm)), cm.s.to_numpy(float)])
                y = cm.off.to_numpy(float)
                b = np.linalg.lstsq(X, y, rcond=None)[0]
                e = y - X @ b
                XtXi = np.linalg.inv(X.T @ X)
                meat = sum(np.outer(X[g].T @ e[g], X[g].T @ e[g]) for g in
                           [np.flatnonzero(cm.month.to_numpy() == m) for m in cm.month.unique()])
                G = cm.month.nunique()
                V = XtXi @ meat @ XtXi * G / max(G - 1, 1)
                res["T1d"][v] = {"coin_months": int(len(cm)), "slope": float(b[1]), "se": float(math.sqrt(V[1, 1])),
                                 "t": float(b[1] / math.sqrt(V[1, 1]))}
        print(v, res["T1"][v], flush=True)
    rel = relative(list(fds.values()))
    for v in vs:
        r = offsets(rel[rel.venue == v][["asset", "day", "f_bp"]], sbm, MIN_STAKED, MIN_STAKED)
        daily_rows.append(r.assign(venue=v, label="T1b"))
        res["T1b"][v] = {w: (read(window(r, ww).offset, window(r, ww).month) if len(window(r, ww)) >= 3 else None)
                         for w, ww in (("oos", OOS), ("in_sample_2026", INS))}
    dly = pd.concat(daily_rows, ignore_index=True)
    dly.to_csv(res_dir / "offsets_daily.csv.gz", index=False, float_format="%.6g", lineterminator="\n",
               compression={"method": "gzip", "mtime": 0})
    # ranking and the T1 verdict
    oos = {v: r["oos"] for v, r in res["T1"].items() if r["oos"] is not None and r["oos"]["months"] >= 6}
    rank = sorted(oos, key=lambda v: oos[v]["mean_bp_day"])
    res["T1_ranking_oos"] = [(v, round(oos[v]["mean_bp_day"], 3), round(oos[v]["t"], 2), oos[v]["months"]) for v in rank]
    hl = res["T1"].get("hyperliquid", {}).get("oos")
    res["T1_verdict"] = ("REPLICATED" if hl and hl["mean_bp_day"] < 0 and hl["t"] <= -T_MIN else
                         ("WRONG_SIGN" if hl and hl["mean_bp_day"] > 0 and hl["t"] >= T_MIN else "NOT_REPLICATED"))
    res["T1_hl_most_negative_oos"] = bool(rank and rank[0] == "hyperliquid")
    # T3: half-years, raw (T1) and venue-relative (T1b) offsets
    for lab in ("T1", "T1b"):
        t1 = dly[dly.label == lab].copy()
        hy = pd.to_datetime(t1.day * DAY, unit="ms")
        t1["half"] = hy.dt.year.astype(str) + np.where(hy.dt.month <= 6, "H1", "H2")
        for h, g in t1.groupby("half"):
            by = {v: (round(float(x.offset.mean()), 3), int(len(x))) for v, x in g.groupby("venue") if len(x) >= 30}
            res["T3"][f"{lab} {h}"] = {"by_venue": by, "most_negative": min(by, key=lambda v: by[v][0]) if by else None}
    # T2: FIX vs R275 per pair (short venue + hyperliquid); Kraken only from 2025-12-17 (2026 in-sample view)
    man, res["T2"], tabs, trs = [], {}, [], []
    t0 = t0_books
    for sv in [T2_PRIMARY] + T2_LABELS + T2_INSAMPLE_ONLY:
        u = t2_universe(tr, sv, t0, ms("2026-09-30"), man)
        al = allowed_array(u, sbm)
        d0 = (OOS[0] - t0) // DAY
        tab, trades = run_books(u, al, d0)
        tabs.append(tab.assign(pair=f"{sv}+hyperliquid"))
        trs.append(trades.assign(pair=f"{sv}+hyperliquid"))
        r = {"coins": list(u.keys), "in_sample_2026": t2_read(tab, INS)}
        if sv not in T2_INSAMPLE_ONLY:
            r["oos"] = t2_read(tab, OOS)
            z = tab[(tab.date >= pd.Timestamp(OOS[0], unit="ms")) & (tab.date < pd.Timestamp(OOS[1], unit="ms"))]
            dd = (z["FIX_net_2x"] - z["R275_net_2x"]) * 1e4
            r["oos_by_year_2x"] = {int(y): float(x.mean()) for y, x in dd.groupby(z.date.dt.year)}
        r["exit_reasons"] = {b: trades[trades.book == b].reason.value_counts().to_dict() for b in ("FIX", "R275")
                             if len(trades)}
        res["T2"][sv] = r
        print(sv, json.dumps({k: r.get("oos", {}).get(k) for k in ("FIX_minus_R275_2x", "FIX_deployed_2x")},
                             default=float), flush=True)
    pd.concat(tabs).to_csv(res_dir / "t2_daily.csv.gz", index=False, float_format="%.7g", lineterminator="\n",
                           compression={"method": "gzip", "mtime": 0})
    pd.concat(trs).to_csv(res_dir / "t2_trades.csv.gz", index=False, float_format="%.7g", lineterminator="\n",
                          compression={"method": "gzip", "mtime": 0})
    pd.DataFrame(man).drop_duplicates(["venue", "symbol", "kind"]).to_csv(res_dir / "t2_inputs.csv", index=False,
                                                                       lineterminator="\n")
    o = res["T2"][T2_PRIMARY]["oos"]
    c2, own2 = o["FIX_minus_R275_2x"], o["FIX_deployed_2x"]
    res["T2_verdict"] = ("PASS0" if c2["mean_bp_day"] > 0 and c2["t"] >= T_MIN and own2["mean_bp_day"] > o["bill_bp_day"]
                         else ("HARM0" if c2["t"] <= -T_MIN else "NULL0"))
    res["M1262_falsifier_fix_net_2x_le_0"] = bool(own2["mean_bp_day"] <= 0)
    (res_dir / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: res[k] for k in ("T1_verdict", "T1_ranking_oos", "T1_hl_most_negative_oos", "T2_verdict")},
                     indent=1, default=float))


def main(argv):
    cmd = argv[0] if argv else ""
    {"treat": treat, "power": power, "run": run, "dry": lambda: run(dry=True)}.get(cmd, lambda: sys.exit(__doc__))()


if __name__ == "__main__":
    main(sys.argv[1:])
