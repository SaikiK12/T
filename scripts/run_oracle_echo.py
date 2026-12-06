"""R547 oracle_echo_v1 (method M571): a 0-trial MECHANISM measurement of the weekend relationship between
trade.xyz's US-stock perps and OKX's X-Perp mark / index prices.

This is not a trading lane. It computes no P&L, costs, funding, Sharpe or trading verdict, and it makes no claim
that any difference is capturable. It only asks whether a weekend gap between xyz and OKX's mark exists on Sunday
evening and whether it narrows by Monday 10:00 New York.

Frozen rules: experiments/oracle_echo_v1/PREREG.md. Data (read only): data/oracle_echo/.
Window: 2026-06-09 .. 2026-11-30 inclusive; 2026-12-01 .. 2026-12-04 are already inspected and excluded.
Weekends: Friday R = 20:00 ET to Monday X2 = 10:00 ET, skipping NYSE holidays, Monday holidays, and the actual
2026 early closes 2026-11-27 and 2026-12-24 (2026-07-02 is NOT an early close). Weekends with any missing required
price for any name are skipped whole.

Prices:
- xyz: R462 price_at over volume-positive hourly candles: last close with open time in [target-3h, target-1h].
- OKX index and mark: last available hourly close in the same window (volume not required).
Targets: R Friday 20:00, E Sunday 19:00, X1 Sunday 22:00 (after xyz's 20:05 external resume), X2 Monday 10:00 ET.

W_xyz = 1e4 ln(P_E/P_R), likewise W_index and W_mark. Gap_E = 1e4 ln(xyz_E/okx_mark_E), likewise Gap_X1 and
Gap_X2. Convergence = |Gap_E| - |Gap_X2| (positive = narrowing), also |Gap_E| - |Gap_X1|. Per-weekend W ratios
(W_index/W_xyz, W_mark/W_xyz) are descriptive diagnostics only, never hedge ratios.

Primary mechanism screen (pooled name-weekends): median |Gap_E| >= 20 bp AND median convergence > 0 AND at least
60% of name-weekends narrow by X2 -> DATA_PASS, else NULL.

The current OKX index-component weights are a 2026-12-04 snapshot only. No historical weights are used; this
measures the tradable-proxy relationship, not the index formula.

Outputs (only when explicitly run without --selftest): experiments/oracle_echo_v1/results/weekends.csv and
summary.json. Any trading lane needs a NEW registry id, forward component recording and a cost model.

usage: .venv/bin/python scripts/run_oracle_echo.py --selftest     # synthetic fixtures under /tmp only
       .venv/bin/python scripts/run_oracle_echo.py                # frozen real-data run (not run in this lane)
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
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab.sessions import NYSEHolidays  # noqa: E402
import xyzwknd_rule as r462  # noqa: E402  (R462's frozen price_at)

LANE = ROOT / "experiments" / "oracle_echo_v1"
DATA = ROOT / "data" / "oracle_echo"
RESULTS = LANE / "results"
REGISTRY = "R547"
METHOD = "M571"
COINS = ("AAPL", "NVDA", "TSLA", "AMZN")
WINDOW_START = date(2026, 6, 9)
WINDOW_END = date(2026, 11, 30)
EXCLUDED_DATES = ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04")
EARLY_CLOSE = {date(2026, 11, 27), date(2026, 12, 24)}   # actual 2026 early closes; 2026-07-02 is not one
TARGETS = ("R", "E", "X1", "X2")
MIN_MEDIAN_ABS_GAP_E_BP = 20.0
MIN_FRACTION_NARROW_X2 = 0.60
HOUR_MS = 3_600_000
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731

_HOL = set(NYSEHolidays().holidays(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-12-31")).date)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def trading_day(d):
    return d.weekday() < 5 and d not in _HOL


def ms(d, t):
    return int(datetime.combine(d, t, tzinfo=r462.NY).timestamp() * 1000)


def skip_reason(friday):
    """Why the Friday-Monday weekend is excluded, or None when it is a plain weekend."""
    if friday.weekday() != 4:
        return "not_friday"
    if friday in _HOL:
        return "friday_holiday"
    if friday in EARLY_CLOSE:
        return "friday_early_close"
    monday = friday + timedelta(days=3)
    if monday in _HOL or monday.weekday() >= 5:
        return "monday_holiday"
    return None


def weekend_info(friday):
    """Instants of one eligible weekend (New York times), or None."""
    if skip_reason(friday) is not None:
        return None
    sunday = friday + timedelta(days=2)
    monday = friday + timedelta(days=3)
    return {"weekend": friday.isoformat(), "friday": friday,
            "R": ms(friday, dtime(20, 0)), "E": ms(sunday, dtime(19, 0)),
            "X1": ms(sunday, dtime(22, 0)), "X2": ms(monday, dtime(10, 0))}


def build_calendar(first=WINDOW_START, last=WINDOW_END):
    """All eligible weekends whose Friday is in [first, last], plus skip counts."""
    counts = {"fridays_in_window": 0, "weekends_eligible": 0, "skipped_friday_holiday": 0,
              "skipped_friday_early_close": 0, "skipped_monday_holiday": 0, "skipped_not_friday": 0}
    out = []
    d = first + timedelta(days=(4 - first.weekday()) % 7)
    while d <= last:
        counts["fridays_in_window"] += 1
        reason = skip_reason(d)
        if reason is None:
            out.append(weekend_info(d))
        else:
            counts[f"skipped_{reason}"] = counts.get(f"skipped_{reason}", 0) + 1
        d += timedelta(days=7)
    counts["weekends_eligible"] = len(out)
    return out, counts


def load_xyz(path):
    """xyz candles (t,T,o,h,l,c,v,n) -> (open_ms, close, volume), ascending open time."""
    df = pd.read_csv(path).sort_values("t")
    return (df["t"].to_numpy(np.int64), df["c"].to_numpy(float), df["v"].to_numpy(float))


def load_okx(path):
    """OKX candles (instId,ts,o,h,l,c) -> (open_ms, close), ascending open time."""
    df = pd.read_csv(path).sort_values("ts")
    return df["ts"].to_numpy(np.int64), df["c"].to_numpy(float)


def xyz_price_at(t_open, close, volume, target):
    """R462 price_at on volume-positive xyz candles only: last close opening in [target-3h, target-1h]."""
    keep = np.isfinite(volume) & (volume > 0)
    return r462.price_at(t_open[keep], close[keep], int(target))


def okx_price_at(t_open, close, target):
    """R462 price_at without a volume filter: last available OKX close in [target-3h, target-1h]."""
    return r462.price_at(t_open, close, int(target))


def log_bp(a, b):
    return 1e4 * math.log(a / b) if a > 0 and b > 0 else math.nan


def safe_ratio(a, b):
    """a/b for descriptive W diagnostics; NaN when the denominator is zero or either value is not finite."""
    return a / b if math.isfinite(a) and math.isfinite(b) and b != 0 else math.nan


def load_series(data_dir):
    xyz, index, mark = {}, {}, {}
    for coin in COINS:
        xyz[coin] = load_xyz(data_dir / "xyz_1h" / f"{coin}.csv")
        index[coin] = load_okx(data_dir / "index_1h" / f"{coin}-USD.csv")
        mark[coin] = load_okx(data_dir / "mark_1h" / f"{coin}-USD_UM_XPERP-310613.csv")
    return xyz, index, mark


def measure(data_dir, weekends):
    """Per name-weekend rows. A weekend is skipped entirely when any required price of any name is missing."""
    xyz, index, mark = load_series(data_dir)
    rows, missing = [], []
    for w in weekends:
        prices, missing_this = {}, []
        for coin in COINS:
            tx, cx, vx = xyz[coin]
            ti, ci = index[coin]
            tm, cm = mark[coin]
            px = {k: xyz_price_at(tx, cx, vx, w[k]) for k in TARGETS}
            pi = {k: okx_price_at(ti, ci, w[k]) for k in TARGETS}
            pm = {k: okx_price_at(tm, cm, w[k]) for k in TARGETS}
            if not all(math.isfinite(p) and p > 0 for p in (*px.values(), *pi.values(), *pm.values())):
                missing_this.append({"coin": coin, "xyz": px, "index": pi, "mark": pm})
                continue
            prices[coin] = (px, pi, pm)
        if missing_this:
            missing.append({"weekend": w["weekend"], "names": missing_this})
            continue
        for coin in COINS:
            px, pi, pm = prices[coin]
            w_xyz, w_index, w_mark = log_bp(px["E"], px["R"]), log_bp(pi["E"], pi["R"]), log_bp(pm["E"], pm["R"])
            gap = {k: log_bp(px[k], pm[k]) for k in TARGETS}
            conv_x1 = abs(gap["E"]) - abs(gap["X1"])
            conv_x2 = abs(gap["E"]) - abs(gap["X2"])
            rows.append({
                "weekend": w["weekend"], "coin": coin,
                "W_xyz": w_xyz, "W_index": w_index, "W_mark": w_mark,
                "gap_E": gap["E"], "gap_X1": gap["X1"], "gap_X2": gap["X2"],
                "abs_gap_E": abs(gap["E"]), "abs_gap_X1": abs(gap["X1"]), "abs_gap_X2": abs(gap["X2"]),
                "convergence_X1": conv_x1, "convergence_X2": conv_x2,
                "narrow_X1": bool(conv_x1 > 0), "narrow_X2": bool(conv_x2 > 0),
                "same_sign_gap_X1": bool(np.sign(gap["E"]) == np.sign(gap["X1"])),
                "same_sign_gap_X2": bool(np.sign(gap["E"]) == np.sign(gap["X2"])),
                "W_index_over_W_xyz": safe_ratio(w_index, w_xyz),
                "W_mark_over_W_xyz": safe_ratio(w_mark, w_xyz),
                "same_sign_W_index": bool(np.sign(w_xyz) == np.sign(w_index)),
                "same_sign_W_mark": bool(np.sign(w_xyz) == np.sign(w_mark)),
            })
    return rows, missing


def _finite(values):
    a = np.asarray(list(values), float)
    return a[np.isfinite(a)]


def _mean(values):
    a = _finite(values)
    return float(np.mean(a)) if a.size else None


def _median(values):
    a = _finite(values)
    return float(np.median(a)) if a.size else None


def _fraction(values):
    vals = list(values)
    return float(np.mean([1.0 if v else 0.0 for v in vals])) if vals else None


def stat_block(df):
    """Medians/means/fractions for one pooled or per-name set of weekend rows."""
    if len(df) == 0:
        return {"n": 0}
    out = {"n": int(len(df))}
    for col in ("W_xyz", "W_index", "W_mark", "gap_E", "gap_X1", "gap_X2",
                "abs_gap_E", "abs_gap_X1", "abs_gap_X2", "convergence_X1", "convergence_X2",
                "W_index_over_W_xyz", "W_mark_over_W_xyz"):
        out[f"median_{col}"] = _median(df[col])
        out[f"mean_{col}"] = _mean(df[col])
    out.update({
        "frac_narrow_X1": _fraction(df["narrow_X1"]),
        "frac_narrow_X2": _fraction(df["narrow_X2"]),
        "frac_same_sign_gap_X1": _fraction(df["same_sign_gap_X1"]),
        "frac_same_sign_gap_X2": _fraction(df["same_sign_gap_X2"]),
        "frac_same_sign_W_index": _fraction(df["same_sign_W_index"]),
        "frac_same_sign_W_mark": _fraction(df["same_sign_W_mark"]),
        "n_W_xyz_zero": int((df["W_xyz"] == 0).sum()),
    })
    return out


def screen_outcome(pooled):
    """Primary mechanism screen. Returns (outcome, detail)."""
    med_abs = pooled.get("median_abs_gap_E")
    med_conv = pooled.get("median_convergence_X2")
    frac_narrow = pooled.get("frac_narrow_X2")
    ok = (med_abs is not None and med_conv is not None and frac_narrow is not None
          and med_abs >= MIN_MEDIAN_ABS_GAP_E_BP and med_conv > 0 and frac_narrow >= MIN_FRACTION_NARROW_X2)
    detail = {
        "rule": "median |Gap_E| >= 20 bp AND median convergence_X2 > 0 bp AND fraction narrow_X2 >= 0.60",
        "median_abs_gap_E_bp": med_abs, "median_convergence_X2_bp": med_conv,
        "fraction_narrow_X2": frac_narrow,
        "min_median_abs_gap_E_bp": MIN_MEDIAN_ABS_GAP_E_BP,
        "min_fraction_narrow_X2": MIN_FRACTION_NARROW_X2,
        "outcome": "DATA_PASS" if ok else "NULL",
    }
    return detail["outcome"], detail


def data_hashes(data_dir):
    """sha256 of every direct input (funding is hashed but never used in a calculation)."""
    rels = ["manifest.json", "xyz_1h/coverage.json"]
    for coin in COINS:
        rels += [f"xyz_1h/{coin}.csv", f"xyz_1h/{coin}_funding.csv",
                 f"index_1h/{coin}-USD.csv", f"mark_1h/{coin}-USD_UM_XPERP-310613.csv",
                 f"index_components/{coin}-USD.json"]
    return {rel: sha256_file(data_dir / rel) for rel in rels}


def components_snapshot(data_dir):
    """Fetch timestamps of the current OKX component files; weights are never read into any calculation."""
    out = {}
    for coin in COINS:
        p = data_dir / "index_components" / f"{coin}-USD.json"
        try:
            out[coin] = json.loads(p.read_text()).get("fetched_utc")
        except (OSError, ValueError):
            out[coin] = None
    return out


def build_summary(rows, calendar_counts, missing, hashes, snapshot):
    df = pd.DataFrame(rows)
    per_name = {c: stat_block(df[df["coin"] == c]) if len(df) else {"n": 0} for c in COINS}
    pooled = stat_block(df) if len(df) else {"n": 0}
    outcome, screen = screen_outcome(pooled)
    missing_by_coin = {c: 0 for c in COINS}
    for m in missing:
        for name in m["names"]:
            missing_by_coin[name["coin"]] = missing_by_coin.get(name["coin"], 0) + 1
    counts = dict(calendar_counts)
    counts.update({
        "name_weekends_possible": int(calendar_counts.get("weekends_eligible", 0)) * len(COINS),
        "name_weekends_used": int(len(rows)),
        "weekends_skipped_missing_prices": int(len(missing)),
        "name_weekends_skipped_missing_prices": int(len(missing)) * len(COINS),
        "missing_by_coin": missing_by_coin,
    })
    return {
        "lane": "oracle_echo_v1", "registry_id": REGISTRY, "method": METHOD,
        "trials": 0, "mode": "mechanism-only",
        "question": "Does a weekend xyz/OKX-mark gap exist on Sunday evening and narrow by Monday 10:00 ET?",
        "window": {"start": WINDOW_START.isoformat(), "end": WINDOW_END.isoformat(),
                   "excluded_already_inspected": list(EXCLUDED_DATES),
                   "weekend": "Friday 20:00 ET (R) to Monday 10:00 ET (X2)",
                   "targets": {"R": "Friday 20:00 ET", "E": "Sunday 19:00 ET",
                               "X1": "Sunday 22:00 ET", "X2": "Monday 10:00 ET"}},
        "calendar": {"early_close": sorted(d.isoformat() for d in EARLY_CLOSE),
                     "holidays": "lab.sessions.NYSEHolidays", "skip_missing_prices": True},
        "counts": counts,
        "pooled": pooled,
        "per_name": per_name,
        "screen": screen,
        "screen_outcome": outcome,
        "data_hashes": hashes,
        "index_components_snapshot": {
            "fetched_utc": snapshot,
            "note": ("Current OKX weights are a 2026-12-04 snapshot only; no historical weights are used. "
                     "This measures the tradable-proxy relationship, not the index formula."),
        },
        "notes": [
            "0-trial mechanism measurement; no P&L, costs, funding, Sharpe or trading verdict.",
            "W ratios are descriptive diagnostics only, never hedge ratios.",
            "Funding files are hashed as inputs but are not used in any calculation.",
            "Any trading lane needs a new registry id, forward component recording and a cost model.",
        ],
    }


WEEKEND_COLS = ["weekend", "coin", "W_xyz", "W_index", "W_mark", "gap_E", "gap_X1", "gap_X2",
                "abs_gap_E", "abs_gap_X1", "abs_gap_X2", "convergence_X1", "convergence_X2",
                "narrow_X1", "narrow_X2", "same_sign_gap_X1", "same_sign_gap_X2",
                "W_index_over_W_xyz", "W_mark_over_W_xyz", "same_sign_W_index", "same_sign_W_mark"]


def write_outputs(rows, summary, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "weekends.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=WEEKEND_COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in WEEKEND_COLS})
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")


def frozen_inputs(prereg_path, root=ROOT):
    """Verify every '<sha256> <relative path>' line in the PREREG ```inputs block (R462's format)."""
    block = re.search(r"```inputs\n(.*?)```", Path(prereg_path).read_text(), re.S).group(1)
    rows = [ln.split() for ln in block.strip().splitlines() if ln.strip()]
    for want, rel in rows:
        got = sha256_file(root / rel)
        if got != want:
            raise prereg.PreregError(f"{rel}: sha256 {got} != frozen {want}")
    return rows


def verify_manifest_files(data_dir):
    man = json.loads((data_dir / "manifest.json").read_text())
    for rel, rec in man.get("files", {}).items():
        p = data_dir / rel
        if not p.exists():
            raise prereg.PreregError(f"{p}: listed in manifest but missing")
        got = sha256_file(p)
        if got != rec["sha256"]:
            raise prereg.PreregError(f"{p}: sha256 {got} != manifest {rec['sha256']}")
    return len(man.get("files", {}))


def run_measurement(data_dir=DATA, out_dir=RESULTS, do_verify=True, weekends_override=None):
    """The frozen run. Selftest passes synthetic dirs, do_verify=False and a one-weekend override."""
    if do_verify:
        digest = prereg.verify(LANE / "PREREG.md")
        inputs = frozen_inputs(LANE / "PREREG.md")
        n_files = verify_manifest_files(data_dir)
        log(f"PREREG verified {digest[:12]}; {len(inputs)} frozen inputs match; {n_files} manifest files match")
    weekends, cal_counts = build_calendar()
    if weekends_override is not None:
        weekends = weekends_override
        cal_counts = {"fridays_in_window": len(weekends), "weekends_eligible": len(weekends),
                      "skipped_friday_holiday": 0, "skipped_friday_early_close": 0,
                      "skipped_monday_holiday": 0, "skipped_not_friday": 0}
    rows, missing = measure(data_dir, weekends)
    summary = build_summary(rows, cal_counts, missing, data_hashes(data_dir), components_snapshot(data_dir))
    write_outputs(rows, summary, out_dir)
    return summary


# --------------------------------------------------------------------------- synthetic selftest ( /tmp only )
def _write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def _fixture(root, widen=False, small_gap=False, drop_bar=None):
    """Synthetic four-coin data set for the weekend of Friday 2026-06-12.

    xyz R has a zero-volume 19:00 candle (close 999) and a volume-positive 18:00 candle (the true price), so the
    volume filter is exercised. OKX has no volume column. All four names narrow to zero gap at X2 by default.
    """
    w = weekend_info(date(2026, 6, 12))
    base = {"AAPL": (100.0, 110.0, 108.0, 106.0), "NVDA": (200.0, 220.0, 216.0, 212.0),
            "TSLA": (50.0, 55.0, 54.0, 53.0), "AMZN": (150.0, 165.0, 162.0, 159.0)}
    for coin, (r, e, x1, x2) in base.items():
        xyz_bars = [(w["R"] - 2 * HOUR_MS, r, 10.0), (w["R"] - HOUR_MS, 999.0, 0.0),
                    (w["E"] - HOUR_MS, e, 10.0), (w["X1"] - HOUR_MS, x1, 10.0),
                    (w["X2"] - HOUR_MS, x2, 10.0)]
        if drop_bar == (coin, "E"):
            xyz_bars = [b for b in xyz_bars if b[0] != w["E"] - HOUR_MS]
        _write_csv(root / "xyz_1h" / f"{coin}.csv", ["t", "T", "o", "h", "l", "c", "v", "n"],
                   [[t, t + HOUR_MS - 1, c, c, c, c, v, 1] for t, c, v in xyz_bars])
        _write_csv(root / "xyz_1h" / f"{coin}_funding.csv", ["time", "rate", "premium"],
                   [[w["R"], 0.0, 0.0]])
        idx = {k: p for k, p in zip(TARGETS, (r, r * 1.04, r * 1.05, x2))}
        mk = {k: p for k, p in zip(TARGETS, (r, e if small_gap else r * 1.05,
                                             r * 1.06, x2 if not widen else r))}
        for kind, prices in (("index_1h", idx), ("mark_1h", mk)):
            inst = f"{coin}-USD" if kind == "index_1h" else f"{coin}-USD_UM_XPERP-310613"
            bars = [(w[k] - HOUR_MS, prices[k]) for k in TARGETS]
            _write_csv(root / kind / f"{inst}.csv", ["instId", "ts", "o", "h", "l", "c"],
                       [[inst, t, c, c, c, c] for t, c in bars])
        (root / "index_components").mkdir(parents=True, exist_ok=True)
        (root / "index_components" / f"{coin}-USD.json").write_text(json.dumps(
            {"fetched_utc": "2026-12-04T09:19:54+00:00", "response": {"data": {"components": []}}}) + "\n")
    (root / "manifest.json").write_text(json.dumps({"files": {}}) + "\n")
    (root / "xyz_1h" / "coverage.json").write_text(json.dumps(
        {c: {"candles": 5, "funding": 1, "first": 0, "last": 1} for c in COINS}) + "\n")
    return w


def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def selftest():
    """Synthetic fixtures under /tmp only. Never reads data/oracle_echo."""
    tmp = Path(tempfile.mkdtemp(prefix="oracle_echo_selftest_", dir="/tmp"))
    log(f"synthetic fixture: {tmp}")

    # 1) calendar: plain weekend, Friday holiday, Monday holiday, actual early close, 2026-07-02 not early close
    _check(weekend_info(date(2026, 6, 12)) is not None, "plain weekend rejected")
    _check(skip_reason(date(2026, 6, 19)) == "friday_holiday", "Juneteenth Friday not skipped")
    _check(skip_reason(date(2026, 7, 3)) == "friday_holiday", "observed Independence Day not skipped")
    _check(skip_reason(date(2026, 9, 4)) == "monday_holiday", "Labor Day Monday not skipped")
    _check(skip_reason(date(2026, 11, 27)) == "friday_early_close", "2026-11-27 early close not skipped")
    _check(date(2026, 12, 24) in EARLY_CLOSE, "2026-12-24 early close missing from the explicit set")
    _check(date(2026, 7, 2) not in EARLY_CLOSE, "2026-07-02 wrongly treated as early close")
    weekends, cal = build_calendar()
    fridays = {w["friday"] for w in weekends}
    _check(date(2026, 6, 12) in fridays and date(2026, 11, 20) in fridays, "expected weekends missing")
    _check(date(2026, 11, 27) not in fridays and date(2026, 9, 4) not in fridays, "holiday weekend included")
    _check(all(WINDOW_START <= f <= WINDOW_END for f in fridays), "weekend outside window")
    log(f"calendar ok: {cal['weekends_eligible']} eligible weekends, skips "
        f"{cal['skipped_friday_holiday']} Friday holiday / {cal['skipped_monday_holiday']} Monday holiday / "
        f"{cal['skipped_friday_early_close']} early close")

    # 2) price_at: volume-positive xyz, stale limit, OKX without volume
    t = np.array([0, HOUR_MS, 2 * HOUR_MS], dtype=np.int64)
    c = np.array([10.0, 11.0, 12.0])
    v = np.array([1.0, 0.0, 1.0])
    _check(xyz_price_at(t, c, v, 3 * HOUR_MS) == 12.0, "xyz volume-positive price_at failed")
    _check(xyz_price_at(t, c, np.array([1.0, 0.0, 0.0]), 3 * HOUR_MS) == 10.0,
           "xyz did not skip zero-volume candle")
    _check(math.isnan(xyz_price_at(t, c, np.array([0.0, 0.0, 0.0]), 3 * HOUR_MS)),
           "all-zero volume should be missing")
    _check(okx_price_at(t, c, 3 * HOUR_MS) == 12.0, "OKX price_at failed")
    _check(math.isnan(okx_price_at(t, c, 7 * HOUR_MS)), "stale >3h should be missing")
    log("price_at ok")

    # 3) end-to-end synthetic measurement: DATA_PASS, exact W/gap/convergence/ratios, outputs written
    data = tmp / "pass" / "data"
    w = _fixture(data)
    out = tmp / "pass" / "results"
    summary = run_measurement(data_dir=data, out_dir=out, do_verify=False, weekends_override=[w])
    rows = list(csv.DictReader(open(out / "weekends.csv")))
    _check(len(rows) == 4, f"expected 4 name-weekend rows, got {len(rows)}")
    _check(summary["screen_outcome"] == "DATA_PASS", f"expected DATA_PASS, got {summary['screen_outcome']}")
    aapl = next(r for r in rows if r["coin"] == "AAPL")
    exp_w = 1e4 * math.log(110.0 / 100.0)
    exp_gap = 1e4 * math.log(110.0 / 105.0)
    _check(math.isclose(float(aapl["W_xyz"]), exp_w, rel_tol=0, abs_tol=1e-9), "W_xyz mismatch")
    _check(math.isclose(float(aapl["gap_E"]), exp_gap, rel_tol=0, abs_tol=1e-9), "gap_E mismatch")
    _check(math.isclose(float(aapl["convergence_X2"]), abs(exp_gap), rel_tol=0, abs_tol=1e-9),
           "convergence mismatch")
    _check(math.isclose(float(aapl["W_index_over_W_xyz"]), (1e4 * math.log(1.04)) / exp_w,
                        rel_tol=0, abs_tol=1e-9), "W ratio mismatch")
    _check(summary["pooled"]["frac_narrow_X2"] == 1.0, "all synthetic names should narrow")
    _check((out / "summary.json").exists(), "summary.json not written")
    log("end-to-end synthetic measurement ok: DATA_PASS, W/gap/convergence/ratios exact")

    # 4) NULL paths: small gap fails the 20 bp floor; widening fails narrowing
    small = tmp / "null_small" / "data"
    ws = _fixture(small, small_gap=True)
    s_small = run_measurement(small, tmp / "null_small" / "results", do_verify=False, weekends_override=[ws])
    _check(s_small["screen_outcome"] == "NULL", "small-gap fixture should be NULL")
    _check(s_small["screen"]["median_abs_gap_E_bp"] < MIN_MEDIAN_ABS_GAP_E_BP, "small-gap floor not exercised")
    wide = tmp / "null_wide" / "data"
    ww = _fixture(wide, widen=True)
    s_wide = run_measurement(wide, tmp / "null_wide" / "results", do_verify=False, weekends_override=[ww])
    _check(s_wide["screen_outcome"] == "NULL", "widening fixture should be NULL")
    _check(s_wide["pooled"]["median_convergence_X2"] < 0, "widening fixture should have negative convergence")
    log("NULL paths ok: small-gap floor and widening")

    # 5) missing price: the whole weekend is skipped (all four name-weekends) and counted
    miss = tmp / "missing" / "data"
    wm = _fixture(miss, drop_bar=("TSLA", "E"))
    s_miss = run_measurement(miss, tmp / "missing" / "results", do_verify=False, weekends_override=[wm])
    _check(s_miss["counts"]["name_weekends_used"] == 0, "weekend with a missing price was not skipped")
    _check(s_miss["counts"]["weekends_skipped_missing_prices"] == 1, "missing weekend count wrong")
    _check(s_miss["counts"]["name_weekends_skipped_missing_prices"] == 4, "missing name-weekend count wrong")
    _check(s_miss["counts"]["missing_by_coin"]["TSLA"] == 1, "missing coin count wrong")
    _check(s_miss["screen_outcome"] == "NULL", "empty sample must be NULL")
    log("missing-price weekend skip ok")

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
    log(f"{REGISTRY} {summary['screen_outcome']}: {summary['counts']['name_weekends_used']} name-weekends, "
        f"median |Gap_E| {summary['screen']['median_abs_gap_E_bp']} bp, "
        f"median convergence {summary['screen']['median_convergence_X2_bp']} bp, "
        f"narrow {summary['screen']['fraction_narrow_X2']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())