"""x_eueu_v1 (R924): a carry with both legs on EU-regulated venues (H-EUEU).

Kraken against Bitstamp (KB) and Kraken against One Trading (KOT), R275's rule, in place of CARRY_KHL's Hyperliquid
leg. Modes
- power (before the freeze): row and coin-day counts of each pair (no funding value of Bitstamp or One Trading is
  aggregated) and the power of T3, calibrated on R275's Kraken + Hyperliquid book over each pair's coins (venues the
  lab has read: R508, R878). Writes experiments/x_eueu_v1/power.json.
- gate0 (T1, after the freeze; verify() first): gaps, persistence, books at the venues' fees and 7/14/21 bp per
  leg-side, the share of CARRY_KHL's net (same coins, same days) each pair keeps. results/gate0.json, gate0_books.csv.
- tail (T2, label): allocator v3 (scripts/allocate.py, read-only) with CARRY_KHL's Hyperliquid leg moved to a class-C1
  venue. results/tail.json.
- read (T3, decisive, forward): refuses to run before 2027-06-30T01:00Z or twice. The pair chosen by the frozen rule
  (lab.eueu.pick_pair on gate 0), 2026-12-24..2027-06-29, from scripts/eueu_fetch.py forward (or --kraken-root, R509's
  layout). results/t3_read.json.

Data (seen, rows < 2026-10-01, filtered at read time): Kraken and Hyperliquid from data/allvenue_funding (pyarrow
filter t < 1790812800000), Bitstamp and One Trading from data/euperps_20261223, through R878's frozen loaders
(scripts/run_x_euperps.py, imported read-only). D = Kraken minus the other venue, bp/day of notional, full days only.

usage: python scripts/run_x_eueu.py power|gate0|tail|read [--root DIR] [--kraken-root DIR --kraken-layout L]
"""
import argparse
import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import eueu  # noqa: E402
from lab import power as lp  # noqa: E402
from lab import prereg  # noqa: E402
from lab import xfund  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "x_eueu_v1"
RES = LANE / "results"
PREREG = LANE / "PREREG.md"
DAY, H = xfund.DAY, xfund.H
CUT_MS = 1790812800000                               # 2026-10-01 00:00 UTC; nothing at or after is read
T0 = int(datetime(2025, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)   # before Kraken's first row (2025-12-17)
ND = (CUT_MS - T0) // DAY                            # last day index = 2026-09-30 00:00
PAIRS = {"kraken_bitstamp": "bitstamp", "kraken_onetrading": "onetrading"}
FULL = {"kraken": 24, "hyperliquid": 24, "bitstamp": 3, "onetrading": 6}
# T3 window: scored intervals (d, d + 1] for d = 2026-12-24 .. 2027-06-29. The axis starts 34 days earlier so that
# R275's 30-day return-correlation guard (>= 20 returns) and its 14-day funding lookback are ready on 2026-12-24.
FWD_T0 = int(datetime(2026, 11, 20, tzinfo=timezone.utc).timestamp() * 1000)
FWD_FIRST = int(datetime(2026, 12, 24, tzinfo=timezone.utc).timestamp() * 1000)
FWD_END = int(datetime(2027, 6, 30, tzinfo=timezone.utc).timestamp() * 1000)   # the last day instant (included)
READ_FROM = datetime(2027, 6, 30, 1, 0, tzinfo=timezone.utc)
FWD_DATA = ROOT / "data" / "eueu_fwd_20270630"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E = _load("run_x_euperps", ROOT / "scripts" / "run_x_euperps.py")   # R878's frozen loaders (read-only)
COINS = {"bitstamp": list(E.BS_COINS), "onetrading": list(E.OT_USD)}


# ---------------------------------------------------------------- seen loaders (rows < 2026-10-01 only)
class Seen:
    """Rows < 2026-10-01 through R878's loaders; each loader asserts no row at or after the cut reached it."""

    def funding(self, venue, coin, book=False):
        if venue == "bitstamp":
            return E.bs_funding(coin)
        if venue == "onetrading":
            return E.ot_funding(coin, book=book)
        return E.pool_rows(venue, coin, "funding")

    def bars(self, venue, coin):
        if venue == "bitstamp":
            return E.bs_bars(coin), 24
        if venue == "onetrading":
            x = E.ot_funding(coin, book=True)
            return (pd.DataFrame({"t": x.t - 4 * H, "close": x.mark, "volume": 1.0}) if len(x) else None), 4
        return E.pool_rows(venue, coin, "bars"), 24


def daily(x, t0, nd):
    if x is None or not len(x):
        return None
    return E.daily_bp(x.t, x.rate, t0, nd)


def pair_universe(src, a, b, coins, t0, nd):
    """xfund.Universe over coins with [a, b] Daily series (None where a leg lacks prices or funding)."""
    f64 = lambda s: np.asarray(s, np.float64)  # noqa: E731
    keys, series = [], []
    for c in coins:
        row = []
        for v in (a, b):
            bb, bh = src.bars(v, c)
            ff = src.funding(v, c, book=True)
            if bb is None or ff is None or not len(bb) or not len(ff):
                row.append(None)
                continue
            close, fresh = v2.daily_prices(f64(bb.t), f64(bb.close), f64(bb.volume), bh * H, t0, nd)
            fs, n = xfund.daily_funding(f64(ff.t), f64(ff.rate), t0, nd)
            row.append(v2.Daily.build(close, fresh, fs, n))
        keys.append(c)
        series.append(row)
    return xfund.Universe(keys, [a, b], series, t0, nd, 30, 0.9, 20)


def run_book(u, k, fee, t0, w0=None):
    """R275's rule (lab.xfund_v3.Book L14, th 5%/yr, K slots) -> (summary, daily rows with net columns, trades)."""
    book = v3.Book([0, 1], 14, 0.05, k)
    w0 = v3.window_start(u, [0, 1], 14) if w0 is None else w0
    rows, trades = v3.replay(u, book, w0)
    out = {"k": k, "w0": str(pd.Timestamp(t0 + w0 * DAY, unit="ms").date()), "days": int(len(rows)),
           "trades": len(trades)}
    if not len(rows):
        return out, rows, trades
    for name, c in dict(eueu.COSTS_BP, fees=fee).items():
        x = eueu.net_bp(rows.gross, rows.legs, k, c)
        n, mu, t = newey_west_t(x, 10)
        out[f"net_{name}_bp"], out[f"net_{name}_t"] = float(mu), float(t)
        rows[f"net_{name}_bp"] = x
    out["fee_bp_per_leg_side"] = fee
    out["funding_bp"] = float((rows.funding / (2 * k)).mean() * 1e4)
    out["held_mean"] = float(rows.held.mean())
    hold = [t["exit_day"] - t["entry_day"] for t in trades if t.get("exit_day") is not None]
    out["mean_hold_days"] = float(np.mean(hold)) if hold else float("nan")
    out["short_first_venue_share"] = float(np.mean([t["short"] == u.names[0] for t in trades])) if trades \
        else float("nan")
    return out, rows, trades


def lr_sd(x, lag=10):
    """Long-run (Bartlett, lag 10) sd of a daily series."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    z = x - x.mean()
    v = float(z @ z) / len(z)
    for l in range(1, lag + 1):
        v += 2 * (1 - l / (lag + 1)) * float(z[l:] @ z[:-l]) / len(z)
    return math.sqrt(max(v, 0.0))


# ---------------------------------------------------------------- power (before the freeze)
def mode_power():
    src = Seen()
    out = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "note": "counts only for Bitstamp and One Trading; calibration on Kraken + Hyperliquid (read by R508/R878)",
           "pairs": {}}
    scored = (FWD_END - FWD_FIRST) // DAY            # 188 scored intervals 2026-12-24 .. 2027-06-29
    for pair, venue in PAIRS.items():
        coins = [c for c in COINS[venue] if E.contract("kraken", c)]
        kr = {c: daily(src.funding("kraken", c), T0, ND) for c in coins}
        vv = {c: daily(src.funding(venue, c), T0, ND) for c in coins}
        vb = {c: daily(src.funding(venue, c, book=True), T0, ND) for c in coins}
        cnt = {}
        for c in coins:
            k_full = kr[c][1] == 24 if kr[c] else np.zeros(ND, bool)
            g_full = (vv[c][1] == FULL[venue]) if vv[c] else np.zeros(ND, bool)
            b_full = (vb[c][1] == FULL[venue]) if vb[c] else np.zeros(ND, bool)
            cnt[c] = {"kraken_symbol": E.contract("kraken", c), "kraken_full_days": int(k_full.sum()),
                      "venue_full_days": int(g_full.sum()), "gap_coin_days": int((k_full & g_full).sum()),
                      "book_coin_days": int((k_full & b_full).sum())}
        live = [c for c in coins if cnt[c]["book_coin_days"] > 0]
        k = eueu.K_SLOTS
        u = pair_universe(src, "kraken", "hyperliquid", live, T0, ND)
        bk, rows, _ = run_book(u, k, eueu.fee_bp("kraken", "hyperliquid"), T0)
        sd = lr_sd(rows["net_2x_bp"].to_numpy()) if len(rows) else float("nan")
        mde = lp.mde(sd, scored, 1.0, sided=1, crit=eueu.T_PASS)
        out["pairs"][pair] = {
            "coins_with_kraken": coins, "coins_book": live, "k": k,
            "gap_coin_days": int(sum(v["gap_coin_days"] for v in cnt.values())),
            "book_coin_days": int(sum(v["book_coin_days"] for v in cnt.values())), "per_coin": cnt,
            "calibration_khl_book": {"days": bk.get("days"), "w0": bk.get("w0"), "net_2x_lr_sd_bp": sd},
            "t3_scored_days": scored, "t3_crit": eueu.T_PASS,
            "mde80_excess_over_cash_bp_day": mde, "mde80_net_2x_bp_day": eueu.CASH_BP + mde,
            "power_if_net_2x_is": {str(m): float(lp.cdf((m - eueu.CASH_BP) / (sd / math.sqrt(scored)) - eueu.T_PASS))
                                   for m in (1.5, 2.0, 2.5, 3.0, 4.0)}}
    # R878's committed book rows (Bitstamp + HL, One Trading + HL): the noise of a book with an EU leg (no Kraken)
    b = pd.read_csv(ROOT / "experiments" / "x_euperps_v1" / "results" / "gate0_books.csv")
    out["r878_books_net_2x_lr_sd_bp"] = {v: lr_sd(g.net_2x_bp.to_numpy()) for v, g in b.groupby("venue")}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({p: {k_: v for k_, v in d.items() if k_ != "per_coin"} for p, d in out["pairs"].items()},
                     indent=1, default=float))
    print(json.dumps(out["r878_books_net_2x_lr_sd_bp"], default=float))


def live_coins(src, venue, t0, nd):
    """Coins of the venue's list with a Kraken contract and at least one coin-day where both book legs settled a full
    day (the book universe; One Trading's book uses its USD contracts only)."""
    out = []
    for c in COINS[venue]:
        if not E.contract("kraken", c):
            continue
        k, v = daily(src.funding("kraken", c), t0, nd), daily(src.funding(venue, c, book=True), t0, nd)
        if k and v and ((k[1] == FULL["kraken"]) & (v[1] == FULL[venue])).any():
            out.append(c)
    return out


def halves(x):
    x = np.asarray(x, float)
    h = len(x) // 2
    return [float(np.nanmean(x[:h])), float(np.nanmean(x[h:]))]


# ---------------------------------------------------------------- T1, gate 0 (seen, after the freeze)
def mode_gate0():
    prereg.verify(PREREG)
    src = Seen()
    days = pd.to_datetime(T0 + np.arange(ND) * DAY, unit="ms")
    out = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "cut_ms": CUT_MS}
    book_rows, net2x = [], {}
    for pair, venue in PAIRS.items():
        coins = [c for c in COINS[venue] if E.contract("kraken", c)]
        kr = {c: daily(src.funding("kraken", c), T0, ND) for c in coins}
        vv = {c: daily(src.funding(venue, c), T0, ND) for c in coins}
        D = {c: E.gap(*kr[c], *vv[c], FULL["kraken"], FULL[venue]) for c in coins if kr[c] and vv[c]}
        res = {"gap_kraken_minus_venue": E.gap_stats(D, days)}
        live = live_coins(src, venue, T0, ND)
        k = eueu.K_SLOTS
        bk, rows, trades = run_book(pair_universe(src, "kraken", venue, live, T0, ND), k,
                                    eueu.fee_bp("kraken", venue), T0)
        bh, rows_h, _ = run_book(pair_universe(src, "kraken", "hyperliquid", live, T0, ND), k,
                                 eueu.fee_bp("kraken", "hyperliquid"), T0)
        same = rows_h[rows_h.day.isin(rows.day)].set_index("day")
        r = rows.set_index("day")
        cmp_ = {}
        for name in ("1x", "2x", "3x", "fees"):
            a, b = r[f"net_{name}_bp"], same[f"net_{name}_bp"].reindex(r.index)
            d = (a - b).to_numpy()
            _, mu_d, t_d = newey_west_t(d, 10)
            cmp_[name] = {"pair_bp": float(a.mean()), "khl_same_days_bp": float(b.mean()),
                          "share_kept": eueu.share_kept(float(a.mean()), float(b.mean())),
                          "pair_minus_khl_bp": float(mu_d), "pair_minus_khl_t": float(t_d)}
        ex = {}
        for name in ("1x", "2x", "3x", "fees"):
            n, mu, t = eueu.excess_t(r[f"net_{name}_bp"].to_numpy())
            ex[name] = {"days": n, "net_bp": mu, "t_excess_over_cash": t}
        bk["halves_net_2x_bp"] = halves(r["net_2x_bp"].to_numpy())
        bk["top10_day_share_2x"] = float(np.sort(r["net_2x_bp"].to_numpy())[-10:].sum() / r["net_2x_bp"].sum()) \
            if r["net_2x_bp"].sum() > 0 else float("nan")
        res.update({"coins_book": live, "book_r275": bk, "khl_same_coins_book": bh, "vs_carry_khl_same_days": cmp_,
                    "vs_cash": ex, "trades": [{k_: v for k_, v in t.items()} for t in trades]})
        net2x[pair] = bk.get("net_2x_bp", float("nan"))
        if len(rows):
            x = rows.copy()
            x.insert(0, "pair", pair)
            x["date"] = pd.to_datetime(T0 + x.day.to_numpy() * DAY, unit="ms")
            book_rows.append(x)
        out[pair] = res
    out["pick_input_net_2x"] = net2x
    out["t3_pair"] = eueu.pick_pair(net2x)
    out["panel_check"] = panel_check(src)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "gate0.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    if book_rows:
        pd.concat(book_rows).to_csv(RES / "gate0_books.csv", index=False)
    brief = {p: {"gap": {k_: out[p]["gap_kraken_minus_venue"].get(k_) for k_ in
                         ("coins", "coin_days", "first", "last", "day_mean_bp", "t_nw10", "mean_abs_bp",
                          "abs_mean_of_coin_means_bp", "mean_run_days", "median_coin_ar1", "pooled_ar1")},
                 "book": out[p]["book_r275"], "khl": out[p]["khl_same_coins_book"],
                 "vs_khl": out[p]["vs_carry_khl_same_days"], "vs_cash": out[p]["vs_cash"]}
             for p in PAIRS}
    print(json.dumps(brief, indent=1, default=float))
    print("T3 pair:", out["t3_pair"], "panel check:", out["panel_check"])


def panel_check(src, coins=("BTC", "SOL", "TAO")):
    """Kraken funding from the per-venue files against data/allvenue_funding/panel_funding_hourly.parquet. The
    panel's `hour` is the start of the funding hour and `settle_ms` its settlement (hour + 1 h), so the pyarrow filter
    is int64 ms `hour` < cut AND `settle_ms` < cut (hour < cut alone admits the hour settled at 2026-10-01 00:00);
    rows are matched on settle_ms = the file's t."""
    import pyarrow.parquet as pq
    out = {}
    for c in coins:
        sym = E.contract("kraken", c)
        p = pq.read_table(ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet",
                          columns=["hour", "settle_ms", "rate_per_hour", "settled"],
                          filters=[("venue", "==", "kraken"), ("symbol", "==", sym), ("hour", "<", CUT_MS),
                                   ("settle_ms", "<", CUT_MS)]).to_pandas()
        f = src.funding("kraken", c)
        m = f.merge(p[p.settled], left_on="t", right_on="settle_ms", how="inner")
        out[c] = {"file_rows": int(len(f)), "panel_settled_rows": int(p.settled.sum()), "matched": int(len(m)),
                  "hour_is_settle_minus_1h": bool(((m.settle_ms - m.hour) == H).all()),
                  "max_abs_diff": float((m.rate - m.rate_per_hour).abs().max()) if len(m) else float("nan")}
    return out


# ---------------------------------------------------------------- T2, the tail (allocator v3, read-only)
def class_inputs():
    """Class inputs from docs/reviews/venue_hazard_20261223/summary.json: C1b (Kraken's allocator input, Bitstamp is a
    member) and C2 (other CEXs: final severities, as C1b's are)."""
    d = json.loads((ROOT / "docs" / "reviews" / "venue_hazard_20261223" / "summary.json").read_text())
    k = d["allocator_inputs"]["kraken"]
    c2 = [c for c in d["classes"] if c["class"].startswith("C2")][0]
    return {"C1b": ((k["events"], k["venue_years"]), list(k["severities"])),
            "C2": ((c2["events"], c2["venue_years"]), list(c2["severities_final"]))}


def mode_tail(S=20_000, stake=10_000.0):
    prereg.verify(PREREG)
    A = _load("allocate", ROOT / "scripts" / "allocate.py")
    from lab import eur_base as eb
    al = A.al
    pop, rates = A.load_population(), json.loads(A.RATES.read_text())
    post, checks = A.posteriors(pop), A.load_checks(None)
    o = A.v2_options(argparse.Namespace())
    orig = A.build_v2
    ci = class_inputs()
    g0 = json.loads((RES / "gate0.json").read_text())

    def run(second=None, dummy=False, m_scale=1.0, grid=None):
        def patched(*a, **kw):
            books, shocks, crash, basket, hl_yield, w_hl10k = orig(*a, **kw)
            if second is not None:
                shocks = eueu.eu_shocks(shocks, al.Shock, "CARRY_KHL", second, dummy=dummy)
            books[0].m, books[0].v = books[0].m * m_scale, books[0].v * m_scale ** 2
            if grid:
                books[0].leverage_grid = grid
            return books, shocks, crash, basket, hl_yield, w_hl10k
        A.build_v2 = patched
        try:
            return A.run_alloc_v2(pop, post, checks, rates, stake, False, S, o)
        finally:
            A.build_v2 = orig

    pub = A.summarize_v2(run(), stake)["1.0"]                  # the published allocation (reproduction)
    ref_best = run(ci["C1b"], dummy=True)                       # CARRY_KHL, same random stream as the variants
    ref = A.summarize_v2(ref_best, stake)["1.0"]
    w_ref, lev_ref = ref["weights"]["CARRY_KHL"], ref["leverage"]["CARRY_KHL"]
    lim100, lim20 = ref["one_in_100_loss_pct"] / 100, ref["one_in_20_loss_pct"] / 100
    grid = (float(lev_ref),)
    # the allocator and its inputs are other writers' files: recorded here, not frozen by this lane
    used = [A.__file__, al.__file__, A.POP, A.RATES, A.TRANSFERS, A.ALARMS, A.SIZING_ACCOUNTS, A.TAIL_SUMMARY,
            A.CAPACITY_SUMMARY, A.VENUE_REVIEW, A.VENUE_C3]
    sha = {str(Path(p).resolve().relative_to(ROOT)): prereg.sha256_file(p) for p in used if Path(p).exists()}
    out = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "S": S, "stake_eur": stake,
           "inputs_sha256": sha, "case": "a (today's owner checks, ungated paper)", "class_inputs": ci,
           "published_reproduction": pub, "reference_carry_khl": ref,
           "limits": {"one_in_100": lim100, "one_in_20": lim20, "weight": w_ref, "leverage": lev_ref}, "sleeves": {}}
    shares = {p: g0[p]["vs_carry_khl_same_days"]["2x"]["share_kept"] for p in PAIRS}
    cases = [("carry_khl", ci["C1b"], True, "khl", 1.0)]
    for p in PAIRS:
        cases.append((f"{p}_both_c1", ci["C1b"], False, "khl", 1.0))
        s = shares[p]
        cases.append((f"{p}_both_c1_mean_x_share", ci["C1b"], False, "share",
                      float(min(max(s, 0.0), 1.0)) if np.isfinite(s) else 0.0))
    cases.append(("kraken_onetrading_ot_c2", ci["C2"], False, "khl", 1.0))
    s = shares["kraken_onetrading"]
    cases.append(("kraken_onetrading_ot_c2_mean_x_share", ci["C2"], False, "share",
                  float(min(max(s, 0.0), 1.0)) if np.isfinite(s) else 0.0))
    for name, second, dummy, mean_mode, scale in cases:
        fixed = run(second, dummy=dummy, m_scale=scale, grid=grid)
        R0 = fixed["R"][:, 0]
        lad = fixed["ladder"]
        own = A.summarize_v2(run(second, dummy=dummy, m_scale=scale), stake)["1.0"]
        out["sleeves"][name] = {
            "mean": mean_mode, "m_scale": scale, "second_leg_input": {"events": second[0][0],
                                                                      "venue_years": second[0][1],
                                                                      "severities": second[1]} if not dummy else None,
            "at_reference_weight_and_leverage": {
                "weight": w_ref, "leverage": lev_ref,
                "one_in_20_loss_pct": 100 * eueu.quantile_loss(R0, w_ref, stake, lad, eb, 0.95),
                "one_in_100_loss_pct": 100 * eueu.quantile_loss(R0, w_ref, stake, lad, eb, 0.99),
                "eur_yr": float(-eueu.loss_at(R0, w_ref, stake, lad, eb).mean() * stake)},
            "weight_at_same_one_in_100": eueu.weight_at_limit(R0, stake, lad, eb, lim100, 0.99),
            "weight_at_same_one_in_20": eueu.weight_at_limit(R0, stake, lad, eb, lim20, 0.95),
            "allocator_own_pick": {k_: own[k_] for k_ in ("weights", "leverage", "eur_yr", "over_ladder_eur_yr",
                                                          "one_in_20_loss_pct", "one_in_100_loss_pct",
                                                          "p_beat_ladder")}}
        w100 = out["sleeves"][name]["weight_at_same_one_in_100"]
        out["sleeves"][name]["at_weight_same_one_in_100"] = {
            "weight": w100, "eur_yr": float(-eueu.loss_at(R0, w100, stake, lad, eb).mean() * stake),
            "one_in_20_loss_pct": 100 * eueu.quantile_loss(R0, w100, stake, lad, eb, 0.95)}
        print(name, json.dumps(out["sleeves"][name]["at_reference_weight_and_leverage"], default=float),
              "w@1in100", round(w100, 3), "own", own["weights"].get("CARRY_KHL"), own["leverage"].get("CARRY_KHL"))
    out["check_p_loss_event_per_year"] = {k_: eueu.p_loss_event(v[0][0], v[0][1], v[1]) for k_, v in ci.items()}
    vi = A.venue_inputs(o["venue"])["hyperliquid"]
    out["check_p_loss_event_per_year"]["hyperliquid_c3"] = eueu.p_loss_event(vi[0][0], vi[0][1], vi[1])
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "tail.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({"published": {k_: pub[k_] for k_ in ("weights", "leverage", "one_in_20_loss_pct",
                                                            "one_in_100_loss_pct")},
                      "reference": {k_: ref[k_] for k_ in ("weights", "leverage", "one_in_20_loss_pct",
                                                            "one_in_100_loss_pct")},
                      "checks": out["check_p_loss_event_per_year"]}, indent=1, default=float))


