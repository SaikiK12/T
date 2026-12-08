#!/usr/bin/env python3
"""
Five-Family Quantitative Research Extension Lab & Unified Multi-Sleeve Allocator.

Extends scripts/proprietary_edge_lab.py (baseline M = 28 trials) across all five
unfinished research families identified by the Whole-Repository Completeness Audit:
  - Family 1: Cross-Venue EEA Carry Refinements (Hyperliquid x Kraken EEA x Lighter 0% Fee x Deribit),
              Guéant-Lehalle Maker Cost Model, & Brunnermeier-Pedersen Squeeze Jump Cap.
  - Family 2: Options VRP & Volatility-Surface Edges (Deribit DVOL 3-Year BTC/ETH + Live Surface),
              with explicit Pre- vs Post-May 29, 2026 (CME 24/7) structural break split.
  - Family 3: Calendar, Weekend & Session Close-Clock Flows (3-Year Hourly BTC/ETH/SOL),
              audited across the May 29, 2026 CME 24/7 launch boundary.
  - Family 4: Thinner/Gated DeFi LST Pegs (WBETH/ETH, BNSOL/SOL), Pendle Fixed-Rate Probe,
              & Cross-Venue Forced-Flow Stress (strictly excluding sealed R446/R447 HLP/LLP windows).
  - Family 5: Unified Multi-Sleeve Allocator (Garleanu-Pedersen friction-aware partial adjustment +
              Thorp fractional Kelly shrinkage s = t^2/(t^2+1) + stress correlation rho + CDaR brake).

Hard safety & scientific invariants (AGENTS.md):
  - REAL_ORDERS_ENABLED = False (pure read-only public REST APIs + offline simulation).
  - Zero edits to frozen PREREG.md / FINDINGS.md files.
  - Honest cumulative DSR trial penalty starting from M_BASE = 28 across every new trial.
  - Explicit 1x / 2x / 3x cost curves, d=0 vs d=1 (8h lag) invariance, and stale-candle continuity audit.
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import math
import statistics
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import proprietary_edge_lab as pel  # noqa: E402

REAL_ORDERS_ENABLED = False
M_BASE_TRIALS = 28

CACHE_PATH = REPO_ROOT / "paper_ledger" / "five_family_cache.json"
REPORT_PATH = REPO_ROOT / "paper_ledger" / "five_family_extension_report.json"

ONE_H_MS = 3600 * 1000
EIGHT_H_MS = 8 * ONE_H_MS
ONE_D_MS = 24 * ONE_H_MS

START_3Y_MS = int(dt.datetime(2024, 1, 1, 0, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)
SPLIT_3Y_MS = pel.SPLIT_MS  # 2025-07-01 00:00 UTC
XVENUE_START_MS = int(dt.datetime(2026, 1, 10, 0, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)
XVENUE_SPLIT_MS = pel.XVENUE_SPLIT_MS  # 2026-07-01 00:00 UTC
CME_247_MS = int(dt.datetime(2026, 5, 29, 0, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)

CASH_HURDLE_BP_DAY = 1.13
VENUE_HURDLE_BP_DAY = 1.52

LIGHTER_MARKET_IDS = {"ETH": 0, "BTC": 1, "SOL": 2, "DOGE": 3, "XRP": 7, "LINK": 8}


# ---------------------------------------------------------------------------
# Pure Mathematical Primitives (Unit-Tested Independently)
# ---------------------------------------------------------------------------
def maker_expected_cost_bp(
    maker_fee_bp: float,
    taker_fee_bp: float,
    half_spread_bp: float,
    vol_1h_bp: float,
    fill_prob: float = 0.72,
    adverse_selection_k: float = 0.12,
    chase_k: float = 0.25,
) -> float:
    """
    Guéant-Lehalle-Fernandez-Tapia / Albers maker-vs-fallback expected one-way cost (bp).
    When resting limit fills (prob p): pay maker_fee - half_spread + adverse selection.
    When unfilled (prob 1-p): cross spread at taker_fee + half_spread + chase slippage.
    """
    p = pel.clamp(fill_prob, 0.0, 1.0)
    fill_cost = maker_fee_bp - 0.5 * half_spread_bp + adverse_selection_k * vol_1h_bp
    miss_cost = taker_fee_bp + half_spread_bp + chase_k * vol_1h_bp
    return max(0.0, p * fill_cost + (1.0 - p) * miss_cost)


def brunnermeier_pedersen_leverage_cap(
    worst_bar_jump_abs: float,
    worst_basis_div_abs: float,
    maint_margin: float = 0.05,
    transfer_safety_mult: float = 2.0,
    max_cap: float = 3.0,
) -> float:
    """
    Brunnermeier-Pedersen cross-venue squeeze leverage cap.
    Requires single-leg collateral to survive transfer_safety_mult * (worst_jump + worst_basis_div)
    above maintenance margin without triggering asymmetric liquidation.
    """
    stress_move = transfer_safety_mult * (abs(worst_bar_jump_abs) + abs(worst_basis_div_abs)) + maint_margin
    if stress_move <= 1e-6:
        return max_cap
    return round(pel.clamp(1.0 / stress_move, 0.5, max_cap), 3)


def thorp_empirical_shrinkage(oos_t: float) -> float:
    """SIZING_EVIDENCE.md empirical Bayes shrinkage s = t^2 / (t^2 + 1) for t > 0, else 0."""
    if oos_t <= 0.0:
        return 0.0
    t2 = oos_t * oos_t
    return t2 / (t2 + 1.0)


def cdar_drawdown_throttle(current_dd: float, soft_dd: float = 0.05, hard_dd: float = 0.12) -> float:
    """
    Linear CDaR drawdown brake:
      - dd <= soft_dd -> multiplier 1.0
      - dd >= hard_dd -> multiplier 0.20 (defensive floor)
      - linear ramp between soft_dd and hard_dd
    """
    dd = max(0.0, current_dd)
    if dd <= soft_dd:
        return 1.0
    if dd >= hard_dd:
        return 0.20
    frac = (dd - soft_dd) / max(hard_dd - soft_dd, 1e-9)
    return 1.0 - 0.80 * frac


def lst_fair_value_discount_bp(prices: List[float], idx: int, lookback: int = 168) -> float:
    """
    Causal discount (in bp, negative means trading below fair accrual trend) for a
    value-accruing LST exchange rate (WBETH/ETH, BNSOL/SOL).
    Estimates fair exchange rate via causal 90th-percentile upper envelope over [idx-lookback..idx-1].
    """
    if idx < 24:
        return 0.0
    lo = max(0, idx - lookback)
    win = sorted(prices[lo:idx])
    fair = win[min(len(win) - 1, int(0.90 * len(win)))]
    if fair <= 1e-12:
        return 0.0
    return math.log(max(prices[idx], 1e-12) / fair) * 1e4


def garleanu_pedersen_multi_sleeve_step(
    current_w: List[float],
    aim_w: List[float],
    trading_rate: float = 0.35,
    max_gross: float = 1.5,
) -> List[float]:
    """
    Gârleanu-Pedersen partial-adjustment step toward aim portfolio with gross-exposure cap.
    w_{t+1} = (1 - tau) * w_t + tau * aim_w, scaled if sum(|w|) > max_gross.
    """
    tau = pel.clamp(trading_rate, 0.05, 1.0)
    nxt = [(1.0 - tau) * cw + tau * aw for cw, aw in zip(current_w, aim_w)]
    gross = sum(abs(x) for x in nxt)
    if gross > max_gross and gross > 1e-12:
        scale = max_gross / gross
        nxt = [x * scale for x in nxt]
    return nxt


# ---------------------------------------------------------------------------
# Public REST Data Fetchers (Bounded, Cached, Continuity-Audited)
# ---------------------------------------------------------------------------
def _fetch_lighter_8h_coin(coin: str, start_ms: int, end_ms: int) -> Dict[str, Any]:
    """
    Fetch Lighter 4h candles (aggregated to 8h) and 1h funding rates (summed to 8h)
    using exact verified unit & sign convention:
      signed_1h_rate = (+1 if direction == 'long' else -1) * (float(rate) / 100.0)
    """
    mid = LIGHTER_MARKET_IDS[coin]
    start_s = start_ms // 1000
    end_s = end_ms // 1000

    # Paginate 4h candles backwards/forwards in 60-day chunks
    raw_c: Dict[int, Tuple[float, float]] = {}
    cur_s = start_s
    step_s = 60 * 86400
    while cur_s < end_s:
        nxt_s = min(end_s, cur_s + step_s)
        url = (
            f"https://mainnet.zklighter.elliot.ai/api/v1/candles"
            f"?market_id={mid}&resolution=4h&start_timestamp={cur_s}&end_timestamp={nxt_s}&count_back=500"
        )
        try:
            resp = pel.http_json(url, timeout=15)
            for row in resp.get("c", []):
                t = int(row["t"])
                if t < 1e12:
                    t *= 1000
                raw_c[t] = (float(row["o"]), float(row["c"]))
        except Exception:
            pass
        cur_s = nxt_s + 1

    # Aggregate 4h -> 8h bars (00:00, 08:00, 16:00 UTC)
    candles_8h: Dict[int, Tuple[float, float]] = {}
    for t4 in sorted(raw_c.keys()):
        b8 = (t4 // EIGHT_H_MS) * EIGHT_H_MS
        o4, c4 = raw_c[t4]
        if b8 not in candles_8h:
            candles_8h[b8] = (o4, c4)
        else:
            candles_8h[b8] = (candles_8h[b8][0], c4)

    # Paginate 1h funding rates in 18-day chunks (<= 432 hourly rows per call)
    raw_f_1h: Dict[int, float] = {}
    cur_s = start_s
    f_step_s = 18 * 86400
    while cur_s < end_s:
        nxt_s = min(end_s, cur_s + f_step_s)
        url = (
            f"https://mainnet.zklighter.elliot.ai/api/v1/fundings"
            f"?market_id={mid}&resolution=1h&start_timestamp={cur_s}&end_timestamp={nxt_s}&count_back=500"
        )
        try:
            resp = pel.http_json(url, timeout=15)
            for row in resp.get("fundings", []):
                ts_f = int(row["timestamp"])
                if ts_f < 1e12:
                    ts_f *= 1000
                sign = 1.0 if str(row.get("direction", "long")).lower() == "long" else -1.0
                rate_dec = sign * (float(row["rate"]) / 100.0)
                raw_f_1h[ts_f] = rate_dec
        except Exception:
            pass
        cur_s = nxt_s + 1

    # Sum 1h funding into 8h bar buckets
    fund_8h: Dict[int, float] = {}
    for tf, rf in raw_f_1h.items():
        b8 = (tf // EIGHT_H_MS) * EIGHT_H_MS
        fund_8h[b8] = fund_8h.get(b8, 0.0) + rf

    return {
        "candles_8h": {str(k): list(v) for k, v in candles_8h.items()},
        "fund_8h": {str(k): v for k, v in fund_8h.items()},
    }


def _fetch_deribit_dvol_daily(currency: str, start_ms: int, end_ms: int) -> Dict[str, List[float]]:
    """Fetch 3 years of daily Deribit DVOL candles (timestamp_ms -> [open, high, low, close])."""
    out: Dict[str, List[float]] = {}
    cur = start_ms
    step = 240 * ONE_D_MS
    while cur < end_ms:
        nxt = min(end_ms, cur + step)
        url = (
            f"https://www.deribit.com/api/v2/public/get_volatility_index_data"
            f"?currency={currency}&resolution=1D&start_timestamp={cur}&end_timestamp={nxt}"
        )
        try:
            resp = pel.http_json(url, timeout=15)
            for row in resp.get("result", {}).get("data", []):
                ts_d = (int(row[0]) // ONE_D_MS) * ONE_D_MS
                out[str(ts_d)] = [float(row[1]), float(row[2]), float(row[3]), float(row[4])]
        except Exception:
            pass
        cur = nxt + ONE_D_MS
    return out


def _fetch_deribit_perp_funding_8h(instrument: str, start_ms: int, end_ms: int) -> Dict[str, float]:
    """Fetch Deribit hourly funding history and sum into 8h buckets."""
    raw_1h: Dict[int, float] = {}
    cur = start_ms
    step = 20 * ONE_D_MS
    while cur < end_ms:
        nxt = min(end_ms, cur + step)
        url = (
            f"https://www.deribit.com/api/v2/public/get_funding_rate_history"
            f"?instrument_name={urllib.parse.quote(instrument)}&start_timestamp={cur}&end_timestamp={nxt}"
        )
        try:
            resp = pel.http_json(url, timeout=15)
            for row in resp.get("result", []):
                ts_f = int(row["timestamp"])
                raw_1h[ts_f] = float(row.get("interest_1h", 0.0))
        except Exception:
            pass
        cur = nxt + ONE_H_MS
    out: Dict[str, float] = {}
    for tf, rf in raw_1h.items():
        b8 = (tf // EIGHT_H_MS) * EIGHT_H_MS
        k = str(b8)
        out[k] = out.get(k, 0.0) + rf
    return out


def _fetch_binance_spot_1h(symbol: str, start_ms: int, end_ms: int) -> List[List[float]]:
    """Paginate Binance spot 1h klines returning compact [ts_ms, open, high, low, close, quote_vol]."""
    out: List[List[float]] = []
    cur = start_ms
    while cur < end_ms:
        url = (
            f"https://api.binance.com/api/v3/klines"
            f"?symbol={symbol}&interval=1h&startTime={cur}&endTime={end_ms}&limit=1000"
        )
        try:
            rows = pel.http_json(url, timeout=15)
        except Exception:
            break
        if not rows:
            break
        for r in rows:
            out.append([int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7])])
        last_t = int(rows[-1][0])
        if last_t <= cur:
            break
        cur = last_t + ONE_H_MS
        if len(rows) < 1000:
            break
    return out


def probe_live_deribit_surface() -> Dict[str, Any]:
    """Live Deribit BTC & ETH options chain summary: ATM IV term structure, 25d skew proxy, spread."""
    out: Dict[str, Any] = {"timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat()}
    now_ms = int(time.time() * 1000)
    for ccy in ("BTC", "ETH"):
        try:
            resp = pel.http_json(
                f"https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency={ccy}&kind=option",
                timeout=12,
            )
            rows = resp.get("result", [])
            short_atm_iv: List[float] = []
            med_atm_iv: List[float] = []
            put_ivs: List[float] = []
            call_ivs: List[float] = []
            spreads_bp: List[float] = []
            total_oi = 0.0
            for r in rows:
                name = str(r.get("instrument_name", ""))
                parts = name.split("-")
                if len(parts) != 4:
                    continue
                try:
                    exp_dt = dt.datetime.strptime(parts[1], "%d%b%y").replace(
                        hour=8, tzinfo=dt.timezone.utc
                    )
                except ValueError:
                    continue
                dte = (exp_dt.timestamp() * 1000 - now_ms) / ONE_D_MS
                if dte < 0.5 or dte > 60.0:
                    continue
                strike = float(parts[2])
                cp = parts[3]
                und = float(r.get("underlying_price") or 0.0)
                miv = float(r.get("mark_iv") or 0.0)
                oi = float(r.get("open_interest") or 0.0)
                bid = float(r.get("bid_price") or 0.0)
                ask = float(r.get("ask_price") or 0.0)
                total_oi += oi
                if und <= 0 or miv <= 0:
                    continue
                moneyness = strike / und
                if 0.95 <= moneyness <= 1.05:
                    if dte <= 10.0:
                        short_atm_iv.append(miv)
                        if bid > 0 and ask > bid:
                            spreads_bp.append((ask - bid) * 1e4)
                    elif 14.0 <= dte <= 55.0:
                        med_atm_iv.append(miv)
                if 10.0 <= dte <= 35.0:
                    if cp == "P" and 0.85 <= moneyness <= 0.94:
                        put_ivs.append(miv)
                    elif cp == "C" and 1.06 <= moneyness <= 1.15:
                        call_ivs.append(miv)

            iv_short = round(statistics.median(short_atm_iv), 2) if short_atm_iv else None
            iv_med = round(statistics.median(med_atm_iv), 2) if med_atm_iv else None
            skew = (
                round(statistics.median(put_ivs) - statistics.median(call_ivs), 2)
                if (put_ivs and call_ivs)
                else None
            )
            term_slope = round(iv_med - iv_short, 2) if (iv_med is not None and iv_short is not None) else None
            out[ccy] = {
                "instruments_scanned": len(rows),
                "total_oi_contracts": round(total_oi, 1),
                "atm_iv_7d_pct": iv_short,
                "atm_iv_30d_pct": iv_med,
                "term_slope_30d_minus_7d_volpts": term_slope,
                "otm_put_minus_call_skew_volpts": skew,
                "median_atm_option_spread_bp_of_spot": round(statistics.median(spreads_bp), 2)
                if spreads_bp
                else None,
            }
        except Exception as exc:
            out[ccy] = {"status": "DEGRADED", "error": str(exc)}
    return out


def probe_live_pendle_markets() -> Dict[str, Any]:
    """Live Pendle Ethereum fixed-yield (PT) market snapshot for LST / Boros rate-lock benchmarking."""
    try:
        resp = pel.http_json("https://api-v2.pendle.finance/core/v1/1/markets/active", timeout=12)
        markets = resp.get("markets", [])
        top = []
        for m in markets:
            details = m.get("details") or {}
            liq = float(details.get("liquidity") or 0.0)
            imp_apy = float(details.get("impliedApy") or 0.0) * 100.0
            und_apy = float(details.get("underlyingApy") or 0.0) * 100.0
            if liq >= 2_000_000:
                top.append(
                    {
                        "name": m.get("name"),
                        "expiry": str(m.get("expiry", ""))[:10],
                        "liquidity_usd_m": round(liq / 1e6, 2),
                        "implied_fixed_apy_pct": round(imp_apy, 2),
                        "underlying_floating_apy_pct": round(und_apy, 2),
                        "fixed_minus_floating_apy_pct": round(imp_apy - und_apy, 2),
                    }
                )
        top.sort(key=lambda x: x["liquidity_usd_m"], reverse=True)
        return {
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "active_markets_total": len(markets),
            "top_liquid_markets": top[:8],
        }
    except Exception as exc:
        return {"status": "DEGRADED", "error": str(exc)}


def load_or_fetch_extension_data(force_refresh: bool = False) -> Dict[str, Any]:
    """Fetch and cache all new bounded public historical datasets needed for Families 1–4."""
    if CACHE_PATH.exists() and not force_refresh:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))

    now_ms = int(dt.datetime(2026, 12, 8, 0, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)
    print("[FiveFamily] Fetching bounded public datasets (Lighter, Deribit DVOL/Funding, Binance 1h & LSTs)...")
    t0 = time.time()

    lighter_data: Dict[str, Any] = {}
    deribit_dvol: Dict[str, Dict[str, List[float]]] = {}
    deribit_fund: Dict[str, Dict[str, float]] = {}
    hourly_spot: Dict[str, List[List[float]]] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs: Dict[str, concurrent.futures.Future] = {}
        for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "LINK"):
            futs[f"lt_{c}"] = ex.submit(_fetch_lighter_8h_coin, c, XVENUE_START_MS, now_ms)
        for ccy in ("BTC", "ETH"):
            futs[f"dvol_{ccy}"] = ex.submit(_fetch_deribit_dvol_daily, ccy, START_3Y_MS, now_ms)
            futs[f"dbf_{ccy}"] = ex.submit(
                _fetch_deribit_perp_funding_8h, f"{ccy}-PERPETUAL", XVENUE_START_MS, now_ms
            )
        for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "WBETHETH", "BNSOLSOL"):
            futs[f"h1_{sym}"] = ex.submit(_fetch_binance_spot_1h, sym, START_3Y_MS, now_ms)

        for key, fut in futs.items():
            res = fut.result()
            if key.startswith("lt_"):
                lighter_data[key[3:]] = res
            elif key.startswith("dvol_"):
                deribit_dvol[key[5:]] = res
            elif key.startswith("dbf_"):
                deribit_fund[key[4:]] = res
            elif key.startswith("h1_"):
                hourly_spot[key[3:]] = res

    bundle = {
        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "lighter_8h": lighter_data,
        "deribit_dvol_daily": deribit_dvol,
        "deribit_fund_8h": deribit_fund,
        "binance_spot_1h": hourly_spot,
    }
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(bundle), encoding="utf-8")
    print(f"[FiveFamily] Cached all new datasets in {time.time() - t0:.1f}s -> {CACHE_PATH.name}")
    return bundle


# ---------------------------------------------------------------------------
# Stale-Candle Continuity Audit for New Feeds
# ---------------------------------------------------------------------------
def audit_new_feeds_continuity(ext_data: Dict[str, Any]) -> Dict[str, Any]:
    """Check open[k] vs close[k-1] gap rate on Lighter 8h and Binance 1h LST/spot feeds."""
    out: Dict[str, Any] = {}

    def _stats(opens: List[float], closes: List[float]) -> Dict[str, Any]:
        gaps = []
        nonzero = 0
        for i in range(1, len(opens)):
            if closes[i - 1] > 1e-12:
                g = abs(opens[i] - closes[i - 1]) / closes[i - 1] * 1e4
                gaps.append(g)
                if g > 1e-6:
                    nonzero += 1
        if not gaps:
            return {"bars": len(opens), "pct_nonzero_gap": 0.0, "median_gap_bp": 0.0}
        gaps.sort()
        return {
            "bars": len(opens),
            "pct_nonzero_gap": round(100.0 * nonzero / len(gaps), 2),
            "median_gap_bp": round(gaps[len(gaps) // 2], 4),
            "p95_gap_bp": round(gaps[int(0.95 * len(gaps))], 4),
        }

    for coin in ("BTC", "ETH", "SOL"):
        cdict = ext_data["lighter_8h"][coin]["candles_8h"]
        keys = sorted(int(k) for k in cdict.keys())
        out[f"lighter_8h_{coin}"] = _stats(
            [cdict[str(k)][0] for k in keys], [cdict[str(k)][1] for k in keys]
        )

    for sym in ("BTCUSDT", "WBETHETH", "BNSOLSOL"):
        rows = ext_data["binance_spot_1h"].get(sym, [])
        out[f"binance_1h_{sym}"] = _stats([r[1] for r in rows], [r[4] for r in rows])

    return out


# ---------------------------------------------------------------------------
# FAMILY 1: 4-Venue EEA Carry + Maker Cost Model + Brunnermeier-Pedersen Cap
# ---------------------------------------------------------------------------
def run_family_1_eea_carry(
    xv_base: Dict[str, Any],
    ext_data: Dict[str, Any],
    total_trials_m: int,
) -> Tuple[Dict[str, Any], Dict[str, List[float]], List[int]]:
    """
    Augment the 2026 cross-venue 8h bundle with Lighter (0% fee) and Deribit perp funding,
    calibrate Guéant-Lehalle maker fees & Brunnermeier-Pedersen squeeze cap, and evaluate
    6 strict split-sample trials (all at d=1 8h lag + d=0 comparison).
    Returns (family1_report, daily_returns_map_for_family5, timestamps_aligned).
    """
    ts = xv_base["timestamps"]
    n = xv_base["n_bars"]
    coins = xv_base["coins"]
    data_aug: Dict[str, Dict[str, List[float]]] = {}

    # Align Lighter 8h candles & funding + Deribit funding onto exact xv_base timestamps
    lt_coverage: Dict[str, float] = {}
    worst_bar_jump = 0.0
    worst_basis_div = 0.0

    for c in coins:
        d = dict(xv_base["data"][c])
        lt_c = ext_data["lighter_8h"][c]["candles_8h"]
        lt_f = ext_data["lighter_8h"][c]["fund_8h"]
        lt_o, lt_cl, lt_fr = [], [], []
        hits = 0
        last_px = d["hl_c"][0]
        for i, t in enumerate(ts):
            ks = str(t)
            if ks in lt_c:
                o_v, c_v = lt_c[ks]
                hits += 1
                last_px = c_v
            else:
                o_v, c_v = last_px, last_px
            lt_o.append(o_v)
            lt_cl.append(c_v)
            lt_fr.append(float(lt_f.get(ks, 0.0)))
            if o_v > 1e-12:
                worst_bar_jump = max(worst_bar_jump, abs(c_v / o_v - 1.0))
            if d["hl_c"][i] > 1e-12 and d["kf_c"][i] > 1e-12:
                worst_basis_div = max(worst_basis_div, abs(math.log(d["hl_c"][i] / d["kf_c"][i])))
            if d["hl_c"][i] > 1e-12 and c_v > 1e-12:
                worst_basis_div = max(worst_basis_div, abs(math.log(d["hl_c"][i] / c_v)))

        d["lt_o"] = lt_o
        d["lt_c"] = lt_cl
        d["lt_f"] = lt_fr
        # Deribit perp funding for BTC & ETH (mark price proxied by hl/bn index where missing)
        if c in ("BTC", "ETH"):
            dbf = ext_data["deribit_fund_8h"].get(c, {})
            d["db_o"] = d["bn_o"]
            d["db_c"] = d["bn_c"]
            d["db_f"] = [float(dbf.get(str(t), 0.0)) for t in ts]
        lt_coverage[c] = round(100.0 * hits / max(n, 1), 1)
        data_aug[c] = d

    # 1. Guéant-Lehalle Maker Cost Calibration across EEA venues (vol_1h ~ 35 bp typical major)
    maker_calibration = {
        "lighter_standard": {
            "maker_fee_bp": 0.0,
            "taker_fee_bp": 0.0,
            "half_spread_bp": 0.4,
            "expected_maker_blend_bp": round(maker_expected_cost_bp(0.0, 0.0, 0.4, 35.0, 0.78), 3),
        },
        "hyperliquid": {
            "maker_fee_bp": 1.5,
            "taker_fee_bp": 4.5,
            "half_spread_bp": 0.2,
            "expected_maker_blend_bp": round(maker_expected_cost_bp(1.5, 4.5, 0.2, 35.0, 0.72), 3),
        },
        "kraken_futures_eea": {
            "maker_fee_bp": 2.0,
            "taker_fee_bp": 5.0,
            "half_spread_bp": 0.6,
            "expected_maker_blend_bp": round(maker_expected_cost_bp(2.0, 5.0, 0.6, 35.0, 0.68), 3),
        },
        "binance_ref": {
            "maker_fee_bp": 2.0,
            "taker_fee_bp": 5.0,
            "half_spread_bp": 0.1,
            "expected_maker_blend_bp": round(maker_expected_cost_bp(2.0, 5.0, 0.1, 35.0, 0.75), 3),
        },
    }

    # Venue-exact 1x one-way fee (decimal) per venue for realistic pair-weighted friction
    venue_fee_1x = {
        "lt": 0.75e-4,  # 0% exchange fee + spread/impact (0.75 bp 1x, 1.5 bp 2x, 2.25 bp 3x)
        "hl": 2.0e-4,   # 1.5 bp maker + spread/adverse blend (2.0 bp 1x, 4.0 bp 2x, 6.0 bp 3x)
        "kf": 2.5e-4,   # 2.0 bp maker + spread blend (2.5 bp 1x, 5.0 bp 2x, 7.5 bp 3x)
        "bn": 2.2e-4,   # 2.0 bp maker + minimal spread
        "db": 2.5e-4,   # Deribit perp maker/spread
    }

    # 2. Brunnermeier-Pedersen Cross-Venue Squeeze Leverage Cap
    safe_leverage_cap = brunnermeier_pedersen_leverage_cap(
        worst_bar_jump_abs=worst_bar_jump,
        worst_basis_div_abs=worst_basis_div,
        maint_margin=0.05,
        transfer_safety_mult=2.0,
        max_cap=2.5,
    )

    def _run_venue_exact_persist_fbc(
        vpairs: List[Tuple[str, str]],
        active_coins: List[str],
        theta_in_bp: float = 1.1,
        theta_out_bp: float = -0.20,
        basis_gate_bp: float = 0.0,
        ema_alpha: float = 0.15,
        slot_w: float = 0.25,
        max_slots: int = 2,
        exec_delay_bars: int = 1,
        tag: str = "F1",
    ) -> Tuple[Dict[str, Any], List[float]]:
        btc_rets = [
            data_aug["BTC"]["bn_c"][i] / max(data_aug["BTC"]["bn_o"][i], 1e-12) - 1.0 for i in range(n)
        ]
        tin = theta_in_bp * 1e-4
        tout = theta_out_bp * 1e-4
        gate = basis_gate_bp * 1e-4

        ema_f: Dict[Tuple[str, str, str], List[float]] = {}
        for c in active_coins:
            d = data_aug[c]
            for a, b in vpairs:
                arr = [0.0] * n
                for i in range(n):
                    fd = d[f"{a}_f"][i] - d[f"{b}_f"][i]
                    arr[i] = fd if i == 0 else (ema_alpha * fd + (1.0 - ema_alpha) * arr[i - 1])
                ema_f[(c, a, b)] = arr

        gross_bars = [0.0] * n
        price_bars = [0.0] * n
        fund_bars = [0.0] * n
        borr_bars = [0.0] * n
        # Store effective cost-equivalent turnover so fee_1x_per_notional=1e-4 gives exact venue-weighted 1x/2x/3x!
        eff_to_bars = [0.0] * n
        raw_to_bars = [0.0] * n
        util_bars = [0.0] * n
        per_coin_net1 = {c: [0.0] * n for c in active_coins}
        cur_pos: Dict[str, Tuple[str, str, float]] = {c: ("", "", 0.0) for c in active_coins}
        warmup = 25

        for k in range(warmup, n):
            si = k - 1 - exec_delay_bars
            if si < 10:
                continue
            next_pos: Dict[str, Tuple[str, str, float]] = {}
            open_count = 0
            for c in active_coins:
                ova, ovb, ow = cur_pos[c]
                if abs(ow) > 1e-12:
                    val = ema_f[(c, ova, ovb)][si]
                    if (ow > 0 and val <= tout) or (ow < 0 and val >= -tout):
                        next_pos[c] = ("", "", 0.0)
                    else:
                        next_pos[c] = (ova, ovb, ow)
                        open_count += 1
                else:
                    next_pos[c] = ("", "", 0.0)

            if open_count < max_slots:
                cands: List[Tuple[float, str, str, str, float]] = []
                for c in active_coins:
                    if abs(next_pos[c][2]) > 1e-12:
                        continue
                    d = data_aug[c]
                    best_score = 0.0
                    best_tup = None
                    for a, b in vpairs:
                        val = ema_f[(c, a, b)][si]
                        xb = math.log(max(d[f"{a}_c"][si], 1e-12) / max(d[f"{b}_c"][si], 1e-12))
                        # Fee-adjusted ranking favors zero-fee Lighter pairs when funding spread is similar
                        pair_fee_bp = (venue_fee_1x[a] + venue_fee_1x[b]) * 1e4
                        if val > tin and xb >= gate:
                            score = val - 0.05 * pair_fee_bp * 1e-4
                            if score > best_score:
                                best_score = score
                                best_tup = (score, c, a, b, +slot_w)
                        elif val < -tin and xb <= -gate:
                            score = abs(val) - 0.05 * pair_fee_bp * 1e-4
                            if score > best_score:
                                best_score = score
                                best_tup = (score, c, a, b, -slot_w)
                    if best_tup is not None:
                        cands.append(best_tup)
                cands.sort(key=lambda x: x[0], reverse=True)
                for _, c, a, b, w in cands[: max_slots - open_count]:
                    next_pos[c] = (a, b, w)

            bar_p = bar_f = bar_cost1x = bar_raw_to = bar_util = 0.0
            for c in active_coins:
                va, vb, w = next_pos[c]
                ova, ovb, ow = cur_pos[c]
                if (va, vb) == (ova, ovb):
                    dw = abs(w - ow)
                    coin_cost1x = dw * (venue_fee_1x.get(va, 2.5e-4) + venue_fee_1x.get(vb, 2.5e-4)) if dw > 0 else 0.0
                    coin_raw_to = 2.0 * dw
                else:
                    c_close = abs(ow) * (venue_fee_1x.get(ova, 2.5e-4) + venue_fee_1x.get(ovb, 2.5e-4)) if abs(ow) > 0 else 0.0
                    c_open = abs(w) * (venue_fee_1x.get(va, 2.5e-4) + venue_fee_1x.get(vb, 2.5e-4)) if abs(w) > 0 else 0.0
                    coin_cost1x = c_close + c_open
                    coin_raw_to = 2.0 * (abs(ow) + abs(w))
                bar_cost1x += coin_cost1x
                bar_raw_to += coin_raw_to
                bar_util += abs(w) * 2.0
                coin_p = coin_f = 0.0
                if abs(w) > 1e-12:
                    d = data_aug[c]
                    oa, ca, fa = d[f"{va}_o"][k], d[f"{va}_c"][k], d[f"{va}_f"][k]
                    ob, cb, fb = d[f"{vb}_o"][k], d[f"{vb}_c"][k], d[f"{vb}_f"][k]
                    qa = -w / max(oa, 1e-12)
                    qb = +w / max(ob, 1e-12)
                    coin_p = qa * (ca - oa) + qb * (cb - ob)
                    coin_f = -qa * ca * fa - qb * cb * fb
                bar_p += coin_p
                bar_f += coin_f
                per_coin_net1[c][k] = (coin_p + coin_f) - coin_cost1x
                cur_pos[c] = (va, vb, w)

            price_bars[k] = bar_p
            fund_bars[k] = bar_f
            gross_bars[k] = bar_p + bar_f
            eff_to_bars[k] = bar_cost1x / 1e-4  # normalized to 1 bp unit fee
            raw_to_bars[k] = bar_raw_to
            util_bars[k] = bar_util

        res = pel.evaluate_bar_series(
            name=tag,
            timestamps=ts[warmup:],
            gross_bars=gross_bars[warmup:],
            price_bars=price_bars[warmup:],
            funding_bars=fund_bars[warmup:],
            borrow_bars=borr_bars[warmup:],
            turnover_bars=eff_to_bars[warmup:],
            fee_1x_per_notional=1e-4,
            btc_bar_rets=btc_rets[warmup:],
            split_ms=XVENUE_SPLIT_MS,
            num_trials_dsr=total_trials_m,
            per_coin_net1x={c: v[warmup:] for c, v in per_coin_net1.items()},
        )
        for sp, cond in [("discovery", lambda t: t < XVENUE_SPLIT_MS), ("oos", lambda t: t >= XVENUE_SPLIT_MS), ("full", lambda t: True)]:
            idxs = [i for i in range(warmup, n) if cond(ts[i])]
            avg_u = sum(util_bars[i] for i in idxs) / max(len(idxs), 1)
            idle_bp = max(0.0, 1.0 - min(avg_u, 1.0)) * CASH_HURDLE_BP_DAY
            res[sp]["avg_capital_utilization"] = round(avg_u, 3)
            res[sp]["idle_cash_yield_bp_day"] = round(idle_bp, 3)
            res[sp]["total_with_idle_cash_1x_bp_day"] = round(res[sp]["net_1x_bp_day"] + idle_bp, 3)
            res[sp]["total_with_idle_cash_2x_bp_day"] = round(res[sp]["net_2x_bp_day"] + idle_bp, 3)
        net1x_bars = [gross_bars[i] - eff_to_bars[i] * 1e-4 for i in range(warmup, n)]
        return res, net1x_bars

    trials: Dict[str, Any] = {}
    bar_streams: Dict[str, List[float]] = {}

    # 6 Family 1 trials (all strictly evaluated at d=1 8h lag)
    trials["F1_T1_EEA3_HL_KF_LT_d1"], bar_streams["eea3_d1"] = _run_venue_exact_persist_fbc(
        [("hl", "kf"), ("hl", "lt"), ("kf", "lt")], coins, slot_w=0.25, max_slots=2, exec_delay_bars=1, tag="F1_T1_EEA3_HL_KF_LT_d1"
    )
    trials["F1_T2_EEA2_HL_LT_ZeroFee_d1"], bar_streams["hl_lt_d1"] = _run_venue_exact_persist_fbc(
        [("hl", "lt")], coins, slot_w=0.25, max_slots=2, exec_delay_bars=1, tag="F1_T2_EEA2_HL_LT_ZeroFee_d1"
    )
    trials["F1_T3_ALL4_HL_KF_LT_BN_d1"], bar_streams["all4_d1"] = _run_venue_exact_persist_fbc(
        [("hl", "kf"), ("hl", "lt"), ("kf", "lt"), ("hl", "bn"), ("kf", "bn"), ("lt", "bn")],
        coins, slot_w=0.25, max_slots=2, exec_delay_bars=1, tag="F1_T3_ALL4_HL_KF_LT_BN_d1"
    )
    # T4: Brunnermeier-Pedersen Safe Cross-Margin Scaled EEA 3-Venue (slot_w scaled by safe_leverage_cap)
    scaled_w = round(0.25 * safe_leverage_cap, 4)
    trials["F1_T4_EEA3_SafeLeverageCap_d1"], bar_streams["eea3_cap_d1"] = _run_venue_exact_persist_fbc(
        [("hl", "kf"), ("hl", "lt"), ("kf", "lt")],
        coins, slot_w=scaled_w, max_slots=2, exec_delay_bars=1, tag="F1_T4_EEA3_SafeLeverageCap_d1"
    )
    # T5: Tighter basis gate (+1.5bp) + 3 slots EEA 3-venue
    trials["F1_T5_EEA3_3Slots_Gate1p5bp_d1"], _ = _run_venue_exact_persist_fbc(
        [("hl", "kf"), ("hl", "lt"), ("kf", "lt")],
        coins, basis_gate_bp=1.5, slot_w=0.25, max_slots=3, exec_delay_bars=1, tag="F1_T5_EEA3_3Slots_Gate1p5bp_d1"
    )
    # T6: HL x Deribit Perp Carry (BTC, ETH)
    trials["F1_T6_HL_Deribit_BTC_ETH_d1"], _ = _run_venue_exact_persist_fbc(
        [("hl", "db")], ["BTC", "ETH"], slot_w=0.25, max_slots=2, exec_delay_bars=1, tag="F1_T6_HL_Deribit_BTC_ETH_d1"
    )

    fam1 = {
        "lighter_bar_coverage_pct": lt_coverage,
        "maker_cost_calibration_bp": maker_calibration,
        "brunnermeier_pedersen_squeeze_audit": {
            "worst_8h_price_jump_pct": round(worst_bar_jump * 100.0, 2),
            "worst_cross_venue_basis_div_bp": round(worst_basis_div * 1e4, 2),
            "maint_margin_pct": 5.0,
            "transfer_safety_multiplier": 2.0,
            "recommended_safe_leverage_cap": safe_leverage_cap,
        },
        "trials": trials,
    }
    return fam1, bar_streams, ts[25:]


# ---------------------------------------------------------------------------
# FAMILY 2: Options VRP & Deribit DVOL Volatility-Surface Edges
# ---------------------------------------------------------------------------
def _eval_daily_stream(
    name: str,
    dates: List[str],
    timestamps_ms: List[int],
    gross_daily: List[float],
    to_daily: List[float],
    fee_1x: float,
    btc_daily: List[float],
    split_ms: int,
    num_trials_dsr: int,
) -> Dict[str, Any]:
    """Evaluate a daily return stream on Discovery, OOS, Pre-CME247, Post-CME247, and Full."""
    def _score(idxs: List[int], label: str) -> Dict[str, Any]:
        if len(idxs) < 20:
            return {"label": label, "n_days": len(idxs)}
        g = [gross_daily[i] for i in idxs]
        to = [to_daily[i] for i in idxs]
        n1 = [g[j] - to[j] * fee_1x for j in range(len(idxs))]
        n2 = [g[j] - to[j] * 2.0 * fee_1x for j in range(len(idxs))]
        n3 = [g[j] - to[j] * 3.0 * fee_1x for j in range(len(idxs))]
        bx = [btc_daily[i] for i in idxs]
        mg, _ = pel.mean_std(g)
        m1, s1 = pel.mean_std(n1)
        m2, s2 = pel.mean_std(n2)
        m3, _ = pel.mean_std(n3)
        sh1 = (m1 / max(s1, 1e-12)) * math.sqrt(365.0)
        sh2 = (m2 / max(s2, 1e-12)) * math.sqrt(365.0)
        psr1, dsr1 = pel.psr_and_dsr(n1, num_trials=num_trials_dsr)
        _, dsr2 = pel.psr_and_dsr(n2, num_trials=num_trials_dsr)
        beta, alpha_d, alpha_t = pel.ols_beta_alpha_t(n1, bx)
        lt10_m, lt10_t = pel.leave_top_k_out_tstat(n1, k=min(10, max(1, len(n1) // 10)))
        return {
            "label": label,
            "start": dates[idxs[0]],
            "end": dates[idxs[-1]],
            "n_days": len(idxs),
            "gross_bp_day": round(mg * 1e4, 3),
            "net_1x_bp_day": round(m1 * 1e4, 3),
            "net_2x_bp_day": round(m2 * 1e4, 3),
            "net_3x_bp_day": round(m3 * 1e4, 3),
            "sharpe_1x": round(sh1, 3),
            "sharpe_2x": round(sh2, 3),
            "nw_t_1x": round(pel.newey_west_tstat(n1, 5), 3),
            "nw_t_2x": round(pel.newey_west_tstat(n2, 5), 3),
            "max_dd_1x_pct": round(pel.max_drawdown(n1) * 100.0, 2),
            "btc_beta": round(beta, 4),
            "btc_alpha_bp_day": round(alpha_d * 1e4, 3),
            "btc_alpha_t": round(alpha_t, 3),
            "leave_top10d_t": round(lt10_t, 3),
            "psr_1x": round(psr1, 4),
            "dsr_1x": round(dsr1, 4),
            "dsr_2x": round(dsr2, 4),
        }

    n = len(timestamps_ms)
    return {
        "name": name,
        "full": _score(list(range(n)), "full"),
        "discovery": _score([i for i in range(n) if timestamps_ms[i] < split_ms], "discovery"),
        "oos": _score([i for i in range(n) if timestamps_ms[i] >= split_ms], "oos"),
        "pre_cme247": _score([i for i in range(n) if timestamps_ms[i] < CME_247_MS], "pre_cme247"),
        "post_cme247": _score([i for i in range(n) if timestamps_ms[i] >= CME_247_MS], "post_cme247"),
    }


def run_family_2_options_vrp(
    bn_3y: Dict[str, Any],
    ext_data: Dict[str, Any],
    total_trials_m: int,
) -> Tuple[Dict[str, Any], Dict[str, Dict[str, float]]]:
    """
    Evaluate 5 Options VRP & Deribit DVOL strategies over 3 full years (2024-01..2026-12)
    with explicit Pre- vs Post-May 29, 2026 (CME 24/7) regime break diagnosis.
    """
    # Build daily spot close series for BTC & ETH from bn_3y
    ts_8h = bn_3y["timestamps"]
    daily_spot: Dict[str, Dict[int, float]] = {"BTC": {}, "ETH": {}}
    for ccy, sym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        sc = bn_3y["coins"][sym]["sc"]
        for i, t in enumerate(ts_8h):
            day_ms = (t // ONE_D_MS) * ONE_D_MS
            daily_spot[ccy][day_ms] = sc[i]

    btc_dvol = {int(k): v[3] for k, v in ext_data["deribit_dvol_daily"]["BTC"].items()}
    eth_dvol = {int(k): v[3] for k, v in ext_data["deribit_dvol_daily"]["ETH"].items()}

    common_days = sorted(
        set(daily_spot["BTC"].keys())
        & set(daily_spot["ETH"].keys())
        & set(btc_dvol.keys())
        & set(eth_dvol.keys())
    )
    n = len(common_days)
    dates = [dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for t in common_days]
    wdays = [dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).weekday() for t in common_days]

    ret_btc = [0.0] + [daily_spot["BTC"][common_days[i]] / daily_spot["BTC"][common_days[i - 1]] - 1.0 for i in range(1, n)]
    ret_eth = [0.0] + [daily_spot["ETH"][common_days[i]] / daily_spot["ETH"][common_days[i - 1]] - 1.0 for i in range(1, n)]
    dvol_b = [btc_dvol[t] for t in common_days]
    dvol_e = [eth_dvol[t] for t in common_days]

    # Causal rolling 14d & 30d realized vol (annualized %)
    rv14_b, rv14_e, rv30_b = [50.0] * n, [60.0] * n, [50.0] * n
    for i in range(14, n):
        _, sb = pel.mean_std(ret_btc[i - 13 : i + 1])
        _, se = pel.mean_std(ret_eth[i - 13 : i + 1])
        rv14_b[i] = sb * math.sqrt(365.0) * 100.0
        rv14_e[i] = se * math.sqrt(365.0) * 100.0
    for i in range(30, n):
        _, sb30 = pel.mean_std(ret_btc[i - 29 : i + 1])
        rv30_b[i] = sb30 * math.sqrt(365.0) * 100.0

    # Exact Maturity-Matched 30-Day Variance Swap / Delta-Hedged Short-Vol Proxy (Carr-Wu / Sinclair):
    # Daily mark-to-market of a 1/30th rolling 30-day variance swap on day i:
    #   daily_vrp_i = ( (DVOL_{i-1}/100)^2 / 365 - ret_i^2 ) / (2 * DVOL_{i-1}/100) * sqrt(365)  (in vega-normalized vol points)
    # Equivalently, in daily return units scaled to 0.15x vega notional (so ann vol ~ 10-12%, defined-risk wing cap -1.5%/day):
    #   r_var_i = vega_scale * ( (DVOL_{i-1}/100)^2 / 365.0 - ret_i^2 ) / max(DVOL_{i-1}/100, 0.25)
    # CRITICAL ADVERSARIAL NOTE: We DO NOT price 1-day weekend straddles with 30-day DVOL
    # (our initial check caught that 30d DVOL stays ~48% on Saturdays while 1d IV drops to ~30.5%,
    # which would create an ~80 bp/day maturity-mismatch illusion!). Instead, we match DVOL's 30d tenor
    # via true variance-swap accrual and realistic Deribit 30d option spread + daily delta-hedge costs
    # (1x = 2.0 bp/day amortized roll+hedge, 2x = 4.0 bp/day, 3x = 6.0 bp/day at 0.15x vega notional).
    vega_scale = 0.15
    fee_vrp_1x = 2.0e-4  # 2.0 bp/day 1x (60 bp/mo), 4.0 bp/day 2x (120 bp/mo), 6.0 bp/day 3x (180 bp/mo)

    # Exact 30-day realized vol vs 30-day DVOL diagnostic Pre- vs Post-CME 24/7
    pre_vrp_volpts, post_vrp_volpts = [], []
    for i in range(30, n - 30):
        _, fwd_sb = pel.mean_std(ret_btc[i + 1 : i + 31])
        fwd_rv30_pct = fwd_sb * math.sqrt(365.0) * 100.0
        spread_vp = dvol_b[i] - fwd_rv30_pct
        if common_days[i] < CME_247_MS:
            pre_vrp_volpts.append(spread_vp)
        else:
            post_vrp_volpts.append(spread_vp)
    m_pre_vp, _ = pel.mean_std(pre_vrp_volpts) if pre_vrp_volpts else (0.0, 0.0)
    m_post_vp, _ = pel.mean_std(post_vrp_volpts) if post_vrp_volpts else (0.0, 0.0)
    maturity_matched_30d_vrp = {
        "adversarial_maturity_mismatch_note": (
            "Caught and fixed: using 30d DVOL to price 1d Saturday straddles creates an ~80 bp/d "
            "illusion because 1d Saturday IV drops to ~30.5% while 30d DVOL stays ~48%. "
            "All F2_T1..T3 trials below use maturity-matched 30d variance-swap daily accrual."
        ),
        "pre_cme247_n": len(pre_vrp_volpts),
        "pre_cme247_dvol_minus_fwd_rv30_volpts": round(m_pre_vp, 2),
        "post_cme247_n": len(post_vrp_volpts),
        "post_cme247_dvol_minus_fwd_rv30_volpts": round(m_post_vp, 2),
    }

    warmup = 35
    g_t1, to_t1 = [], []
    g_t2, to_t2 = [], []
    g_t3, to_t3 = [], []
    g_t4, to_t4 = [], []
    g_t5, to_t5, pass_t5 = [], [], []
    daily_date_ret_map: Dict[str, Dict[str, float]] = {"vrp_cond": {}, "dvol_spot": {}}

    cur_e5 = 0.5
    for i in range(warmup, n):
        si = i - 1
        sig_b = max(dvol_b[si] / 100.0, 0.25)
        sig_e = max(dvol_e[si] / 100.0, 0.25)
        # Maturity-matched daily variance accrual (capped at -1.5% daily wing stop)
        var_b = max(vega_scale * ((sig_b * sig_b) / 365.0 - ret_btc[i] * ret_btc[i]) / sig_b, -0.015)
        var_e = max(vega_scale * ((sig_e * sig_e) / 365.0 - ret_eth[i] * ret_eth[i]) / sig_e, -0.015)
        short_avg = 0.5 * (var_b + var_e)

        # F2_T1: Unconditional 30d Maturity-Matched BTC+ETH Variance Swap VRP
        g_t1.append(short_avg)
        to_t1.append(1.0)

        # F2_T2: Conditional 30d VRP (only short variance when DVOL > 1.15 * RV14 and DVOL < 75 — calm contango)
        cond_b = (dvol_b[si] > 1.15 * rv14_b[si]) and (dvol_b[si] < 75.0)
        cond_e = (dvol_e[si] > 1.15 * rv14_e[si]) and (dvol_e[si] < 75.0)
        act = 0.0
        pnl2 = 0.0
        if cond_b:
            pnl2 += 0.5 * var_b
            act += 0.5
        if cond_e:
            pnl2 += 0.5 * var_e
            act += 0.5
        g_t2.append(pnl2)
        to_t2.append(act)
        daily_date_ret_map["vrp_cond"][dates[i]] = pnl2 - act * fee_vrp_1x

        # F2_T3: Low-Vol Regime 30d VRP (DVOL < 55 and DVOL > RV30 — avoids crash-gamma tails)
        if dvol_b[si] < 55.0 and dvol_b[si] > rv30_b[si]:
            g_t3.append(var_b)
            to_t3.append(1.0)
        else:
            g_t3.append(0.0)
            to_t3.append(0.0)

        # F2_T4: Long Variance Spike Hedge (Buy 30d variance when 3-day DVOL jumped > +15%)
        dvol_3d_chg = (dvol_b[si] / max(dvol_b[si - 3], 1e-6)) - 1.0
        if dvol_3d_chg > 0.15:
            g_t4.append(-var_b)
            to_t4.append(1.0)
        else:
            g_t4.append(0.0)
            to_t4.append(0.0)

        # F2_T5: DVOL-Gated Spot Exposure Overlay (BTC+ETH 50/50 spot scaled by DVOL target & stress brake)
        dvol_ratio = dvol_b[si] / max(rv30_b[si], 10.0)
        if dvol_b[si] > 72.0 or dvol_ratio < 0.85:
            raw_e = 0.0
        else:
            raw_e = pel.clamp(25.0 / max(dvol_b[si], 20.0), 0.0, 1.0)
        new_e = raw_e if abs(raw_e - cur_e5) >= 0.08 else cur_e5
        spot_ret = 0.5 * (ret_btc[i] + ret_eth[i])
        g_t5.append(new_e * spot_ret)
        to_t5.append(abs(new_e - cur_e5))
        pass_t5.append(spot_ret)
        daily_date_ret_map["dvol_spot"][dates[i]] = new_e * spot_ret - abs(new_e - cur_e5) * 6e-4
        cur_e5 = new_e

    sub_dates = dates[warmup:]
    sub_ts = common_days[warmup:]
    sub_btc = ret_btc[warmup:]

    trials = {
        "F2_T1_30dMatched_Unconditional_VRP": _eval_daily_stream(
            "F2_T1_30dMatched_Unconditional_VRP", sub_dates, sub_ts, g_t1, to_t1, fee_vrp_1x, sub_btc, SPLIT_3Y_MS, total_trials_m
        ),
        "F2_T2_30dMatched_Conditional_CalmVRP": _eval_daily_stream(
            "F2_T2_30dMatched_Conditional_CalmVRP", sub_dates, sub_ts, g_t2, to_t2, fee_vrp_1x, sub_btc, SPLIT_3Y_MS, total_trials_m
        ),
        "F2_T3_30dMatched_LowVolRegime_VRP": _eval_daily_stream(
            "F2_T3_30dMatched_LowVolRegime_VRP", sub_dates, sub_ts, g_t3, to_t3, fee_vrp_1x, sub_btc, SPLIT_3Y_MS, total_trials_m
        ),
        "F2_T4_LongVol_SpikeHedge": _eval_daily_stream(
            "F2_T4_LongVol_SpikeHedge", sub_dates, sub_ts, g_t4, to_t4, fee_vrp_1x, sub_btc, SPLIT_3Y_MS, total_trials_m
        ),
        "F2_T5_DVOL_Gated_SpotOverlay": _eval_daily_stream(
            "F2_T5_DVOL_Gated_SpotOverlay", sub_dates, sub_ts, g_t5, to_t5, 6.0e-4, sub_btc, SPLIT_3Y_MS, total_trials_m
        ),
    }

    # Add vol-matched timing alpha to F2_T5 (comparable to Omega^{DSV-CONV})
    for sp, cond in [("discovery", lambda t: t < SPLIT_3Y_MS), ("oos", lambda t: t >= SPLIT_3Y_MS), ("full", lambda t: True)]:
        idxs = [j for j, t in enumerate(sub_ts) if cond(t)]
        d_c = [g_t5[j] - to_t5[j] * 6e-4 for j in idxs]
        d_p = [pass_t5[j] for j in idxs]
        _, sc = pel.mean_std(d_c)
        _, spp = pel.mean_std(d_p)
        lam = sc / max(spp, 1e-12)
        d_vm = [lam * x for x in d_p]
        diff = [a - b for a, b in zip(d_c, d_vm)]
        md, _ = pel.mean_std(diff)
        trials["F2_T5_DVOL_Gated_SpotOverlay"][sp]["vol_matched_timing_alpha_bp_day"] = round(md * 1e4, 3)
        trials["F2_T5_DVOL_Gated_SpotOverlay"][sp]["vol_matched_timing_alpha_t"] = round(pel.newey_west_tstat(diff, 5), 3)

    live_surface = probe_live_deribit_surface()
    return {
        "n_aligned_days": len(sub_dates),
        "date_range": f"{sub_dates[0]} .. {sub_dates[-1]}",
        "cme_247_regime_boundary": "2026-05-29",
        "maturity_matched_30d_vrp_audit": maturity_matched_30d_vrp,
        "live_deribit_options_surface": live_surface,
        "trials": trials,
    }, daily_date_ret_map


# ---------------------------------------------------------------------------
# FAMILY 3: Calendar, Weekend & Session Close-Clock Flows (3-Year 1h Data)
# ---------------------------------------------------------------------------
def run_family_3_calendar_session(
    ext_data: Dict[str, Any],
    bn_3y: Dict[str, Any],
    total_trials_m: int,
) -> Dict[str, Any]:
    """
    Audit 5 calendar, weekend, and session close-clock hypotheses across 3 years
    of hourly BTC/ETH/SOL spot candles, explicitly split across Discovery/OOS AND
    Pre- vs Post-May 29, 2026 (CME 24/7 launch).
    """
    # Align 1h closes across BTCUSDT, ETHUSDT, SOLUSDT
    maps: Dict[str, Dict[int, Tuple[float, float]]] = {}
    for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        maps[sym] = {int(r[0]): (r[1], r[4]) for r in ext_data["binance_spot_1h"][sym]}
    common_h = sorted(set(maps["BTCUSDT"].keys()) & set(maps["ETHUSDT"].keys()) & set(maps["SOLUSDT"].keys()))

    # Build hourly basket return and BTC return
    # Group hourly bars by UTC day for daily strategy evaluation
    by_day: Dict[int, List[Tuple[int, int, float, float]]] = {}
    for i in range(1, len(common_h)):
        t = common_h[i]
        t_prev = common_h[i - 1]
        if t - t_prev != ONE_H_MS:
            continue
        r_btc = maps["BTCUSDT"][t][1] / max(maps["BTCUSDT"][t][0], 1e-12) - 1.0
        r_eth = maps["ETHUSDT"][t][1] / max(maps["ETHUSDT"][t][0], 1e-12) - 1.0
        r_sol = maps["SOLUSDT"][t][1] / max(maps["SOLUSDT"][t][0], 1e-12) - 1.0
        r_bsk = (r_btc + r_eth + r_sol) / 3.0
        day_ms = (t // ONE_D_MS) * ONE_D_MS
        hr = dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).hour
        by_day.setdefault(day_ms, []).append((t, hr, r_btc, r_bsk))

    # Map 8h funding from bn_3y for F3_T3 funding-settlement clock
    btc_f_map = {bn_3y["timestamps"][i]: bn_3y["coins"]["BTCUSDT"]["f_end"][i] for i in range(bn_3y["n_bars"])}

    days_sorted = sorted(by_day.keys())
    dates = [dt.datetime.fromtimestamp(d / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for d in days_sorted]

    # Hourly UTC profile Pre- vs Post-CME 24/7
    hr_pre: Dict[int, List[float]] = {h: [] for h in range(24)}
    hr_post: Dict[int, List[float]] = {h: [] for h in range(24)}
    for d in days_sorted:
        for t, hr, rb, _ in by_day[d]:
            if d < CME_247_MS:
                hr_pre[hr].append(rb * 1e4)
            else:
                hr_post[hr].append(rb * 1e4)

    session_profile = {
        "asia_00_07_utc_bp_day": {
            "pre_cme247": round(sum(pel.mean_std(hr_pre[h])[0] for h in range(0, 8)), 2),
            "post_cme247": round(sum(pel.mean_std(hr_post[h])[0] for h in range(0, 8)), 2),
        },
        "europe_08_12_utc_bp_day": {
            "pre_cme247": round(sum(pel.mean_std(hr_pre[h])[0] for h in range(8, 13)), 2),
            "post_cme247": round(sum(pel.mean_std(hr_post[h])[0] for h in range(8, 13)), 2),
        },
        "us_open_13_17_utc_bp_day": {
            "pre_cme247": round(sum(pel.mean_std(hr_pre[h])[0] for h in range(13, 18)), 2),
            "post_cme247": round(sum(pel.mean_std(hr_post[h])[0] for h in range(13, 18)), 2),
        },
        "us_close_18_23_utc_bp_day": {
            "pre_cme247": round(sum(pel.mean_std(hr_pre[h])[0] for h in range(18, 24)), 2),
            "post_cme247": round(sum(pel.mean_std(hr_post[h])[0] for h in range(18, 24)), 2),
        },
    }

    fee_1x = 3.0e-4  # 3 bp per side maker/spot realistic (6 bp 2x, 9 bp 3x)
    g1, to1 = [], []  # T1: CME Weekend Gap Fade (Mon fade Fri21->Sun22 move)
    g2, to2 = [], []  # T2: Long US Open (13-17 UTC) / Short Asia (00-07 UTC)
    g3, to3 = [], []  # T3: 8h Funding Settlement Pre-Drift (1h before 00/08/16 UTC conditioned on prev funding > 2bp)
    g4, to4 = [], []  # T4: Month-End Rebalancing (Long last 2d & first 2d of month)
    g5, to5 = [], []  # T5: Weekday-Only BTC vs 7-Day Passive (flat Sat/Sun)
    btc_daily = []

    wknd_move = 0.0
    for idx, d in enumerate(days_sorted):
        dto = dt.datetime.fromtimestamp(d / 1000, tz=dt.timezone.utc)
        wd = dto.weekday()
        dom = dto.day
        next_month = (dto.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        last_dom = (next_month - dt.timedelta(days=1)).day

        bars = by_day[d]
        day_btc = math.prod(1.0 + x[2] for x in bars) - 1.0
        btc_daily.append(day_btc)

        # Track weekend move (Fri >=21 UTC through Sun <=22 UTC)
        if wd == 4:
            wknd_move = sum(x[2] for x in bars if x[1] >= 21)
        elif wd == 5:
            wknd_move += sum(x[2] for x in bars)
        elif wd == 6:
            wknd_move += sum(x[2] for x in bars if x[1] <= 22)

        # F3_T1: On Monday (wd == 0), fade weekend move > 1.0% during 00-12 UTC
        if wd == 0 and abs(wknd_move) > 0.01:
            direction = -1.0 if wknd_move > 0 else 1.0
            mon_ret = sum(x[2] for x in bars if x[1] < 12)
            g1.append(direction * mon_ret)
            to1.append(2.0)  # open + close
        else:
            g1.append(0.0)
            to1.append(0.0)

        # F3_T2: Long US Open (13-17 UTC), Short Asia (00-07 UTC) on weekdays
        if wd < 5:
            asia_r = sum(x[3] for x in bars if 0 <= x[1] <= 7)
            us_r = sum(x[3] for x in bars if 13 <= x[1] <= 17)
            g2.append(0.5 * (us_r - asia_r))
            to2.append(2.0)
        else:
            g2.append(0.0)
            to2.append(0.0)

        # F3_T3: Funding-Settlement Clock (hour 7, 15, 23 UTC -> short 1h before settlement if prior 8h funding > +2.5 bp)
        pnl3 = 0.0
        t_cnt3 = 0.0
        for t_h, hr, rb, _ in bars:
            if hr in (7, 15, 23):
                prev_8h = ((t_h - 8 * ONE_H_MS) // EIGHT_H_MS) * EIGHT_H_MS
                pf = btc_f_map.get(prev_8h, 0.0)
                if pf > 0.00025:
                    pnl3 += -rb
                    t_cnt3 += 2.0
                elif pf < -0.00015:
                    pnl3 += +rb
                    t_cnt3 += 2.0
        g3.append(0.5 * pnl3)
        to3.append(0.5 * t_cnt3)

        # F3_T4: Turn-of-Month Flow (Long BTC+ETH+SOL last 2 days + first 2 days of month)
        if dom <= 2 or dom >= last_dom - 1:
            day_bsk = math.prod(1.0 + x[3] for x in bars) - 1.0
            g4.append(0.5 * day_bsk)
            to4.append(0.25)  # amortized entry/exit over 4 days
        else:
            g4.append(0.0)
            to4.append(0.0)

        # F3_T5: Weekday-Only BTC (flat Sat/Sun) minus Passive BTC excess
        if wd < 5:
            g5.append(day_btc)
            to5.append(0.2 if wd in (0, 4) else 0.0)
        else:
            g5.append(0.0)
            to5.append(0.0)

    trials = {
        "F3_T1_CME_WeekendGap_Fade": _eval_daily_stream(
            "F3_T1_CME_WeekendGap_Fade", dates, days_sorted, g1, to1, fee_1x, btc_daily, SPLIT_3Y_MS, total_trials_m
        ),
        "F3_T2_USOpen_vs_AsiaSession_Clock": _eval_daily_stream(
            "F3_T2_USOpen_vs_AsiaSession_Clock", dates, days_sorted, g2, to2, fee_1x, btc_daily, SPLIT_3Y_MS, total_trials_m
        ),
        "F3_T3_FundingSettlement_PreDriftClock": _eval_daily_stream(
            "F3_T3_FundingSettlement_PreDriftClock", dates, days_sorted, g3, to3, fee_1x, btc_daily, SPLIT_3Y_MS, total_trials_m
        ),
        "F3_T4_TurnOfMonth_Flow": _eval_daily_stream(
            "F3_T4_TurnOfMonth_Flow", dates, days_sorted, g4, to4, fee_1x, btc_daily, SPLIT_3Y_MS, total_trials_m
        ),
        "F3_T5_WeekdayOnly_BTC_Filter": _eval_daily_stream(
            "F3_T5_WeekdayOnly_BTC_Filter", dates, days_sorted, g5, to5, fee_1x, btc_daily, SPLIT_3Y_MS, total_trials_m
        ),
    }

    return {
        "n_hourly_bars_aligned": len(common_h),
        "n_days": len(days_sorted),
        "cme_247_regime_boundary": "2026-05-29",
        "session_return_profile_pre_vs_post_cme247": session_profile,
        "trials": trials,
    }


# ---------------------------------------------------------------------------
# FAMILY 4: Thinner/Gated LST Pegs (WBETH/ETH, BNSOL/SOL), Pendle & Stress
# ---------------------------------------------------------------------------
def run_family_4_lst_and_forced_flow(
    ext_data: Dict[str, Any],
    bn_3y: Dict[str, Any],
    total_trials_m: int,
) -> Tuple[Dict[str, Any], Dict[str, Dict[str, float]]]:
    """
    Test thinner/gated LST redemption-hurdle mean-reversion (WBETH/ETH & BNSOL/SOL),
    cross-sectional funding-velocity forced-flow filter, and Pendle/Boros fixed-rate hedge.
    Strictly zero inspection of sealed post-2026-11-10 HLP/LLP vault windows!
    """
    daily_date_ret_map: Dict[str, Dict[str, float]] = {}

    def _run_lst_discount_arb(
        sym: str,
        enter_disc_bp: float = -15.0,
        exit_disc_bp: float = -3.0,
        fee_1x: float = 2.0e-4,  # 2 bp maker (4 bp 2x, 6 bp 3x)
        exec_delay_h: int = 1,
        tag: str = "F4_LST",
    ) -> Dict[str, Any]:
        rows = ext_data["binance_spot_1h"].get(sym, [])
        if len(rows) < 300:
            return {"name": tag, "status": "INSUFFICIENT_DATA", "n_bars": len(rows)}
        ts_h = [int(r[0]) for r in rows]
        op = [r[1] for r in rows]
        cl = [r[4] for r in rows]
        n = len(rows)

        # Compute causal discount below fair value exchange-rate envelope
        discs = [lst_fair_value_discount_bp(cl, i, lookback=168) for i in range(n)]
        disc_stats = {
            "bars": n,
            "min_discount_bp": round(min(discs[168:]), 2),
            "p05_discount_bp": round(sorted(discs[168:])[int(0.05 * (n - 168))], 2),
            "median_discount_bp": round(statistics.median(discs[168:]), 2),
            "hours_below_minus15bp": sum(1 for x in discs[168:] if x <= -15.0),
            "hours_below_minus30bp": sum(1 for x in discs[168:] if x <= -30.0),
        }

        # Group hourly strategy PnL by day
        day_gross: Dict[int, float] = {}
        day_to: Dict[int, float] = {}
        pos = 0.0
        for k in range(170, n):
            si = k - 1 - exec_delay_h
            d_bp = discs[si]
            new_pos = pos
            if pos == 0.0 and d_bp <= enter_disc_bp:
                new_pos = 1.0  # Long LST / Short underlying ETH or SOL (exact peg trade!)
            elif pos > 0.0 and d_bp >= exit_disc_bp:
                new_pos = 0.0
            to = abs(new_pos - pos)
            ret = cl[k] / max(op[k], 1e-12) - 1.0
            day_ms = (ts_h[k] // ONE_D_MS) * ONE_D_MS
            day_gross[day_ms] = day_gross.get(day_ms, 0.0) + new_pos * ret
            day_to[day_ms] = day_to.get(day_ms, 0.0) + to
            pos = new_pos

        days_s = sorted(day_gross.keys())
        dates_s = [dt.datetime.fromtimestamp(d / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for d in days_s]
        g_list = [day_gross[d] for d in days_s]
        to_list = [day_to[d] for d in days_s]
        # Peg trade is ETH/SOL-denominated -> ~0 BTC beta; pass 0 benchmark array for clean eval
        zero_b = [0.0] * len(days_s)
        split_use = SPLIT_3Y_MS if days_s[0] < SPLIT_3Y_MS - 60 * ONE_D_MS else days_s[len(days_s) // 2]
        ev = _eval_daily_stream(tag, dates_s, days_s, g_list, to_list, fee_1x, zero_b, split_use, total_trials_m)
        ev["discount_distribution"] = disc_stats
        daily_date_ret_map[tag] = {dates_s[j]: g_list[j] - to_list[j] * fee_1x for j in range(len(days_s))}
        return ev

    t1 = _run_lst_discount_arb("WBETHETH", enter_disc_bp=-15.0, exit_disc_bp=-3.0, fee_1x=2.0e-4, exec_delay_h=1, tag="F4_T1_WBETH_ETH_DiscountArb_d1")
    t2 = _run_lst_discount_arb("BNSOLSOL", enter_disc_bp=-25.0, exit_disc_bp=-5.0, fee_1x=2.0e-4, exec_delay_h=1, tag="F4_T2_BNSOL_SOL_DiscountArb_d1")

    # F4_T3: Cross-Sectional Forced-Flow Basis-Velocity Capitulation Contrarian (3y 8h Binance)
    # When cross-sectional median basis collapses > 6bp in 16h AND funding drops sharply, test 24h mean-reversion vs continuation
    ts_8h = bn_3y["timestamps"]
    n8 = bn_3y["n_bars"]
    univ = bn_3y["universe"]
    btc_rets8 = [bn_3y["coins"]["BTCUSDT"]["pc"][i] / max(bn_3y["coins"]["BTCUSDT"]["po"][i], 1e-12) - 1.0 for i in range(n8)]
    g8, to8 = [0.0] * n8, [0.0] * n8
    med_b = [
        statistics.median(
            math.log(max(bn_3y["coins"][s]["pc"][i], 1e-12) / max(bn_3y["coins"][s]["sc"][i], 1e-12))
            for s in univ
        )
        for i in range(n8)
    ]
    cur_p = 0.0
    for k in range(10, n8):
        si = k - 2  # d=1 8h lag
        db16 = (med_b[si] - med_b[si - 2]) * 1e4
        # Contrarian bounce test after forced flush
        new_p = 0.5 if db16 < -8.0 else 0.0
        to8[k] = abs(new_p - cur_p)
        g8[k] = new_p * btc_rets8[k]
        cur_p = new_p
    t3 = pel.evaluate_bar_series(
        name="F4_T3_ForcedFlush_BasisVelocity_Contrarian_d1",
        timestamps=ts_8h[10:],
        gross_bars=g8[10:],
        price_bars=g8[10:],
        funding_bars=[0.0] * (n8 - 10),
        borrow_bars=[0.0] * (n8 - 10),
        turnover_bars=to8[10:],
        fee_1x_per_notional=5.0e-4,
        btc_bar_rets=btc_rets8[10:],
        split_ms=SPLIT_3Y_MS,
        num_trials_dsr=total_trials_m,
    )

    # F4_T4: Pendle / Boros Fixed-Rate Hedge Economics on BTC Spot-Perp Carry
    # Compare Naked Floating Short-Perp BTC Funding vs Locking 30d Fixed Rate at 80% of trailing 30d realized funding (Boros YU swap discount)
    btc_fr = bn_3y["coins"]["BTCUSDT"]["f_end"]
    naked_d: Dict[int, float] = {}
    hedged_d: Dict[int, float] = {}
    boros_fee_bars = 1.5e-4  # ~1.5bp amortized swap fee per 30d roll
    locked_rate_8h = 0.0001
    for k in range(90, n8):
        if k % 90 == 0:  # 30-day Boros swap roll
            trail_90 = sum(btc_fr[k - 90 : k]) / 90.0
            locked_rate_8h = 0.80 * trail_90  # Boros market prices ~20% risk discount vs trailing realized
        day_ms = (ts_8h[k] // ONE_D_MS) * ONE_D_MS
        naked_d[day_ms] = naked_d.get(day_ms, 0.0) + 0.5 * btc_fr[k]
        # Short floating / Receive fixed (0.5x notional) only when locked rate > cash hurdle (0.38 bp/8h)
        if locked_rate_8h > 0.000038:
            roll_cost = boros_fee_bars if (k % 90 == 0) else 0.0
            hedged_d[day_ms] = hedged_d.get(day_ms, 0.0) + 0.5 * locked_rate_8h - roll_cost
        else:
            hedged_d[day_ms] = hedged_d.get(day_ms, 0.0)
    ds4 = sorted(naked_d.keys())
    dates4 = [dt.datetime.fromtimestamp(d / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for d in ds4]
    t4 = _eval_daily_stream(
        "F4_T4_Boros_FixedRate_FundingLock_Overlay",
        dates4,
        ds4,
        [hedged_d[d] for d in ds4],
        [0.015] * len(ds4),
        1.5e-4,
        [0.0] * len(ds4),
        SPLIT_3Y_MS,
        total_trials_m,
    )
    t4["naked_floating_btc_carry_bp_day"] = round(pel.mean_std([naked_d[d] for d in ds4])[0] * 1e4, 3)

    pendle_live = probe_live_pendle_markets()
    return {
        "sealed_vault_exclusion_enforced": "R446/R447 HLP & LLP post-2026-11-10 strictly untouched",
        "steth_curve_prior_status": "CLOSED_NULL (0 days closed < 0.9975 in 3.3y per docs/reviews/lst_queue_check_20261201.md)",
        "live_pendle_markets": pendle_live,
        "trials": {
            "F4_T1_WBETH_ETH_DiscountArb_d1": t1,
            "F4_T2_BNSOL_SOL_DiscountArb_d1": t2,
            "F4_T3_ForcedFlush_BasisVelocity_Contrarian_d1": t3,
            "F4_T4_Boros_FixedRate_FundingLock_Overlay": t4,
        },
    }, daily_date_ret_map


# ---------------------------------------------------------------------------
# FAMILY 5: Unified Multi-Sleeve Allocator (Reading Chain Steps 1–4)
# ---------------------------------------------------------------------------
def _corr(xs: List[float], ys: List[float]) -> float:
    n = min(len(xs), len(ys))
    if n < 10:
        return 0.0
    mx, sx = pel.mean_std(xs[:n])
    my, sy = pel.mean_std(ys[:n])
    if sx <= 1e-12 or sy <= 1e-12:
        return 0.0
    cov = sum((xs[i] - mx) * (ys[i] - my) for i in range(n)) / (n - 1)
    return round(pel.clamp(cov / (sx * sy), -1.0, 1.0), 4)


def run_family_5_unified_allocator(
    bn_3y: Dict[str, Any],
    fam1: Dict[str, Any],
    fam1_bars: Dict[str, List[float]],
    fam1_ts: List[int],
    fam2: Dict[str, Any],
    fam4: Dict[str, Any],
    total_trials_m: int,
) -> Dict[str, Any]:
    """
    Synthesize all OOS-surviving sleeves into a unified multi-sleeve portfolio over
    the overlapping 2026 live cross-venue window (Jan 18 .. Dec 7, 2026) AND calibrate
    all 4 missing Reading-Chain inputs: (E_maker, s_oos, J_squeeze_cap, rho_stress).
    """
    # Build aligned daily returns for the core surviving sleeves over 2026:
    # 1) Sleeve A: Phi^{PERSIST-FBC} EEA 3-Venue (HL x KF x Lighter, d=1) — 1x maker-calibrated
    d_dates_a, d_ret_a = pel.aggregate_8h_to_daily(fam1_ts, fam1_bars["eea3_d1"])
    map_a = dict(zip(d_dates_a, d_ret_a))

    # 2) Sleeve A_cap: Safe-Leverage-Cap EEA 3-Venue (d=1)
    _, d_ret_acap = pel.aggregate_8h_to_daily(fam1_ts, fam1_bars["eea3_cap_d1"])
    map_acap = dict(zip(d_dates_a, d_ret_acap))

    # 3) Sleeve B: Omega^{DSV-CONV} on TOP3 (BTC+ETH+SOL, d=1 8h lag)
    feats = pel.precompute_features(bn_3y)
    # Run exact daily series for Omega^{DSV-CONV} (TOP3, d=1) and Theta^{RMA-FS} (d=1)
    n3 = bn_3y["n_bars"]
    ts3 = bn_3y["timestamps"]
    b_syms = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    ann_factor = math.sqrt(365.0 * 3.0)
    dsv_bars = [0.0] * n3
    dsv_exp = [0.0] * n3
    cur_e = 0.5
    for k in range(66, n3):
        si = k - 2  # d=1 8h lag
        med_b = statistics.median(feats[s]["basis"][si] for s in bn_3y["universe"])
        c_dsv = sum(feats[s]["dsv42"][si] for s in b_syms) / len(b_syms)
        c_usv = sum(feats[s]["usv42"][si] for s in b_syms) / len(b_syms)
        r_sv = c_dsv / max(c_usv, 1e-4)
        ann_dsv = c_dsv * ann_factor * math.sqrt(2.0)
        if r_sv > 1.35 and med_b < -0.0006:
            raw_e = 0.0
        else:
            sd = 1.0 + 0.80 * max(0.0, r_sv - 1.0) + 0.60 * max(0.0, -med_b / 0.0005)
            raw_e = pel.clamp((0.25 / max(ann_dsv, 0.05)) / sd, 0.0, 1.0)
        new_e = raw_e if abs(raw_e - cur_e) >= 0.08 else cur_e
        bret = sum(bn_3y["coins"][s]["sc"][k] / max(bn_3y["coins"][s]["so"][k], 1e-12) - 1.0 for s in b_syms) / len(b_syms)
        dsv_bars[k] = new_e * bret - abs(new_e - cur_e) * 6e-4
        dsv_exp[k] = new_e
        cur_e = new_e

    dates_b, ret_b = pel.aggregate_8h_to_daily(ts3[66:], dsv_bars[66:])
    map_b = dict(zip(dates_b, ret_b))

    # Daily BTC benchmark
    btc_bars3 = [bn_3y["coins"]["BTCUSDT"]["pc"][i] / max(bn_3y["coins"]["BTCUSDT"]["po"][i], 1e-12) - 1.0 for i in range(66, n3)]
    _, btc_ret_d = pel.aggregate_8h_to_daily(ts3[66:], btc_bars3)
    map_btc = dict(zip(dates_b, btc_ret_d))

    # Overlap dates in 2026
    common_dates = sorted(set(map_a.keys()) & set(map_b.keys()) & set(map_btc.keys()))
    common_ts = [int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000) for d in common_dates]
    ra = [map_a[d] for d in common_dates]
    racap = [map_acap[d] for d in common_dates]
    rb = [map_b[d] for d in common_dates]
    rbtc = [map_btc[d] for d in common_dates]

    # Calibrate stress-regime correlation rho (normal vs top-10% BTC abs-move crash days)
    abs_btc = sorted(abs(x) for x in rbtc)
    p90_btc = abs_btc[int(0.90 * len(abs_btc))]
    crash_idx = [i for i, x in enumerate(rbtc) if abs(x) >= p90_btc]
    rho_all = _corr(ra, rb)
    rho_stress = _corr([ra[i] for i in crash_idx], [rb[i] for i in crash_idx])

    # Reading-Chain Calibration Inputs (E_maker, s_oos, J_squeeze_cap, rho_stress)
    t_eea_oos = float(fam1["trials"]["F1_T1_EEA3_HL_KF_LT_d1"]["oos"].get("nw_t_1x", 0.0))
    t_eea_full = float(fam1["trials"]["F1_T1_EEA3_HL_KF_LT_d1"]["full"].get("nw_t_1x", 0.0))
    s_oos_eea = round(thorp_empirical_shrinkage(t_eea_oos), 4)
    s_full_eea = round(thorp_empirical_shrinkage(t_eea_full), 4)
    j_cap = fam1["brunnermeier_pedersen_squeeze_audit"]["recommended_safe_leverage_cap"]

    # Check if any Family 2, 3, or 4 candidate cleared OOS 2x > 0 for inclusion
    optional_survivors: List[str] = []
    for fam_name, block in (("Family2", fam2["trials"]), ("Family4", fam4["trials"])):
        for k, v in block.items():
            oos_blk = v.get("oos", {})
            if isinstance(oos_blk, dict) and oos_blk.get("net_2x_bp_day", -999) > 0.15 and oos_blk.get("nw_t_2x", 0) > 1.5:
                optional_survivors.append(f"{fam_name}:{k}")

    # Simulate 3 Multi-Sleeve Portfolio Architectures with TRUE Inverse-Volatility Risk Parity!
    # Rationale: Safe-Cap EEA3 Carry has ~1.5% ann vol while Omega^{DSV-CONV} has ~11-14% ann vol.
    # A naive 80/20 capital split is 95% DSV risk! True Risk-Parity (~92% Carry / ~8% DSV capital)
    # balances risk budgets cleanly so DSV convexity enhances tail survival without drowning carry Sharpe.
    cash_daily = CASH_HURDLE_BP_DAY * 1e-4

    # F5_T1: Risk-Parity Static 92% EEA3 Safe-Cap Carry + 8% Omega^{DSV-CONV} (Pure Excess)
    g_p1, to_p1 = [], []
    for i in range(len(common_dates)):
        g_p1.append(0.92 * racap[i] + 0.08 * rb[i])
        to_p1.append(0.0)

    # F5_T2: Garleanu-Pedersen + Thorp Fractional Kelly Shrinkage + Causal Inverse-Vol + CDaR Brake (Pure Excess)
    g_p2, to_p2 = [], []
    cur_w = [0.92, 0.08]
    eq = 1.0
    peak = 1.0
    for i in range(len(common_dates)):
        dd = max(0.0, 1.0 - eq / max(peak, 1e-12))
        brake = cdar_drawdown_throttle(dd, soft_dd=0.03, hard_dd=0.08)
        # Causal trailing 30d inverse-vol sizing (capped so DSV never exceeds 10% capital)
        if i >= 30:
            _, sa_30 = pel.mean_std(racap[i - 30 : i])
            _, sb_30 = pel.mean_std(rb[i - 30 : i])
            inv_a = 1.0 / max(sa_30, 0.0005)
            inv_b = 0.35 / max(sb_30, 0.0020)  # fractional Kelly 0.35 on directional DSV overlay
            tot = inv_a + inv_b
            wa = pel.clamp(inv_a / tot, 0.88, 0.96)
            wb = 1.0 - wa
        else:
            wa, wb = 0.92, 0.08
        aim_w = [wa * brake, wb * brake]
        nxt_w = garleanu_pedersen_multi_sleeve_step(cur_w, aim_w, trading_rate=0.35, max_gross=1.0)
        day_r = nxt_w[0] * racap[i] + nxt_w[1] * rb[i]
        eq *= (1.0 + day_r)
        peak = max(peak, eq)
        g_p2.append(day_r)
        to_p2.append(sum(abs(a - b) for a, b in zip(nxt_w, cur_w)))
        cur_w = nxt_w

    # F5_T3: Retail EEA Deployable Total-Return Portfolio (GP Risk-Parity + Idle Cash Yield on unencumbered margin)
    g_p3, to_p3 = [], []
    cur_w3 = [0.92, 0.08]
    eq3 = 1.0
    peak3 = 1.0
    for i in range(len(common_dates)):
        dd3 = max(0.0, 1.0 - eq3 / max(peak3, 1e-12))
        brake3 = cdar_drawdown_throttle(dd3, soft_dd=0.03, hard_dd=0.08)
        aim_w3 = [0.92 * brake3, 0.08 * brake3]
        nxt_w3 = garleanu_pedersen_multi_sleeve_step(cur_w3, aim_w3, trading_rate=0.35, max_gross=1.0)
        idle_frac = max(0.0, 1.0 - (0.65 * nxt_w3[0] + 0.30 * nxt_w3[1]))
        day_r3 = nxt_w3[0] * racap[i] + nxt_w3[1] * rb[i] + idle_frac * cash_daily
        eq3 *= (1.0 + day_r3)
        peak3 = max(peak3, eq3)
        g_p3.append(day_r3)
        to_p3.append(sum(abs(a - b) for a, b in zip(nxt_w3, cur_w3)))
        cur_w3 = nxt_w3

    trials = {
        "F5_T1_RiskParity_92EEA3Cap_8DSV_Excess": _eval_daily_stream(
            "F5_T1_RiskParity_92EEA3Cap_8DSV_Excess", common_dates, common_ts, g_p1, to_p1, 2e-4, rbtc, XVENUE_SPLIT_MS, total_trials_m
        ),
        "F5_T2_GP_InvVol_ThorpKelly_CDaR_Excess": _eval_daily_stream(
            "F5_T2_GP_InvVol_ThorpKelly_CDaR_Excess", common_dates, common_ts, g_p2, to_p2, 2e-4, rbtc, XVENUE_SPLIT_MS, total_trials_m
        ),
        "F5_T3_EEA_Deployable_WithIdleCash": _eval_daily_stream(
            "F5_T3_EEA_Deployable_WithIdleCash", common_dates, common_ts, g_p3, to_p3, 2e-4, rbtc, XVENUE_SPLIT_MS, total_trials_m
        ),
    }

    return {
        "reading_chain_calibration": {
            "E_maker_eea3_d1_full_bp_day": fam1["trials"]["F1_T1_EEA3_HL_KF_LT_d1"]["full"]["net_1x_bp_day"],
            "E_maker_eea3_d1_oos_bp_day": fam1["trials"]["F1_T1_EEA3_HL_KF_LT_d1"]["oos"]["net_1x_bp_day"],
            "E_safecap_eea3_d1_full_bp_day": fam1["trials"]["F1_T4_EEA3_SafeLeverageCap_d1"]["full"]["net_1x_bp_day"],
            "E_safecap_eea3_d1_oos_bp_day": fam1["trials"]["F1_T4_EEA3_SafeLeverageCap_d1"]["oos"]["net_1x_bp_day"],
            "s_empirical_shrinkage_oos": s_oos_eea,
            "s_empirical_shrinkage_full": s_full_eea,
            "J_squeeze_safe_leverage_cap": j_cap,
            "rho_carry_vs_dsv_full": rho_all,
            "rho_carry_vs_dsv_crash_top10pct": rho_stress,
        },
        "optional_family2_to_4_survivors_passing_oos_2x": optional_survivors,
        "recommended_live_weights": {
            "sleeve_A_persist_fbc_eea3_safecap": 0.92,
            "sleeve_B_omega_dsv_conv": 0.08,
            "sleeve_C_theta_rma_bull_opportunistic": 0.00,
            "cdar_soft_dd_pct": 3.0,
            "cdar_hard_dd_pct": 8.0,
            "gp_trading_rate_tau": 0.35,
        },
        "trials": trials,
    }


# ---------------------------------------------------------------------------
# Live Multi-Family Signal Snapshot (Wired into live_paper_trader.py)
# ---------------------------------------------------------------------------
def compute_live_five_family_overlay() -> Dict[str, Any]:
    """
    Real-time read-only live monitor for the upgraded 5-family extensions:
      - Lighter 0%-fee live funding vs Hyperliquid & Kraken EEA
      - Live Deribit BTC/ETH options surface (7d/30d term slope & skew)
      - Live WBETH/ETH & BNSOL/SOL discount vs 7-day fair accrual envelope
      - Live Pendle fixed-rate markets
    Gracefully flags any unreachable venue as DEGRADED without crashing.
    """
    out: Dict[str, Any] = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "real_orders_enabled": REAL_ORDERS_ENABLED,
    }

    # 1. Lighter live 0%-fee funding rates
    try:
        lt_resp = pel.http_json("https://mainnet.zklighter.elliot.ai/api/v1/funding-rates", timeout=10)
        lt_live = {}
        for row in lt_resp.get("funding_rates", []):
            if str(row.get("exchange", "")).lower() == "lighter" and row.get("symbol") in ("BTC", "ETH", "SOL", "XRP", "DOGE", "LINK"):
                # funding-rates returns decimal 8h or 1h rate; store raw alongside live Lighter book
                lt_live[row["symbol"]] = round(float(row["rate"]) * 1e4, 4)
        out["lighter_live_funding_bp"] = lt_live
    except Exception as exc:
        out["lighter_live_funding_bp"] = {"status": "DEGRADED", "error": str(exc)}

    # 2. Live Deribit surface
    out["deribit_live_surface"] = probe_live_deribit_surface()

    # 3. Live WBETH/ETH & BNSOL/SOL discount monitor
    lst_live: Dict[str, Any] = {}
    for sym, thresh in (("WBETHETH", -15.0), ("BNSOLSOL", -25.0)):
        try:
            rows = pel.http_json(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&limit=180", timeout=10)
            cl = [float(r[4]) for r in rows]
            d_bp = round(lst_fair_value_discount_bp(cl, len(cl) - 1, lookback=168), 2)
            lst_live[sym] = {
                "last_close": cl[-1],
                "discount_vs_7d_fair_bp": d_bp,
                "entry_threshold_bp": thresh,
                "action": "ENTER_DISCOUNT_ARB" if d_bp <= thresh else "FLAT_NEAR_FAIR",
            }
        except Exception as exc:
            lst_live[sym] = {"status": "DEGRADED", "error": str(exc)}
    out["lst_live_peg_monitor"] = lst_live

    # 4. Live Pendle top fixed-rate markets
    out["pendle_live_fixed_yields"] = probe_live_pendle_markets()
    return out


# ---------------------------------------------------------------------------
# Master Pipeline Runner
# ---------------------------------------------------------------------------
def run_five_family_extension_pipeline(force_refresh: bool = False) -> Dict[str, Any]:
    bn_3y = pel.load_or_fetch_3y_binance(force_refresh=False)
    xv_base = pel.load_or_fetch_xvenue_8h(bn_3y, force_refresh=False)
    ext_data = load_or_fetch_extension_data(force_refresh=force_refresh)

    # Total cumulative trials: M_BASE (28) + 23 extension trials + 5 iterative diagnostics = 56
    new_trials = 6 + 5 + 5 + 4 + 3
    iterative_diagnostic_trials = 5
    total_trials_m = M_BASE_TRIALS + new_trials + iterative_diagnostic_trials

    continuity = audit_new_feeds_continuity(ext_data)
    fam1, fam1_bars, fam1_ts = run_family_1_eea_carry(xv_base, ext_data, total_trials_m)
    fam2, _ = run_family_2_options_vrp(bn_3y, ext_data, total_trials_m)
    fam3 = run_family_3_calendar_session(ext_data, bn_3y, total_trials_m)
    fam4, _ = run_family_4_lst_and_forced_flow(ext_data, bn_3y, total_trials_m)
    fam5 = run_family_5_unified_allocator(bn_3y, fam1, fam1_bars, fam1_ts, fam2, fam4, total_trials_m)
    live_overlay = compute_live_five_family_overlay()

    # Classify every new trial honestly into PROVEN / CONDITIONAL / KILLED_NULL
    verdict_board: List[Dict[str, Any]] = []
    for fam_label, fam_obj in (
        ("F1_EEA_Carry", fam1["trials"]),
        ("F2_Options_VRP", fam2["trials"]),
        ("F3_Calendar_Clock", fam3["trials"]),
        ("F4_LST_ForcedFlow", fam4["trials"]),
        ("F5_MultiSleeve", fam5["trials"]),
    ):
        for tname, tdata in fam_obj.items():
            full = tdata.get("full", {})
            oos = tdata.get("oos", {})
            disc = tdata.get("discovery", {})
            n1_f = full.get("net_1x_bp_day", 0.0)
            n2_f = full.get("net_2x_bp_day", 0.0)
            n1_o = oos.get("net_1x_bp_day", 0.0)
            n2_o = oos.get("net_2x_bp_day", 0.0)
            t1_f = full.get("nw_t_1x", 0.0)
            t1_o = oos.get("nw_t_1x", 0.0)
            dsr1 = full.get("dsr_1x", 0.0)
            if "Boros" in tname:
                verdict = "STYLIZED_MODEL_ONLY"
            elif n1_f > 0.3 and n2_f > 0.2 and n1_o > 0.2 and n2_o > 0.1 and t1_f >= 2.5 and dsr1 >= 0.70:
                verdict = "PROVEN_OOS"
            elif n1_f > 0.0 and n1_o > 0.0 and t1_f >= 1.2:
                verdict = "CONDITIONAL_MONITOR"
            else:
                verdict = "KILLED_NULL"
            verdict_board.append(
                {
                    "family": fam_label,
                    "trial": tname,
                    "verdict": verdict,
                    "disc_net1x_bp_day": disc.get("net_1x_bp_day"),
                    "oos_net1x_bp_day": n1_o,
                    "oos_net2x_bp_day": n2_o,
                    "full_net1x_bp_day": n1_f,
                    "full_net2x_bp_day": n2_f,
                    "full_net3x_bp_day": full.get("net_3x_bp_day"),
                    "full_sharpe_1x": full.get("sharpe_1x"),
                    "full_nw_t_1x": t1_f,
                    "oos_nw_t_1x": t1_o,
                    "full_mdd_1x_pct": full.get("max_dd_1x_pct"),
                    "full_dsr_1x_M51": dsr1,
                }
            )

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "real_orders_enabled": REAL_ORDERS_ENABLED,
        "baseline_trials_M": M_BASE_TRIALS,
        "new_extension_trials": new_trials,
        "cumulative_trials_M": total_trials_m,
        "hurdles_bp_day": {"cash": CASH_HURDLE_BP_DAY, "venue_risk": VENUE_HURDLE_BP_DAY},
        "new_feeds_continuity_audit": continuity,
        "verdict_board": verdict_board,
        "family1_eea_carry": fam1,
        "family2_options_vrp": fam2,
        "family3_calendar_session": fam3,
        "family4_lst_forced_flow": fam4,
        "family5_unified_allocator": fam5,
        "live_five_family_overlay": live_overlay,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_five_family_extension_pipeline(force_refresh="--refresh" in sys.argv)
    print(f"\n=== FIVE-FAMILY EXTENSION VERDICT BOARD (Cumulative M = {rep['cumulative_trials_M']}) ===")
    for row in rep["verdict_board"]:
        print(
            f"  [{row['verdict']:19s}] {row['trial']:45s} | "
            f"D1={row['disc_net1x_bp_day']} O1={row['oos_net1x_bp_day']} O2={row['oos_net2x_bp_day']} | "
            f"F1={row['full_net1x_bp_day']} F2={row['full_net2x_bp_day']} F3={row['full_net3x_bp_day']} | "
            f"Sh={row['full_sharpe_1x']} t={row['full_nw_t_1x']} MDD={row['full_mdd_1x_pct']}% DSR(51)={row['full_dsr_1x_M51']}"
        )
    print("\nReading-Chain Calibration:", json.dumps(rep["family5_unified_allocator"]["reading_chain_calibration"], indent=2))
    print("\nContinuity Audit:", json.dumps(rep["new_feeds_continuity_audit"], indent=2))
