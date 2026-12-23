"""THINBOOK (R927, experiments/x_thinbook_v1): Kraken thin-coin funding rebuilt from public order events.

  python scripts/run_x_thinbook.py calib    # fit days only: variants of the rebuild vs published hourly rates
  python scripts/run_x_thinbook.py power    # T1 design noise and MDE from 2026 published rates (no Kraken request)
  python scripts/run_x_thinbook.py t0       # after the freeze: the frozen gate on the validation days
  python scripts/run_x_thinbook.py read     # after the freeze and the out-of-time fetch: T1 and T2, once

Data rule: panel rows are read with pyarrow filters on both `hour` and `settle_ms` (< 2026-06-02 for the calibration
and the 2026 comparator, < 2025-12-17 for out-of-time HL rows); Kraken order events come only from
data/thin_book_20261223 (scripts/thinbook_fetch.py bounds every request). Nothing at or after 2026-10-01 is read.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import thinbook as tb  # noqa: E402

LANE = ROOT / "experiments" / "x_thinbook_v1"
DATA = ROOT / "data" / "thin_book_20261223"
PANEL = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
H, MIN, DAY = 3_600_000, 60_000, 86_400_000
CAL_HI = int(datetime(2026, 6, 2, tzinfo=timezone.utc).timestamp() * 1000)
OOT_HI = int(datetime(2025, 12, 17, tzinfo=timezone.utc).timestamp() * 1000)
CUT = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
WARMS = (10, 20, 30)
MEASURES = (20, 30, 60)
SIZE_MULTS = (0.0, 0.5, 1.0, 2.0)
PARTIAL = (False, True)
MAX_WINDOW_MIN = 50          # budget: the out-of-time windows (warm-up + measured minutes) must fit the fetch budget


def ms(s: str) -> int:
    return int(pd.Timestamp(s, tz="UTC").timestamp() * 1000)


def design() -> dict:
    return json.loads((LANE / "design.json").read_text())


def panel(venue: str, symbols, lo: int, hi: int) -> pd.DataFrame:
    """Published hourly rates (venue, symbol, hour, rate_per_hour) with hour and settle_ms both in bounds."""
    assert hi <= CUT
    t = pq.read_table(PANEL, columns=["symbol", "hour", "settle_ms", "rate_per_hour"],
                      filters=[("venue", "=", venue), ("symbol", "in", list(symbols)), ("hour", ">=", lo),
                               ("hour", "<", hi), ("settle_ms", "<", hi)])
    return t.to_pandas().drop_duplicates(["symbol", "hour"])


def instruments() -> list[tuple[int, dict]]:
    """[(capture ms, {PF_ symbol: impactMidSize})] from the instruments-endpoint captures, sorted."""
    out = []
    for p in sorted((DATA / "docs").glob("wb_instruments_*.json")):
        b = p.read_bytes()
        if b[:2] == b"\x1f\x8b":
            b = gzip.decompress(b)
        d = json.loads(b)
        ts = datetime.strptime(p.stem.split("_")[-1], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        out.append((int(ts.timestamp() * 1000), {str(i["symbol"]).upper(): float(i["impactMidSize"])
                                                 for i in d.get("instruments", []) if "impactMidSize" in i}))
    return sorted(out, key=lambda x: x[0])


def impact_size(caps, sym: str, t_ms: int):
    """Latest capture at or before t carrying the symbol, else the earliest after; (size, capture ms)."""
    before = [(c, m[sym]) for c, m in caps if c <= t_ms and sym in m]
    if before:
        return before[-1][1], before[-1][0]
    after = [(c, m[sym]) for c, m in caps if sym in m]
    return (after[0][1], after[0][0]) if after else (None, None)


def window_events(sym: str, lo: int):
    d = DATA / "orders" / sym / datetime.fromtimestamp(lo / 1000, timezone.utc).strftime("%Y%m%dT%H%M")
    done = d / "done.json"
    if not done.exists():
        return None, None
    meta = json.loads(done.read_text())
    ev = []
    for p in sorted(d.glob("p*.json.gz")):
        for el in json.loads(gzip.open(p).read()).get("elements", []):
            e = tb.parse(el)
            if e is not None:
                ev.append(e)
    ev.sort(key=lambda e: e[0])
    return ev, meta


def index_open(sym: str, lo: int, hi: int) -> dict:
    """{minute start ms: index open} from the stored 1m spot pages covering [lo, hi)."""
    out = {}
    for p in sorted((DATA / "spot_1m" / sym).glob("*.json.gz")):
        for c in json.loads(gzip.open(p).read()).get("candles", []):
            t = int(c["time"])
            if lo <= t < hi:
                out[t] = float(c["open"])
    return out


def window_premiums(sym, hour_ms, warm_full, caps, warms=WARMS, mults=SIZE_MULTS, partials=PARTIAL):
    """{(warm, mult, partial): [60 minutely premiums]} for the measured hour starting at hour_ms."""
    lo = hour_ms - warm_full * MIN
    ev, meta = window_events(sym, lo)
    if ev is None or meta.get("capped"):
        return None, meta
    idx = index_open(sym, hour_ms, hour_ms + H)
    size, cap_ms = impact_size(caps, sym, hour_ms)
    q = [hour_ms + m * MIN for m in range(60)]
    res = {}
    for w in warms:
        bk, i, n = tb.Book(), 0, len(ev)
        rows = []
        for t in q:
            while i < n and ev[i][0] < t:
                if ev[i][0] >= hour_ms - w * MIN:
                    bk.apply(ev[i])
                i += 1
            bk.uncross()
            bids, asks = bk.levels()
            rows.append((bids, asks, idx.get(t)))
        for m in mults:
            for pa in partials:
                res[(w, m, pa)] = [tb.premium(tb.impact_mid(b, a, (size or 0.0) * m, pa), ix) for b, a, ix in rows]
    meta = dict(meta, impact_size=size, impact_capture_ms=cap_ms, index_minutes=len(idx))
    return res, meta


def build(phase_days, hours_key="cal_hours"):
    """Per (sym, hour) rebuilt premiums for all variants, with published Kraken and HL rates at lags 0 and 1."""
    des, caps = design(), instruments()
    recs = []
    for sym in des["contracts"]:
        for h_iso in des[hours_key].get(sym, []):
            if h_iso[:10] not in phase_days:
                continue
            h = ms(h_iso)
            prem, meta = window_premiums(sym, h, des["warm_min"], caps)
            recs.append({"sym": sym, "hour": h, "day": h_iso[:10], "prem": prem, "meta": meta})
    return des, recs


def attach_published(des, recs, hi):
    syms = sorted({r["sym"] for r in recs})
    k = panel("kraken", syms, min(r["hour"] for r in recs), hi)
    hl = panel("hyperliquid", [des["hl"][s] for s in syms], min(r["hour"] for r in recs), hi)
    kd = {(r.symbol, int(r.hour)): r.rate_per_hour for r in k.itertuples()}
    hd = {(r.symbol, int(r.hour)): r.rate_per_hour for r in hl.itertuples()}
    for r in recs:
        for lag in (0, 1):
            ph = r["hour"] + (1 + lag) * H
            r[f"pub{lag}"] = kd.get((r["sym"], ph))
            r[f"hl{lag}"] = hd.get((des["hl"][r["sym"]], ph))
    return recs


def metrics(recs, var, lag):
    w, m, pa, k = var
    x, y, g = [], [], []
    for r in recs:
        if r["prem"] is None or r.get(f"pub{lag}") is None:
            continue
        p = r["prem"][(w, m, pa)][:k]
        rate = tb.hourly_rate(p, 24.0, 0.0025)
        if not np.isfinite(rate):
            continue
        x.append(rate); y.append(r[f"pub{lag}"]); g.append(r.get(f"hl{lag}"))
    x, y = tb.bp_day(x), tb.bp_day(y)
    gg = np.array([np.nan if v is None else v for v in g], float) * 24e4
    out = {"n": int(len(x))}
    if len(x) >= 3 and np.std(x) > 0 and np.std(y) > 0:
        out.update(corr=float(np.corrcoef(x, y)[0, 1]), mae=float(np.mean(np.abs(x - y))),
                   me=float(np.mean(x - y)), mad_pub=float(np.mean(np.abs(y - np.mean(y)))))
        ok = np.isfinite(gg)
        out["sign_D"] = float(np.mean(np.sign(x[ok] - gg[ok]) == np.sign(y[ok] - gg[ok]))) if ok.any() else None
        out["n_D"] = int(ok.sum())
    return out


def calib() -> int:
    des, recs = build(set(des_days := design()["cal_fit_days"]))
    recs = attach_published(des, recs, CAL_HI)
    used = [r for r in recs if r["prem"] is not None]
    rows = []
    for w in WARMS:
        for k in MEASURES:
            for m in SIZE_MULTS:
                for pa in PARTIAL:
                    if m == 0.0 and pa:
                        continue
                    for lag in (0, 1):
                        mt = metrics(used, (w, m, pa, k), lag)
                        rows.append({"warm": w, "measure": k, "size_mult": m, "partial": pa, "lag": lag, **mt})
    df = pd.DataFrame(rows)
    elig = df[(df.warm + df.measure <= MAX_WINDOW_MIN) & df.mae.notna()]
    best = elig.sort_values("mae").iloc[0].to_dict()
    best_any = df[df.mae.notna()].sort_values("mae").iloc[0].to_dict()
    windows = [{"sym": r["sym"], "hour": r["hour"], "day": r["day"], **{k: v for k, v in (r["meta"] or {}).items()
                                                                       if k != "phase"}} for r in recs]
    out = {"fit_days": des_days, "windows": windows, "n_windows": len(recs), "n_used": len(used),
           "rule": f"lowest fit-day MAE (bp/day) among variants with warm-up + measured minutes <= {MAX_WINDOW_MIN}",
           "chosen": best, "best_unconstrained": best_any, "variants": rows}
    (LANE / "calibration.json").write_text(json.dumps(out, indent=1, default=float))
    print(df.sort_values("mae").head(15).to_string())
    print("chosen", json.dumps(best, default=float))
    print("best any", json.dumps(best_any, default=float))
    return 0


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------ T1 design (blocks, sampled hours, statistic)
BLOCK_DAYS, STEP_DAYS, END_DAYS = 21, 3, (15, 18)
OOT_BLOCK_STARTS = ("2024-01-08", "2024-08-19", "2025-03-31", "2025-11-10")   # every 32 weeks, last ends 2025-11-30
CAL_BLOCK_STARTS = tuple((pd.Timestamp("2025-12-17") + pd.Timedelta(days=21 * k)).strftime("%Y-%m-%d")
                         for k in range(7))                                     # 2025-12-17 .. 2026-05-26


def block_hours(start: str):
    """Sampled measured hours of one 3-week block: days 0, 3, ..., 18; hour (5j + 12) mod 24 on the j-th."""
    s = pd.Timestamp(start, tz="UTC")
    return [s + pd.Timedelta(days=STEP_DAYS * j, hours=(5 * j + 12) % 24) for j in range(BLOCK_DAYS // STEP_DAYS)]


def block_stat(day_idx, d):
    """S = mean over end days e in END_DAYS of |mean of D over samples with day index in (e - 14, e]|."""
    day_idx, d = np.asarray(day_idx), np.asarray(d, float)
    vals = []
    for e in END_DAYS:
        m = (day_idx > e - 14) & (day_idx <= e) & np.isfinite(d)
        if m.sum() >= 3:
            vals.append(abs(float(d[m].mean())))
    return float(np.mean(vals)) if len(vals) == len(END_DAYS) else float("nan")


def signflip_floor(blocks, reps=500, seed=927):
    """Mean S under random sign flips of each sampled D (no persistence): the noise floor of the level."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(reps):
        out.append(np.nanmean([block_stat(i, d * rng.choice([-1.0, 1.0], len(d))) for i, d in blocks]))
    return float(np.mean(out)), float(np.quantile(out, 0.975))


