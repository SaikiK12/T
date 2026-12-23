"""Runner for x_deepbid_v1 (R880): crash-window rule, 1h-tier deep-bid ladder on Kraken PF_ coins, daily book,
tape-tier plan and tape-tier/hedge analysis. Verifies the frozen PREREG first.

usage:
  python scripts/deepbid_run.py run          # events, 1h tier, book, tape plan -> experiments/x_deepbid_v1/results/
  python scripts/deepbid_run.py tape         # tape tier and hedge from data/deepbid_20261223 (after the fetches)
Reads only rows < 2026-10-01 (pyarrow filters at read time).
"""
import argparse
import hashlib
import io
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_deepbid_v1"
OUT = LANE / "results"
DATA = ROOT / "data" / "deepbid_20261223"
MARK1D = ROOT / "data" / "tail_evt_20261222" / "kraken_mark_1d"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
BTC1M = ROOT / "data" / "klines_1m" / "BTCUSDT.parquet"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
CUT_MS = 1790812800000                     # 2026-10-01T00:00:00Z
START_MS = 1647907200000                   # 2022-03-22T00:00:00Z, first PF_ mark candle
H_MS, D_MS = 3_600_000, 86_400_000
SEED = "20261223"

KS = (0.05, 0.10, 0.15, 0.20)
EXITS = ("1h", "4h", "24h", "target")
LEVS = (1, 2)
MULTS = (1, 2, 3)
MM = 0.05                                  # Kraken EEA maintenance margin (scripts/tail_evt_run.py:139)
LIQ_EXTRA = 0.00175                        # scripts/tail_evt_run.py:141
MAKER = 2e-4                               # Kraken Futures maker, lowest tier
TAKER_ALLIN = 18e-4                        # R510 measured Kraken leg-side cost (experiments/xfund_eea_fast/FINDINGS.md:45)
BIN_LEG = 11e-4                            # R701 taker cost per Binance leg-side (UNIT_RULES section 5)
LIVRET_BP = 1.70 / 365 * 100               # 0.466 bp/day tax-free
HURDLE_BP = LIVRET_BP / (1 - 0.314)        # 0.679 bp/day taxed-gross equivalent
CASH_BP = 1.13
STAKE_BP = 1.52
E1_DROP, E2_DROP, E2_MIN = 0.08, 0.15, 20
PRIMARY = (0.15, "4h", 1)


# ------------------------------------------------------------------------------------------------ money formulas
def liq_dist(L, mm=MM):
    """Adverse move that liquidates an isolated long at leverage L (lab.liquidation.iso_liq_move)."""
    return max(1.0 / L - mm, 0.0) / (1.0 - mm)


def rung_pnl(entry, exit_px, L, liquidated, mult, exit_maker, funding):
    """PnL per unit of rung notional: long from entry (maker) to exit, or a liquidation loss of 1/L + LIQ_EXTRA."""
    if liquidated:
        return -1.0 / L - LIQ_EXTRA - mult * MAKER
    cost = mult * (MAKER + (MAKER if exit_maker else TAKER_ALLIN))
    return exit_px / entry - 1.0 - cost - funding


def hedged_pnl(k_entry, k_exit, b_entry, b_exit, mult, funding):
    """Kraken long (maker in, taker out) against a Binance USD-M short (taker in and out), per unit notional."""
    r = (k_exit / k_entry - 1.0) - (b_exit / b_entry - 1.0)
    return r - mult * (MAKER + TAKER_ALLIN + 2 * BIN_LEG) - funding


def first_below(lows, price):
    """Index of the first value strictly below price, or -1."""
    idx = np.flatnonzero(lows < price)
    return int(idx[0]) if idx.size else -1


# ------------------------------------------------------------------------------------------------------- loading
def universe():
    return pd.read_csv(SYMBOLS)


def load_hourly(sym):
    t = ds.dataset(DATA / "kraken_trade_1h" / f"{sym}.parquet").to_table(filter=ds.field("time") < CUT_MS).to_pandas()
    t = t.sort_values("time").drop_duplicates("time")
    grid = np.arange(t.time.iloc[0], t.time.iloc[-1] + H_MS, H_MS)
    g = t.set_index("time").reindex(grid)
    g["close"] = g["close"].ffill()
    return g


def load_mark_open(sym):
    t = ds.dataset(MARK1D / f"{sym}.parquet").to_table(filter=ds.field("t") < CUT_MS, columns=["t", "open"]).to_pandas()
    return t.set_index("t")["open"]


