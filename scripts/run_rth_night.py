"""R548 rth_night_v1 (method M572): a 0-trial MECHANISM measurement of overnight relative reversion in
trade.xyz's US-stock perps, from the 16:00 New York cash close to the next full session's 09:00 and 11:00.

This is not a trading lane. It computes no P&L, costs, funding, spread, Sharpe, equity curve or trading verdict,
and it makes no claim that any measured reversion is capturable. Funding files are hashed as provenance-only
inputs and are never read into a calculation.

Frozen rules: experiments/rth_night_v1/PREREG.md. Data (read only): data/rth_night/.
Window: P dates 2026-10-26 .. 2026-11-27 inclusive, mornings only. 2026-11-30 .. 2026-12-04 are already
inspected and excluded. 2026-11-27 is an actual NYSE early close and is excluded. NYSE holidays come from
lab.sessions.NYSEHolidays.

Nights: P is a Monday-Thursday full session; D is the next full session and must be Tuesday-Friday. R is the
16:00 P price, S the 09:00 D price, X the 11:00 D price. price_at(coin, day, hhmm ET) is the close of the last
volume-positive hourly candle whose OPEN is in [target-3h, target-1h], with America/New_York DST.

W = 1e4 ln(S/R), R = 1e4 ln(X/S). Each night's median W is over at least 10 priced eligible controls. For each
priced treated/control name relW = W - median; |relW| >= 50 bp selects the name, side = -sign(relW), and
reversion = side * R. Per night: mean reversion of selected treated vs selected controls, and
differential = treated - control. Raw R by group, hit rate sign(R) = -sign(relW), counts, per-name blocks and
chronological halves are reported. No funding, cost or net return is computed.

Outputs (only when explicitly run without --selftest): experiments/rth_night_v1/results/trades.csv, nights.csv
and summary.json. Any trading lane needs a NEW registry id and an explicit cost model.

usage: .venv/bin/python -B scripts/run_rth_night.py --selftest   # synthetic fixtures under /tmp only
       .venv/bin/python scripts/run_rth_night.py                 # frozen real-data run (not run in this lane)
"""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
import tempfile
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab.sessions import NYSEHolidays  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
import xyzwknd_rule as r462  # noqa: E402  (R462's frozen price_at and New York clock)

LANE = ROOT / "experiments" / "rth_night_v1"
DATA = ROOT / "data" / "rth_night"
RESULTS = LANE / "results"
UNIVERSE = ROOT / "experiments" / "xyzwknd_v1" / "universe.csv"
EVENTS = ROOT / "experiments" / "earnperp_v1" / "events.csv"
REGISTRY = "R548"
METHOD = "M572"
TREATED = ["URNM", "DKNG", "BIRD", "BX", "ZM", "EBAY", "BB", "BOT", "SHAZ", "NCLD", "ICE"]
CONTROL_N = 76
WINDOW_START = date(2026, 10, 26)
WINDOW_END = date(2026, 11, 27)
SEEN_EXCLUDED = tuple(date(2026, 11, 30) + timedelta(days=i) for i in range(5))  # 2026-11-30 .. 2026-12-04
SEEN_SET = set(SEEN_EXCLUDED)
EARLY_CLOSE = {date(2026, 11, 27)}   # actual NYSE early close; 2026-11-27 is not a full session
MIN_PRICED_CONTROLS = 10
THRESHOLD_BP = 50.0
NW_LAG = 5
HOUR_MS = 3_600_000
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731