# ---------------------------------------------------------------- T3, the forward read (from 2027-06-30T01:00Z)
class Forward:
    """Rows of the T3 window from scripts/eueu_fetch.py forward (raw/), Kraken optionally from a root in R509's
    layout (carrylane: <venue>/prices|funding/<symbol>.parquet; archive: bars|funding). Every loader refuses a row
    after the window's last day instant (funding t <= end, bar open t < end)."""

    def __init__(self, root, kraken_root=None, kraken_layout="carrylane", t0=FWD_T0, end=FWD_END):
        self.raw, self.kroot, self.klayout, self.t0, self.end = Path(root) / "raw", kraken_root, kraken_layout, t0, end

    def _check(self, x, what, bars=False):
        if len(x) and (int(x.t.max()) >= self.end if bars else int(x.t.max()) > self.end):
            raise RuntimeError(f"{what}: a row after the T3 window reached the reader")
        return x[x.t >= self.t0 - 30 * DAY].reset_index(drop=True)

    def funding(self, venue, coin, book=True):
        if venue == "kraken":
            sym = E.contract("kraken", coin)
            if self.kroot:
                import pyarrow.parquet as pq
                p = Path(self.kroot) / "kraken" / "funding" / f"{sym}.parquet"
                if not p.exists():
                    return None
                x = pq.read_table(p, columns=["t", "rate"], filters=[("t", "<=", self.end)]).to_pandas()
            else:
                p = self.raw / "kraken_funding" / f"{sym}.json"
                if not p.exists():
                    return None
                d = json.loads(p.read_text())
                x = pd.DataFrame({"t": [int(pd.Timestamp(r["timestamp"]).value // 10**6) for r in d],
                                  "rate": [float(r["relativeFundingRate"]) for r in d]})
        elif venue == "bitstamp":
            rows = []
            for f in sorted((self.raw / "bs_frh").glob(f"{coin.lower()}usd-perp_*.json")):
                rows += [(int(r["timestamp"]) * 1000, float(r["funding_rate"]))
                         for r in json.loads(f.read_text()).get("funding_rate_history", [])]
            x = pd.DataFrame(rows, columns=["t", "rate"])
        else:
            rows = []
            for f in sorted((self.raw / "ot_frh").glob(f"{coin}_USD_P_*.json")):
                rows += [(int(r["time"]), float(r["funding_rate"]), float(r["mark_price"]))
                         for r in json.loads(f.read_text()).get("funding_rates", [])]
            x = pd.DataFrame(rows, columns=["t", "rate", "mark"])
        if x is None or not len(x):
            return None
        x = x.drop_duplicates("t").sort_values("t").reset_index(drop=True)
        return self._check(x, f"{venue} {coin} funding")

    def bars(self, venue, coin):
        if venue == "kraken":
            sym = E.contract("kraken", coin)
            if self.kroot:
                import pyarrow.parquet as pq
                sub = "prices" if self.klayout == "carrylane" else "bars"
                p = Path(self.kroot) / "kraken" / sub / f"{sym}.parquet"
                if not p.exists():
                    return None, 24
                x = pq.read_table(p, columns=["t", "close", "volume"], filters=[("t", "<", self.end)]).to_pandas()
            else:
                p = self.raw / "kraken_bars" / f"{sym}.json"
                if not p.exists():
                    return None, 24
                d = json.loads(p.read_text()).get("candles", [])
                x = pd.DataFrame({"t": [int(r["time"]) for r in d], "close": [float(r["close"]) for r in d],
                                  "volume": [float(r["volume"]) for r in d]})
        elif venue == "bitstamp":
            p = self.raw / "bs_ohlc" / f"{coin.lower()}usd-perp_1d.json"
            if not p.exists():
                return None, 24
            d = json.loads(p.read_text()).get("data", {}).get("ohlc", [])
            x = pd.DataFrame({"t": [int(r["timestamp"]) * 1000 for r in d], "close": [float(r["close"]) for r in d],
                              "volume": [float(r["volume"]) for r in d]})
        else:
            f = self.funding("onetrading", coin)
            if f is None:
                return None, 4
            x = pd.DataFrame({"t": f.t - 4 * H, "close": f.mark, "volume": 1.0})
            return self._check(x.sort_values("t").reset_index(drop=True), f"onetrading {coin} marks", bars=True), 4
        if not len(x):
            return None, 24
        x = x.drop_duplicates("t").sort_values("t").reset_index(drop=True)
        return self._check(x, f"{venue} {coin} bars", bars=True), 24


def mode_read(root=FWD_DATA, kraken_root=None, kraken_layout="carrylane", now=None, out_dir=None, pair=None,
              check_prereg=True):
    """T3, once: the frozen pair, R275's rule K 3, scored 2026-12-24..2027-06-29, PASS if the 2x net beats cash with
    NW t of the excess >= 2 (lab.eueu.decide_t3)."""
    if check_prereg:
        prereg.verify(PREREG)
    now = now or datetime.now(timezone.utc)
    if now < READ_FROM:
        raise SystemExit(f"T3 reads on or after {READ_FROM:%Y-%m-%dT%H:%MZ} (Kraken rows to 2027-06-30 are reserved "
                         f"by R569; the window ends 2027-06-30 00:00); now {now:%Y-%m-%dT%H:%MZ}")
    out_dir = Path(out_dir or RES)
    out_dir.mkdir(parents=True, exist_ok=True)
    flag = out_dir / ".t3_read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: T3 is read once")
    flag.write_text(now.strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    if pair is None:
        pair = json.loads((RES / "gate0.json").read_text())["t3_pair"]
    venue = PAIRS[pair]
    src = Forward(root, kraken_root, kraken_layout)
    nd, _ = eueu.daily_axis(FWD_T0, FWD_END)
    coins = [c for c in COINS[venue] if E.contract("kraken", c)]
    k, fee = eueu.K_SLOTS, eueu.fee_bp("kraken", venue)
    u = pair_universe(src, "kraken", venue, coins, FWD_T0, nd)
    w0 = (FWD_FIRST - FWD_T0) // DAY
    bk, rows, trades = run_book(u, k, fee, FWD_T0, w0=w0)
    full = []
    for c in coins:
        kd, vd = daily(src.funding("kraken", c), FWD_T0, nd), daily(src.funding(venue, c), FWD_T0, nd)
        full.append((kd[1] == FULL["kraken"]) & (vd[1] == FULL[venue]) if kd and vd else np.zeros(nd, bool))
    cover = eueu.cover_days(np.array(full) if full else np.zeros((0, nd), bool), w0, nd)
    res = {"pair": pair, "venue": venue, "coins": coins, "k": k, "read_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "first_day": str(pd.Timestamp(FWD_FIRST, unit="ms").date()), "scored_days": int(len(rows)),
           "cover_days": cover, "book": bk, "cash_bp_day": eueu.CASH_BP}
    for name in ("1x", "2x", "3x", "fees"):
        if len(rows):
            n, mu, t = eueu.excess_t(rows[f"net_{name}_bp"].to_numpy())
        else:
            n, mu, t = 0, float("nan"), float("nan")
        res[f"net_{name}"] = {"days": n, "net_bp": mu, "t_excess_over_cash": t}
    res["verdict"] = eueu.decide_t3(res["net_2x"]["net_bp"], res["net_2x"]["t_excess_over_cash"], cover)
    (out_dir / "t3_read.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k_: v for k_, v in res.items() if k_ != "book"}, indent=1, default=float))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "gate0", "tail", "read"])
    ap.add_argument("--root", default=str(FWD_DATA))
    ap.add_argument("--kraken-root", default=None)
    ap.add_argument("--kraken-layout", default="carrylane", choices=["carrylane", "archive"])
    a = ap.parse_args()
    if a.mode == "read":
        mode_read(a.root, a.kraken_root, a.kraken_layout)
    else:
        {"power": mode_power, "gate0": mode_gate0, "tail": mode_tail}[a.mode]()
