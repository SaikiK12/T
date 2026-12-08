#!/usr/bin/env python3
"""Implementation & empirical verification suite for top P0 enhancements across all 10 lab axes.

Zero third-party dependencies (Python 3.11 stdlib only).
Empirically tests & implements:
  P0-1 (E061): Downside-Only Volatility Throttling (w_t <= 1.0) vs Naive Moreira-Muir (1/sigma^2)
               on 8 multi-month 2025 Binance altcoins (experiments/adlstress_v1/raw/binance).
  P0-2 (E062): Drift-Band Rebalancing vs Calendar (Daily/Weekly/Monthly) Booth-Fama Rebalancing
               at 1x/2x/3x costs (5/10/15 bp/side) on 8 held 2025 Binance altcoins.
  P0-3 (E041): All-5-Venue Cross-Venue Stress Dislocation Scanner (Binance vs Hyperliquid, Gate,
               KuCoin, MEXC) across all overlapping coins on Oct 9-10, 2025.
  P0-4 (E051+E071): Deflated Sharpe Ratio (DSR) + Carver 1/3 Speed Limit combined survival audit
               across all 2,059 cells of docs/reviews/lane_scan_20261117/cells.csv.
  P0-5 (E073+E091): Pre-freeze PREREG SHA-256 integrity, provenance JSON health, STATUS.md
               header drift detector, and 100-enhancement catalog structural validation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_literature_edges import _perf_stats, load_binance_daily_series


EULER_GAMMA = 0.5772156649015329


# ---------------------------------------------------------------------------
# Normal CDF & inverse-normal approximation (Abramowitz & Stegun / Acklam)
# ---------------------------------------------------------------------------

def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_ppf(p: float) -> float:
    """Rational approximation to standard normal quantile (accurate to < 1e-9)."""
    if not (0.0 < p < 1.0):
        raise ValueError("p must be strictly in (0, 1)")
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q) + 1.0
        )
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (
            (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r) + 1.0
        )
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
        ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q) + 1.0
    )


def deflated_sharpe_ratio(
    sr_annual: float,
    n_days: float,
    n_trials: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    sr_trial_std_daily: float = 0.04,
) -> dict[str, float]:
    """Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio (DSR) on daily-scale Sharpe."""
    if n_days < 5 or n_trials < 1:
        return {"sr_daily": 0.0, "sr0_daily": 0.0, "dsr": 0.0}
    sr_d = sr_annual / math.sqrt(365.0)
    if n_trials <= 1:
        sr0_d = 0.0
    else:
        z1 = norm_ppf(1.0 - 1.0 / n_trials)
        z2 = norm_ppf(1.0 - 1.0 / (n_trials * math.e))
        sr0_d = sr_trial_std_daily * ((1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2)

    denom_inner = 1.0 - skew * sr_d + ((kurtosis - 1.0) / 4.0) * (sr_d ** 2)
    denom = math.sqrt(max(denom_inner, 1e-9))
    z_stat = (sr_d - sr0_d) * math.sqrt(n_days - 1.0) / denom
    return {
        "sr_daily": round(sr_d, 5),
        "sr0_daily": round(sr0_d, 5),
        "sr0_annual": round(sr0_d * math.sqrt(365.0), 3),
        "dsr": round(norm_cdf(z_stat), 4),
    }


# ---------------------------------------------------------------------------
# P0-1 (E061): Downside-Only Vol Throttle vs Naive Moreira-Muir
# ---------------------------------------------------------------------------

def test_downside_only_vol_throttle(min_months: int = 5) -> dict[str, Any]:
    """Compare Unmanaged EW, Naive Moreira-Muir (w<=2.0), and Downside-Only Vol Throttle (w<=1.0)."""
    series = load_binance_daily_series(min_months=min_months)
    common_days = sorted(set.intersection(*(set(v.keys()) for v in series.values())))
    syms = sorted(series.keys())
    basket_rets = [
        statistics.mean((series[s][common_days[i]] / series[s][common_days[i - 1]]) - 1.0 for s in syms)
        for i in range(1, len(common_days))
    ]

    lookback = 14
    unmanaged_r, unmanaged_t = [], []
    naive_mm_r, naive_mm_t = [], []
    downside_1x_r, downside_1x_t = [], []
    downside_soft_r, downside_soft_t = [], []

    inv_var_hist: list[float] = []
    vol_hist: list[float] = []
    prev_mm, prev_d1, prev_ds = 1.0, 1.0, 1.0

    for t in range(lookback, len(basket_rets)):
        window = basket_rets[t - lookback : t]
        rv = max(sum(x * x for x in window) / len(window), 1e-8)
        vol = math.sqrt(rv)
        inv_var_hist.append(1.0 / rv)
        vol_hist.append(vol)

        # Causal median calibration (zero look-ahead)
        med_vol = statistics.median(vol_hist)
        c_var = 1.0 / statistics.median(inv_var_hist)

        # 1. Naive Moreira-Muir (allows levering UP to 2.0x in calm regimes)
        w_mm = min(2.0, max(0.1, c_var * (1.0 / rv)))
        # 2. Downside-only hard throttle: cap weight at 1.0x, cut when vol > 1.25 * median_vol
        w_d1 = min(1.0, max(0.2, (1.25 * med_vol) / vol))
        # 3. Downside-only soft throttle (with 10% deadband to cut turnover):
        raw_ds = min(1.0, max(0.25, (1.15 * med_vol) / vol))
        w_ds = prev_ds if abs(raw_ds - prev_ds) < 0.10 else raw_ds

        r_t = basket_rets[t]
        unmanaged_r.append(r_t)
        unmanaged_t.append(0.0)

        naive_mm_r.append(w_mm * r_t)
        naive_mm_t.append(abs(w_mm - prev_mm))
        prev_mm = w_mm

        downside_1x_r.append(w_d1 * r_t)
        downside_1x_t.append(abs(w_d1 - prev_d1))
        prev_d1 = w_d1

        downside_soft_r.append(w_ds * r_t)
        downside_soft_t.append(abs(w_ds - prev_ds))
        prev_ds = w_ds

    out: dict[str, Any] = {
        "n_coins": len(syms),
        "n_oos_days": len(unmanaged_r),
        "date_range": [common_days[lookback + 1], common_days[-1]],
        "strategies": {},
    }
    for name, rets, turns in (
        ("unmanaged_ew", unmanaged_r, unmanaged_t),
        ("naive_moreira_muir_2x", naive_mm_r, naive_mm_t),
        ("downside_only_throttle_1x", downside_1x_r, downside_1x_t),
        ("downside_only_deadband_10pct", downside_soft_r, downside_soft_t),
    ):
        out["strategies"][name] = {
            f"cost_{m}x_{fee}bp": _perf_stats(rets, turns, fee)
            for m, fee in ((1, 5.0), (2, 10.0), (3, 15.0))
        }

    u_dd = out["strategies"]["unmanaged_ew"]["cost_1x_5.0bp"]["max_dd_pct"]
    mm_dd = out["strategies"]["naive_moreira_muir_2x"]["cost_1x_5.0bp"]["max_dd_pct"]
    ds_dd = out["strategies"]["downside_only_deadband_10pct"]["cost_1x_5.0bp"]["max_dd_pct"]
    mm_sh = out["strategies"]["naive_moreira_muir_2x"]["cost_3x_15.0bp"]["sharpe"]
    ds_sh = out["strategies"]["downside_only_deadband_10pct"]["cost_3x_15.0bp"]["sharpe"]
    out["downside_throttle_beats_naive_mm_sharpe_3x"] = ds_sh > mm_sh
    out["downside_throttle_cuts_dd_vs_both"] = ds_dd > u_dd and ds_dd > mm_dd
    return out


# ---------------------------------------------------------------------------
# P0-2 (E062): Drift-Band Rebalancing vs Calendar Cadences
# ---------------------------------------------------------------------------

def test_drift_band_rebalancing(min_months: int = 5) -> dict[str, Any]:
    """Compare Buy&Hold, Monthly(30d), and Drift-Band (5%, 10%, 15% max weight deviation) rebalancing."""
    series = load_binance_daily_series(min_months=min_months)
    common_days = sorted(set.intersection(*(set(v.keys()) for v in series.values())))
    syms = sorted(series.keys())
    n = len(syms)
    w_target = 1.0 / n
    coin_rets = {
        s: [(series[s][common_days[i]] / series[s][common_days[i - 1]]) - 1.0 for i in range(1, len(common_days))]
        for s in syms
    }
    n_days = len(common_days) - 1

    def run_policy(mode: str, param: float | int | None) -> dict[str, Any]:
        weights = [w_target] * n
        daily_r, daily_t = [], []
        rebal_events = 0
        for t in range(n_days):
            r_vec = [coin_rets[s][t] for s in syms]
            p_r = sum(w * r for w, r in zip(weights, r_vec))
            daily_r.append(p_r)
            gross = 1.0 + p_r
            drifted = [w * (1.0 + r) / gross for w, r in zip(weights, r_vec)]
            do_rebal = False
            if mode == "calendar" and isinstance(param, int) and ((t + 1) % param == 0):
                do_rebal = True
            elif mode == "band" and isinstance(param, float):
                max_dev = max(abs(dw - w_target) for dw in drifted)
                if max_dev >= param:
                    do_rebal = True
            if do_rebal:
                turn = 0.5 * sum(abs(dw - w_target) for dw in drifted)
                weights = [w_target] * n
                rebal_events += 1
            else:
                turn = 0.0
                weights = drifted
            daily_t.append(turn)

        res = {
            f"cost_{m}x_{fee}bp": _perf_stats(daily_r, daily_t, fee)
            for m, fee in ((1, 5.0), (2, 10.0), (3, 15.0))
        }
        res["rebalance_events"] = rebal_events
        return res

    policies = {
        "buy_and_hold": run_policy("none", None),
        "calendar_monthly_30d": run_policy("calendar", 30),
        "drift_band_5pct": run_policy("band", 0.05),
        "drift_band_10pct": run_policy("band", 0.10),
        "drift_band_15pct": run_policy("band", 0.15),
    }
    return {
        "n_coins": n,
        "n_days": n_days,
        "date_range": [common_days[0], common_days[-1]],
        "policies": policies,
    }


# ---------------------------------------------------------------------------
# P0-3 (E041): All-5-Venue Cross-Venue Stress Dislocation Scanner (Oct 9-10, 2025)
# ---------------------------------------------------------------------------

def _load_venue_1h_closes(venue: str, path: Path) -> dict[int, float]:
    out: dict[int, float] = {}
    if venue == "hyperliquid":
        bars = json.loads(path.read_text(encoding="utf-8"))
        for b in bars:
            out[int(b["t"])] = float(b["c"])
    elif venue == "gate":
        bars = json.loads(path.read_text(encoding="utf-8"))
        for b in bars:
            out[int(b["t"]) * 1000] = float(b["c"])
    elif venue == "kucoin":
        payload = json.loads(path.read_text(encoding="utf-8"))
        for row in payload.get("data", []):
            if len(row) >= 5:
                out[int(row[0])] = float(row[4])
    elif venue == "mexc":
        payload = json.loads(path.read_text(encoding="utf-8"))
        d = payload.get("data", {})
        times = d.get("time", [])
        closes = d.get("close", [])
        for ts, c in zip(times, closes):
            out[int(ts) * 1000] = float(c)
    return out


def test_five_venue_stress_dislocations() -> dict[str, Any]:
    """Scan Oct 9 (calm) vs Oct 10 (stress) 1h dislocations for Hyperliquid, Gate, KuCoin, MEXC vs Binance."""
    raw = REPO_ROOT / "experiments" / "adlstress_v1" / "raw"
    bn_dir = raw / "binance"

    # Load all Binance 1h bars across Oct 9 and Oct 10
    bn_data: dict[str, dict[int, tuple[float, float, float]]] = defaultdict(dict)
    for zp in sorted(bn_dir.glob("*-1h-2025-10-09.zip")) + sorted(bn_dir.glob("*-1h-2025-10-10.zip")):
        sym = zp.name.split("-1h-")[0]
        with zipfile.ZipFile(zp) as zf:
            inner = zf.namelist()[0]
            for row in csv.DictReader(zf.read(inner).decode("utf-8").splitlines()):
                bn_data[sym][int(row["open_time"])] = (
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                )

    oct10_ms = int(datetime(2025, 10, 10, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    oct11_ms = int(datetime(2025, 10, 11, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)

    venue_reports: dict[str, Any] = {}
    for venue in ("hyperliquid", "gate", "kucoin", "mexc"):
        vdir = raw / venue
        calm_d: list[float] = []
        stress_d: list[float] = []
        over_50bp = 0
        over_100bp = 0
        coins_matched = 0
        unit_mismatches_filtered = 0
        for fp in sorted(vdir.glob("*_1h.json")):
            sym = fp.name.replace("_1h.json", "")
            if sym not in bn_data:
                continue
            v_closes = _load_venue_1h_closes(venue, fp)
            overlap_ts = sorted(set(v_closes.keys()) & set(bn_data[sym].keys()))
            if not overlap_ts:
                continue
            coin_calm = [
                abs(math.log(v_closes[ts] / bn_data[sym][ts][2])) * 10000.0
                for ts in overlap_ts
                if ts < oct10_ms and v_closes[ts] > 0 and bn_data[sym][ts][2] > 0
            ]
            if coin_calm and statistics.median(coin_calm) > 500.0:
                unit_mismatches_filtered += 1
                continue
            coins_matched += 1
            for ts in overlap_ts:
                c_v = v_closes[ts]
                _h, _l, c_b = bn_data[sym][ts]
                if c_v <= 0 or c_b <= 0:
                    continue
                disloc_bp = abs(math.log(c_v / c_b)) * 10000.0
                if disloc_bp >= 50.0:
                    over_50bp += 1
                if disloc_bp >= 100.0:
                    over_100bp += 1
                if oct10_ms <= ts < oct11_ms:
                    stress_d.append(disloc_bp)
                elif ts < oct10_ms:
                    calm_d.append(disloc_bp)

        def q95(xs: list[float]) -> float:
            if not xs:
                return 0.0
            s = sorted(xs)
            return round(s[min(len(s) - 1, int(0.95 * len(s)))], 2)

        venue_reports[venue] = {
            "coins_matched": coins_matched,
            "unit_mismatches_filtered": unit_mismatches_filtered,
            "calm_obs": len(calm_d),
            "stress_obs": len(stress_d),
            "calm_med_bp": round(statistics.median(calm_d), 2) if calm_d else 0.0,
            "calm_p95_bp": q95(calm_d),
            "stress_med_bp": round(statistics.median(stress_d), 2) if stress_d else 0.0,
            "stress_p95_bp": q95(stress_d),
            "stress_max_bp": round(max(stress_d), 2) if stress_d else 0.0,
            "hours_ge_50bp": over_50bp,
            "hours_ge_100bp": over_100bp,
        }

    return {
        "reference_venue": "binance",
        "binance_1h_coins": len(bn_data),
        "venues": venue_reports,
    }


# ---------------------------------------------------------------------------
# P0-4 (E051 + E071): Deflated Sharpe Ratio + Carver 1/3 Gate Audit on cells.csv
# ---------------------------------------------------------------------------

def test_dsr_and_carver_gate_cells() -> dict[str, Any]:
    """Audit all OOS cells in cells.csv under Carver 1/3 + 1.52 bp/d hurdle + PSR & DSR (M=10, 45, 100)."""
    path = REPO_ROOT / "docs" / "reviews" / "lane_scan_20261117" / "cells.csv"
    oos_total = 0
    records: list[dict[str, Any]] = []

    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("oos") != "True":
                continue
            oos_total += 1
            try:
                sr = float(row["sharpe"])
                days = float(row["days"])
                net1 = float(row["net_bp_day"])
                net2 = float(row["net_2x_bp_day"])
            except (ValueError, KeyError):
                continue
            if not (math.isfinite(sr) and math.isfinite(days) and days >= 30):
                continue
            cost = max(0.0, net1 - net2)
            gross = net1 + cost
            records.append({
                "lane": row["lane"],
                "label": row["label"],
                "window": row["window"],
                "days": days,
                "sr": sr,
                "net1": net1,
                "net2": net2,
                "carver_ok": gross > 0 and cost <= (gross / 3.0),
                "hurdle_ok": net2 >= 1.52,
            })

    sr_daily_all = [r["sr"] / math.sqrt(365.0) for r in records if abs(r["sr"]) < 8.0]
    emp_sr_std_daily = statistics.stdev(sr_daily_all) if len(sr_daily_all) > 2 else 0.04

    pass_carver = 0
    pass_carver_hurdle = 0
    survive_psr_95 = 0
    survive_dsr_10 = 0
    survive_dsr_45 = 0
    survive_dsr_100 = 0
    top_survivors: list[dict[str, Any]] = []

    for r in records:
        if r["carver_ok"]:
            pass_carver += 1
        if r["carver_ok"] and r["hurdle_ok"]:
            pass_carver_hurdle += 1
            psr = deflated_sharpe_ratio(r["sr"], r["days"], n_trials=1, sr_trial_std_daily=emp_sr_std_daily)["dsr"]
            d10 = deflated_sharpe_ratio(r["sr"], r["days"], n_trials=10, sr_trial_std_daily=emp_sr_std_daily)["dsr"]
            d45 = deflated_sharpe_ratio(r["sr"], r["days"], n_trials=45, sr_trial_std_daily=emp_sr_std_daily)["dsr"]
            d100 = deflated_sharpe_ratio(r["sr"], r["days"], n_trials=100, sr_trial_std_daily=emp_sr_std_daily)["dsr"]
            if psr >= 0.95:
                survive_psr_95 += 1
            if d10 >= 0.95:
                survive_dsr_10 += 1
            if d45 >= 0.95:
                survive_dsr_45 += 1
            if d100 >= 0.95:
                survive_dsr_100 += 1
            if psr >= 0.95:
                top_survivors.append({
                    "lane": r["lane"],
                    "label": r["label"],
                    "window": r["window"],
                    "days": int(r["days"]),
                    "sharpe": round(r["sr"], 3),
                    "net_2x_bp_day": round(r["net2"], 2),
                    "psr": psr,
                    "dsr_10": d10,
                    "dsr_45": d45,
                    "dsr_100": d100,
                })

    top_survivors.sort(key=lambda x: (-x["dsr_45"], -x["psr"], -x["net_2x_bp_day"]))
    return {
        "oos_total_rows": oos_total,
        "oos_with_sharpe_and_2x_cost": len(records),
        "empirical_sr_trial_std_daily": round(emp_sr_std_daily, 5),
        "empirical_sr_trial_std_annual": round(emp_sr_std_daily * math.sqrt(365.0), 3),
        "pass_carver_third_limit": pass_carver,
        "pass_carver_and_152bp_2x_hurdle": pass_carver_hurdle,
        "survive_psr_ge_95_m1": survive_psr_95,
        "survive_dsr_ge_95_m10": survive_dsr_10,
        "survive_dsr_ge_95_m45": survive_dsr_45,
        "survive_dsr_ge_95_m100": survive_dsr_100,
        "top_10_survivors": top_survivors[:10],
    }


# ---------------------------------------------------------------------------
# P0-5 (E073 + E091): Live Pre-Freeze PREREG, Provenance & Catalog Hygiene Audit
# ---------------------------------------------------------------------------

def audit_repo_hygiene_and_catalog(catalog_path: Path | None = None) -> dict[str, Any]:
    """Audit frozen PREREG sha256s, provenance JSONs, STATUS.md date drift, and 100-enhancement doc."""
    # 1. PREREG sha256 verification across experiments/
    prereg_checked = 0
    prereg_valid = 0
    prereg_mismatches: list[str] = []
    for sha_file in sorted((REPO_ROOT / "experiments").rglob("PREREG.sha256")):
        md_file = sha_file.with_suffix(".md")
        if not md_file.exists():
            continue
        prereg_checked += 1
        actual = hashlib.sha256(md_file.read_bytes()).hexdigest()
        expected = sha_file.read_text(encoding="utf-8").strip().split()[0]
        if actual == expected:
            prereg_valid += 1
        else:
            prereg_mismatches.append(str(md_file.relative_to(REPO_ROOT)))

    # 2. Provenance JSON health
    prov_dir = REPO_ROOT / "docs" / "provenance"
    prov_total = 0
    prov_valid = 0
    for fp in sorted(prov_dir.glob("*.json")):
        prov_total += 1
        try:
            json.loads(fp.read_text(encoding="utf-8"))
            prov_valid += 1
        except json.JSONDecodeError:
            pass

    # 3. STATUS.md header vs body date drift detector
    status_path = REPO_ROOT / "docs" / "STATUS.md"
    status_header_date = None
    status_max_body_date = None
    status_drift_detected = False
    if status_path.exists():
        txt = status_path.read_text(encoding="utf-8")
        m_hdr = re.search(r"Last rewrite:\s*(\d{4}-\d{2}-\d{2})", txt)
        if m_hdr:
            status_header_date = m_hdr.group(1)
        dates = re.findall(r"\b(202[56]-\d{2}-\d{2})\b", txt)
        if dates:
            status_max_body_date = max(dates)
        if status_header_date and status_max_body_date and status_max_body_date > status_header_date:
            status_drift_detected = True

    # 4. 100-Enhancement Catalog structural check (if written)
    cat_file = catalog_path or (REPO_ROOT / "docs" / "reviews" / "enhancements_100_all_axes_20261207.md")
    catalog_summary: dict[str, Any] = {"present": cat_file.exists()}
    if cat_file.exists():
        ctext = cat_file.read_text(encoding="utf-8")
        ids = re.findall(r"^\|\s*\*\*(E\d{3})\*\*\s*\|", ctext, flags=re.MULTILINE)
        axes = re.findall(r"^## Axis (\d+):", ctext, flags=re.MULTILINE)
        priorities = Counter(re.findall(r"\|\s*(P[012])\s*\|", ctext))
        catalog_summary.update({
            "total_items": len(ids),
            "unique_ids": len(set(ids)),
            "first_id": ids[0] if ids else None,
            "last_id": ids[-1] if ids else None,
            "axes_count": len(axes),
            "priority_counts": dict(sorted(priorities.items())),
            "exact_100_contiguous": ids == [f"E{i:03d}" for i in range(1, 101)],
        })

    return {
        "prereg_sha256_checked": prereg_checked,
        "prereg_sha256_valid": prereg_valid,
        "prereg_mismatches": prereg_mismatches,
        "provenance_json_total": prov_total,
        "provenance_json_valid": prov_valid,
        "status_md_header_date": status_header_date,
        "status_md_max_body_date": status_max_body_date,
        "status_md_drift_detected": status_drift_detected,
        "catalog_check": catalog_summary,
    }


def run_all_p0_benchmarks() -> dict[str, Any]:
    return {
        "p0_1_downside_only_vol_throttle": test_downside_only_vol_throttle(),
        "p0_2_drift_band_rebalancing": test_drift_band_rebalancing(),
        "p0_3_five_venue_stress_dislocations": test_five_venue_stress_dislocations(),
        "p0_4_dsr_and_carver_gate_cells": test_dsr_and_carver_gate_cells(),
        "p0_5_repo_hygiene_and_catalog": audit_repo_hygiene_and_catalog(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P0 enhancement benchmarks and repo hygiene audit.")
    parser.add_argument("--json", action="store_true", help="Emit full JSON output.")
    args = parser.parse_args()
    rep = run_all_p0_benchmarks()
    if args.json:
        print(json.dumps(rep, indent=2))
        return 0

    print("=== P0-1 (E061): DOWNSIDE-ONLY VOL THROTTLE VS NAIVE MOREIRA-MUIR ===")
    p1 = rep["p0_1_downside_only_vol_throttle"]
    for name, costs in p1["strategies"].items():
        c1, c3 = costs["cost_1x_5.0bp"], costs["cost_3x_15.0bp"]
        print(f"  {name:30s}: 1x Sh={c1['sharpe']:+.3f} (DD {c1['max_dd_pct']}%, geom {c1['geom_ann_pct']:+.1f}%) | "
              f"3x Sh={c3['sharpe']:+.3f} | turn={c1['mean_daily_turnover']}")

    print("\n=== P0-2 (E062): DRIFT-BAND VS CALENDAR BOOTH-FAMA REBALANCING ===")
    p2 = rep["p0_2_drift_band_rebalancing"]
    for name, pol in p2["policies"].items():
        c1, c3 = pol["cost_1x_5.0bp"], pol["cost_3x_15.0bp"]
        print(f"  {name:22s}: events={pol['rebalance_events']:2d} | 1x geom={c1['geom_ann_pct']:+.2f}% (Sh {c1['sharpe']:+.3f}, DD {c1['max_dd_pct']}%) | "
              f"3x geom={c3['geom_ann_pct']:+.2f}%")

    print("\n=== P0-3 (E041): ALL-5-VENUE STRESS DISLOCATION SCANNER (OCT 9-10, 2025, R526 GUARDED) ===")
    p3 = rep["p0_3_five_venue_stress_dislocations"]
    for v, s in p3["venues"].items():
        print(f"  {v:12s} ({s['coins_matched']:2d} coins, {s['unit_mismatches_filtered']} unit-mismatch filtered): "
              f"calm p95={s['calm_p95_bp']:6.2f} bp | "
              f"stress p95={s['stress_p95_bp']:7.2f} bp (max={s['stress_max_bp']:7.2f} bp) | "
              f">=50bp={s['hours_ge_50bp']:3d}h | >=100bp={s['hours_ge_100bp']:3d}h")

    print("\n=== P0-4 (E051+E071): CARVER 1/3 + PSR/DSR MULTIPLE-TESTING AUDIT (cells.csv) ===")
    p4 = rep["p0_4_dsr_and_carver_gate_cells"]
    print(f"  OOS rows={p4['oos_total_rows']} | with Sharpe+2x={p4['oos_with_sharpe_and_2x_cost']} | "
          f"Carver pass={p4['pass_carver_third_limit']} | Carver+1.52bp@2x={p4['pass_carver_and_152bp_2x_hurdle']} | "
          f"emp_SR_std_ann={p4['empirical_sr_trial_std_annual']}")
    print(f"  Survive >=0.95: PSR(M=1)={p4['survive_psr_ge_95_m1']}, "
          f"DSR(M=10)={p4['survive_dsr_ge_95_m10']}, "
          f"DSR(M=45)={p4['survive_dsr_ge_95_m45']}, "
          f"DSR(M=100)={p4['survive_dsr_ge_95_m100']}")

    print("\n=== P0-5 (E073+E091): REPO HYGIENE & 100-ENHANCEMENT CATALOG AUDIT ===")
    p5 = rep["p0_5_repo_hygiene_and_catalog"]
    print(f"  PREREG sha256 valid: {p5['prereg_sha256_valid']}/{p5['prereg_sha256_checked']} | "
          f"Provenance JSONs valid: {p5['provenance_json_valid']}/{p5['provenance_json_total']} | "
          f"STATUS.md drift: {p5['status_md_drift_detected']} ({p5['status_md_header_date']} vs {p5['status_md_max_body_date']})")
    print(f"  Catalog check: {p5['catalog_check']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
