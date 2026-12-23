"""REBALANCE replay (docs/reviews/rebalance_20261223.md): margin transfers between the Kraken-long and Hyperliquid-short
accounts of CARRY_KHL on seen paths. An operations model: it decides no edge and takes no round id. Every series stops
before 2026-10-01 (filtered at read time; research/discovery/radar/denylist.csv).

usage:
  python scripts/rebalance_run.py     # -> docs/reviews/rebalance_20261223/*.csv, summary.json and
                                       #    research/allocator/transfer_costs.json (read by ALLOCATOR2's lab/allocator.py)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import rebalance as rb  # noqa: E402

OUT = ROOT / "docs" / "reviews" / "rebalance_20261223"
TABLE = ROOT / "research" / "allocator" / "transfer_costs.json"
TEVT = ROOT / "data" / "tail_evt_20261222"
KLINES = ROOT / "data" / "klines_1h"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
CAPACITY = ROOT / "docs" / "reviews" / "kraken_capacity_20261223" / "summary.json"
CUT_MS = 1790812800000                   # 2026-10-01T00:00:00Z: nothing at or after it is requested, kept or read
DAY_MS, HOUR_MS = 86_400_000, 3_600_000
MM_K = 0.05                              # Kraken EEA class E level I (docs/archive/answers_20261124.md:8)
EURUSD = 1.0706638097763062              # research/allocator/external_rates.json:11 (Yahoo close 2026-12-22)
FEE_USD = 1.0                            # Kraken USDC withdrawal on Arbitrum/Base 1 USDC; HL withdrawal $1 (facts.json)
GAS_USD = 0.0033                         # Arbitrum median transaction 2026-01..09 (data/gas_costs/gas.csv)
MIN_USD = 4.0                            # Kraken USDC (Arbitrum One) withdrawal minimum including fee (facts.json)
LIQ_EXTRA = (0.0023 + 0.0012) / 2        # re-entry cost per liquidated notional (scripts/tail_evt_run.py:141)
STAKES = (2000, 10000, 25000, 50000)
LEVS = (1.0, 1.5, 2.0)
CASH_BP = 1.219                          # CAPACITY's cash line (docs/reviews/kraken_capacity_20261223/capacity.csv)
PFU = 0.314
MAX_LIQ_RATE = 0.05                      # constraint: model liquidations per year (1 in 20 years)
N_BOOT, BLOCK, SEED = 200, 10, 20261223
BASKET_SIZE = 20                         # R275's slots (registry/rounds.csv R275: K20)


def policies():
    pol = [("calendar_1d", {"kind": "calendar", "every": 1}), ("calendar_7d", {"kind": "calendar", "every": 7}),
           ("none", {"kind": "none"})]
    for s in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        for rho in (0.5, 1.0):
            pol.append((f"band_s{s:g}_r{rho:g}", {"kind": "band", "s": s, "rho": rho, "every": 1}))
    return pol


def hurdle_pte(stake_eur):
    """EURBASE's French ladder, pre-tax-equivalent bp/day (docs/reviews/eur_base_20261223.md:50,67): Livret A 1.70%
    tax-free to 22,950 EUR, then LDDS 1.70% to 12,000 EUR, then an ESTR money-market fund 1.609% after tax."""
    a = min(stake_eur, 22_950.0)
    b = min(max(stake_eur - a, 0.0), 12_000.0)
    c = max(stake_eur - a - b, 0.0)
    rate = (a * 1.70 + b * 1.70 + c * 1.60867) / stake_eur
    return rate / 100 / 365 * 1e4 / (1 - PFU)


def carry_net(stake_eur, L):
    """CAPACITY's carry net of size-dependent trading cost calibrated to R510's walks, bp/day of the stake, at 1x and
    2x (summary.json capacity_calibrated, class thin_calibrated_R510, cost multiplier 1, taker); 1.5x interpolated."""
    rows = json.loads(CAPACITY.read_text())["capacity_calibrated"]["rows"]
    v = {}
    for blk in rows:
        if blk["mult"] == 1.0 and blk["maker"] == 0.0 and blk.get("class") == "thin_calibrated_R510":
            for r in blk["rows"]:
                v[(blk["lev"], r["stake_eur"])] = r["net_bp_day"]
    lo, hi = v[(1.0, stake_eur)], v[(2.0, stake_eur)]
    return lo + (L - 1.0) * (hi - lo)


def bars_from_ohlc(c, h, lo):
    """(r, x_down, r, x_up) bars from close/high/low arrays: return close-to-close and both excursions from the
    previous close. The same price serves both legs (the two venues' prices of one coin; basis ignored)."""
    prev = c[:-1]
    r = c[1:] / prev - 1.0
    xd = np.maximum(0.0, 1.0 - lo[1:] / prev)
    xu = np.maximum(0.0, h[1:] / prev - 1.0)
    return r, xd, xu


def load_kraken_mark():
    """{hl coin: DataFrame(t, high, low, close)} of Kraken daily mark candles, t < 2026-10-01 at read time."""
    sym = pd.read_csv(SYMBOLS)
    out = {}
    for row in sym.itertuples():
        f = TEVT / "kraken_mark_1d" / f"{row.kraken}.parquet"
        if not f.exists():
            continue
        t = pq.read_table(f, columns=["t", "high", "low", "close"], filters=[("t", "<", CUT_MS)]).to_pandas()
        assert t.t.max() < CUT_MS
        t = t[(t.close > 0) & (t.low > 0)].sort_values("t").drop_duplicates("t")
        if len(t) > 400:
            out[row.hyperliquid] = t
    return out


def hl_mm():
    meta = json.loads((TEVT / "hl_meta.json").read_text())
    from lab.liquidation import hl_maintenance_rate
    return {u["name"]: hl_maintenance_rate(u["maxLeverage"]) for u in meta["universe"]}


def basket(marks, mmh, k=BASKET_SIZE):
    """Equal-weight basket of the k coins with the longest daily mark history that Hyperliquid lists. The basket's
    adverse excursion is the mean of the coins' excursions (an upper bound: coins do not all hit their low at once)."""
    first = sorted((float(df.t.min()), coin) for coin, df in marks.items() if coin in mmh)
    coins = [c for _, c in first[:k]]
    start = max(marks[c].t.min() for c in coins)
    days = np.arange(start, CUT_MS, DAY_MS)
    R, XD, XU = [], [], []
    for c in coins:
        df = marks[c].set_index("t").reindex(days).ffill()
        r, xd, xu = bars_from_ohlc(df.close.to_numpy(), df.high.to_numpy(), df.low.to_numpy())
        R.append(r), XD.append(xd), XU.append(xu)
    R, XD, XU = np.mean(R, axis=0), np.mean(XD, axis=0), np.mean(XU, axis=0)
    return coins, days[1:], np.column_stack([R, XD, R, XU]), float(np.mean([mmh[c] for c in coins]))


def boot_paths(bars, rng, n=N_BOOT, days=365, block=BLOCK):
    T = len(bars)
    m = int(np.ceil(days / block))
    idx = ((rng.integers(0, T, (n, m))[:, :, None] + np.arange(block)) % T).reshape(n, -1)[:, :days]
    return [bars[i] for i in idx]


def run_path(bars, L, mm_s, pol, total=1.0, bars_per_day=1, **kw):
    N = L * total / 2.0
    return rb.replay([tuple(b) for b in bars], N, total, MM_K, mm_s, pol, liq_extra=LIQ_EXTRA,
                     hours_per_bar=24.0 / bars_per_day, **kw)


def basket_study(bars, mm_s, rng):
    years = len(bars) / 365.0
    rows = []
    boots = boot_paths(bars, rng)
    for L in LEVS:
        for name, pol in policies():
            seen = run_path(bars, L, mm_s, pol)
            bt = [run_path(b, L, mm_s, pol) for b in boots]
            rows.append({"L": L, "policy": name, "years": years, "transfers_yr": seen["transfers"] / years,
                         "forced": seen["forced"], "moved_pct_yr": 100 * seen["moved"] / years,
                         "liq_seen": seen["liq"], "liq_long": seen["liq_long"], "liq_short": seen["liq_short"],
                         "liq_days": ";".join(str(i) for i in seen["liq_bars"]),
                         "loss_liq_bp_day_seen": 1e4 * seen["loss_liq"] / len(bars),
                         "closest_long": seen["closest_long"], "closest_short": seen["closest_short"],
                         "liq_model_yr": float(np.mean([b["liq"] for b in bt])),
                         "loss_liq_bp_day_model": 1e4 * float(np.mean([b["loss_liq"] for b in bt])) / 365,
                         "transfers_yr_model": float(np.mean([b["transfers"] for b in bt]))})
    return pd.DataFrame(rows)


def per_stake(bars, mm_s, study):
    """Transfer cost per stake with the 4 USDC minimum (a calendar transfer below it is skipped), fees at 1x/2x/3x."""
    years = len(bars) / 365.0
    out = []
    for stake in STAKES:
        W = stake * EURUSD
        for L in LEVS:
            for name, pol in policies():
                seen = run_path(bars, L, mm_s, pol, total=W, min_transfer=MIN_USD)
                base = study[(study.L == L) & (study.policy == name)].iloc[0]
                n_yr = seen["transfers"] / years
                cost = {m: n_yr * (m * FEE_USD + GAS_USD) / W / 365 * 1e4 for m in (1, 2, 3)}
                liq_bp = base.loss_liq_bp_day_model
                net = carry_net(stake, L)
                out.append({"stake_eur": stake, "L": L, "policy": name, "transfers_yr": n_yr,
                            "cost_bp_day": cost[1], "cost_bp_day_2x": cost[2], "cost_bp_day_3x": cost[3],
                            "liq_seen": seen["liq"], "liq_model_yr": base.liq_model_yr, "liq_bp_day_model": liq_bp,
                            "carry_net_capacity": net, "hurdle_pte": hurdle_pte(stake),
                            "excess_vs_ladder": net - cost[1] - liq_bp - hurdle_pte(stake),
                            "excess_vs_ladder_2x": net - cost[2] - liq_bp - hurdle_pte(stake),
                            "excess_vs_ladder_3x": net - cost[3] - liq_bp - hurdle_pte(stake),
                            "feasible": bool(seen["liq"] == 0 and base.liq_model_yr <= MAX_LIQ_RATE)})
    return pd.DataFrame(out)


def best(ps):
    rows = []
    for (stake, L), g in ps.groupby(["stake_eur", "L"]):
        g = g.assign(drag=g.cost_bp_day + g.liq_bp_day_model)
        f = g[g.feasible]
        pick = (f if len(f) else g).sort_values(["drag", "transfers_yr"]).iloc[0]
        rows.append(dict(pick, any_feasible=bool(len(f))))
    return pd.DataFrame(rows)


def split_check(bars, mm_s, pick):
    """Choose the band on the first half of the path, read it on the second (the selection is otherwise in sample)."""
    h = len(bars) // 2
    out = []
    for L in LEVS:
        cand = []
        for name, pol in policies():
            a = run_path(bars[:h], L, mm_s, pol)
            if a["liq"] == 0:
                cand.append((a["transfers"], name, pol))
        if not cand:
            out.append({"L": L, "chosen_first_half": None})
            continue
        n, name, pol = min(cand, key=lambda x: x[0])
        b = run_path(bars[h:], L, mm_s, pol)
        out.append({"L": L, "chosen_first_half": name, "transfers_yr_first": n / (h / 365),
                    "transfers_yr_second": b["transfers"] / ((len(bars) - h) / 365), "liq_second": b["liq"],
                    "closest_second": max(b["closest_long"], b["closest_short"])})
    return pd.DataFrame(out)


def hourly_pairs():
    """BTC and ETH single pairs on Binance 1h klines 2022-01..2026-09 (t < 2026-10-01 at read time): daily against
    hourly checks and a one-hour latency."""
    meta = json.loads((TEVT / "hl_meta.json").read_text())
    mlev = {u["name"]: u["maxLeverage"] for u in meta["universe"]}
    rows = []
    for coin in ("BTC", "ETH"):
        t = pq.read_table(KLINES / f"{coin}USDT.parquet", columns=["t", "high", "low", "close"],
                          filters=[("t", "<", CUT_MS), ("t", ">=", 1640995200000)]).to_pandas().sort_values("t")
        assert t.t.max() < CUT_MS
        r, xd, xu = bars_from_ohlc(t.close.to_numpy(), t.high.to_numpy(), t.low.to_numpy())
        bars = np.column_stack([r, xd, r, xu])
        years = len(bars) / (365 * 24)
        mm_s = 1.0 / (2.0 * mlev[coin])
        worst = int(np.argmax(xd))
        for L in LEVS:
            for name, pol, every, lat in (("calendar_1d", {"kind": "calendar"}, 24, 0),
                                          ("calendar_7d", {"kind": "calendar"}, 168, 0),
                                          ("none", {"kind": "none"}, 1, 0),
                                          ("band_s0.5_daily", {"kind": "band", "s": 0.5, "rho": 1.0}, 24, 0),
                                          ("band_s0.5_daily_lat1h", {"kind": "band", "s": 0.5, "rho": 1.0}, 24, 1),
                                          ("band_s0.5_hourly", {"kind": "band", "s": 0.5, "rho": 1.0}, 1, 0),
                                          ("band_s0.5_hourly_lat1h", {"kind": "band", "s": 0.5, "rho": 1.0}, 1, 1),
                                          ("band_s0.7_daily", {"kind": "band", "s": 0.7, "rho": 1.0}, 24, 0),
                                          ("band_s0.3_daily", {"kind": "band", "s": 0.3, "rho": 1.0}, 24, 0)):
                o = run_path(bars, L, mm_s, dict(pol, every=every), bars_per_day=24, latency=lat)
                rows.append({"coin": coin, "L": L, "policy": name, "years": years, "mm_hl": mm_s,
                             "transfers_yr": o["transfers"] / years, "liq": o["liq"], "liq_long": o["liq_long"],
                             "liq_short": o["liq_short"], "closest_long": o["closest_long"],
                             "closest_short": o["closest_short"],
                             "worst_hour_utc": pd.Timestamp(int(t.t.iloc[worst + 1]), unit="ms").isoformat(),
                             "worst_hour_drop_pct": 100 * float(xd[worst])})
    return pd.DataFrame(rows)


def coin_pairs(marks, mmh, coins):
    """Each basket coin alone (one coin per account, daily Kraken marks for both legs)."""
    rows = []
    sel = [("calendar_1d", {"kind": "calendar", "every": 1}), ("calendar_7d", {"kind": "calendar", "every": 7}),
           ("none", {"kind": "none"}), ("band_s0.5_r1", {"kind": "band", "s": 0.5, "rho": 1.0, "every": 1}),
           ("band_s0.7_r1", {"kind": "band", "s": 0.7, "rho": 1.0, "every": 1})]
    for c in coins:
        df = marks[c]
        r, xd, xu = bars_from_ohlc(df.close.to_numpy(), df.high.to_numpy(), df.low.to_numpy())
        bars = np.column_stack([r, xd, r, xu])
        years = len(bars) / 365.0
        for L in LEVS:
            for name, pol in sel:
                o = run_path(bars, L, mmh[c], pol)
                rows.append({"coin": c, "L": L, "policy": name, "years": years, "transfers_yr": o["transfers"] / years,
                             "liq": o["liq"], "liq_per_year": o["liq"] / years,
                             "liq_days": ";".join(str(pd.Timestamp(int(df.t.iloc[i + 1]), unit="ms").date())
                                                  for i in o["liq_bars"])})
    return pd.DataFrame(rows)


def second_source(marks, coins):
    """The short leg's excursion is read from Kraken's daily mark. Check it against Hyperliquid's own 1h candles
    (2026-06..09, data/tail_evt_20261222/hl_1h) aggregated to UTC days, and Kraken's BTC mark close against Binance's
    BTCUSDT 1h close at 00:00 UTC (2022-06..2026-09)."""
    rows = []
    for c in coins:
        f = TEVT / "hl_1h" / f"{c}.parquet"
        if not f.exists():
            continue
        h = pq.read_table(f, columns=["t", "high", "low", "close"], filters=[("t", "<", CUT_MS)]).to_pandas()
        assert h.t.max() < CUT_MS
        h["d"] = h.t // DAY_MS * DAY_MS
        g = h.sort_values("t").groupby("d").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"))
        k = marks[c].set_index("t")[["high", "low", "close"]]
        j = g.join(k, how="inner", lsuffix="_hl", rsuffix="_k").sort_index()
        if len(j) < 30:
            continue
        up_hl = (j.high_hl / j.close_hl.shift(1) - 1).clip(lower=0).dropna()
        up_k = (j.high_k / j.close_k.shift(1) - 1).clip(lower=0).dropna()
        dn_hl = (1 - j.low_hl / j.close_hl.shift(1)).clip(lower=0).dropna()
        dn_k = (1 - j.low_k / j.close_k.shift(1)).clip(lower=0).dropna()
        rows.append({"coin": c, "days": len(up_hl), "up_mean_hl": up_hl.mean(), "up_mean_kmark": up_k.mean(),
                     "up_max_hl": up_hl.max(), "up_max_kmark": up_k.max(), "up_corr": up_hl.corr(up_k),
                     "down_mean_hl": dn_hl.mean(), "down_mean_kmark": dn_k.mean(), "down_max_hl": dn_hl.max(),
                     "down_max_kmark": dn_k.max(), "down_corr": dn_hl.corr(dn_k)})
    b = pq.read_table(KLINES / "BTCUSDT.parquet", columns=["t", "open"], filters=[("t", "<", CUT_MS)]).to_pandas()
    b = b[b.t % DAY_MS == 0].set_index("t").open
    k = marks["BTC"].set_index("t").close
    jj = pd.concat([b.rename("binance_open_00utc"), k.rename("kraken_mark_close")], axis=1, join="inner")
    jj.index = jj.index + 0
    k_prev = marks["BTC"].assign(t=marks["BTC"].t + DAY_MS).set_index("t").close
    jj = pd.concat([b.rename("binance_open_00utc"), k_prev.rename("kraken_mark_close_prev_day")], axis=1, join="inner")
    diff_bp = 1e4 * (jj.kraken_mark_close_prev_day / jj.binance_open_00utc - 1)
    return pd.DataFrame(rows), {"btc_days": int(len(diff_bp)), "btc_median_abs_bp": float(diff_bp.abs().median()),
                                "btc_p99_abs_bp": float(diff_bp.abs().quantile(0.99))}


def eur_charge(bars, mm_s):
    """Kraken's charge on losses not backed by USD (0.0025%/h up to 100k USD, facts.json) when part of the Kraken
    account is EUR: share 0.7 (EURBASE's B2, 30% USDC buffer) or 1.0 (all EUR), band s 0.6 and no transfers."""
    rows = []
    for L in LEVS:
        for name, pol in (("band_s0.6_r1", {"kind": "band", "s": 0.6, "rho": 1.0, "every": 1}), ("none", {"kind": "none"})):
            for share in (0.7, 1.0):
                N = L / 2.0
                el, _ = rb.centre_split(1.0, N, MM_K, mm_s)
                o = run_path(bars, L, mm_s, pol, neg_rate=0.000025, eur_long=share * el)
                rows.append({"L": L, "policy": name, "eur_share_kraken": share,
                             "charge_bp_day": 1e4 * o["charge"] / len(bars)})
    return pd.DataFrame(rows)


RULE = "band_s0.6_r1"                     # the operating rule of the review: one band for every leverage


def table_json(bst, ps, generated):
    """research/allocator/transfer_costs.json: the operating rule's fee cost (bp_day, read by ALLOCATOR2's
    lab/allocator.py transfer_cost_fn) and the cost-minimising feasible band beside it."""
    rows = []
    for r in bst.itertuples():
        rule = ps[(ps.stake_eur == r.stake_eur) & (ps.L == r.L) & (ps.policy == RULE)].iloc[0]
        rows.append({"stake_eur": int(r.stake_eur), "leverage": float(r.L), "bp_day": round(float(rule.cost_bp_day), 4),
                     "bp_day_fee_2x": round(float(rule.cost_bp_day_2x), 4),
                     "bp_day_fee_3x": round(float(rule.cost_bp_day_3x), 4), "policy": RULE,
                     "transfers_per_year": round(float(rule.transfers_yr), 2), "liq_seen": int(rule.liq_seen),
                     "liq_model_per_year": round(float(rule.liq_model_yr), 4),
                     "liq_bp_day_model": round(float(rule.liq_bp_day_model), 4),
                     "policy_cost_min": r.policy, "bp_day_cost_min": round(float(r.cost_bp_day), 4),
                     "liq_model_per_year_cost_min": round(float(r.liq_model_yr), 4),
                     "source": "docs/reviews/rebalance_20261223/per_stake.csv (scripts/rebalance_run.py)"})
    return {"schema": "transfer-costs/1", "generated_utc": generated, "units": "bp/day of the carry book's capital",
            "note": ("Margin transfers between the Kraken-long and Hyperliquid-short accounts of CARRY_KHL (20-coin "
                     "basket, daily check, 2022-06..2026-09 marks). bp_day = fees of the review's operating rule "
                     "(band s 0.6: move to the centre split when either account has used 40% of its distance; "
                     "1 USD per transfer + gas); policy_cost_min = the cheapest band with no liquidation on the path "
                     "and <= 0.05 model liquidations a year. Liquidation losses are not in bp_day."),
            "source": "docs/reviews/rebalance_20261223.md", "rows": rows}


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    marks = load_kraken_mark()
    mmh = hl_mm()
    coins, days, bars, mm_s = basket(marks, mmh)
    print(f"basket {len(coins)} coins {pd.Timestamp(int(days[0]), unit='ms').date()}..{pd.Timestamp(int(days[-1]), unit='ms').date()} "
          f"{len(bars)} days mm_hl {mm_s:.4f}", flush=True)
    worst = int(np.argmax(bars[:, 1]))
    study = basket_study(bars, mm_s, rng)
    study.to_csv(OUT / "policies_basket.csv", index=False)
    print(f"basket study {time.time() - t0:.0f}s", flush=True)
    ps = per_stake(bars, mm_s, study)
    ps.to_csv(OUT / "per_stake.csv", index=False)
    bst = best(ps)
    bst.to_csv(OUT / "best.csv", index=False)
    sc = split_check(bars, mm_s, bst)
    sc.to_csv(OUT / "split_check.csv", index=False)
    hp = hourly_pairs()
    hp.to_csv(OUT / "pairs_hourly.csv", index=False)
    print(f"hourly pairs {time.time() - t0:.0f}s", flush=True)
    eur_charge(bars, mm_s).to_csv(OUT / "eur_charge.csv", index=False)
    ss, btc = second_source(marks, coins)
    ss.to_csv(OUT / "second_source.csv", index=False)
    cp = coin_pairs(marks, mmh, coins)
    cp.to_csv(OUT / "coins_daily.csv", index=False)
    generated = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    summary = {"generated_utc": generated, "coins": coins, "mm_kraken": MM_K, "mm_hl_basket": mm_s,
               "first_day": str(pd.Timestamp(int(days[0]), unit="ms").date()),
               "last_day": str(pd.Timestamp(int(days[-1]), unit="ms").date()), "days": int(len(bars)),
               "worst_day": str(pd.Timestamp(int(days[worst]), unit="ms").date()),
               "worst_day_basket_drop_pct": 100 * float(bars[worst, 1]),
               "daily_sd_pct": 100 * float(np.std(bars[:, 0])), "eurusd": EURUSD, "fee_usd": FEE_USD,
               "gas_usd": GAS_USD, "min_usd": MIN_USD, "max_liq_rate": MAX_LIQ_RATE, "n_boot": N_BOOT,
               "block": BLOCK, "seed": SEED, "second_source_btc": btc,
               "second_source_hl": {"coins": int(len(ss)), "up_mean_ratio_hl_over_kmark":
                                    float(ss.up_mean_hl.sum() / ss.up_mean_kmark.sum()),
                                    "down_mean_ratio_hl_over_kmark": float(ss.down_mean_hl.sum() / ss.down_mean_kmark.sum()),
                                    "up_corr_median": float(ss.up_corr.median()),
                                    "down_corr_median": float(ss.down_corr.median())},
               "hurdle_pte": {s: hurdle_pte(s) for s in STAKES},
               "carry_net_capacity": {f"{s}_{L:g}": carry_net(s, L) for s in STAKES for L in LEVS},
               "coin_pairs": cp.groupby(["L", "policy"]).agg(liq=("liq", "sum"), coins_liq=("liq", lambda x: int((x > 0).sum())),
                                                             transfers_yr=("transfers_yr", "median")).reset_index()
               .to_dict(orient="records")}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
    TABLE.write_text(json.dumps(table_json(bst, ps, generated), indent=1) + "\n")
    print(bst[["stake_eur", "L", "policy", "transfers_yr", "cost_bp_day", "liq_seen", "liq_model_yr",
               "liq_bp_day_model", "carry_net_capacity", "excess_vs_ladder", "any_feasible"]].to_string(index=False))
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
