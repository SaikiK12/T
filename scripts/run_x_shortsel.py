"""x_shortsel_v1 (R877): does R275's carry book earn more on coins whose only EU-regulated short is Kraken's perp?
(SHORTSEL, 2026-12-23; H-SCARCE, M1260 = MENDELEEV2's candidate K25)

H-SCARCE: where Kraken's perp is the only EU-regulated way to hold a leveraged position, Kraken's EEA flow has nowhere
else to go, so Kraken's funding is pushed further from the world in both directions; |D| (D = Kraken minus Hyperliquid
funding) is larger and more persistent there, and R275's rule earns more per capital-day on `only_k` coins.

Steps (see experiments/x_shortsel_v1/PREREG.md):
- power: outcome-only and treatment-only dispersions, and placebo books on random coin sets (no statistic that links
  D, |D| or a book's P&L to only_k) -> power.json. Run before the freeze.
- run (gate 0, seen rows < 2026-10-01 filtered at read time): T1 books on all / only_k / not only_k (+ labels), T3
  labels on coin-month |D| -> results/summary.json, results/daily.csv, results/coin_month.csv. Verifies the PREREG.
- forward (T2, decisive): the frozen only_k book minus the all-coins book on 2026-10-01..2027-06-29, read on or after
  2027-06-30T01:00Z from a forward root (R509's layout) spliced to the seen archive -> results/forward.json.

Paper only: public data already held; nothing here can place an order or read a key.

usage: python scripts/run_x_shortsel.py power|run
       python scripts/run_x_shortsel.py forward --root data/xfund_eea_fwd [--layout carrylane]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg, xfund  # noqa: E402

LANE = ROOT / "experiments" / "x_shortsel_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
POOL = ROOT / "data" / "allvenue_funding"
FUND = POOL / "panel_funding_hourly.parquet"
TREAT = ROOT / "experiments" / "x_shortcon_v1" / "treatment.csv"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
HD = ROOT / "data" / "hedge_demand_20261223" / "panel_day.csv.gz"     # second source for Kraken perp USD volume

DAY, H = xfund.DAY, xfund.H
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)
CUT_MS = 1_790_812_800_000                  # 2026-10-01 00:00 UTC: no row at or after this is read in power/run
assert CUT_MS == ms("2026-10-01")
T0 = ms("2025-11-01")                       # day axis start (price history for the 30-day identity guard)
LAST = ms("2026-09-30")                     # last day instant of the seen axis; last interval 09-29 -> 09-30
VENUES = ["kraken", "hyperliquid"]
L, TH, K_REF, N_REF = 14, 0.05, 20, 111      # R275's L14d th5% K20, set on R508's 111-coin table
COSTS = {"1x": 7e-4, "2x": 14e-4, "3x": 21e-4}
VOL_MONTH = ("2025-12-01", "2025-12-31")    # pre-window month for the volume match (prices and volumes only)
WINDOWS = {"whole": None, "y2026": "2026-01-01", "last3": "2026-07-01"}
QUARTERS = {"2026Q1": ("2026-01-01", "2026-04-01"), "2026Q2": ("2026-04-01", "2026-07-01"),
            "2026Q3": ("2026-07-01", "2026-10-01")}
MARGIN_CAVEAT = ("PF_CAKEUSD", "PF_MELANIAUSD", "PF_MNTUSD", "PF_WUSD")   # R895 second source: margin page vs API
FWD_FIRST, FWD_LAST_DAY = "2026-10-01", "2027-06-30"   # decisions 2026-10-01..2027-06-29, last close 06-30 00:00
FWD_READ_AFTER = ms("2027-06-30") + H                 # the 06-30 00:00 bar and settlement are complete
FWD_WARM = ms("2026-08-15")                           # seen rows spliced in for the lookback and the guard
SEED = 20261223
N_DRAWS = 80
TBILL, BAR = 1.13, 1.52


# ---------------------------------------------------------------- pure functions (tests/test_x_shortsel.py)
def k_slots(n, k_ref=K_REF, n_ref=N_REF):
    """Slots for a universe of n coins: R275's slot density (20 per 111 coins), rounded half up, at least 1."""
    return max(1, int(math.floor(k_ref * n / n_ref + 0.5)))