def load_funding():
    f = ds.dataset(FUND).to_table(filter=(ds.field("venue") == "kraken") & (ds.field("settle_ms") < CUT_MS),
                                  columns=["asset", "symbol", "hour", "rate_per_hour", "settle_ms"]).to_pandas()
    unit = H_MS if f.hour.max() < 1e11 else 1
    f["t"] = f.hour * unit
    return {s: g.groupby("t").rate_per_hour.mean() for s, g in f.groupby("symbol")}, f


# -------------------------------------------------------------------------------------------------------- events
def btc_hourly():
    t = ds.dataset(BTC1M).to_table(filter=ds.field("t") < CUT_MS, columns=["t", "open", "low"]).to_pandas()
    t["h"] = t.t // H_MS * H_MS
    return t.groupby("h").agg(open=("open", "first"), low=("low", "min"))


def fwd_min(a, n):
    """min(a[i..i+n-1]) for each i (shorter at the end)."""
    s = pd.Series(a[::-1]).rolling(n, min_periods=1).min().to_numpy()[::-1]
    return s


def events(hourly):
    b = btc_hourly()
    e1 = b.index[(fwd_min(b.low.to_numpy(), 24) / b.open.to_numpy() - 1) <= -E1_DROP]
    drops = {}
    for sym, g in hourly.items():
        lo = g["low"].to_numpy()
        op = g["open"].to_numpy()
        ok = np.isfinite(lo)
        lo2 = np.where(ok, lo, np.inf)
        drops[sym] = pd.Series(fwd_min(lo2, 4) / op - 1, index=g.index)
    m = pd.DataFrame(drops)
    n = m.notna().sum(axis=1)
    med = m.median(axis=1)
    e2 = med.index[(n >= E2_MIN) & (med <= -E2_DROP)]
    flags = sorted(set(int(x) for x in e1) | set(int(x) for x in e2))
    wins, cur = [], None
    for h in flags:
        if cur and h - cur["last"] <= 24 * H_MS:
            cur["last"] = h
            cur["e1"] |= h in set(e1)
            cur["e2"] |= h in set(e2)
        else:
            if cur:
                wins.append(cur)
            cur = {"first": h, "last": h, "e1": h in set(e1), "e2": h in set(e2)}
    if cur:
        wins.append(cur)
    e1s, e2s = set(int(x) for x in e1), set(int(x) for x in e2)
    rows = []
    for w in wins:
        span = [h for h in flags if w["first"] <= h <= w["last"]]
        rows.append({"window": pd.Timestamp(w["first"], unit="ms").strftime("%Y-%m-%d"), "first_ms": w["first"],
                     "end_ms": w["last"] + 24 * H_MS, "flag_hours": len(span),
                     "e1": any(h in e1s for h in span), "e2": any(h in e2s for h in span),
                     "in_sample": w["first"] >= START_MS,
                     "btc_min24": float(min(fwd_min(b.low.to_numpy(), 24)[b.index.get_indexer([h])[0]] /
                                            b.open.iloc[b.index.get_indexer([h])[0]] - 1 for h in span
                                            if h in b.index)) if any(h in b.index for h in span) else np.nan,
                     "kr_median4": float(med.reindex(span).min()) if len(span) else np.nan})
    w = pd.DataFrame(rows)
    days = set()
    for r in w[w.in_sample].itertuples():
        d0, d1 = r.first_ms // D_MS * D_MS, (r.end_ms - 1) // D_MS * D_MS
        days |= {(d, r.window) for d in range(d0, d1 + D_MS, D_MS)}
    day_win = {}
    for d, name in sorted(days):
        day_win.setdefault(d, name)
    return w, day_win