_HOL = set(NYSEHolidays().holidays(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-12-31")).date)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def relpath(path):
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


def trading_day(d):
    return d.weekday() < 5 and d not in _HOL


def full_session(d):
    """A regular NYSE session: weekday, not a lab.sessions.NYSEHolidays holiday, not an actual early close."""
    return trading_day(d) and d not in EARLY_CLOSE


def next_full_session(d):
    d = d + timedelta(days=1)
    while not full_session(d):
        d += timedelta(days=1)
    return d


def ms(d, t):
    return int(datetime.combine(d, t, tzinfo=r462.NY).timestamp() * 1000)


def night_info(p, d):
    return {"night": p.isoformat(), "P": p, "D": d,
            "R": ms(p, dtime(16, 0)), "S": ms(d, dtime(9, 0)), "X": ms(d, dtime(11, 0))}


def build_calendar(first=WINDOW_START, last=WINDOW_END):
    """Eligible P->D nights with P in [first, last], plus exact skip counts."""
    counts = {"p_mon_thu_in_window": 0, "skipped_p_holiday": 0, "skipped_p_early_close": 0,
              "skipped_d_not_tue_fri": 0, "skipped_d_outside_window_or_seen": 0, "nights_eligible": 0}
    out = []
    d = first
    while d <= last:
        if d.weekday() <= 3:  # Monday-Thursday P candidates only
            counts["p_mon_thu_in_window"] += 1
            if d in _HOL:
                counts["skipped_p_holiday"] += 1
            elif d in EARLY_CLOSE:
                counts["skipped_p_early_close"] += 1
            else:
                D = next_full_session(d)
                if D.weekday() not in (1, 2, 3, 4):  # Tuesday-Friday D only
                    counts["skipped_d_not_tue_fri"] += 1
                elif D > last or D in SEEN_SET:
                    counts["skipped_d_outside_window_or_seen"] += 1
                else:
                    out.append(night_info(d, D))
        d += timedelta(days=1)
    counts["nights_eligible"] = len(out)
    return out, counts


def load_universe(path=UNIVERSE, expected_n=CONTROL_N):
    """Control coin and event ticker. PURRDAT trades as PURRDAT but files as PURR (us_ticker)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if expected_n is not None and len(rows) != expected_n:
        raise prereg.PreregError(f"{path}: expected {expected_n} controls, found {len(rows)}")
    return [{"coin": r["coin"], "ticker": (r.get("us_ticker") or r["coin"])} for r in rows]


def load_events(path=EVENTS):
    """(ticker, filing_date) of earnings 8-Ks (form 8-K, item 2.02) that exclude a name-night."""
    out = set()
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            items = {x.strip() for x in (r.get("items") or "").split(",")}
            if r.get("form") == "8-K" and "2.02" in items:
                out.add((r["ticker"], r["filing_date"]))
    return out


def earnings_on(ticker, p, d, events):
    """'P', 'D' or None when an earnings 8-K filing_date falls on P or D."""
    if (ticker, p.isoformat()) in events:
        return "P"
    if (ticker, d.isoformat()) in events:
        return "D"
    return None


def load_candles(path):
    """Candles (t,T,o,h,l,c,v,n) -> (open_ms, close, volume), ascending open time."""
    df = pd.read_csv(path).sort_values("t")
    return (df["t"].to_numpy(np.int64), df["c"].to_numpy(float), df["v"].to_numpy(float))


def price_at_arrays(t_open, close, volume, day, hhmm):
    """R462 price_at after keeping only volume-positive candles: last close opening in [target-3h, target-1h]."""
    target = ms(day, dtime(hhmm // 100, hhmm % 100))
    keep = np.isfinite(volume) & (volume > 0)
    return r462.price_at(t_open[keep], close[keep], int(target))


def price_at(series, day, hhmm):
    return price_at_arrays(series[0], series[1], series[2], day, hhmm)


def log_bp(a, b):
    return 1e4 * math.log(a / b) if a > 0 and b > 0 else math.nan


def measure(data_dir, nights, controls, treated, events):
    """Selected name-night rows and per-night group means. No funding, cost or net is computed."""
    series = {}
    for rec in controls + treated:
        series[rec["coin"]] = load_candles(data_dir / "candles" / f"{rec['coin']}.csv")
    trades, night_rows, excluded = [], [], []
    counts = {"earnings_excluded_treated": 0, "earnings_excluded_control": 0,
              "missing_price_treated": 0, "missing_price_control": 0,
              "nights_with_median": 0, "nights_dropped_lt10_priced_controls": 0,
              "nights_with_selected_treated": 0, "nights_with_selected_control": 0,
              "nights_with_both_groups": 0}
    missing_by_coin = {r["coin"]: 0 for r in controls + treated}
    priced_controls_per_night = []

    for w in nights:
        p_iso, d_iso = w["P"].isoformat(), w["D"].isoformat()
        eligible = {"treated": {}, "control": {}}
        for group, names in (("treated", treated), ("control", controls)):
            for rec in names:
                coin, ticker = rec["coin"], rec["ticker"]
                on = earnings_on(ticker, w["P"], w["D"], events)
                if on is not None:
                    excluded.append({"night": p_iso, "coin": coin, "group": group, "ticker": ticker,
                                     "matched": on, "filing_date": p_iso if on == "P" else d_iso})
                    counts[f"earnings_excluded_{group}"] += 1
                    continue
                s = series[coin]
                p_r, p_s, p_x = price_at(s, w["P"], 1600), price_at(s, w["D"], 900), price_at(s, w["D"], 1100)
                if not (math.isfinite(p_r) and math.isfinite(p_s) and math.isfinite(p_x)
                        and p_r > 0 and p_s > 0 and p_x > 0):
                    counts[f"missing_price_{group}"] += 1
                    missing_by_coin[coin] = missing_by_coin.get(coin, 0) + 1
                    continue
                eligible[group][coin] = {"W": log_bp(p_s, p_r), "R": log_bp(p_x, p_s)}
        n_controls = len(eligible["control"])
        priced_controls_per_night.append(n_controls)
        if n_controls < MIN_PRICED_CONTROLS:
            counts["nights_dropped_lt10_priced_controls"] += 1
            continue
        median_w = float(np.median([x["W"] for x in eligible["control"].values()]))
        counts["nights_with_median"] += 1
        selected = {"treated": [], "control": []}
        for group in ("treated", "control"):
            for coin, x in eligible[group].items():
                rel_w = x["W"] - median_w
                if abs(rel_w) >= THRESHOLD_BP:
                    side = -1 if rel_w > 0 else 1
                    selected[group].append({"night": p_iso, "coin": coin, "group": group,
                                            "W": x["W"], "R": x["R"], "relW": rel_w, "side": side,
                                            "reversion": side * x["R"]})
        trades.extend(selected["treated"])
        trades.extend(selected["control"])
        t_rows, c_rows = selected["treated"], selected["control"]
        t_mean = _mean([r["reversion"] for r in t_rows])
        c_mean = _mean([r["reversion"] for r in c_rows])
        if t_rows:
            counts["nights_with_selected_treated"] += 1
        if c_rows:
            counts["nights_with_selected_control"] += 1
        if t_rows and c_rows:
            counts["nights_with_both_groups"] += 1
        night_rows.append({"night": p_iso, "n_treated": len(t_rows), "n_control": len(c_rows),
                           "treated_mean": t_mean, "control_mean": c_mean,
                           "differential": (t_mean - c_mean) if t_mean is not None and c_mean is not None else None})
    trades.sort(key=lambda r: (r["night"], r["group"], r["coin"]))
    counts["priced_controls_per_night_min"] = min(priced_controls_per_night) if priced_controls_per_night else None
    counts["priced_controls_per_night_median"] = _median(priced_controls_per_night)
    counts["priced_controls_per_night_max"] = max(priced_controls_per_night) if priced_controls_per_night else None
    return trades, night_rows, counts, excluded, missing_by_coin


def _finite(values):
    a = np.asarray(list(values), dtype=float)
    return a[np.isfinite(a)]


def _mean(values):
    a = _finite(values)
    return float(a.mean()) if a.size else None


def _median(values):
    a = _finite(values)
    return float(np.median(a)) if a.size else None


def _sd(values):
    a = _finite(values)
    return float(a.std(ddof=1)) if a.size >= 2 else None


def _hit_rate(rows):
    """Fraction with sign(R) = -sign(relW) = side; a zero R is not a hit."""
    if not rows:
        return None
    return float(np.mean([1.0 if np.sign(r["R"]) == r["side"] else 0.0 for r in rows]))


def group_block(rows):
    return {"n": len(rows),
            "mean_R": _mean([r["R"] for r in rows]),
            "sd_R": _sd([r["R"] for r in rows]),
            "mean_reversion": _mean([r["reversion"] for r in rows]),
            "sd_reversion": _sd([r["reversion"] for r in rows]),
            "hit_rate": _hit_rate(rows)}


def half_block(night_rows, trades):
    nights = {n["night"] for n in night_rows}
    tr = [r for r in trades if r["group"] == "treated" and r["night"] in nights]
    ct = [r for r in trades if r["group"] == "control" and r["night"] in nights]
    diffs = [n["differential"] for n in night_rows if n["differential"] is not None]
    return {"n_nights": len(night_rows), "n_nights_with_both_groups": len(diffs),
            "treated_mean_reversion": _mean([r["reversion"] for r in tr]),
            "control_mean_reversion": _mean([r["reversion"] for r in ct]),
            "mean_differential": _mean(diffs),
            "treated_mean_R": _mean([r["R"] for r in tr]),
            "control_mean_R": _mean([r["R"] for r in ct]),
            "treated_hit_rate": _hit_rate(tr), "control_hit_rate": _hit_rate(ct)}


def data_hashes(data_dir, coins, universe_path, events_path):
    """sha256 of manifest, universe, events and every direct candle/funding CSV (funding is provenance only)."""
    paths = [data_dir / "manifest.json", Path(universe_path), Path(events_path)]
    for coin in coins:
        paths += [data_dir / "candles" / f"{coin}.csv", data_dir / "funding" / f"{coin}.csv"]
    return {relpath(p): sha256_file(p) for p in paths if Path(p).exists()}


def build_summary(trades, night_rows, cal_counts, counts, excluded, missing_by_coin, hashes, controls, treated):
    treated_rows = [r for r in trades if r["group"] == "treated"]
    control_rows = [r for r in trades if r["group"] == "control"]
    diff = np.array([n["differential"] if n["differential"] is not None else math.nan for n in night_rows], dtype=float)
    nw_n, nw_mean, nw_t = newey_west_t(diff, NW_LAG)
    per_name = {}
    for rec in treated + controls:
        rows = [r for r in trades if r["coin"] == rec["coin"]]
        per_name[rec["coin"]] = {"group": "treated" if rec in treated else "control",
                                 "ticker": rec["ticker"], **group_block(rows)}
    n = len(night_rows)
    mid = n - n // 2  # first chronological half gets the extra night when n is odd
    all_counts = dict(cal_counts)
    all_counts.update(counts)
    all_counts.update({
        "nights_used": n,
        "selected_treated_name_nights": len(treated_rows),
        "selected_control_name_nights": len(control_rows),
        "selected_name_nights_total": len(trades),
    })
    groups = {"treated": group_block(treated_rows), "control": group_block(control_rows)}
    diff_mean = _mean([n["differential"] for n in night_rows if n["differential"] is not None])
    mechanism = {
        "rule": ("treated mean reversion > 0 AND differential mean > 0 "
                 "AND treated hit rate > control hit rate"),
        "treated_mean_reversion": groups["treated"]["mean_reversion"],
        "control_mean_reversion": groups["control"]["mean_reversion"],
        "differential_mean": diff_mean,
        "treated_hit_rate": groups["treated"]["hit_rate"],
        "control_hit_rate": groups["control"]["hit_rate"],
    }
    ok = all(mechanism[k] is not None for k in
             ("treated_mean_reversion", "differential_mean", "treated_hit_rate", "control_hit_rate"))
    ok = bool(ok and mechanism["treated_mean_reversion"] > 0 and mechanism["differential_mean"] > 0
              and mechanism["treated_hit_rate"] > mechanism["control_hit_rate"])
    mechanism["outcome"] = "DATA_PASS" if ok else "NULL"
    return {
        "lane": "rth_night_v1", "registry_id": REGISTRY, "method": METHOD,
        "trials": 0, "mode": "mechanism-only",
        "question": ("After a Mon-Thu regular session, does a name's overnight move relative to the control median "
                     "revert by 11:00 the next full session?"),
        "window": {"start": WINDOW_START.isoformat(), "end": WINDOW_END.isoformat(), "mornings_only": True,
                   "P": "Monday-Thursday full session, price R at 16:00 ET",
                   "D": "next full session, Tuesday-Friday, prices S at 09:00 ET and X at 11:00 ET",
                   "seen_excluded": [d.isoformat() for d in SEEN_EXCLUDED],
                   "early_close_excluded": sorted(d.isoformat() for d in EARLY_CLOSE)},
        "calendar": {"holidays": "lab.sessions.NYSEHolidays", "early_close": sorted(d.isoformat() for d in EARLY_CLOSE),
                     "p_weekdays": "Mon-Thu", "d_weekdays": "Tue-Fri", "full_session": "weekday, not NYSE holiday, not early close"},
        "rule": {"min_priced_controls": MIN_PRICED_CONTROLS, "threshold_bp": THRESHOLD_BP,
                 "side": "-sign(relW)", "reversion": "side * R", "nw_lag": NW_LAG,
                 "hit": "sign(R) == -sign(relW)", "halves": "median-eligible nights chronological; first ceil(n/2) vs rest"},
        "counts": all_counts,
        "groups": groups,
        "differential": {"n_nights": int(nw_n), "mean": nw_mean, "sd": _sd(diff),
                         "newey_west_lag5": {"n": int(nw_n), "mean": nw_mean, "t": nw_t}},
        "mechanism": mechanism,
        "per_name": per_name,
        "halves": {"first": half_block(night_rows[:mid], trades),
                   "second": half_block(night_rows[mid:], trades)},
        "exclusions": {"seen_dates": [d.isoformat() for d in SEEN_EXCLUDED],
                       "early_close": sorted(d.isoformat() for d in EARLY_CLOSE),
                       "calendar_skips": dict(cal_counts),
                       "earnings_name_nights": excluded,
                       "missing_price_by_coin": {k: v for k, v in missing_by_coin.items() if v},
                       "nights_dropped_lt10_priced_controls": counts["nights_dropped_lt10_priced_controls"]},
        "data_hashes": hashes,
        "notes": [
            "0-trial mechanism measurement; no P&L, costs, funding, spread, Sharpe or trading verdict.",
            "Funding CSVs are hashed as provenance-only inputs and are never used in a calculation.",
            "Raw R is the 09:00->11:00 D return before any cost; reversion is side * R, not a net return.",
            "Any trading lane needs a new registry id and an explicit cost model.",
        ],
    }


def _clean(obj):
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        obj = float(obj)
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    return obj


TRADE_COLS = ["night", "coin", "group", "W", "R", "relW", "side", "reversion"]
NIGHT_COLS = ["night", "n_treated", "n_control", "treated_mean", "control_mean", "differential"]


def write_outputs(trades, night_rows, summary, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "trades.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TRADE_COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in trades:
            w.writerow({k: r[k] for k in TRADE_COLS})
    with open(out_dir / "nights.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=NIGHT_COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in night_rows:
            w.writerow({k: r[k] for k in NIGHT_COLS})
    (out_dir / "summary.json").write_text(json.dumps(_clean(summary), indent=1, allow_nan=False) + "\n")


def frozen_inputs(prereg_path, root=ROOT):
    """Verify every '<sha256> <relative path>' line in the PREREG ```inputs block (R462's format)."""
    block = re.search(r"```inputs\n(.*?)```", Path(prereg_path).read_text(), re.S).group(1)
    rows = [ln.split() for ln in block.strip().splitlines() if ln.strip()]
    for want, rel in rows:
        got = sha256_file(Path(root) / rel)
        if got != want:
            raise prereg.PreregError(f"{rel}: sha256 {got} != frozen {want}")
    return rows


def verify_manifest_files(data_dir):
    man = json.loads((Path(data_dir) / "manifest.json").read_text())
    for rel, rec in man.get("files", {}).items():
        p = Path(data_dir) / rel
        if not p.exists():
            raise prereg.PreregError(f"{p}: listed in manifest but missing")
        got = sha256_file(p)
        if got != rec["sha256"]:
            raise prereg.PreregError(f"{p}: sha256 {got} != manifest {rec['sha256']}")
    return len(man.get("files", {}))


def run_measurement(data_dir=DATA, out_dir=RESULTS, do_verify=True, universe_path=UNIVERSE, events_path=EVENTS,
                    controls=None, treated=None, nights_override=None, first=WINDOW_START, last=WINDOW_END):
    """The frozen run. Selftest passes synthetic dirs, do_verify=False, explicit names and a night override."""
    if do_verify:
        digest = prereg.verify(LANE / "PREREG.md")
        inputs = frozen_inputs(LANE / "PREREG.md")
        n_files = verify_manifest_files(data_dir)
        log(f"PREREG verified {digest[:12]}; {len(inputs)} frozen inputs match; {n_files} manifest files match")
    if controls is None:
        controls = load_universe(universe_path)
    if treated is None:
        treated = [{"coin": c, "ticker": c} for c in TREATED]
    nights, cal_counts = build_calendar(first, last)
    if nights_override is not None:
        nights = nights_override
        cal_counts = {"override": True, "nights_eligible": len(nights)}
    events = load_events(events_path)
    trades, night_rows, counts, excluded, missing_by_coin = measure(
        Path(data_dir), nights, controls, treated, events)
    coins = [r["coin"] for r in controls + treated]
    hashes = data_hashes(Path(data_dir), coins, universe_path, events_path)
    summary = build_summary(trades, night_rows, cal_counts, counts, excluded, missing_by_coin, hashes,
                            controls, treated)
    write_outputs(trades, night_rows, summary, out_dir)
    return summary


# --------------------------------------------------------------------------- synthetic selftest ( /tmp only )
def _write_csv(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def _add_bars(bars, w, W, R):
    """One volume-positive hourly bar at target-1h for each of R, S, X, with exact W and R in bp."""
    r = 100.0
    s = r * math.exp(W / 1e4)
    x = s * math.exp(R / 1e4)
    for key, price in (("R", r), ("S", s), ("X", x)):
        t = w[key] - HOUR_MS
        bars.append([t, t + HOUR_MS - 1, price, price, price, price, 10.0, 1])


def _fixture(root, nights):
    """12 controls with W = +/-100 bp around a zero median, and treated AAA/BBB/EEE.

    Night 1: EEE has an earnings 8-K on P and is excluded; AAA (+100 bp W, -40 bp R) and BBB (-60 bp W,
    +25 bp R) are selected. Night 2: identical, EEE included. Night 3: only 9 priced controls, so the night
    is dropped for lack of a 10-control median.
    """
    controls = [{"coin": f"C{i:02d}", "ticker": f"C{i:02d}"} for i in range(12)]
    treated = [{"coin": "AAA", "ticker": "AAA"}, {"coin": "BBB", "ticker": "BBB"},
               {"coin": "EEE", "ticker": "EEE"}]
    bars = {r["coin"]: [] for r in controls + treated}
    for idx, w in enumerate(nights):
        for i, rec in enumerate(controls):
            if idx == 2 and i >= 9:
                continue
            _add_bars(bars[rec["coin"]], w, 100.0 if i % 2 == 0 else -100.0, -50.0 if i % 2 == 0 else 50.0)
        if idx < 2:
            _add_bars(bars["AAA"], w, 100.0, -40.0)
            _add_bars(bars["BBB"], w, -60.0, 25.0)
            _add_bars(bars["EEE"], w, 200.0, -100.0)
    data = Path(root) / "data"
    files = {}
    for coin, rows in bars.items():
        rows.sort()
        p = data / "candles" / f"{coin}.csv"
        _write_csv(p, ["t", "T", "o", "h", "l", "c", "v", "n"], rows)
        files[f"candles/{coin}.csv"] = {"sha256": sha256_file(p)}
        fp = data / "funding" / f"{coin}.csv"
        _write_csv(fp, ["time", "rate", "premium"], [[nights[0]["R"], 0.0, 0.0]])
        files[f"funding/{coin}.csv"] = {"sha256": sha256_file(fp)}
    (data / "manifest.json").write_text(json.dumps({"files": files}, indent=1) + "\n")
    universe = Path(root) / "universe.csv"
    _write_csv(universe, ["coin", "us_ticker", "etf", "growth", "fee_scale", "cik", "ipo_424b4"],
               [[r["coin"], r["ticker"], 0, "enabled", 1.0, "", ""] for r in controls])
    events = Path(root) / "events.csv"
    _write_csv(events, ["ticker", "cik", "form", "items", "acceptance_utc", "filing_date", "accession"],
               [["EEE", "0", "8-K", "2.02,9.01", "2026-10-26T20:00:00.000Z",
                 nights[0]["P"].isoformat(), "synthetic-eee"]])
    return data, universe, events, controls, treated


def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _results_snapshot():
    """Names/mtimes under the lane results dir, or None when it does not exist (selftest must not change it)."""
    p = LANE / "results"
    if not p.exists():
        return None
    return sorted((str(x.relative_to(p)), x.stat().st_mtime_ns) for x in p.rglob("*"))


def selftest():
    """Synthetic fixtures under /tmp only. Never opens data/rth_night or writes the lane's results/."""
    tmp = Path(tempfile.mkdtemp(prefix="rth_night_selftest_", dir="/tmp"))
    results_before = _results_snapshot()
    log(f"synthetic fixture: {tmp}")

    # 1) calendar: Mon-Thu P, next full Tue-Fri D, NYSE holiday, actual early close, seen window
    nights, cal = build_calendar()
    p_dates = {n["P"] for n in nights}
    _check(len(nights) == 18, f"expected 18 eligible nights, got {len(nights)}")
    _check(cal["p_mon_thu_in_window"] == 20, "Mon-Thu candidate count wrong")
    _check(cal["skipped_p_holiday"] == 1, "Thanksgiving P skip count wrong")
    _check(cal["skipped_d_not_tue_fri"] == 1, "P=2026-11-25 should roll to Monday 2026-11-30 and be skipped")
    _check(date(2026, 10, 26) in p_dates and date(2026, 11, 24) in p_dates, "expected P dates missing")
    _check(date(2026, 11, 25) not in p_dates, "P=2026-11-25 has no Tue-Fri next full session")
    _check(date(2026, 11, 26) not in p_dates, "Thanksgiving P included")
    _check(date(2026, 11, 27) not in p_dates, "early-close Friday P included")
    _check(date(2026, 11, 26) in _HOL, "lab.sessions.NYSEHolidays did not mark Thanksgiving")
    _check(not full_session(date(2026, 11, 27)), "2026-11-27 early close treated as full session")
    _check(all(n["P"].weekday() <= 3 and n["D"].weekday() in (1, 2, 3, 4) for n in nights), "weekday rule broken")
    _check(all(full_session(n["P"]) and full_session(n["D"]) for n in nights), "non-full session used")
    _check(all(n["D"] not in SEEN_SET for n in nights), "seen date used as D")
    by_p = {n["P"]: n["D"] for n in nights}
    _check(by_p[date(2026, 10, 26)] == date(2026, 10, 27), "Monday->Tuesday night wrong")
    _check(by_p[date(2026, 11, 24)] == date(2026, 11, 25), "Tuesday->Wednesday night wrong")
    _check(all(WINDOW_START <= n["P"] <= WINDOW_END and n["D"] <= WINDOW_END for n in nights),
           "night outside window")
    log(f"calendar ok: {len(nights)} nights, skips {cal}")

    # 2) price_at: volume-positive filter, [target-3h, target-1h] inclusive, staleness, DST
    target = 100 * HOUR_MS
    t = np.array([target - 4 * HOUR_MS, target - 3 * HOUR_MS, target - 2 * HOUR_MS,
                  target - HOUR_MS, target], dtype=np.int64)
    c = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    v = np.ones(5)
    _check(r462.price_at(t[v > 0], c[v > 0], target) == 4.0, "price_at window/last-close rule failed")
    # direct array checks on a synthetic New York target
    day = date(2026, 11, 24)
    tgt = ms(day, dtime(16, 0))
    tt = np.array([tgt - 4 * HOUR_MS, tgt - 3 * HOUR_MS, tgt - 2 * HOUR_MS, tgt - HOUR_MS, tgt], dtype=np.int64)
    _check(price_at_arrays(tt, c, np.ones(5), day, 1600) == 4.0, "price_at did not take last open in window")
    _check(price_at_arrays(tt, c, np.array([1.0, 1.0, 0.0, 0.0, 1.0]), day, 1600) == 2.0,
           "price_at did not skip zero-volume candles")
    _check(math.isnan(price_at_arrays(tt, c, np.zeros(5), day, 1600)), "all-zero volume should be missing")
    _check(math.isnan(price_at_arrays(tt, np.array([1.0, 2.0, 3.0, 0.0, 5.0]), np.ones(5), day, 1600)),
           "non-positive last close should be missing")
    summer = datetime.fromtimestamp(ms(date(2026, 7, 15), dtime(9, 0)) / 1000, tz=timezone.utc)
    winter = datetime.fromtimestamp(ms(date(2026, 11, 24), dtime(16, 0)) / 1000, tz=timezone.utc)
    _check((summer.hour, winter.hour) == (13, 21), f"America/New_York DST conversion wrong: {summer} {winter}")
    log("price_at ok: volume filter, inclusive 3h window, staleness, positive close, DST")

    # 3) ticker mapping and earnings P/D matching
    map_u = tmp / "map_universe.csv"
    _write_csv(map_u, ["coin", "us_ticker"], [["PURRDAT", "PURR"]])
    _check(load_universe(map_u, expected_n=1)[0]["ticker"] == "PURR", "us_ticker mapping failed")
    ev = {("PURR", "2026-11-05")}
    _check(earnings_on("PURR", date(2026, 11, 5), date(2026, 11, 6), ev) == "P", "earnings on P not matched")
    _check(earnings_on("PURR", date(2026, 11, 4), date(2026, 11, 5), ev) == "D", "earnings on D not matched")
    _check(earnings_on("PURR", date(2026, 11, 3), date(2026, 11, 4), ev) is None, "false earnings match")
    log("earnings P/D matching and ticker mapping ok")

    # 4) end-to-end synthetic measurement: side/reversion, median, earnings exclusion, <10-control drop, outputs
    fixture_nights = [night_info(date(2026, 10, 26), date(2026, 10, 27)),
                      night_info(date(2026, 10, 27), date(2026, 10, 28)),
                      night_info(date(2026, 10, 28), date(2026, 10, 29))]
    data, universe, events, controls, treated = _fixture(tmp / "fixture", fixture_nights)
    out = tmp / "fixture" / "results"
    summary = run_measurement(data_dir=data, out_dir=out, do_verify=False, universe_path=universe,
                              events_path=events, controls=controls, treated=treated,
                              nights_override=fixture_nights)
    trades = list(csv.DictReader(open(out / "trades.csv")))
    night_rows = list(csv.DictReader(open(out / "nights.csv")))
    _check(len(night_rows) == 2, f"expected 2 median-eligible nights, got {len(night_rows)}")
    _check(summary["counts"]["nights_dropped_lt10_priced_controls"] == 1, "<10-control night not dropped")
    _check(len(trades) == 29, f"expected 29 selected name-nights (14 + 15), got {len(trades)}")
    n1 = next(r for r in night_rows if r["night"] == "2026-10-26")
    _check((n1["n_treated"], n1["n_control"]) == ("2", "12"), f"night 1 selection counts wrong: {n1}")
    _check(math.isclose(float(n1["treated_mean"]), 32.5, abs_tol=1e-9), "treated mean reversion wrong")
    _check(math.isclose(float(n1["control_mean"]), 50.0, abs_tol=1e-9), "control mean reversion wrong")
    _check(math.isclose(float(n1["differential"]), -17.5, abs_tol=1e-9), "differential wrong")
    aaa = next(r for r in trades if r["night"] == "2026-10-26" and r["coin"] == "AAA")
    _check(math.isclose(float(aaa["W"]), 100.0, abs_tol=1e-9), "W wrong")
    _check(math.isclose(float(aaa["R"]), -40.0, abs_tol=1e-9), "R wrong")
    _check(math.isclose(float(aaa["relW"]), 100.0, abs_tol=1e-9), "relW wrong")
    _check(aaa["side"] == "-1" and math.isclose(float(aaa["reversion"]), 40.0, abs_tol=1e-9),
           "side/reversion wrong for positive relW")
    c00 = next(r for r in trades if r["night"] == "2026-10-26" and r["coin"] == "C00")
    c01 = next(r for r in trades if r["night"] == "2026-10-26" and r["coin"] == "C01")
    _check(c00["side"] == "-1" and math.isclose(float(c00["reversion"]), 50.0, abs_tol=1e-9),
           "control +W side/reversion wrong")
    _check(c01["side"] == "1" and math.isclose(float(c01["reversion"]), 50.0, abs_tol=1e-9),
           "control -W side/reversion wrong")
    _check(not any(r["coin"] == "EEE" and r["night"] == "2026-10-26" for r in trades),
           "EEE earnings name-night was not excluded")
    _check(any(r["coin"] == "EEE" and r["night"] == "2026-10-27" for r in trades),
           "EEE should be eligible on night 2")
    _check(summary["exclusions"]["earnings_name_nights"] == [
        {"night": "2026-10-26", "coin": "EEE", "group": "treated", "ticker": "EEE",
         "matched": "P", "filing_date": "2026-10-26"}], "earnings exclusion record wrong")
    _check(summary["groups"]["treated"]["hit_rate"] == 1.0, "treated hit rate wrong")
    _check(summary["groups"]["control"]["hit_rate"] == 1.0, "control hit rate wrong")
    _check(math.isclose(summary["groups"]["treated"]["mean_R"], -26.0, abs_tol=1e-9), "treated raw R mean wrong")
    _check(math.isclose(summary["groups"]["control"]["mean_R"], 0.0, abs_tol=1e-9), "control raw R mean wrong")
    _check(summary["per_name"]["AAA"]["n"] == 2, "per-name AAA count wrong")
    _check(math.isclose(summary["per_name"]["AAA"]["mean_reversion"], 40.0, abs_tol=1e-9),
           "per-name AAA reversion wrong")
    _check(summary["halves"]["first"]["n_nights"] == 1 and summary["halves"]["second"]["n_nights"] == 1,
           "chronological halves wrong")
    _check(summary["differential"]["newey_west_lag5"]["n"] == 2, "NW n wrong")
    _check(math.isclose(summary["differential"]["newey_west_lag5"]["mean"], -6.25, abs_tol=1e-9),
           "NW mean wrong")
    _check(len(summary["data_hashes"]) == 33, f"expected 33 data hashes, got {len(summary['data_hashes'])}")
    _check((out / "summary.json").exists(), "summary.json not written")
    _check(_results_snapshot() == results_before, "selftest modified the lane results directory")
    log("synthetic measurement ok: median, 50 bp selection, side/reversion, earnings exclusion, outputs")

    log("SELFTEST PASS (synthetic fixtures only; no real data read)")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="run synthetic fixtures under /tmp only; no real data")
    ap.add_argument("--data", default=str(DATA), help=argparse.SUPPRESS)
    ap.add_argument("--out", default=str(RESULTS), help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.selftest:
        try:
            selftest()
        except Exception as e:  # noqa: BLE001 - selftest must report failure plainly
            log(f"SELFTEST FAIL: {type(e).__name__}: {e}")
            raise
        return 0
    summary = run_measurement(data_dir=Path(a.data), out_dir=Path(a.out))
    log(f"{REGISTRY} mechanism measurement: {summary['counts']['nights_used']} nights, "
        f"{summary['counts']['selected_name_nights_total']} selected name-nights, "
        f"differential {summary['differential']['mean']} bp, "
        f"NW t {summary['differential']['newey_west_lag5']['t']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())