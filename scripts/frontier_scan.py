"""FRONTIER descriptive probes on seen data (docs/reviews/frontier_scan_20261222.md); no trade, no verdict.

Split (declared and committed in f480f3e3d before any statistic): airdrop events with price_day >= 2025-07-01 are
dropped before any price column is read; they stay unread for a possible frozen test.

Writes docs/reviews/frontier_scan_20261222/:
  airdrop_value.csv   per described event: reward value at the listing-day close, in USD and in BNB
  hodler_yield.csv    12-month (2024-07-01..2025-06-30) BNB-equivalent value per program, per-BNB yield by denominator
  m297.csv            per described event: listing-day close to day 6 / day 29 close, BTC-adjusted, HL funding of a short
  predmkt.csv         snapshot summary of fee-inclusive basket edges (Kalshi, Polymarket), by validity class
  ranking.csv         EV per week of each never-tested candidate (process_v2 section 5 method, times access)
  depeg.csv           stablecoin/USDT daily closes below 0.99 before 2025-07-01: buy at the close, sell at the first
                      close >= 0.998 or on day 30 (data/frontier_stable_1d, fetched for months before 2025-07 only)
Usage: python scripts/frontier_scan.py
"""
from __future__ import annotations

import io
import json
import math
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AIR = ROOT / "data" / "frontier_binance_airdrops"
PRED = ROOT / "data" / "frontier_predmkt_20261222"
HL = ROOT / "data" / "allvenue_funding" / "hyperliquid"
OUT = ROOT / "docs" / "reviews" / "frontier_scan_20261222"
SPLIT = "2025-07-01"
WIN = ("2024-07-01", "2025-06-30")            # the last 12 described months (HODLer began 2024-07 in this list)
BNB_POOL_SHARE = {"hodler": 1.0, "megadrop": 1.0, "launchpool": 0.8}  # Launchpool BNB pool ~80-85% (CATI 85, ETHFI 80)
DENOMS = (10e6, 20e6, 30e6)                  # total BNB sharing an airdrop: unknown, bracketed
HL_TAKER_BP = 4.5                            # Hyperliquid base-tier taker fee per side
STABLE = ROOT / "data" / "frontier_stable_1d"
DEPEG_IN, DEPEG_OUT, DEPEG_MAX_D = 0.99, 0.998, 30
STABLE_COST_BP = 20.0                        # per side, a retail stablecoin-pair taker fee (assumed; see the review)


def described(events: pd.DataFrame) -> pd.DataFrame:
    """Rows before the split; the caller must not touch price columns of the others."""
    return events[events["price_day"] < SPLIT].copy()


def pair_units(sym: str) -> float:
    """Tokens per quoted unit: Binance quotes some small-price tokens per 1000 (1000CAT, 1000SATS) or per million (1M...)."""
    if sym.startswith("1000000"):
        return 1e6
    if sym.startswith("1000"):
        return 1e3
    if sym.startswith("1M"):
        return 1e6
    return 1.0


def bnb_value(rewards: float, price: float, bnb_price: float, share: float = 1.0) -> float:
    """BNB-equivalent value of the part of an airdrop that goes to BNB holders: rewards * share * price / BNB price."""
    return rewards * share * price / bnb_price


def per_bnb_yield_bp(value_bnb: float, total_bnb: float) -> float:
    """Yield in bp of one BNB from one airdrop: value in BNB / BNB sharing it * 1e4."""
    return value_bnb / total_bnb * 1e4


def short_net_bp(r: float, funding_short: float, cost_bp_side: float, mult: float = 1.0) -> float:
    """Net bp of a 1x short held over a return r (fraction): -r * 1e4 + funding received (fraction) * 1e4 - 2 sides of cost."""
    return -r * 1e4 + funding_short * 1e4 - 2 * cost_bp_side * mult


def day_cluster_t(x: pd.Series, day: pd.Series) -> float:
    """t of the mean with events clustered by calendar day (day means, then iid t over days)."""
    m = x.groupby(day).mean()
    if len(m) < 3 or m.std(ddof=1) == 0:
        return float("nan")
    return float(m.mean() / (m.std(ddof=1) / math.sqrt(len(m))))