# ------------------------------------------------------------------------------------------------------ 1h tier
def simulate_coin(sym, g, mark, fund):
    """Every (day, k, exit, L, mult) fill of one coin on the 1h tier; returns a list of dict rows."""
    times = g.index.to_numpy()
    lo, hi, cl = g["low"].to_numpy(), g["high"].to_numpy(), g["close"].to_numpy()
    lo_f = np.where(np.isfinite(lo), lo, np.inf)
    hi_f = np.where(np.isfinite(hi), hi, -np.inf)
    fr = fund.reindex(times).fillna(0.0).to_numpy() if fund is not None else np.zeros(len(times))
    pos = {int(t): i for i, t in enumerate(times)}
    out, listed = [], []
    for d, M in mark.items():
        d = int(d)
        if d < START_MS or d not in pos or not np.isfinite(M) or M <= 0:
            continue
        i0 = pos[d]
        if i0 + 24 > len(times):
            continue
        listed.append(d)
        day_lo = lo_f[i0:i0 + 24]
        for k in KS:
            P = M * (1 - k)
            j = first_below(day_lo, P)
            if j < 0:
                continue
            f = i0 + j
            T = M * (1 - k / 2)
            for ex in EXITS:
                if ex == "target":
                    span_hi = hi_f[f + 1:f + 25]
                    jt = np.flatnonzero(span_hi > T)
                    if jt.size:
                        e, px, mk = f + 1 + int(jt[0]), T, True
                    else:
                        e, px, mk = f + 24, None, False
                else:
                    e, px, mk = f + int(ex[:-1]), None, False
                if e >= len(times):
                    continue
                if px is None:
                    px = cl[e]
                path_lo = np.min(lo_f[f:e + 1])
                fund_paid = float(fr[f + 1:e + 1].sum())
                for L in LEVS:
                    liq = path_lo <= P * (1 - liq_dist(L))
                    for m in MULTS:
                        out.append((sym, d, k, ex, L, m, int(times[f]), int(times[e]),
                                    rung_pnl(P, px, L, liq, m, mk, fund_paid), px / P - 1, bool(liq), fund_paid))
    return out, listed


def book(fills, listed_n, day_win):
    """Daily return on reserved capital (bp/day) per variant over every calendar day with a listed coin."""
    days = np.array(sorted(listed_n))
    res, daily = [], {}
    for (k, ex, L, m), g in fills.groupby(["k", "exit", "L", "mult"]):
        s = g.groupby("day").pnl.sum()
        gross = g.groupby("day").gross.sum()
        cap = pd.Series(listed_n).reindex(days) / L
        r = (s.reindex(days).fillna(0.0) / cap * 1e4)
        rg = (gross.reindex(days).fillna(0.0) / cap * 1e4)
        daily[(k, ex, L, m)] = r
        n = len(r)
        mu, sd = r.mean(), r.std(ddof=1)
        crash = np.array([d in day_win for d in days])
        sk = float(((r - mu) ** 3).mean() / sd ** 3) if sd > 0 else float("nan")
        gpos = rg.sum()
        res.append({"k": k, "exit": ex, "L": L, "mult": m, "days": n, "fill_days": int((s.reindex(days).fillna(0) != 0).sum()),
                    "fills": len(g), "liquidations": int(g.liq.sum()), "mean_bp": mu, "sd_bp": sd,
                    "t": mu / sd * math.sqrt(n) if sd > 0 else float("nan"),
                    "t_vs_hurdle": (mu - HURDLE_BP) / sd * math.sqrt(n) if sd > 0 else float("nan"),
                    "excess_cash_bp": mu - CASH_BP, "excess_hurdle_bp": mu - HURDLE_BP, "skew": sk,
                    "worst_day_bp": float(r.min()), "best_day_bp": float(r.max()),
                    "worst_day": pd.Timestamp(int(days[int(np.argmin(r.to_numpy()))]), unit="ms").strftime("%Y-%m-%d"),
                    "crash_days": int(crash.sum()), "crash_mean_bp": float(r[crash].mean()),
                    "ordinary_mean_bp": float(r[~crash].mean()),
                    "crash_share_gross": float(rg[crash].sum() / gpos) if gpos != 0 else float("nan"),
                    "mean_fill_ret": float(g.pnl.mean()), "mean_fill_gross": float(g.gross.mean())})
    return pd.DataFrame(res), daily


