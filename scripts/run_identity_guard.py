"""Run lab.identity_guard over Track A's all-venue panel (read-only) and write data/identity_guard_20261222/.

Outputs (all CSV):
- flags.csv: one row per identity flag (lab.identity_guard.FLAG_COLS) plus the panel guard verdict of the series,
  whether the series is in the R600-R602 universes (guard not fail or noisy), the rounds whose data includes it, the
  days after the flag on which another venue of the same asset key traded (a pair could form), and the R600 / R601
  trades that held the series across the flagged span with their P&L;
- series.csv: first and last traded day, traded days, longest untraded run and delisted, per (venue, symbol);
- known_cases.csv: the campaign's known identity cases and the flags that catch them;
- lanes.csv: one row per flagged contract and carry lane whose universe holds it (lane symbol lists, PREREGs and the
  Track A panel guard; never a forward journal).

Point in time: price and funding rows dated on or after lab.identity_guard.CUT (2026-10-01) are never read (a pyarrow
filter at read time; R569 and other lanes reserve them). Listing months and listing dates (archive file names,
contracts.csv) may lie after the cut. R600/R601 trades are used only when they closed before the cut.

usage: python scripts/run_identity_guard.py [--out data/identity_guard_20261222]
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import identity_guard as ig  # noqa: E402

PANEL = ROOT / "data" / "allvenue_funding"
OUT = ROOT / "data" / "identity_guard_20261222"
PROV = ROOT / "docs" / "provenance" / "identity_guard_20261222.json"
WINDOW = ("2021-01-01", ig.CUT)                 # R600-R602 panel window [lo, hi), cut at the reserved rows
SEALED = ("2026-09-01", "2026-12-01")
CUT_MS = int(pd.Timestamp(ig.CUT, tz="UTC").value // 10**6)
BAD_GUARD = ("fail", "noisy")                    # R600-R602 drop these (PREREGs, panel_identity_guard.csv)
TRADES = {"R600": ROOT / "experiments/a_wfcarry_v1/results/pairs.csv",
          "R601": ROOT / "experiments/a_cashbasis_v1/results/pairs.csv"}
IDENTITY_FLAGS = ("reuse", "multiplier", "level", "xvenue_break", "redenom", "jump", "volume_break", "rename",
                  "relisted", "listed_late")
KNOWN = (  # (case, asset keys, what it is)
    ("NU", ("NUUSDT",), "NuCypher (merged into Threshold 2022) then Nu Holdings stock perps under the same ticker"),
    ("LUNA -> LUNA2", ("LUNAUSDT", "LUNA2USDT"), "Terra classic, then Terra 2.0 under LUNA on most venues; "
                                                   "Kraken spot LUNA stays classic (LUNC)"),
    ("MATIC -> POL", ("MATICUSDT", "POLUSDT"), "1:1 migration 2024-09; dYdX kept MATIC-USD"),
    ("1000PEPE", ("1000PEPEUSDT",), "venue units PEPE (x1000), kPEPE and 1000PEPE (x1)"),
    ("1000SHIB", ("1000SHIBUSDT",), "venue units SHIB (x1000), kSHIB and 1000SHIB (x1)"),
    ("1000BONK", ("1000BONKUSDT",), "venue units BONK (x1000), kBONK and 1000BONK (x1)"),
)
MULT_CASES = ("1000PEPEUSDT", "1000SHIBUSDT", "1000BONKUSDT")
# readers of other lanes' journals (registry/rounds.csv rows R510, R521, R523, R527)
READERS = {"R510": ("R509",), "R521": ("R520",), "R523": ("R509", "R520"), "R527": ("R509", "R520", "R524")}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def day_ms(s):
    return int(pd.Timestamp(s, tz="UTC").value // 10**6)


def rounds_of(kind):
    return "R600;R601;R602" if kind == "perp" else "R601;R602" if kind == "spot" else ""


def pairable_days(b, f):
    """Days in the R600-R602 window from the flag's day_to on (to the series' last day) on which the series traded
    and another series of the same asset key traded too."""
    by = {k: set(g.d) for k, g in b.groupby(["venue", "symbol"])}
    asset_days = {a: g.groupby("d").size() for a, g in b.groupby("asset")}
    lo, hi = day_ms(WINDOW[0]) // ig.DAY, day_ms(WINDOW[1]) // ig.DAY
    out = []
    for r in f.itertuples():
        own = by.get((r.venue, r.symbol), set())
        start = day_ms(r.day_to) // ig.DAY if r.flag not in ("level",) else day_ms(r.day_from) // ig.DAY
        n_all = asset_days.get(r.asset)
        days = [d for d in own if start <= d < hi and d >= lo]
        out.append(int(sum(1 for d in days if n_all is not None and n_all.get(d, 0) >= 2)))
    return out


def trade_overlap(f):
    """R600 / R601 trades with a leg on the flagged series that were open across the flag's span."""
    n, pnl, ids = [], [], []
    trades = {}
    for rid, p in TRADES.items():
        if p.exists():
            t = pd.read_csv(p, usecols=["asset", "long", "short", "entry_date", "exit_date", "price_pnl",
                                         "funding_pnl", "cell"])
            t = t[(t.exit_date < ig.CUT) & (t.entry_date < ig.CUT)]     # nothing derived from reserved rows
            t["rid"] = rid
            trades[rid] = t
    allt = pd.concat(trades.values(), ignore_index=True) if trades else pd.DataFrame()
    for r in f.itertuples():
        if allt.empty or r.flag not in IDENTITY_FLAGS:
            n.append(0), pnl.append(np.nan), ids.append("")
            continue
        leg = f"{r.venue}|{r.symbol}"
        lo, hi = (r.day_from, r.day_to) if r.flag != "level" else (r.day_from, r.day_to)
        m = ((allt.long == leg) | (allt.short == leg)) & (allt.entry_date <= hi) & (allt.exit_date >= lo)
        if r.flag == "level":
            m = (allt.long == leg) | (allt.short == leg)
        hit = allt[m]
        n.append(int(len(hit)))
        pnl.append(float((hit.price_pnl + hit.funding_pnl).sum()) if len(hit) else np.nan)
        ids.append(";".join(sorted(set(hit.rid))))
    return n, pnl, ids