def boot_mean(x, reps=2000, seed=927):
    x = np.asarray([v for v in x if np.isfinite(v)], float)
    rng = np.random.default_rng(seed)
    b = [rng.choice(x, len(x)).mean() for _ in range(reps)]
    return float(x.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975)), float(np.std(b))


def published_blocks(des, starts, hi):
    """2026 comparator: (sym, start, day indices, D) from published Kraken minus HL at the sampled design's hours."""
    syms = des["contracts"]
    k = panel("kraken", syms, ms(starts[0]), hi)
    hl = panel("hyperliquid", [des["hl"][s] for s in syms], ms(starts[0]), hi)
    kd = {(r.symbol, int(r.hour)): r.rate_per_hour for r in k.itertuples()}
    hd = {(r.symbol, int(r.hour)): r.rate_per_hour for r in hl.itertuples()}
    out = []
    for s in syms:
        for st in starts:
            idx, d = [], []
            for j, h in enumerate(block_hours(st)):
                ph = int(h.timestamp() * 1000) + H              # the rate the measured hour sets
                if ph + H > hi:
                    continue
                a, b = kd.get((s, ph)), hd.get((des["hl"][s], ph))
                if a is not None and b is not None:
                    idx.append(STEP_DAYS * j); d.append((a - b) * 24e4)
            if len(d) >= 5:
                out.append((s, st, idx, np.array(d)))
    return out