def btc_daily() -> pd.Series:
    k = pd.read_parquet(ROOT / "data" / "klines_1h" / "BTCUSDT.parquet", columns=["t", "close"])
    k["d"] = pd.to_datetime(k.t, unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    return k.groupby("d").close.last()


def hl_funding(sym: str) -> pd.DataFrame | None:
    p = HL / "funding" / f"{sym}.parquet"
    if not p.exists():
        return None
    f = pd.read_parquet(p, columns=["t", "rate"])
    f["t"] = pd.to_datetime(f.t, unit="ms", utc=True)
    return f


def airdrops() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ev = pd.read_csv(AIR / "events.csv")
    n_all = len(ev)
    d = described(ev)
    del ev                                   # nothing below sees the unread rows
    d["share"] = d.program.map(BNB_POOL_SHARE)
    ok = d.rewards_tokens.notna() & d.close_d0.notna() & d.bnb_close_d0.notna()
    d["units"] = [pair_units(x) if isinstance(x, str) else 1.0 for x in d.symbol]   # rewards are in tokens, prices per pair unit
    d["value_usd_d0"] = np.where(ok, d.rewards_tokens / d.units * d.share * d.close_d0, np.nan)
    d["value_bnb_d0"] = np.where(ok, [bnb_value(r / u, p, b, s) if k else np.nan for r, u, p, b, s, k in
                                      zip(d.rewards_tokens, d.units, d.close_d0, d.bnb_close_d0, d.share, ok)], np.nan)
    d["d6_over_d0"] = d.close_d6 / d.close_d0
    av = d[["release_utc", "price_day", "program", "symbol", "rewards_tokens", "units", "rewards_pct_supply", "share", "close_d0",
            "bnb_close_d0", "value_usd_d0", "value_bnb_d0", "d6_over_d0", "eligible_jurisdiction_clause"]]
    # 12-month window, per program
    w = d[(d.price_day >= WIN[0]) & (d.price_day <= WIN[1])]
    rows = []
    for prog, g in list(w.groupby("program")) + [("all", w)]:
        vb, vu = g.value_bnb_d0.sum(), g.value_usd_d0.sum()
        vb6 = (g.value_bnb_d0 * g.d6_over_d0).sum()
        r = {"program": prog, "events": len(g), "priced": int(g.value_bnb_d0.notna().sum()), "value_usd_d0": round(vu),
             "value_bnb_d0": round(vb), "value_bnb_at_d6_price": round(vb6)}
        for D in DENOMS:
            r[f"yield_pct_yr_{int(D / 1e6)}M"] = round(vb / D * 100, 2)
            r[f"bp_day_{int(D / 1e6)}M"] = round(vb / D * 1e4 / 365, 2)
        rows.append(r)
    hy = pd.DataFrame(rows)
    # M297: listing-day close -> day 6 / day 29, BTC-adjusted, with Hyperliquid funding paid or received by a short
    btc = btc_daily()
    m = d[d.symbol.notna() & d.close_d0.notna() & d.close_d6.notna()].copy()
    m["r6"] = m.close_d6 / m.close_d0 - 1
    m["r29"] = m.close_d29 / m.close_d0 - 1
    day = pd.to_datetime(m.price_day, utc=True)
    m["btc_r6"] = [btc.get((x + pd.Timedelta(days=6)).strftime("%Y-%m-%d"), np.nan) / btc.get(x.strftime("%Y-%m-%d"), np.nan) - 1 for x in day]
    m["btc_r29"] = [btc.get((x + pd.Timedelta(days=29)).strftime("%Y-%m-%d"), np.nan) / btc.get(x.strftime("%Y-%m-%d"), np.nan) - 1 for x in day]
    hl_first, hl_f6, hl_n6, hl_f29 = [], [], [], []
    for s, x in zip(m.symbol, day):
        f = hl_funding(s)
        if f is None or f.empty:
            hl_first.append(None); hl_f6.append(np.nan); hl_n6.append(0); hl_f29.append(np.nan)
            continue
        hl_first.append(f.t.min().strftime("%Y-%m-%d"))
        a, b = x + pd.Timedelta(hours=24), x + pd.Timedelta(days=7)      # d0 close .. d6 close
        g = f[(f.t >= a) & (f.t < b)]
        hl_f6.append(g.rate.sum() if len(g) >= 120 else np.nan)           # short receives +rate per hour
        hl_n6.append(len(g))
        g29 = f[(f.t >= a) & (f.t < x + pd.Timedelta(days=30))]                # d0 close .. d29 close
        hl_f29.append(g29.rate.sum() if len(g29) >= 600 else np.nan)
    m["hl_first_funding"] = hl_first
    m["hl_listed_by_d0"] = [int(h is not None and h <= p) for h, p in zip(hl_first, m.price_day)]
    m["hl_funding_short_d0_d6"] = hl_f6
    m["hl_hours_d0_d6"] = hl_n6
    m["hl_funding_short_d0_d29"] = hl_f29
    m297 = m[["price_day", "program", "symbol", "rewards_pct_supply", "close_d0", "r6", "r29", "btc_r6", "btc_r29",
              "hl_first_funding", "hl_listed_by_d0", "hl_funding_short_d0_d6", "hl_hours_d0_d6", "hl_funding_short_d0_d29"]]
    print(f"airdrops: {n_all} rows on disk, {len(d)} described (price_day < {SPLIT}), {n_all - len(d)} unread")
    return av, hy, m297


def m297_summary(m: pd.DataFrame) -> list[dict]:
    out = []
    for name, g in (("all", m), ("hodler", m[m.program == "hodler"]), ("launchpool", m[m.program == "launchpool"]),
                    ("hl_listed_by_d0", m[m.hl_listed_by_d0 == 1])):
        for h in ("6", "29"):
            x = g[f"r{h}"] - g[f"btc_r{h}"]
            x = x.dropna()
            dd = g.loc[x.index, "price_day"]
            r = {"set": name, "h_days": int(h) + 1 if h == "6" else 30, "n": len(x), "days": dd.nunique(),
                 "mean_excess_short_bp": round(-x.mean() * 1e4, 1), "median_excess_short_bp": round(-x.median() * 1e4, 1),
                 "t_day_cluster": round(-day_cluster_t(x, dd), 2), "share_falling": round(float((x < 0).mean()), 2),
                 "worst_short_bp": round(-x.max() * 1e4, 0)}
            fz = g.loc[x.index, "hl_funding_short_d0_d6" if h == "6" else "hl_funding_short_d0_d29"]
            r["hl_funding_short_mean_bp"] = round(fz.mean() * 1e4, 1) if fz.notna().any() else None
            r["hl_funding_n"] = int(fz.notna().sum())
            both = x[fz.notna()] if fz.notna().any() else x.iloc[:0]
            r["excess_short_with_hl_funding_bp"] = round((-both + fz.dropna()).mean() * 1e4, 1) if len(both) else None
            for k in (1, 2, 3):
                cost = 2 * (HL_TAKER_BP + 10.0) * k          # taker + 10 bp slippage per side, at 1x/2x/3x
                r[f"net_short_{k}x_bp"] = round(-x.mean() * 1e4 - cost, 1)
            out.append(r)
    return out


def predmkt() -> pd.DataFrame:
    k = pd.read_csv(PRED / "kalshi_sums.csv")
    p = pd.read_csv(PRED / "poly_sums.csv")
    rows = []

    def add(venue, label, g, edge, cost=None, days=None):
        e = g[edge]
        pos = g[e > 0]
        r = {"venue": venue, "class": label, "events": len(g), "with_quotes": int(e.notna().sum()), "edge_pos": len(pos),
             "edge_pos_ge_1c": int((e >= 0.01).sum()), "median_edge_pos": round(float(pos[edge].median()), 4) if len(pos) else None,
             "max_edge": round(float(e.max()), 4) if e.notna().any() else None}
        if len(pos) and days is not None:
            dd = pos[days]
            r["median_days_pos"] = round(float(dd.median()), 1) if dd.notna().any() else None
            if cost is not None:
                ret = pos[edge] / pos[cost] / pos[days].clip(lower=1) * 1e4
                r["median_bp_per_day_on_cost"] = round(float(ret.median()), 2) if ret.notna().any() else None
        rows.append(r)

    near = k.sum_yes_bid >= 0.95                        # the market itself prices the listed set as near-exhaustive
    add("kalshi", "buy all NO (exclusive set: valid)", k, "edge_no_fee", "cost_no_fee", "days_to_close")
    add("kalshi", "buy all YES, any set (exhaustiveness unverified)", k, "edge_yes_fee", None, "days_to_close")
    add("kalshi", "buy all YES, sum of YES bids >= 0.95", k[near], "edge_yes_fee", None, "days_to_close")
    pn = p.sum_yes_bid >= 0.95
    add("polymarket", "buy all NO, bid proxy (valid)", p, "edge_no_bidproxy", None, "days_to_end")
    add("polymarket", "buy all YES, any set (exhaustiveness unverified)", p, "edge_yes", None, "days_to_end")
    add("polymarket", "buy all YES, not augmented and sum of YES bids >= 0.95", p[(p.augmented == 0) & pn], "edge_yes", None, "days_to_end")
    if "book_edge_yes" in p:
        add("polymarket", "CLOB top of book, buy all YES (24 events booked)", p[p.book_edge_yes.notna()], "book_edge_yes", None, "days_to_end")
        add("polymarket", "CLOB top of book, buy all NO (24 events booked)", p[p.book_edge_no.notna()], "book_edge_no", None, "days_to_end")
    return pd.DataFrame(rows)


STAKE_EUR = 20_000
# (candidate, net %/yr if real, P(real), P(access from France), weeks of work): judgment anchored on the probes
CANDIDATES = [
    ("EEA earn/launchpool programs (overlaps process_v2 bet 1)", 2.0, 0.5, 0.5, 1),
    ("M297 post-airdrop short on HL, 30 days", 3.0, 0.15, 1.0, 1),
    ("Depeg buying overlay on stable cash", 0.5, 0.3, 1.0, 1),
    ("Points farming (already measured: 1-3 bp of volume)", 2.0, 0.2, 1.0, 3),
    ("Hedged AMM LP", 2.0, 0.1, 1.0, 2),
    ("EU ETP premium/discount", 0.5, 0.05, 1.0, 1),
    ("Put-call parity", 1.0, 0.05, 0.5, 2),
    ("Binance HODLer yield, hedged", 8.0, 0.6, 0.0, 1),
    ("Prediction-market sums", 0.5, 0.1, 0.0, 1),
]


def ev_per_week(net_pct: float, p_real: float, p_access: float, weeks: float, stake: float = STAKE_EUR) -> float:
    """EUR per year per week of work: stake x net %/yr x P(real) x P(access) / weeks (process_v2 section 5, with access)."""
    return stake * net_pct / 100.0 * p_real * p_access / weeks


def ranking() -> pd.DataFrame:
    rows = [{"candidate": c, "net_pct_yr": n, "p_real": p, "p_access": a, "weeks": w,
             "eur_yr_per_week": round(ev_per_week(n, p, a, w), 1), "if_access_1": round(ev_per_week(n, p, 1.0, w), 1)}
            for c, n, p, a, w in CANDIDATES]
    return pd.DataFrame(rows).sort_values("eur_yr_per_week", ascending=False, kind="stable")


def depeg_episodes(closes: pd.Series, enter: float = DEPEG_IN, leave: float = DEPEG_OUT, max_d: int = DEPEG_MAX_D) -> list[dict]:
    """Buy at a daily close below enter, sell at the first later close >= leave or after max_d days (no overlap)."""
    out, i, v, idx = [], 0, closes.values, closes.index
    while i < len(v):
        if v[i] < enter:
            j = i + 1
            while j < len(v) and v[j] < leave and j - i < max_d:
                j += 1
            j = min(j, len(v) - 1)
            out.append({"entry_day": idx[i], "entry": float(v[i]), "exit_day": idx[j], "exit": float(v[j]),
                        "days": j - i, "ret_bp": (v[j] / v[i] - 1) * 1e4, "repegged": int(v[j] >= leave)})
            i = j + 1
        else:
            i += 1
    return out


def depeg() -> pd.DataFrame:
    import zipfile as zf
    rows = []
    for sym in sorted({f.name.split("-")[0] for f in STABLE.glob("*.zip")}):
        recs = {}
        for f in sorted(STABLE.glob(f"{sym}-1d-*.zip")):
            with zf.ZipFile(f) as z:
                for line in z.read(z.namelist()[0]).decode().splitlines():
                    q = line.split(",")
                    if not q[0].isdigit():
                        continue
                    t = int(q[0]); t = t // 1000 if t > 10**14 else t
                    d = pd.Timestamp(t, unit="ms", tz="UTC").strftime("%Y-%m-%d")
                    if d < SPLIT:
                        recs[d] = (float(q[3]), float(q[4]))       # low, close
        if not recs:
            continue
        df = pd.DataFrame.from_dict(recs, orient="index", columns=["low", "close"]).sort_index()
        eps = depeg_episodes(df.close)
        base = {"symbol": sym, "first_day": df.index[0], "last_day": df.index[-1], "n_days": len(df),
                "days_low_lt_099": int((df.low < 0.99).sum()), "days_close_lt_099": int((df.close < 0.99).sum()),
                "min_low": round(float(df.low.min()), 4), "min_close": round(float(df.close.min()), 4)}
        if not eps:
            rows.append({**base, "episodes": 0})
        for e in eps:
            rows.append({**base, "episodes": len(eps), **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in e.items()},
                         **{f"net_{k}x_bp": round(e["ret_bp"] - 2 * STABLE_COST_BP * k, 1) for k in (1, 2, 3)}})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    av, hy, m = airdrops()
    av.to_csv(OUT / "airdrop_value.csv", index=False)
    hy.to_csv(OUT / "hodler_yield.csv", index=False)
    m.to_csv(OUT / "m297.csv", index=False)
    s = pd.DataFrame(m297_summary(m))
    s.to_csv(OUT / "m297_summary.csv", index=False)
    pm = predmkt()
    pm.to_csv(OUT / "predmkt.csv", index=False)
    ranking().to_csv(OUT / "ranking.csv", index=False)
    dp = depeg()
    dp.to_csv(OUT / "depeg.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(hy.to_string(index=False))
        print(s.to_string(index=False))
        print(pm.to_string(index=False))
        print(dp.to_string(index=False))


if __name__ == "__main__":
    main()