def known_cases(f, series):
    rows = []
    for case, assets, what in KNOWN:
        hit = f[f.asset.isin(assets)]
        idf = hit[hit.flag.isin(IDENTITY_FLAGS + ("orphan", "rename", "rename_candidate"))]
        s = series[series.asset.isin(assets)]
        rows.append({"case": case, "assets": ";".join(assets), "what": what, "series": len(s),
                     "flags": len(idf), "flag_list": "; ".join(f"{r.venue}|{r.symbol}:{r.flag}@{r.day_from}"
                                                           for r in idf.itertuples()),
                     "caught": bool(len(idf))})
    return pd.DataFrame(rows)


def archive_months():
    """{(venue, symbol): sorted 'YYYY-MM' months with a daily-bars file}, from file names only: Gate's archive listing
    (gate/listing.json) and the data.binance.vision files on disk (perps and spot, monthly and daily klines)."""
    out = {}
    for path, _ in json.loads((PANEL / "gate" / "listing.json").read_text()):
        parts = path.split("/")
        if len(parts) == 4 and parts[1] == "candlesticks_1d":
            out.setdefault(("gate", parts[3].rsplit("-", 1)[0]), set()).add(f"{parts[2][:4]}-{parts[2][4:6]}")
    for venue, root in (("binance", PANEL / "binance/raw/data/futures/um"), ("binance_spot", PANEL / "binance_spot/raw/data/spot")):
        for freq in ("monthly", "daily"):
            base = root / freq / "klines"
            if not base.exists():
                continue
            for sym in base.iterdir():
                for f in (sym / "1d").glob("*.zip") if (sym / "1d").exists() else ():
                    m = f.name[len(sym.name) + 4:len(sym.name) + 11]          # SYM-1d-YYYY-MM[-DD].zip
                    out.setdefault((venue, sym.name), set()).add(m)
    return {k: sorted(v) for k, v in out.items()}