def power() -> int:
    """Noise and MDE of T1's level on the 2026 published comparator (seen data; no out-of-time row is read)."""
    des = design()
    pb = published_blocks(des, CAL_BLOCK_STARTS, CAL_HI)
    S = [block_stat(i, d) for _, _, i, d in pb]
    lvl, lo, hi, se = boot_mean(S)
    floor, floor97 = signflip_floor([(i, d) for _, _, i, d in pb])
    first = des["first_bar"]
    n_oot = sum(1 for s in des["contracts"] for st in OOT_BLOCK_STARTS
                if pd.Timestamp(st) >= pd.Timestamp(first[s]) + pd.Timedelta(days=30))
    sd = float(np.nanstd(S, ddof=1))
    se_oot = sd / np.sqrt(max(n_oot, 1))
    out = {"comparator_blocks": len(pb), "L_2026": lvl, "L_2026_ci95": [lo, hi], "L_2026_boot_se": se,
           "signflip_floor_2026": floor, "signflip_floor97_2026": floor97, "sd_S": sd, "oot_coin_blocks": n_oot,
           "oot_windows": n_oot * (BLOCK_DAYS // STEP_DAYS),
           "mde80_level_bp_day": float(2.8 * se_oot),
           "note": "one-sided 5% / 80% power: MDE = 2.8 x sd(S) / sqrt(out-of-time coin-blocks); the T1 pass bar is "
                   "0.5 x L_2026, so T1 can tell half the 2026 level from the sign-flip floor only if "
                   "0.5 L_2026 - floor >= MDE"}
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))
    return 0


