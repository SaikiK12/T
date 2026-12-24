"""DYN2BUILD (2026-12-24): inputs of the DYN2 lane (frozen later by another unit). R933's 11 non-cash experts on a
backward window and the hourly expert positions on both grids, built with R933's frozen builders called read-only
(scripts/rev3_data.py `_read_1m`, scripts/rev3_fwd.py `expert_weeks`, lab/rev3data.py, lab/revtop_clone.py).

Backward window: 2021-01-01..2023-07-31 (START_S is a parameter). No 2020 row is requested or read: Binance 2020 is
a reserved gate-1 sample (docs/GATES.md "Reserved samples"); the orchestrator confirmed this choice (option A) on
2026-12-24. Months of 2020 are refused by `months_for`.

Data cut: no row at or after 2026-10-01. Every new request is a monthly zip of 2021-01..2022-12 (each ends before
2023-01-01). Pool files are read with bounds: data/binance_1m zips of 2023-01..2023-07 (sha256-checked against
docs/provenance/binance_1m.json), data/allvenue_funding/panel_funding_hourly.parquet with pyarrow filters (venue
binance, hour >= START, hour < END, settle_ms < 2026-10-01), data/klines_1h with t in [START, END), R933's held
data/rev3_gmx_20261224 files with bar_open < 2026-10-01. At most 2 requests a second (one host); every response
sha256-hashed in manifest.jsonl; each zip checked against the .CHECKSUM file Binance publishes next to it.

No outcome statistic is printed or written by any command: row counts, coverage and the largest absolute difference
of each reproduction check only. Nothing here runs a policy.

  python scripts/dyn2_build.py fetch [START_MONTH]   # 1m zips, USD-M + spot, BTCUSDT/ETHUSDT, START..2022-12
  python scripts/dyn2_build.py check933              # rev3_fwd.expert_weeks on R933's held state vs its weekly file
  python scripts/dyn2_build.py state                 # backward hourly state, START..2023-08-01
  python scripts/dyn2_build.py experts               # backward grid, weekly expert returns 1x/2x/3x, positions
  python scripts/dyn2_build.py positions933          # hourly positions on R933's held state (2023-06..2026-09)
  python scripts/dyn2_build.py check                 # seam vs R933's state, second source, coverage
  python scripts/dyn2_build.py provenance            # docs/provenance/dyn2_experts_20261224.json
"""
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import dyn2  # noqa: E402
from lab import rev3data as r3  # noqa: E402
from lab import revdyn as rd  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402
import rev3_data as r3d  # noqa: E402  (R933 frozen builder, read only)
import rev3_fwd as r3f  # noqa: E402  (R933 frozen builder, read only)

