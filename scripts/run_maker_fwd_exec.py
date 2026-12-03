"""R546 maker_fwd_exec_v1: R514's forward maker saving, re-evaluated on Kraken's executions instead of 5-minute candles.

    python scripts/run_maker_fwd_exec.py run --asof YYYY-MM-DD    # once, at R514's read, never before

R514 (`scripts/forward_passive_kraken.py`) rests an order at the live best bid (buy) or ask (sell) at each snapshot
and fills it when a 5-minute trade candle starting at or after the snapshot and closing by snap + H goes strictly
through it (`forward_passive_kraken.py:159-160`). A Kraken candle opens at the previous non-empty candle's close
(R544), so the first such candle can show a trade from before the snapshot. Here an order fills only when an execution
strictly through its limit happens in (snap, snap + H]. Everything else is R514's: the same snapshots, limits, mid,
walk, fees, mark at t + H and decision rule.

This script reads R514's journal (snapshots.csv, evaluations.csv) and is run only at R514's read.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import forward_passive_kraken as FP  # noqa: E402
from scripts import pilot_kraken_orders as KX  # noqa: E402
from scripts import run_maker_seconds as R544  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "maker_fwd_exec_v1"
R514 = FP.LANE
DATA = ROOT / "data" / "kraken_mk4"
H_DECIDED = 1
MAX_PAGES = 200
MAX_BAD_SHARE = 0.05
MIN_DAYS, MAX_DAYS, T_PASS = 30, 60, 2.0


def evaluate_exec(s, px, marks, h, at_limit=False):
    """(filled, passive_bp, taker_bp) for one R514 snapshot row, px = [(ms, price, mark)], marks = 1-minute marks.
    at_limit (reported only): a print at the limit also fills, the front-of-queue case."""
    t0, mid = int(s["snap_ms"]), float(s["mid"])
    sgn = 1 if s["side"] == "buy" else -1
    limit = float(s["bid"]) if sgn == 1 else float(s["ask"])
    walk = float(s["walk_1000_bp"]) if s["walk_1000_bp"] not in ("", None) and not pd.isna(s["walk_1000_bp"]) \
        else 21.0 - FP.TAKER_BP
    taker = walk + FP.TAKER_BP
    end = t0 + h * FP.H_MS
    if at_limit:
        filled = any(t0 < ts <= end and (p <= limit if sgn == 1 else p >= limit) for ts, p, _ in px)
    else:
        filled = any(t0 < ts <= end and (p < limit if sgn == 1 else p > limit) for ts, p, _ in px)
    if filled:
        return True, sgn * (limit / mid - 1) * 1e4 + FP.MAKER_BP, taker
    m = marks[marks.t <= end]
    mid_h = float(m.open.iloc[-1]) if len(m) else mid
    return False, sgn * (mid_h / mid - 1) * 1e4 + taker, taker


def decide(ev, h=H_DECIDED):
    """R514's read() rule on an evaluation frame with columns snap_ms, h, late, saving_bp."""
    ev = ev[(ev.h.astype(int) == h) & (ev.late.astype(str) == "false")].copy()
    if ev.empty:
        return {"days": 0, "verdict": "RUNNING"}
    ev["d"] = pd.to_datetime(ev.snap_ms.astype("int64"), unit="ms").dt.date
    g = ev.groupby("d").saving_bp.apply(lambda x: x.astype(float).mean())
    rep = {"days": int(len(g)), "leg_sides": int(len(ev)), "fill_rate": float(ev.filled.astype(str).eq("true").mean())}
    if len(g) >= 3:
        _, mu, t = newey_west_t(g.to_numpy(float), 5)
        rep.update({"mean_saving_bp": float(mu), "nw_t": float(t)})
    if len(g) < MIN_DAYS:
        rep["verdict"] = "RUNNING"
    elif rep["mean_saving_bp"] > 0 and rep["nw_t"] >= T_PASS:
        rep["verdict"] = "PASS"
    elif rep["mean_saving_bp"] <= 0 or len(g) >= MAX_DAYS:
        rep["verdict"] = "FAIL"
    else:
        rep["verdict"] = "RUNNING"
    return rep