def week_t(x, dates):
    """Mean, week-clustered SE (CR1, ISO weeks starting Monday) and t of a daily series."""
    x = np.asarray(x, float)
    d = pd.DatetimeIndex(pd.to_datetime(dates))
    n = len(x)
    if n < 2:
        return float("nan"), float("nan"), float("nan"), 0
    m = float(x.mean())
    wk = ((d - pd.Timestamp("2025-01-06")).days // 7).to_numpy()
    g = pd.Series(x - m).groupby(wk).sum().to_numpy()
    G = len(g)
    se = math.sqrt(float((g ** 2).sum()) * G / (G - 1)) / n if G > 1 else float("nan")
    return m, se, (m / se if se and se > 0 else float("nan")), int(G)


def net_bp(rows, k, cost):
    """R275's daily net per unit of book capital (2 legs x k slots), in bp/day."""
    return (rows["gross"] - cost * rows["legs"]) / (2.0 * k) * 1e4


def per_position_bp(rows, cost):
    """Net per deployed capital-day: sum(gross - cost x legs) / (2 x sum of held pair-days), bp/day (label)."""
    held = float(rows["held"].sum())
    return float((rows["gross"] - cost * rows["legs"]).sum() / (2.0 * held) * 1e4) if held > 0 else float("nan")


def t2_decide(diff_mean, diff_t, onlyk_mean):
    """T2's frozen rule at 14 bp per leg: PASS if the difference > 0 with t >= 2 and the only_k book's net > 0."""
    ok = diff_mean > 0 and diff_t >= 2.0 and onlyk_mean > 0
    return "PASS" if ok else "FAIL"


def match_controls(treated, pool, logvol):
    """Greedy nearest neighbour on log volume without replacement, treated coins from thinnest to thickest."""
    free = [c for c in pool if np.isfinite(logvol.get(c, np.nan))]
    out = {}
    for c in sorted([c for c in treated if np.isfinite(logvol.get(c, np.nan))], key=lambda c: logvol[c]):
        if not free:
            break
        j = min(free, key=lambda z: (abs(logvol[z] - logvol[c]), z))
        out[c] = j
        free.remove(j)
    return out


class Sub(xfund.Universe):
    """A sub-universe of `parent` (coins `idx`) that shares the parent's identity-guard cache."""

    def __init__(self, parent, idx):
        idx = list(idx)
        super().__init__([parent.keys[i] for i in idx], parent.names, [parent.series[i] for i in idx], parent.t0,
                         parent.nd, parent.corr_days, parent.corr_min, parent.corr_obs)
        self.parent, self.idx = parent, idx

    def corr_ok(self, c, a, b, d):
        return self.parent.corr_ok(self.idx[c], a, b, d)


def run_book(u, k, w0):
    """R275's book (lab.xfund, unchanged) on universe u with k slots, days [w0, nd - 1)."""
    rows, trades = xfund.replay(u, xfund.Book([0, 1], L, TH, k), w0)
    rows["date"] = pd.to_datetime(u.t0 + rows["day"].astype(np.int64) * DAY, unit="ms")
    return rows, trades


def build_universe(table, prices, funding, t0, nd):
    """xfund.Universe over `table` (key, kraken, hyperliquid); prices[v][sym] = (t, close, volume) daily bars with t
    the bar open; funding[v][sym] = (t, rate) settlements."""
    series = []
    f64 = lambda s: np.asarray(s, np.float64)
    for _, r in table.iterrows():
        row = []
        for v in VENUES:
            b, f = prices[v].get(r[v]), funding[v].get(r[v])
            if b is None or f is None or not len(b) or not len(f):
                row.append(None)
                continue
            close, fresh = xfund.daily_prices(f64(b["t"]), f64(b["close"]), f64(b["volume"]), 24 * H, t0, nd)
            fs, n = xfund.daily_funding(f64(f["t"]), f64(f["rate"]), t0, nd)
            row.append(xfund.Daily.build(close, fresh, fs, n))
        series.append(row)
    return xfund.Universe(table["key"].tolist(), list(VENUES), series, t0, nd, 30, 0.9, 20)


def book_cells(rows, k, windows=WINDOWS):
    """{window: {cost: (mean, se, t, weeks)}} of a book's daily net."""
    out = {}
    for w, lo in windows.items():
        r = rows if lo is None else rows[rows["date"] >= pd.Timestamp(lo)]
        out[w] = {c: week_t(net_bp(r, k, cv), r["date"]) for c, cv in COSTS.items()}
    return out


def diff_cells(ra, ka, rb, kb, windows=WINDOWS):
    """{window: {cost: (mean, se, t, weeks)}} of book a minus book b, day by day (same days)."""
    out = {}
    m = ra[["day", "date"]].copy()
    for w, lo in windows.items():
        sel = m["date"] >= pd.Timestamp(lo) if lo is not None else np.ones(len(m), bool)
        out[w] = {c: week_t((net_bp(ra, ka, cv) - net_bp(rb, kb, cv))[sel], m["date"][sel])
                  for c, cv in COSTS.items()}
    return out


# ---------------------------------------------------------------- data (seen rows only, filtered at read time)
def symbol_table():
    s = pd.read_csv(SYMBOLS)
    t = pd.read_csv(TREAT)
    return s[s["kraken"].isin(set(t["symbol"]))].reset_index(drop=True), t


def read_prices(syms, venue, lo=T0 - 5 * DAY, cut=CUT_MS):
    out = {}
    for s in syms:
        p = POOL / venue / "bars" / f"{s}.parquet"
        if p.exists():
            b = pq.read_table(p, columns=["t", "close", "volume"], filters=[("t", ">=", lo), ("t", "<", cut)]).to_pandas()
            assert not len(b) or b["t"].max() < cut
            out[s] = b
    return out


def read_funding(lo=T0, cut=CUT_MS):
    """{venue: {symbol: (t, rate)}} from the panel, guard pass, HL main dex; rows < cut filtered in pyarrow."""
    tab = pq.read_table(FUND, columns=["venue", "symbol", "hour", "rate_per_hour", "interval_h"],
                        filters=[("hour", ">=", lo), ("hour", "<", cut), ("venue", "in", VENUES),
                                 ("guard", "=", "pass")]).to_pandas()
    assert tab["hour"].max() < cut
    tab = tab[~((tab["venue"] == "hyperliquid") & tab["symbol"].str.contains(":"))]
    tab["rate"] = tab["rate_per_hour"] * tab["interval_h"]
    out = {v: {} for v in VENUES}
    for (v, s), g in tab.groupby(["venue", "symbol"]):
        out[v][s] = g[["hour", "rate"]].rename(columns={"hour": "t"}).sort_values("t").reset_index(drop=True)
    return out, tab["interval_h"].value_counts().to_dict()


def usd_volume(prices):
    """{symbol: frame(day_ms, usd)} daily USD volume = base volume x close (bars' volume is in base units)."""
    return {s: pd.DataFrame({"t": b["t"].to_numpy(), "usd": (b["volume"] * b["close"]).to_numpy()})
            for s, b in prices.items()}


def month_log_vol(vol, lo, hi):
    out = {}
    for s, v in vol.items():
        x = v[(v["t"] >= ms(lo)) & (v["t"] < ms(hi))]["usd"]
        out[s] = float(np.log(x.mean())) if len(x) and x.mean() > 0 else float("nan")
    return out


def load_seen():
    table, treat = symbol_table()
    prices = {v: read_prices(table[v].tolist(), v) for v in VENUES}
    funding, intervals = read_funding()
    nd = (LAST - T0) // DAY + 1
    u = build_universe(table, prices, funding, T0, nd)
    return u, table, treat, prices, intervals


def sets_from_treatment(table, treat, month):
    t = treat[treat["month"] == month].set_index("symbol")
    on = [i for i, s in enumerate(table["kraken"]) if s in t.index and int(t.loc[s, "only_k"]) == 1]
    off = [i for i, s in enumerate(table["kraken"]) if s in t.index and int(t.loc[s, "only_k"]) == 0]
    return on, off


# ---------------------------------------------------------------- power (before the freeze; no only_k link)
def power():
    import run_x_shortcon as sc
    t_start = time.time()
    u, table, treat, prices, intervals = load_seen()
    w0 = xfund.window_start(u, [0, 1], L)
    n_all = len(table)
    k_all = k_slots(n_all)
    rows_all, trades_all = run_book(u, k_all, w0)
    on_jan, _ = sets_from_treatment(table, treat, "2026-01")
    on_sep, _ = sets_from_treatment(table, treat, "2026-09")
    sizes = {"T1_only_k_jan": len(on_jan), "T1_not_only_k_jan": n_all - len(on_jan), "T2_only_k_sep": len(on_sep)}
    kvol = month_log_vol(usd_volume(prices["kraken"]), *VOL_MONTH)
    lv = np.array([kvol.get(s, np.nan) for s in table["kraken"]])
    thin_pool = [i for i in np.argsort(np.where(np.isfinite(lv), lv, np.inf))[: n_all // 2]]
    rng = np.random.default_rng(SEED)
    out = {"n_all": n_all, "k_all": k_all, "w0": str(rows_all["date"].iloc[0].date()),
           "last_day": str(rows_all["date"].iloc[-1].date()), "book_days": int(len(rows_all)),
           "funding_interval_h": {str(k): int(v) for k, v in intervals.items()},
           "coins_with_both_series": int(sum(all(x is not None for x in r) for r in u.series)),
           "sizes": sizes, "k": {k: k_slots(v) for k, v in sizes.items()}, "placebo": {}}
    # the all-coins book (no only_k link): its 14 bp series and its level, for scale
    a14 = net_bp(rows_all, k_all, COSTS["2x"])
    out["all_book_2x"] = dict(zip(["mean", "se", "t", "weeks"], week_t(a14, rows_all["date"])))
    for name, n in (("size27", sizes["T1_only_k_jan"]), ("size13", sizes["T2_only_k_sep"])):
        for kind, pool in (("uniform", list(range(n_all))), ("thin_half", thin_pool)):
            ses, sds, means = [], [], []
            for _ in range(N_DRAWS):
                idx = sorted(rng.choice(pool, size=min(n, len(pool)), replace=False).tolist())
                k = k_slots(len(idx))
                r, _ = run_book(Sub(u, idx), k, w0)
                dif = net_bp(r, k, COSTS["2x"]) - a14
                m, se, _, _ = week_t(dif, r["date"])
                ses.append(se)
                sds.append(float(dif.std()))
                means.append(m)
            se = float(np.median(ses))
            out["placebo"][f"{name}_{kind}"] = {
                "n": n, "k": k_slots(n), "draws": N_DRAWS, "median_week_se": se, "median_daily_sd": float(np.median(sds)),
                "sd_of_draw_means": float(np.std(means)), "mde80_bp_day": 2.8 * se,
                "power_at_2bp": float(_power(2.0, se)), "power_at_1.52bp": float(_power(BAR, se))}
    # T3 |D| power: outcome-only and treatment-only coin-level dispersions (SHORTCON's formula)
    fd = sc.daily_funding()
    d = sc.gap_daily(fd)
    cm = d.groupby(["asset", "month"]).agg(D=("D", "mean"), days=("day", "size")).reset_index()
    cm = cm[(cm["days"] >= sc.MIN_DAYS) & cm["month"].isin(sc.MONTHS)]
    cm["absD"] = cm["D"].abs()
    sym_of = treat.drop_duplicates("asset").set_index("asset")["symbol"]
    cm["symbol"] = cm["asset"].map(sym_of)
    cm = cm.dropna(subset=["symbol"])
    hvol = {s: v for s, v in usd_volume(prices["hyperliquid"]).items()}
    kv = usd_volume(prices["kraken"])
    hl_of = table.set_index("kraken")["hyperliquid"]
    lkv, lhv = [], []
    for _, r in cm.iterrows():
        lo = ms(r["month"] + "-01")
        hi = ms((pd.Timestamp(r["month"] + "-01") + pd.offsets.MonthBegin(1)).strftime("%Y-%m-%d"))
        k = kv.get(r["symbol"])
        h = hvol.get(hl_of.get(r["symbol"], ""))
        kx = k[(k["t"] >= lo) & (k["t"] < hi)]["usd"].mean() if k is not None else np.nan
        hx = h[(h["t"] >= lo) & (h["t"] < hi)]["usd"].mean() if h is not None else np.nan
        lkv.append(np.log(kx) if kx and kx > 0 else np.nan)
        lhv.append(np.log(hx) if hx and hx > 0 else np.nan)
    cm["log_kvol"], cm["log_hvol"] = lkv, lhv
    tr = treat[["symbol", "month", "only_k"]]
    cmt = cm.merge(tr, on=["symbol", "month"], how="inner")        # treatment used only for its own dispersion
    coin = cmt.groupby("symbol").agg(absD=("absD", "mean"), only_k=("only_k", "mean"), log_kvol=("log_kvol", "mean"),
                                     log_hvol=("log_hvol", "mean")).dropna()
    nC = len(coin)
    p3 = {}
    for lab_, ctrl in (("no_controls", []), ("volume_controls", ["log_kvol", "log_hvol"])):
        sdy = sc.resid_sd(coin, "absD", ctrl) if ctrl else float(coin["absD"].std())
        sdx = sc.resid_sd(coin, "only_k", ctrl) if ctrl else float(coin["only_k"].std())
        p3[lab_] = {"coins": nC, "sd_resid_absD": sdy, "sd_resid_only_k": sdx, "mde80_bp_day": sc.mde(sdy, sdx, nC)}
    out["T3_absD"] = p3
    out["T3_coin_months"] = int(len(cmt))
    out["T3_corr_only_k_log_kvol_coin"] = float(coin[["only_k", "log_kvol"]].corr().iloc[0, 1])
    # second source for the volume control: Kraken bars USD volume vs R862's panel_day vol_usd (2026-01, coin-days)
    out["volume_r862_same_bars"] = volume_check(kv)
    out["second_source_candles"] = second_source({v: {s: b[b["t"] < CUT_MS] for s, b in prices[v].items()} for v in VENUES})
    pr = {v: read_prices(pd.read_csv(SYMBOLS)[v].tolist(), v) for v in VENUES}
    out["r508_parity"] = r508_parity(pr, read_funding()[0])
    out["seconds"] = round(time.time() - t_start, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


def _power(effect, se):
    from scipy import stats
    return 1 - stats.norm.cdf(1.96 - effect / se) if se > 0 else float("nan")


KI = ROOT / "data" / "kraken_impact_20261223"     # second fetch of Kraken charts 1d and HL candleSnapshot 1d (< cut)
R508_DAILY = ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv"


def second_source(prices, lo="2026-01-01"):
    """Daily close and USD volume of the pool's bars against KRAKENIMPACT's separate fetch of each venue's own candles
    (requests bounded before 2026-10-01 by its provenance), 2026-01..09."""
    out = {}
    for v, sub, tk, ck, vk in (("kraken", "candles", "time", "close", "volume"), ("hyperliquid", "hl_candles", "t", "c", "v")):
        rows = []
        for s, b in prices[v].items():
            p = KI / sub / f"{s}.json"
            if not p.exists():
                continue
            c = pd.DataFrame(json.loads(p.read_text()).get("candles") or [])
            if not len(c) or tk not in c.columns:
                continue
            c = pd.DataFrame({"t": c[tk].astype(np.int64), "c2": c[ck].astype(float), "v2": c[vk].astype(float)})
            c = c[(c["t"] >= ms(lo)) & (c["t"] < CUT_MS)]
            m = b[b["t"] >= ms(lo)].merge(c, on="t")
            rows.append(m.assign(symbol=s))
        m = pd.concat(rows)
        m = m[(m["volume"] > 0) & (m["v2"] > 0)]
        rel = (m["close"] / m["c2"] - 1).abs()
        out[v] = {"coins": int(m["symbol"].nunique()), "coin_days": int(len(m)),
                  "close_rel_diff_median": float(rel.median()), "close_rel_diff_p99": float(rel.quantile(.99)),
                  "corr_log_volume": float(np.corrcoef(np.log(m["volume"]), np.log(m["v2"]))[0, 1]),
                  "volume_ratio_median": float((m["volume"] / m["v2"]).median())}
    return out


def r508_parity(prices, funding):
    """R508's own table (111 coins, K20) rebuilt from the pool against R508's committed daily net (kraken_hist data),
    the committed CSV streamed and cut at its first row dated 2026-10-01 or later."""
    s = pd.read_csv(SYMBOLS)
    nd = (LAST - T0) // DAY + 1
    u = build_universe(s, prices, funding, T0, nd)
    r, _ = run_book(u, K_REF, xfund.window_start(u, [0, 1], L))
    mine = pd.DataFrame({"date": r["date"].dt.strftime("%Y-%m-%d"), "mine": net_bp(r, K_REF, COSTS["1x"])})
    keep = []
    with open(R508_DAILY) as fh:
        head = fh.readline().rstrip("\n").split(",")
        for line in fh:
            x = dict(zip(head, line.rstrip("\n").split(",")))
            if x["date"] >= "2026-10-01":
                break
            keep.append((x["date"], float(x["net_1x"]) * 1e4))
    ref = pd.DataFrame(keep, columns=["date", "r508"])
    m = mine.merge(ref, on="date")
    return {"days": int(len(m)), "first": m["date"].min(), "mean_mine_1x": float(m["mine"].mean()),
            "mean_r508_1x": float(m["r508"].mean()), "corr_daily": float(m[["mine", "r508"]].corr().iloc[0, 1])}


def volume_check(kv, month=("2026-01-01", "2026-02-01")):
    p = pd.read_csv(HD, usecols=["coin", "day", "vol_usd"])
    assert p["day"].max() < CUT_MS // DAY
    p = p[(p["day"] >= ms(month[0]) // DAY) & (p["day"] < ms(month[1]) // DAY)]
    rows = []
    for s, v in kv.items():
        x = v[(v["t"] >= ms(month[0])) & (v["t"] < ms(month[1]))].assign(day=lambda z: z["t"] // DAY)
        y = p[p["coin"] == s]
        m = x.merge(y, on="day")
        rows.append(m[["usd", "vol_usd"]].assign(symbol=s))
    m = pd.concat(rows)
    m = m[(m["usd"] > 0) & (m["vol_usd"] > 0)]
    lr = np.log(m["usd"] / m["vol_usd"])
    return {"coin_days": int(len(m)), "coins": int(m["symbol"].nunique()),
            "corr_log": float(np.corrcoef(np.log(m["usd"]), np.log(m["vol_usd"]))[0, 1]),
            "median_log_ratio": float(lr.median()), "p10_p90_log_ratio": [float(lr.quantile(.1)), float(lr.quantile(.9))]}


# ---------------------------------------------------------------- run (gate 0; after the freeze)
def run():
    import run_x_shortcon as sc
    import kraken_who_pays as kw  # noqa: F401  (sc.pooled uses it)
    digest = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the gate-0 read runs once")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    u, table, treat, prices, _ = load_seen()
    w0 = xfund.window_start(u, [0, 1], L)
    syms = table["kraken"].tolist()
    on_jan, off_jan = sets_from_treatment(table, treat, "2026-01")
    on_sep, _ = sets_from_treatment(table, treat, "2026-09")
    books = {"all": list(range(len(table))), "only_k": on_jan, "not_only_k": off_jan, "only_k_sep": on_sep}
    kvol = month_log_vol(usd_volume(prices["kraken"]), *VOL_MONTH)
    lv = {i: kvol.get(s, np.nan) for i, s in enumerate(syms)}
    match = match_controls(on_jan, off_jan, lv)
    books["matched"] = sorted(match.values())
    res = {"prereg_sha256": digest, "w0": None, "sets": {}, "T1": {}, "labels": {}}
    rows = {}
    for b, idx in books.items():
        k = k_slots(len(idx))
        r, trades = run_book(Sub(u, idx), k, w0)
        rows[b] = (r, k, trades)
        res["sets"][b] = {"n": len(idx), "k": k, "coins": [syms[i] for i in idx], "trades": len(trades),
                          "held_share": float(r["held"].mean() / k)}
    res["w0"] = str(rows["all"][0]["date"].iloc[0].date())
    res["match"] = {"pairs": {syms[a]: syms[b] for a, b in match.items()},
                    "mean_logvol_treated": float(np.nanmean([lv[a] for a in match])),
                    "mean_logvol_matched": float(np.nanmean([lv[b] for b in match.values()]))}
    lvl = {b: book_cells(rows[b][0], rows[b][1]) for b in ("all", "only_k", "not_only_k")}
    res["T1"]["levels"] = lvl
    ra, ka = rows["all"][0], rows["all"][1]
    ro, ko = rows["only_k"][0], rows["only_k"][1]
    rn, kn = rows["not_only_k"][0], rows["not_only_k"][1]
    res["T1"]["only_k_minus_all"] = diff_cells(ro, ko, ra, ka)
    res["T1"]["only_k_minus_not"] = diff_cells(ro, ko, rn, kn)
    g = res["T1"]["only_k_minus_all"]["whole"]["2x"]
    res["T1"]["gate0"] = t2_decide(g[0], g[2], lvl["only_k"]["whole"]["2x"][0]) + "0"
    mn = res["T1"]["only_k_minus_not"]["whole"]["2x"]
    res["T1"]["m1260_book_rule"] = "beats" if mn[0] > 0 else "does_not_beat"
    # labels
    rm, km = rows["matched"][0], rows["matched"][1]
    res["labels"]["only_k_minus_matched_2x"] = {w: v["2x"] for w, v in diff_cells(ro, ko, rm, km).items()}
    rs, ks = rows["only_k_sep"][0], rows["only_k_sep"][1]
    res["labels"]["only_k_sep_level_whole"] = book_cells(rs, ks, {"whole": None})["whole"]
    res["labels"]["per_position_2x"] = {b: per_position_bp(rows[b][0], COSTS["2x"]) for b in ("all", "only_k", "not_only_k")}
    dq = {}
    for q, (lo, hi) in QUARTERS.items():
        sel = (ra["date"] >= pd.Timestamp(lo)) & (ra["date"] < pd.Timestamp(hi))
        dif = (net_bp(ro, ko, COSTS["2x"]) - net_bp(ra, ka, COSTS["2x"]))[sel]
        dq[q] = week_t(dif, ra["date"][sel])
    res["labels"]["decay_book_only_k_minus_all_2x"] = dq
    ca = {}
    for w, lo in WINDOWS.items():
        sel = ra["date"] >= pd.Timestamp(lo) if lo is not None else np.ones(len(ra), bool)
        ca[w] = week_t((net_bp(ro, ko, COSTS["3x"]) - net_bp(ra, ka, COSTS["2x"]))[sel], ra["date"][sel])
    res["labels"]["cost_asym_only_k_3x_minus_all_2x"] = ca
    daily = pd.DataFrame({"date": ra["date"].dt.strftime("%Y-%m-%d")})
    for b in rows:
        r, k, _ = rows[b]
        for c, cv in COSTS.items():
            daily[f"{b}_{c}"] = net_bp(r, k, cv).round(6).to_numpy()
        daily[f"{b}_held"] = r["held"].to_numpy()
    daily.to_csv(RES / "daily.csv", index=False)
    # T3 labels on the coin-month panel
    res["T3"] = t3(sc, table, treat, prices)
    res["trials"] = TRIALS
    (RES / "summary.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: res[k] for k in ("w0", "T1", "labels", "T3")}, indent=1, default=float)[:20000])


def t3(sc, table, treat, prices):
    from scipy.optimize import curve_fit
    fd = sc.daily_funding()
    d = sc.gap_daily(fd)
    sym_of = treat.drop_duplicates("asset").set_index("asset")["symbol"]
    d["symbol"] = d["asset"].map(sym_of)
    d = d.dropna(subset=["symbol"])
    cm = d.groupby(["symbol", "month"]).agg(D=("D", "mean"), D_raw=("D_raw", "mean"),
                                           mabsD=("D", lambda x: x.abs().mean()), days=("day", "size")).reset_index()
    cm = cm[(cm["days"] >= sc.MIN_DAYS) & cm["month"].isin(sc.MONTHS)].copy()
    cm["absD"] = cm["D"].abs()
    # the rule's own signal at the month start: trailing 14 days of D (>= 10 days)
    sig, dirs = [], []
    for _, r in cm.iterrows():
        m0 = ms(r["month"] + "-01") // DAY
        x = d[(d["symbol"] == r["symbol"]) & (d["day"] >= m0 - 14) & (d["day"] < m0)]["D"]
        if len(x) >= 10:
            sig.append(abs(float(x.mean())))
            dirs.append(float(np.sign(x.mean())))
        else:
            sig.append(np.nan)
            dirs.append(np.nan)
    cm["s14"], cm["dir"] = sig, dirs
    cm["carry"] = cm["dir"] * cm["D"]
    cm["carry_raw"] = cm["dir"] * cm["D_raw"]
    kv, hv = usd_volume(prices["kraken"]), usd_volume(prices["hyperliquid"])
    hl_of = table.set_index("kraken")["hyperliquid"]
    lk, lh = [], []
    for _, r in cm.iterrows():
        lo = ms(r["month"] + "-01")
        hi = ms((pd.Timestamp(r["month"] + "-01") + pd.offsets.MonthBegin(1)).strftime("%Y-%m-%d"))
        k, h = kv.get(r["symbol"]), hv.get(hl_of.get(r["symbol"], ""))
        kx = k[(k["t"] >= lo) & (k["t"] < hi)]["usd"].mean() if k is not None else np.nan
        hx = h[(h["t"] >= lo) & (h["t"] < hi)]["usd"].mean() if h is not None else np.nan
        lk.append(np.log(kx) if kx and kx > 0 else np.nan)
        lh.append(np.log(hx) if hx and hx > 0 else np.nan)
    cm["log_kvol"], cm["log_hvol"] = lk, lh
    cm = cm.merge(treat[["symbol", "month", "only_k"]], on=["symbol", "month"], how="inner")
    cm["only_k"] = cm["only_k"].astype(float)
    cm.rename(columns={"symbol": "asset"}).to_csv(RES / "coin_month.csv", index=False)
    m = cm.rename(columns={"symbol": "asset"})
    out = {"coin_months": int(len(m)), "coins": int(m["asset"].nunique())}
    cell = lambda y, xs: sc.pooled(m, y, xs)
    r0, n0, c0 = cell("absD", ["only_k"])
    r1, n1, c1 = cell("absD", ["only_k", "log_kvol", "log_hvol"])
    out["absD_only_k"] = {"b_se_t": r0["only_k"], "n": n0, "clusters": c0}
    out["absD_only_k_volume_controls"] = {"b_se_t": r1["only_k"], "log_kvol": r1["log_kvol"],
                                          "log_hvol": r1["log_hvol"], "n": n1, "clusters": c1}
    r2, _, _ = cell("mabsD", ["only_k"])
    r3, _, _ = cell("mabsD", ["only_k", "log_kvol", "log_hvol"])
    out["robust_mean_daily_absD"] = {"no_controls": r2["only_k"], "volume_controls": r3["only_k"]}
    r4, n4, c4 = cell("carry", ["s14", "only_k"])
    r5, _, _ = cell("carry_raw", ["s14", "only_k"])
    out["incremental"] = {"carry_on_s14_only_k": {"only_k": r4["only_k"], "s14": r4["s14"], "n": n4, "clusters": c4},
                          "robust_raw": {"only_k": r5["only_k"], "s14": r5["s14"]}}
    gaps = []
    for mo in sc.MONTHS:
        x = m[m["month"] == mo]
        gaps.append(float(x[x["only_k"] == 1]["absD"].mean() - x[x["only_k"] == 0]["absD"].mean()))
    out["monthly_absD_gap"] = dict(zip(sc.MONTHS, gaps))
    try:
        mi = np.arange(len(gaps), dtype=float)
        (A, lam), cov = curve_fit(lambda t, A, lam: A * np.exp(-lam * t), mi, np.array(gaps), p0=(gaps[0] or 1.0, 0.1),
                                  maxfev=20000)
        se = float(math.sqrt(cov[1, 1])) if np.isfinite(cov[1, 1]) else float("nan")
        out["half_life"] = {"A": float(A), "lambda_per_month": float(lam), "se": se,
                            "half_life_months": float(math.log(2) / lam) if lam > 0 else None,
                            "fitted": bool(lam > 0 and se > 0 and lam / se >= 2.0)}
    except Exception as e:  # noqa: BLE001 - a fit that does not converge is reported as not fitted
        out["half_life"] = {"fitted": False, "error": str(e)}
    out["verdicts"] = {
        "T3a_absD": "SUPPORTED" if r0["only_k"][0] > 0 and r0["only_k"][2] >= 2.0 else "NULL",
        "T3a_beyond_thinness": "SUPPORTED" if r1["only_k"][0] > 0 and r1["only_k"][2] >= 2.0 else "NULL",
        "T3b_incremental": "SUPPORTED" if r4["only_k"][0] > 0 and r4["only_k"][2] >= 2.0 else "NULL"}
    return out


# ---------------------------------------------------------------- forward read (T2, decisive)
def read_root(root, layout, syms_by_venue, lo, hi_prices, hi_funding):
    """Rows of a forward root: prices with lo <= t < hi_prices (bar open), funding with lo <= t <= hi_funding."""
    sub = {"carrylane": ("prices", "funding"), "archive": ("bars", "funding")}[layout]
    prices, funding = {v: {} for v in VENUES}, {v: {} for v in VENUES}
    for v in VENUES:
        for s in syms_by_venue[v]:
            p, f = Path(root) / v / sub[0] / f"{s}.parquet", Path(root) / v / sub[1] / f"{s}.parquet"
            if p.exists():
                prices[v][s] = pq.read_table(p, columns=["t", "close", "volume"],
                                             filters=[("t", ">=", lo), ("t", "<", hi_prices)]).to_pandas()
            if f.exists():
                funding[v][s] = pq.read_table(f, columns=["t", "rate"],
                                              filters=[("t", ">=", lo), ("t", "<=", hi_funding)]).to_pandas()
    return prices, funding


def splice(a, b):
    out = {}
    for v in VENUES:
        out[v] = {}
        for s in set(a[v]) | set(b[v]):
            x = pd.concat([z for z in (a[v].get(s), b[v].get(s)) if z is not None and len(z)], ignore_index=True)
            out[v][s] = x.drop_duplicates("t", keep="last").sort_values("t").reset_index(drop=True) if len(x) else x
    return out


def forward(root, layout="carrylane", now_ms=None, arch=None, out_dir=None, table=None, only_k=None, k_fn=k_slots,
            first=FWD_FIRST, last_day=FWD_LAST_DAY, warm=FWD_WARM, cut=CUT_MS, check_prereg=True):
    """T2: the frozen only_k book (2026-09 status) minus the all-coins book, 2x costs, decisions first..last_day-1.
    Seen rows (< cut) come from `arch` (default the pool's allvenue_funding, layout archive); rows >= cut from `root`."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if check_prereg:
        prereg.verify(PREREG)
    end = ms(last_day)
    if now_ms < end + H:
        raise SystemExit(f"T2 reads on or after {pd.Timestamp(end + H, unit='ms')} UTC; not before")
    out_dir = Path(out_dir or RES)
    out_dir.mkdir(parents=True, exist_ok=True)
    flag = out_dir / ".forward_read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: T2 is read once")
    flag.write_text(str(now_ms) + "\n")
    if table is None:
        table, treat = symbol_table()
        on, _ = sets_from_treatment(table, treat, "2026-09")
        only_k = [table["kraken"][i] for i in on]
    syms = {v: table[v].tolist() for v in VENUES}
    arch = arch or POOL
    pa, fa = read_root(arch, "archive", syms, warm, cut, cut - 1)
    pb, fb = read_root(root, layout, syms, cut, end, end)
    prices, funding = splice(pa, pb), splice(fa, fb)
    t0 = warm
    nd = (end - t0) // DAY + 1
    u = build_universe(table, prices, funding, t0, nd)
    w0 = (ms(first) - t0) // DAY
    idx_on = [i for i, s in enumerate(table["kraken"]) if s in set(only_k)]
    idx_all = list(range(len(table)))
    ka, ko = k_fn(len(idx_all)), k_fn(len(idx_on))
    ra, _ = run_book(Sub(u, idx_all), ka, w0)
    ro, _ = run_book(Sub(u, idx_on), ko, w0)
    res = {"first_day": str(ra["date"].iloc[0].date()), "last_day": str(ra["date"].iloc[-1].date()), "days": len(ra),
           "k_all": ka, "k_only_k": ko, "only_k": list(only_k), "cells": {}}
    for c, cv in COSTS.items():
        a, o = net_bp(ra, ka, cv), net_bp(ro, ko, cv)
        res["cells"][c] = {"all": week_t(a, ra["date"]), "only_k": week_t(o, ro["date"]),
                           "diff": week_t(o.to_numpy() - a.to_numpy(), ra["date"])}
    res["label_cost_asym_only_k_3x_minus_all_2x"] = week_t(net_bp(ro, ko, COSTS["3x"]).to_numpy()
                                                           - net_bp(ra, ka, COSTS["2x"]).to_numpy(), ra["date"])
    c2 = res["cells"]["2x"]
    res["T2"] = t2_decide(c2["diff"][0], c2["diff"][2], c2["only_k"][0])
    idx_c = [i for i in idx_on if table["kraken"][i] not in MARGIN_CAVEAT]
    if idx_c and len(idx_c) < len(idx_on):
        kc = k_fn(len(idx_c))
        rc, _ = run_book(Sub(u, idx_c), kc, w0)
        res["label_without_margin_caveat_2x"] = week_t(net_bp(rc, kc, COSTS["2x"]).to_numpy()
                                                       - net_bp(ra, ka, COSTS["2x"]).to_numpy(), ra["date"])
    res["T2b_absD"] = forward_absD(funding, table, only_k, first, end)
    (out_dir / "forward.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    return res


WINS_BP = (-87.76, 159.20)   # R895's frozen pooled 1st/99th percentiles of daily D (its PREREG, Units and sign)


def forward_absD(funding, table, only_k, first, end, wins=WINS_BP):
    """T2b: coin-month |mean D| (D = Kraken minus HL, bp/day, days with >= 20 hourly rows, clipped at R895's bounds,
    coin-months with >= 15 days) on the frozen only_k dummy, month FE, coin-clustered CR1."""
    import kraken_who_pays as kw
    rows, on = [], set(only_k)
    for _, r in table.iterrows():
        fk, fh = funding["kraken"].get(r["kraken"]), funding["hyperliquid"].get(r["hyperliquid"])
        if fk is None or fh is None or not len(fk) or not len(fh):
            continue

        def daily(f):
            x = f[(f["t"] >= ms(first)) & (f["t"] < end)]
            g = x.groupby(x["t"].astype(np.int64) // DAY)["rate"].agg(["sum", "count"])
            return g[g["count"] >= 20]["sum"] * 1e4

        D = (daily(fk) - daily(fh)).dropna().clip(*wins)
        if not len(D):
            continue
        df = pd.DataFrame({"day": D.index.to_numpy(), "D": D.to_numpy()})
        df["month"] = pd.to_datetime(df["day"] * DAY, unit="ms").dt.strftime("%Y-%m")
        cm = df.groupby("month").agg(D=("D", "mean"), days=("D", "size")).reset_index()
        cm = cm[cm["days"] >= 15].assign(asset=r["kraken"], only_k=float(r["kraken"] in on))
        rows.append(cm)
    if not rows:
        return {"verdict": "UNREADABLE"}
    m = pd.concat(rows, ignore_index=True)
    m["absD"] = m["D"].abs()
    X = np.column_stack([np.ones(len(m)), m["only_k"].to_numpy(float),
                         pd.get_dummies(m["month"], drop_first=True, dtype=float).to_numpy()])
    b, V, _ = kw.ols_cluster(m["absD"].to_numpy(float), X, m["asset"].to_numpy())
    se = math.sqrt(V[1, 1])
    t = b[1] / se if se > 0 else float("nan")
    return {"b": float(b[1]), "se": se, "t": float(t), "n": int(len(m)), "clusters": int(m["asset"].nunique()),
            "verdict": "SUPPORTED" if b[1] > 0 and t >= 2.0 else "NULL"}


TRIALS = 74   # PREREG "Multiplicity": T1 27 + 18 + labels 15; T2 1 + 4; T2b 1; T3 8


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["power", "run", "forward"])
    ap.add_argument("--root", default=str(ROOT / "data" / "xfund_eea_fwd"))
    ap.add_argument("--layout", default="carrylane", choices=["carrylane", "archive"])
    a = ap.parse_args(argv)
    if a.step == "power":
        power()
    elif a.step == "run":
        run()
    else:
        print(json.dumps(forward(a.root, a.layout), indent=1, default=float))


if __name__ == "__main__":
    main()