FOLDER = "dyn2_experts_20261224"
OUT = ROOT / "data" / FOLDER
MANIFEST = OUT / "manifest.jsonl"
POOL = ROOT / "data"
HELD = POOL / "rev3_gmx_20261224"
PROV = ROOT / "docs" / "provenance" / f"{FOLDER}.json"
BOARD = Path("/projects/sandbox/campaign/BOARD.md")
BV = "https://data.binance.vision/data/"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SYMS = ("BTCUSDT", "ETHUSDT")
KINDS = ("um", "spot")
CUT_S = r3.CUT_S
CUT_MS = CUT_S * 1000
START_MONTH = "2021-01"              # parameter: first month of the backward state (2020 refused, docs/GATES.md)
START_S = 1609459200                 # 2021-01-01T00:00Z, first hour of the backward state
END_S = r3.PRE[0]                    # 2023-08-01T00:00Z, first hour of R933's grid (exclusive end here)
NEW_LAST = "2022-12"                 # data/binance_1m starts at 2023-01
POOL_MONTHS = ("2023-01", "2023-02", "2023-03", "2023-04", "2023-05", "2023-06", "2023-07")
MIN_GAP_S = 0.55
FREE_MIN_BYTES = 2.5e9
H = 3600
_last = [0.0]


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def months_for(first, last):
    """'YYYY-MM' months first..last inclusive; refuses 2020 or earlier (reserved sample) and months at/after the cut."""
    y, m = map(int, first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    if any(x < "2021-01" for x in out):
        raise SystemExit("REFUSE: Binance 2020 rows are a reserved sample (docs/GATES.md); DYN2 option A starts 2021-01")
    if any(x >= "2026-10" for x in out):
        raise SystemExit("REFUSE: a month at or after the 2026-10-01 cut")
    return out


def month_start_s(month):
    return int(datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def rel_zip(kind, sym, month):
    return f"binance_1m/{kind}/{sym}/{sym}-1m-{month}.zip"


def zip_url(kind, sym, month):
    pre = "futures/um" if kind == "um" else "spot"
    return f"{BV}{pre}/monthly/klines/{sym}/1m/{sym}-1m-{month}.zip"


# ---------------------------------------------------------------- fetch
def _get(session, url, tries=4):
    for k in range(tries):
        wait = _last[0] + MIN_GAP_S - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = session.get(url, timeout=120, headers={"User-Agent": UA})
        except Exception as exc:  # noqa: BLE001 (network errors of any kind are retried, then raised)
            if k == tries - 1:
                raise
            print(f"  {url}: {type(exc).__name__}, retry", flush=True)
            time.sleep(5 * (k + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504) and k < tries - 1:
            print(f"  {url}: HTTP {r.status_code}, back off", flush=True)
            time.sleep(10 * (k + 1))
            continue
        return r
    return r


def _log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def manifest_ok():
    """{relative zip path: sha256} of zips fetched with a matching .CHECKSUM (last ok record wins)."""
    ok = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            r = json.loads(line)
            if r.get("kind") == "zip" and r.get("checksum_ok"):
                ok[r["file"]] = r["sha256"]
    return ok


def cmd_fetch(start=START_MONTH):
    import requests
    session = requests.Session()
    done = manifest_ok()
    todo = [(k, s, m) for k in KINDS for s in SYMS for m in months_for(start, NEW_LAST)]
    n_new = 0
    for kind, sym, month in todo:
        rel = rel_zip(kind, sym, month)
        dest = OUT / rel
        if rel in done and dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == done[rel]:
            continue
        free = shutil.disk_usage(ROOT).free
        if free < FREE_MIN_BYTES:
            with open(BOARD, "a") as f:
                f.write(f"{utc_now()} DYN2BUILD BLOCK disk free {free / 1e9:.2f} GB < 2.5 GB before {rel}; "
                        f"fetch stopped (resume: scripts/dyn2_build.py fetch)\n")
            raise SystemExit(f"BLOCK: disk free {free / 1e9:.2f} GB")
        assert month_start_s(month) < CUT_S and month >= "2021-01"
        url = zip_url(kind, sym, month)
        for attempt in range(3):
            rc_ = _get(session, url + ".CHECKSUM")
            cs_body = rc_.content
            want = cs_body.decode("utf-8", "replace").split()[0] if rc_.status_code == 200 and cs_body else ""
            rz = _get(session, url)
            body = rz.content
            sha = hashlib.sha256(body).hexdigest()
            ok = rz.status_code == 200 and rc_.status_code == 200 and sha == want
            _log({"kind": "zip", "file": rel, "url": url, "utc": utc_now(), "status": rz.status_code,
                  "bytes": len(body), "sha256": sha, "checksum_url": url + ".CHECKSUM",
                  "checksum_status": rc_.status_code, "checksum_body_sha256": hashlib.sha256(cs_body).hexdigest(),
                  "checksum_sha256": want, "checksum_ok": ok, "attempt": attempt + 1})
            if ok:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
                n_new += 1
                break
            print(f"  {rel}: HTTP {rz.status_code}/{rc_.status_code} checksum ok {sha == want}, retry", flush=True)
        else:
            raise SystemExit(f"FAILED: {rel} after 3 attempts")
        print(f"  {rel} {len(body)} bytes", flush=True)
    done = manifest_ok()
    print(json.dumps({"zips_expected": len(todo), "zips_ok": sum(1 for k, s, m in todo if rel_zip(k, s, m) in done),
                      "new_this_run": n_new, "free_gb": round(shutil.disk_usage(ROOT).free / 1e9, 2)}))


# ---------------------------------------------------------------- hourly state (R933's market build, bounded)
def zip_sources(kind, sym, start_month=START_MONTH):
    """(path, expected sha256) of the 1m zips behind the backward state: new zips start..2022-12 (sha from this
    folder's manifest), then the pool's data/binance_1m zips 2023-01..2023-07 (sha from its provenance)."""
    ok = manifest_ok()
    pool = r3d._pool_zip_hashes()
    out = []
    for m in months_for(start_month, NEW_LAST):
        rel = rel_zip(kind, sym, m)
        out.append((OUT / rel, ok[rel]))
    for m in POOL_MONTHS:
        rel = f"{kind}/{sym}/{sym}-1m-{m}.zip"
        out.append((POOL / "binance_1m" / rel, pool[rel]))
    return out


def hourly_from_1m(parts, h0, nh):
    """R933's hourly_bars (scripts/rev3_data.py) on an explicit hour grid h0 + i h, i < nh: high max, low min, close
    last, quote volume and taker-buy quote volume sums, full = the hour's last minute is present."""
    d = pd.concat(parts)
    d = d[(d.t >= h0) & (d.t < h0 + nh * H)]
    d["i"] = (d.t - h0) // H
    g = d.sort_values("t").groupby("i")
    last_min = g.t.max()
    out = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last(), "qv": g.qv.sum(),
                        "tbq": g.tbq.sum(), "full": last_min == h0 + (last_min.index.values + 1) * H - 60})
    return out.reindex(np.arange(nh))


def funding_from_pool(bs, h0, h1):
    """Binance hourly funding (rate of the hour starting at bar i, its settlement time) as R933's funding_hourly,
    filtered at read time: hour in [h0, h1), settle_ms < 2026-10-01."""
    t = pq.read_table(POOL / "allvenue_funding" / "panel_funding_hourly.parquet",
                      columns=["hour", "rate_per_hour", "settle_ms"],
                      filters=[("venue", "=", "binance"), ("symbol", "=", bs), ("hour", ">=", h0 * 1000),
                               ("hour", "<", h1 * 1000), ("settle_ms", "<", CUT_MS)]).to_pandas()
    nh = (h1 - h0) // H
    rate = np.full(nh, np.nan)
    settle = np.full(nh, np.inf)
    i = ((t.hour.values // 1000 - h0) // H).astype(int)
    assert (i >= 0).all() and (i < nh).all()
    rate[i] = t.rate_per_hour.values
    settle[i] = t.settle_ms.values / 1000.0
    return rate, settle


def build_state(h0=START_S, h1=END_S, start_month=START_MONTH):
    assert h0 >= START_S and h1 <= CUT_S
    nh = (h1 - h0) // H
    opens = h0 + np.arange(nh) * H
    frames = []
    for bs in SYMS:
        perp = hourly_from_1m([r3d._read_1m(p, s) for p, s in zip_sources("um", bs, start_month)], h0, nh)
        spot = hourly_from_1m([r3d._read_1m(p, s) for p, s in zip_sources("spot", bs, start_month)], h0, nh)
        rate, settle = funding_from_pool(bs, h0, h1)
        frames.append(pd.DataFrame({
            "symbol": bs, "bar_open": opens, "bar_close": opens + H, "close": perp.close.values,
            "high": perp.high.values, "low": perp.low.values, "bar_complete": perp.full.eq(True).values,
            "spot_close": spot.close.values, "spot_complete": spot.full.eq(True).values,
            "funding_rate_per_hour": rate, "funding_settle_s": settle}))
    out = pd.concat(frames, ignore_index=True)
    assert out.bar_open.min() >= START_S and out.bar_open.max() < h1 <= CUT_S
    return out


def cmd_state():
    st = build_state()
    (OUT / "market").mkdir(parents=True, exist_ok=True)
    st.to_parquet(OUT / "market" / "state_hourly_backward.parquet", index=False)
    print(json.dumps({"rows": len(st), "hours": int(st.bar_open.nunique()), **coverage(st)}))


def coverage(st):
    g = st.groupby("symbol")
    return {"missing_close": g.close.apply(lambda s: int(s.isna().sum())).to_dict(),
            "incomplete_perp_bars": g.bar_complete.apply(lambda s: int((~s).sum())).to_dict(),
            "missing_spot": g.spot_close.apply(lambda s: int(s.isna().sum())).to_dict(),
            "incomplete_spot_bars": g.spot_complete.apply(lambda s: int((~s).sum())).to_dict(),
            "missing_funding": g.funding_rate_per_hour.apply(lambda s: int(s.isna().sum())).to_dict()}


# ---------------------------------------------------------------- experts and positions
def held_state():
    return pq.read_table(HELD / "market" / "state_hourly.parquet",
                         columns=["symbol", "bar_open", "bar_close", "close", "high", "low", "spot_close",
                                  "funding_rate_per_hour", "funding_settle_s"],
                         filters=[("bar_open", "<", CUT_S)]).to_pandas()


def held_weekly():
    ex = pq.read_table(HELD / "experts" / "weekly_expert_returns.parquet",
                       filters=[("to", "<=", CUT_S)]).to_pandas()

    def piv(c, col):
        return ex[ex.cost_mult == c].pivot(index="week", columns="expert", values=col).reindex(
            columns=list(rd.EXPERTS)).values
    return piv


def weekly_from_positions(P, ret, fund, wk, n_weeks, days):
    """Weekly gross, base cost (1x), funding and net at 1x/2x/3x per expert from the exported hourly positions, with
    clone_leg's accounting (missing returns and rates count 0) and R933's equal-weight two-asset book."""
    nh, na, ne = P.shape
    r = np.nan_to_num(ret)
    f = np.nan_to_num(fund)
    g = (P * r[:, :, None]).sum(axis=1) / na
    dp = np.abs(np.diff(np.concatenate([np.zeros((1, na, ne)), P]), axis=0))
    c1 = dp.sum(axis=1) / na * rc.COST_BP * 1e-4
    fu = -(P * f[:, :, None]).sum(axis=1) / na
    ok = wk >= 0
    out = {}
    for name, x in (("gross", g), ("cost1", c1), ("funding", fu)):
        m = np.zeros((n_weeks, ne))
        np.add.at(m, wk[ok], x[ok])
        out[name] = m
    cash = rd.CASH_BP_DAY * 1e-4 * np.asarray(days, dtype=float)
    full = {}
    for k in ("gross", "cost1", "funding"):
        full[k] = np.column_stack([out[k], cash if k == "gross" else np.zeros(n_weeks)])
    full["net"] = {c: full["gross"] - c * full["cost1"] + full["funding"] for c in (1, 2, 3)}
    for c in (1, 2, 3):
        full["net"][c][:, rd.CASH] = cash
    return full


def export_positions(state, grid):
    """Hourly positions of the 11 non-cash experts per asset (R933's rules and delay), returns, funding, week index."""
    P, ret, fund, opens = dyn2.positions_from_state(state)
    wk = dyn2.hour_week(opens, grid["from"].values, grid["to"].values)
    rows = []
    for a, bs in enumerate(SYMS):
        d = {"symbol": bs, "bar_open": opens, "week": wk.astype(np.int32), "ret": ret[:, a],
             "funding_rate_per_hour": fund[:, a]}
        for j, e in enumerate(dyn2.NONCASH):
            d["pos_" + e] = P[:, a, j].astype(np.int8)
        rows.append(pd.DataFrame(d))
    return pd.concat(rows, ignore_index=True), P, ret, fund, wk


def _maxdiff(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    assert a.shape == b.shape and (np.isnan(a) == np.isnan(b)).all()
    return float(np.nanmax(np.abs(a - b))) if a.size else 0.0


def cmd_check933():
    """R933's own forward builder on its held hourly state against its held weekly file (differences only)."""
    st = held_state()
    grid = r3.week_grid()
    net, gross = r3f.expert_weeks(st, list(zip(grid["from"].values, grid["to"].values)))
    piv = held_weekly()
    res = {"weeks": len(grid), "max_abs_diff_net": {c: _maxdiff(net[c], piv(c, "net")) for c in (1, 2, 3)},
           "max_abs_diff_gross_1x": _maxdiff(gross, piv(1, "gross"))}
    _save_check("check933", res)
    print(json.dumps(res))


def _save_check(key, res):
    p = OUT / "checks.json"
    d = json.loads(p.read_text()) if p.exists() else {}
    d[key] = res
    p.write_text(json.dumps(d, indent=1, sort_keys=True, default=str) + "\n")


def cmd_experts():
    st = pq.read_table(OUT / "market" / "state_hourly_backward.parquet",
                       filters=[("bar_open", ">=", START_S), ("bar_open", "<", END_S)]).to_pandas()
    grid = dyn2.backward_grid(START_S, END_S)
    weeks = list(zip(grid["from"].values, grid["to"].values))
    net, gross = r3f.expert_weeks(st, weeks)                      # R933's frozen builder
    pos, P, ret, fund, wk = export_positions(st, grid)
    w = weekly_from_positions(P, ret, fund, wk, len(grid), grid["days"].values)
    chk = {"weeks": len(grid), "grid_from": int(grid["from"].iloc[0]), "grid_to": int(grid["to"].iloc[-1]),
           "positions_vs_expert_weeks_max_abs_diff_net": {c: _maxdiff(w["net"][c], net[c]) for c in (1, 2, 3)},
           "positions_vs_expert_weeks_max_abs_diff_gross": _maxdiff(w["gross"], gross)}
    rows = []
    for c in (1, 2, 3):
        for j, e in enumerate(rd.EXPERTS):
            rows.append(pd.DataFrame({"week": grid.week.values, "expert": e, "cost_mult": c, "net": net[c][:, j],
                                      "gross": gross[:, j], "cost": c * w["cost1"][:, j],
                                      "funding": w["funding"][:, j]}))
    out = pd.concat(rows, ignore_index=True).merge(grid, on="week")
    for sub in ("grid", "experts", "positions"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    grid.to_parquet(OUT / "grid" / "backward_weeks.parquet", index=False)
    out.to_parquet(OUT / "experts" / "weekly_expert_returns_backward.parquet", index=False)
    pos.to_parquet(OUT / "positions" / "backward_hourly.parquet", index=False)
    chk.update({"weekly_rows": len(out), "position_rows": len(pos), "hours_in_grid": int((wk >= 0).sum())})
    _save_check("experts_backward", chk)
    print(json.dumps(chk))


def cmd_positions933():
    st = held_state()
    grid = r3.week_grid()
    pos, P, ret, fund, wk = export_positions(st, grid)
    w = weekly_from_positions(P, ret, fund, wk, len(grid), grid["days"].values)
    piv = held_weekly()
    chk = {"weeks": len(grid), "position_rows": len(pos), "hours_in_grid": int((wk >= 0).sum()),
           "first_hour": int(pos.bar_open.min()), "last_hour": int(pos.bar_open.max()),
           "positions_vs_held_weekly_max_abs_diff": {
               **{f"net_{c}x": _maxdiff(w["net"][c], piv(c, "net")) for c in (1, 2, 3)},
               "gross": _maxdiff(w["gross"], piv(1, "gross")),
               "cost_1x": _maxdiff(np.column_stack([w["cost1"][:, :-1], np.zeros(len(grid))]), piv(1, "cost")),
               "funding": _maxdiff(np.column_stack([w["funding"][:, :-1], np.zeros(len(grid))]),
                                   piv(1, "funding"))}}
    (OUT / "positions").mkdir(parents=True, exist_ok=True)
    pos.to_parquet(OUT / "positions" / "r933_hourly.parquet", index=False)
    _save_check("positions_r933", chk)
    print(json.dumps(chk))


def cmd_check():
    """Seam against R933's held state, the venue's own 1h klines as a second source, basis sanity, coverage."""
    st = pq.read_table(OUT / "market" / "state_hourly_backward.parquet",
                       filters=[("bar_open", ">=", START_S), ("bar_open", "<", END_S)]).to_pandas()
    held = held_state()
    cols = ["close", "high", "low", "spot_close", "funding_rate_per_hour", "funding_settle_s"]
    m = st.merge(held, on=["symbol", "bar_open"], suffixes=("", "_held"))
    seam = {"hours_compared": int(len(m)), "first": int(m.bar_open.min()), "last": int(m.bar_open.max())}
    for c in cols:
        a, b = m[c].values, m[c + "_held"].values
        both = np.isfinite(a) & np.isfinite(b)
        seam[c] = {"max_abs_diff": float(np.max(np.abs(a[both] - b[both]))) if both.any() else None,
                   "finite_pattern_equal": bool((np.isfinite(a) == np.isfinite(b)).all())}
    second = {}
    for bs in SYMS:
        k = pq.read_table(POOL / "klines_1h" / f"{bs}.parquet", columns=["t", "high", "low", "close"],
                          filters=[("t", ">=", START_S * 1000), ("t", "<", END_S * 1000)]).to_pandas()
        k["bar_open"] = k.t // 1000
        j = st[st.symbol == bs].merge(k, on="bar_open", suffixes=("", "_1h"))
        ok = j.close.notna() & j.close_1h.notna()
        second[bs] = {"hours_1m": int(st[st.symbol == bs].close.notna().sum()), "hours_1h_source": int(len(k)),
                      "hours_compared": int(ok.sum()),
                      "close_equal_share": float(np.isclose(j.close[ok], j.close_1h[ok], rtol=1e-12, atol=0).mean()),
                      "high_equal_share": float(np.isclose(j.high[ok], j.high_1h[ok], rtol=1e-12, atol=0).mean()),
                      "low_equal_share": float(np.isclose(j.low[ok], j.low_1h[ok], rtol=1e-12, atol=0).mean())}
    basis = (st.close / st.spot_close - 1.0).abs()
    sanity = {"hours_abs_basis_over_2pct": int((basis > 0.02).sum()), "hours_with_basis": int(basis.notna().sum())}
    miss = st[st.spot_close.isna()]
    res = {"seam_vs_r933_state": seam, "second_source_klines_1h": second, "basis_sanity": sanity,
           "coverage": coverage(st),
           "missing_spot_hours_utc": sorted({datetime.fromtimestamp(int(t), timezone.utc).strftime("%Y-%m-%dT%H")
                                             for t in miss.bar_open}),
           "undefined_input_hours_in_grid": {
               "backward": undefined_inputs(st, dyn2.backward_grid(START_S, END_S)),
               "r933": undefined_inputs(held_state(), r3.week_grid())}}
    _save_check("state_checks", res)
    print(json.dumps(res, default=str))


def undefined_inputs(state, grid):
    """Grid hours (per symbol) where a rule's trailing input is undefined, so R933's rule holds 0 (input coverage,
    no position or return is looked at): sd of r1 (MR_1h, CASCADE_FADE), sd of r24 (MR_1d), 720 h return
    (TSMOM_30d), 480 h range (BREAKOUT_20d), 720 h basis mean (BASIS), no settled funding in 24 h (CARRY)."""
    out = {}
    for bs in SYMS:
        s = state[state.symbol == bs].sort_values("bar_open")
        ing = dyn2.hour_week(s.bar_open.values, grid["from"].values, grid["to"].values) >= 0
        c = s.close.reset_index(drop=True)
        r1 = c / c.shift(1) - 1.0
        r24 = c / c.shift(24) - 1.0
        p = s.close.values / s.spot_close.values - 1.0
        undefined = {
            "sd_r1": (r1.rolling(rc.SD_WINDOW, min_periods=rc.SD_WINDOW).std().shift(1)).isna().values,
            "sd_r24": (r24.rolling(rc.SD_WINDOW, min_periods=rc.SD_WINDOW).std().shift(1)).isna().values,
            "ret_720h": (c / c.shift(720)).isna().values,
            "range_480h": (s.high.reset_index(drop=True).rolling(rc.BREAK_WINDOW, min_periods=rc.BREAK_WINDOW)
                           .max().shift(1)).isna().values,
            "basis_mean_720h": (pd.Series(p).rolling(rc.SD_WINDOW, min_periods=rc.SD_WINDOW).mean().shift(1)
                                .isna() | pd.Series(p).isna()).values,
            "carry_no_settled_24h": rc.carry_signal_fast(s.funding_rate_per_hour.values, s.funding_settle_s.values,
                                                         s.bar_close.values) == 0}
        out[bs] = {"grid_hours": int(ing.sum()), **{k: int((v & ing).sum()) for k, v in undefined.items()}}
    return out


def cmd_cohort933():
    """lab/dyn2pol.cohort_from_panel on R933's held v2 panel and membership against R933's own construction
    (scripts/run_x_revdyn.load_inputs, rebuilt here with lab/revdyn.cohort_returns): equality of the TID input only."""
    from lab import dyn2pol
    mem = pq.read_table(HELD / "cohorts" / "top1pct_membership.parquet").to_pandas()
    pan = pq.read_table(HELD / "panel" / "weekly_accounts.parquet", columns=["account", "week", "ret_on_max_capital"],
                        filters=[("week", "<=", r3.N_WEEKS - 1), ("account", "in", sorted(set(mem.account)))]
                        ).to_pandas()
    mine = dyn2pol.cohort_from_panel(pan, mem, r3.N_WEEKS)
    accounts = np.sort(pan.account.unique())
    ret = np.full((len(accounts), r3.N_WEEKS), np.nan)
    ret[pd.Index(accounts).get_indexer(pan.account), pan.week.values] = pan.ret_on_max_capital.astype(float).values
    idx = pd.Index(accounts)
    members = {int(w): idx.get_indexer(g.account.values) for w, g in mem.groupby("week")}
    want = rd.cohort_returns(members, ret, range(1, r3.N_WEEKS))
    same = set(mine) == set(want) and all(np.array_equal(mine[t], want[t], equal_nan=True) for t in want)
    res = {"decision_weeks": len(want), "identical": bool(same), "accounts": int(len(accounts))}
    _save_check("cohort933", res)
    print(json.dumps(res))


# ---------------------------------------------------------------- provenance
def cmd_provenance():
    paths = sorted(p for p in OUT.rglob("*") if p.is_file())
    recs, total, comb = [], 0, hashlib.sha256()
    for p in paths:
        rel = p.relative_to(OUT).as_posix()
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        recs.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha})
        total += p.stat().st_size
        comb.update(f"{rel}\t{sha}\n".encode())
    man = [json.loads(x) for x in MANIFEST.read_text().splitlines()]
    checks = json.loads((OUT / "checks.json").read_text())
    prov = {
        "folder": f"data/{FOLDER}",
        "source": "data.binance.vision monthly 1m kline zips, USD-M (futures/um) and spot, BTCUSDT and ETHUSDT, "
                  f"months {START_MONTH}..{NEW_LAST}, each checked against its published .CHECKSUM; derived files "
                  "also read data/binance_1m zips 2023-01..2023-07 (sha256 against docs/provenance/binance_1m.json), "
                  "data/allvenue_funding/panel_funding_hourly.parquet (venue binance, hour in [2021-01-01, "
                  "2023-08-01), settle_ms < 1790812800000), data/klines_1h (second source, t in [2021-01-01, "
                  "2023-08-01)) and R933's held data/rev3_gmx_20261224 market/state_hourly.parquet and "
                  "experts/weekly_expert_returns.parquet (bar_open < 1790812800000).",
        "script": "scripts/dyn2_build.py", "module": "lab/dyn2.py", "recorded_utc": utc_now(),
        "cut": "2026-10-01T00:00:00Z",
        "reserved_sample": "No 2020 row requested or read: Binance 2020 is a reserved gate-1 sample (docs/GATES.md); "
                           "the orchestrator confirmed option A (backward window 2021-01-01..2023-07-31) on "
                           "2026-12-24. START_MONTH is a parameter of scripts/dyn2_build.py; months_for refuses 2020.",
        "rule": "every request is a monthly zip ending before 2023-01-01; at most 2 requests a second (one host); "
                "every response sha256-hashed in manifest.jsonl; no outcome statistic computed or printed (row "
                "counts, coverage and reproduction differences only); no policy run on these rows",
        "builders": "R933's frozen code called read-only: scripts/rev3_data.py _read_1m and _pool_zip_hashes, "
                    "scripts/rev3_fwd.py expert_weeks, lab/rev3data.py week_grid and constants, lab/revtop_clone.py "
                    "price_signals, carry_signal_fast, basis_signal, clone_leg",
        "files_layout": {
            "binance_1m/<um|spot>/<SYM>/<SYM>-1m-<YYYY-MM>.zip": "raw zips as published",
            "manifest.jsonl": "one record per zip request (url, utc, http status, bytes, sha256, CHECKSUM url, "
                              "status, body sha256 and the published sha256, checksum_ok)",
            "market/state_hourly_backward.parquet": "hourly BTC/ETH state 2021-01-01..2023-07-31 23:00 (bar opens), "
                                                    "columns as R933's market/state_hourly that the experts use",
            "grid/backward_weeks.parquet": "the backward weekly grid (7-day weeks aligned on R933's 2023-08-01 "
                                           "Tuesday, from the first week whose every hour has warm signals)",
            "experts/weekly_expert_returns_backward.parquet": "weekly net (cost 1x/2x/3x), gross, cost, funding per "
                                                              "expert incl. CASH, columns as R933's file",
            "positions/backward_hourly.parquet": "per symbol and hour: grid week (-1 outside), close-to-close return, "
                                                 "Binance funding rate of the hour, and pos_<EXPERT> (int8, the "
                                                 "position held over the bar after R933's 1-hour delay)",
            "positions/r933_hourly.parquet": "the same on R933's held state 2023-06-01..2026-09-30 23:00 with "
                                             "R933's 165-week grid",
            "checks.json": "reproduction differences, seam, second source and coverage (no outcome statistic)"},
        "requests": {"total": len(man), "by_host": {"data.binance.vision": 2 * len(man)},
                     "zip_records": len(man), "checksum_failures": sum(1 for m in man if not m["checksum_ok"])},
        "checks": checks,
        "disclosures": [
            "Each manifest record covers two GETs: the .CHECKSUM file and the zip (by_host counts both).",
            "The backward grid starts at the first aligned week whose every hour has all 11 experts' trailing "
            "windows filled (MR_1d needs 744 hourly closes plus R933's 2-bar fill lag); the hours before it are "
            "warm-up only and carry week -1 in positions/backward_hourly.parquet."],
        "excluded": [], "files": len(recs), "bytes": total, "combined_sha256": comb.hexdigest(), "file_hashes": recs}
    PROV.write_text(json.dumps(prov, indent=1, default=str) + "\n")
    print(json.dumps({"files": len(recs), "bytes": total, "combined_sha256": comb.hexdigest(),
                      "requests": prov["requests"]}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = globals().get("cmd_" + cmd)
    if fn is None:
        print(__doc__)
        sys.exit(1)
    fn(*sys.argv[2:])