def listing_meta(series):
    """One row per panel series: listed_ms from contracts.csv where the venue gives it (Kraken, KuCoin), and the
    archive months where the venue's archive listing is on disk (Gate, Binance perps and spot)."""
    listed = {}
    for venue in ("kraken", "kucoin"):
        c = pd.read_csv(PANEL / venue / "contracts.csv")
        listed.update({(venue, s): float(v) for s, v in zip(c.symbol, c.listed_ms) if pd.notna(v)})
    months = archive_months()
    m = series[["venue", "symbol", "asset"]].drop_duplicates().copy()
    m["listed_ms"] = [listed.get((v, s), np.nan) for v, s in zip(m.venue, m.symbol)]
    m["months"] = [months.get((v, s), ()) for v, s in zip(m.venue, m.symbol)]
    return m


def lane_universes():
    """[(rid, lane folder, venue, symbol)] from every experiments/*/symbols.csv: the folder's own rounds
    (registry/rounds.csv), the forward runners that name the table (scripts/forward_*.py) and their readers."""
    import re
    rounds = pd.read_csv(ROOT / "registry" / "rounds.csv", usecols=[0, 2], header=0, names=["rid", "lane"],
                         dtype=str)
    users = {}
    for f in sorted((ROOT / "scripts").glob("forward_*.py")):
        txt = f.read_text()
        rid = re.search(r'rid="(R\d+)"', txt)
        tab = re.search(r'symbols=ROOT / "experiments" / "([^"]+)" / "symbols.csv"', txt)
        if rid and tab:
            users.setdefault(tab.group(1), set()).add(rid.group(1))
    venues = set(pd.read_parquet(PANEL / "panel_bars_daily.parquet", columns=["venue"]).venue.unique())
    out = []
    for tab in sorted((ROOT / "experiments").glob("*/symbols.csv")):
        lane = tab.parent.name
        rids = set(rounds.rid[rounds.lane == lane]) | users.get(lane, set())
        rids |= {r for r, src in READERS.items() if set(src) & rids}
        t = pd.read_csv(tab, dtype=str).fillna("")
        for v in [c for c in t.columns if c in venues]:
            for s in t[v]:
                if s.strip():
                    out += [(r, lane, v, s.strip()) for r in sorted(rids) or ("",)]
    return pd.DataFrame(out, columns=["rid", "lane", "venue", "symbol"])