KEY = ["lane", "run", "action", "coin", "symbol", "side", "snap_ms", "h"]
FETCH_ERRORS = (R544.NoData, RuntimeError, OSError, ValueError)


def snapshots(asof_ms, journal):
    """R514's snapshots whose 6 h horizon ended before asof (00:00 UTC of the read day)."""
    s = pd.DataFrame(FP._rows(Path(journal) / "snapshots.csv"))
    if s.empty:
        return s
    s["snap_ms"] = s.snap_ms.astype("int64")
    return s[s.snap_ms + max(FP.HORIZONS_H) * FP.H_MS + FP.M5_MS <= asof_ms].reset_index(drop=True)


def on_time_days(snaps):
    """Distinct UTC days with a snapshot that is not late: R514's read needs 30 of them."""
    if snaps.empty:
        return 0
    x = snaps[snaps.late.astype(str) == "false"]
    return int(pd.to_datetime(x.snap_ms, unit="ms").dt.date.nunique())


def marks_cover(marks, t0, h):
    """The miss cost needs a 1-minute mark at or before t0 + H and within 5 minutes of it."""
    end = t0 + h * FP.H_MS
    m = marks[marks.t <= end] if len(marks) else marks
    return bool(len(m)) and int(m.t.max()) >= end - FP.M5_MS


def fetch_window(sym, t0, page_fn, charts_fn, tries=3, pause=0.0):
    """(record or None, error). A failure is retried, never cached."""
    err = ""
    for _ in range(tries):
        try:
            els, pages, capped = page_fn(sym, t0, t0 + max(FP.HORIZONS_H) * FP.H_MS + 1, max_pages=MAX_PAGES)
            mk = charts_fn("mark", sym, "1m", t0, t0 + max(FP.HORIZONS_H) * FP.H_MS + FP.M1_MS)
            return {"symbol": sym, "snap_ms": int(t0), "pages": pages, "capped": capped, "elements": els,
                    "marks": {"t": [int(x) for x in mk.t], "open": [float(x) for x in mk.open]}}, ""
        except FETCH_ERRORS as e:
            err = str(e)
            time.sleep(pause)
    return None, err


