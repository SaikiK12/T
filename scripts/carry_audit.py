"""Engine against clean room on pre-forward data (CARRYAUDIT, 2026-12-22; docs/reviews/carry_audit_20261222.md).

Inputs: data/allvenue_funding (read-only pool; raw venue settlements and daily bars). Every file is read with the
pyarrow filter t < 2026-10-01 00:00 UTC, so no row R569 or another lane reserves is ever loaded.

`book`: R275's rule as R509's book A runs it (lab.xfund, Kraken + Hyperliquid, L14 th5% K20, corr 30/0.9/20, the
lane's 3-day stale exit), on experiments/xfund_eea_v1/symbols.csv, replayed from 2025-12-17 (the first Kraken
settlement in the pool). The scored intervals start on 2026-01-01..2026-09-29 (they end by 2026-09-30 00:00). For each
pair and day it writes the engine's funding next to the clean room's (scripts/carry_cleanroom.py) under four rules:
  cn_start  re-based notional, day-start prices (what lab.xfund books; parity check)
  cn        re-based notional, settlement-time prices from the daily bars
  cq        fixed base quantity from the entry (what the venues pay a position that is not rebalanced)
  cn_late   cn with entry and exit at 01:18 UTC, when R509's decisions came (FINDINGS, R510)
and, for the same book run on lab.xfund_v2 / lab.xfund_v3, the engine's fixed-quantity funding.
`sei`: the critic's SEI case (Gate long, Hyperliquid short, days 1037-1200 from 2021-01-01).
`intervals`: the rate per settlement by interval_h and venue, to show what `rate` holds.

usage: python scripts/carry_audit.py [book|book_binance_hl|sei|intervals|all]   (writes docs/reviews/carry_audit_20261222/*.csv)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund, xfund_v2, xfund_v3  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import carry_cleanroom as cr  # noqa: E402

DAY, H = xfund.DAY, xfund.H
POOL = ROOT / "data" / "allvenue_funding"
OUT = ROOT / "docs" / "reviews" / "carry_audit_20261222"
CUT_MS = int(pd.Timestamp("2026-10-01", tz="UTC").value // 10**6)
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)
LATE_MS = 78 * 60 * 1000                    # 01:18 UTC
COST_MEASURED = (0.0023 + 0.0012) / 2       # R510 FINDINGS: Kraken 23 bp, Hyperliquid 12 bp per leg-side with fees


def read(venue, kind, sym, cols):
    p = POOL / venue / kind / f"{sym}.parquet"
    if not p.exists():
        return None
    return pq.read_table(p, columns=cols, filters=[("t", "<", CUT_MS)]).to_pandas()


def legs_data(venue, sym):
    b = read(venue, "bars", sym, ["t", "open", "close", "volume"])
    f = read(venue, "funding", sym, ["t", "rate"])
    return (b, f) if b is not None and f is not None and len(b) and len(f) else None


def daily_for(mod, b, f, t0, nd):
    f64 = lambda s: s.to_numpy(np.float64)
    if mod is xfund:
        close, fresh = xfund.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * H, t0, nd)
        fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), t0, nd)
        return xfund.Daily.build(close, fresh, fs, n)
    close, fresh = xfund_v2.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * H, t0, nd)
    fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), t0, nd)
    return xfund_v2.Daily.build(close, fresh, fs, n)


def universe(mod, raw, keys, names, t0, nd):
    series = [[daily_for(mod, *raw[k][v], t0, nd) if raw[k].get(v) else None for v in names] for k in keys]
    return xfund.Universe(keys, names, series, t0, nd, 30, 0.9, 20)


def stale_fn(u, sd=3):
    def f(p, d):
        a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
        st = lambda x: d >= sd - 1 and not x.fresh[d - sd + 1: d + 1].any()
        return bool(st(a) or st(h))
    return f


def run_engine(mod, u, w0):
    """Replay with per-pair, per-day funding and price as the engine books them; checks the sum against
    Book.interval. Returns (pair-day rows, trades, book-day rows)."""
    if mod is xfund:
        book = xfund.Book([0, 1], 14, 0.05, 20)
    else:
        book = mod.Book([0, 1], 14, 0.05, 20)
    pd_rows, trades, days, idx = [], [], [], {}
    for d in range(w0, u.nd - 1):
        legs = 0.0
        for p, why in book.exits(u, d, stale_fn(u)):
            legs += 2.0
            trades[idx.pop(id(p))]["exit_day"] = d
        for p in book.entries(u, d):
            legs += 2.0
            idx[id(p)] = len(trades)
            trades.append({"coin": u.keys[p.coin], "long": u.names[p.lo], "short": u.names[p.hi], "entry_day": d,
                           "exit_day": None})
        mine = []
        for p in (book.open if mod is xfund else []):      # per pair: lab.xfund only (v2/v3: book totals)
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            mine.append({"day": d + 1, "coin": u.keys[p.coin], "trade": idx[id(p)],
                         "eng_f": h.fund_on(d + 1) - a.fund_on(d + 1), "eng_long": -a.fund_on(d + 1),
                         "eng_short": h.fund_on(d + 1), "eng_price": a.ret(d) - h.ret(d),
                         "turn": abs(a.ret(d)) + abs(h.ret(d))})
        out = book.interval(u, d)
        if mod is xfund and abs(out[1] - sum(r["eng_f"] for r in mine)) > 1e-12:
            raise AssertionError(f"per-pair funding does not add up to Book.interval on day {d}")
        pd_rows += mine
        days.append({"day": d + 1, "legs": legs, "held": len(book.open), "eng_gross": out[0], "eng_f": out[1]})
    for p in book.open:
        trades[idx[id(p)]]["exit_day"] = None
    return pd.DataFrame(pd_rows), trades, pd.DataFrame(days)


def clean_trade(tr, raw, t0, end_day, late=False, qty_rule="fixed_notional", price_rule="interp", stamp=False):
    """Clean-room cash per day for one pair-trade (long leg + short leg), both legs' price P&L, the number of dead legs
    and each leg's daily cash. stamp=True treats every venue (Kraken too) as a stamp venue: the pure parity check
    against lab.xfund."""
    e0 = t0 + tr["entry_day"] * DAY
    e1 = t0 + (tr["exit_day"] if tr["exit_day"] is not None else end_day) * DAY
    if late:
        e0, e1 = e0 + LATE_MS, (e1 + LATE_MS if tr["exit_day"] is not None else e1)
    cash, price, dead, per = None, 0.0, 0, {}
    for venue, side in ((tr["long"], +1), (tr["short"], -1)):
        b, f = raw[tr["coin"]][venue]
        dm = cr.dead_after_gap(f, e0, e1)
        dead += dm is not None
        leg = cr.Leg("stamp" if stamp else venue, side, e0, e1, qty_rule=qty_rule, dead_ms=dm)
        c = cr.daily(cr.leg_cash(leg, f, b, price_rule), t0)
        per["long" if side > 0 else "short"] = c
        cash = c if cash is None else cash.add(c, fill_value=0.0)
        price += cr.leg_price_pnl(leg, b)
    return cash, price, dead, per


def nw(x):
    x = np.asarray(x, float)
    _, mu, t = newey_west_t(x, 5)
    return mu, t


def spec_table(name):
    """(venue names, symbol table, t0, first scored day) of a book: R509's Kraken + Hyperliquid table, or Binance +
    Hyperliquid joined on the pool's asset key (history from 2023)."""
    if name == "kraken_hl":
        return ["kraken", "hyperliquid"], pd.read_csv(ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"), \
            "2025-12-17", "2026-01-02"
    b = pd.read_csv(POOL / "binance" / "contracts.csv")[["symbol", "asset"]].rename(columns={"symbol": "binance"})
    h = pd.read_csv(POOL / "hyperliquid" / "contracts.csv")
    h = h[h.dex.isna()][["symbol", "asset"]].rename(columns={"symbol": "hyperliquid"})
    t = b.merge(h, on="asset").drop_duplicates("asset").rename(columns={"asset": "key"})
    return ["binance", "hyperliquid"], t[["key", "binance", "hyperliquid"]], "2023-01-01", "2023-07-01"


def book(name="kraken_hl"):
    names, tab, start, first = spec_table(name)
    t0, last = ms(start), ms("2026-09-30")
    nd = (last - t0) // DAY + 1
    s0, s1 = (ms(first) - t0) // DAY, (last - t0) // DAY        # scored labels: intervals ending in these days
    raw, keys, missing = {}, [], []
    for r in tab.itertuples():
        legs = {v: legs_data(v, getattr(r, v)) for v in names}
        if any(x is None for x in legs.values()):
            missing.append(r.key)
            continue
        raw[r.key] = legs
        keys.append(r.key)
    res, summary = {}, {"book": name, "coins": len(keys), "missing_in_pool": missing[:20],
                        "n_missing": len(missing), "t0": start, "scored": [first, "2026-09-30"],
                        "n_scored_days": int(s1 - s0 + 1)}
    for mod in (xfund, xfund_v2, xfund_v3):
        u = universe(mod, raw, keys, names, t0, nd)
        w0 = xfund.window_start(u, [0, 1], 14)
        res[mod.__name__] = run_engine(mod, u, w0)
        summary[f"w0_{mod.__name__}"] = int(w0)
    prs, trades, days = res["lab.xfund"]
    K = 20
    rules = {"cs_start": dict(price_rule="start", stamp=True), "cn_start": dict(price_rule="start"), "cn": {},
             "cq": dict(qty_rule="fixed_qty"), "cn_late": dict(late=True)}
    clean = {k: [] for k in rules}
    tprice, tdead = [], 0
    for i, tr in enumerate(trades):
        for k, kw in rules.items():
            c, pnl, dead, per = clean_trade(tr, raw, t0, nd - 1, **kw)
            legs = pd.concat({f"{k}_long": per["long"], f"{k}_short": per["short"]}, axis=1).fillna(0.0)
            clean[k].append(pd.DataFrame({"day": c.index, "trade": i, k: c.to_numpy()}).merge(
                legs.rename_axis("day").reset_index(), on="day", how="left"))
            if k == "cq":
                tprice.append(pnl)
                tdead += dead
    pairday = prs.copy()
    for k in rules:
        pairday = pairday.merge(pd.concat(clean[k]), on=["day", "trade"], how="outer")
    pairday = pairday.fillna({c: 0.0 for c in pairday.columns if c.startswith(("eng_f", "eng_long", "eng_short"))
                              or c.split("_long")[0].split("_short")[0] in rules})
    pairday = pairday[(pairday.day >= s0) & (pairday.day <= s1)]
    pairday["coin"] = pairday.trade.map(lambda i: trades[i]["coin"])
    # book days (per unit of total two-leg capital, as R509's journal books funding: f / 2K)
    bd = days[(days.day >= s0) & (days.day <= s1)].set_index("day")
    summary["n_scored_days"] = int(len(bd))
    summary["scored"][0] = str((pd.Timestamp(t0, unit="ms") + pd.Timedelta(days=int(bd.index.min()))).date())
    agg = pairday.groupby("day")[["eng_f", *rules]].sum().reindex(bd.index, fill_value=0.0) / (2 * K)
    for mname in ("lab.xfund_v2", "lab.xfund_v3"):
        d2 = res[mname][2].set_index("day")
        agg[mname.split(".")[1] + "_f"] = d2.eng_f.reindex(bd.index, fill_value=0.0) / (2 * K)
    agg["eng_price"] = (bd.eng_gross - bd.eng_f) / (2 * K)
    agg["turn_cost_meas"] = pairday.groupby("day").turn.sum().reindex(bd.index, fill_value=0.0) * \
        COST_MEASURED / (2 * K)
    for c, lab in ((0.0007, "7"), (COST_MEASURED, "meas")):
        for m in (1, 2, 3):
            agg[f"cost_{lab}_{m}x"] = bd.legs * c * m / (2 * K)
    OUT.mkdir(parents=True, exist_ok=True)
    pairday.round(12).to_csv(OUT / f"{name}_pairday.csv.gz", index=False)
    agg.round(12).to_csv(OUT / f"{name}_bookday.csv")
    bp = lambda s: float(s.mean() * 1e4)
    summ = {}
    for c in ["eng_f", *rules, "xfund_v2_f", "xfund_v3_f", "eng_price", "turn_cost_meas",
              "cost_7_1x", "cost_meas_1x", "cost_meas_2x", "cost_meas_3x"]:
        summ[c] = bp(agg[c])
    for c in rules:
        mu, t = nw(agg[c] - agg.eng_f)
        summ[f"diff_{c}_minus_engine_bp"], summ[f"diff_{c}_nw_t"] = float(mu * 1e4), float(t)
    for c in ("xfund_v2_f", "xfund_v3_f"):
        mu, t = nw(agg[c] - agg.eng_f)
        summ[f"diff_{c}_minus_v1_bp"], summ[f"diff_{c}_nw_t"] = float(mu * 1e4), float(t)
    summ["parity_cs_start_max_abs_pairday"] = float((pairday.cs_start - pairday.eng_f).abs().max())
    summ["parity_cs_start_max_abs_legday_long"] = float((pairday.cs_start_long - pairday.eng_long).abs().max())
    summ["parity_cs_start_max_abs_legday_short"] = float((pairday.cs_start_short - pairday.eng_short).abs().max())
    summ["leg_days"] = int(2 * len(pairday))
    summ["cn_start_minus_engine_max_abs_pairday"] = float((pairday.cn_start - pairday.eng_f).abs().max())
    summ["cn_minus_engine_max_abs_pairday"] = float((pairday.cn - pairday.eng_f).abs().max())
    summ["net_engine_meas_1x"] = bp(agg.eng_f + agg.eng_price - agg.cost_meas_1x)
    summ["net_engine_7bp_1x"] = bp(agg.eng_f + agg.eng_price - agg.cost_7_1x)
    summ["trades"], summ["legs_dead_by_gap"] = len(trades), int(tdead)
    # price legs: engine (re-based daily) against the fixed-quantity clean room, whole trades in the window
    inwin = [i for i, tr in enumerate(trades) if tr["entry_day"] >= s0 - 1 and tr["exit_day"] is not None
             and tr["exit_day"] <= s1]
    eng_tp = prs[prs.trade.isin(inwin)].groupby("trade").eng_price.sum()
    summ["closed_trades_in_window"] = len(inwin)
    summ["price_engine_sum"] = float(eng_tp.sum())
    summ["price_fixed_qty_sum"] = float(sum(tprice[i] for i in inwin))
    by = pairday.groupby("coin")[["eng_f", "cn", "cq", "cn_late"]].sum() / (2 * K * len(bd)) * 1e4
    by = by.assign(cq_minus_engine=by.cq - by.eng_f, cn_minus_engine=by.cn - by.eng_f).sort_values(
        "cq_minus_engine")
    by.round(4).to_csv(OUT / f"{name}_bycoin_bp.csv")
    summ["bycoin_top_cq_minus_engine"] = by.cq_minus_engine.abs().sort_values(ascending=False).head(5).round(3).to_dict()
    monthly = agg.assign(month=[str((pd.Timestamp(t0, unit="ms") + pd.Timedelta(days=int(d))).to_period("M"))
                                for d in agg.index]).groupby("month")[["eng_f", "cn", "cq", "xfund_v2_f"]].mean() * 1e4
    monthly.round(3).to_csv(OUT / f"{name}_monthly_bp.csv")
    summary.update(summ)
    (OUT / f"{name}_book_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    print(monthly.round(2).to_string())


def sei():
    t0 = ms("2021-01-01")
    e0, e1 = 1037, 1200
    nd = e1 + 2
    g, hl = legs_data("gate", "SEI_USDT"), legs_data("hyperliquid", "SEI")
    a, h = daily_for(xfund_v2, *g, t0, nd), daily_for(xfund_v2, *hl, t0, nd)
    u = xfund.Universe(["SEI"], ["gate", "hyperliquid"], [[a, h]], t0, nd)
    p = xfund_v2.Position(0, 0, 1, e0, 0.0, pl_e=float(a.val[e0]), ph_e=float(h.val[e0]))
    bk = xfund_v2.Book([0, 1], 14, 0.05, 1)
    bk.open = [p]
    eng = sum(bk.interval(u, d)[1] for d in range(e0, e1))
    raw_h, raw_g = h.cumf[e1] - h.cumf[e0], a.cumf[e1] - a.cumf[e0]
    out = {"entry": str(pd.Timestamp(t0 + e0 * DAY, unit="ms").date()),
           "exit": str(pd.Timestamp(t0 + e1 * DAY, unit="ms").date()),
           "hl_close_entry": float(h.val[e0]), "hl_close_exit": float(h.val[e1]),
           "gate_close_entry": float(a.val[e0]), "gate_close_exit": float(a.val[e1]),
           "engine_v2_funding": float(eng), "raw_sum_hl": float(raw_h), "raw_sum_gate": float(raw_g),
           "raw_sum_pair": float(raw_h - raw_g), "engine_v1_funding": float(raw_h - raw_g)}
    tr = {"coin": "SEI", "long": "gate", "short": "hyperliquid", "entry_day": e0, "exit_day": e1}
    raw = {"SEI": {"gate": g, "hyperliquid": hl}}
    for k, kw in {"clean_fixed_qty": dict(qty_rule="fixed_qty"), "clean_fixed_notional": {},
                  "clean_fixed_qty_start": dict(qty_rule="fixed_qty", price_rule="start")}.items():
        c, pnl, dead, per = clean_trade(tr, raw, t0, nd - 1, **kw)
        out[k], out[k + "_price_pnl"], out[k + "_dead_legs"] = float(c.sum()), float(pnl), dead
        out[k + "_gate_long"], out[k + "_hl_short"] = float(per["long"].sum()), float(per["short"].sum())
    # the HL short at 1x / 1.5x / 3x with a 3% maintenance margin (assumed), no transfer between venues
    hb = hl[0][(hl[0].t >= t0 + e0 * DAY) & (hl[0].t < t0 + e1 * DAY)].copy()
    hb = hb.assign(rel=hb.close / out["hl_close_entry"])
    for lev in (1.0, 1.5, 3.0):
        x = hb[hb.rel >= 1 + 1 / lev - 0.03]
        out[f"hl_short_liq_day_{lev}x"] = str(pd.Timestamp(int(x.t.iloc[0]), unit="ms").date()) if len(x) else None
    out["hl_mean_notional_multiple"] = float(hb.rel.mean())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sei_case.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def intervals(max_files=400):
    """Per venue and interval_h: rows, median rate, and the share of rows at the floor scaled to the interval
    (1e-4 x N / 8) or unscaled (1e-4), from files read with t < 2026-10-01."""
    rows = []
    for v in ["binance", "gate", "okx", "bybit", "bitget", "kucoin", "mexc", "hyperliquid", "kraken", "lighter", "dydx"]:
        files = sorted((POOL / v / "funding").glob("*.parquet"))[:max_files]
        parts = []
        for f in files:
            x = pq.read_table(f, columns=["t", "rate", "interval_h"], filters=[("t", "<", CUT_MS)]).to_pandas()
            parts.append(x)
        if not parts:
            continue
        x = pd.concat(parts)
        for ih, g in x.groupby(x.interval_h.round()):
            n = len(g)
            rows.append({"venue": v, "interval_h": ih, "rows": n, "median_rate": float(g.rate.median()),
                         "share_floor_scaled": float(np.isclose(g.rate, 1e-4 * ih / 8, rtol=0, atol=1e-9).mean()),
                         "share_floor_8h": float(np.isclose(g.rate, 1e-4, rtol=0, atol=1e-9).mean()),
                         "settlements_per_day": float(24 / ih)})
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.round(8).to_csv(OUT / "intervals.csv", index=False)
    print(df.to_string())


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for job, fn in (("sei", sei), ("book", book), ("book_binance_hl", lambda: book("binance_hl")),
                    ("intervals", intervals)):
        if what in (job, "all"):
            fn()