# ------------------------------------------------------------------ T0 (after the freeze)
def thin_days(sym: str, days, v_max=250_000.0) -> dict:
    """{day: trailing 30-day median Kraken USD volume (days d-30..d-1)} from the pool's daily bars, t < 2026-06-02."""
    p = ROOT / "data" / "allvenue_funding" / "kraken" / "bars" / f"{sym}.parquet"
    lo = min(ms(d) for d in days) - 32 * DAY
    b = pq.read_table(p, columns=["t", "close", "volume"], filters=[("t", ">=", lo), ("t", "<", CAL_HI)]).to_pandas()
    s = pd.Series((b.close * b.volume).to_numpy(), index=(b.t.to_numpy() // DAY) * DAY).groupby(level=0).sum()
    idx = pd.RangeIndex(int(lo // DAY), int(CAL_HI // DAY)) * DAY
    med = s.reindex(idx).fillna(0.0).rolling(30, min_periods=30).median().shift(1)
    return {d: float(med.get(ms(d), np.nan)) for d in days}


def t0() -> int:
    from lab import prereg
    prereg.verify(LANE / "PREREG.md")
    cal = json.loads((LANE / "calibration.json").read_text())
    ch = cal["chosen"]
    var = (int(ch["warm"]), float(ch["size_mult"]), bool(ch["partial"]), int(ch["measure"]))
    lag = int(ch["lag"])
    des, recs = build(set(design()["cal_val_days"]))
    recs = attach_published(des, recs, CAL_HI)
    vol = {s: thin_days(s, des["cal_val_days"]) for s in des["contracts"]}
    thin = [r for r in recs if r["prem"] is not None and vol[r["sym"]].get(r["day"], np.nan) < 250_000]
    res = {"chosen": ch, "windows": len(recs), "used_thin": len(thin),
           "capped_or_missing": [(r["sym"], r["day"]) for r in recs if r["prem"] is None],
           "frozen": metrics(thin, var, lag)}
    f = res["frozen"]
    res["gate"] = {"corr_ge_0.90": (f.get("corr") or -1) >= 0.90, "sign_D_ge_0.85": (f.get("sign_D") or 0) >= 0.85}
    res["gate"]["pass"] = all(res["gate"].values())
    res["sensitivity_plain_mid"] = metrics(thin, (var[0], 0.0, False, 60), lag)
    res["sensitivity_size1_partial"] = metrics(thin, (var[0], 1.0, True, 60), lag)
    (LANE / "results").mkdir(exist_ok=True)
    (LANE / "results" / "t0.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit({"calib": calib, "power": power, "t0": t0}[cmd]())