def run(asof, lane=LANE, journal=None, data=DATA, page_fn=None, charts_fn=None, checks=True, pause=None):
    journal = Path(journal or R514 / "journal")
    page_fn = page_fn or R544.page_all
    charts_fn = charts_fn or FP.charts
    pause = KX.PAUSE if pause is None else pause
    if checks:
        prereg.verify(lane / "PREREG.md")
        shas = check_inputs(lane / "PREREG.md")
        print(f"inputs: {len(shas)} matched")
    res = lane / "results"
    if (res / "started.json").exists():
        raise SystemExit("this lane was started once already: it is read once")
    asof_ms = int(pd.Timestamp(asof, tz="UTC").value // 1_000_000)
    if asof_ms > int(time.time() * 1000):
        raise SystemExit("asof is in the future")
    snaps = snapshots(asof_ms, journal)
    days = on_time_days(snaps)
    if days < MIN_DAYS:
        raise SystemExit(f"only {days} on-time snapshot days before {asof}: R514 is not readable yet, so neither is "
                         "this lane (nothing written)")
    data.mkdir(parents=True, exist_ok=True)
    receipts, failed = {}, {}
    for _, s in snaps.iterrows():
        t0 = int(s.snap_ms)
        f = data / f"{s.symbol}_{t0}.json"
        if not f.exists():
            rec, err = fetch_window(s.symbol, t0, page_fn, charts_fn, pause=pause)
            if rec is None:
                failed[f.name] = err
                continue
            f.write_text(json.dumps(rec))
            time.sleep(pause)
        receipts[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (data / "receipts.json").write_text(json.dumps(receipts, indent=0, sort_keys=True))
    res.mkdir(parents=True, exist_ok=True)
    (res / "started.json").write_text(json.dumps({"started": pd.Timestamp.utcnow().isoformat(), "asof": asof,
                                                  "receipts_sha256": prereg.sha256_file(data / "receipts.json"),
                                                  "failed_fetches": len(failed)}) + "\n")
    bad, evals = [], []
    for i, s in snaps.iterrows():
        f = data / f"{s.symbol}_{int(s.snap_ms)}.json"
        if f.name not in receipts:
            bad.append((i, s.symbol, "fetch failed"))
            continue
        w = json.loads(f.read_text())
        px, marks = R544.prints(w["elements"]), pd.DataFrame(w["marks"])
        if w["capped"]:
            bad.append((i, s.symbol, "capped"))
            continue
        if not all(marks_cover(marks, int(s.snap_ms), h) for h in FP.HORIZONS_H):
            bad.append((i, s.symbol, "marks missing"))
            continue
        for h in FP.HORIZONS_H:
            filled, passive, taker = evaluate_exec(s, px, marks, h)
            at = evaluate_exec(s, px, marks, h, at_limit=True)
            evals.append({"lane": s.lane, "run": s.run, "action": s.action, "coin": s.coin, "symbol": s.symbol,
                          "side": s.side, "late": s.late, "snap_ms": int(s.snap_ms), "h": h,
                          "filled": str(filled).lower(), "saving_bp": taker - passive,
                          "filled_at_limit": str(at[0]).lower(), "saving_at_limit_bp": at[2] - at[1]})
    ev = pd.DataFrame(evals)
    bad_share = len(bad) / max(len(snaps), 1)
    out = {"asof": asof, "snapshots": int(len(snaps)), "on_time_days": days, "bad": int(len(bad)),
           "bad_share": bad_share,
           "bad_by_coin": pd.Series([b[1] for b in bad]).value_counts().to_dict() if bad else {},
           "bad_reasons": pd.Series([b[2] for b in bad]).value_counts().to_dict() if bad else {},
           "decided_h1": decide(ev) if len(ev) else {"days": 0, "verdict": "RUNNING"},
           "reported_h6": decide(ev, 6) if len(ev) else {"days": 0},
           "reported_h1_fill_at_limit": decide(ev.assign(filled=ev.filled_at_limit,
                                                         saving_bp=ev.saving_at_limit_bp)) if len(ev) else {}}
    if bad_share > MAX_BAD_SHARE:
        out["decided_h1"]["verdict"] = "INCOMPLETE"
    r = pd.DataFrame(FP._rows(journal / "evaluations.csv"))
    if len(r) and len(ev):
        r["h"] = r.h.astype(int)
        r["snap_ms"] = r.snap_ms.astype("int64")
        for name, x in (("R514", r), ("R546", ev)):
            if x.duplicated(KEY).any():
                raise SystemExit(f"{name} evaluations are not unique on {KEY}")
        m = ev.merge(r[KEY + ["filled", "saving_bp"]].rename(columns={"filled": "filled_candle",
                                                                       "saving_bp": "saving_candle"}),
                     on=KEY, how="outer", indicator=True)
        out["sets"] = {"both": int((m._merge == "both").sum()), "R546_only": int((m._merge == "left_only").sum()),
                       "R514_only": int((m._merge == "right_only").sum())}
        b = m[m._merge == "both"].copy()
        b["saving_candle"] = b.saving_candle.astype(float)
        out["agreement"] = {str(h): {"pairs": int(len(g)),
                                     "candle_fill_rate": float((g.filled_candle == "true").mean()),
                                     "exec_fill_rate": float((g.filled == "true").mean()),
                                     "candle_fills_not_confirmed": int(((g.filled_candle == "true")
                                                                        & (g.filled == "false")).sum()),
                                     "exec_fills_missed_by_candles": int(((g.filled_candle == "false")
                                                                          & (g.filled == "true")).sum()),
                                     "mean_saving_candle_bp": float(g.saving_candle.mean()),
                                     "mean_saving_exec_bp": float(g.saving_bp.mean())}
                            for h, g in b.groupby("h")}
    ev.to_csv(res / "evaluations_exec.csv", index=False, lineterminator="\n")
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--asof", required=True)
    a = ap.parse_args()
    run(a.asof)