def run(a):
    prereg.verify(LANE / "PREREG.md")
    OUT.mkdir(parents=True, exist_ok=True)
    u = universe()
    fund, _ = load_funding()
    hourly, marks = {}, {}
    for sym in u.kraken:
        hourly[sym] = load_hourly(sym)
        marks[sym] = load_mark_open(sym)
    w, day_win = events(hourly)
    w.to_csv(OUT / "windows.csv", index=False)
    print(w.to_string())
    rows, listed = [], {}
    for sym in u.kraken:
        r, ld = simulate_coin(sym, hourly[sym], marks[sym], fund.get(sym))
        rows += r
        for d in ld:
            listed[d] = listed.get(d, 0) + 1
    fills = pd.DataFrame(rows, columns=["symbol", "day", "k", "exit", "L", "mult", "fill_ms", "exit_ms", "pnl",
                                        "gross", "liq", "funding"])
    fills.to_csv(OUT / "fills_1h.csv.gz", index=False)
    res, daily = book(fills, listed, day_win)
    res.to_csv(OUT / "variants.csv", index=False)
    prim = res[(res.k == PRIMARY[0]) & (res.exit == PRIMARY[1]) & (res.L == PRIMARY[2]) & (res.mult == 2)].iloc[0]
    passed = bool(prim.excess_hurdle_bp > 0 and prim.t_vs_hurdle >= 2.0 and prim.fill_days >= 30)
    verdict = "PASS" if passed else ("DESCRIPTIVE" if prim.fill_days < 30 else "NULL")
    # per window and per year for every 2x variant at L = 1 and the primary at 1x/2x/3x
    days = np.array(sorted(listed))
    per_win, per_year = [], []
    for key, r in daily.items():
        k, ex, L, m = key
        dw = pd.Series([day_win.get(int(d)) for d in days], index=days)
        for name, idx in dw.dropna().groupby(dw.dropna()).groups.items():
            per_win.append({"k": k, "exit": ex, "L": L, "mult": m, "window": name, "days": len(idx),
                            "sum_bp": float(r.reindex(idx).sum())})
        yr = pd.Series(pd.to_datetime(days, unit="ms").year, index=days)
        for y, idx in yr.groupby(yr).groups.items():
            per_year.append({"k": k, "exit": ex, "L": L, "mult": m, "year": int(y), "days": len(idx),
                             "mean_bp": float(r.reindex(idx).mean()), "sum_bp": float(r.reindex(idx).sum())})
    pd.DataFrame(per_win).to_csv(OUT / "per_window.csv", index=False)
    pd.DataFrame(per_year).to_csv(OUT / "per_year.csv", index=False)
    pd.DataFrame({k if isinstance(k, str) else f"k{int(k[0]*100)}_{k[1]}_L{k[2]}_x{k[3]}": v
                  for k, v in daily.items() if k[3] == 2}).to_csv(OUT / "daily_2x.csv.gz")
    # tape plan: (coin, crash day) with a 1h fill at k = 10%
    f10 = fills[(fills.k == 0.10) & (fills.exit == "1h") & (fills.L == 1) & (fills.mult == 1)]
    f10 = f10[f10.day.isin(list(day_win))]
    plan = f10[["symbol", "day", "fill_ms"]].copy()
    plan["key"] = [hashlib.sha256(f"{SEED}:{s}:{pd.Timestamp(d, unit='ms').strftime('%Y-%m-%d')}".encode()).hexdigest()
                   for s, d in zip(plan.symbol, plan.day)]
    plan = plan.sort_values("key").head(48)
    plan["start_s"] = plan.fill_ms // 1000
    plan["end_s"] = np.minimum(plan.fill_ms + 25 * H_MS, CUT_MS - 60_000) // 1000
    plan.to_csv(OUT / "tape_plan.csv", index=False)
    summ = {"prereg_sha256": prereg.sha256_file(LANE / "PREREG.md"), "verdict": verdict,
            "primary": prim.to_dict(), "windows_in_sample": int(w.in_sample.sum()), "windows_total": len(w),
            "crash_days": len(day_win), "calendar_days": len(listed), "coin_days": int(sum(listed.values())),
            "fills_rows": len(fills), "hurdle_bp": HURDLE_BP, "livret_bp": LIVRET_BP, "cash_bp": CASH_BP,
            "tape_pairs": len(plan), "trials": 36}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=float))
    print(json.dumps(summ, indent=1, default=float))
    return 0


# ---------------------------------------------------------------------------------------------------- tape tier
def binance_symbol_map():
    """Kraken PF_ symbol -> Binance USD-M symbol through the panel's shared asset id; fallback <key>USDT."""
    f = ds.dataset(FUND).to_table(filter=ds.field("settle_ms") < CUT_MS, columns=["asset", "venue", "symbol"]).to_pandas()
    f = f[f.venue.isin(["kraken", "binance"])].drop_duplicates()
    kr = f[f.venue == "kraken"].groupby("symbol").asset.first()
    bn = f[f.venue == "binance"].groupby("asset").symbol.first()
    u = universe()
    return {r.kraken: bn.get(kr.get(r.kraken), f"{r.key}USDT") for r in u.itertuples()}