def multiplier_check(src):
    """The 1000x cases on raw closes (venue units) and on close_adj (the panel's units): flags per (asset, column)."""
    b = pd.read_parquet(src, columns=["asset", "venue", "symbol", "day", "close", "close_adj", "volume", "multiplier"],
                        filters=[("day", "<", CUT_MS), ("asset", "in", list(MULT_CASES))])
    rows = []
    for col in ("close", "close_adj"):
        f = ig.flags(b.assign(close_adj=b[col]), cut=ig.CUT)
        f = f[f.flag.isin(("multiplier", "level"))]
        for a in MULT_CASES:
            fa = f[f.asset == a]
            mult = b[(b.asset == a) & (b.multiplier != 1)].groupby(["venue", "symbol"]).multiplier.first()
            rows.append({"asset": a, "prices": col, "series_with_multiplier": ";".join(
                f"{v}|{s}:x{m:g}" for (v, s), m in mult.items()), "flags": len(fa),
                "flagged": ";".join(f"{r.venue}|{r.symbol}:{r.flag}(k={r.pow10})" for r in fa.itertuples())})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    src = PANEL / "panel_bars_daily.parquet"
    guard_csv = PANEL / "panel_identity_guard.csv"
    bars = pd.read_parquet(src, columns=["asset", "venue", "symbol", "day", "close_adj", "volume", "kind", "guard"],
                           filters=[("day", "<", CUT_MS)])
    assert int(bars.day.max()) < CUT_MS
    series = ig.series_table(bars)
    meta = listing_meta(series)
    f = ig.flags(bars, cut=ig.CUT, meta=meta)
    b = ig.prepare(bars)
    guard = pd.read_csv(guard_csv)[["venue", "symbol", "verdict"]].rename(columns={"verdict": "panel_guard"})
    f = f.merge(guard, on=["venue", "symbol"], how="left")
    f["in_track_a"] = ~f.panel_guard.isin(BAD_GUARD) & (f.venue != "*") & (f.day_to >= WINDOW[0]) & (
        f.day_from < WINDOW[1])
    f["rounds"] = [rounds_of(k) if ok else "" for k, ok in zip(f.kind, f.in_track_a)]
    f["pairable_days_after"] = pairable_days(b, f)
    f["trades_across"], f["trades_pnl"], f["trades_rounds"] = trade_overlap(f)
    f["provenance"] = f"lab/identity_guard.py over {src.relative_to(ROOT)} (sha256 {sha256(src)[:16]})"
    series = series.merge(guard, on=["venue", "symbol"], how="left")
    lanes = lane_universes()
    hit = f[f.flag.isin(IDENTITY_FLAGS)][["venue", "symbol", "asset", "flag", "day_from", "day_to"]]
    lanes = hit.merge(lanes, on=["venue", "symbol"], how="inner").sort_values(["rid", "lane", "venue", "symbol"])
    per = lanes.groupby(["venue", "symbol"]).apply(
        lambda x: ";".join(sorted({f"{r}:{ln}" if r else ln for r, ln in zip(x.rid, x.lane)})), include_groups=False)
    f["carry_lanes"] = [per.get((v, s), "") for v, s in zip(f.venue, f.symbol)]
    kc = known_cases(f, series)
    mc = multiplier_check(src)
    f.to_csv(out / "flags.csv", index=False)
    lanes.to_csv(out / "lanes.csv", index=False)
    mc.to_csv(out / "multiplier_check.csv", index=False)
    series.to_csv(out / "series.csv", index=False)
    kc.to_csv(out / "known_cases.csv", index=False)
    files = sorted(p for p in out.iterdir() if p.is_file())
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    prov = {
        "folder": "data/identity_guard_20261222",
        "source": "derived, no network: lab.identity_guard over Track A's daily bars "
                  "(data/allvenue_funding/panel_bars_daily.parquet, read-only) and its panel_identity_guard.csv; "
                  "trade overlap from experiments/a_wfcarry_v1 and a_cashbasis_v1 results/pairs.csv",
        "script": "scripts/run_identity_guard.py",
        "module": "lab/identity_guard.py",
        "module_sha256": sha256(ROOT / "lab" / "identity_guard.py"),
        "script_sha256": sha256(Path(__file__)),
        "commit_at_run": commit,
        "recorded_utc": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p), "bytes": p.stat().st_size}
                   for p in (src, guard_csv, PANEL / "gate" / "listing.json", PANEL / "kraken" / "contracts.csv",
                             PANEL / "kucoin" / "contracts.csv", *[q for q in TRADES.values() if q.exists()])],
        "input_provenance": "docs/provenance/allvenue_funding.json (combined_sha256 7c16c793...); listing metadata "
                            "from data/allvenue_funding/gate/listing.json, binance*/raw file names, kraken and "
                            "kucoin contracts.csv",
        "params": {k: getattr(ig, k) for k in ("GAP_MIN", "GAP_LONG", "JUMP_GAP", "JUMP_DAY", "XV_STEP", "XV_WIN",
                                                "XV_MIN", "MULT_TOL", "LEVEL_TOL", "VOL_BREAK", "VOL_WIN",
                                                "ORPHAN_DAYS", "RENAME_DAYS", "RENAME_TOL", "RENAME_CORR",
                                                "OVERLAP_MIN", "MATCH_TOL", "MATCH_MIN", "HANDOVER_DAYS",
                                                "HANDOVER_CORR", "HANDOVER_NEW", "LIST_GAP_MONTHS", "LIST_LATE",
                                                "VOL_STEP", "VOL_MIN")},
        "window": WINDOW, "sealed": SEALED, "cut": ig.CUT,
        "point_in_time": "price and funding rows dated >= cut never read (pyarrow filter day < cut at read time); "
                         "listing months (archive file names) and contracts.csv listing dates may be later; R600/R601 "
                         "trades used only when entered and exited before the cut",
        "counts": {"series": int(len(series)), "flags": int(len(f)),
                   "by_flag": {k: int(v) for k, v in f.flag.value_counts().items()},
                   "in_track_a_identity_flags": int((f.in_track_a & f.flag.isin(IDENTITY_FLAGS)).sum())},
        "files": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in files],
        "seconds": round(time.time() - t0, 1),
    }
    PROV.parent.mkdir(parents=True, exist_ok=True)
    PROV.write_text(json.dumps(prov, indent=1) + "\n")
    print(json.dumps(prov["counts"], indent=1))
    print(kc.to_string())
    print(mc.to_string())


if __name__ == "__main__":
    main()
