"""R537 xyz_div_premium_v1 (register row MA-D1, M463): does the trade.xyz equity perp price the dividend in before
the ex-date, while Binance credits it to longs through a funding atom?

For each Binance dividend atom on a name trade.xyz lists, the xyz hourly premium (perp against its external oracle)
in the last four regular-session hours before the ex-date (window W) is compared with the same hours on the
trading days 35 to 6 calendar days earlier (baseline B). If arbitrage prices D in, the perp sits about D/P below
its cum-dividend oracle in W, so r = -(W - B) / (D/P) is near 1; if not, near 0. The rule is frozen in
experiments/xyz_div_premium_v1/PREREG.md.

usage: python scripts/run_xyz_div_premium.py --run
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "xyz_div_premium_v1"
NAMES = ("AAPL", "MSFT", "NVDA", "GOOGL", "BABA", "META", "AVGO", "MU", "GLW", "LRCX")
SPAN = ("2026-05-01", "2026-10-01")          # atoms searched in [start, end)
NYSE_HOLIDAYS = {"2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07"}
W_HOURS = (17, 18, 19, 20)                    # rows stamped at these UTC hours: 13:00-16:00 ET in EDT (May-Sep)
BASE_DAYS = (35, 6)                           # baseline trading days from ex - 35 to ex - 6 calendar days
MIN_BASE_DAYS = 10
MIN_ATOM = 5e-4                               # |atom| >= 5 bp
MIN_EVENTS = 8
PRICED, NOT_PRICED = 0.5, 0.25
H = 3_600_000
D = 86_400_000


def atoms(fr):
    """Binance dividend atoms: a second funding row within 60 s of the previous one, with a negative rate."""
    fr = fr.sort_values("t").reset_index(drop=True)
    dt = fr.t.diff()
    a = fr[(dt < 60_000) & (fr.rate < 0)]
    return [(int(t), float(r)) for t, r in zip(a.t, a.rate)]


def is_trading_day(day):
    day = pd.Timestamp(day)
    return day.weekday() < 5 and day.strftime("%Y-%m-%d") not in NYSE_HOLIDAYS


def prev_trading_day(day):
    """The last NYSE trading day strictly before `day` (a date)."""
    d = pd.Timestamp(day) - pd.Timedelta(days=1)
    while not is_trading_day(d):
        d -= pd.Timedelta(days=1)
    return d.normalize()


def hour_index(prem):
    """Premium by UTC hour stamp (the venue's times carry a few ms of jitter)."""
    p = prem.copy()
    p["h"] = (p.t // H).astype("int64")
    return p.drop_duplicates("h").set_index("h")["premium"]


def day_mean(by_hour, day):
    """Mean premium over the W_HOURS rows of `day`; NaN unless all four rows exist."""
    h0 = int(pd.Timestamp(day, tz="UTC").value // 1_000_000 // H)
    vals = [by_hour.get(h0 + h, np.nan) for h in W_HOURS]
    return float(np.mean(vals)) if np.all(np.isfinite(vals)) else np.nan


def event_row(name, atom_t, atom_rate, by_hour, shift_days=0):
    """One event's r; shift_days > 0 moves the whole design back in time (the placebo)."""
    ex = pd.Timestamp(atom_t, unit="ms").normalize() - pd.Timedelta(days=shift_days)
    w_day = prev_trading_day(ex)
    w = day_mean(by_hour, w_day)
    base_days = [ex - pd.Timedelta(days=k) for k in range(BASE_DAYS[0], BASE_DAYS[1] - 1, -1)]
    base = [day_mean(by_hour, d) for d in base_days if is_trading_day(d)]
    base = [b for b in base if np.isfinite(b)]
    dp = -atom_rate
    row = {"name": name, "ex": ex.strftime("%Y-%m-%d"), "w_day": w_day.strftime("%Y-%m-%d"), "d_over_p": dp,
           "w": w, "b": float(np.mean(base)) if base else np.nan, "base_days": len(base)}
    ok = np.isfinite(w) and len(base) >= MIN_BASE_DAYS and abs(atom_rate) >= MIN_ATOM
    row["usable"] = bool(ok)
    row["r"] = float(-(w - row["b"]) / dp) if ok else np.nan
    return row


def verdict(rs):
    rs = np.asarray([r for r in rs if np.isfinite(r)])
    if len(rs) < MIN_EVENTS:
        return "INCONCLUSIVE", float(np.median(rs)) if len(rs) else np.nan
    m = float(np.median(rs))
    if m >= PRICED:
        return "PRICED", m
    if m <= NOT_PRICED:
        return "NOT_PRICED", m
    return "INCONCLUSIVE", m


def boot_median(rs, n=10_000, seed=537):
    rs = np.asarray([r for r in rs if np.isfinite(r)])
    if len(rs) < 2:
        return [np.nan, np.nan]
    g = np.random.default_rng(seed)
    meds = np.median(rs[g.integers(0, len(rs), (n, len(rs)))], axis=1)
    return [float(np.percentile(meds, 10)), float(np.percentile(meds, 90))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if not a.run:
        ap.error("use --run")
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"PREREG verified; {len(shas)} inputs match", flush=True)
    t0, t1 = (int(pd.Timestamp(x, tz="UTC").value // 1_000_000) for x in SPAN)
    rows, placebo = [], []
    for n in NAMES:
        fr = pd.read_parquet(ROOT / "data" / "fundingRate" / f"{n}USDT.parquet", columns=["t", "rate"])
        prem = pd.read_parquet(ROOT / "data" / "xyz_premium" / f"{n}.parquet", columns=["t", "premium"])
        by_hour = hour_index(prem)
        for t, r in atoms(fr):
            if t0 <= t < t1:
                rows.append(event_row(n, t, r, by_hour))
                placebo.append(event_row(n, t, r, by_hour, shift_days=7))
    ev = pd.DataFrame(rows).sort_values("ex")
    pl = pd.DataFrame(placebo).sort_values("ex")
    v, m = verdict(ev.r)
    pv, pm = verdict(pl.r)
    out = LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    ev.to_csv(out / "events.csv", index=False)
    pl.to_csv(out / "placebo.csv", index=False)
    summary = {"lane": "xyz_div_premium_v1", "registry": "R537", "verdict": v, "median_r": m,
               "median_r_80pct": boot_median(ev.r), "events_found": int(len(ev)), "events_usable": int(ev.usable.sum()),
               "placebo_verdict_reported": pv, "placebo_median_r": pm, "placebo_usable": int(pl.usable.sum()),
               "trials": 1, "inputs": shas}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
    print(ev.to_string(index=False), flush=True)
    print(json.dumps({k: summary[k] for k in summary if k != "inputs"}, default=float), flush=True)


if __name__ == "__main__":
    main()