def load_aggtrades(sym, day):
    p = DATA / "binance_aggtrades" / sym / f"{sym}-aggTrades-{day}.zip"
    if not p.exists():
        return None
    with zipfile.ZipFile(p) as z:
        raw = z.read(z.namelist()[0])
    df = pd.read_csv(io.BytesIO(raw), header=None if not raw[:3].isalpha() else 0)
    if df.shape[1] >= 7 and not isinstance(df.iloc[0, 0], str):
        df = df.iloc[:, :7]
        df.columns = ["agg_id", "price", "qty", "first_id", "last_id", "ts", "is_buyer_maker"]
    df = df[df.ts < CUT_MS]
    return df[["ts", "price"]].astype({"ts": "int64", "price": float}).sort_values("ts")


def tape(a):
    prereg.verify(LANE / "PREREG.md")
    plan = pd.read_csv(OUT / "tape_plan.csv")
    u = universe().set_index("kraken")
    bmap = binance_symbol_map()
    marks = {s: load_mark_open(s) for s in plan.symbol.unique()}
    one_h = pd.read_csv(OUT / "fills_1h.csv.gz")
    rows, hedge = [], []
    for i, r in enumerate(plan.itertuples()):
        m1p = DATA / "kraken_trade_1m" / f"{r.symbol}_{r.start_s}.json"
        if not m1p.exists():
            continue
        c = pd.DataFrame(json.loads(m1p.read_text())["candles"]).astype({"low": float, "high": float, "close": float})
        c = c[c.time < CUT_MS].sort_values("time").reset_index(drop=True)
        ex_dir = DATA / "kraken_exec" / r.symbol
        ex = [pd.read_csv(p) for p in ex_dir.glob("*.csv.gz")] if ex_dir.exists() else []
        ex = pd.concat(ex) if ex else pd.DataFrame(columns=["ts", "price", "qty", "usd"])
        ex = ex[(ex.ts >= r.fill_ms) & (ex.ts < r.fill_ms + 2 * H_MS)].sort_values("ts")
        M = float(marks[r.symbol].get(r.day))
        for k in KS:
            P = M * (1 - k)
            below = ex[ex.price < P]
            if below.empty:
                continue
            tf = int(below.ts.iloc[0])
            usd = float((below.price * below.qty).sum())
            t1 = c[c.time >= tf // 60000 * 60000]
            for ex_name, H in (("1h", 60), ("4h", 240), ("24h", 1440)):
                te = tf // 60000 * 60000 + H * 60000
                ce = c[c.time <= te]
                if ce.empty or c.time.iloc[-1] < te:
                    continue
                path = c[(c.time >= tf // 60000 * 60000) & (c.time <= te)]
                for L in LEVS:
                    liq = path.low.min() <= P * (1 - liq_dist(L))
                    pnl = rung_pnl(P, float(ce.close.iloc[-1]), L, liq, 1, False, 0.0)
                    h1 = one_h[(one_h.symbol == r.symbol) & (one_h.day == r.day) & (one_h.k == k) &
                               (one_h.exit == ex_name) & (one_h.L == L) & (one_h.mult == 1)]
                    rows.append({"symbol": r.symbol, "day": pd.Timestamp(r.day, unit="ms").strftime("%Y-%m-%d"),
                                 "k": k, "exit": ex_name, "L": L, "fill_ms": tf, "usd_beyond": usd,
                                 "prints_beyond": len(below), "pnl_tape_1x": pnl,
                                 "pnl_1h_1x": float(h1.pnl.iloc[0]) if len(h1) else np.nan, "liq": bool(liq)})
            bs = bmap.get(r.symbol)
            if i < 24 and bs:
                d0 = pd.Timestamp(tf, unit="ms").strftime("%Y-%m-%d")
                d1 = pd.Timestamp(tf + D_MS, unit="ms").strftime("%Y-%m-%d")
                bt = [x for x in (load_aggtrades(bs, d0), load_aggtrades(bs, d1)) if x is not None]
                if not bt:
                    continue
                bt = pd.concat(bt).sort_values("ts")
                for lam in (1, 5):
                    ie = np.searchsorted(bt.ts.to_numpy(), tf + lam * 1000)
                    if ie >= len(bt):
                        continue
                    for H in (1, 4):
                        te = tf + H * H_MS
                        ix = np.searchsorted(bt.ts.to_numpy(), te)
                        ce = c[c.time <= te // 60000 * 60000]
                        if ix >= len(bt) or ce.empty or c.time.iloc[-1] < te // 60000 * 60000:
                            continue
                        for m in MULTS:
                            hedge.append({"symbol": r.symbol, "binance": bs, "k": k, "lambda_s": lam, "H": H,
                                          "mult": m, "day": d0, "kr_ret": float(ce.close.iloc[-1]) / P - 1,
                                          "bn_ret": float(bt.price.iloc[ix]) / float(bt.price.iloc[ie]) - 1,
                                          "pnl": hedged_pnl(P, float(ce.close.iloc[-1]), float(bt.price.iloc[ie]),
                                                            float(bt.price.iloc[ix]), m, 0.0)})
    t = pd.DataFrame(rows)
    h = pd.DataFrame(hedge)
    t.to_csv(OUT / "tape_fills.csv", index=False)
    h.to_csv(OUT / "hedge_fills.csv", index=False)
    s = {}
    if len(t):
        g = t[t.L == 1].groupby(["k", "exit"])
        s["tape"] = g.agg(n=("pnl_tape_1x", "size"), tape_mean=("pnl_tape_1x", "mean"),
                          h1_mean=("pnl_1h_1x", "mean"), usd_beyond_median=("usd_beyond", "median")).reset_index()\
            .to_dict("records")
    if len(h):
        s["hedge"] = h.groupby(["lambda_s", "H", "mult"]).agg(n=("pnl", "size"), mean=("pnl", "mean"),
                                                              median=("pnl", "median"), worst=("pnl", "min"))\
            .reset_index()\
            .to_dict("records")
    s["pairs_planned"], s["pairs_with_1m"] = len(plan), int(sum((DATA / "kraken_trade_1m" / f"{x.symbol}_{x.start_s}.json")
                                                                .exists() for x in plan.itertuples()))
    (OUT / "tape_summary.json").write_text(json.dumps(s, indent=1, default=float))
    print(json.dumps(s, indent=1, default=float))
    return 0


def report(a):
    """Tables for FINDINGS from results/ (no new data): k >= 10% on the tape tier (the span starts after the 5% rung's
    first print), hedge legs, variant grid at 2x."""
    v = pd.read_csv(OUT / "variants.csv")
    t = pd.read_csv(OUT / "tape_fills.csv")
    h = pd.read_csv(OUT / "hedge_fills.csv")
    t, h = t[t.k >= 0.10], h[h.k >= 0.10]
    r = {"grid_2x_L1": v[(v.mult == 2) & (v.L == 1)][["k", "exit", "fill_days", "fills", "mean_bp", "t_vs_hurdle",
                                                      "skew", "worst_day_bp", "worst_day", "crash_mean_bp",
                                                      "ordinary_mean_bp", "crash_share_gross"]].round(3).to_dict("records"),
         "grid_L2": v[(v.L == 2)][["k", "exit", "mult", "mean_bp", "liquidations", "worst_day_bp"]].round(3)
         .to_dict("records"),
         "best_2x": v[v.mult == 2].sort_values("t_vs_hurdle").tail(3)[["k", "exit", "L", "mean_bp", "t_vs_hurdle"]]
         .round(3).to_dict("records"),
         "tape": t[t.L == 1].groupby(["k", "exit"]).agg(n=("pnl_tape_1x", "size"), tape=("pnl_tape_1x", "mean"),
                                                        h1=("pnl_1h_1x", "mean"),
                                                        usd_beyond_median=("usd_beyond", "median"),
                                                        usd_beyond_p10=("usd_beyond", lambda x: x.quantile(0.1)))
         .round(4).reset_index().to_dict("records"),
         "tape_vs_1h_diff_mean": float((t.pnl_tape_1x - t.pnl_1h_1x).mean()),
         "hedge": h.groupby(["lambda_s", "H", "mult"]).agg(n=("pnl", "size"), pairs=("symbol", "nunique"),
                                                           mean=("pnl", "mean"), median=("pnl", "median"),
                                                           worst=("pnl", "min"), best=("pnl", "max"),
                                                           kr=("kr_ret", "mean"), bn=("bn_ret", "mean"))
         .round(4).reset_index().to_dict("records")}
    (OUT / "report.json").write_text(json.dumps(r, indent=1, default=float))
    print(json.dumps(r, default=float)[:200])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "tape", "report"))
    a = ap.parse_args(argv)
    return {"run": run, "tape": tape, "report": report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
